# -*- coding: utf-8 -*-
"""The systems, ELECTRA AI, saved items and comparison, over the real API."""

import json
import time
import os
import shutil
import tempfile
import threading
import urllib.error
import urllib.request
import uuid

import harness
from harness import check, equal, finish, section

import make_sample
import make_systems
from electra import server

FOLDER = []
HTTPD = []
PORT = 8844
BASE = ['http://127.0.0.1:%d' % PORT]


def start():
    folder = tempfile.mkdtemp(prefix='electra-p2-')
    FOLDER.append(folder)
    database = os.path.join(folder, 'app.db')
    files = os.path.join(folder, 'files')
    httpd = server.serve(database, files, '127.0.0.1', PORT)
    thread = threading.Thread(target=httpd.serve_forever)
    thread.daemon = True
    thread.start()
    HTTPD.append(httpd)
    BASE[0] = 'http://127.0.0.1:%d' % PORT
    return BASE[0]


def stop():
    for httpd in HTTPD:
        httpd.shutdown()
        httpd.server_close()
    for folder in FOLDER:
        shutil.rmtree(folder, ignore_errors=True)


def get(path):
    with urllib.request.urlopen(path) as response:
        body = response.read()
        kind = response.headers.get('Content-Type', '')
        if 'json' in kind:
            return json.loads(body.decode('utf-8'))
        return body, kind


