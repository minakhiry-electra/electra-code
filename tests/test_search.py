# -*- coding: utf-8 -*-
"""Search: a clause number, a phrase, an Arabic word, and the honest empty."""

import os
import shutil
import tempfile

import harness
from harness import check, equal, finish, section

import make_sample
from electra import ingest
from electra import search
from electra import store


def library():
    folder = tempfile.mkdtemp(prefix='electra-')
    pdf = os.path.join(folder, 'sample.pdf')
    make_sample.build(pdf)
    connection = store.connect(os.path.join(folder, 'test.db'))
    ingest.ingest(connection, pdf, title='Sample Electrical Code',
                  code_name='SAMPLE', edition='2026', publisher='Self')
    return folder, connection


def test_a_clause_number():
    section('asking by clause number')
    folder, connection = library()
    try:
        result = search.search(connection, '210.52')
        equal('it is answered as a clause', result['mode'], 'clause')
        numbers = [hit['number'] for hit in result['hits']]
        equal('the clause and its sub-clauses', numbers,
              ['210.52', '210.52(A)', '210.52(C)'])
        equal('with the printed page', result['hits'][0]['printed_label'],
              '70-51')
        equal('and the pdf page', result['hits'][0]['pdf_index'], 0)
    finally:
        connection.close()
        shutil.rmtree(folder, ignore_errors=True)


def test_a_table_by_name():
    section('asking for a table by its number')
    folder, connection = library()
    try:
        result = search.search(connection, 'Table 310.16')
        equal('it is answered as a table', result['mode'], 'table')
        equal('one hit', len(result['hits']), 1)
        equal('the number, as the code says it', result['hits'][0]['number'], 'Table 310.16')
    finally:
        connection.close()
        shutil.rmtree(folder, ignore_errors=True)


def test_words():
    section('asking with words')
    folder, connection = library()
    try:
        result = search.search(connection, 'countertop receptacle')
        equal('it is answered as text', result['mode'], 'clause')
        check('the countertop clause is found',
              any(hit['number'] == '210.52(C)' for hit in result['hits']),
              [hit['number'] for hit in result['hits']])
        check('the snippet marks the words', '[[' in result['hits'][0]['snippet'],
              result['hits'][0]['snippet'])
    finally:
        connection.close()
        shutil.rmtree(folder, ignore_errors=True)


def test_stemming():
    section('a word in another form')
    folder, connection = library()
    try:
        result = search.search(connection, 'ampacity')
        numbers = [hit['number'] for hit in result['hits']]
        check('the table of ampacities is found',
          any(n.endswith('310.16') for n in numbers), numbers)
        check('and the clause about it', '310.15' in numbers, numbers)
    finally:
        connection.close()
        shutil.rmtree(folder, ignore_errors=True)


def test_nothing_found():
    section('a question the documents do not answer')
    folder, connection = library()
    try:
        result = search.search(connection, 'transformer room ventilation')
        equal('no hits', len(result['hits']), 0)
        check('and the mode says so', result['mode'] in ('clause', 'page'),
              result['mode'])
    finally:
        connection.close()
        shutil.rmtree(folder, ignore_errors=True)


def test_arabic_query_is_folded():
    section('an Arabic word typed two ways')
    equal('the query is built with both forms',
          search.fts_query(u'مادة'), u'("مادة" OR "ماده")')
    equal('and the folding itself',
          search.fold_arabic(u'مادة'), u'ماده')
    check('a plain word becomes a term',
          '"cable"' in search.fts_query('cable'),
          search.fts_query('cable'))
    check('a phrase stays a phrase',
          search.fts_query('"working clearance"') == '"working clearance"',
          search.fts_query('"working clearance"'))
    check('two terms are joined with AND',
          ' AND ' in search.fts_query('cable tray'),
          search.fts_query('cable tray'))
    check('a socket is widened to the word the code uses',
          'receptacle' in search.fts_query('socket'),
          search.fts_query('socket'))
    check('an Arabic term is widened to English',
          'grounding' in search.fts_query(u'تأريض'),
          search.fts_query(u'تأريض'))
    check('an unknown word is not widened',
          search.fts_query('fluxgate') == '"fluxgate"',
          search.fts_query('fluxgate'))


def test_arabic_clause_number():
    section('an Arabic way of asking for a clause')
    check('it is recognised', search.looks_like_a_clause(u'مادة 12'))
    equal('and the number is taken out',
          search.clause_number_from(u'مادة 12'), u'12')


def test_the_filter():
    section('limiting the search to one document')
    folder, connection = library()
    try:
        result = search.search(connection, 'ampacity', document_ids=[999])
        equal('a document that does not exist gives nothing',
              len(result['hits']), 0)
        result = search.search(connection, 'ampacity', document_ids=[1])
        check('the real document still answers', len(result['hits']) > 0,
              len(result['hits']))
    finally:
        connection.close()
        shutil.rmtree(folder, ignore_errors=True)


def test_the_citation():
    section('every hit carries its citation')
    folder, connection = library()
    try:
        hit = search.search(connection, '210.52(C)')['hits'][0]
        equal('the citation',
              hit['citation'],
              'SAMPLE 2026, Clause 210.52(C), printed page 70-51, PDF page 1')
        check('with the document id', hit['document_id'] == 1)
        check('and the page id', hit['page_id'] is not None)
    finally:
        connection.close()
        shutil.rmtree(folder, ignore_errors=True)


def main():
    test_a_clause_number()
    test_a_table_by_name()
    test_words()
    test_stemming()
    test_nothing_found()
    test_arabic_query_is_folded()
    test_arabic_clause_number()
    test_the_filter()
    test_the_citation()
    test_the_cache_and_the_speed()
    return finish('search')


def test_the_cache_and_the_speed():
    section('the cache never serves an answer about a library that changed')
    import os
    import tempfile
    import time

    from electra import store

    folder = tempfile.mkdtemp()
    database = os.path.join(folder, 'cache.db')
    connection = store.connect(database)
    document = store.add_document(connection, title='T', code_name='T',
                                  edition='2026', file_path='x.pdf')
    page = store.add_page(connection, document, 0, 'nothing here')
    store.add_clause(connection, document, page, '1.1', 'Plain', 'A plain clause.')
    first = search.search(connection, 'fluxgate')
    equal('a term that is not there finds nothing', len(first['hits']), 0)
    page2 = store.add_page(connection, document, 1, 'fluxgate appears now')
    store.add_clause(connection, document, page2, '1.2', 'Fluxgate',
                     'The fluxgate shall be earthed.')
    second = search.search(connection, 'fluxgate')
    check('after the library grows the new clause is found',
          len(second['hits']) >= 1, len(second['hits']))

    section('search stays fast')
    started = time.time()
    for index in range(50):
        search.search(connection, 'fluxgate %d' % index)
    elapsed = time.time() - started
    check('fifty searches finish quickly', elapsed < 2.0, '%.2fs' % elapsed)
    connection.close()


if __name__ == '__main__':
    raise SystemExit(main())
