# -*- coding: utf-8 -*-
"""Lining two codes up requirement by requirement.

The comparison an engineer wants is not "find the same word in both books". It
is: here is the requirement, here is what each code says about it, here is
where they part company, and here is what one of them covers and the other
does not mention at all.

So the alignment key is the taxonomy, not the words. Every clause is filed under
the work area it names (``electra.systems``), and then under the finest thing
the map has for that area: a subtopic where one matches. Two clauses from
different codes meet in a row because they answer the same requirement, not
because they happen to share a noun.

Three rules keep it honest.

* Nothing is invented. A row exists only when at least one clause is filed
  under its key; a clause that names no area is reported as unplaced, never
  pushed into a pairing.
* A one-sided row is a fact about the index, not about the code: the key has
  clauses from one code and none from the other, which means no matching
  indexed clause was found in that code's library. It is shown as a one-sided
  row, not left out, and it never claims the other code is silent on the
  requirement: a clause the taxonomy failed to place looks exactly the same
  from here, so every one-sided row says "no matching indexed clause found"
  and the unplaced clauses are listed with their citations beside it.
* Numbers are read as written, with their units, and never converted. The row
  says which code states which value.
"""

import re

from electra import assistant
from electra import store
from electra import systems
from electra import taxonomy

# words that carry no topic, so they must not decide one
STOP = set(u"""a an the of to in on for and or by with without at as is are be
shall must not no any all other from per than that this these those it its
where when which who whom whose into over under between within each such
same more most less least than then there their they them we our you your
may can should would could will""".split())

MAX_PER_SIDE = 5          # clauses shown per code per row
MIN_TOPIC_SHARE = 0.40    # of the subtopic's own weight the text must cover

# units that measure the same thing, with the factor that makes them
# comparable. The value on screen is always the one the code printed; this is
# only used to decide whether two codes actually disagree.
FAMILIES = {
    'length': {'mm': 0.001, 'cm': 0.01, 'm': 1.0, 'km': 1000.0,
               'in': 0.0254, 'ft': 0.3048},
    'time': {'s': 1.0, 'sec': 1.0, 'min': 60.0, 'h': 3600.0, 'hour': 3600.0},
    'current': {'a': 1.0, 'ma': 0.001, 'ka': 1000.0},
    'voltage': {'v': 1.0, 'kv': 1000.0},
    'power': {'w': 1.0, 'kw': 1000.0, 'kva': 1000.0, 'va': 1.0,
              'mva': 1000000.0},
    'temperature': {'c': 1.0, '°c': 1.0, 'k': 1.0},
    'percent': {'%': 1.0},
    'angle': {'deg': 1.0, '°': 1.0},
}


def family_of(unit):
    unit = (unit or u'').strip().lower()
    for name, table in FAMILIES.items():
        if unit in table:
            return name, table[unit]
    return unit or u'other', None
MIN_TOPIC_HITS = 2        # words a subtopic must share with the text
MIN_TOPIC_SHARE = 0.25    # and the share of its own words it must cover


def words(text):
    return [word for word in re.findall(r"[a-z0-9]+", (text or u'').lower())
            if word not in STOP and len(word) > 2]


def topic_for(text, area_key):
    """The subtopic of this area the clause is about: (index, label) or None.

    Words are weighted by how rare they are among this area's own subtopics: a
    word that appears in one of ten subtopics says something, a word that
    appears in six says nothing. A subtopic is only taken when the text covers
    enough of its weight and shares at least one word that belongs to it alone.
    A weaker match leaves the clause at area level, where the pairing is still
    true and no finer claim is made.
    """
    area = taxonomy.by_key(area_key) or {}
    subtopics = area.get('subtopics') or []
    present = set(words(text))
    if not subtopics or not present:
        return None
    split = [words(label) for label in subtopics]
    seen = {}
    for keys in split:
        for word in set(keys):
            seen[word] = seen.get(word, 0) + 1
    weight = lambda word: 1.0 / float(seen.get(word, 1))
    best = None
    for index, keys in enumerate(split):
        if not keys:
            continue
        total = sum(weight(word) for word in keys)
        hit = [word for word in keys if word in present]
        if not hit:
            continue
        share = sum(weight(word) for word in hit) / total
        if share < MIN_TOPIC_SHARE:
            continue
        if not any(seen.get(word) == 1 for word in hit):
            continue
        if best is None or share > best[0]:
            best = (share, index, subtopics[index])
    if best is None:
        return None
    return best[1], best[2]


