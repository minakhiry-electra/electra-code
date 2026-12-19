# -*- coding: utf-8 -*-
"""The index queue: many files in, one after another, with real progress.

Indexing used to happen inside the upload request: the browser waited, one
file at a time, and nothing else could be said about it until it ended. Now the
upload only writes the files to disk and hands them to this queue. One worker
indexes them in order, reports the page it is on, and the app can be searched
and compared while it runs.

What the numbers mean: ``pages_done`` of ``pages_total`` are pages actually
read, ``clauses`` are clauses actually written, ``ocr_pages`` are pages that
had no text layer and were read as pixels. A stage that has nothing countable
says so, and the screen shows an indeterminate bar instead of inventing a
percentage.
"""

import datetime
import os
import threading
import traceback
import uuid

from electra import ingest
from electra import store


def _now():
    return datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')


class Queue(object):
    """One worker, one library, and a job per file."""

    def __init__(self, database, files_dir):
        self.database = database
        self.files_dir = files_dir
        self.lock = threading.Lock()
        self.items = {}
        self.order = []
        self.worker = None
        self.wake = threading.Event()

    # ------------------------------------------------------------- public
    def submit(self, saved, fields):
        """saved: [(path, name)]. Returns the jobs, in the order given."""
        made = []
        with self.lock:
            for path, name in saved:
                job = {
                    'id': uuid.uuid4().hex[:12],
                    'name': name,
                    'path': path,
                    'title': (fields.get('title') or ''),
                    'fields': dict(fields),
                    'status': 'queued',
                    'stage': 'queued',
                    'pages_done': 0,
                    'pages_total': 0,
                    'clauses': 0,
                    'ocr_pages': 0,
                    'error': '',
                    'code': '',
                    'document_id': None,
                    'queued_at': _now(),
                    'started_at': '',
                    'finished_at': '',
                    'seconds': 0.0,
                }
                self.items[job['id']] = job
                self.order.append(job['id'])
                made.append(dict(job))
            self._ensure_worker()
        self.wake.set()
        return made

    def list(self):
        with self.lock:
            return [dict(self.items[job_id]) for job_id in self.order]

    def get(self, job_id):
        with self.lock:
            job = self.items.get(job_id)
            return dict(job) if job else None

    def retry(self, job_id):
        with self.lock:
            job = self.items.get(job_id)
            if job is None or job['status'] not in ('failed', 'done'):
                return None
            job.update(status='queued', stage='queued', pages_done=0,
                       pages_total=0, clauses=0, ocr_pages=0, error='',
                       code='', document_id=None, started_at='',
                       finished_at='', seconds=0.0)
            self._ensure_worker()
            again = dict(job)
        self.wake.set()
        return again

    def active(self):
        with self.lock:
            return any(job['status'] in ('queued', 'reading', 'indexing')
                       for job in self.items.values())

    def forget_finished(self):
        """Drop finished rows once the screen has shown them."""
        with self.lock:
            keep = []
            for job_id in self.order:
                job = self.items[job_id]
                if job['status'] in ('done', 'failed'):
                    del self.items[job_id]
                else:
                    keep.append(job_id)
            self.order = keep
        return True

    # ------------------------------------------------------------ private
    def _ensure_worker(self):
        if self.worker is not None and self.worker.is_alive():
            return
        self.worker = threading.Thread(target=self._run, name='electra-index')
        self.worker.daemon = True
        self.worker.start()

    def _next_job(self):
        with self.lock:
            for job_id in self.order:
                job = self.items.get(job_id)
                if job is not None and job['status'] == 'queued':
                    return job
        return None

    def _run(self):
        while True:
            job = self._next_job()
            if job is None:
                self.wake.wait(timeout=1.0)
                self.wake.clear()
                continue
            self._index(job)

    def _index(self, job):
        job['status'] = 'reading'
        job['stage'] = 'reading'
        job['started_at'] = _now()
        started = datetime.datetime.now()

        def progress(stage, done, total, clauses, ocr_pages):
            job['stage'] = stage
            job['status'] = stage if stage in ('reading', 'indexing') else job['status']
            job['pages_done'] = done
            job['pages_total'] = total
            job['clauses'] = clauses
            job['ocr_pages'] = ocr_pages

        fields = job.get('fields') or {}
        try:
            job['guessed'] = ingest.guess_metadata(
                job['name'], ingest.first_page_text(job['path']))
        except Exception:
            job['guessed'] = ingest.guess_metadata(job['name'], '')
        connection = store.connect(self.database)
        try:
            document_id, report = ingest.ingest(
                connection, job['path'],
                title=(fields.get('title') or job['title']
                       or job['guessed'].get('title') or job['name']),
                code_name=fields.get('code_name') or job['guessed'].get('code_name') or '',
                publisher=fields.get('publisher') or job['guessed'].get('publisher') or '',
                edition=fields.get('edition') or job['guessed'].get('edition') or '',
                year=fields.get('year') or job['guessed'].get('year') or '',
                language=fields.get('language') or job['guessed'].get('language') or '',
                source_url=fields.get('source_url') or '',
                access_rights=fields.get('access_rights') or 'user-provided',
                confidence=fields.get('confidence') or 'C',
                progress=progress)
            job.update(status='done', stage='done', document_id=document_id,
                       pages_done=report.get('pages', 0),
                       pages_total=report.get('pages', 0),
                       clauses=report.get('clauses', 0),
                       ocr_pages=report.get('ocr_pages', 0),
                       duplicate_of=report.get('duplicate_of') or '',
                       unreadable_pages=report.get('unreadable_pages') or [])
        except Exception as exc:
            job.update(status='failed', stage='failed')
            if store.is_locked(exc):
                job['code'] = 'library_busy'
                job['error'] = ('the library was busy with another write, so '
                                'this file was not added. Press retry.')
                job['error_ar'] = (u'المكتبة كانت مشغولة بكتابة تانية، فالملف ده '
                                   u'ماتضافش. دوس حاول تاني.')
            else:
                job['code'] = 'index_failed'
                job['error'] = str(exc)
                job['error_ar'] = u'الملف ده مافهرستش: %s' % str(exc)
            job['trace'] = traceback.format_exc()[-600:]
        finally:
            connection.close()
            job['finished_at'] = _now()
            job['seconds'] = round(
                (datetime.datetime.now() - started).total_seconds(), 1)
