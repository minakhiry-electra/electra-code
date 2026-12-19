# -*- coding: utf-8 -*-
"""One library, several writers: does it wait, or does it fail?

The failure this file guards against is the one an engineer sees as
"database is locked" in the middle of an upload. Three things keep it away:
every connection waits instead of giving up, readers never block a commit, and
the whole document is not one long transaction.
"""

import io
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import uuid

import harness
from harness import check, equal, finish, section

try:
    import pymupdf
except ImportError:
    import fitz as pymupdf

from electra import ingest, instance, server, store

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def build(path, pages, width=595):
    document = pymupdf.open()
    for index in range(pages):
        page = document.new_page(width=width, height=842)
        page.insert_text((40, 40), 'TEST DATA - not a real code', fontsize=9,
                         color=(0.7, 0, 0))
        page.insert_text((40, 70), 'Section %d.1 Clearances' % (index + 1),
                         fontsize=12)
        y = 96
        for line in range(12):
            page.insert_text((40, y), 'The clear working space in front of the '
                             'equipment shall be not less than %d mm.' %
                             (800 + index), fontsize=9)
            y += 14
        page.insert_text((520, 800), str(index + 1), fontsize=9)
    document.save(path)
    document.close()
    return path


folder = tempfile.mkdtemp(prefix='electra-locking-')
database = os.path.join(folder, 'electra.db')
files = os.path.join(folder, 'files')
os.makedirs(files)

section('every connection is opened the same way, in one place')
connection = store.connect(database)
equal('the journal is WAL, so a reader cannot block a commit',
      store.journal_mode(connection), 'wal')
equal('and every write waits 30 seconds instead of giving up',
      store.busy_timeout(connection), 30000)
connection.close()

app = server.App(database, files)
checked = server.App(database, files)
other = checked.connection()
equal('a connection opened by the server has the same wait',
      store.busy_timeout(other), 30000)
equal('and the same journal', store.journal_mode(other), 'wal')
other.close()

section('a reader no longer stops a writer')
reader = store.connect(database)
reader.execute('BEGIN')
reader.execute('SELECT count(*) FROM meta').fetchone()
writer = store.connect(database)
started = time.time()
writer.execute("INSERT OR REPLACE INTO meta(key, value) VALUES('probe', '1')")
writer.commit()
spent = time.time() - started
check('the write went through with a reader holding a snapshot',
      spent < 2.0)
writer.close()
reader.rollback()
reader.close()

section('two threads writing at once queue instead of colliding')
results = []


def write(tag):
    connection = store.connect(database)
    try:
        with store.writing():
            connection.execute("INSERT OR REPLACE INTO meta(key, value)"
                               " VALUES(?, '1')", (tag,))
            time.sleep(0.4)
            connection.commit()
        results.append('ok')
    except sqlite3.OperationalError as exc:
        results.append('failed: %s' % exc)
    finally:
        connection.close()


threads = [threading.Thread(target=write, args=('t%d' % index,))
           for index in range(4)]
started = time.time()
[thread.start() for thread in threads]
[thread.join() for thread in threads]
equal('all four writers finished', results, ['ok'] * 4)
check('and they took turns rather than failing', time.time() - started < 10)

section('the library stays writable while a big document indexes')
big = build(os.path.join(folder, 'big.pdf'), 240)
done = []


def index_big():
    # a connection per thread, the way the server does it
    connection = store.connect(database)
    try:
        ingest.ingest(connection, big, title='Big (test data)',
                      code_name='BIG', edition='2026', batch=10)
        done.append('ok')
    except Exception as exc:                             # pragma: no cover
        done.append('failed: %s' % exc)
    finally:
        connection.close()


thread = threading.Thread(target=index_big)
thread.start()
time.sleep(0.2)
waits = []
for _ in range(3):
    started = time.time()
    side = store.connect(database)
    try:
        with store.writing():
            side.execute("INSERT OR REPLACE INTO meta(key, value)"
                         " VALUES('side', ?)", (str(time.time()),))
            side.commit()
        waits.append(round(time.time() - started, 2))
    finally:
        side.close()
    time.sleep(0.1)
thread.join()
equal('the big document indexed', done, ['ok'])
check('a small write landed three times while it indexed', len(waits) == 3)
check('and none of them waited for the whole document', max(waits) < 6.0)

section('two uploads at once, with a search and a comparison running')
httpd = server.serve(database, files, '127.0.0.1', 8899)
threading.Thread(target=httpd.serve_forever, daemon=True).start()
time.sleep(0.3)
base = 'http://127.0.0.1:8899'
first = build(os.path.join(folder, 'code-a.pdf'), 60)
second = build(os.path.join(folder, 'code-b.pdf'), 60)
open(second, 'ab').write(b'\n% different\n')


