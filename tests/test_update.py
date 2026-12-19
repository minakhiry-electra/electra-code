# -*- coding: utf-8 -*-
"""Updating the app without ever touching the engineer's library."""

import io
import os
import shutil
import tempfile
import time
import zipfile

import harness
from harness import check, equal, finish, section

from electra import update

section('comparing versions')
equal('0.8.0 is a version', update.parse_version('0.8.0'), (0, 8, 0))
equal('a v prefix is tolerated', update.parse_version('v1.2.3'), (1, 2, 3))
equal('a short version is padded', update.parse_version('2.1'), (2, 1, 0))
equal('nonsense sorts lowest', update.parse_version(''), (0, 0, 0))
equal('a newer version is newer', update.is_newer('0.8.0', '0.7.0'), True)
equal('the same version is not newer', update.is_newer('0.7.0', '0.7.0'), False)
equal('an older version is not newer', update.is_newer('0.6.9', '0.7.0'), False)

section('unpacking a release')
def build(entries):
    buffer = io.BytesIO()
    archive = zipfile.ZipFile(buffer, 'w')
    for name, body in entries:
        archive.writestr(name, body)
    archive.close()
    return buffer.getvalue()

root = tempfile.mkdtemp()
payload = build([
    ('run.py', 'print(1)'),
    ('electra/new.py', 'x = 1'),
    ('data/electra.db', 'the library'),
    ('data/files/code.pdf', 'a document'),
    ('../escape.py', 'bad'),
    ('__pycache__/x.pyc', 'junk'),
])
written = update.apply_zip(payload, root)
equal('program files are written', sorted(written['written']),
      ['electra/new.py', 'run.py'])
check('the library is never overwritten',
      not os.path.exists(os.path.join(root, 'data')))
check('an entry that escapes the folder is refused',
      not os.path.exists(os.path.join(os.path.dirname(root), 'escape.py')))
check('compiled junk is skipped',
      not os.path.exists(os.path.join(root, '__pycache__')))
check('the new file is on disk',
      os.path.exists(os.path.join(root, 'electra', 'new.py')))

section('what happens when the release channel is unreachable')
offline = update.check('0.7.0', url='http://127.0.0.1:9/version.json',
                       timeout=1)
equal('an offline machine is not an error, just no update',
      offline['available'], False)
equal('and it says the check did not happen', offline['checked'], False)
check('with the reason kept', offline['error'] != '')
equal('and the current version is untouched', offline['current'], '0.7.0')

section('a downloaded file that is not a zip is refused')
try:
    update.apply('http://127.0.0.1:9/x.zip', root, timeout=1)
    check('an unreachable download raises', False)
except Exception:
    check('an unreachable download raises', True)
try:
    update.apply_zip(b'not a zip', root)
    check('a non-zip payload raises', False)
except Exception:
    check('a non-zip payload raises', True)

section('a live check that no cache can answer')
equal('the timestamp goes on as a query',
      update.fresh_url('https://x/version.json', 123),
      'https://x/version.json?t=123')
equal('an existing query is kept',
      update.fresh_url('https://x/version.json?a=1', 123),
      'https://x/version.json?a=1&t=123')
first_stamp = update.fresh_url('https://x/version.json')
time.sleep(0.003)
check('each call gets its own stamp, so no cache matches twice',
      update.fresh_url('https://x/version.json') != first_stamp)

seen = []
FOLDER2 = tempfile.mkdtemp()
with open(os.path.join(FOLDER2, 'version.json'), 'w') as handle:
    handle.write('{"version": "9.9.9", "zip": "https://example.invalid/x.zip",'
                 ' "notes": "a pretend build"}')
import http.server
import socketserver
import threading


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        seen.append(self.path)
        return http.server.SimpleHTTPRequestHandler.do_GET(self)


handler = lambda *a, **k: Quiet(*a, directory=FOLDER2, **k)
httpd = socketserver.TCPServer(('127.0.0.1', 0), handler)
thread = threading.Thread(target=httpd.serve_forever)
thread.daemon = True
thread.start()
port = httpd.server_address[1]
try:
    live = update.check('0.8.2', url='http://127.0.0.1:%d/version.json' % port,
                        fresh=True)
    equal('the live check reads the file', live['checked'], True)
    equal('and sees the newer version', live['version'], '9.9.9')
    equal('and marks it available', live['available'], True)
    equal('and keeps the notes', live['notes'], 'a pretend build')
    check('and says when it ran', isinstance(live.get('checked_at'), int) and
          live['checked_at'] > 0)
    check('the request carried a timestamp', bool(seen) and '?t=' in seen[-1])
    equal('the plain check is not stamped', update.check(
        '0.8.2', url='http://127.0.0.1:%d/version.json' % port)['fresh'], False)
finally:
    httpd.shutdown()
    httpd.server_close()
    shutil.rmtree(FOLDER2, ignore_errors=True)

section('a live check asks git first, then the raw url')
plan = update.sources(update.VERSION_URL, True)
equal('two places, the api first', len(plan), 2)
check('the api reads the file out of git',
      'api.github.com' in plan[0][0] and 'contents/version.json' in plan[0][0])
equal('and asks for the raw file, not a json wrapper',
      plan[0][1].get('Accept'), 'application/vnd.github.raw')
check('the raw url is the fallback', 'raw.githubusercontent.com' in plan[1][0])
equal('a plain check does not use the api',
      len(update.sources(update.VERSION_URL, False)), 1)

FOLDER3 = tempfile.mkdtemp()
with open(os.path.join(FOLDER3, 'version.json'), 'w') as handle:
    handle.write('{"version": "7.7.7", "zip": "https://example.invalid/y.zip",'
                 ' "notes": "from the fallback"}')
handler3 = lambda *a, **k: Quiet(*a, directory=FOLDER3, **k)
httpd3 = socketserver.TCPServer(('127.0.0.1', 0), handler3)
thread3 = threading.Thread(target=httpd3.serve_forever)
thread3.daemon = True
thread3.start()
good = 'http://127.0.0.1:%d/version.json' % httpd3.server_address[1]
try:
    fallback = update.check('0.8.4', plan=[('http://127.0.0.1:9/dead', {}),
                                           (good, {})])
    equal('a dead first source is not the end', fallback['checked'], True)
    equal('the second source answers', fallback['version'], '7.7.7')
    equal('and the notes come with it', fallback['notes'], 'from the fallback')
    both_dead = update.check('0.8.4', timeout=1,
                             plan=[('http://127.0.0.1:9/dead', {}),
                                   ('http://127.0.0.1:9/also-dead', {})])
    equal('when nothing answers it says so', both_dead['checked'], False)
    check('and keeps the reason', both_dead['error'] != '')
finally:
    httpd3.shutdown()
    httpd3.server_close()
    shutil.rmtree(FOLDER3, ignore_errors=True)

shutil.rmtree(root, ignore_errors=True)
raise SystemExit(finish('test_update.py'))