# The aspects an engineer reads a comparison by. A row is filed under every
# aspect its own clauses speak to, because a requirement can set a distance and
# a scope at the same time. The facet counts are what make the comparison
# usable: "which of these rows are about protection, and how many of those
# actually differ".
ASPECTS = [
    ('dimensions', 'Distances and dimensions', u'مسافات وأبعاد', {
        'height', 'width', 'depth', 'deep', 'clearance', 'clear', 'distance',
        'distances', 'spacing', 'spaced', 'apart', 'length', 'diameter',
        'radius', 'elevation', 'mm', 'cm', 'inch', 'inches', 'ft', 'feet',
        'foot', 'meter', 'meters', 'metre', 'metres', 'millimetre',
        'millimetre', 'millimeters'}),
    ('values', 'Values and numbers', u'قيم وأرقام', {
        'rating', 'rated', 'ampacity', 'voltage', 'volt', 'volts', 'ampere',
        'amperes', 'amp', 'amps', 'current', 'watt', 'watts', 'percent',
        'temperature', 'ohm', 'ohms', 'kilovolt', 'kilowatts', 'kva', 'va',
        'degree', 'degrees', 'hour', 'hours', 'minute', 'minutes', 'second',
        'seconds', 'minimum', 'maximum', 'capacity', 'load', 'frequency'}),
    ('scope', 'Scope and application', u'نطاق التطبيق', {
        'scope', 'applies', 'apply', 'application', 'covered', 'covers',
        'occupancy', 'dwelling', 'premises', 'installation', 'installed',
        'installations', 'permitted', 'suitable', 'used', 'use', 'existing',
        'new', 'building', 'buildings', 'sites', 'wherever'}),
    ('definitions', 'Definitions', u'تعريفات', {
        'means', 'mean', 'defined', 'define', 'definition', 'definitions',
        'term', 'terms', 'interpreted', 'interpretation', 'understood',
        'purpose', 'purposes'}),
    ('protection', 'Protection and coordination', u'حماية وتنسيق', {
        'protection', 'protected', 'protect', 'guard', 'guarded', 'enclosure',
        'enclosures', 'ground', 'grounded', 'grounding', 'bond', 'bonded',
        'bonding', 'insulated', 'insulation', 'barrier', 'cover', 'covers',
        'overcurrent', 'fuse', 'fuses', 'breaker', 'breakers', 'coordination',
        'coordinated', 'selective', 'arc', 'fire', 'fault', 'faults', 'surge',
        'shock', 'hazard', 'hazards'}),
    ('tables', 'Tables', u'جداول', {'table', 'tables', 'tabulated'}),
]

ASPECT_KEYS = [key for key, _name, _ar, _words in ASPECTS]
ASPECT_WORDS = {key: words for key, _name, _ar, words in ASPECTS}
ASPECT_NAME = {key: name for key, name, _ar, _words in ASPECTS}
ASPECT_NAME_AR = {key: ar for key, _name, ar, _words in ASPECTS}


