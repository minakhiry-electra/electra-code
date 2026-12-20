# -*- coding: utf-8 -*-
"""Lining two codes up: does it pair the requirements an engineer would pair?

The two documents here are written by us, in two different code house styles,
about the same subjects. They are not real codes; they exist so the alignment
can be judged: same requirement in both books, different value in both books,
and one requirement that only one book has.
"""

import ast
import io
import json
import time
import os
import re
import shutil
import tempfile

import harness
from harness import check, equal, finish, section

try:
    import pymupdf
except ImportError:
    import fitz as pymupdf

from electra import align, ingest, store

BANNER = 'TEST DATA - written for this test, not a real code'

CODE_A = [
    ('70-101', [
        ('Section 110.26 Working Space About Electrical Equipment', 12),
        ('The minimum clear depth of working space in front of a panelboard', 10),
        ('shall be 900 mm.', 10),
    ]),
    ('70-102', [
        ('Section 210.52 Dwelling Unit Receptacle Outlets', 12),
        ('Receptacle outlets shall be installed so that no point along the', 10),
        ('floor line is more than 1.8 m from an outlet.', 10),
    ]),
    ('70-103', [
        ('210.52(C) Countertop receptacles', 12),
        ('Countertop receptacles shall be within 600 mm of the counter edge.', 10),
    ]),
    ('70-104', [
        ('Section 695.3 Fire Pump Power Sources', 12),
        ('A fire pump shall have a dedicated power source arranged so that', 10),
        ('the fire pump is not disconnected during a fire.', 10),
    ]),
    ('70-105', [
        ('Section 9.1 Notes', 12),
        ('The purchaser shall keep one copy for the record.', 10),
    ]),
]

CODE_B = [
    ('B-201', [
        ('Clause 4.2.1 Working space in front of distribution boards', 12),
        ('The depth of the working space in front of a distribution board', 10),
        ('shall be at least 1.0 m.', 10),
    ]),
    ('B-202', [
        ('Clause 5.1.2 Socket outlet spacing in dwellings', 12),
        ('No point along the floor line shall be more than 2.0 m from a', 10),
        ('socket outlet.', 10),
    ]),
    ('B-203', [
        ('5.1.2.2 Socket outlets at worktops', 12),
        ('Socket outlets serving a worktop shall be within 300 mm of the', 10),
        ('worktop edge.', 10),
    ]),
    ('B-204', [
        ('Clause 7.4 Surge protective devices', 12),
        ('A surge protective device shall be installed at the origin of the', 10),
        ('installation.', 10),
    ]),
]


def build(path, pages):
    document = pymupdf.open()
    for number, (label, lines) in enumerate(pages):
        page = document.new_page(width=595, height=842)
        if number == 0:
            page.insert_text((40, 40), BANNER, fontsize=9, color=(0.7, 0, 0))
        y = 80
        for text, size in lines:
            if text:
                page.insert_text((40, y), text, fontsize=size)
            y += size + 8
        page.insert_text((500, 800), label, fontsize=9)
    document.save(path)
    document.close()
    return path


def library(folder, both=True):
    database = os.path.join(folder, 'library.db')
    connection = store.connect(database)
    files = os.path.join(folder, 'files')
    os.makedirs(files, exist_ok=True)
    a = build(os.path.join(folder, 'code-a.pdf'), CODE_A)
    ingest.ingest(connection, a, title='Standard A (test data)',
                  code_name='STD-A', edition='2026', publisher='Test',
                  confidence='C')
    if both:
        b = build(os.path.join(folder, 'code-b.pdf'), CODE_B)
        ingest.ingest(connection, b, title='Standard B (test data)',
                      code_name='STD-B', edition='2024', publisher='Test',
                      confidence='C')
    return connection


folder = tempfile.mkdtemp(prefix='electra-align-')
connection = library(folder)
result = align.build(connection)
counts = result['counts']

section('the comparison itself')
equal('two codes', counts['documents'], 2)
check('clauses were filed', counts['placed'] > 0)
check('rows were made', counts['rows'] > 0)
check('something genuinely differs', counts['differ'] > 0)
check('something is a real gap', counts['gaps'] > 0)


