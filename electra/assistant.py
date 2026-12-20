# -*- coding: utf-8 -*-
"""ELECTRA AI — answers assembled only from the documents in the library.

The rule this module is built around: it may not write a sentence of
requirement that is not in a document the engineer supplied. So it does not
"generate" an answer from a language model. It retrieves the clauses that
match the question, says what kind of statement each one is (mandatory,
recommendation, informative note, definition), and puts them side by side
with the citation and the page they sit on.

If nothing in the library matches, it says so, in one fixed sentence, and
stops. That is the whole design: a refusal is a feature.
"""

import re

from electra import search
from electra import store
from electra import systems as systems_module

REFUSAL = ('No verified requirement found in the currently available '
           'documents.')

MANDATORY = [
    r'\bshall\b', r'\bmust\b', r'\bis required\b', r'\bare required\b',
    r'\brequired to\b', r'\bshall not\b', u'يجب', u'يلتزم', u'يلزم',
]
RECOMMENDATION = [
    r'\bshould\b', r'\brecommended\b', r'\bit is advisable\b',
    r'\badvisable\b', r'\bwhere practicable\b', u'ينبغي', u'يستحسن',
    u'يفضل',
]
NOTE = [
    r'^\s*note\b', r'\bnote\s*:', r'\binformational note\b',
    r'\bnote\s+\d', u'ملاحظة',
]
DEFINITION = [
    r'\bis defined as\b', r'\bdefined in\b', r'\bshall mean\b',
    r'\bmeans\b', u'يعني', u'تعني',
]

LEVELS = [
    ('mandatory', 'Mandatory requirement', MANDATORY),
    ('recommendation', 'Recommendation', RECOMMENDATION),
    ('note', 'Informative note', NOTE),
    ('definition', 'Definition', DEFINITION),
]

LEVEL_ORDER = {'mandatory': 0, 'recommendation': 1, 'definition': 2,
               'note': 3, 'statement': 4}

MAX_TEXT = 1400


def classify_requirement(text):
    """What kind of statement this is, by the words the code itself uses."""
    body = (text or '')
    lowered = body.lower()
    for key, label, patterns in LEVELS:
        for pattern in patterns:
            if re.search(pattern, lowered if key != 'note' else body,
                         re.IGNORECASE | re.MULTILINE):
                return key, label
    return 'statement', 'Statement'


def _trim(text, limit=MAX_TEXT):
    body = re.sub(r'[ \t]+', ' ', (text or '')).strip()
    body = re.sub(r'\n{3,}', '\n\n', body)
    if len(body) > limit:
        return body[:limit].rstrip() + u' …'
    return body


def _first_sentence(text, limit=220):
    body = re.sub(r'\s+', ' ', (text or '')).strip()
    found = re.match(r'(.{20,}?[\.;])\s', body + ' ')
    sentence = found.group(1) if found else body
    if len(sentence) > limit:
        sentence = sentence[:limit].rstrip() + u' …'
    return sentence


def _edition_key(document):
    year = str(document.get('year') or '').strip()
    digits = re.sub(r'[^0-9]', '', year)
    if digits:
        return int(digits[:4])
    edition = str(document.get('edition') or '')
    digits = re.sub(r'[^0-9]', '', edition)
    return int(digits[:4]) if digits else 0


def latest_editions(documents):
    """{code_name: document} for the newest edition of each code."""
    newest = {}
    for document in documents:
        key = (document.get('code_name') or document.get('title') or '').strip()
        if not key:
            continue
        current = newest.get(key)
        if current is None or _edition_key(document) > _edition_key(current):
            newest[key] = document
    return newest


def _systems_for(connection, clause_ids):
    if not clause_ids:
        return {}
    marks = ', '.join(['?'] * len(clause_ids))
    rows = connection.execute(
        'SELECT id, systems FROM clauses WHERE id IN (%s)' % marks,
        list(clause_ids)).fetchall()
    return dict((row['id'], row['systems'] or '') for row in rows)


