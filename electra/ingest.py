# -*- coding: utf-8 -*-
"""A PDF in, pages and clauses out.

The rule this file keeps: nothing is invented. A clause number comes from the
document's own text, a page number comes from the page itself, and a rectangle
comes from where that text actually sits on the page. When the text cannot be
read (a scan with no text layer) the page is recorded as unreadable rather
than guessed at.
"""

import datetime
import hashlib
import shutil
import subprocess
import json
import os
import re

from electra import store

try:
    import pymupdf
except ImportError:                                    # pragma: no cover
    try:
        import fitz as pymupdf
    except ImportError:
        pymupdf = None

# a heading at the start of a line, in the shapes codes actually use
HEADING_PATTERNS = [
    (re.compile(r'^\s*(Section|Article|Clause|Part|Chapter)\s+'
                r'([0-9]+(?:\.[0-9]+)*(?:\([A-Za-z0-9]+\))*)\s*[.:\-]?\s*(.*)$'),
     2, 3),
    (re.compile(r'^\s*([0-9]{1,3}(?:\.[0-9]{1,3}){1,4})\s+'
                r'([A-Z][^.]{2,120})$'), 1, 2),
    (re.compile(r'^\s*([0-9]{3,4}\.[0-9]{1,3}(?:\([A-Za-z0-9]+\))*)\s*'
                r'([A-Z][^.]{0,120})$'), 1, 2),
    (re.compile(r'^\s*([0-9]{1,3}(?:\.[0-9]{1,3})+(?:\([A-Za-z0-9]+\))+)'
                r'\s+([A-Z].*)$'), 1, 2),
    (re.compile(u'^\\s*(مادة|بند|البند|المادة)\\s*\\(?\\s*([0-9]+(?:[/\\-][0-9]+)*)'
                u'\\s*\\)?\\s*[:\\-]?\\s*(.*)$'), 2, 3),
]

TABLE_PATTERN = re.compile(r'^\s*(Table|Figure|جدول|شكل)\s+'
                           r'([0-9]+(?:\.[0-9]+)*[A-Za-z]?)\s*(.*)$',
                           re.IGNORECASE)

PRINTED_PATTERNS = [
    re.compile(r'^\s*([0-9]{1,4}-[0-9]{1,4})\s*$'),
    re.compile(r'^\s*(?:page|p\.|صفحة)\s*([0-9]{1,4})\s*(?:of\s*[0-9]+)?\s*$',
               re.IGNORECASE),
    re.compile(r'^\s*([0-9]{1,4})\s*$'),
    re.compile(r'^\s*([A-Z]{1,2}-[0-9]{1,4})\s*$'),
]


def available():
    return pymupdf is not None


def ocr_available():
    """Tesseract is what turns a scan into searchable text."""
    return shutil.which('tesseract') is not None


def ocr_languages():
    if not ocr_available():
        return []
    try:
        out = subprocess.run(['tesseract', '--list-langs'],
                             capture_output=True, timeout=20)
        text = (out.stdout or b'').decode('utf-8', 'replace')
        return [line.strip() for line in text.splitlines()[1:] if line.strip()]
    except Exception:
        return []


def file_hash(path):
    digest = hashlib.sha256()
    handle = open(path, 'rb')
    try:
        while True:
            chunk = handle.read(65536)
            if not chunk:
                break
            digest.update(chunk)
    finally:
        handle.close()
    return digest.hexdigest()


def first_page_text(path):
    """The first page's text only: enough to guess a title, and nothing more.

    Reading the whole book just to look at its cover is what made the queue
    slower than the old one-file-at-a-time path.
    """
    if pymupdf is None:
        return ''
    try:
        document = pymupdf.open(path)
    except Exception:
        return ''
    try:
        if document.page_count == 0:
            return ''
        return document[0].get_text() or ''
    except Exception:
        return ''
    finally:
        try:
            document.close()
        except Exception:
            pass