def upload(path, label):
    boundary = uuid.uuid4().hex
    body = io.BytesIO()

    def part(name, value):
        body.write(('--%s\r\nContent-Disposition: form-data; name="%s"\r\n\r\n'
                    '%s\r\n' % (boundary, name, value)).encode())

    part('title', label)
    part('code', label.upper())
    part('edition', '2026')
    body.write(('--%s\r\nContent-Disposition: form-data; name="file"; '
                'filename="%s"\r\nContent-Type: application/pdf\r\n\r\n'
                % (boundary, os.path.basename(path))).encode())
    body.write(open(path, 'rb').read())
    body.write(('\r\n--%s--\r\n' % boundary).encode())
    request = urllib.request.Request(
        base + '/api/upload', data=body.getvalue(),
        headers={'Content-Type': 'multipart/form-data; boundary=%s' % boundary})
    started = time.time()
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            queued = json.loads(response.read().decode('utf-8'))
            status = response.status
        job = None
        deadline = time.time() + 180
        while time.time() < deadline:
            with urllib.request.urlopen(base + '/api/jobs', timeout=60) as reply:
                jobs = json.loads(reply.read().decode('utf-8'))['jobs']
            job = next((item for item in jobs if item['id'] == queued['jobs'][0]['id']), None)
            if job and job['status'] in ('done', 'failed'):
                break
            time.sleep(0.05)
        if job is None or job['status'] != 'done':
            return {'label': label, 'ok': False,
                    'seconds': round(time.time() - started, 2),
                    'status': status, 'body': (job or {}).get('error', 'no job')}
        return {'label': label, 'ok': True,
                'seconds': round(time.time() - started, 2),
                'pages': job['pages_done'],
                'status': status}
    except urllib.error.HTTPError as exc:
        return {'label': label, 'ok': False, 'seconds': round(time.time() - started, 2),
                'status': exc.code, 'body': exc.read().decode('utf-8', 'replace')[:200]}


reads = {'ok': 0, 'failed': []}
stop = threading.Event()


def poll(path):
    while not stop.is_set():
        try:
            with urllib.request.urlopen(base + path, timeout=60) as response:
                response.read()
            reads['ok'] += 1
        except Exception as exc:
            reads['failed'].append('%s: %s' % (path, exc))
        time.sleep(0.1)


pollers = [threading.Thread(target=poll, args=('/api/search?q=clearance',)),
           threading.Thread(target=poll, args=('/api/align',)),
           threading.Thread(target=poll, args=('/api/stats',))]
[thread.start() for thread in pollers]
out = []
uploaders = [threading.Thread(target=lambda p, l: out.append(upload(p, l)),
                              args=(path, label))
             for path, label in ((first, 'first'), (second, 'second'))]
started = time.time()
[thread.start() for thread in uploaders]
[thread.join() for thread in uploaders]
stop.set()
[thread.join(timeout=10) for thread in pollers]
total = time.time() - started
for entry in sorted(out, key=lambda item: item['label']):
    print('    upload %s: %s in %ss, %s pages, status %s'
          % (entry['label'], 'ok' if entry['ok'] else 'FAILED',
             entry['seconds'], entry.get('pages'), entry['status']))
equal('both uploads finished, neither with a lock error',
      [entry['ok'] for entry in sorted(out, key=lambda item: item['label'])],
      [True, True])
check('and both books are in the library',
      sorted(entry.get('pages') for entry in out) == [60, 60])
equal('no read failed while the writes were running', reads['failed'], [])
check('reads and writes overlapped', reads['ok'] > 10)
print('    %d reads during %.1fs of writing' % (reads['ok'], total))

final = store.connect(database)
equal('both documents are complete', final.execute(
    'SELECT count(*) FROM documents WHERE status = ?', ('indexed',)).fetchone()[0],
    3)
equal('nothing was left half-indexed', final.execute(
    'SELECT count(*) FROM documents WHERE status != ?', ('indexed',)).fetchone()[0],
    0)
pages = final.execute('SELECT count(*) FROM pages').fetchone()[0]
check('and every page of every book is there', pages >= 240 + 60 + 60)
final.close()
httpd.shutdown()
httpd.server_close()

