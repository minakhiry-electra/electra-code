# -*- coding: utf-8 -*-
"""A cited table: does the comparison carry the right cell, or any cell at all?

Two codes say "not less than indicated in Table X-1" and state no distance of
their own. The distance is in the table, under a row (a voltage band) and a
condition (which side of the working space is live, which is grounded). Getting
that wrong is worse than saying nothing: a cell taken from the wrong column
reads as a real requirement.

So the checks here are about the reader keeping its place: the row it picks, the
condition it matches, the notes it keeps, and the lookups it refuses to make.
The tables below are written for this test, in the flattened shape a PDF text
extractor produces, not copied from any code.
"""

import os
import sys
import tempfile

import harness
from harness import check, equal, finish, section

try:
    import pymupdf
except ImportError:
    import fitz as pymupdf

from electra import align, ingest, store, tables

BANNER = 'TEST DATA - written for this test, not a real code'

TABLE_ONE = (
    'Table X-1 Nominal voltage to ground --- --- --- --- Minimum clear '
    'distance for conditions<sup>1</sup> (a) (b) (c) Feet<sup>2</sup> '
    'Feet<sup>2</sup> Feet<sup>2</sup> 0-150 3 3 3 151-600 3 3\u00bd 4 '
    '<sup>1</sup> Conditions (a), (b), and (c) are as follows: (a) Exposed '
    'live parts on one side and no live or grounded parts on the other side. '
    '(b) Exposed live parts on one side and grounded parts on the other side. '
    '(c) Exposed live parts on both sides of the working space. '
    '<sup>2</sup> Note: For International System of Units (SI): one foot = '
    '0.3048m.'
)

TABLE_TWO = (
    'Table Y-1 Nominal voltage to ground Minimum clear distance for '
    'condition<sup>2</sup><sup>3</sup> --- --- --- --- --- --- --- Condition '
    'A Condition B Condition C m ft m ft m ft 0-150 <sup>1</sup>0.9 '
    '<sup>1</sup>3.0 <sup>1</sup>0.9 <sup>1</sup>3.0 0.9 3.0 151-600 '
    '<sup>1</sup>0.9 <sup>1</sup>3.0 1.0 3.5 1.2 4.0 Notes to Table Y-1: '
    '1. Minimum clear distances may be 0.7 m (2.5 ft) for installations built '
    'before the first of the year. 2. Conditions A, B, and C are as follows: '
    'Condition A - Exposed live parts on one side and no live or grounded '
    'parts on the other side. Condition B - Exposed live parts on one side and '
    'grounded parts on the other side. Condition C - Exposed live parts on '
    'both sides of the working space. 3. Working space is not required in back '
    'of assemblies where there are no adjustable parts on the back.'
)


section('a table is read as rows, conditions and notes')
one = tables.parse(TABLE_ONE)
check('the table was read', one['ok'], one.get('reason'))
equal('two rows', [row['label'] for row in one['rows']], ['0-150', '151-600'])
equal('three conditions, in print order',
      [column['condition'] for column in one['columns']], ['a', 'b', 'c'])
equal('every column keeps its unit',
      sorted(set(column['unit'] for column in one['columns'])), ['ft'])
equal('a fraction is read as printed',
      [cell['value'] for cell in one['rows'][1]['cells']], [3.0, 3.5, 4.0])
equal('the fraction keeps its printed form',
      [cell['raw'] for cell in one['rows'][1]['cells']], ['3', '3\u00bd', '4'])
check('each condition keeps the sentence that defines it',
      all(len(condition['text']) > 20 for condition in one['conditions']),
      [(condition['label'], condition['text']) for condition in one['conditions']])
equal('the conversion note is named as one',
      [note['number'] for note in one['conversions']], ['2'])
check('and it is never a value',
      not any('0.3048' in (cell['raw'] or '')
              for row in one['rows'] for cell in row['cells']))

section('two units over one condition line up as two columns')
two = tables.parse(TABLE_TWO)
check('the table was read', two['ok'], two.get('reason'))
equal('six columns', len(two['columns']), 6)
equal('each condition carries its metre and its foot',
      [(column['condition'], column['unit']) for column in two['columns']],
      [('A', 'm'), ('A', 'ft'), ('B', 'm'), ('B', 'ft'), ('C', 'm'), ('C', 'ft')])