section('the aspects a row is filed under')
aspect_keys = [aspect['key'] for aspect in result['aspects']]
equal('every aspect is offered, in one fixed order', aspect_keys,
      align.ASPECT_KEYS)
equal('six aspects', len(aspect_keys), 6)
check('every row carries the aspects it speaks to',
      all(isinstance(row.get('aspects'), list) for row in result['rows']))
check('most rows are filed under an aspect',
      len([row for row in result['rows'] if row['aspects']]) > 0)
check('a row can sit in more than one aspect',
      any(len(row['aspects']) > 1 for row in result['rows']),
      [(row['area'], row['aspects']) for row in result['rows']])
for aspect in result['aspects']:
    members = [row for row in result['rows']
               if aspect['key'] in row['aspects']]
    equal('row count for ' + aspect['key'], aspect['rows'], len(members))
    equal('differing count for ' + aspect['key'], aspect['differ'],
          len([row for row in members if row['status'] == 'differ']))
    equal('agreement count for ' + aspect['key'], aspect['same'],
          len([row for row in members if row['status'] == 'same']))
    equal('nothing-to-compare count for ' + aspect['key'], aspect['unrated'],
          len([row for row in members if row['status'] == 'unrated']))
    equal('one-sided count for ' + aspect['key'], aspect['gaps'],
          len([row for row in members if row['status'] == 'gap']))


section('the two codes the engineer picks at the top')
picked_ids = [document['id'] for document in result['documents']]
reversed_pair = align.build(connection,
                            document_ids=[picked_ids[1], picked_ids[0]])
equal('two codes when two are picked',
      reversed_pair['counts']['documents'], 2)
equal('the order picked is the order shown', reversed_pair['selected'],
      [picked_ids[1], picked_ids[0]])
equal('the same rows, whichever way round the pair is picked',
      reversed_pair['counts']['rows'], counts['rows'])
check('the row where the two codes part is still a difference',
      reversed_pair['counts']['differ'] == counts['differ'])
equal('the ids the screen sends are text, and they still pick the right codes',
      align.build(connection, document_ids=[str(picked_ids[1]),
                                            str(picked_ids[0])])['selected'],
      [picked_ids[1], picked_ids[0]])
single_pick = align.build(connection, document_ids=[picked_ids[0]])
equal('one code picked is not a comparison', single_pick['needs_two'], True)
equal('and it makes no rows', single_pick['counts']['rows'], 0)


def find_row(number):
    for row in result['rows']:
        for items in row['cells'].values():
            for item in items:
                if item['number'] == number:
                    return row
    return None


def numbers_in(row):
    found = []
    for items in row['cells'].values():
        for item in items:
            found.append(item['number'])
    return sorted(found)


section('the pairings an engineer would make')
row = find_row('110.26')
check('the row about a clear depth is filed under dimensions',
      'dimensions' in row.get('aspects', []), row.get('aspects'))
check('the working space clause is in a row', row is not None)
if row:
    numbers = numbers_in(row)
    check('paired with the other code, not alone', '4.2.1' in numbers)
    equal('and only these two codes are in the row', len(row['cells']), 2)
    equal('and marked as a difference, because the values differ',
          row['status'], 'differ')
    if row['differences']:
        entry = row['differences'][0]
        equal('the difference is a length', entry['family'], 'length')
        equal('with both units kept as written', entry['units'], ['m', 'mm'])
        equal('and a value for each code', len(entry['values']), 2)
        written = sorted(v for values in entry['values'].values()
                         for v in values)
        equal('900 mm in one and 1.0 m in the other', written,
              ['1.0 m', '900 mm'])

row = find_row('210.52')
check('the receptacle spacing clause is in a row', row is not None)
if row:
    check('paired with its opposite number', '5.1.2' in numbers_in(row))
    equal('and differs', row['status'], 'differ')

row = find_row('210.52(C)')
if row:
    check('the countertop clause pairs too', '5.1.2.2' in numbers_in(row))

