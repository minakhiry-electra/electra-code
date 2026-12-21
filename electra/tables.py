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


# Two codes say the same thing in different words: earthed for grounded,
# energised for live, apparatus for equipment. The matcher works on these
# canonical words, so word order and vocabulary do not decide a match.
SYNONYMS = {
    'live': 'live', 'energized': 'live', 'energised': 'live', 'alive': 'live',
    'dead': 'dead', 'deenergized': 'dead', 'deenergised': 'dead',
    'grounded': 'grounded', 'grounding': 'grounded', 'earthed': 'grounded',
    'earthing': 'grounded', 'ground': 'grounded',
    'guarded': 'guarded', 'insulated': 'guarded', 'insulating': 'guarded',
    'insulation': 'guarded', 'barrier': 'guarded', 'enclosed': 'guarded',
    'part': 'parts', 'parts': 'parts',
    'side': 'sides', 'sides': 'sides',
    'space': 'space', 'spaces': 'space', 'clearance': 'space',
    'clearances': 'space', 'distance': 'space', 'distances': 'space',
    'depth': 'space', 'width': 'space',
    'work': 'working', 'working': 'working',
    'equipment': 'equipment', 'apparatus': 'equipment',
    'switchgear': 'equipment', 'installation': 'equipment',
    'panelboard': 'panelboard', 'panelboards': 'panelboard',
    'switchboard': 'switchboard', 'switchboards': 'switchboard',
    'conductor': 'conductor', 'conductors': 'conductor', 'cable': 'conductor',
    'cables': 'conductor',
    'indoor': 'indoor', 'inside': 'indoor', 'interior': 'indoor',
    'outdoor': 'outdoor', 'outside': 'outdoor', 'exterior': 'outdoor',
    'wet': 'wet', 'damp': 'wet', 'humid': 'wet',
    'metal': 'metal', 'metallic': 'metal',
    'floor': 'floor', 'flooring': 'floor',
}

# words that carry no part of a condition's meaning
GENERIC = set(u"""exposed condition conditions following follow case cases
where when which with without other another such same each every only also
than then there their they them this that these those from into over under
between within shall must may can should would could will have has been being
provide provided providing require required requires state states stated
person persons operate operating operated use used using""".split())

SIDES_BOTH = re.compile(r'\bboth\s+sides\b|\bopposite\s+sides\b|'
                        r'\beither\s+side\b', re.IGNORECASE)
SIDES_OTHER = re.compile(r'\bone\s+side\b[^.]{0,120}?\b(?:other|opposite)\s+side\b|'
                         r'\bone\s+side\b[^.]{0,120}?\b(?:other|opposite)\b',
                         re.IGNORECASE)
# a negation only counts when it sits on the live or grounded parts: "shall
# not be less than" is not a statement about which side is clear
NEGATED_PARTS = re.compile(r'\b(?:no|without|non[-\s]?)\s+(?:\w+\s+){0,3}'
                           r'(?:live|grounded|energized|energised|earthed|'
                           r'exposed)\b', re.IGNORECASE)
RANGE_IN_TEXT = re.compile(r'\b(\d[\d,]*(?:\.\d+)?)\s*[-\u2013]\s*'
                           r'(\d[\d,]*(?:\.\d+)?)\b')


def _canon(word):
    word = (word or u'').lower()
    return SYNONYMS.get(word, word)


def _canon_words(text):
    return [_canon(word) for word in re.findall(r'[a-z]+', (text or u'').lower())]


def first_sentence(text):
    """The part of a condition's note that states the condition itself.

    A printed condition often runs on into a qualification ("... or exposed
    live parts on both sides effectively guarded by insulating material") or a
    second sentence about wire at not over 300 volts. Those are limits on the
    condition, not a second configuration, and reading them as one makes a
    condition look like two different ones at once.
    """
    raw = (text or u'').strip()
    cut = re.search(r'\.\s+[A-Z]', raw)
    if cut:
        return raw[:cut.start() + 1]
    return raw


# a sentence after the primary one that changes who or what the condition
# covers: an alternative configuration, an exclusion, or an exception
EXCEPTION = re.compile(r'\bexcept\b|\bunless\b|\bdoes\s+not\s+apply\b|'
                       r'\bshall\s+not\s+apply\b|\bnot\s+required\b|'
                       r'\bexcluded?\b|\bare\s+not\s+considered\b|'
                       r'\bnot\s+considered\b|\bneed\s+not\b', re.IGNORECASE)
ALTERNATIVE = re.compile(r'\bor\b[^.]{0,90}\b(?:both\s+sides|one\s+side|'
                         r'other\s+side)\b', re.IGNORECASE)