equal('a marker printed on the cell stays on the cell',
      [cell['footnote'] for cell in two['rows'][0]['cells']],
      ['1', '1', '1', '1', None, None])
equal('the last row is read to its own last cell',
      [cell['value'] for cell in two['rows'][1]['cells']],
      [0.9, 3.0, 1.0, 3.5, 1.2, 4.0])
equal('the notes are numbered in order',
      [note['number'] for note in two['notes']], ['1', '2', '3'])
check('a note about a smaller distance is kept as a note, not as a row',
      any('0.7 m' in note['text'] for note in two['notes']))

section('a caption with no grid under it is not a table')
fragment = tables.parse('enclosure front or opening, if they are enclosed.')
equal('nothing is read from it', fragment['ok'], False)
equal('and it says why', fragment['reason'], 'no_rows')

section('a lookup answers only what the clause supports')
cited = ('The distance to live parts operating at 600 volts or less shall not '
         'be less than indicated in Table X-1.')
found = tables.lookup(one, cited)
equal('the rows that cover the clause are carried',
      [row['label'] for row in found['rows']], ['0-150', '151-600'])
equal('the voltage came from the clause', found['scope_from'], 'clause')
equal('no condition is claimed when the clause names none',
      found['condition'], None)
equal('and it says so', found['reason'], 'clause_names_no_condition')

stated = ('Where there are exposed live parts on one side and grounded parts on '
          'the other side, at 400 volts, the distance shall not be less than '
          'indicated in Table X-1.')
named = tables.lookup(one, stated)
equal('a clause that names a condition gets that condition', named['condition'], 'b')
equal('and only the row its voltage falls in',
      [row['label'] for row in named['rows']], ['151-600'])

silent = ('The depth of the working space shall not be less than indicated in '
          'Table X-1.')
quiet = tables.lookup(one, silent)
equal('a clause that states no voltage still carries the table',
      len(quiet['rows']), 2)
equal('but the rows are said to come from the table', quiet['scope_from'], 'table')
equal('and the reason is the clause, not the table',
      quiet['reason'], 'clause_states_no_voltage')


def wrap(text, width=200):
    """A page is written in lines that fit the margin; so is this one."""
    words = text.split()
    lines = []
    line = u''
    for word in words:
        if line and len(line) + 1 + len(word) > width:
            lines.append(line)
            line = word
        else:
            line = (line + u' ' + word).strip()
    if line:
        lines.append(line)
    return lines


def build(path, lines):
    document = pymupdf.open()
    page = document.new_page(width=1400, height=2400)
    page.insert_text((40, 40), BANNER, fontsize=9, color=(0.7, 0, 0))
    y = 80
    for text in lines:
        for piece in wrap(text):
            page.insert_text((40, y), piece, fontsize=10)
            y += 18
    document.save(path)
    document.close()
    return path


folder = tempfile.mkdtemp(prefix='electra-tables-')
connection = store.connect(os.path.join(folder, 'library.db'))
ingest.ingest(connection, build(os.path.join(folder, 'one.pdf'), [
    'Section 300.1 Working clearances',
    'The distance shall not be less than indicated in Table X-1 at 400 volts.',
    'Table X-1',
    TABLE_ONE.split('Table X-1 ', 1)[1],
]), title='Standard One (test data)', code_name='STD-ONE', edition='2026',
    publisher='Test', confidence='C')
ingest.ingest(connection, build(os.path.join(folder, 'two.pdf'), [
    'Clause 9.1 Working clearances',
    'The distance shall not be less than indicated in Table Y-1 at 400 volts.',
    'Table Y-1',
    TABLE_TWO.split('Table Y-1 ', 1)[1],
]), title='Standard Two (test data)', code_name='STD-TWO', edition='2024',
    publisher='Test', confidence='C')

result = align.build(connection)
row = None
for candidate in result['rows']:
    if candidate['tables']:
        row = candidate
        break

section('the comparison carries the cells, not a bare number')
check('a row carries table findings', row is not None,
      [entry['area'] for entry in result['rows']])
