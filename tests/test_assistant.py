# -*- coding: utf-8 -*-
"""ELECTRA AI: it answers from the documents, and it refuses when it cannot."""

import os
import shutil
import tempfile

import harness
from harness import check, equal, finish, section

import make_sample
from electra import assistant, ingest, store, systems

FOLDER = []

import make_systems


def fresh_library():
    folder = tempfile.mkdtemp(prefix='electra-ai-')
    FOLDER.append(folder)
    database = os.path.join(folder, 'ai.db')
    connection = store.connect(database)
    sample = os.path.join(folder, 'sample.pdf')
    make_sample.build(sample)
    ingest.ingest(connection, sample, title='SAMPLE 2026', code_name='SAMPLE',
                  edition='2026', year='2026', publisher='Self-authored')
    systems_pdf = os.path.join(folder, 'systems.pdf')
    make_systems.build(systems_pdf)
    ingest.ingest(connection, systems_pdf, title='SYSTEMS SAMPLE',
                  code_name='SYS', edition='2026', year='2026',
                  publisher='Self-authored')
    return connection, folder


def cleanup():
    for folder in FOLDER:
        shutil.rmtree(folder, ignore_errors=True)


section('what kind of statement is this')
equal('shall is mandatory',
      assistant.classify_requirement(
          'Receptacles shall be installed at 1.8 m.')[0], 'mandatory')
equal('must is mandatory',
      assistant.classify_requirement('The pump must start.')[0], 'mandatory')
equal('should is a recommendation',
      assistant.classify_requirement(
          'It should be labelled.')[0], 'recommendation')
equal('NOTE is an informative note',
      assistant.classify_requirement('NOTE: see Annex A.')[0], 'note')
equal('a definition is a definition',
      assistant.classify_requirement(
          'Ampacity means the current a conductor can carry.')[0], 'definition')
equal('a plain heading is only a statement',
      assistant.classify_requirement(
          'Table 310.16 Ampacities of Insulated Conductors')[0], 'statement')
equal('Arabic "يجب" is mandatory',
      assistant.classify_requirement(u'يجب تركيب الكابل في مواسير.')[0],
      'mandatory')

connection, folder = fresh_library()

section('answering from the library')
answer = assistant.ask(connection, 'ampacity of a conductor')
check('a known question is answered', answer['found'])
check('it brings requirements', len(answer['requirements']) >= 1)
check('the answer carries a citation',
      all(item['citation'] for item in answer['requirements']))
check('the answer carries a page image link',
      all(item['image_url'].startswith('/api/page/')
          for item in answer['requirements']))
check('the exact text comes from the clause, not a summary',
      any('ampacity' in (item['text'] or '').lower()
          for item in answer['requirements']))

section('it refuses instead of inventing')
empty = assistant.ask(connection, 'quantum flux capacitor earthing matrix')
equal('an unknown question is refused', empty['found'], False)
equal('the refusal is the fixed sentence', empty['message'],
      'No verified requirement found in the currently available documents.')
equal('a refusal brings no requirements', empty['requirements'], [])
equal('a refusal brings no checklist', empty['checklist'], [])

section('the systems scope')
fire = assistant.ask(connection, 'fire pump power source')
equal('a fire pump question lands in the pumps area',
      fire['system']['key'], 'pumps')
check('the pumps answer uses pump clauses',
      all('pumps' in item['systems'] for item in fire['requirements']))
scoped = assistant.ask(connection, 'clearance', system='generator')
check('an explicit system overrides the question',
      scoped['system']['key'] == 'generator')

section('the checklist')
checklist = assistant.ask(connection, 'generator room')['checklist']
check('mandatory clauses become checklist lines', len(checklist) >= 1)
check('every checklist line keeps its clause',
      all(line['number'] or line.get('clause_id') for line in checklist))
check('every checklist line keeps its citation',
      all(line['citation'] for line in checklist))
check('a checklist line is not the whole clause',
      all(len(line['text']) <= 240 for line in checklist))

section('the newest edition is the one that counts')
older_pdf = os.path.join(folder, 'older.pdf')
make_sample.build(older_pdf)
ingest.ingest(connection, older_pdf, title='SAMPLE 2019', code_name='SAMPLE',
              edition='2019', year='2019', publisher='Self-authored')
answer = assistant.ask(connection, 'ampacity of a conductor')
older = [item for item in answer['requirements'] if item['older_edition']]
check('a hit from an older edition is flagged', len(older) >= 1)
check('the flag names the latest indexed edition',
      all(item['latest_edition'] for item in older))
check('the newest edition is not flagged',
      any(not item['older_edition'] for item in answer['requirements']))

section('a document with no video says so')
check('media is an empty list when nothing is attached',
      all(item['media'] == [] for item in answer['requirements']))
store.add_media(connection, document_id=answer['requirements'][0]['document_id'],
                kind='video', title='Publisher walkthrough',
                url='https://example.invalid/video')
answer = assistant.ask(connection, 'ampacity of a conductor')
with_media = [item for item in answer['requirements'] if item['media']]
check('an attached video shows up on the clause', len(with_media) >= 1)
equal('the video keeps its title', with_media[0]['media'][0]['title'],
      'Publisher walkthrough')

section('saving what the engineer wants to come back to')
clause_id = answer['requirements'][0]['clause_id']
page_id = answer['requirements'][0]['page_id']
star = store.add_saved(connection, kind='star', clause_id=clause_id,
                       document_id=answer['requirements'][0]['document_id'],
                       page_id=page_id, title='ampacity')
note = store.add_saved(connection, kind='note', clause_id=clause_id,
                       page_id=page_id, note='check with the consultant')
highlight = store.add_saved(connection, kind='highlight', clause_id=clause_id,
                            page_id=page_id, quote='shall not be less than')
check('three saved items exist', len(store.list_saved(connection)) >= 3)
equal('filtering by kind works', len(store.list_saved(connection, 'note')), 1)
equal('the note keeps its text',
      store.list_saved(connection, 'note')[0]['note'],
      'check with the consultant')
equal('the highlight keeps its quote',
      store.list_saved(connection, 'highlight')[0]['quote'],
      'shall not be less than')
answer = assistant.ask(connection, 'ampacity of a conductor')
check('a saved clause is marked as saved',
      any(item['saved'] for item in answer['requirements']))
removed = store.delete_saved(connection, note)
check('a saved item can be removed', removed is not None)
equal('and it is gone from the list', len(store.list_saved(connection, 'note')), 0)

section('every clause is filed somewhere or nowhere, honestly')
counts = store.system_counts(connection)
filed = dict((item['key'], item['clauses']) for item in counts)
check('the pumps area has clauses', filed.get('pumps', 0) >= 1)
check('generator has clauses', filed.get('generator', 0) >= 1)
check('the transformer room has clauses',
      filed.get('mv-substation', 0) >= 1)
check('lighting has clauses', filed.get('lighting', 0) >= 1)
check('hvac has clauses', filed.get('hvac', 0) >= 1)
equal('every work area is reported', len(counts), 24)
clauses = store.clauses_in_system(connection, 'generator')
check('clauses can be listed for one system', len(clauses) >= 1)
check('a listed clause carries its document',
      all(row['code_name'] for row in clauses))

connection.close()
cleanup()

raise SystemExit(finish('test_assistant.py'))