row = find_row('695.3')
check('the fire pump clause has its own row', row is not None)
if row:
    equal('and it is a gap: the other code says nothing about it',
          row['status'], 'gap')
    equal('the missing code is named', len(row['missing']), 1)

row = find_row('7.4')
check('the surge device clause has its own row', row is not None)
if row:
    equal('and it is a gap the other way round', row['status'], 'gap')

section('citations resolve to the clause they came from')
checked = 0
broken = []
for row in result['rows']:
    for document_id, items in row['cells'].items():
        for item in items:
            stored = connection.execute(
                'SELECT c.number, c.page_id, p.printed_label, p.pdf_index'
                ' FROM clauses c JOIN pages p ON p.id = c.page_id'
                ' WHERE c.id = ?', (item['clause_id'],)).fetchone()
            if stored is None:
                broken.append(item['number'])
                continue
            if (stored['number'] or '') != item['number']:
                broken.append(item['number'])
            if stored['page_id'] != item['page_id']:
                broken.append(item['number'])
            if (stored['printed_label'] or '') != item['printed_label']:
                broken.append(item['number'])
            if item['citation'] and str(stored['pdf_index'] + 1) not in item['citation']:
                broken.append(item['number'])
            checked += 1
equal('every cell points at a real clause and page', broken, [])
check('and there were cells to check', checked >= 6)

section('a clause that names no area is reported, not paired')
check('something was left unplaced', counts['unplaced'] >= 1)
check('and it is listed as unplaced', len(result['unplaced']) >= 1)
samples = [sample for group in result['unplaced'] for sample in group['samples']]
generic = [sample for sample in samples if sample['number'] == '9.1']
check('the generic clause is among them', bool(generic))
if generic:
    check('with its own citation', bool(generic[0]['citation']))
placed_numbers = []
for row in result['rows']:
    placed_numbers += numbers_in(row)
check('and it appears in no row', '9.1' not in placed_numbers)

section('a one-sided row says what the index found, not what the code lacks')
equal('every row says what its pairing rests on',
      sorted(set(row['basis'] for row in result['rows'])),
      ['no_matching_indexed_clause', 'possible_match'])
equal('and the result says a no-match is not a silence',
      result.get('disclaimer'), 'no_match_not_silence')
one_sided = [row for row in result['rows'] if row['status'] == 'gap']
check('there are one-sided rows to judge', len(one_sided) >= 2)
equal('each of them rests on a no-match, never on silence',
      set(row['basis'] for row in one_sided), set(['no_matching_indexed_clause']))
overclaim = []
for row in result['rows']:
    spoken = json.dumps(row, ensure_ascii=False).lower()
    for phrase in ('silent', 'does not cover', 'says nothing',
                   'no requirement', 'not covered'):
        if phrase in spoken:
            overclaim.append((row['key'], phrase))
equal('no row claims the other code is silent or lacks the requirement',
      overclaim, [])
docs = dict((document['code_name'], document['id'])
            for document in result['documents'])
row = find_row('7.4')
if row:
    equal('the surge row names exactly one code with no matching clause',
          len(row['missing']), 1)
    equal('and it is the other code, not the one that has the clause',
          row['missing'], [docs['STD-A']])

section('a relevant clause the index could not place never reads as a missing requirement')
FALSE_GAP = [
    ('70-301', [
        ('Section 9.9 Transient overvoltage', 12),
        ('A device limiting transient overvoltage shall be provided where', 10),
        ('the supply enters the installation.', 10),
    ]),
]
folder3 = tempfile.mkdtemp(prefix='electra-align-falsegap-')
connection3 = store.connect(os.path.join(folder3, 'library.db'))
os.makedirs(os.path.join(folder3, 'files'), exist_ok=True)
a3 = build(os.path.join(folder3, 'code-a.pdf'), CODE_A + FALSE_GAP)
ingest.ingest(connection3, a3, title='Standard A (test data)',
              code_name='STD-A', edition='2026', publisher='Test',
              confidence='C')
