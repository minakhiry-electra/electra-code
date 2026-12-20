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

# A code number as real codes print it: 1926.403(i)(1)(i), 110.26, 4.2.1,
# 210.52(C), (g)(1)(vi)(B). Lettered, numbered and roman sub-items all count.
CODE_NUMBER = re.compile(
    r'^\s*(?:Section|Clause|Article|Part|Chapter|§|مادة|بند|البند|المادة)?\s*'
    r'([0-9]{1,4}(?:\.[0-9]{1,4})*(?:\([A-Za-z0-9]{1,5}\))*)'
    r'(?:\.|\s|$)')

# a line that is only a number, the way the OSHA pages set each paragraph
ONLY_NUMBER = re.compile(
    r'^\s*(?:Section|Clause|Article|§)?\s*'
    r'([0-9]{1,4}(?:\.[0-9]{1,4})*(?:\([A-Za-z0-9]{1,5}\))*)\s*$')

# a table or figure caption, in either language
TABLE_CAPTION = re.compile(
    r'^\s*(Table|Figure|جدول|شكل)\s+([A-Za-z]?[- ]?[0-9]+(?:[.\-][0-9]+)*[A-Za-z]?)'
    r'\s*[-–—:.]?\s*(.*)$')

# a footnote line: a superscript marker, or "Note:", or "1 Conditions ..."
FOOTNOTE_LINE = re.compile(r'^\s*(?:<sup>\s*[0-9]+\s*</sup>|[0-9]{1,2}\s+[A-Z]|Note\b|NOTE\b)')

# a unit conversion, which is never a requirement value
CONVERSION = re.compile(
    r'(?:=|equals?)\s*[0-9]+(?:\.[0-9]+)?\s*(?:m|mm|cm|ft|feet|in|inch|inches)\b',
    re.IGNORECASE)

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


def _heading(text):
    """(number, title, rest) when this line starts a numbered clause."""
    stripped = text.strip()
    if not stripped:
        return None
    only = ONLY_NUMBER.match(stripped)
    if only:
        number = only.group(1)
        if '.' not in number:
            return None
        return number, '', ''
    found = CODE_NUMBER.match(stripped)
    if not found:
        return None
    number = found.group(1)
    if '.' not in number:
        return None
    rest = stripped[found.end():].strip()
    if not rest:
        return number, '', ''
    # a short line with no full stop is a title; a long sentence is the text
    # itself, and its first sentence becomes the title
    if '.' not in rest and len(rest) <= 120:
        return number, rest, ''
    cut = rest.find('.')
    if 0 < cut <= 140 and len(rest) - cut > 20:
        return number, rest[:cut].strip(), rest[cut + 1:].strip()
    # the sentence is the paragraph: keep all of it as the body and take a
    # short title from its opening words
    return number, ' '.join(rest.split()[:8]).rstrip(u','), rest


def _cells(text):
    """The cells of one table row, however the row was laid out."""
    stripped = text.strip()
    if not stripped:
        return []
    if '|' in stripped:
        return [cell.strip() for cell in stripped.strip('|').split('|')]
    parts = re.split(r'\s{2,}|\t+', stripped)
    return [part.strip() for part in parts if part.strip()]


def _has_grid(rows):
    """Is there a table under this caption, or only a line that looks like one?

    A real grid prints at least one row of two or more cells. A sentence that
    begins with a table's number has no rows at all, and calling it a table
    gives the library two tables with one number and a caption that is really
    the tail of the sentence above it.
    """
    joined = u' '.join(rows or [])
    # a wide table wraps a row across lines, so the row is also looked for in
    # the text of the whole block, not only inside one line
    if _grid_shapes(re.sub(r'<sup>.*?</sup>', u'', joined).replace('---', ' ')):
        return True
    for row in rows or []:
        cells = [cell for cell in _cells(row) if cell.strip()]
        if len(cells) >= 2:
            return True
        # a table flattened into one line still shows a range and its cells:
        # "0-150 3 3 3" is a row of a grid even when nothing separates it,
        # and so is "601-7,500 8 feet 6 inches" with the unit written out
        probe = re.sub(r'<sup>.*?</sup>', u'', row or u'').replace('---', ' ')
        if _grid_shapes(probe):
            return True
    return False