def aspects_for(items):
    """The aspects a row speaks to, from the words and values it carries.

    A row is filed under every aspect it touches, never under just one: a
    clause that sets a clearance and says where it applies belongs in both.
    Numbers decide two aspects on their own - a length is a dimension, any
    other stated quantity is a value - so a row with no shared vocabulary but
    a printed 900 mm is still found under dimensions.
    """
    found = []
    words_here = set()
    for item in items:
        text = u' '.join([item.get('number') or u'', item.get('title') or u'',
                          item.get('full') or u''])
        words_here.update(re.findall(r'[a-z]+', text.lower()))
        if (item.get('kind') or u'') == 'table' or item.get('tables'):
            if 'tables' not in found:
                found.append('tables')
        for entry in item.get('values') or []:
            family, _factor = family_of(entry.get('unit'))
            key = 'dimensions' if family == 'length' else 'values'
            if key not in found:
                found.append(key)
    for key in ASPECT_KEYS:
        if key in found:
            continue
        if words_here & ASPECT_WORDS[key]:
            found.append(key)
    return [key for key in ASPECT_KEYS if key in found]


def _level_rank(level):
    return {1: 0, 2: 1, 3: 2, 4: 3}.get(level, 0)


def _item(row, saved, tables=None):
    snippet = row.get('body') or row.get('page_text') or u''
    snippet = re.sub(r'\s+', u' ', snippet).strip()
    short = snippet[:400] + (u' …' if len(snippet) > 400 else u'')
    citation = search_citation(row)
    values = assistant.extract_values(snippet)
    # a clause that says "not less than indicated in Table S-1" carries no
    # number of its own: the requirement is in the table, so the table's values
    # and its citation come with the clause that points at it
    table_notes = []
    for name in re.findall(r'\bTable\s+([A-Za-z]?[- ]?[0-9]+(?:[.\-][0-9]+)*[A-Za-z]?)',
                           snippet):
        found = (tables or {}).get(name.strip())
        if not found or any(note['table'] == name.strip()
                            for note in table_notes):
            continue
        for entry in found['values']:
            if entry not in values:
                values.append(entry)
        table_notes.append({'table': name.strip(),
                            'citation': found['citation'],
                            'clause_id': found['clause_id'],
                            'page_id': found['page_id']})
    return {
        'clause_id': row['clause_id'],
        'document_id': row['document_id'],
        'number': row.get('number') or u'',
        'title': row.get('title') or u'',
        'kind': row.get('kind') or u'clause',
        'level': _level_rank(row.get('level')),
        'snippet': short,
        'full': snippet,
        'citation': citation,
        'page_id': row.get('page_id'),
        'pdf_index': row.get('pdf_index'),
        'printed_label': row.get('printed_label') or u'',
        'values': values,
        'tables': table_notes,
        'saved': row['clause_id'] in saved,
    }


def search_citation(row):
    pieces = []
    code = row.get('code_name') or row.get('document_title') or u''
    edition = row.get('edition') or row.get('year') or u''
    if code:
        pieces.append((code + u' ' + edition).strip())
    if row.get('number'):
        prefix = {'table': u'Table', 'figure': u'Figure'}.get(
            row.get('kind'), u'Clause')
        pieces.append(u'%s %s' % (prefix, row['number']))
    if row.get('printed_label'):
        pieces.append(u'printed page %s' % row['printed_label'])
    if row.get('pdf_index') is not None:
        pieces.append(u'PDF page %d' % (int(row['pdf_index']) + 1))
    return u', '.join(pieces)


def clauses(connection):
    """Every clause with the page it sits on and the document it belongs to."""
    rows = connection.execute(
        "SELECT c.id AS clause_id, c.document_id, c.number, c.title, c.kind,"
        " c.level, c.body, c.systems, c.page_id, p.pdf_index, p.printed_label,"
        " p.text AS page_text, d.code_name, d.title AS document_title,"
        " d.edition, d.year, d.publisher"
        " FROM clauses c JOIN pages p ON p.id = c.page_id"
        " JOIN documents d ON d.id = c.document_id"
        " ORDER BY c.document_id, c.id").fetchall()
    return [dict(row) for row in rows]


