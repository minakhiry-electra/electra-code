# -*- coding: utf-8 -*-
"""Reading a table that was flattened into a line of text.

A code's table is where the numbers actually live: "the clear distance shall
not be less than indicated in Table K-1" states no distance at all. Until the
table's own rows, columns and notes are recovered, a comparison can only say
"see the table", and the one thing an engineer wants - 3 ft here, 3.5 ft there,
under the same condition - is exactly what is missing.

So this module takes the flattened text the indexer stored and rebuilds what
the table said:

* the columns, with the condition each one belongs to (Condition A, (a), (b) ...)
  and the unit printed over it,
* the rows, each with the range it applies to (0-150 volts, 151-600 volts) and
  the printed value in every column, footnote markers kept on the cell they
  were printed on,
* the notes underneath, with the ones that define a condition kept as that
  condition's text, and the ones that only convert a unit marked as such and
  never read as a requirement.

Nothing here guesses. A row whose cells cannot be lined up with the columns is
kept as unreadable rather than filled in, a condition that cannot be matched to
the clause is reported as not stated rather than picked by position, and the
lookup for a citing clause returns what it could establish plus what it could
not.
"""

import re

SUP = re.compile(r'<sup>\s*([0-9A-Za-z]+)\s*</sup>')

# a range a table row applies to: 0-150, 151-600, 601-7,500
RANGE = re.compile(r'\b(\d[\d,]*(?:\.\d+)?)\s*[-\u2013]\s*(\d[\d,]*(?:\.\d+)?)\b')

# a printed cell: an optional footnote marker, the number, an optional marker
CELL = re.compile(r'\s*(?:\[(\d+)\])?\s*'
                  r'(\d+(?:[.,]\d+)?(?:[\u00bd\u00bc\u00be])?|[\u00bd\u00bc\u00be])'
                  r'(?:\[(\d+)\])?')

FRACTIONS = {u'\u00bd': 0.5, u'\u00bc': 0.25, u'\u00be': 0.75}

UNIT_WORDS = {
    'feet': 'ft', 'foot': 'ft', 'ft': 'ft', 'ft.': 'ft',
    'inch': 'in', 'inches': 'in', 'in': 'in', 'in.': 'in',
    'mm': 'mm', 'millimetre': 'mm', 'millimeter': 'mm',
    'cm': 'cm', 'm': 'm', 'meter': 'm', 'meters': 'm', 'metre': 'm',
    'metres': 'm',
}

# a note that only converts a unit: it is not a requirement
CONVERSION = re.compile(r'=\s*\d+(?:[.,]\d+)?\s*(?:mm|cm|m|ft|in|inch|inches)\b'
                        r'|one\s+(?:foot|metre|meter|inch)\s*=', re.IGNORECASE)

CONDITION_LABEL = re.compile(r'\(\s*([a-z])\s*\)|Condition\s+([A-Z])\b')


def normalise(text):
    """Footnote markers in one shape: <sup>2</sup> becomes [2]."""
    return SUP.sub(lambda found: u'[%s]' % found.group(1), text or u'')


def _number(text):
    text = (text or u'').replace(u',', u'.')
    if text in FRACTIONS:
        return FRACTIONS[text]
    found = re.match(r'(\d+(?:\.\d+)?)([\u00bd\u00bc\u00be])?$', text)
    if not found:
        return None
    value = float(found.group(1))
    if found.group(2):
        value += FRACTIONS[found.group(2)]
    return value


def _unit(token):
    return UNIT_WORDS.get((token or u'').strip().lower().rstrip('.,'))


def _conditions_in(head):
    """The condition labels over the columns, in the order they were printed."""
    labels = []
    for match in CONDITION_LABEL.finditer(head):
        label = match.group(1) or match.group(2)
        labels.append(label.lower() if match.group(1) else label)
    return labels


def _units_in(head):
    units = []
    for token in re.findall(r"[A-Za-z]+\.?", head):
        unit = _unit(token)
        if unit:
            units.append(unit)
    return units