def _grid_shapes(probe):
    """Does this text hold the shape of a table row?"""
    if re.search(r'\d[\d,]*\s*[-\u2013]\s*\d[\d,]*\s+\d', probe):
        return True
    if re.search(r'\d[\d,]*\s*[-\u2013]\s*\d[\d,]*\s+(?:\d\s+)?'
                 r'(?:feet|foot|ft|m|mm|in|inch|inches)\b', probe,
                 re.IGNORECASE):
        return True
    # the other printed shapes of a row: "601 to 2,500", "Above 75kV",
    # "9001 V-25 kV". Each names a band, which is what a table row is
    if re.search(r'\b\d[\d,]*\s+to\s+\d[\d,]*', probe):
        return True
    if re.search(r'\b(?:above|over|below|up\s+to)\s+\d[\d,]*\s*(?:kv|v)\b',
                 probe, re.IGNORECASE):
        return True
    if re.search(r'\d[\d,]*\s*(?:kv|v)\s*[-\u2013]\s*\d[\d,]*', probe,
                 re.IGNORECASE):
        return True
    return False


def _table_values(caption, header, rows):
    """Numbers from a table's cells, with the unit its header states."""
    values = []
    units = []
    # the unit may sit on any of the first few rows: "Feet" is often two rows
    # below the caption, under the condition letters
    width = max([len(_cells(row)) for row in header] or [0])
    units = ['' for _ in range(width)]
    for row in header:
        for position, cell in enumerate(_cells(row)):
            found = re.search(r'\b(mm|cm|m|ft|feet|in|inch|inches)\b', cell,
                              re.IGNORECASE)
            if found and position < len(units) and not units[position]:
                units[position] = found.group(1).lower()
    for row in rows:
        cells = _cells(row)
        for position, cell in enumerate(cells):
            found = re.search(r'([0-9]+(?:[.,][0-9]+)?)\s*'
                              r'(mm|cm|m|ft|feet|in|inch|inches)?', cell)
            if not found:
                continue
            unit = found.group(2)
            if not unit:
                unit = units[position] if position < len(units) else ''
            if not unit:
                continue          # a bare number with no unit is a column index
            values.append({'value': found.group(1).replace(',', '.'),
                           'unit': unit, 'raw': cell})
    return values


