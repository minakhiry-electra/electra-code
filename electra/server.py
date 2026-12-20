# -*- coding: utf-8 -*-
"""The local web app: the API, the upload, and the page images.

Standard library only, plus PyMuPDF for reading PDFs. The engineer runs one
command and opens a browser; nothing leaves the machine.
"""

import base64
import json
import mimetypes
import os
import re
import sqlite3
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from electra import align
from electra import assistant
from electra import ingest
from electra import jobs
from electra import lan
from electra import qr
from electra import render
from electra import search
from electra import store
from electra import taxonomy
from electra import update
from electra import systems as systems_module
from electra import visual

from electra import __version__

HERE = os.path.dirname(os.path.abspath(__file__))
PROGRAM_ROOT = os.path.dirname(HERE)
UI = os.path.join(os.path.dirname(HERE), 'ui')

MAX_UPLOAD = 400 * 1024 * 1024

CHANGELOG = os.path.join(PROGRAM_ROOT, 'CHANGELOG.md')


def read_changelog(path=CHANGELOG):
    """CHANGELOG.md -> a list of versions, newest first, both languages.

    The file ships inside the program folder, so the screen that reads it
    works with no network. The shape it expects is one "## version" heading
    per release, an optional Arabic label after a bar, and bullets written
    "- en: ..." / "- ar: ...".
    """
    versions = []
    try:
        with open(path, encoding='utf-8') as handle:
            lines = handle.read().splitlines()
    except Exception:
        return versions
    current = None
    for raw in lines:
        line = raw.strip()
        if line.startswith('## '):
            title = line[3:].strip()
            label_en, _, label_ar = title.partition('|')
            current = {'version': label_en.strip(),
                       'label_ar': label_ar.strip(),
                       'items': []}
            versions.append(current)
            continue
        if current is None or not line.startswith('- '):
            continue
        body = line[2:].strip()
        prefix = body[:3].lower()
        if prefix == 'en:':
            current['items'].append({'en': body[3:].strip(), 'ar': ''})
        elif prefix == 'ar:':
            text = body[3:].strip()
            if current['items'] and not current['items'][-1]['ar']:
                current['items'][-1]['ar'] = text
            else:
                current['items'].append({'en': '', 'ar': text})
    return versions


class App(object):
    def __init__(self, database, files_dir):
        self.database = database
        self.files_dir = files_dir
        if not os.path.isdir(files_dir):
            os.makedirs(files_dir)
        # a library indexed before systems existed is filed once, here
        connection = store.connect(database)
        try:
            store.backfill_systems(connection)
        finally:
            connection.close()
        self.jobs = jobs.Queue(database, files_dir)

    def connection(self):
        return store.connect(self.database)


# ------------------------------------------------------------------ helpers

def remember_search(connection, text, results):
    """Keep the search history, but never let it fail a search.

    This is the one write on a read path: during a long upload it must wait its
    turn quietly, and if the library is held by another program it is dropped
    rather than shown to the engineer as an error.
    """
    try:
        with store.writing():
            connection.execute(
                'INSERT INTO search_history (query, results, created_at)'
                " VALUES (?, ?, datetime('now'))", (text, results))
            connection.commit()
    except sqlite3.OperationalError:
        try:
            connection.rollback()
        except sqlite3.Error:
            pass


def safe_name(name):
    body = os.path.basename(name or 'document.pdf')
    body = re.sub(r'[^A-Za-z0-9._\- ]+', '_', body)
    return body or 'document.pdf'