section('a second copy of the program refuses, and says where the first is')
home = tempfile.mkdtemp(prefix='electra-instance-')
first_run = subprocess.Popen([sys.executable, os.path.join(ROOT, 'run.py'),
                              'serve', '--port', '8931', '--no-browser'],
                             cwd=ROOT, env=dict(os.environ, ELECTRA_HOME=home),
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
time.sleep(2.5)
second_run = subprocess.Popen([sys.executable, os.path.join(ROOT, 'run.py'),
                               'serve', '--port', '8932', '--no-browser'],
                              cwd=ROOT, env=dict(os.environ, ELECTRA_HOME=home),
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
output = second_run.communicate(timeout=20)[0].decode('utf-8', 'replace')
first_run.terminate()
first_run.communicate(timeout=20)
check('the second copy stopped instead of opening a second writer',
      second_run.returncode == 0)
check('it said it in English', 'already running' in output)
check('and in Arabic', u'شغال بالفعل' in output)
check('and pointed at the window that has it', 'http://127.0.0.1:8931' in output)
shutil.rmtree(home, ignore_errors=True)

section('a lock that still happens is named, not dumped')
guard = instance.Guard(home)
equal('the guard file is in the library folder',
      os.path.dirname(guard.path), home)
check('a lock error is recognised',
      store.is_locked(sqlite3.OperationalError('database is locked')))
check('and an ordinary error is not',
      not store.is_locked(ValueError('no such file')))

# a library held by another connection, with a short wait, must answer 503 in
# words the engineer can act on rather than "OperationalError: database is locked"
short = tempfile.mkdtemp(prefix='electra-busy-')
short_db = os.path.join(short, 'electra.db')
short_files = os.path.join(short, 'files')
os.makedirs(short_files)
was = store.BUSY_TIMEOUT_MS
store.BUSY_TIMEOUT_MS = 800
busy_httpd = server.serve(short_db, short_files, '127.0.0.1', 8898)
threading.Thread(target=busy_httpd.serve_forever, daemon=True).start()
time.sleep(0.3)
hold = store.connect(short_db)
hold.execute('BEGIN EXCLUSIVE')
hold.execute("INSERT OR REPLACE INTO meta(key, value) VALUES('hold', '1')")
boundary = uuid.uuid4().hex
body = io.BytesIO()
body.write(('--%s\r\nContent-Disposition: form-data; name="title"\r\n\r\nHeld'
            '\r\n' % boundary).encode())
body.write(('--%s\r\nContent-Disposition: form-data; name="file"; '
            'filename="held.pdf"\r\nContent-Type: application/pdf\r\n\r\n'
            % boundary).encode())
body.write(open(first, 'rb').read())
body.write(('\r\n--%s--\r\n' % boundary).encode())
request = urllib.request.Request(
    'http://127.0.0.1:8898/api/upload', data=body.getvalue(),
    headers={'Content-Type': 'multipart/form-data; boundary=%s' % boundary})
started = time.time()
with urllib.request.urlopen(request, timeout=60) as response:
    queued = json.loads(response.read().decode('utf-8'))
job = None
deadline = time.time() + 60
while time.time() < deadline:
    with urllib.request.urlopen('http://127.0.0.1:8898/api/jobs', timeout=30) as reply:
        jobs = json.loads(reply.read().decode('utf-8'))['jobs']
    job = next((item for item in jobs if item['id'] == queued['jobs'][0]['id']), None)
    if job and job['status'] in ('done', 'failed'):
        break
    time.sleep(0.05)
spent = time.time() - started
equal('a held library fails that file, it does not hang the screen',
      job and job['status'], 'failed')
equal('with a code the screen can act on', job and job.get('code'),
      'library_busy')
check('the English message says what happened and what to do',
      'busy' in (job or {}).get('error', '').lower()
      and 'retry' in (job or {}).get('error', '').lower())
check('the Arabic message says the same',
      u'مشغولة' in (job or {}).get('error_ar', ''))
check('no raw exception is shown to the engineer',
      'OperationalError' not in (job or {}).get('error', '')
      and 'OperationalError' not in (job or {}).get('error_ar', ''))
check('it waited for the busy timeout before giving up, not forever',
      0.5 < spent < 60)
hold.rollback()
hold.close()
busy_httpd.shutdown()
busy_httpd.server_close()
store.BUSY_TIMEOUT_MS = was
shutil.rmtree(short, ignore_errors=True)

section('the screen shows the Arabic message in Arabic')
ui = io.open(os.path.join(ROOT, 'ui', 'app.js'), encoding='utf-8').read()
check('the upload error goes through errorText',
      'errorText(error)' in ui)
check('and errorText prefers the Arabic message when the screen is Arabic',
      "state.lang === 'ar' && error && error.ar" in ui)

connection = store.connect(database)
connection.close()
shutil.rmtree(folder, ignore_errors=True)
raise SystemExit(finish('test_locking.py'))
