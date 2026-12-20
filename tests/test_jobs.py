# -*- coding: utf-8 -*-
"""The queue: many files, real progress, one failure does not stop the rest."""

import io
import json
import os
import shutil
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

from electra import server, store

FOLDER = []


def build(path, pages, tag='T'):
    document = pymupdf.open()
    for index in range(pages):
        page = document.new_page(width=595, height=842)
        page.insert_text((40, 40), 'TEST DATA - not a real code', fontsize=9,
                         color=(0.7, 0, 0))
        page.insert_text((40, 70), 'Section %d.1 Clearances %s'
                         % (index + 1, tag), fontsize=12)
        y = 96
        for _ in range(10):
            page.insert_text((40, y), 'The clear working space shall be not '
                             'less than %d mm.' % (800 + index), fontsize=9)
            y += 14
        page.insert_text((520, 800), str(index + 1), fontsize=9)
    document.save(path)
    document.close()
    return path


def start():
    folder = tempfile.mkdtemp(prefix='electra-jobs-')
    FOLDER.append(folder)
    httpd = server.serve(os.path.join(folder, 'app.db'),
                         os.path.join(folder, 'files'), '127.0.0.1', 8888)
    thread = threading.Thread(target=httpd.serve_forever)
    thread.daemon = True
    thread.start()
    return 'http://127.0.0.1:8888', httpd


def post_many(base, paths, fields=None):
    boundary = uuid.uuid4().hex
    body = io.BytesIO()
    for key, value in (fields or {}).items():
        body.write(('--%s\r\nContent-Disposition: form-data; name="%s"\r\n\r\n'
                    '%s\r\n' % (boundary, key, value)).encode())
    for path in paths:
        body.write(('--%s\r\nContent-Disposition: form-data; name="file"; '
                    'filename="%s"\r\nContent-Type: application/pdf\r\n\r\n'
                    % (boundary, os.path.basename(path))).encode())
        body.write(open(path, 'rb').read())
        body.write(b'\r\n')
    body.write(('--%s--\r\n' % boundary).encode())
    request = urllib.request.Request(
        base + '/api/upload', data=body.getvalue(),
        headers={'Content-Type': 'multipart/form-data; boundary=%s' % boundary})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.loads(response.read().decode('utf-8'))


def jobs(base):
    with urllib.request.urlopen(base + '/api/jobs', timeout=60) as response:
        return json.loads(response.read().decode('utf-8'))


def wait_all(base, timeout=180):
    deadline = time.time() + timeout
    while time.time() < deadline:
        payload = jobs(base)
        if not payload['active']:
            return payload['jobs']
        time.sleep(0.05)
    return jobs(base)['jobs']


def get_json(url):
    with urllib.request.urlopen(url, timeout=60) as response:
        return json.loads(response.read().decode('utf-8'))


base, httpd = start()
folder = FOLDER[0]

section('ten files go in at once and come out indexed')
paths = [build(os.path.join(folder, 'code-%02d.pdf' % index), 8,
               'T%d' % index) for index in range(10)]
answer = post_many(base, paths, {'code_name': 'BATCH'})
equal('every file got a job', len(answer['jobs']), 10)
equal('and they start queued', set(job['status'] for job in answer['jobs']),
      set(['queued']))
started = time.time()
finished = wait_all(base)
spent = time.time() - started
equal('all ten finished', [job['status'] for job in finished],
      ['done'] * 10)
equal('every page of every file was read',
      sum(job['pages_done'] for job in finished), 80)
check('and every clause written',
      sum(job['clauses'] for job in finished) >= 80)
check('the whole batch took a sane time', spent < 60)
print('    ten files, 80 pages: %.1fs' % spent)

section('progress is real work, not a timer')
big = build(os.path.join(folder, 'big.pdf'), 300, 'BIG')
post_many(base, [big], {'code_name': 'BIG'})
seen = []
deadline = time.time() + 120
while time.time() < deadline:
    payload = jobs(base)
    for job in payload['jobs']:
        if job['name'].startswith('big'):
            seen.append((job['stage'], job['pages_done'], job['pages_total'],
                         job['clauses']))
    if not payload['active']:
        break
    time.sleep(0.05)
stages = [entry[0] for entry in seen]
check('the reading stage is reported', 'reading' in stages)
check('the indexing stage is reported', 'indexing' in stages)
counts = [(done, total) for stage, done, total, _ in seen if total]
check('the counts move through the file',
      len(set(done for done, _ in counts)) > 3)
check('and the total is the real page count',
      all(total == 300 for _, total in counts))

section('a search answers while a big file is still indexing')
big2 = build(os.path.join(folder, 'big2.pdf'), 1200, 'BIG2')
big3 = build(os.path.join(folder, 'big3.pdf'), 1200, 'BIG3')
big4 = build(os.path.join(folder, 'big4.pdf'), 1200, 'BIG4')
post_many(base, [big2, big3, big4], {'code_name': 'BIG2'})
before = get_json(base + '/api/search?q=clearance')
check('the search answered during the index', isinstance(before.get('hits'), list))
check('and it found the books already indexed', len(before['hits']) > 0)
payload = jobs(base)
check('while the queue was still working', payload['active'])
progress = [job for job in payload['jobs'] if job['name'].startswith('big')]
check('and a job was still being worked on',
      any(job['status'] in ('reading', 'indexing', 'queued')
          for job in progress))
wait_all(base)

section('one bad file does not stop the queue')
good = build(os.path.join(folder, 'good.pdf'), 6, 'GOOD')
good2 = build(os.path.join(folder, 'good2.pdf'), 6, 'GOOD2')
broken = os.path.join(folder, 'broken.pdf')
open(broken, 'wb').write(b'this is not a PDF at all')
answer = post_many(base, [good, broken, good2])
equal('three jobs went in', len(answer['jobs']), 3)
mine = set(job['id'] for job in answer['jobs'])
finished = [job for job in wait_all(base) if job['id'] in mine]
statuses = [job['status'] for job in finished]
equal('the good ones finished', statuses.count('done'), 2)
equal('the bad one failed on its own', statuses.count('failed'), 1)
bad = [job for job in finished if job['status'] == 'failed'][0]
check('and it says why', bool(bad.get('error')))
check('in both languages', bool(bad.get('error_ar')))
check('a failed file is not left looking complete',
      bad['pages_done'] == 0)

section('a failed file can be retried on its own')
with urllib.request.urlopen(urllib.request.Request(
        base + '/api/jobs/' + bad['id'] + '/retry', data=b'{}',
        headers={'Content-Type': 'application/json'}), timeout=60) as response:
    again = json.loads(response.read().decode('utf-8'))
equal('the retry re-queues that file', again['job']['status'], 'queued')
equal('and only that file', again['job']['id'], bad['id'])
finished = wait_all(base)
retried = [job for job in finished if job['id'] == bad['id']][0]
equal('it fails again, because the file is still not a PDF',
      retried['status'], 'failed')

section('the library kept every finished document')
connection = store.connect(os.path.join(folder, 'app.db'))
documents = connection.execute('SELECT count(*) FROM documents').fetchone()[0]
equal('all the good documents are there', documents, 10 + 1 + 3 + 2)
equal('and none is half-indexed', connection.execute(
    'SELECT count(*) FROM documents WHERE status != ?',
    ('indexed',)).fetchone()[0], 0)
connection.close()

httpd.shutdown()
httpd.server_close()
for item in FOLDER:
    shutil.rmtree(item, ignore_errors=True)
raise SystemExit(finish('test_jobs.py'))