def parse_multipart(body, boundary):
    """{field: (filename, bytes)} from a multipart/form-data body."""
    fields = {}
    marker = b'--' + boundary
    for chunk in body.split(marker):
        if not chunk or chunk in (b'--\r\n', b'--'):
            continue
        if chunk.startswith(b'\r\n'):
            chunk = chunk[2:]
        if chunk.endswith(b'\r\n'):
            chunk = chunk[:-2]
        head, _, payload = chunk.partition(b'\r\n\r\n')
        headers = {}
        for line in head.split(b'\r\n'):
            if b':' not in line:
                continue
            key, _, value = line.partition(b':')
            headers[key.strip().lower().decode('latin-1')] = \
                value.strip().decode('latin-1')
        disposition = headers.get('content-disposition', '')
        name = re.search(r'name="([^"]*)"', disposition)
        filename = re.search(r'filename="([^"]*)"', disposition)
        if name is None:
            continue
        key = name.group(1)
        entry = (filename.group(1) if filename else None, payload)
        if key == 'file':
            # many files at once is the normal case now
            fields.setdefault('file', [])
            if not isinstance(fields['file'], list):
                fields['file'] = [fields['file']]
            fields['file'].append(entry)
        else:
            fields[key] = entry
    return fields


# ------------------------------------------------------------------ handler

