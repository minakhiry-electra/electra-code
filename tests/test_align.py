# -*- coding: utf-8 -*-
"""Lining two codes up: does it pair the requirements an engineer would pair?

The two documents here are written by us, in two different code house styles,
about the same subjects. They are not real codes; they exist so the alignment
can be judged: same requirement in both books, different value in both books,
and one requirement that only one book has.
"""

import os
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
equal('the generic clause is not placed', counts['unplaced'], 1)
equal('and it is listed as unplaced', len(result['unplaced']), 1)
if result['unplaced']:
    equal('under the document it came from', result['unplaced'][0]['count'], 1)
    sample = result['unplaced'][0]['samples'][0]
    equal('with its own citation', sample['number'], '9.1')
placed_numbers = []
for row in result['rows']:
    placed_numbers += numbers_in(row)
check('and it appears in no row', '9.1' not in placed_numbers)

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