def build(connection, per_side=MAX_PER_SIDE, document_ids=None):
    """The aligned comparison of the codes in the library.

    ``document_ids`` limits the comparison to the codes the engineer picked on
    the screen, in the order they picked them: the first is the left column and
    the second the right one. Without it every code in the library is compared.

    The row key is the work area, because that is the part of the map a clause
    is filed under and it is stable across books. Inside an area the subtopic
    is used as a finer key, but only when it separates the documents the same
    way on both sides: if one code's clause lands on a subtopic and the other's
    lands nowhere, splitting the area would invent a gap that is not there, so
    the area stays one row and the subtopics are shown as labels.
    """
    documents = [dict(row) for row in store.list_documents(connection)]
    library = list(documents)
    if document_ids:
        # the screen sends the ids it was given, so they arrive as text: match
        # them the way a picker does, by what the id says, not by its type
        wanted = [str(document_id) for document_id in document_ids]
        by_id = {str(document['id']): document for document in documents}
        documents = [by_id[document_id] for document_id in wanted
                     if document_id in by_id]
    keep = set(document['id'] for document in documents)
    saved = store.saved_ids(connection)
    rows = [row for row in clauses(connection)
            if not document_ids or row['document_id'] in keep]
    tables_by_document = {}
    for row in rows:
        if (row.get('kind') or '') != 'table':
            continue
        entry = {'values': assistant.extract_values(row.get('body') or u''),
                 'citation': search_citation(row),
                 'clause_id': row['clause_id'],
                 'page_id': row.get('page_id')}
        number = row.get('number') or u''
        bare = re.sub(r'^(?:Table|Figure|جدول|شكل)\s+', u'', number).strip()
        for key in set([number, bare, number.replace(u'Table ', u'').strip()]):
            if key:
                tables_by_document.setdefault(row['document_id'], {})[key] = entry

    placed = 0
    headings = 0
    unplaced = {}
    by_area = {}
    for row in rows:
        if (row.get('kind') or u'clause') == 'heading':
            headings += 1
            continue
        areas = systems.split(row.get('systems') or u'')
        if not areas:
            areas = systems.classify(row.get('title') or u'',
                                     row.get('body') or u'')
        if not areas:
            unplaced.setdefault(row['document_id'], []).append(row)
            continue
        placed += 1
        area_key = areas[0]
        text = u' '.join([row.get('title') or u'', row.get('body') or u''])
        topic = topic_for(text, area_key)
        topic_index = topic[0] if topic else -1
        topic_label = topic[1] if topic else u''
        by_area.setdefault(area_key, {}).setdefault(topic_index, []).append(
            (row, topic_label))

    doc_ids = [document['id'] for document in documents]
    out_rows = []
    if len(documents) < 2:
        by_area = {}          # one code is not a comparison
    for area_key, groups in by_area.items():
        groups = {index: members for index, members in groups.items() if members}
        splits = len(groups) > 1 and all(
            len(set(row['document_id'] for row, _label in members)) > 1
            for members in groups.values())
        if splits:
            for topic_index, members in groups.items():
                out_rows.append(_row(area_key, topic_index, members, doc_ids,
                                     per_side, saved))
        else:
            flat = [pair for members in groups.values() for pair in members]
            out_rows.append(_row(area_key, -1, flat, doc_ids, per_side, saved,
                     tables_by_document))

    out_rows.sort(key=lambda row: (
        0 if row['status'] == 'differ' else 1 if row['status'] == 'gap' else 2,
        taxonomy.by_key(row['area']).get('number', 99)
        if taxonomy.by_key(row['area']) else 99,
        row['area'], row['topic']))

    counts = {
        'documents': len(documents),
        'clauses': len(rows),
        'headings': headings,
        'placed': placed,
        'unplaced': len(rows) - placed - headings,
        'rows': len(out_rows),
        'same': len([row for row in out_rows if row['status'] == 'same']),
        'unrated': len([row for row in out_rows if row['status'] == 'unrated']),
        'differ': len([row for row in out_rows if row['status'] == 'differ']),
        'gaps': len([row for row in out_rows if row['status'] == 'gap']),
    }

    facets = []
    for key in ASPECT_KEYS:
        members = [row for row in out_rows if key in row.get('aspects', [])]
        facets.append({
            'key': key,
            'name': ASPECT_NAME[key],
            'name_ar': ASPECT_NAME_AR[key],
            'rows': len(members),
            'same': len([row for row in members if row['status'] == 'same']),
            'unrated': len([row for row in members
                            if row['status'] == 'unrated']),
            'differ': len([row for row in members if row['status'] == 'differ']),
            'gaps': len([row for row in members if row['status'] == 'gap']),
        })

    unplaced_report = []
    for document_id, entries in unplaced.items():
        document = next((item for item in documents
                         if item['id'] == document_id), {})
        samples = [{'number': entry.get('number') or u'',
                    'title': entry.get('title') or u'',
                    'snippet': re.sub(r'\s+', u' ',
                                      entry.get('body') or u'')[:160],
                    'citation': search_citation(entry),
                    'clause_id': entry['clause_id'],
                    'page_id': entry.get('page_id')}
                   for entry in entries[:5]]
        unplaced_report.append({'document_id': document_id,
                                'code': document.get('code_name')
                                or document.get('title') or u'',
                                'count': len(entries),
                                'samples': samples})

    unread = []
    for document in documents:
        numbered = [row for row in rows
                    if row['document_id'] == document['id']
                    and (row.get('kind') or '') == 'clause'
                    and (row.get('number') or '')]
        if not numbered:
            unread.append({'id': document['id'],
                           'code': document.get('code_name')
                           or document.get('title') or u'',
                           'pages': document.get('page_count') or 0,
                           'clauses': len([row for row in rows
                                           if row['document_id'] == document['id']])})

    return {
        'mode': 'aligned',
        'unread_documents': unread,
        'documents': documents,
        'library': library,
        'selected': [document['id'] for document in documents],
        'aspects': facets,
        'rows': out_rows,
        'counts': counts,
        'disclaimer': 'no_match_not_silence',
        'unplaced': unplaced_report,
        'needs_two': len(documents) < 2,
    }


