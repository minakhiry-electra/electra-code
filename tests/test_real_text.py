# -*- coding: utf-8 -*-
"""Real code text: numbering, tables, footnotes, and text that fits nowhere.

Every earlier fixture was written by us in a shape the parser liked. These
shapes are copied from how OSHA prints a regulation: a number alone on its
line, a number followed by a long sentence, sub-items in letters and roman
numerals, and tables with a caption, a header and footnotes.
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

from electra import align, assistant, ingest, store

BOX = lambda text: (text, (0.0, 0.0, 500.0, 12.0))


def clauses_of(lines):
    return ingest.find_clauses([BOX(line) for line in lines], set())


section('a number on its own line is a clause')
found = clauses_of(['1926.403(i)(1)(i)',
                    'Working clearances. Except as required or permitted '
                    'elsewhere in this subpart, the dimension of the working '
                    'space shall not be less than indicated in Table K-1.'])
equal('the clause exists', [c['number'] for c in found],
      ['1926.403(i)(1)(i)'])
check('and it carries the paragraph as its body',
      'Table K-1' in found[0]['body'])
equal('with a title taken from the first sentence', found[0]['title'],
      'Working clearances')

section('a number followed by a long sentence is a clause, not a title')
found = clauses_of(['1910.303(g)(1)(i) Working space for equipment likely to '
                    'require examination, adjustment, servicing, or '
                    'maintenance while energized shall be provided.'])
equal('the clause exists', [c['number'] for c in found],
      ['1910.303(g)(1)(i)'])
check('the whole sentence stayed in the body',
      'likely to require examination' in found[0]['body'])

section('lettered, numbered and roman sub-items are clauses')
found = clauses_of(['1926.403(i)(2)(i)(A)', 'By location in a room, vault, or '
                    'similar enclosure.',
                    '1926.403(i)(2)(i)(B)', 'By partitions or screens so '
                    'arranged that only qualified persons have access.'])
equal('both sub-items were read', [c['number'] for c in found],
      ['1926.403(i)(2)(i)(A)', '1926.403(i)(2)(i)(B)'])

section('a table is its own finding, with its caption and rows')
found = clauses_of(['1926.403(i)(1)(i)', 'Working clearances. Not less than '
                    'indicated in Table K-1.',
                    'Table K-1 - Working Clearances',
                    'Nominal voltage to ground',
                    'Minimum clear distance for conditions',
                    '(a)  (b)  (c)',
                    'Feet  Feet  Feet',
                    '0-150  3  3  3',
                    '151-600  3  3½  4',
                    '<sup>1</sup> Conditions (a), (b) and (c) are as follows.'])
numbers = [c['number'] for c in found]
check('the table is a clause of its own', 'Table K-1' in numbers)
table = [c for c in found if c['number'] == 'Table K-1'][0]
equal('and it is marked as a table', table['kind'], 'table')
equal('with its caption', table['title'], 'Working Clearances')
check('the rows are in its body', '151-600' in table['body'])
check('the footnote is in it too, not in the clause above',
      'Conditions (a), (b) and (c)' in table['body'])
clause = [c for c in found if c['number'] == '1926.403(i)(1)(i)'][0]
check('and the clause above kept its own body only',
      'Conditions (a), (b) and (c)' not in clause['body'])

section('a sentence that mentions a table is not a caption')
found = clauses_of(['1910.303(g)(1)(iv)(B)', 'Where the working space is '
                    'doubled, the entrance shall be the minimum clear '
                    'distance given in Table S-1 away from the equipment.'])
equal('no table was invented', [c['kind'] for c in found], ['clause'])

section('text that belongs to nobody is its own block')
found = clauses_of(['TEST DATA - not a real code',
                    '1926.403(a)', 'Approval. All electrical conductors and '
                    'equipment shall be approved.'])
equal('the banner became a block', found[0]['kind'], 'block')
equal('and the clause after it kept its own body', found[1]['kind'], 'clause')
check('the banner is not inside the clause',
      'TEST DATA' not in found[1]['body'])

section('a unit conversion is not a requirement value')
values = assistant.extract_values(
    'The width shall be 762 mm (30 in.). Note: For SI one foot = 0.3048m.')
equal('only the requirement values survive',
      [entry['raw'] for entry in values], ['762 mm', '30 in'])
values = assistant.extract_values('Note: one foot = 0.3048m.')
equal('a bare conversion gives nothing', values, [])

section('a document that could not be read says so')
folder = tempfile.mkdtemp(prefix='electra-real-')
try:
    path = os.path.join(folder, 'unreadable.pdf')
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((50, 60), 'A page of prose with no numbered clause at all.')
    document.save(path)
    document.close()
    connection = store.connect(os.path.join(folder, 'library.db'))
    document_id, report = ingest.ingest(connection, path, title='Prose',
                                        code_name='PROSE')
    equal('the report says the structure was not read',
          report['structure_read'], False)
    equal('and counts the clauses it did find', report['numbered'], 0)
    result = align.build(connection)
    equal('the comparison names the document it could not read',
          [item['code'] for item in result['unread_documents']], ['PROSE'])
    connection.close()
finally:
    shutil.rmtree(folder, ignore_errors=True)

raise SystemExit(finish('test_real_text.py'))