def ask(connection, question, document_ids=None, system=None, limit=6):
    """The answer to one question, with every line traceable to a page."""
    question = (question or '').strip()
    if not question:
        return {'question': question, 'found': False, 'message': REFUSAL,
                'requirements': [], 'checklist': [], 'documents': [],
                'counts': {}, 'system': None}

    detected = systems_module.classify_question(question)
    wanted = system or detected

    found = search.search(connection, question, document_ids, limit=limit * 4)
    hits = [hit for hit in found['hits'] if hit.get('clause_id')]
    # a page-level hit still answers the question, it just has no clause row
    page_hits = [hit for hit in found['hits'] if not hit.get('clause_id')]

    clause_ids = [hit['clause_id'] for hit in hits]
    systems_by_clause = _systems_for(connection, clause_ids)

    in_system = []
    outside = []
    for hit in hits:
        keys = systems_module.split(systems_by_clause.get(hit['clause_id'], ''))
        hit['systems'] = keys
        if wanted and wanted in keys:
            in_system.append(hit)
        else:
            outside.append(hit)

    if wanted and in_system:
        chosen = in_system[:limit]
        scope_note = None
    elif wanted and not in_system:
        chosen = (hits + page_hits)[:limit]
        scope_note = ('Nothing in the library is filed under %s for this '
                      'question, so the closest matches from other systems are '
                      'shown instead.' % systems_module.title_for(wanted))
    else:
        chosen = (hits + page_hits)[:limit]
        scope_note = None

    if not chosen:
        return {
            'question': question,
            'found': False,
            'message': REFUSAL,
            'requirements': [],
            'checklist': [],
            'documents': [],
            'counts': {},
            'system': _system_payload(wanted),
            'scope_note': None,
        }

    documents = store.list_documents(connection)
    by_id = dict((document['id'], document) for document in documents)
    newest = latest_editions(documents)
    saved = store.saved_ids(connection)

    requirements = []
    seen = set()
    for hit in chosen:
        clause_id = hit.get('clause_id')
        if clause_id is not None:
            if clause_id in seen:
                continue
            seen.add(clause_id)
        text = hit.get('snippet') if not hit.get('snippet') else hit.get('snippet')
        body = _trim(hit.get('snippet') or hit.get('snippet') or '')
        # the snippet carries [[ ]] markers; the exact text comes from the clause
        if clause_id is not None:
            row = connection.execute(
                'SELECT body, title, number, kind FROM clauses WHERE id = ?',
                (clause_id,)).fetchone()
            if row is not None:
                body = _trim(row['body'] or row['title'] or '')
        level, label = classify_requirement(body)
        document = by_id.get(hit.get('document_id'), {})
        code = (document.get('code_name') or document.get('title') or '')
        primary = newest.get(code)
        older = bool(primary) and primary.get('id') != document.get('id')
        requirements.append({
            'clause_id': clause_id,
            'number': hit.get('number') or '',
            'title': hit.get('title') or '',
            'kind': hit.get('kind') or 'clause',
            'text': body,
            'level': level,
            'level_label': label,
            'citation': hit.get('citation') or '',
            'document_id': hit.get('document_id'),
            'document_title': document.get('title') or hit.get('document_title'),
            'code_name': code,
            'edition': document.get('edition') or '',
            'year': document.get('year') or '',
            'publisher': document.get('publisher') or '',
            'confidence': document.get('confidence') or '',
            'source_url': document.get('source_url') or '',
            'page_id': hit.get('page_id'),
            'pdf_index': hit.get('pdf_index'),
            'printed_label': hit.get('printed_label') or '',
            'boxes': hit.get('boxes') or '[]',
            'systems': hit.get('systems') or [],
            'older_edition': older,
            'latest_edition': (primary.get('edition') or '') if primary else '',
            'saved': clause_id in saved,
            'media': store.media_for(connection, hit.get('document_id'),
                                     clause_id),
            'image_url': '/api/page/%s/image%s' % (
                hit.get('page_id'),
                ('?clause=%s' % clause_id) if clause_id else ''),
        })

    requirements.sort(key=lambda item: LEVEL_ORDER.get(item['level'], 9))

    counts = {'total': len(requirements)}
    for item in requirements:
        counts[item['level']] = counts.get(item['level'], 0) + 1

    checklist = [
        {
            'number': item['number'],
            'text': _first_sentence(item['text']),
            'citation': item['citation'],
            'clause_id': item['clause_id'],
        }
        for item in requirements if item['level'] == 'mandatory'
    ]

    used = []
    for item in requirements:
        entry = {
            'id': item['document_id'],
            'title': item['document_title'],
            'code_name': item['code_name'],
            'edition': item['edition'],
            'publisher': item['publisher'],
            'confidence': item['confidence'],
            'source_url': item['source_url'],
        }
        if entry not in used:
            used.append(entry)

    return {
        'question': question,
        'found': True,
        'message': None,
        'scope_note': scope_note,
        'system': _system_payload(wanted),
        'requirements': requirements,
        'checklist': checklist,
        'documents': used,
        'counts': counts,
        'clause_ids': [item['clause_id'] for item in requirements
                       if item['clause_id']],
    }


def _system_payload(key):
    if not key:
        return None
    return {'key': key, 'name': systems_module.title_for(key),
            'name_ar': systems_module.arabic_for(key)}


# ------------------------------------------------------------- comparison

VALUE_UNITS = ['mm2', 'mm²', 'mm', 'cm', 'm2', 'm²', 'm', 'ft', 'in',
               'inch', 'inches', 'kva', 'kw', 'kwh', 'kv', 'v', 'a', 'amp',
               'amps', '°c', 'degc', 'c', 'min', 'mins', 'minute',
               'minutes', 's', 'sec', 'secs', 'second', 'seconds', 'h', 'hr',
               'hrs', 'hour', 'hours', '%', 'lux', 'db']

# longest first, so "min" is read as minutes and never as metres, and a
# single letter never swallows the start of a longer unit
VALUE_RE = re.compile(
    r'(\d+(?:[.,]\d+)?)\s*(' +
    '|'.join(re.escape(unit) for unit in
             sorted(VALUE_UNITS, key=len, reverse=True)) +
    r')(?![a-z])',
    re.IGNORECASE)