def read_pages(path, ocr=False, strict=True, progress=None):
    """[(pdf_index, width, height, [(line text, (x0, y0, x1, y1))])]"""
    if pymupdf is None:
        raise RuntimeError('PyMuPDF is not installed: pip install pymupdf')
    document = pymupdf.open(path)
    if getattr(document, 'needs_pass', False):
        document.close()
        raise ValueError('this PDF is password-protected, so its text cannot '
                         'be read. Remove the password and try again.')
    out = []
    total = getattr(document, 'page_count', 0) or 0
    try:
        for index, page in enumerate(document):
            if progress is not None:
                progress(index, total)
            width = float(page.rect.width)
            height = float(page.rect.height)
            lines = []
            try:
                blocks = page.get_text('dict').get('blocks', [])
            except Exception:
                blocks = []
            for block in blocks:
                for line in block.get('lines', []):
                    text = ''.join(span.get('text', '')
                                   for span in line.get('spans', []))
                    if not text.strip():
                        continue
                    box = line.get('bbox') or (0, 0, 0, 0)
                    lines.append((text, tuple(float(value) for value in box)))
            if not lines and ocr and ocr_available():
                # a scan has no text layer; read the pixels instead
                try:
                    page = document[index]
                    textpage = page.get_textpage_ocr(dpi=200, full=True,
                                                     language='eng')
                    raw = textpage.extractText() or ''
                    for offset, piece in enumerate(raw.splitlines()):
                        piece = piece.strip()
                        if piece:
                            lines.append((piece, (0.0, 0.0, width,
                                                  height)))
                except Exception:
                    lines = []
            out.append((index, width, height, lines))
    finally:
        document.close()
    if strict and out and not any(lines for _index, _w, _h, lines in out):
        if ocr_available():
            raise ValueError('this PDF is a scan and the OCR attempt found no '
                             'readable text.')
        raise ValueError('this PDF has no text layer at all, which means it is '
                         'a scan. Install Tesseract (free) and the app will '
                         'read the pages itself.')
    return out


def printed_label(lines):
    """The page number the document itself prints, or '' when it prints none.

    Read from the edges of the page, which is where page numbers live, and
    kept apart from the PDF's own page index: a code that prints 70-123 is
    not on page 123 of the file.
    """
    if not lines:
        return ''
    candidates = lines[:2] + lines[-3:]
    for text, _box in candidates:
        body = text.strip()
        for pattern in PRINTED_PATTERNS:
            found = pattern.match(body)
            if found:
                return found.group(1)
    return ''


def find_clauses(lines, skip=()):
    """[{number, title, level, body, boxes}] from the page's own lines.

    skip holds the positions of running headers and the printed page number,
    so a footer never ends up inside a clause body.
    """
    skip = set(skip)
    headings = []
    for position, (text, box) in enumerate(lines):
        if position in skip:
            continue
        for pattern, number_group, title_group in HEADING_PATTERNS:
            found = pattern.match(text)
            if not found:
                continue
            number = found.group(number_group).strip()
            title = ''
            if title_group and found.lastindex and found.lastindex >= title_group:
                title = found.group(title_group).strip()
            headings.append({'position': position, 'number': number,
                             'title': title, 'box': box})
            break
    clauses = []
    for index, heading in enumerate(headings):
        start = heading['position']
        end = (headings[index + 1]['position']
               if index + 1 < len(headings) else len(lines))
        body_lines = [text for position, (text, _box) in
                      enumerate(lines[start + 1:end], start + 1)
                      if position not in skip]
        boxes = [box for position, (_text, box) in
                 enumerate(lines[start:end], start) if position not in skip]
        body = ' '.join(line.strip() for line in body_lines).strip()
        clauses.append({
            'number': heading['number'],
            'title': heading['title'],
            'level': heading['number'].count('.') + 1,
            'body': body,
            'box': _union(boxes),
            'boxes': boxes,
        })
    return clauses


def find_tables(lines):
    """Table and figure captions, kept as their own kind of finding."""
    found = []
    for text, box in lines:
        match = TABLE_PATTERN.match(text)
        if not match:
            continue
        found.append({'kind': match.group(1).lower(),
                      'number': match.group(2),
                      'title': (match.group(3) or '').strip(),
                      'box': box})
    return found


def _label_positions(lines, label):
    """The lines that are only the printed page number."""
    if not label:
        return []
    positions = []
    for position, (text, _box) in enumerate(lines):
        body = text.strip()
        if body == label:
            positions.append(position)
            continue
        for pattern in PRINTED_PATTERNS:
            found = pattern.match(body)
            if found and found.group(1) == label:
                positions.append(position)
                break
    return positions


def _union(boxes):
    if not boxes:
        return (None, None, None, None)
    x0 = min(box[0] for box in boxes)
    y0 = min(box[1] for box in boxes)
    x1 = max(box[2] for box in boxes)
    y1 = max(box[3] for box in boxes)
    return (x0, y0, x1, y1)


