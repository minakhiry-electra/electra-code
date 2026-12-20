# -*- coding: utf-8 -*-
"""Search across everything indexed, with the citation attached to each hit.

Two ways in, because engineers ask two different things:

* a clause number ("210.52", "5.2.1", "مادة 12"), which is looked up exactly
  and ranked above everything else;
* a question ("minimum working clearance in front of a panel"), which goes
  through the full-text index and comes back with the page it sits on.

Every hit carries the document, the edition, the clause number, the printed
page number and the PDF page, so nothing has to be taken on trust.
"""

import re

ARABIC_FOLD = [
    (u'أ', u'ا'), (u'إ', u'ا'), (u'آ', u'ا'), (u'ٱ', u'ا'),
    (u'ى', u'ي'), (u'ئ', u'ي'), (u'ؤ', u'و'), (u'ة', u'ه'),
]

CLAUSE_QUERY = re.compile(r'^[0-9]{1,4}(?:[.\-/][0-9]{1,4}){0,4}$')
ARABIC_CLAUSE_QUERY = re.compile(u'^(?:مادة|بند|البند|المادة)\\s*\\(?\\s*'
                                 u'([0-9]{1,4}(?:[/\\-][0-9]{1,4})*)\\s*\\)?$')

TABLE_QUERY = re.compile(u'^(table|figure|جدول|شكل)\\s+'
                          u'([0-9]+(?:\\.[0-9]+)*[A-Za-z]?)$', re.IGNORECASE)

STOP_WORDS = set(['the', 'a', 'an', 'of', 'in', 'on', 'for', 'and', 'or',
                  'to', 'is', 'are', 'be', 'what', 'which', 'how', 'when',
                  'minimum', 'maximum', 'shall', 'should', 'must', 'with',
                  'by', 'at', 'as', 'that', 'this', 'from', 'it'])


# An engineer and a code do not use the same words for the same thing. This
# table bridges them, in both directions and across the two languages: he asks
# for a "socket", the code says "receptacle"; he asks in Arabic, the code is in
# English. Expansion is always an OR, so an exact match still ranks first and a
# widened term can only add results, never hide them.
EXPAND = {
    'socket': ['receptacle', 'outlet'],
    'sockets': ['receptacle', 'outlet'],
    'plug': ['receptacle', 'attachment plug'],
    'outlet': ['receptacle'],
    'clearance': ['working space', 'spacing'],
    'clearances': ['working space', 'spacing'],
    'spacing': ['working space', 'clearance'],
    'earth': ['grounding', 'earthing'],
    'earthed': ['grounded', 'earthing'],
    'earthing': ['grounding'],
    'ground': ['grounding', 'earthing'],
    'grounded': ['earthing'],
    'breaker': ['circuit breaker'],
    'mcb': ['circuit breaker'],
    'mccb': ['circuit breaker'],
    'rcd': ['ground fault', 'residual current'],
    'rcbo': ['ground fault', 'residual current'],
    'elcb': ['ground fault', 'residual current'],
    'ampacity': ['current-carrying capacity', 'ampacities'],
    'sizing': ['ampacity', 'size'],
    'lamp': ['luminaire'],
    'lamps': ['luminaire'],
    'light': ['luminaire', 'lighting'],
    'lights': ['luminaire', 'lighting'],
    'transformer': ['transformer'],
    'genset': ['generator'],
    'duct': ['raceway', 'conduit'],
    'trunking': ['raceway', 'wireway'],
    'pipe': ['conduit', 'raceway'],
    'pipework': ['conduit', 'raceway'],
    'label': ['marking', 'identified'],
    'labeling': ['marking', 'identification'],
    'labelling': ['marking', 'identification'],
    'panel': ['panelboard', 'switchboard'],
    'db': ['panelboard', 'distribution board'],
    'mdb': ['switchboard', 'distribution board'],
    'ats': ['automatic transfer switch'],
    'ups': ['uninterruptible power supply'],
    'hvac': ['air conditioning'],
    'ac': ['air conditioning'],
    'smoke': ['smoke detector', 'smoke detection'],
    'cable': ['conductor'],
    'cables': ['conductor'],
    'wire': ['conductor'],
    'wires': ['conductor'],
}