def later_text(text):
    """What a condition's note says after the sentence that states it."""
    raw = (text or u'').strip()
    cut = re.search(r'\.\s+[A-Z]', raw)
    if cut:
        return raw[cut.start() + 1:]
    return u''


def qualifiers(text):
    """Sentences that change what the primary sentence covers.

    A condition's note often ends with "... or exposed live parts on both sides
    effectively guarded by insulating material", "except where ...", "does not
    apply to ...". Those change the requirement, so a match made on the primary
    sentence alone would hide them. They are carried with the condition and
    matched separately, never dropped.
    """
    found = []
    for sentence in re.split(r'(?<=\.)\s+', later_text(text)):
        sentence = sentence.strip()
        if not sentence:
            continue
        if EXCEPTION.search(sentence) or ALTERNATIVE.search(sentence):
            found.append(sentence)
    return found


def signature(text):
    """What a condition says, in the parts that decide whether it applies.

    Three things decide it: which side is live and which side is grounded or
    clear (the configuration), any number the condition states (a voltage or a
    current), and the nouns that name the equipment and the place. The words
    around them are not what makes two conditions the same, so they are not
    what the match is made on.
    """
    raw = first_sentence(text)
    words = _canon_words(raw)
    found = set(words)
    both_hit = SIDES_BOTH.search(raw)
    other_hit = SIDES_OTHER.search(raw)
    # a note can mention both alternatives ("one side ... the other, or both
    # sides ..."): the configuration is the one printed first
    both = bool(both_hit) and not (other_hit and other_hit.start() < both_hit.start())
    other = bool(other_hit) and not both
    grounded = 'grounded' in found
    live = 'live' in found
    negated = bool(NEGATED_PARTS.search(raw))
    # "no live or grounded parts on the other side" is the clear-side case, not
    # the grounded-side one: the negation sits on the same words
    clear_other = negated and (grounded or live)
    nouns = set(word for word in found
                if word not in GENERIC and len(word) > 3)
    ranges = []
    for match in RANGE_IN_TEXT.finditer(raw):
        low, high = _number(match.group(1)), _number(match.group(2))
        if low is not None and high is not None:
            ranges.append((low, high))
    if not ranges:
        single = re.search(r'\b(?:over|above|not\s+over|up\s+to|under)\s+'
                           r'(\d[\d,]*)\s*(?:volts?|v)\b', raw, re.IGNORECASE)
        if single:
            value = _number(single.group(1))
            if value is not None:
                ranges.append((0.0, value))
    return {
        'both_sides': both,
        'other_sides': other,
        'grounded': grounded,
        'live': live,
        'clear_other': clear_other,
        'guarded': 'guarded' in found,
        'operator': 'operator' in found,
        'nouns': nouns,
        'ranges': ranges,
        'qualifiers': qualifiers(text),
        'words': found,
    }


def _range_overlap(left, right):
    for low_a, high_a in left:
        for low_b, high_b in right:
            if low_a <= high_b and high_a >= low_b:
                return True
    return False


def _band_text(band):
    low, high = band
    return u'%s-%s V' % (_pretty(low), _pretty(high))


def _clip(text, limit):
    text = re.sub(r'\s+', u' ', text or u'').strip()
    return text if len(text) <= limit else text[:limit - 1] + u'…'


def _pretty(value):
    if value is None:
        return u'?'
    if float(value) == int(value):
        return unicode(int(value)) if str is bytes else str(int(value))
    return str(value)


def _overlap(left, right):
    """The part of the band two conditions both cover, or None."""
    best = None
    for low_a, high_a in left:
        for low_b, high_b in right:
            low, high = max(low_a, low_b), min(high_a, high_b)
            if low <= high and (best is None or (high - low) > (best[1] - best[0])):
                best = (low, high)
    return best


def _qualifiers_agree(left, right):
    """Two notes with exceptions only match when they carry the same ones."""
    for sentence in left:
        words = _words(sentence)
        if not words:
            continue
        best = 0.0
        for other in right:
            theirs = _words(other)
            if not theirs:
                continue
            share = float(len(words & theirs)) / float(len(words | theirs))
            best = max(best, share)
        if best < 0.6:
            return False, sentence
    return True, left[0] if left else u''