def find_clauses(lines, skip=()):
    """[{number, title, level, body, box, boxes, kind, values}] per block.

    Three things changed here after the OSHA test: a number on its own line is
    a clause, a number followed by a long sentence is a clause, and a table is
    a clause of its own with its caption, header, rows and footnotes — instead
    of its text landing in the clause above it.
    """
    skip = set(skip)
    entries = []
    position = 0
    while position < len(lines):
        text, box = lines[position]
        if position in skip:
            position += 1
            continue
        caption = TABLE_CAPTION.match(text)
        if caption:
            # a sentence that merely mentions the table is not its caption
            rest = (caption.group(3) or '').strip()
            if len(text.strip()) > 130 or text.strip().endswith('.'):
                caption = None
            elif rest and not (rest[0].isupper() or rest[0] in '·-—'):
                caption = None
        if caption:
            number = u'%s %s' % (caption.group(1), caption.group(2))
            title = (caption.group(3) or '').strip()
            body_lines = []
            rows = []
            footnotes = []
            cursor = position + 1
            while cursor < len(lines):
                if cursor in skip:
                    cursor += 1
                    continue
                following = lines[cursor][0]
                if TABLE_CAPTION.match(following) or _heading(following):
                    break
                if not following.strip():
                    if rows or body_lines:
                        # a table's note can run past the end of its block: keep
                        # reading while the last note has not finished a
                        # sentence, so a condition's definition and the SI
                        # conversion under it stay with the table
                        last = (footnotes[-1] if footnotes
                                else (body_lines[-1] if body_lines else u''))
                        if last.strip() and not re.search(r'[.:;)]\s*$',
                                                         last.strip()):
                            cursor += 1
                            continue
                        break
                    cursor += 1
                    continue
                if FOOTNOTE_LINE.match(following):
                    footnotes.append(following.strip())
                else:
                    rows.append(following)
                body_lines.append(following)
                cursor += 1
            if _has_grid(rows):
                entries.append({'position': position, 'number': number,
                                'title': title, 'kind': 'table',
                                'body_lines': body_lines,
                                'rows': rows, 'footnotes': footnotes,
                                'box': box})
            else:
                # a caption with no grid under it is a line of text that
                # happens to start like a table, not a table: it becomes text
                # with its page instead of a second table with the same number
                entries.append({'position': position, 'number': '',
                                'title': '', 'kind': 'block',
                                'body_lines': [text] + body_lines,
                                'box': box})
            position = cursor
            continue
        heading = _heading(text)
        if heading:
            number, title, rest = heading
            entries.append({'position': position, 'number': number,
                            'title': title, 'kind': 'clause',
                            'first': rest, 'box': box})
        position += 1

    # text above the first numbered block belongs to nobody: it becomes its own
    # unplaced block with its page, instead of being folded into the clause
    lead = [position for position in range(0, entries[0]['position'] if entries
                                          else len(lines))
            if position not in skip and lines[position][0].strip()]
    if lead:
        boxes = [lines[position][1] for position in lead]
        entries.insert(0, {'position': lead[0], 'number': '', 'title': '',
                           'kind': 'block',
                           'body_lines': [lines[position][0] for position in lead],
                           'box': _union(boxes)})
        entries[0]['position'] = lead[0]

    clauses = []
    for index, entry in enumerate(entries):
        start = entry['position']
        end = (entries[index + 1]['position']
               if index + 1 < len(entries) else len(lines))
        if entry['kind'] == 'block':
            body = ' '.join(line.strip() for line in entry['body_lines']).strip()
            boxes = [lines[spot][1] for spot in range(start, end)
                     if spot not in skip]
            clauses.append({'number': '', 'title': '', 'level': 1,
                            'body': body, 'kind': 'block',
                            'box': _union(boxes), 'boxes': boxes,
                            'values': []})
            continue
        if entry['kind'] == 'table':
            body_lines = entry['body_lines']
            boxes = [box for spot, (_text, box) in enumerate(lines[start:end],
                                     start) if spot not in skip]
            body = ' '.join(line.strip() for line in body_lines).strip()
            header = entry['rows'][:4]
            clauses.append({
                'number': entry['number'], 'title': entry['title'],
                'level': 1, 'body': body, 'kind': 'table',
                'box': _union(boxes), 'boxes': boxes,
                'values': _table_values(entry['title'], header,
                                        entry['rows'][1:]),
                'footnotes': entry['footnotes'],
            })
            continue
        body_lines = [text for spot, (text, _box) in
                      enumerate(lines[start + 1:end], start + 1)
                      if spot not in skip]
        if entry.get('first'):
            body_lines.insert(0, entry['first'])
        boxes = [box for spot, (_text, box) in
                 enumerate(lines[start:end], start) if spot not in skip]
        body = ' '.join(line.strip() for line in body_lines).strip()
        title = entry['title']
        if not title and body:
            # a number on its own line: the first sentence names it
            stop = body.find('.')
            title = body[:stop].strip() if 0 < stop <= 140 else \
                ' '.join(body.split()[:8]).rstrip(u',')
        clauses.append({
            'number': entry['number'], 'title': title,
            'level': entry['number'].count('.') + 1,
            'body': body, 'kind': 'clause',
            'box': _union(boxes), 'boxes': boxes, 'values': [],
        })
    return clauses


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
        clause_count, unreadable, table_count, numbered = _write_pages(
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
              'ocr_pages': ocr_pages, 'sha256': digest,
              'tables': table_count, 'numbered': numbered,
              # a document with pages but no numbered clause was not read as a
              # code: the screen has to say that, not "nothing to line up"
              'structure_read': bool(numbered)}
    return document_id, report


def _write_pages(connection, document_id, pages, batch, progress=None,
                 ocr_pages=0):
    """Write the pages in bounded batches so the library stays writable."""
    clause_count = 0
    unreadable = []
    written = 0
    table_count = 0
    numbered = 0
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
                             clause['box'], clause['boxes'],
                             kind=clause.get('kind') or 'clause')
            clause_count += 1
            if clause.get('kind') == 'table':
                table_count += 1
            elif clause.get('number'):
                numbered += 1
        # tables arrive from find_clauses as their own kind, with their rows
    connection.commit()
    return clause_count, unreadable, table_count, numbered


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