if row is not None:
    pairs = set(tuple(finding['conditions']) for finding in row['tables'])
    equal('every condition on both sides is paired, once', len(pairs), 3)
    equal('and each is paired with the one that says the same thing',
          sorted(tuple(sorted(pair, key=str.lower)) for pair in pairs),
          [('a', 'A'), ('b', 'B'), ('c', 'C')])
    equal('one finding per condition, not per cell', len(row['tables']), 3)
    check('the values are the printed ones',
          all(finding['values'] for finding in row['tables']))
    check('and every finding was compared in a unit both codes printed',
          all(finding['unit'] == 'ft' for finding in row['tables']),
          [finding['unit'] for finding in row['tables']])
    equal('the row does not claim agreement the clauses did not state',
          row['status'], 'unrated')
    equal('and it says why', row['table_reason'],
          'tables_agree_condition_not_stated')
    check('no cell is invented for a condition that was not stated',
          all(not finding['conditions_stated'] for finding in row['tables']))
    equal('the row is still filed under the tables aspect',
          'tables' in row['aspects'], True)
    for aspect in result['aspects']:
        members = [entry for entry in result['rows']
                   if aspect['key'] in entry['aspects']]
        equal('the facet count still matches the rows for ' + aspect['key'],
              aspect['rows'], len(members))

section('the same condition in another code\'s words still matches')
CONDITION_B = ('Exposed live parts on one side and grounded parts on the other '
               'side.')
paraphrase = ('The equipment stands with live conductors on one side and '
              'earthed metal on the other side.')
matched, basis, reason = tables.compare_signatures(paraphrase, CONDITION_B)
check('a paraphrase of the same situation matches', matched, reason)
check('and it says what it matched on', bool(basis), basis)
check('the words it matched on are readable',
      any('one side' in line or 'grounded' in line for line in basis), basis)
clear_side = ('Live parts on one side and no live or grounded parts on the '
              'other side.')
check('the clear-side condition is not the same as the grounded-side one',
      not tables.compare_signatures(clear_side, CONDITION_B)[0])
both_sides = 'Live parts on both sides of the working space.'
check('both sides is not one side',
      not tables.compare_signatures(both_sides, CONDITION_B)[0])
check('and the reason names the part that did not match',
      tables.compare_signatures(both_sides, CONDITION_B)[2] ==
      'configuration_differs',
      tables.compare_signatures(both_sides, CONDITION_B)[2])

section('a range that genuinely differs never matches')
low_band = 'Live parts on one side and grounded parts on the other, 0-150 volts.'
high_band = 'Live parts on one side and grounded parts on the other, 601-900 volts.'
matched, basis, reason = tables.compare_signatures(low_band, high_band)
equal('two different bands do not match', matched, False)
equal('and the reason is the range', reason, 'range_differs')
overlapping = 'Live parts on one side and grounded parts on the other, 100-200 volts.'
check('bands that overlap do match',
      tables.compare_signatures(low_band, overlapping)[0])

section('a paraphrase picks the right column, and the lookup says why')
paraphrased = tables.lookup(one, ('At 400 volts, where live parts stand on one '
                                  'side and earthed metal on the other, the '
                                  'distance shall not be less than indicated in '
                                  'Table X-1.'))
equal('the paraphrase resolves to a condition', paraphrased['condition'], 'b')
check('and the lookup carries the basis', bool(paraphrased['condition_basis']),
      paraphrased.get('condition_basis'))
equal('the row its voltage falls in is the one carried',
      [row['label'] for row in paraphrased['rows']], ['151-600'])
no_band = tables.lookup(one, ('At 900 volts the distance shall not be less than '
                              'indicated in Table X-1.'))
equal('a voltage the table has no row for is not forced into a row',
      no_band['resolved'], False)
equal('and the reason says so', no_band['reason'], 'no_row_for_that_voltage')
unstated = tables.lookup(one, ('The distance to live parts shall not be less '
                               'than indicated in Table X-1.'))
equal('a clause that never says the situation is given no column',
      unstated['condition'], None)
equal('and the reason names that', unstated['condition_reason'],
      'configuration_not_stated')