b3 = build(os.path.join(folder3, 'code-b.pdf'), CODE_B)
ingest.ingest(connection3, b3, title='Standard B (test data)',
              code_name='STD-B', edition='2024', publisher='Test',
              confidence='C')
false_gap = align.build(connection3)
equal('the covering clause was not placed by the map',
      false_gap['counts']['unplaced'], counts['unplaced'] + 1)
surge = None
for candidate in false_gap['rows']:
    for items in candidate['cells'].values():
        for item in items:
            if item['number'] == '7.4':
                surge = candidate
check('the surge requirement still has its row', surge is not None)
if surge:
    equal('the row is one-sided', surge['status'], 'gap')
    equal('and it says the index found no match, not that the code is silent',
          surge['basis'], 'no_matching_indexed_clause')
    equal('the code named as having no match is the one that has none',
          surge['missing'], [docs['STD-A']])
    spoken = json.dumps(surge, ensure_ascii=False).lower()
    check('nothing in the row says the other code lacks the requirement',
          'silent' not in spoken and 'does not cover' not in spoken)
unplaced_samples = [sample for group in false_gap['unplaced']
                    for sample in group['samples']]
carried = [sample for sample in unplaced_samples
           if 'transient overvoltage' in (sample['snippet'] or '').lower()]
equal('the clause that does cover it is listed as not compared', len(carried), 1)
if carried:
    check('with its own citation', bool(carried[0]['citation']))
    equal('under its own number', carried[0]['number'], '9.9')
    placed_numbers = []
    for row in false_gap['rows']:
        placed_numbers += numbers_in(row)
    check('and it is in no row', '9.9' not in placed_numbers)
connection3.close()
shutil.rmtree(folder3, ignore_errors=True)

section('the words on screen say the same thing as the engine')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
source = io.open(os.path.join(ROOT, 'ui', 'app.js'), encoding='utf-8').read()


def ui_strings(key):
    found = re.search(r'\n  %s: (\[.*?\]),\n' % re.escape(key), source, re.S)
    if not found:
        return []
    return ast.literal_eval(found.group(1))


equal('the one-sided label, English', ui_strings('cmpGap'),
      ['No matching indexed clause found', u'مفيش بند مطابق في المكتبة'])
equal('the aligned label, English and Arabic', ui_strings('cmpPossible'),
      ['Possible matches, verify scope and exceptions at the cited pages',
       u'مطابقة محتملة — راجع النطاق والاستثناءات في الصفحات المذكورة'])
check('the empty cell names the library, not silence',
      'No matching clause in this code' in ui_strings('cmpGapCell')[0])
check('the note says a no-match is not a silence',
      'does not mean the code is silent' in ui_strings('cmpGapNote')[0])
check('the old "one code only" chip is gone',
      'one code only' not in source)
check('the old "says nothing here" cell is gone',
      'This code says nothing here' not in source)
check('the old lead no longer promises coverage claims',
      'what one code covers and the other does not' not in source)

section('the changelog does not leave the old claim standing')
changelog = io.open(os.path.join(ROOT, 'CHANGELOG.md'), encoding='utf-8').read()
check('the English claim is gone', 'the other does not' not in changelog)
check('the Arabic claim is gone', u'والتاني لأ' not in changelog)
entry = ''
for piece in changelog.split('## ')[1:]:
    if piece.startswith('0.8.6'):
        entry = piece
        break
check('the 0.8.6 entry is still there', bool(entry))
check('and it is in both languages',
      '- en: ' in entry and u'- ar: ' in entry)
check('and it says the old wording was corrected',
      'corrects 0.8.5' in entry)

section('one code is not a comparison')
folder2 = tempfile.mkdtemp(prefix='electra-align-one-')
connection2 = library(folder2, both=False)
single = align.build(connection2)
equal('it says so plainly', single['needs_two'], True)
equal('with no rows to show', len(single['rows']), 0)
connection2.close()
shutil.rmtree(folder2, ignore_errors=True)

connection.close()
shutil.rmtree(folder, ignore_errors=True)
raise SystemExit(finish('test_align.py'))