def _columns(head, width):
    """One entry per printed column: its condition and its unit.

    Two shapes are common: a unit over each condition (Feet, Feet, Feet) and two
    units over each condition (m ft m ft m ft). Anything else is reported with
    whatever is known, and a column with no known unit is not used for a value.
    """
    labels = _conditions_in(head)
    units = _units_in(head)
    columns = []
    if labels and units and len(units) == len(labels):
        for label, unit in zip(labels, units):
            columns.append({'condition': label, 'unit': unit})
    elif labels and units and len(units) == 2 * len(labels):
        for label in labels:
            for unit in ('m', 'ft'):
                columns.append({'condition': label, 'unit': unit})
    elif units and len(units) == width:
        for unit in units:
            columns.append({'condition': None, 'unit': unit})
    elif labels and len(labels) == width:
        for label in labels:
            columns.append({'condition': label, 'unit': None})
    else:
        for position in range(width):
            columns.append({'condition': None, 'unit': None})
    return columns


def _rows(text):
    """Every data row: the range it applies to and the cells printed in it."""
    rows = []
    for match in RANGE.finditer(text):
        start = match.end()
        cells = []
        cursor = start
        while True:
            if RANGE.match(text, cursor):
                break             # the next row starts here, not another cell
            found = CELL.match(text, cursor)
            if not found:
                break
            marker = found.group(1) or found.group(3)
            raw = (found.group(2) or u'').strip()
            if not raw:
                break
            cells.append({'raw': raw, 'value': _number(found.group(2)),
                          'footnote': marker})
            cursor = found.end()
            while cursor < len(text) and text[cursor] == ' ':
                cursor += 1
        rows.append({'label': u'%s-%s' % (match.group(1), match.group(2)),
                     'low': _number(match.group(1)),
                     'high': _number(match.group(2)),
                     'cells': cells, 'start': match.start(),
                     'end': cursor})
    return rows


def _note_parts(text):
    """The notes under a table, split at their printed numbers or labels."""
    parts = []
    for match in re.finditer(r'(?:^|\s)\[(\d+)\]\s*', text):
        parts.append((match.group(1), match.end()))
    if not parts:
        # "Notes to Table S-1: 1. ... 2. ..." is the other shape: the numbers
        # run in order and are never a year or a quantity inside a sentence
        start_at = 0
        lead = re.search(r'Notes?\s+to\s+Table[^:]*:\s*', text, re.IGNORECASE)
        if lead:
            start_at = lead.end()
        expected = 1
        for match in re.finditer(r'(?:^|\s)(\d{1,2})\.\s+(?=[A-Z])', text):
            if match.start(1) < start_at:
                continue
            if int(match.group(1)) != expected:
                continue
            parts.append((match.group(1), match.end()))
            expected += 1
    notes = []
    for index, (number, start) in enumerate(parts):
        end = parts[index + 1][1] if index + 1 < len(parts) else len(text)
        body = text[start:end].strip()
        # the next note's marker starts the slice; cut it back off
        body = re.sub(r'\s*\[\d+\]\s*$', u'', body).strip()
        if body:
            notes.append({'number': number, 'text': body})
    return notes


def _definitions(text, labels):
    """The text that defines each condition, taken from where it is printed.

    A note that says "Conditions (a), (b), and (c) are as follows" lists the
    labels before it defines them, so the definitions are read from after that
    sentence, and a label followed by a comma or by "and" is a mention, not the
    start of a definition.
    """
    found = {}
    marks = []
    start_at = 0
    lead = re.search(r'as\s+follows\s*:?', text, re.IGNORECASE)
    if lead:
        start_at = lead.end()
    for match in CONDITION_LABEL.finditer(text, start_at):
        label = match.group(1) or match.group(2)
        label = label.lower() if match.group(1) else label
        if labels and label not in labels:
            continue
        after = text[match.end():match.end() + 6].lstrip()
        if after[:1] in (u',', u'and', u'or') or after.lower().startswith('and '):
            continue
        marks.append((label, match.start(), match.end()))
    for index, (label, _start, end) in enumerate(marks):
        stop = marks[index + 1][1] if index + 1 < len(marks) else len(text)
        body = text[end:stop].strip()
        body = re.sub(r'^[-\u2013:]\s*', u'', body)
        body = re.sub(r'\s*\[\d+\]\s*$', u'', body).strip()
        # a definition ends where the next note begins: "space. 3. Working
        # space is not required" is the next note, not part of this condition
        following = re.search(r'\s\[\d+\]|\s\d{1,2}\.\s+[A-Z]', body)
        if following:
            body = body[:following.start()].strip()
        if body and label not in found:
            found[label] = body
    return found


