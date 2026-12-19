# -*- coding: utf-8 -*-
"""The changelog the app shows on its own screen.

It has to read with no network, so it is parsed off disk; and it has to keep
both languages, because the screen switches with the interface.
"""

import json
import os
import shutil
import tempfile
import threading
import urllib.request

import harness
from harness import check, equal, finish, section

from electra import server

SAMPLE = u"""# Changelog

Intro text that is not part of any version.

## 0.9.0

- en: A newer thing.
- ar: حاجة أحدث.

## 0.8.1 | نسخة عربية

- en: First English line.
- ar: أول سطر عربي.
- en: Second English line.
- ar: تاني سطر عربي.

## 0.4.0 and earlier | وأقدم من 0.4.0

- en: The first builds.
- ar: أول نسخ.
"""

FOLDER = []
HTTPD = []
PORT = [8847]


def start():
    folder = tempfile.mkdtemp(prefix='electra-changelog-')
    FOLDER.append(folder)
    httpd = server.serve(os.path.join(folder, 'app.db'),
                         os.path.join(folder, 'files'), '127.0.0.1', PORT[0])
    thread = threading.Thread(target=httpd.serve_forever)
    thread.daemon = True
    thread.start()
    HTTPD.append(httpd)
    return 'http://127.0.0.1:%d' % PORT[0]


def stop():
    for httpd in HTTPD:
        httpd.shutdown()
        httpd.server_close()
    for folder in FOLDER:
        shutil.rmtree(folder, ignore_errors=True)


folder = tempfile.mkdtemp(prefix='electra-changelog-file-')
path = os.path.join(folder, 'CHANGELOG.md')
with open(path, 'w', encoding='utf-8') as handle:
    handle.write(SAMPLE)

section('reading the file')
versions = server.read_changelog(path)
equal('every version is there, newest first',
      [entry['version'] for entry in versions],
      ['0.9.0', '0.8.1', '0.4.0 and earlier'])
equal('the Arabic label after the bar is kept',
      versions[1]['label_ar'], u'نسخة عربية')
equal('a version without a bar has no Arabic label',
      versions[0]['label_ar'], '')
equal('the two languages are paired, in order',
      versions[1]['items'],
      [{'en': 'First English line.', 'ar': u'أول سطر عربي.'},
       {'en': 'Second English line.', 'ar': u'تاني سطر عربي.'}])
equal('the intro text is not a version', len(versions), 3)
equal('an Arabic-only line still lands somewhere',
      server.read_changelog(path)[0]['items'][0]['ar'], u'حاجة أحدث.')

section('a missing or broken file')
equal('a missing file is an empty list, not a crash',
      server.read_changelog(os.path.join(folder, 'nope.md')), [])
broken = os.path.join(folder, 'broken.md')
with open(broken, 'w', encoding='utf-8') as handle:
    handle.write('no headings at all\n- en: stray\n')
equal('a file with no versions is an empty list',
      server.read_changelog(broken), [])

section('the endpoint the screen calls')
base = start()
try:
    with urllib.request.urlopen(base + '/api/changelog') as response:
        payload = json.loads(response.read().decode('utf-8'))
    check('it answers', isinstance(payload, dict))
    check('it names the running version', bool(payload.get('current')))
    check('it carries the versions', len(payload.get('versions') or []) >= 5)
    first = (payload.get('versions') or [{}])[0]
    check('the running version is the first entry',
          first.get('version') == payload.get('current'))
    check('the first entry has both languages',
          all(item.get('en') and item.get('ar')
              for item in first.get('items') or []))
finally:
    stop()
    shutil.rmtree(folder, ignore_errors=True)

raise SystemExit(finish('test_changelog.py'))