# How many pages go into one transaction. A big code takes a long time to
# read, and a single transaction for the whole document would keep every other
# writer out for that whole time. Committing every few pages keeps the library
# writable while a 900-page book indexes, and costs nothing measurable.
BATCH_PAGES = 20


def ingest(connection, path, title, code_name='', publisher='', edition='',
           year='', language='', source_url='', access_rights='user-provided',
           confidence='C', note='', batch=BATCH_PAGES, progress=None):
    """Index one document. Returns (document id, report).

    The document is written in bounded batches: it appears at once with status
    ``indexing``, pages and clauses are committed every ``batch`` pages, and it
    becomes ``indexed`` at the end. A failure leaves it marked, never silently
    half-present, and the write lock is held for the whole run so two threads
    in this process queue instead of colliding.
    """
    with store.writing():
        return _ingest(connection, path, title, code_name=code_name,
                       publisher=publisher, edition=edition, year=year,
                       language=language, source_url=source_url,
                       access_rights=access_rights, confidence=confidence,
                       note=note, batch=batch, progress=progress)


def _ingest(connection, path, title, code_name='', publisher='', edition='',
            year='', language='', source_url='', access_rights='user-provided',
            confidence='C', note='', batch=BATCH_PAGES, progress=None):
    """progress(stage, done, total, clauses, ocr_pages), called as it goes."""

    def say(stage, done, total, clauses=0, ocr=0):
        if progress is None:
            return
        try:
            progress(stage, done, total, clauses, ocr)
        except Exception:
            pass

    if not os.path.exists(path):
        raise ValueError('There is no file at %s' % path)
    pages = read_pages(path, strict=False,
                       progress=lambda index, total: say('reading', index,
                                                         total))
    blank = [page for page in pages if not page[3]]
    ocr_pages = 0
    if blank and ocr_available():
        try:
            retried = read_pages(path, ocr=True,
                                 progress=lambda index, total: say(
                                     'reading', index, total, 0, index))
            for page in blank:
                index = page[0]
                if index < len(retried) and retried[index][3]:
                    pages[index] = retried[index]
                    ocr_pages += 1
        except Exception:
            ocr_pages = 0
    if pages and not any(page[3] for page in pages):
        if ocr_available():
            raise ValueError('this PDF is a scan and OCR found no readable '
                             'text in it.')
        raise ValueError('this PDF has no text layer at all, which means it is '
                         'a scan. Install Tesseract (free) and the app will '
                         'read the pages itself.')
    digest = file_hash(path)
    existing = connection.execute(
        'SELECT id, title, status FROM documents WHERE file_sha256 = ?',
        (digest,)).fetchone()
    if existing is not None and (existing['status'] or '') == 'indexing':
        # an earlier run died mid-document: it is not a finished copy, so it
        # is cleared and indexed again rather than reported as a duplicate
        store.delete_document(connection, existing['id'])
        connection.commit()
        existing = None
    if existing is not None:
        # the same file twice is not two editions: say so instead of making
        # a second copy of every page
        return existing['id'], {'document_id': existing['id'],
                                'pages': len(pages), 'clauses': 0,
                                'unreadable_pages': [], 'sha256': digest,
                                'duplicate_of': existing['title']}
    document_id = store.add_document(
        connection, title=title, code_name=code_name, publisher=publisher,
        edition=edition, year=year, language=language, source_url=source_url,
        access_rights=access_rights, confidence=confidence,
        file_path=os.path.abspath(path), file_sha256=digest,
        page_count=len(pages),
        added_at=datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        last_verified='', status='indexing', note=note)
    # the document exists from the first moment, so a half-indexed book is
    # visible as such instead of appearing complete
    connection.commit()
    clause_count = 0
    unreadable = []
    try:
        clause_count, unreadable = _write_pages(
            connection, document_id, pages, batch,
            progress=lambda done, total, clauses, ocr: say(
                'indexing', done, total, clauses, ocr), ocr_pages=ocr_pages)
    except Exception:
        # leave a marker instead of a book that looks complete but is not
        try:
            connection.rollback()
            connection.execute("UPDATE documents SET status = 'failed'"
                               " WHERE id = ?", (document_id,))
            connection.commit()
        except Exception:
            pass
        raise
    connection.execute("UPDATE documents SET status = 'indexed'"
                       " WHERE id = ?", (document_id,))
    connection.commit()
    report = {'document_id': document_id, 'pages': len(pages),
              'clauses': clause_count, 'unreadable_pages': unreadable,
              'ocr_pages': ocr_pages, 'sha256': digest}
    return document_id, report