def parse(body, continuations=()):
    """A table as it was printed: rows, columns, conditions and notes.

    ``continuations`` are the blocks of text that followed the table on the
    page: a long footnote often spills past the table's own block, and reading
    only the table's block would cut a condition's definition in half.
    """
    text = normalise(u' '.join([body or u''] + [part or u''
                                                for part in continuations]))
    text = re.sub(r'\s+', u' ', text).strip()
    rows = _rows(text)
    if not rows:
        return {'ok': False, 'reason': 'no_rows', 'text': text,
                'rows': [], 'columns': [], 'conditions': {}, 'notes': []}
    first = rows[0]['start']
    last = max(row['end'] for row in rows)
    head = text[:first]
    tail = text[last:]
    width = max(len(row['cells']) for row in rows)
    columns = _columns(head, width)
    labels = [column['condition'] for column in columns
              if column['condition']]
    notes = _note_parts(tail)
    definitions = _definitions(tail, set(labels))
    conditions = []
    for label in labels:
        if label in [entry['label'] for entry in conditions]:
            continue
        conditions.append({'label': label, 'text': definitions.get(label, u'')})
    clean = []
    unreadable = []
    for row in rows:
        if len(row['cells']) != len(columns):
            unreadable.append({'label': row['label'],
                               'cells': [cell['raw'] for cell in row['cells']]})
            continue
        cells = []
        for column, cell in zip(columns, row['cells']):
            cells.append({'condition': column['condition'],
                          'unit': column['unit'],
                          'value': cell['value'],
                          'raw': cell['raw'],
                          'footnote': cell['footnote']})
        clean.append({'label': row['label'], 'low': row['low'],
                      'high': row['high'], 'cells': cells})
    conversions = [note for note in notes
                   if CONVERSION.search(note['text'])]
    return {
        'ok': bool(clean) and any(column['unit'] for column in columns),
        'reason': u'' if clean else 'columns_do_not_line_up',
        'rows': clean,
        'unreadable': unreadable,
        'columns': columns,
        'conditions': conditions,
        'notes': notes,
        'conversions': conversions,
        'head': head,
        'text': text,
    }


VOLTAGE_RANGE = [
    (re.compile(r'(\d[\d,]*)\s*volts?\s*(?:or|,)?\s*(?:less|fewer)',
                re.IGNORECASE), 'under'),
    (re.compile(r'not\s+(?:over|more\s+than|exceeding)\s+(\d[\d,]*)\s*volts?',
                re.IGNORECASE), 'under'),
    (re.compile(r'over\s+(\d[\d,]*)\s*volts?', re.IGNORECASE), 'over'),
    (re.compile(r'(\d[\d,]*)\s*(?:volts?)?\s*(?:to|\u2013|-)\s*(\d[\d,]*)'
                r'\s*volts?', re.IGNORECASE), 'span'),
    # a single stated voltage is a point, not a band from zero: "at 400 volts"
    # is the row that holds 400, not every row under it
    (re.compile(r'(\d[\d,]*)\s*volts?\b', re.IGNORECASE), 'point'),
]


