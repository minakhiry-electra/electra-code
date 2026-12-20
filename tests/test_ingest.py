# -*- coding: utf-8 -*-
"""A PDF in, pages and clauses out, with the page numbers kept straight."""

import os
import shutil
import tempfile

import harness
from harness import check, equal, finish, section

import make_sample
from electra import ingest
from electra import store


def fresh():
    folder = tempfile.mkdtemp(prefix='electra-')
    database = os.path.join(folder, 'test.db')
    pdf = os.path.join(folder, 'sample.pdf')
    make_sample.build(pdf)
    connection = store.connect(database)
    return folder, connection, pdf


def test_pages():
    section('the pages of a document')
    folder, connection, pdf = fresh()
    try:
        document_id, report = ingest.ingest(connection, pdf, title='Sample',
                                            code_name='SAMPLE')
        equal('four pages', report['pages'], 4)
        rows = connection.execute(
            'SELECT pdf_index, printed_label FROM pages ORDER BY pdf_index'
        ).fetchall()
        equal('the pdf index starts at zero', rows[0]['pdf_index'], 0)
        equal('the printed page is read from the page itself',
              rows[0]['printed_label'], '70-51')
        equal('and the second one', rows[1]['printed_label'], '70-52')
        equal('a page with no printed number keeps an empty label',
              rows[3]['printed_label'], '')
    finally:
        connection.close()
        shutil.rmtree(folder, ignore_errors=True)


def test_a_page_with_no_text_layer():
    section('a scanned page is reported, not guessed at')
    folder, connection, pdf = fresh()
    try:
        document_id, report = ingest.ingest(connection, pdf, title='Sample')
        equal('the blank page is listed', report['unreadable_pages'], [3])
    finally:
        connection.close()
        shutil.rmtree(folder, ignore_errors=True)


def test_clauses():
    section('clauses found in the text')
    folder, connection, pdf = fresh()
    try:
        ingest.ingest(connection, pdf, title='Sample')
        numbers = [row['number'] for row in connection.execute(
            'SELECT number FROM clauses ORDER BY id')]
        check('a section heading is found', '210.52' in numbers, numbers)
        check('a sub-clause is found', '210.52(A)' in numbers, numbers)
        check('another sub-clause is found', '210.52(C)' in numbers, numbers)
        check('a numbered clause is found', '5.2.1.1' in numbers, numbers)
        row = connection.execute(
            "SELECT title, body FROM clauses WHERE number = '210.52(A)'"
        ).fetchone()
        check('the title is kept', row['title'].startswith('General'),
              row['title'])
        check('the body is kept',
              'no point along the floor line' in row['body'], row['body'][:60])
    finally:
        connection.close()
        shutil.rmtree(folder, ignore_errors=True)


def test_tables():
    section('a table is a finding of its own')
    folder, connection, pdf = fresh()
    try:
        ingest.ingest(connection, pdf, title='Sample')
        row = connection.execute(
            "SELECT number, kind, title FROM clauses WHERE kind = 'table'"
        ).fetchone()
        check('the table was found', row is not None)
        equal('with its number, said as the code says it', row['number'], 'Table 310.16')
        check('and its caption', 'Ampacities' in row['title'], row['title'])
    finally:
        connection.close()
        shutil.rmtree(folder, ignore_errors=True)


def test_the_footer_is_not_content():
    section('a printed page number does not end up inside a clause')
    folder, connection, pdf = fresh()
    try:
        ingest.ingest(connection, pdf, title='Sample')
        bodies = ' '.join(row['body'] for row in connection.execute(
            'SELECT body FROM clauses'))
        check('the page label is not in any clause body', '70-51' not in bodies,
              bodies[:200])
    finally:
        connection.close()
        shutil.rmtree(folder, ignore_errors=True)


def test_the_same_file_twice():
    section('the same PDF uploaded twice')
    folder, connection, pdf = fresh()
    try:
        first, _report = ingest.ingest(connection, pdf, title='Sample')
        second, report = ingest.ingest(connection, pdf, title='Sample again')
        equal('it is the same document', second, first)
        check('and it says why', 'duplicate_of' in report, report)
        equal('the library still has one document',
              store.stats(connection)['documents'], 1)
    finally:
        connection.close()
        shutil.rmtree(folder, ignore_errors=True)


def test_boxes():
    section('the rectangle around the clause')
    folder, connection, pdf = fresh()
    try:
        ingest.ingest(connection, pdf, title='Sample')
        row = connection.execute(
            "SELECT x0, y0, x1, y1, boxes FROM clauses"
            " WHERE number = '210.52(A)'").fetchone()
        check('the box has a size', (row['x1'] or 0) > (row['x0'] or 0),
              (row['x0'], row['x1']))
        check('and the line boxes are kept', row['boxes'].startswith('[['),
              row['boxes'][:40])
    finally:
        connection.close()
        shutil.rmtree(folder, ignore_errors=True)


def main():
    test_pages()
    test_a_page_with_no_text_layer()
    test_clauses()
    test_tables()
    test_the_footer_is_not_content()
    test_the_same_file_twice()
    test_boxes()
    return finish('ingest')


if __name__ == '__main__':
    raise SystemExit(main())
