# -*- coding: utf-8 -*-
"""The app itself: upload, search, the page image, save, compare, remove."""

import json
import time
import os
import shutil
import tempfile
import threading
import urllib.request

import harness
from harness import check, equal, finish, section

import make_sample
from electra import server

FOLDER = []
HTTPD = []
PORT = [8841]


def start():
    folder = tempfile.mkdtemp(prefix='electra-api-')
    FOLDER.append(folder)
    database = os.path.join(folder, 'app.db')
    files = os.path.join(folder, 'files')
    httpd = server.serve(database, files, '127.0.0.1', PORT[0])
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


def get(path):
    with urllib.request.urlopen(path) as response:
        body = response.read()
        kind = response.headers.get('Content-Type', '')
        if 'json' in kind:
            return json.loads(body.decode('utf-8'))
        return body


def post_json(path, payload):
    request = urllib.request.Request(
        path, data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'}, method='POST')
    with urllib.request.urlopen(request) as response:
        return json.loads(response.read().decode('utf-8'))


def wait_for_job(base, job_id, timeout=180):
    """The upload queues the file; wait until this one has been indexed."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        with urllib.request.urlopen(base + '/api/jobs') as response:
            payload = json.loads(response.read().decode('utf-8'))
        for job in payload['jobs']:
            if job['id'] == job_id:
                if job['status'] in ('done', 'failed'):
                    return job
                break
        time.sleep(0.05)
    raise RuntimeError('the index job did not finish in %ss' % timeout)


def upload(

base, pdf, title='Sample Electrical Code', code='SAMPLE'):
    boundary = '----electra-test-boundary'
    parts = []
    fields = {'title': title, 'code_name': code, 'edition': '2026',
              'publisher': 'Self', 'confidence': 'C'}
    for name, value in fields.items():
        parts.append(('--%s\r\nContent-Disposition: form-data; name="%s"'
                      '\r\n\r\n%s\r\n' % (boundary, name, value)).encode())
    head = ('--%s\r\nContent-Disposition: form-data; name="file";'
            ' filename="%s"\r\nContent-Type: application/pdf\r\n\r\n'
            % (boundary, os.path.basename(pdf))).encode()
    body = b''.join(parts) + head + open(pdf, 'rb').read() + \
        ('\r\n--%s--\r\n' % boundary).encode()
    request = urllib.request.Request(
        base + '/api/upload', data=body,
        headers={'Content-Type': 'multipart/form-data; boundary=%s'
                                 % boundary}, method='POST')
    with urllib.request.urlopen(request) as response:
        queued = json.loads(response.read().decode('utf-8'))
    job = wait_for_job(base, queued['jobs'][0]['id'])
    if job['status'] == 'failed':
        raise ValueError(job.get('error') or 'index failed')
    return {'document': {'pages': job['pages_done'],
                         'clauses': job['clauses'],
                         'document_id': job['document_id'],
                         'ocr_pages': job['ocr_pages'],
                         'guessed': job.get('guessed') or {},
                         'title': job.get('title') or ''},
            'job': job}


def test_the_whole_way_through():
    section('upload, search, open the page, save, compare, remove')
    base = start()
    try:
        folder = FOLDER[0]
        pdf = os.path.join(folder, 'sample.pdf')
        make_sample.build(pdf)

        empty = get(base + '/api/stats')
        equal('the app starts empty', empty['document_count'], 0)

        result = upload(base, pdf)
        equal('four pages indexed', result['document']['pages'], 4)
        check('with clauses', result['document']['clauses'] >= 8)

        stats = get(base + '/api/stats')
        equal('the dashboard counts the document', stats['document_count'], 1)
        equal('and the pages', stats['pages'], 4)

        found = get(base + '/api/search?q=210.52')
        equal('the search answers', found['mode'], 'clause')
        equal('three hits', len(found['hits']), 3)
        hit = found['hits'][1]

        clause = get(base + '/api/clause/%d' % hit['clause_id'])
        equal('the clause opens', clause['number'], '210.52(A)')
        equal('with its printed page', clause['printed_label'], '70-51')
        check('and the boxes for the highlight', len(clause['boxes']) > 0,
              clause['boxes'][:1])

        image = get(base + '/api/page/%d/image?clause=%d'
                    % (hit['page_id'], hit['clause_id']))
        check('the page draws as a PNG', image[:8] == b'\x89PNG\r\n\x1a\n',
              image[:8])
        check('and it is a real image', len(image) > 5000, len(image))

        saved = post_json(base + '/api/save', {'clause_id': hit['clause_id'],
                                               'note': 'check with consultant'})
        equal('saving a reference works', saved['saved'], True)
        listed = get(base + '/api/saved')
        equal('and it is listed', len(listed['saved']), 1)
        equal('with its note', listed['saved'][0]['note'],
              'check with consultant')

        compared = get(base + '/api/compare?q=ampacity')
        equal('the comparison has a column per document',
              len(compared['columns']), 1)
        check('and the column found something',
              compared['columns'][0]['found'],
              compared['columns'][0]['requirements'])

        nothing = get(base + '/api/search?q=transformer%20room')
        equal('a question with no answer returns nothing',
              len(nothing['hits']), 0)

        removed = post_json(base + '/api/documents/1', {})
        equal('the document can be removed', removed['deleted'], 1)
        after = get(base + '/api/stats')
        equal('and the index goes with it', after['pages'], 0)
    finally:
        stop()


def test_a_bad_upload():
    section('what the app refuses')
    base = start()
    try:
        folder = FOLDER[-1]
        not_pdf = os.path.join(folder, 'notes.txt')
        handle = open(not_pdf, 'wb')
        handle.write(b'this is not a pdf')
        handle.close()
        message = ''
        try:
            upload(base, not_pdf)
        except Exception as exc:
            # urllib puts the status line in the exception; the reason the
            # server gave is in the body
            body = b''
            try:
                body = exc.read()
            except Exception:
                body = b''
            message = '%s %s' % (exc, body.decode('utf-8', 'replace'))
        check('a file that is not a PDF is refused', 'PDF' in message, message)
        equal('and nothing was indexed',
              get(base + '/api/stats')['document_count'], 0)
    finally:
        stop()


def test_the_ui_files():
    section('the page the engineer opens')
    base = start()
    try:
        page = get(base + '/').decode('utf-8')
        check('the app page is served', 'ELECTRA CODE' in page, page[:60])
        check('it loads the stylesheet', '/ui/app.css' in page)
        check('and the script', '/ui/app.js' in page)
        css = get(base + '/ui/app.css').decode('utf-8')
        check('the stylesheet is served', '--blue' in css, css[:40])
        script = get(base + '/ui/app.js').decode('utf-8')
        check('the script is served', 'function render' in script)
        diagnostic = get(base + '/api/diagnostic')
        check('the diagnostic names the database',
              'database' in diagnostic, diagnostic)
    finally:
        stop()


def test_the_app_can_be_installed():
    section('install it as an app')
    base = start()
    try:
        import urllib.request as urlrequest
        with urlrequest.urlopen(base + '/manifest.webmanifest') as response:
            manifest = json.loads(response.read().decode('utf-8'))
            content_type = response.headers.get('Content-Type', '')
        check('the manifest is served as a manifest',
              'manifest' in content_type, content_type)
        equal('with a name', manifest['short_name'], 'ELECTRA CODE')
        equal('it opens on its own', manifest['display'], 'standalone')
        check('it starts at the app', manifest['start_url'] == '/',
              manifest['start_url'])
        sizes = [icon['sizes'] for icon in manifest['icons']]
        check('it has a 192 icon', '192x192' in sizes, sizes)
        check('it has a 512 icon', '512x512' in sizes, sizes)
        check('and a maskable one',
              any(icon.get('purpose') == 'maskable'
                  for icon in manifest['icons']), manifest['icons'])

        with urlrequest.urlopen(base + '/sw.js') as response:
            worker = response.read().decode('utf-8')
            allowed = response.headers.get('Service-Worker-Allowed')
        check('the service worker is served from the root',
              'electra-shell' in worker, worker[:40])
        equal('and is allowed the whole app', allowed, '/')
        check('the worker never caches the API',
              "startsWith('/api/')" in worker, worker[:80])

        page = get(base + '/').decode('utf-8')
        check('the page points at the manifest',
              'rel="manifest"' in page, page[:80])
        check('and sets a theme colour', 'theme-color' in page)
        check('and asks for the home screen on iOS',
              'apple-touch-icon' in page)

        for icon in ('icon-192.png', 'icon-512.png', 'apple-touch-icon.png',
                     'icon-maskable-512.png'):
            image = get(base + '/ui/' + icon)
            check('%s is served' % icon, image[:4] == b'\x89PNG', image[:4])
    finally:
        stop()


def test_it_fits_a_phone():
    section('the layout has a phone size')
    base = start()
    try:
        css = get(base + '/ui/app.css').decode('utf-8')
        check('there is a phone breakpoint', '@media (max-width:760px)' in css,
              css[-200:])
        check('the sidebar is replaced by a bottom bar',
              '#mobile-nav' in css and 'position:fixed' in css)
        check('the bottom bar clears the home indicator',
              'safe-area-inset-bottom' in css)
        page = get(base + '/').decode('utf-8')
        check('the page carries the bottom bar', 'id="mobile-nav"' in page)
        check('and a viewport that fits a notch', 'viewport-fit=cover' in page)
        check('and the app can ask to be installed',
              'beforeinstallprompt' in get(base + '/ui/app.js').decode('utf-8'))
    finally:
        stop()


def main():
    test_the_whole_way_through()
    test_the_app_can_be_installed()
    test_it_fits_a_phone()
    test_a_bad_upload()
    test_the_ui_files()
    return finish('api')


if __name__ == '__main__':
    raise SystemExit(main())