def _words(text):
    """The words that carry meaning, lowercased."""
    return set(word for word in re.findall(r'[A-Za-z]{4,}', (text or u'').lower())
               if word not in STOP)


def _row(area_key, topic_index, members, doc_ids, per_side, saved,
         tables_by_document=None):
    """One aligned requirement, built from the clauses filed under it."""
    by_doc = {}
    for row, topic_label in members:
        by_doc.setdefault(row['document_id'], []).append((row, topic_label))
    topic_label = u''
    for _row_, label in members:
        if label:
            topic_label = label
            break
    cells = {}
    present = []
    # what the other code says in this row, so the closest clause can be shown
    # instead of whichever one happens to sort first
    # a word that every clause uses says nothing about which clause answers
    # which, so each shared word counts by how rare it is in this row
    frequency = {}
    for document_id, entries in by_doc.items():
        for row_, _label in entries:
            for word in _words((row_.get('title') or u'') + u' ' +
                               (row_.get('body') or u'')):
                frequency[word] = frequency.get(word, 0) + 1
    by_document = {}
    for document_id, entries in by_doc.items():
        words_here = set()
        for row_, _label in entries:
            words_here.update(_words((row_.get('title') or u'') + u' ' +
                                     (row_.get('body') or u'')))
        by_document[document_id] = words_here

    def shape(number):
        """The trailing sub-item pattern, e.g. (1)(i) in 1910.303(g)(1)(i)."""
        groups = re.findall(r'\(([A-Za-z0-9]{1,5})\)', number or u'')
        return tuple(groups[-2:]) if groups else ()

    def parallel(document_id, row_):
        """Codes number parallel requirements the same way: a strong hint."""
        mine = shape(row_.get('number'))
        if not mine:
            return 0.0
        best = 0.0
        for other_id, entries in by_doc.items():
            if other_id == document_id:
                continue
            for other, _label in entries:
                if shape(other.get('number')) == mine:
                    best = 1.0
        return best

    def rarity(document_id, row_):
        others = set()
        for other_id, words_here in by_document.items():
            if other_id != document_id:
                others |= words_here
        score = 0.0
        for word in _words((row_.get('title') or u'') + u' ' +
                           (row_.get('body') or u'')) & others:
            score += 1.0 / max(1, frequency.get(word, 1))
        return score

    for document_id, entries in by_doc.items():
        entries.sort(key=lambda pair: (
            pair[0].get('kind') == 'heading',
            -parallel(document_id, pair[0]),
            -rarity(document_id, pair[0]),
            -_level_rank(pair[0].get('level')),
            -len(pair[0].get('body') or u'')))
        chosen = []
        for row, label in entries[:per_side]:
            item = _item(row, saved,
                         (tables_by_document or {}).get(row['document_id']))
            item['topic'] = label
            chosen.append(item)
        cells[document_id] = chosen
        present.append(document_id)
    missing = [document_id for document_id in doc_ids
               if document_id not in by_doc]
    differences = _differences(cells, present, doc_ids)
    with_values = [document_id for document_id, items in cells.items()
                   if any(item['values'] for item in items)]
    if missing:
        status = 'gap'
    elif differences:
        status = 'differ'
    elif len(with_values) == 1:
        # one code states numbers and the other states none: that is not
        # agreement, it is a comparison that could not be made
        status = 'unrated'
    else:
        status = 'same'
    return {
        'key': u'%s#%d' % (area_key, topic_index),
        'area': area_key,
        'area_name': taxonomy.name_for(area_key),
        'area_name_ar': taxonomy.arabic_for(area_key),
        'topic': topic_label,
        'status': status,
        'aspects': aspects_for([item for items in cells.values()
                                for item in items]),
        'basis': ('no_matching_indexed_clause' if missing
                  else 'possible_match'),
        'cells': cells,
        'missing': missing,
        'differences': differences,
        'clause_count': len(members),
    }