# the same bridge, from Egyptian Arabic to the English a code is written in
EXPAND_AR = {
    u'\u0628\u0631\u064a\u0632\u0629': ['receptacle'],
    u'\u0628\u0631\u064a\u0632\u0627\u062a': ['receptacle'],
    u'\u0645\u062e\u0631\u062c': ['outlet', 'receptacle'],
    u'\u0645\u062e\u0627\u0631\u062c': ['outlet'],
    u'\u062a\u0623\u0631\u064a\u0636': ['grounding', 'earthing'],
    u'\u0642\u0627\u0637\u0639': ['circuit breaker'],
    u'\u0642\u0648\u0627\u0637\u0639': ['circuit breaker'],
    u'\u0644\u0648\u062d\u0629': ['panelboard', 'switchboard'],
    u'\u0643\u0627\u0628\u0644': ['conductor', 'cable'],
    u'\u0643\u0627\u0628\u0644\u0627\u062a': ['conductor', 'cable'],
    u'\u0645\u0627\u0633\u0648\u0631\u0629': ['conduit'],
    u'\u0645\u0648\u0627\u0633\u064a\u0631': ['conduit', 'raceway'],
    u'\u0645\u0636\u062e\u0629': ['pump'],
    u'\u0645\u0636\u062e\u0627\u062a': ['pump'],
    u'\u0645\u0648\u0644\u062f': ['generator'],
    u'\u0645\u062d\u0648\u0644': ['transformer'],
    u'\u0625\u0646\u0627\u0631\u0629': ['luminaire', 'lighting'],
    u'\u0625\u0636\u0627\u0621\u0629': ['luminaire', 'lighting'],
    u'\u062a\u0643\u064a\u064a\u0641': ['air conditioning', 'hvac'],
    u'\u062d\u0631\u064a\u0642': ['fire'],
    u'\u0625\u0646\u0630\u0627\u0631': ['fire alarm', 'alarm'],
    u'\u0625\u0637\u0641\u0627\u0621': ['firefighting', 'sprinkler'],
    u'\u0645\u0633\u0627\u0641\u0629': ['clearance', 'working space'],
    u'\u0627\u0631\u062a\u0641\u0627\u0639': ['height'],
    u'\u0639\u0645\u0642': ['depth'],
    u'\u0623\u062d\u0645\u0627\u0644': ['load'],
    u'\u062c\u0647\u062f': ['voltage'],
    u'\u062a\u064a\u0627\u0631': ['current'],
    u'\u0628\u0637\u0627\u0631\u064a\u0629': ['battery'],
    u'\u0645\u0635\u0639\u062f': ['lift', 'elevator'],
}

EXPAND.update(EXPAND_AR)

# a small cache: engineers repeat the same searches all day, and an answer that
# took a second the first time should not take a second again
_CACHE = {}
_CACHE_LIMIT = 200


def _cache_key(query, document_ids, kinds, limit, offset):
    return (query.lower(), tuple(sorted(document_ids or [])),
            tuple(sorted(kinds or [])), limit, offset)


def clear_cache():
    _CACHE.clear()


def fold_arabic(text):
    body = text
    for source, target in ARABIC_FOLD:
        body = body.replace(source, target)
    return body


def looks_like_a_clause(query):
    body = query.strip()
    return bool(CLAUSE_QUERY.match(body) or ARABIC_CLAUSE_QUERY.match(body))


def table_from(query):
    """('table', '310.16') when the engineer asked for a table by name."""
    found = TABLE_QUERY.match(query.strip())
    if not found:
        return None
    kind = found.group(1).lower()
    if kind in (u'جدول',):
        kind = 'table'
    elif kind in (u'شكل',):
        kind = 'figure'
    return kind, found.group(2)


def clause_number_from(query):
    body = query.strip()
    found = ARABIC_CLAUSE_QUERY.match(body)
    if found:
        return found.group(1)
    return body


def fts_query(query):
    """A safe FTS5 expression from what the engineer typed.

    Quoted phrases stay phrases; every other word becomes a term. Arabic
    letter variants are folded into an OR so a search for "مادة" also finds
    "ماده", which is how the same word is often typed.
    """
    body = query.strip()
    if not body:
        return ''
    pieces = []
    for match in re.finditer(r'"([^"]+)"|(\S+)', body):
        phrase, word = match.group(1), match.group(2)
        if phrase:
            pieces.append('"%s"' % phrase.replace('"', ''))
            continue
        cleaned = re.sub(r'[^\w\u0600-\u06FF\-\.]', ' ', word).strip()
        if not cleaned:
            continue
        folded = fold_arabic(cleaned)
        variants = [cleaned]
        if folded != cleaned:
            variants.append(folded)
        for variant in list(variants):
            for extra in EXPAND.get(variant.lower(), []):
                if extra not in variants:
                    variants.append(extra)
        if len(variants) == 1:
            pieces.append('"%s"' % variants[0])
        else:
            pieces.append('(' + ' OR '.join('"%s"' % value
                                            for value in variants) + ')')
    return ' AND '.join(pieces)