def _voltage(clause_text):
    """The voltage a clause states it applies to, as (low, high) or None."""
    text = clause_text or u''
    for pattern, kind in VOLTAGE_RANGE:
        found = pattern.search(text)
        if not found:
            continue
        if kind == 'span':
            return (_number(found.group(1)), _number(found.group(2)))
        value = _number(found.group(1))
        if value is None:
            continue
        if kind == 'under':
            return (0.0, value)
        if kind == 'point':
            return (value, value)
        return (value, float('inf'))
    return None


STOP = set(u"""a an the of to in on for and or by with at as is are be
shall must any all other from per than that this these those it its
where when which who whom whose into over under between within each such
same more most less least then there their they them we our you your may can
should would could will""".split())

# words that turn a condition into its opposite: "no live or grounded parts"
# is not "grounded parts", and dropping these would let one condition match the
# other one's clause
KEEP = set(u'no not without except only'.split())


def _words(text):
    found = set()
    for word in re.findall(r'[a-z]+', (text or u'').lower()):
        if word in KEEP or (word not in STOP and len(word) > 3):
            found.add(word)
    return found


def _condition_for(clause_text, conditions):
    """Which condition the clause itself names, if it names one.

    A condition is matched on the words of its own definition, never on its
    letter: two codes can letter their conditions differently, and picking by
    position is how a table cell ends up attached to the wrong requirement.
    """
    words_here = _words(clause_text)
    if not words_here:
        return None, 0.0
    best = (None, 0.0)
    for condition in conditions:
        own = _words(condition['text'])
        if not own:
            continue
        shared = own & words_here
        if len(shared) < 3:
            continue
        share = float(len(shared)) / float(len(own))
        # every word of the definition has to be there: a clause that says
        # "exposed live parts" has not said "and grounded parts on the other
        # side", and that difference is the whole point of the condition
        if share < 1.0:
            continue
        if share > best[1]:
            best = (condition['label'], share)
    if best[1] < 1.0:
        return None, best[1]
    return best


def lookup(table, clause_text):
    """What a citing clause's table says about that clause.

    Returns the rows whose range covers the voltage the clause states, the
    condition the clause names (or None when it names none), the notes that
    travel with the table, and a plain reason when nothing could be resolved.
    A conversion note is never returned as a value.
    """
    if not table or not table.get('ok'):
        return {'resolved': False, 'reason': (table or {}).get('reason')
                or 'table_not_read', 'rows': [], 'condition': None,
                'notes': [], 'conversions': []}
    voltage = _voltage(clause_text)
    if voltage is None:
        # the clause names no voltage: every row of the table is carried, and
        # said to come from the table rather than from the clause, so nothing
        # is read as a scope the clause never stated
        label, share = _condition_for(clause_text,
                                      table.get('conditions') or [])
        return {'resolved': True, 'scope_from': 'table',
                'reason': 'clause_states_no_voltage',
                'condition': label, 'condition_share': round(share, 3),
                'voltage': None,
                'rows': table.get('rows') or [],
                'conditions': table.get('conditions') or [],
                'notes': table.get('notes') or [],
                'conversions': table.get('conversions') or []}
    low, high = voltage
    rows = [row for row in table.get('rows') or []
            if row['high'] is not None and row['low'] is not None
            and row['low'] <= high and row['high'] >= low]
    if not rows:
        return {'resolved': False, 'reason': 'no_row_for_that_voltage',
                'rows': [], 'condition': None, 'voltage': [low, high],
                'notes': table.get('notes') or [],
                'conversions': table.get('conversions') or [],
                'table_rows': table.get('rows') or [],
                'conditions': table.get('conditions') or []}
    label, share = _condition_for(clause_text, table.get('conditions') or [])
    return {
        'resolved': True,
        'scope_from': 'clause',
        'condition': label,
        'condition_share': round(share, 3),
        'reason': u'' if label else 'clause_names_no_condition',
        'voltage': [low, high],
        'rows': rows,
        'conditions': table.get('conditions') or [],
        'notes': table.get('notes') or [],
        'conversions': table.get('conversions') or [],
    }

# the words a condition's own definition is made of: the comparison uses this
# to pair two codes' conditions by what they say, never by their letter
condition_words = _words