section('the values themselves reach an ordinary row')
row_with_values = None
for candidate in result['rows']:
    for items in candidate['cells'].values():
        for item in items:
            if item.get('table_values'):
                row_with_values = item
                break
        if row_with_values:
            break
    if row_with_values:
        break
check('a clause that cites a table carries its values', row_with_values is not None)
if row_with_values is not None:
    first = row_with_values['table_values'][0]
    check('every value keeps the row it came from', bool(first['row']), first)
    check('and the condition and the unit', bool(first['condition']) and
          bool(first['unit']), first)
    check('and the table it came from', bool(first['table']), first)

section('an exception printed after the primary sentence is never hidden')
PRIMARY = ('Exposed live parts on one side and no live or grounded parts on the '
           'other side.')
EXCEPTION = (' Exception: this condition does not apply where the equipment is '
             'accessible to unqualified persons.')
with_exception = PRIMARY + EXCEPTION
matched, basis, reason = tables.compare_signatures(PRIMARY, with_exception)
equal('a match on the primary phrase alone is refused', matched, False)
equal('and the reason names the exception', reason, 'note_states_an_exception')
check('and the exception travels with the refusal so it can be shown',
      any('accessible to unqualified' in line for line in basis), basis)
matched, basis, reason = tables.compare_signatures(with_exception,
                                                   with_exception)
equal('two notes that print the same exception do match', matched, True)
check('and the exception is part of what they matched on',
      any('the same exception' in line for line in basis), basis)
other_exception = PRIMARY + (' Exception: this condition does not apply to '
                             'installations built before 1981.')
matched, basis, reason = tables.compare_signatures(with_exception,
                                                   other_exception)
equal('two different exceptions do not match', matched, False)
equal('and the reason says the exceptions differ', reason, 'exceptions_differ')

section('a band that only partly overlaps says which part')
matched, basis, reason = tables.compare_signatures(
    'Live parts on one side and grounded parts on the other, 0-600 volts.',
    'Live parts on one side and grounded parts on the other, 0-150 volts.')
equal('overlapping bands match', matched, True)
check('and the basis names the overlapping part only',
      any('bands overlap at 0-150 V only' in line for line in basis), basis)
check('and never says the whole band is the same',
      not any('the same band' in line for line in basis), basis)
matched, basis, reason = tables.compare_signatures(
    'Live parts on one side and grounded parts on the other, 0-150 volts.',
    'Live parts on one side and grounded parts on the other, 0-150 volts.')
check('the same band is still called the same band',
      any('the same band 0-150 V' in line for line in basis), basis)

section('a condition that could not be paired is never dropped in silence')
one_conditions = [dict(condition) for condition in one['conditions']]
two_conditions = [dict(condition) for condition in two['conditions']]
for condition in two_conditions:
    if condition['label'] == 'A':
        condition['text'] = condition['text'] + EXCEPTION


def lookup_for(table_name, conditions, rows, notes, conversions):
    return {'table': table_name, 'resolved': True, 'scope_from': 'table',
            'condition': None, 'condition_basis': [], 'condition_reason': '',
            'conditions': conditions, 'rows': rows, 'notes': notes,
            'conversions': conversions, 'citation': table_name, 'via': u''}


cells = {1: [{'tables': [lookup_for('X-1', one_conditions, one['rows'],
                                    one['notes'], one['conversions'])]}],
         2: [{'tables': [lookup_for('Y-1', two_conditions, two['rows'],
                                    two['notes'], two['conversions'])]}]}
findings, unpaired = align._table_findings(cells, [1, 2])
paired = sorted(set(tuple(finding['conditions']) for finding in findings))
equal('only the conditions that still agree are paired',
      paired, [('b', 'B'), ('c', 'C')])
equal('and each of them is compared in both rows', len(findings), 4)
equal('both sides of the unpaired condition are reported', len(unpaired), 2)
equal('and they are named',
      sorted(entry['condition'] for entry in unpaired), ['A', 'a'])
carrier = [entry for entry in unpaired if entry['condition'] == 'A']
check('with the text that stopped it',
      carrier and 'accessible to unqualified' in carrier[0]['text'], carrier)
check('nothing in the paired rows claims the exception condition agreed',
      all('A' != pair[1] for pair in paired), paired)

finish('test_tables.py')