def search(connection, query, document_ids=None, kinds=None, limit=20,
           offset=0, allow_widened=False):
    """Hits from clauses, then pages, both with their citation."""
    query = (query or '').strip()
    if not query:
        return {'query': query, 'hits': [], 'total': 0, 'mode': 'empty'}
    document_ids = [int(value) for value in (document_ids or []) if value]
    kinds = kinds or []

    named = table_from(query)
    if named is not None:
        exact = _exact_clause(connection, named[1], document_ids, limit,
                              kind=named[0])
        if exact:
            return {'query': query, 'hits': exact, 'total': len(exact),
                    'mode': named[0]}
        return {'query': query, 'hits': [], 'total': 0, 'mode': named[0]}

    if looks_like_a_clause(query):
        exact = _exact_clause(connection, clause_number_from(query),
                              document_ids, limit)
        if exact:
            return {'query': query, 'hits': exact, 'total': len(exact),
                    'mode': 'clause'}

    key = _cache_key(query, document_ids, kinds, limit, offset) + (
        allow_widened,)
    cached = _CACHE.get(key)
    if cached is not None:
        return cached

    expression = fts_query(query)
    if not expression:
        return {'query': query, 'hits': [], 'total': 0, 'mode': 'empty'}
    hits = _clause_search(connection, expression, document_ids, kinds,
                          limit, offset)
    mode = 'clause'
    if not hits and allow_widened:
        # every term at once is a strict question. For a person searching, it
        # is worth accepting any of them before giving up, so one word the code
        # does not use cannot hide the clause. The assistant never asks for
        # this: an answer built on half a match is worse than a refusal.
        loose = expression.replace(' AND ', ' OR ')
        if loose != expression:
            hits = _clause_search(connection, loose, document_ids, kinds,
                                  limit, offset)
            mode = 'widened'
    if not hits:
        hits = _page_search(connection, expression, document_ids, limit,
                            offset)
        mode = 'page'
    if hits and mode in ('clause', 'widened'):
        hits = _rank_by_use(connection, hits)
    result = {'query': query, 'hits': hits, 'total': len(hits), 'mode': mode}
    if len(_CACHE) < _CACHE_LIMIT:
        _CACHE[key] = result
    return result


DOCUMENT_COLUMNS = """
    d.id AS document_id, d.title AS document_title, d.code_name,
    d.edition, d.year, d.publisher, d.confidence, d.access_rights,
    d.source_url
"""


def _exact_clause(connection, number, document_ids, limit, kind=None):
    sql = ('SELECT c.id AS clause_id, c.number, c.title, c.kind, c.body,'
           ' c.x0, c.y0, c.x1, c.y1, c.boxes, p.id AS page_id,'
           ' p.pdf_index, p.printed_label, p.width, p.height,'
           ' p.text AS page_text, ' + DOCUMENT_COLUMNS +
           ' FROM clauses c'
           ' JOIN pages p ON p.id = c.page_id'
           ' JOIN documents d ON d.id = c.document_id'
           ' WHERE c.number = ? OR c.number LIKE ?'
           ' OR c.number = ? OR c.number = ?')
    # a clause number also brings its sub-clauses: 210.52 finds 210.52(A);
    # a table is asked for as "Table 310.16" but stored as "Table 310.16"
    parameters = [number, number + '%',
                  'Table ' + number, 'Figure ' + number]
    if kind:
        sql += ' AND c.kind = ?'
        parameters.append(kind)
    if document_ids:
        sql += ' AND c.document_id IN (%s)' % ', '.join(
            ['?'] * len(document_ids))
        parameters += document_ids
    sql += ' ORDER BY d.code_name, p.pdf_index, c.number LIMIT ?'
    parameters.append(limit)
    rows = connection.execute(sql, parameters).fetchall()
    return [_hit(dict(row), None, 0.0) for row in rows]


def _clause_search(connection, expression, document_ids, kinds, limit,
                   offset):
    sql = ('SELECT c.id AS clause_id, c.number, c.title, c.kind, c.body,'
           ' c.x0, c.y0, c.x1, c.y1, c.boxes, p.id AS page_id,'
           ' p.pdf_index, p.printed_label, p.width, p.height,'
           ' p.text AS page_text,'
           ' snippet(clauses_fts, -1, \'[[\', \']]\', \' … \', 24) AS snip,'
           ' bm25(clauses_fts, 6.0, 3.0, 1.0) AS score, ' + DOCUMENT_COLUMNS +
           ' FROM clauses_fts'
           ' JOIN clauses c ON c.id = clauses_fts.rowid'
           ' JOIN pages p ON p.id = c.page_id'
           ' JOIN documents d ON d.id = c.document_id'
           ' WHERE clauses_fts MATCH ?')
    parameters = [expression]
    if document_ids:
        sql += ' AND c.document_id IN (%s)' % ', '.join(
            ['?'] * len(document_ids))
        parameters += document_ids
    if kinds:
        sql += ' AND c.kind IN (%s)' % ', '.join(['?'] * len(kinds))
        parameters += kinds
    sql += ' ORDER BY score LIMIT ? OFFSET ?'
    parameters += [limit, offset]
    rows = connection.execute(sql, parameters).fetchall()
    return [_hit(dict(row), row['snip'], row['score']) for row in rows]