def _write_pages(connection, document_id, pages, batch, progress=None,
                 ocr_pages=0):
    """Write the pages in bounded batches so the library stays writable."""
    clause_count = 0
    unreadable = []
    written = 0
    for index, width, height, lines in pages:
        text = '\n'.join(line[0] for line in lines)
        label = printed_label(lines)
        page_id = store.add_page(connection, document_id, index, text, width,
                                 height, label)
        written += 1
        if progress is not None:
            progress(written, len(pages), clause_count, ocr_pages)
        if batch and written % batch == 0:
            connection.commit()
        if not text.strip():
            unreadable.append(index)
            continue
        skip = _label_positions(lines, label)
        for clause in find_clauses(lines, skip):
            store.add_clause(connection, document_id, page_id,
                             clause['number'], clause['title'],
                             clause['body'], clause['level'],
                             clause['box'], clause['boxes'])
            clause_count += 1
        for table in find_tables(lines):
            store.add_clause(connection, document_id, page_id,
                             table['number'], table['title'], '', 1,
                             table['box'], [table['box']], kind=table['kind'])
            clause_count += 1
    connection.commit()
    return clause_count, unreadable


# ------------------------------------------------------------------ guessing

CODE_PATTERNS = [
    (r'\bNEC\b', 'NEC', 'NFPA'),
    (r'NFPA\s*70\b', 'NFPA 70', 'NFPA'),
    (r'NFPA\s*72\b', 'NFPA 72', 'NFPA'),
    (r'NFPA\s*20\b', 'NFPA 20', 'NFPA'),
    (r'NFPA\s*13\b', 'NFPA 13', 'NFPA'),
    (r'NFPA\s*110\b', 'NFPA 110', 'NFPA'),
    (r'NFPA\s*\d+', 'NFPA', 'NFPA'),
    (r'IEC\s*60364', 'IEC 60364', 'IEC'),
    (r'IEC\s*(\d{4,5})', None, 'IEC'),
    (r'BS\s*7671', 'BS 7671', 'BSI'),
    (r'BS\s*EN\s*(\d+)', None, 'BSI'),
    (r'\bSBC\b', 'SBC', 'Saudi Building Code'),
    (r'\bIBC\b', 'IBC', 'ICC'),
    (r'\bAS\s*/?\s*NZS\s*(\d+)', None, 'Standards Australia'),
]

ARABIC_CODE = re.compile(u'الكود المصري|كود مصر|Egyptian Code|\bEEC\b')

YEAR = re.compile(r'(19[5-9]\d|20[0-4]\d)')


def guess_metadata(filename, first_page_text=''):
    """Read the code name, edition and language out of the file itself.

    The engineer should not have to type metadata for thirty PDFs before the
    library is useful. Everything guessed here is a starting point he can
    correct in the library, and the guess is reported back so he knows what
    the app assumed.
    """
    stem = os.path.splitext(os.path.basename(filename or ''))[0]
    haystack = (stem + '\n' + (first_page_text or '')[:4000])
    guess = {'code_name': '', 'publisher': '', 'edition': '', 'year': '',
             'language': '', 'title': stem.replace('_', ' ').strip()}

    if ARABIC_CODE.search(haystack):
        guess['code_name'] = 'EEC'
        guess['publisher'] = 'HBRC'
        guess['language'] = 'ar'
    for pattern, name, publisher in CODE_PATTERNS:
        found = re.search(pattern, haystack, re.IGNORECASE)
        if not found:
            continue
        if name:
            guess['code_name'] = name
        elif found.groups():
            guess['code_name'] = (found.group(0).split()[0].upper() + ' ' +
                                  found.group(1))
        if publisher and not guess['publisher']:
            guess['publisher'] = publisher
        break

    years = YEAR.findall(stem) or YEAR.findall((first_page_text or '')[:2000])
    if years:
        guess['year'] = years[0]
        guess['edition'] = years[0]

    if not guess['language']:
        guess['language'] = 'ar' if re.search(u'[\u0600-\u06FF]',
                                              first_page_text or '') else 'en'
    return guess