UNIT_ALIASES = {
    'mm2': 'mm²', 'mm²': 'mm²', 'cm': 'cm', 'm2': 'm²', 'm²': 'm²',
    'sq m': 'm²', 'sqm': 'm²', 'm': 'm', 'ft': 'ft', 'in': 'in',
    'inch': 'in', 'inches': 'in', 'kva': 'kVA', 'kw': 'kW', 'kwh': 'kWh',
    'kv': 'kV', 'v': 'V', 'a': 'A', 'amp': 'A', 'amps': 'A',
    '°c': '°C', 'degc': '°C', 'c': '°C', 'min': 'min', 'mins': 'min',
    'minute': 'min', 'minutes': 'min', 's': 's', 'sec': 's', 'secs': 's',
    'second': 's', 'seconds': 's', 'h': 'h', 'hr': 'h', 'hrs': 'h',
    'hour': 'h', 'hours': 'h', '%': '%', 'lux': 'lux', 'db': 'dB',
}


# a unit conversion or a footnote marker is not a requirement value
CONVERSION_NOTE = re.compile(
    r'(?:one|1|a)\s+(?:foot|inch|metre|meter|yard)\s*=\s*[0-9.,]+\s*'
    r'(?:mm|cm|m|ft|in)\b|'
    r'[0-9.,]+\s*(?:mm|cm|m|ft|in)\s*=\s*[0-9.,]+\s*(?:mm|cm|m|ft|in)\b|'
    r'(?:Note|NOTE)\s*:(?:[^.]|\.(?=[0-9]))*\.',
    re.IGNORECASE)


def _without_conversions(text):
    """Drop the sentences that only convert units or carry a note marker."""
    return CONVERSION_NOTE.sub(u' ', text)


def extract_values(text):
    """Every number-with-a-unit in a piece of text, as written.

    This is extraction, not interpretation: it reads what the code says and
    puts it in a cell. It never converts mm to inches or decides which number
    matters — the engineer compares the numbers themselves.
    """
    found = []
    text = _without_conversions(text or '')
    for match in VALUE_RE.finditer(text):
        number = match.group(1).replace(',', '.')
        unit = re.sub(r'\s+', ' ', match.group(2).lower())
        unit = UNIT_ALIASES.get(unit, match.group(2))
        entry = {'value': number, 'unit': unit,
                 'raw': match.group(0).strip()}
        if entry not in found:
            found.append(entry)
    return found


def compare(connection, question, per_document=2):
    """One column per document, plus a table of the numbers side by side."""
    question = (question or '').strip()
    documents = store.list_documents(connection)
    newest = latest_editions(documents)
    saved = store.saved_ids(connection)
    columns = []
    for document in documents:
        found = search.search(connection, question, [document['id']],
                              limit=per_document) if question else {
                                  'hits': []}
        items = []
        for hit in found['hits']:
            level, label = classify_requirement(
                hit.get('snippet') or hit.get('page_text') or '')
            items.append({
                'clause_id': hit.get('clause_id'),
                'number': hit.get('number') or '',
                'title': hit.get('title') or '',
                'kind': hit.get('kind') or 'clause',
                'snippet': hit.get('snippet') or '',
                'citation': hit.get('citation') or '',
                'level': level,
                'level_label': label,
                'page_id': hit.get('page_id'),
                'printed_label': hit.get('printed_label') or '',
                'pdf_index': hit.get('pdf_index'),
                'saved': hit.get('clause_id') in saved,
                'older_edition': bool(newest.get(
                    document.get('code_name') or document.get('title') or ''))
                and newest.get(document.get('code_name')
                               or document.get('title') or '').get('id')
                != document.get('id'),
            })
        values = []
        for item in items:
            values += extract_values(item['snippet'])
        columns.append({
            'document': document,
            'found': bool(items),
            'requirements': items,
            'values': values,
        })

    # the number table: one row per unit, one cell per document
    units = []
    for column in columns:
        for entry in column['values']:
            if entry['unit'] not in units:
                units.append(entry['unit'])
    value_rows = []
    for unit in units:
        cells = []
        present = 0
        for column in columns:
            numbers = [entry['value'] for entry in column['values']
                       if entry['unit'] == unit]
            unique = []
            for number in numbers:
                if number not in unique:
                    unique.append(number)
            if unique:
                present += 1
            cells.append({'document_id': column['document']['id'],
                          'values': unique})
        value_rows.append({
            'unit': unit,
            'cells': cells,
            'differs': present > 1 and len(
                set(tuple(cell['values']) for cell in cells
                    if cell['values'])) > 1,
            'missing': present < len(columns) and present > 0,
        })

    addressed = [column for column in columns if column['found']]
    silent = [column['document'] for column in columns if not column['found']]
    return {
        'question': question,
        'columns': columns,
        'value_rows': value_rows,
        'addressed': len(addressed),
        'silent': [{'id': document['id'], 'title': document['title'],
                    'code_name': document.get('code_name') or '',
                    'edition': document.get('edition') or ''}
                   for document in silent],
        'found': bool(addressed),
        'message': None if addressed else REFUSAL,
    }
