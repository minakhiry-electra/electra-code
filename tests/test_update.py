# -*- coding: utf-8 -*-
"""Updating the app without ever touching the engineer's library."""

import io
import os
import shutil
import tempfile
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

shutil.rmtree(root, ignore_errors=True)
raise SystemExit(finish('test_update.py'))