def compare_signatures(left_text, right_text):
    """Do two descriptions pick out the same condition?

    Returns (matched, basis, reason). ``basis`` is what the two were matched
    on, in words a person can check and disagree with. When something both
    sides state does not agree - the configuration, or the numbers - the answer
    is no, and the reason names that part. Nothing is matched on silence: a
    feature only one side states is reported as not stated, not as agreeing.
    """
    left = signature(left_text)
    right = signature(right_text)
    basis = []

    def stated(sig, key):
        return sig.get(key)

    shapes = []
    for sig in (left, right):
        shapes.append('both' if sig['both_sides']
                      else 'other' if sig['other_sides'] else u'')
    if shapes[0] and shapes[1]:
        if shapes[0] != shapes[1]:
            return False, [], 'configuration_differs'
        basis.append('both sides' if shapes[0] == 'both'
                     else 'one side against the other')
    if left['other_sides'] and right['other_sides']:
        if left['clear_other'] != right['clear_other']:
            return False, [], 'other_side_differs'
        basis.append('nothing live or grounded opposite' if left['clear_other']
                     else 'grounded parts opposite')
    if left['guarded'] and right['guarded']:
        basis.append('guarded or insulated')
    if left['operator'] and right['operator']:
        basis.append('operator between')
    if left['ranges'] and right['ranges']:
        overlap = _overlap(left['ranges'], right['ranges'])
        if overlap is None:
            return False, [], 'range_differs'
        # a band that only partly overlaps is not the same band: say which part
        # both cover, so nothing implies the whole range was compared
        if (sorted(left['ranges']) == sorted(right['ranges'])
                or left['ranges'] == right['ranges']):
            basis.append('the same band ' + _band_text(overlap))
        else:
            basis.append('bands overlap at ' + _band_text(overlap) + ' only')
    # an exception or an alternative printed after the primary sentence is part
    # of the condition: a match on the primary phrase alone would hide it
    if bool(left['qualifiers']) != bool(right['qualifiers']):
        carried = (left['qualifiers'] or right['qualifiers'])[0]
        return False, [carried], 'note_states_an_exception'
    if left['qualifiers'] and right['qualifiers']:
        agree, sentence = _qualifiers_agree(left['qualifiers'],
                                            right['qualifiers'])
        if not agree:
            return False, [sentence], 'exceptions_differ'
        basis.append('the same exception: ' + _clip(sentence, 90))
    shared = left['nouns'] & right['nouns']
    if not shared:
        return False, [], 'no_shared_nouns'
    # the longest shared words are the specific ones (panelboard, grounded);
    # the short ones are the words both sentences use anyway
    telling = sorted(shared, key=lambda word: (-len(word), word))[:4]
    basis.append('shares ' + ', '.join(sorted(telling)))
    if len(shared) < 2 and not (left['ranges'] and right['ranges']):
        return False, basis, 'only_one_shared_noun'
    return True, basis, u''


def _condition_for(clause_text, conditions):
    """Which condition the clause itself names, if it names one.

    Matched on what the two descriptions say, never on the condition's letter:
    two codes can letter their conditions differently, and picking by position
    is how a table cell ends up attached to the wrong requirement. A clause
    that describes the same situation in its own words still matches; a clause
    that describes a different one does not.
    """
    if not (clause_text or u'').strip():
        return None, 0.0, [], 'clause_empty'
    # when the table's conditions differ in the situation they describe, a
    # clause that never says which situation it is in cannot be given one of
    # their cells: nouns alone are not enough to choose a column
    shapes = set()
    for condition in conditions or []:
        own = signature(condition.get('text') or u'')
        shapes.add('both' if own['both_sides']
                   else 'other' if own['other_sides'] else u'')
    here = signature(clause_text)
    states_shape = bool(here['both_sides'] or here['other_sides'])
    if len(shapes) > 1 and not states_shape:
        return None, 0.0, [], 'configuration_not_stated'
    best = (None, 0.0, [], 'clause_names_no_condition')
    for condition in conditions or []:
        own = condition.get('text') or u''
        if not own:
            continue
        matched, basis, reason = compare_signatures(clause_text, own)
        if not matched:
            if best[3] == 'clause_names_no_condition':
                best = (None, 0.0, basis, reason)
            continue
        score = float(len(basis))
        if score > best[1]:
            best = (condition['label'], score, basis, u'')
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
        label, share, basis, why = _condition_for(
            clause_text, table.get('conditions') or [])
        return {'resolved': True, 'scope_from': 'table',
                'reason': 'clause_states_no_voltage',
                'condition': label, 'condition_basis': basis,
                'condition_reason': why, 'condition_share': round(share, 3),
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
    label, share, basis, why = _condition_for(clause_text,
                                              table.get('conditions') or [])
    return {
        'resolved': True,
        'scope_from': 'clause',
        'condition': label,
        'condition_basis': basis,
        'condition_reason': why,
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