def _differences(cells, present, doc_ids):
    """Which code states which value, when they do not agree.

    Two codes can state the same requirement in different units - 900 mm in one
    and 1.0 m in the other - and that is not a disagreement. So the comparison
    is made inside a family of units, on the comparable value, while what the
    row shows stays exactly as each code printed it.
    """
    by_family = {}
    for document_id, items in cells.items():
        for item in items:
            for entry in item['values']:
                family, factor = family_of(entry['unit'])
                slot = by_family.setdefault(family, {})
                per_document = slot.setdefault(document_id, [])
                written = entry['raw']
                if written not in [seen['raw'] for seen in per_document]:
                    per_document.append({'raw': written,
                                         'value': entry['value'],
                                         'unit': entry['unit'],
                                         'comparable': (None if factor is None
                                                        else round(float(
                                                            entry['value']) *
                                                            factor, 6))})
    found = []
    for family, per_document in by_family.items():
        filled = [document_id for document_id in doc_ids
                  if per_document.get(document_id)]
        if len(filled) < 2:
            continue
        shapes = set()
        for document_id in filled:
            numbers = sorted(entry['comparable']
                             for entry in per_document[document_id]
                             if entry['comparable'] is not None)
            shapes.add(tuple(numbers) if numbers else
                       tuple(entry['raw'] for entry
                             in per_document[document_id]))
        if len(shapes) < 2:
            continue
        found.append({
            'family': family,
            'units': sorted(set(entry['unit'] for document_id in filled
                                for entry in per_document[document_id])),
            'values': {str(document_id): [entry['raw'] for entry
                                          in per_document[document_id]]
                       for document_id in filled},
            'documents': filled,
        })
    found.sort(key=lambda entry: entry['family'])
    return found
