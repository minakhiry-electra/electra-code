# -*- coding: utf-8 -*-
"""Updating the app from its own release channel.

The program lives on the engineer's machine, so there is nothing to push to it.
What it can do instead is ask: once at start, and whenever he presses the
button, it reads a small version file from the project's public repository. If
that file names a newer version, the app downloads that release, unpacks it
over itself, and restarts.

Two rules make this safe to leave switched on.

* Only files that belong to the program are replaced. The library lives outside
  the program folder, and any ``data/`` folder inside it is skipped anyway, so
  an update can never touch an indexed document.
* An archive entry that would land outside the program folder is refused. A
  downloaded zip is not trusted to stay where it is put.
"""

import io
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import urllib.request
import zipfile

VERSION_URL = ('https://raw.githubusercontent.com/minakhiry-electra/'
               'electra-code/main/version.json')
# The same file, read out of git rather than off the raw edge cache. That cache
# ignores timestamped URLs and no-cache headers and can serve the previous
# version for minutes after a push, which reads as a broken update.
API_URL = ('https://api.github.com/repos/minakhiry-electra/electra-code/'
           'contents/version.json?ref=main')
PROJECT_URL = 'https://github.com/minakhiry-electra/electra-code'
TIMEOUT = 20
SKIP_TOP = ('data', '.git', '__pycache__', '.venv', 'venv', 'node_modules')


def parse_version(text):
    """'0.8.0' -> (0, 8, 0). Anything unreadable sorts lowest."""
    pieces = []
    for part in str(text or '').strip().split('.'):
        digits = ''.join(ch for ch in part if ch.isdigit())
        pieces.append(int(digits) if digits else 0)
    while len(pieces) < 3:
        pieces.append(0)
    return tuple(pieces[:3])


def is_newer(remote, current):
    return parse_version(remote) > parse_version(current)


def fresh_url(url, stamp=None):
    """The version file with a timestamp on the end, so no cache can answer.

    raw.githubusercontent holds a copy for minutes after a push, and a stale
    answer reads as a broken update, so a live check asks for a URL it has
    never seen before.
    """
    stamp = int(time.time() * 1000) if stamp is None else stamp
    return url + ('&' if '?' in url else '?') + 't=%d' % stamp


def sources(url, fresh, api_url=API_URL):
    """Where to look, in order. A live check asks git first, then the raw URL.

    The API answer comes out of the repository itself, so it cannot be a copy
    left over from a push a minute ago; the raw URL stays as the fallback for
    the day the API is rate limited or unreachable.
    """
    plan = []
    if fresh and api_url and url == VERSION_URL:
        plan.append((api_url, {
            'Accept': 'application/vnd.github.raw',
            'X-GitHub-Api-Version': '2022-11-28',
            'Cache-Control': 'no-cache',
            'User-Agent': 'ElectraCode-updater'}))
    plan.append((fresh_url(url) if fresh else url, {
        'Cache-Control': 'no-cache', 'Pragma': 'no-cache',
        'User-Agent': 'ElectraCode-updater'}))
    return plan


def check(current, url=VERSION_URL, timeout=TIMEOUT, fresh=False,
          api_url=API_URL, plan=None):
    """Read the version file. Never raises: an offline machine is not an error.

    ``fresh`` is what the screen he refreshes uses, and the launch check too,
    so a reload never shows yesterday's answer.
    """
    result = {'checked': True, 'available': False, 'current': current,
              'version': current, 'zip': '', 'notes': '', 'error': '',
              'checked_at': int(time.time() * 1000), 'fresh': bool(fresh),
              'source': ''}
    payload = None
    trouble = None
    for target, headers in (plan if plan is not None
                            else sources(url, fresh, api_url)):
        try:
            request = urllib.request.Request(target, headers=headers)
            with urllib.request.urlopen(request, timeout=timeout) as response:
                payload = json.loads(response.read().decode('utf-8'))
            result['source'] = 'api' if 'api.github.com' in target else 'raw'
            break
        except Exception as exc:
            trouble = exc
    if payload is None:
        result['checked'] = False
        result['error'] = '%s: %s' % (trouble.__class__.__name__, trouble)
        return result
    result['version'] = str(payload.get('version') or current)
    result['zip'] = str(payload.get('zip') or '')
    result['notes'] = str(payload.get('notes') or '')
    result['available'] = bool(result['zip']) and is_newer(
        result['version'], current)
    return result


def _safe_target(root, name):
    """The absolute path a member may be written to, or None if it escapes."""
    target = os.path.realpath(os.path.join(root, name))
    root = os.path.realpath(root)
    if target != root and not target.startswith(root + os.sep):
        return None
    return target


def apply_zip(payload, root, skip_top=SKIP_TOP):
    """Unpack a release over the program folder. Returns what was written."""
    written = []
    skipped = []
    archive = zipfile.ZipFile(io.BytesIO(payload))
    try:
        for member in archive.infolist():
            name = member.filename.replace('\\', '/')
            if member.is_dir():
                continue
            top = name.split('/')[0]
            if top in skip_top:
                skipped.append(name)
                continue
            target = _safe_target(root, name)
            if target is None:
                skipped.append(name)
                continue
            folder = os.path.dirname(target)
            if folder and not os.path.isdir(folder):
                os.makedirs(folder)
            with archive.open(member) as source:
                with open(target, 'wb') as handle:
                    shutil.copyfileobj(source, handle)
            written.append(name)
    finally:
        archive.close()
    return {'written': written, 'skipped': skipped}


def download(url, timeout=60):
    request = urllib.request.Request(url, headers={'User-Agent':
                                                   'ElectraCode-updater'})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def apply(zip_url, root, timeout=60):
    """Download a release and put it in place."""
    payload = download(zip_url, timeout=timeout)
    if payload[:2] != b'PK':
        raise ValueError('the downloaded file is not a zip archive')
    return apply_zip(payload, root)


def restart(delay=1.5):
    """Replace this process with a fresh one, so new code actually runs."""
    def _restart():
        time.sleep(delay)
        try:
            os.execv(sys.executable, [sys.executable] + sys.argv)
        except Exception:
            os._exit(3)
    thread = threading.Thread(target=_restart)
    thread.daemon = True
    thread.start()