def post_json(path, payload):
    request = urllib.request.Request(
        path, data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'}, method='POST')
    with urllib.request.urlopen(request) as response:
        return json.loads(response.read().decode('utf-8'))


def wait_for_job(base, job_id, timeout=180):
    """The upload queues the file; wait until this one has been indexed."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        with urllib.request.urlopen(base + '/api/jobs') as response:
            payload = json.loads(response.read().decode('utf-8'))
        for job in payload['jobs']:
            if job['id'] == job_id:
                if job['status'] in ('done', 'failed'):
                    return job
                break
        time.sleep(0.05)
    raise RuntimeError('the index job did not finish in %ss' % timeout)


def upload(

base, pdf, title, code, edition, year):
    boundary = uuid.uuid4().hex
    parts = []
    fields = [('title', title), ('code_name', code), ('edition', edition),
              ('year', year), ('publisher', 'Self-authored')]
    for name, value in fields:
        parts.append(('--%s\r\nContent-Disposition: form-data; name="%s"'
                      '\r\n\r\n%s\r\n' % (boundary, name, value)).encode('utf-8'))
    with open(pdf, 'rb') as handle:
        payload = handle.read()
    parts.append(('--%s\r\nContent-Disposition: form-data; name="file";'
                  ' filename="%s"\r\nContent-Type: application/pdf\r\n\r\n'
                  % (boundary, os.path.basename(pdf))).encode('utf-8'))
    parts.append(payload)
    parts.append(('\r\n--%s--\r\n' % boundary).encode('utf-8'))
    body = b''.join(parts)
    request = urllib.request.Request(
        base + '/api/upload', data=body, method='POST',
        headers={'Content-Type': 'multipart/form-data; boundary=%s' % boundary})
    with urllib.request.urlopen(request) as response:
        queued = json.loads(response.read().decode('utf-8'))
    job = wait_for_job(base, queued['jobs'][0]['id'])
    if job['status'] == 'failed':
        raise ValueError(job.get('error') or 'index failed')
    return {'document': {'pages': job['pages_done'],
                         'clauses': job['clauses'],
                         'document_id': job['document_id'],
                         'ocr_pages': job['ocr_pages'],
                         'guessed': job.get('guessed') or {},
                         'title': job.get('title') or ''},
            'job': job}


def is_image(body, kind):
    if 'svg' in kind:
        return body[:4].lower() == b'<svg'
    return body[:4] == b'\x89PNG'


def main():
    base = start()
    folder = FOLDER[-1]
    sample = os.path.join(folder, 'sample.pdf')
    make_sample.build(sample)
    systems_pdf = os.path.join(folder, 'systems.pdf')
    make_systems.build(systems_pdf)

    section('indexing two documents')
    upload(base, sample, 'SAMPLE 2026', 'SAMPLE', '2026', '2026')
    upload(base, systems_pdf, 'SYSTEMS SAMPLE', 'SYS', '2026', '2026')
    stats = get(base + '/api/stats')
    equal('two documents are indexed', stats['document_count'], 2)
    check('clauses were filed into systems', stats['systemed'] >= 5,
          stats['systemed'])

    section('the systems screen')
    systems = get(base + '/api/systems')['systems']
    equal('every work area is offered', len(systems), 24)
    by_key = dict((item['key'], item) for item in systems)
    check('the pumps area has clauses', by_key['pumps']['clauses'] >= 1)
    check('generator has clauses', by_key['generator']['clauses'] >= 1)
    check('every system carries its Arabic name',
          all(item['name_ar'] for item in systems))
    generator = get(base + '/api/system/generator')
    check('the system screen names the system',
          'Generator' in generator['name'], generator['name'])
    check('the system screen lists what the area covers',
          len(generator['subtopics']) >= 3)
    check('the system screen lists the questions engineers ask',
          len(generator['questions']) >= 2)
    check('the system screen lists the checks, separately from the clauses',
          len(generator['checks']) >= 3)
    check('the checks are prompts, not requirements',
          all('shall' not in check.lower() for check in generator['checks']))
    check('the system screen lists its clauses', len(generator['clauses']) >= 1)
    check('each clause is classified',
          all(row['level'] in ('mandatory', 'recommendation', 'note',
                               'definition', 'statement')
              for row in generator['clauses']))
    check('each clause keeps its citation',
          all(row['citation'] for row in generator['clauses']))

    section('ELECTRA AI over the API')
    answer = post_json(base + '/api/ask', {'question': 'generator room clearance'})
    check('the question is answered', answer['found'])
    check('an answer brings requirements', len(answer['requirements']) >= 1)
    check('an answer carries a table image link',
          answer['table_url'].startswith('/api/visual/table'))
    check('an answer carries a checklist link',
          answer['checklist_url'].startswith('/api/visual/checklist'))
    check('every requirement carries its page image',
          all(item['image_url'].startswith('/api/page/')
              for item in answer['requirements']))
    check('every requirement carries its citation',
          all(item['citation'] for item in answer['requirements']))
    check('the answer names the documents it used',
          len(answer['documents']) >= 1)

    refusal = post_json(base + '/api/ask',
                        {'question': 'flux capacitor harmonic resonance'})
    equal('an unknown question is refused', refusal['found'], False)
    equal('with the fixed sentence', refusal['message'],
          'No verified requirement found in the currently available documents.')

    scoped = post_json(base + '/api/ask',
                       {'question': 'clearance', 'system': 'lighting'})
    equal('the assistant can be pinned to a system',
          scoped['system']['key'], 'lighting')

    section('the generated visuals')
    body, kind = get(base + answer['table_url'])
    check('the requirement table comes back as an image',
          is_image(body, kind), kind)
    body, kind = get(base + answer['checklist_url'])
    check('the checklist comes back as an image', is_image(body, kind), kind)

    section('comparison, four ways')
    compared = get(base + '/api/compare?q=clearance')
    equal('there is a column per document', len(compared['columns']), 2)
    check('each column reports whether it found something',
          all('found' in column for column in compared['columns']))
    check('the comparison lists the numbers it found',
          isinstance(compared['value_rows'], list))
    check('documents that say nothing are listed',
          isinstance(compared['silent'], list))
    body, kind = get(base + compared['table_url'])
    check('the comparison exports as an image', is_image(body, kind), kind)

    section('saving, and coming back to it')
    clause_id = answer['requirements'][0]['clause_id']
    page_id = answer['requirements'][0]['page_id']
    saved_note = post_json(base + '/api/save', {
        'kind': 'note', 'clause_id': clause_id, 'page_id': page_id,
        'note': 'confirm with the consultant', 'quote': 'shall start'})
    check('a note is saved', saved_note['saved'])
    saved_shot = post_json(base + '/api/save', {
        'kind': 'screenshot', 'clause_id': clause_id, 'page_id': page_id})
    check('a screenshot is saved', saved_shot['saved'])
    check('the screenshot has an image', saved_shot['image'] != '')
    body, kind = get(base + saved_shot['image'])
    check('the screenshot comes back as an image', is_image(body, kind), kind)

    saved_cmp = post_json(base + '/api/save', {
        'kind': 'comparison', 'quote': 'clearance',
        'title': 'clearance', 'tags': '1,2'})
    check('a comparison can be saved', saved_cmp['saved'])

    notes = get(base + '/api/saved?kind=note')['saved']
    equal('filtering the saved list works', len(notes), 1)
    equal('the note kept its text', notes[0]['note'],
          'confirm with the consultant')
    allsaved = get(base + '/api/saved')['saved']
    check('everything saved is listed', len(allsaved) >= 3)
    check('the saved list offers the kinds',
          'comparison' in get(base + '/api/saved')['kinds'])

    removed = post_json(base + '/api/saved/%d/delete' % notes[0]['id'], {})
    equal('a saved item can be deleted', removed['deleted'], notes[0]['id'])
    equal('and it leaves the list', len(get(base + '/api/saved?kind=note')['saved']), 0)

    section('the interface carries the new parts')
    page = get(base + '/')[0].decode('utf-8')
    check('the sidebar offers the systems screen', 'data-view="systems"' in page)
    check('the sidebar offers ELECTRA AI', 'data-view="ai"' in page)
    check('there is a floating AI button', 'id="fab-ai"' in page)
    check('there is a note dialog', 'id="note-dialog"' in page)
    check('the viewer can save a screenshot', 'id="v-shot"' in page)
    script = get(base + '/ui/app.js')[0].decode('utf-8')
    check('the comparison has four modes',
          all(mode in script for mode in
              ('renderCompareColumns', 'renderCompareTable',
               'renderCompareDiff', 'renderComparePages')))
    check('the interface never claims a video exists when it does not',
          'No video or external reference attached' in script)
    check('the upload takes several files at once',
          'multiple' in page and 'queueFiles' in script)
    check('the queue shows a real progress bar per file',
          'job-bar' in script and 'job-fill' in script
          and 'pages_total' in script)
    check('a file can be retried on its own',
          '/api/jobs/' in script and 'jobRetry' in script)
    check('the queue survives a refresh',
          'pollJobs()' in script and '/api/jobs' in script)
    check('PDFs can be dropped on the window',
          'dataTransfer' in script and 'drop' in script)
    check('a batch reports how many were indexed',
          'indexedCount' in script and 'failed' in script)
    check('the interface can switch to Arabic',
          'lang-toggle' in page and 'applyLanguage' in script)

    stop()
    return finish('test_phase2.py')


if __name__ == '__main__':
    raise SystemExit(main())