class Handler(BaseHTTPRequestHandler):
    server_version = 'ElectraCode/0.1'
    app = None

    def log_message(self, fmt, *args):
        pass

    # ------------------------------------------------------------ answers

    def send_json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, path, content_type=None):
        if not os.path.exists(path):
            self.send_json({'error': 'not found'}, 404)
            return
        body = open(path, 'rb').read()
        self.send_response(200)
        self.send_header('Content-Type', content_type
                         or mimetypes.guess_type(path)[0] or
                         'application/octet-stream')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def send_service_worker(self):
        path = os.path.join(UI, 'sw.js')
        if not os.path.exists(path):
            self.send_json({'error': 'not found'}, 404)
            return
        body = open(path, 'rb').read()
        self.send_response(200)
        self.send_header('Content-Type', 'application/javascript')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Service-Worker-Allowed', '/')
        self.send_header('Cache-Control', 'no-cache')
        self.end_headers()
        self.wfile.write(body)

    def fail(self, message, status=400, code=None, arabic=None):
        """Say what went wrong, in both languages when it matters."""
        payload = {'error': message}
        if code:
            payload['code'] = code
        if arabic:
            payload['error_ar'] = arabic
        self.send_json(payload, status)

    def fail_busy(self, waited=None):
        """The library was busy: say so, with the wait and the retry."""
        seconds = int(waited if waited else store.BUSY_TIMEOUT_SECONDS)
        self.fail(
            'The library was busy with another write and did not free up '
            'within %d seconds, so nothing was added. Nothing was lost and '
            'nothing was half-written. Press upload again: it goes through '
            'once the other write finishes.' % seconds,
            503, code='library_busy',
            arabic=u'المكتبة كانت مشغولة بكتابة تانية ومسابتش في خلال %d ثانية، '
                   u'فحاجة ماتضافتش. مفيش حاجة ضاعت ومفيش حاجة اتكتبت نصها. '
                   u'دوس ارفع تاني: هتعدي أول ما الكتابة التانية تخلص.'
                   % seconds)

    # ------------------------------------------------------------- routes

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        route = parsed.path
        query = urllib.parse.parse_qs(parsed.query)
        try:
            if route in ('/', '/index.html'):
                self.send_file(os.path.join(UI, 'index.html'), 'text/html')
                return
            if route.startswith('/ui/'):
                self.send_file(os.path.join(UI, route[4:]))
                return
            if route == '/manifest.webmanifest':
                self.send_file(os.path.join(UI, 'manifest.webmanifest'),
                               'application/manifest+json')
                return
            if route == '/sw.js':
                # served from the root so its scope covers the whole app
                self.send_service_worker()
                return
            if route == '/api/stats':
                connection = self.app.connection()
                try:
                    payload = store.stats(connection)
                    payload['version'] = __version__
                    payload['library'] = self.app.files_dir
                    payload['ocr'] = ingest.ocr_available()
                    payload['document_count'] = payload.pop('documents')
                    payload['documents'] = store.list_documents(connection)
                    self.send_json(payload)
                finally:
                    connection.close()
                return
            if route == '/api/documents':
                connection = self.app.connection()
                try:
                    self.send_json({'documents': store.list_documents(connection)})
                finally:
                    connection.close()
                return
            if route == '/api/search':
                self.api_search(query)
                return
            if route.startswith('/api/clause/'):
                self.api_clause(int(route.rsplit('/', 1)[-1]))
                return
            if route.startswith('/api/page/'):
                self.api_page(route, query)
                return
            if route == '/api/saved':
                self.api_saved(query)
                return
            if route.startswith('/api/saved/') and route.endswith('/image'):
                self.api_saved_image(route)
                return
            if route == '/api/systems':
                self.api_systems()
                return
            if route == '/api/insights':
                self.api_insights()
                return
            if route == '/api/update':
                self.api_update(query)
                return
            if route == '/api/jobs':
                self.api_jobs()
                return
            if route == '/api/align':
                self.api_align(query)
                return
            if route == '/api/changelog':
                self.api_changelog()
                return
            if route == '/api/lan':
                self.api_lan()
                return
            if route == '/api/lan/qr.png':
                self.api_lan_qr(query)
                return
            if route.startswith('/api/system/'):
                self.api_system(route.rsplit('/', 1)[-1])
                return
            if route == '/api/visual/table':
                self.api_visual(query, 'requirements')
                return
            if route == '/api/visual/checklist':
                self.api_visual(query, 'checklist')
                return
            if route == '/api/visual/compare':
                self.api_visual_compare(query)
                return
            if route == '/api/media':
                self.api_media_list(query)
                return
            if route == '/api/compare':
                self.api_compare(query)
                return
            if route == '/api/diagnostic':
                self.send_json(self.diagnostic())
                return
            self.fail('no such route', 404)
        except sqlite3.OperationalError as exc:
            if store.is_locked(exc):
                self.fail_busy()
            else:
                self.fail('the library could not be written: %s' % exc, 500)
        except Exception as exc:                       # pragma: no cover
            self.fail('%s: %s' % (exc.__class__.__name__, exc), 500)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        route = parsed.path
        try:
            if route == '/api/upload':
                self.api_upload()
                return
            if route == '/api/jobs':
                self.api_jobs()
                return
            if route.startswith('/api/jobs/') and route.endswith('/retry'):
                self.api_job_retry(route.split('/')[3])
                return
            if route == '/api/save':
                self.api_save()
                return
            if route == '/api/saved':
                self.api_save()
                return
            if route.startswith('/api/saved/') and route.endswith('/delete'):
                self.api_saved_delete(route)
                return
            if route == '/api/ask':
                self.api_ask()
                return
            if route == '/api/update/apply':
                self.api_update_apply()
                return
            if route == '/api/lan/toggle':
                self.api_lan_toggle()
                return
            if route == '/api/media':
                self.api_media_add()
                return
            if route.startswith('/api/documents/'):
                document_id = int(route.rsplit('/', 1)[-1])
                connection = self.app.connection()
                try:
                    with store.writing():
                        store.delete_document(connection, document_id)
                finally:
                    connection.close()
                self.send_json({'deleted': document_id})
                return
            self.fail('no such route', 404)
        except Exception as exc:                       # pragma: no cover
            self.fail('%s: %s' % (exc.__class__.__name__, exc), 500)

    def do_DELETE(self):
        self.do_POST()

    # -------------------------------------------------------------- parts

    def api_upload(self):
        """Take the files, put them on disk, and queue them. Answer at once."""
        length = int(self.headers.get('Content-Length') or 0)
        if length <= 0:
            self.fail('empty upload')
            return
        if length > MAX_UPLOAD:
            self.fail('that file is larger than the 400 MB limit', 413)
            return
        content_type = self.headers.get('Content-Type') or ''
        boundary = None
        for piece in content_type.split(';'):
            piece = piece.strip()
            if piece.startswith('boundary='):
                boundary = piece.split('=', 1)[1].strip('"')
        if not boundary:
            self.fail('expected a multipart upload')
            return
        body = self.rfile.read(length)
        parsed = parse_multipart(body, boundary.encode('latin-1'))
        parts = parsed.get('file') or []
        if isinstance(parts, tuple):
            parts = [parts]
        parts = [part for part in parts if part[1]]
        if not parts:
            self.fail('no file in the upload')
            return

        def value(name, default=''):
            found = parsed.get(name)
            if not found or not isinstance(found, tuple) or found[1] is None:
                return default
            try:
                return found[1].decode('utf-8').strip() or default
            except Exception:
                return default

        refused = []
        saved = []
        for filename, payload in parts:
            if not filename.lower().endswith('.pdf'):
                refused.append(filename)
                continue
            stored = safe_name(filename)
            target = os.path.join(self.app.files_dir, stored)
            counter = 1
            while os.path.exists(target):
                root, extension = os.path.splitext(stored)
                target = os.path.join(self.app.files_dir,
                                      '%s-%d%s' % (root, counter, extension))
                counter += 1
            handle = open(target, 'wb')
            try:
                handle.write(payload)
            finally:
                handle.close()
            saved.append((target, filename))

        if not saved:
            self.fail('only PDF files can be indexed. A .docx or a scan needs '
                      'converting to a PDF with a text layer first.')
            return

        fields = {
            'title': value('title'),
            'code_name': value('code_name'),
            'publisher': value('publisher'),
            'edition': value('edition'),
            'year': value('year'),
            'language': value('language'),
            'source_url': value('source_url'),
            'access_rights': value('access_rights', 'user-provided'),
            'confidence': value('confidence', 'C'),
        }
        if len(saved) > 1:
            fields['title'] = ''          # a batch takes its names from files
        queued = self.app.jobs.submit(saved, fields)
        self.send_json({'jobs': queued, 'queued': len(queued),
                        'refused': refused})

    def api_jobs(self):
        payload = {'jobs': self.app.jobs.list(),
                   'active': self.app.jobs.active()}
        self.send_json(payload)

    def api_job_retry(self, job_id):
        job = self.app.jobs.retry(job_id)
        if job is None:
            self.fail('that file is not finished or does not exist', 404)
            return
        self.send_json({'job': job})

    def api_search(self, query):
        text = (query.get('q') or [''])[0]
        documents = []
        for value in (query.get('docs') or [''])[0].split(','):
            value = value.strip()
            if value.isdigit():
                documents.append(int(value))
        kinds = [value for value in
                 (query.get('kind') or [''])[0].split(',') if value]
        limit = int((query.get('limit') or ['25'])[0])
        widen = (query.get('widen') or ['0'])[0] in ('1', 'true', 'yes')
        connection = self.app.connection()
        try:
            result = search.search(connection, text, documents, kinds, limit,
                                   allow_widened=widen)
            if text:
                remember_search(connection, text, len(result['hits']))
        finally:
            connection.close()
        self.send_json(result)

    def api_clause(self, clause_id):
        connection = self.app.connection()
        try:
            row = connection.execute(
                'SELECT c.*, p.pdf_index, p.printed_label, p.width, p.height,'
                ' p.text AS page_text, d.title AS document_title,'
                ' d.code_name, d.edition, d.year, d.publisher, d.confidence,'
                ' d.source_url, d.access_rights'
                ' FROM clauses c JOIN pages p ON p.id = c.page_id'
                ' JOIN documents d ON d.id = c.document_id'
                ' WHERE c.id = ?', (clause_id,)).fetchone()
        finally:
            connection.close()
        if row is None:
            self.fail('no such clause', 404)
            return
        payload = dict(row)
        payload['boxes'] = render.parse_boxes(payload.get('boxes'))
        try:
            other = self.app.connection()
            try:
                with store.writing():
                    store.record_open(other, clause_id)
            finally:
                other.close()
        except Exception:
            pass
        payload['citation'] = search.citation(payload)
        self.send_json(payload)

    def api_page(self, route, query):
        pieces = route.split('/')
        page_id = int(pieces[3])
        wants_image = len(pieces) > 4 and pieces[4] == 'image'
        connection = self.app.connection()
        try:
            page = store.page_for(connection, page_id)
            if page is None:
                self.fail('no such page', 404)
                return
            document = store.get_document(connection, page['document_id'])
            boxes = []
            clause_id = (query.get('clause') or [''])[0]
            if clause_id.isdigit():
                row = connection.execute(
                    'SELECT boxes FROM clauses WHERE id = ?',
                    (int(clause_id),)).fetchone()
                if row is not None:
                    boxes = render.parse_boxes(row['boxes'])
            if not wants_image:
                payload = dict(page)
                payload['document'] = document
                payload['boxes'] = boxes
                self.send_json(payload)
                return
        finally:
            connection.close()
        if document is None:
            self.fail('that document is gone', 404)
            return
        try:
            image = render.page_png(document['file_path'], page['pdf_index'],
                                    boxes)
        except Exception as exc:
            self.fail('the page could not be drawn: %s' % exc, 500)
            return
        self.send_response(200)
        self.send_header('Content-Type', 'image/png')
        self.send_header('Content-Length', str(len(image)))
        self.send_header('Cache-Control', 'max-age=300')
        self.end_headers()
        self.wfile.write(image)

    def api_save(self):
        """Keep a clause, a highlight, a note or a screenshot."""
        length = int(self.headers.get('Content-Length') or 0)
        payload = json.loads(self.rfile.read(length).decode('utf-8') or '{}')
        kind = (payload.get('kind') or 'star').strip()
        if kind not in store.SAVED_KINDS:
            kind = 'star'
        clause_id = payload.get('clause_id')
        clause_id = int(clause_id) if clause_id else None
        note = (payload.get('note') or '').strip()
        quote = (payload.get('quote') or '').strip()
        title = (payload.get('title') or '').strip()
        tags = (payload.get('tags') or '').strip()
        box = payload.get('box') or None
        page_id = payload.get('page_id')
        document_id = payload.get('document_id')

        connection = self.app.connection()
        try:
            page = None
            if clause_id:
                row = connection.execute(
                    'SELECT document_id, page_id, number, title, boxes'
                    ' FROM clauses WHERE id = ?', (clause_id,)).fetchone()
                if row is None:
                    self.fail('no such clause', 404)
                    return
                document_id = row['document_id']
                page_id = page_id or row['page_id']
                title = title or ' '.join(
                    [part for part in (row['number'], row['title']) if part])
                if not box:
                    boxes = render.parse_boxes(row['boxes'])
                    if boxes:
                        box = [boxes[0][0], boxes[0][1],
                               boxes[0][2], boxes[0][3]]
            if not clause_id and not page_id and kind != 'comparison':
                self.fail('nothing to save')
                return
            page = store.page_for(connection, int(page_id)) if page_id else None
            document = store.get_document(connection, document_id) \
                if document_id else None

            image_path = ''
            if kind == 'screenshot' and page is not None and document:
                image_path = self.write_screenshot(
                    document, page, clause_id, box)

            with store.writing():
                saved_id = store.add_saved(
                    connection, kind=kind, clause_id=clause_id,
                    document_id=document_id, page_id=page_id, quote=quote,
                    note=note, title=title, tags=tags, box=box,
                    image_path=image_path)
        finally:
            connection.close()
        self.send_json({'saved': True, 'id': saved_id, 'kind': kind,
                        'image': ('/api/saved/%d/image' % saved_id)
                        if image_path else ''})

    def write_screenshot(self, document, page, clause_id, box):
        """A crop of the page around the highlighted lines, kept on disk."""
        folder = os.path.join(self.app.files_dir, 'shots')
        if not os.path.isdir(folder):
            os.makedirs(folder)
        boxes = []
        if box:
            boxes = [[box[0], box[1], box[2], box[3]]]
        try:
            png = render.page_png(document['file_path'], page['pdf_index'],
                                  boxes)
            png = visual.crop_to_boxes(png, boxes)
        except Exception:
            return ''
        name = 'shot-%d-%d-%s.png' % (document['id'], page['id'],
                                      abs(hash((clause_id, str(box)))) % 10 ** 8)
        target = os.path.join(folder, name)
        handle = open(target, 'wb')
        try:
            handle.write(png)
        finally:
            handle.close()
        return target

    def api_saved(self, query=None):
        kind = ((query or {}).get('kind') or [''])[0] or None
        if kind and kind not in store.SAVED_KINDS:
            kind = None
        connection = self.app.connection()
        try:
            self.send_json({'saved': store.list_saved(connection, kind),
                            'kinds': list(store.SAVED_KINDS)})
        finally:
            connection.close()

    def api_saved_delete(self, route):
        pieces = route.split('/')
        saved_id = int(pieces[3])
        connection = self.app.connection()
        try:
            with store.writing():
                removed = store.delete_saved(connection, saved_id)
        finally:
            connection.close()
        if removed is None:
            self.fail('no such saved item', 404)
            return
        self.send_json({'deleted': saved_id})

    def api_saved_image(self, route):
        pieces = route.split('/')
        saved_id = int(pieces[3])
        connection = self.app.connection()
        try:
            row = connection.execute(
                'SELECT image_path FROM saved_references WHERE id = ?',
                (saved_id,)).fetchone()
        finally:
            connection.close()
        if row is None or not row['image_path']:
            self.fail('no image for that saved item', 404)
            return
        self.send_file(row['image_path'], 'image/png')

    def api_align(self, query=None):
        """Two codes, requirement by requirement, out of the taxonomy.

        ``left`` and ``right`` name the two codes the engineer picked at the top
        of the comparison. Without them the library's own order is used, so the
        screen always opens on a real comparison rather than on nothing.
        """
        query = query or {}
        chosen = []
        for side in ('left', 'right'):
            value = (query.get(side) or [u''])[0].strip()
            if value and value not in chosen:
                chosen.append(value)
        connection = self.app.connection()
        try:
            payload = align.build(connection,
                                  document_ids=chosen or None)
        finally:
            connection.close()
        self.send_json(payload)

    def api_lan(self):
        """Is the phone door open, and on which addresses?"""
        share = getattr(Handler, 'share', None)
        if share is None:
            self.send_json({'enabled': False, 'addresses': [], 'network': False,
                            'port': lan.DEFAULT_PORT})
            return
        payload = share.state()
        payload['port'] = share.port
        self.send_json(payload)

    def api_lan_toggle(self):
        """Open or close the phone door. Never remembered past this process."""
        length = int(self.headers.get('Content-Length') or 0)
        payload = {}
        if length:
            try:
                payload = json.loads(self.rfile.read(length).decode('utf-8'))
            except Exception:
                payload = {}
        share = getattr(Handler, 'share', None)
        if share is None:
            self.fail('this copy of the app has no phone door', 500)
            return
        want = bool(payload.get('enabled'))
        if want and not share.enabled:
            try:
                share.start()
            except OSError as exc:
                self.fail('there is no network address to open: %s' % exc, 400)
                return
        elif not want and share.enabled:
            share.stop()
        answer = share.state()
        answer['port'] = share.port
        self.send_json(answer)

    def api_lan_qr(self, query):
        """The address as a QR code, drawn here, so no internet is involved."""
        text = (query.get('u') or [''])[0].strip()
        if not text or len(text) > 300 or not text.startswith(('http://',
                                                              'https://')):
            self.fail('that is not an address to draw', 400)
            return
        body = qr.png_bytes(qr.matrix(text))
        self.send_response(200)
        self.send_header('Content-Type', 'image/png')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def api_changelog(self):
        """The changelog, straight off disk: it has to work offline."""
        self.send_json({'current': __version__,
                        'versions': read_changelog()})

    def api_update(self, query=None):
        """Is there a newer release?

        Cached for half an hour, so a busy day is one request; ``?fresh=1``
        is the screen he refreshes, and it always asks the repository.
        """
        fresh = bool(query and query.get('fresh'))
        now = time.time()
        cached = getattr(Handler, '_update_cache', None)
        if not fresh and cached and now - cached[0] < 1800:
            self.send_json(cached[1])
            return
        result = update.check(__version__, fresh=fresh)
        Handler._update_cache = (now, result)
        self.send_json(result)

    def api_update_apply(self):
        length = int(self.headers.get('Content-Length') or 0)
        payload = {}
        if length:
            try:
                payload = json.loads(self.rfile.read(length).decode('utf-8'))
            except Exception:
                payload = {}
        result = update.check(__version__)
        if not result.get('available'):
            self.send_json({'updated': False, 'reason': 'already current',
                            'version': __version__})
            return
        try:
            written = update.apply(result['zip'], PROGRAM_ROOT)
        except Exception as exc:
            self.fail('the update could not be applied: %s' % exc, 500)
            return
        Handler._update_cache = None
        self.send_json({'updated': True, 'from': __version__,
                        'to': result['version'],
                        'files': len(written['written']),
                        'restarting': True})
        if payload.get('restart', True):
            update.restart()

    def api_insights(self):
        connection = self.app.connection()
        try:
            payload = {
                'top_clauses': store.top_clauses(connection),
                'top_searches': store.top_searches(connection),
                'systems': store.system_counts(connection),
            }
        finally:
            connection.close()
        self.send_json(payload)

    def api_systems(self):
        connection = self.app.connection()
        try:
            payload = store.system_counts(connection)
        finally:
            connection.close()
        self.send_json({'systems': payload})

    def api_system(self, key):
        connection = self.app.connection()
        try:
            rows = store.clauses_in_system(connection, key)
        finally:
            connection.close()
        items = []
        for row in rows:
            level, label = assistant.classify_requirement(
                row.get('body') or row.get('title') or '')
            row['level'] = level
            row['level_label'] = label
            row['systems'] = systems_module.split(row.get('systems'))
            row['citation'] = search.citation(row)
            row['boxes'] = render.parse_boxes(row.get('boxes'))
            items.append(row)
        area = taxonomy.by_key(key) or {}
        self.send_json({
            'key': key,
            'name': systems_module.title_for(key),
            'name_ar': systems_module.arabic_for(key),
            'phase_name': taxonomy.phase_name(area.get('phase', '')),
            'fileable': area.get('fileable', True),
            'subtopics': area.get('subtopics', []),
            'questions': area.get('questions', []),
            'checks': area.get('checks', []),
            'source': area.get('source', ''),
            'clauses': items,
        })

    def api_ask(self):
        length = int(self.headers.get('Content-Length') or 0)
        payload = json.loads(self.rfile.read(length).decode('utf-8') or '{}')
        question = (payload.get('question') or '').strip()
        system = payload.get('system') or None
        documents = []
        for value in (payload.get('documents') or []):
            try:
                documents.append(int(value))
            except (TypeError, ValueError):
                pass
        connection = self.app.connection()
        try:
            answer = assistant.ask(connection, question, documents, system)
            if question:
                remember_search(connection, question,
                                len(answer.get('requirements') or []))
        finally:
            connection.close()
        answer['table_url'] = ('/api/visual/table?q=%s'
                               % urllib.parse.quote(question))
        answer['checklist_url'] = ('/api/visual/checklist?q=%s'
                                   % urllib.parse.quote(question))
        self.send_json(answer)

    def api_visual(self, query, kind):
        question = (query.get('q') or [''])[0].strip()
        wanted = []
        for value in (query.get('ids') or [''])[0].split(','):
            if value.strip().isdigit():
                wanted.append(int(value.strip()))
        connection = self.app.connection()
        try:
            answer = assistant.ask(connection, question or 'all requirements',
                                   limit=14)
        finally:
            connection.close()
        requirements = answer.get('requirements') or []
        if wanted:
            requirements = [item for item in requirements
                            if item.get('clause_id') in wanted]
        if kind == 'checklist':
            items = answer.get('checklist') or []
            if wanted:
                items = [item for item in items
                         if item.get('clause_id') in wanted]
            image = visual.checklist_table(items, question)
            name = 'electra-checklist.png'
        else:
            image = visual.requirements_table(requirements, question)
            name = 'electra-requirements.png'
        self.send_response(200)
        if image[:1] == b'<' and image[:4].lower() == b'<svg':
            self.send_header('Content-Type', 'image/svg+xml')
        else:
            self.send_header('Content-Type', 'image/png')
        self.send_header('Content-Disposition', 'inline; filename="%s"' % name)
        self.send_header('Content-Length', str(len(image)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(image)

    def api_media_list(self, query):
        document_id = (query.get('document') or [''])[0]
        clause_id = (query.get('clause') or [''])[0]
        connection = self.app.connection()
        try:
            rows = store.media_for(
                connection,
                int(document_id) if document_id.isdigit() else None,
                int(clause_id) if clause_id.isdigit() else None)
        finally:
            connection.close()
        self.send_json({'media': rows})

    def api_media_add(self):
        length = int(self.headers.get('Content-Length') or 0)
        payload = json.loads(self.rfile.read(length).decode('utf-8') or '{}')
        document_id = payload.get('document_id')
        url = (payload.get('url') or '').strip()
        if not document_id or not url:
            self.fail('a document and a URL are needed')
            return
        connection = self.app.connection()
        try:
            with store.writing():
                media_id = store.add_media(
                    connection, document_id=int(document_id),
                    clause_id=payload.get('clause_id'),
                    kind=(payload.get('kind') or 'video'),
                    title=(payload.get('title') or ''), url=url)
        finally:
            connection.close()
        self.send_json({'media_id': media_id})

    def api_compare(self, query):
        """One column per document, plus the numbers side by side."""
        text = (query.get('q') or [''])[0]
        per_document = int((query.get('per_document') or ['2'])[0])
        connection = self.app.connection()
        try:
            result = assistant.compare(connection, text, per_document)
        finally:
            connection.close()
        result['table_url'] = ('/api/visual/compare?q=%s'
                               % urllib.parse.quote(text))
        self.send_json(result)

    def api_visual_compare(self, query):
        text = (query.get('q') or [''])[0]
        connection = self.app.connection()
        try:
            result = assistant.compare(connection, text, 2)
        finally:
            connection.close()
        image = visual.compare_table(result)
        self.send_response(200)
        if image[:1] == b'<' and image[:4].lower() == b'<svg':
            self.send_header('Content-Type', 'image/svg+xml')
        else:
            self.send_header('Content-Type', 'image/png')
        self.send_header('Content-Disposition',
                         'inline; filename="electra-comparison.png"')
        self.send_header('Content-Length', str(len(image)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(image)

    def diagnostic(self):
        connection = self.app.connection()
        try:
            payload = store.stats(connection)
        finally:
            connection.close()
        payload['database'] = self.app.database
        payload['files'] = self.app.files_dir
        payload['pymupdf'] = ingest.available()
        try:
            import pymupdf
            payload['pymupdf_version'] = getattr(pymupdf, '__doc__', '')[:40]
        except Exception:
            payload['pymupdf_version'] = 'not installed'
        return payload


def serve(database, files_dir, host='127.0.0.1', port=8765):
    app = App(database, files_dir)
    Handler.app = app
    if getattr(Handler, 'share', None) is None:
        Handler.share = lan.Share(Handler)
    httpd = ThreadingHTTPServer((host, port), Handler)
    return httpd