def _page_search(connection, expression, document_ids, limit, offset):
    sql = ('SELECT NULL AS clause_id, \'\' AS number, \'\' AS title,'
           ' \'page\' AS kind, \'\' AS body, NULL AS x0, NULL AS y0,'
           ' NULL AS x1, NULL AS y1, \'[]\' AS boxes, p.id AS page_id,'
           ' p.pdf_index, p.printed_label, p.width, p.height,'
           ' p.text AS page_text,'
           ' snippet(pages_fts, 0, \'[[\', \']]\', \' … \', 24) AS snip,'
           ' bm25(pages_fts) AS score, ' + DOCUMENT_COLUMNS +
           ' FROM pages_fts'
           ' JOIN pages p ON p.id = pages_fts.rowid'
           ' JOIN documents d ON d.id = p.document_id'
           ' WHERE pages_fts MATCH ?')
    parameters = [expression]
    if document_ids:
        sql += ' AND p.document_id IN (%s)' % ', '.join(
            ['?'] * len(document_ids))
        parameters += document_ids
    sql += ' ORDER BY score LIMIT ? OFFSET ?'
    parameters += [limit, offset]
    rows = connection.execute(sql, parameters).fetchall()
    return [_hit(dict(row), row['snip'], row['score']) for row in rows]


def _rank_by_use(connection, hits):
    """Nudge the clauses this engineer actually opens to the top.

    The full-text score still decides almost everything; the nudge is small
    enough that a better textual match always wins. It is memory of his own
    work, not a guess about what he wants.
    """
    ids = [hit['clause_id'] for hit in hits if hit.get('clause_id')]
    if not ids:
        return hits
    try:
        from electra import store
        usage = store.usage_map(connection, ids)
    except Exception:
        return hits
    if not usage:
        return hits
    for hit in hits:
        opens = usage.get(hit.get('clause_id'), 0)
        if opens:
            hit['opens'] = opens
            hit['score'] = (hit.get('score') or 0) - 0.35 * min(opens, 12) / 12.0
    return sorted(hits, key=lambda item: item.get('score') or 0)


def _hit(row, snippet, score):
    body = row.get('body') or ''
    if not snippet:
        snippet = (body[:280] + u' …') if len(body) > 280 else body
    if not snippet.strip():
        # a heading with nothing under it still has to show something, and
        # the page it sits on is the honest thing to show
        page_text = (row.get('page_text') or '').strip().replace('\n', ' ')
        snippet = (page_text[:280] + u' …') if len(page_text) > 280 else page_text
    return {
        'clause_id': row.get('clause_id'),
        'document_id': row.get('document_id'),
        'document_title': row.get('document_title'),
        'code_name': row.get('code_name'),
        'edition': row.get('edition'),
        'year': row.get('year'),
        'publisher': row.get('publisher'),
        'confidence': row.get('confidence'),
        'access_rights': row.get('access_rights'),
        'source_url': row.get('source_url'),
        'number': row.get('number') or '',
        'title': row.get('title') or '',
        'kind': row.get('kind') or 'clause',
        'snippet': snippet,
        'page_id': row.get('page_id'),
        'pdf_index': row.get('pdf_index'),
        'printed_label': row.get('printed_label') or '',
        'page_width': row.get('width'),
        'page_height': row.get('height'),
        'boxes': row.get('boxes') or '[]',
        'score': score,
        'citation': citation(row),
    }


def citation(row):
    """'NEC 2023, Section 210.52, printed page 70-51, PDF page 52'."""
    pieces = []
    code = row.get('code_name') or row.get('document_title') or ''
    edition = row.get('edition') or row.get('year') or ''
    if code:
        pieces.append((code + ' ' + edition).strip())
    if row.get('number'):
        label = row.get('kind')
        prefix = {'table': 'Table', 'figure': 'Figure'}.get(label, 'Clause')
        pieces.append('%s %s' % (prefix, row['number']))
    if row.get('printed_label'):
        pieces.append('printed page %s' % row['printed_label'])
    if row.get('pdf_index') is not None:
        pieces.append('PDF page %d' % (int(row['pdf_index']) + 1))
    return ', '.join(pieces)
