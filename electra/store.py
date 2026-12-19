# -*- coding: utf-8 -*-
"""The database: documents, pages, clauses, systems, saved items, media.

SQLite with FTS5, so there is nothing to install and the whole library is one
file the engineer can copy or back up. Every row that holds a requirement
carries the document it came from, the page it sits on, and the printed page
number, because a citation with no page is not a citation.
"""

import contextlib
import json
import os
import sqlite3
import threading

from electra import systems as systems_module
from electra import taxonomy

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    code_name TEXT NOT NULL DEFAULT '',
    publisher TEXT NOT NULL DEFAULT '',
    edition TEXT NOT NULL DEFAULT '',
    year TEXT NOT NULL DEFAULT '',
    language TEXT NOT NULL DEFAULT '',
    source_url TEXT NOT NULL DEFAULT '',
    access_rights TEXT NOT NULL DEFAULT 'user-provided',
    confidence TEXT NOT NULL DEFAULT 'C',
    file_path TEXT NOT NULL,
    file_sha256 TEXT NOT NULL DEFAULT '',
    page_count INTEGER NOT NULL DEFAULT 0,
    added_at TEXT NOT NULL DEFAULT '',
    last_verified TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'indexed',
    note TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS pages (
    id INTEGER PRIMARY KEY,
    document_id INTEGER NOT NULL,
    pdf_index INTEGER NOT NULL,
    printed_label TEXT NOT NULL DEFAULT '',
    width REAL NOT NULL DEFAULT 0,
    height REAL NOT NULL DEFAULT 0,
    text TEXT NOT NULL DEFAULT '',
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS clauses (
    id INTEGER PRIMARY KEY,
    document_id INTEGER NOT NULL,
    page_id INTEGER NOT NULL,
    number TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL DEFAULT '',
    kind TEXT NOT NULL DEFAULT 'clause',
    level INTEGER NOT NULL DEFAULT 1,
    body TEXT NOT NULL DEFAULT '',
    x0 REAL, y0 REAL, x1 REAL, y1 REAL,
    boxes TEXT NOT NULL DEFAULT '[]',
    systems TEXT NOT NULL DEFAULT '',
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE,
    FOREIGN KEY (page_id) REFERENCES pages(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS saved_references (
    id INTEGER PRIMARY KEY,
    clause_id INTEGER,
    document_id INTEGER,
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT '',
    kind TEXT NOT NULL DEFAULT 'star',
    quote TEXT NOT NULL DEFAULT '',
    page_id INTEGER,
    x0 REAL, y0 REAL, x1 REAL, y1 REAL,
    image_path TEXT NOT NULL DEFAULT '',
    tags TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS media (
    id INTEGER PRIMARY KEY,
    document_id INTEGER,
    clause_id INTEGER,
    kind TEXT NOT NULL DEFAULT 'video',
    title TEXT NOT NULL DEFAULT '',
    url TEXT NOT NULL DEFAULT '',
    local_path TEXT NOT NULL DEFAULT '',
    added_at TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS clause_usage (
    clause_id INTEGER PRIMARY KEY,
    opens INTEGER NOT NULL DEFAULT 0,
    last_opened TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS search_history (
    id INTEGER PRIMARY KEY,
    query TEXT NOT NULL,
    results INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS update_checks (
    id INTEGER PRIMARY KEY,
    document_id INTEGER,
    checked_at TEXT NOT NULL DEFAULT '',
    source TEXT NOT NULL DEFAULT '',
    outcome TEXT NOT NULL DEFAULT '',
    detail TEXT NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_pages_document ON pages(document_id, pdf_index);
CREATE INDEX IF NOT EXISTS idx_clauses_document ON clauses(document_id, page_id);
CREATE INDEX IF NOT EXISTS idx_clauses_number ON clauses(number);
CREATE INDEX IF NOT EXISTS idx_saved_kind ON saved_references(kind, id);
CREATE INDEX IF NOT EXISTS idx_media_document ON media(document_id);

CREATE VIRTUAL TABLE IF NOT EXISTS pages_fts USING fts5(
    text, tokenize = 'porter unicode61 remove_diacritics 2',
    content = 'pages', content_rowid = 'id'
);

CREATE VIRTUAL TABLE IF NOT EXISTS clauses_fts USING fts5(
    number, title, body, tokenize = 'porter unicode61 remove_diacritics 2',
    content = 'clauses', content_rowid = 'id'
);

CREATE TRIGGER IF NOT EXISTS pages_ai AFTER INSERT ON pages BEGIN
    INSERT INTO pages_fts(rowid, text) VALUES (new.id, new.text);
END;
CREATE TRIGGER IF NOT EXISTS pages_ad AFTER DELETE ON pages BEGIN
    INSERT INTO pages_fts(pages_fts, rowid, text)
    VALUES ('delete', old.id, old.text);
END;
CREATE TRIGGER IF NOT EXISTS pages_au AFTER UPDATE ON pages BEGIN
    INSERT INTO pages_fts(pages_fts, rowid, text)
    VALUES ('delete', old.id, old.text);
    INSERT INTO pages_fts(rowid, text) VALUES (new.id, new.text);
END;

CREATE TRIGGER IF NOT EXISTS clauses_ai AFTER INSERT ON clauses BEGIN
    INSERT INTO clauses_fts(rowid, number, title, body)
    VALUES (new.id, new.number, new.title, new.body);
END;
CREATE TRIGGER IF NOT EXISTS clauses_ad AFTER DELETE ON clauses BEGIN
    INSERT INTO clauses_fts(clauses_fts, rowid, number, title, body)
    VALUES ('delete', old.id, old.number, old.title, old.body);
END;
CREATE TRIGGER IF NOT EXISTS clauses_au AFTER UPDATE ON clauses BEGIN
    INSERT INTO clauses_fts(clauses_fts, rowid, number, title, body)
    VALUES ('delete', old.id, old.number, old.title, old.body);
    INSERT INTO clauses_fts(rowid, number, title, body)
    VALUES (new.id, new.number, new.title, new.body);
END;
"""

# columns added after the first release; an existing library is migrated in
# place instead of being thrown away
ADDED_COLUMNS = {
    'clauses': [('systems', "TEXT NOT NULL DEFAULT ''")],
    'saved_references': [
        ('kind', "TEXT NOT NULL DEFAULT 'star'"),
        ('quote', "TEXT NOT NULL DEFAULT ''"),
        ('page_id', 'INTEGER'),
        ('x0', 'REAL'), ('y0', 'REAL'), ('x1', 'REAL'), ('y1', 'REAL'),
        ('image_path', "TEXT NOT NULL DEFAULT ''"),
        ('tags', "TEXT NOT NULL DEFAULT ''"),
        ('title', "TEXT NOT NULL DEFAULT ''"),
        ('updated_at', "TEXT NOT NULL DEFAULT ''"),
    ],
}


# One place opens every connection, so no code path can miss these.
#
# SQLite has one writer at a time. In the default rollback journal a reader
# also blocks the writer's commit, and the default wait is five seconds, so a
# library being written to fails with "database is locked" instead of waiting.
# The three settings below are what make a second writer wait its turn instead
# of failing, and what keep a reader from blocking a commit at all.
BUSY_TIMEOUT_MS = 30000        # a contended write waits half a minute
BUSY_TIMEOUT_SECONDS = BUSY_TIMEOUT_MS / 1000.0

# Within one process, threads queue here before they write, so they never
# collide with each other at all. Separate processes are handled by the
# single-instance guard in electra/instance.py.
WRITE_LOCK = threading.RLock()


def connect(path):
    """Open the library with the settings every connection must have."""
    folder = os.path.dirname(os.path.abspath(path))
    if folder and not os.path.isdir(folder):
        os.makedirs(folder)
    connection = sqlite3.connect(path, timeout=BUSY_TIMEOUT_SECONDS)
    connection.row_factory = sqlite3.Row
    # the wait, set on the connection itself so it holds for every statement
    connection.execute('PRAGMA busy_timeout = %d' % BUSY_TIMEOUT_MS)
    # readers never block a writer's commit, and a writer never blocks a reader
    try:
        connection.execute('PRAGMA journal_mode = WAL')
    except sqlite3.OperationalError:
        pass                      # a network share may refuse; the rest holds
    connection.execute('PRAGMA synchronous = NORMAL')
    connection.execute('PRAGMA foreign_keys = ON')
    connection.executescript(SCHEMA)
    _migrate(connection)
    connection.commit()
    return connection


def journal_mode(connection):
    """What SQLite actually chose, for the tests and for the diagnostics."""
    return connection.execute('PRAGMA journal_mode').fetchone()[0]


def busy_timeout(connection):
    return connection.execute('PRAGMA busy_timeout').fetchone()[0]


@contextlib.contextmanager
def writing():
    """Serialise writes inside this process: one writer at a time, in order."""
    with WRITE_LOCK:
        yield


def is_locked(error):
    """True when SQLite refused because another writer or reader holds it."""
    text = str(error).lower()
    return 'database is locked' in text or 'database table is locked' in text


def _table_columns(connection, table):
    try:
        rows = connection.execute('PRAGMA table_info(%s)' % table).fetchall()
    except sqlite3.DatabaseError:
        return set()
    return set(row[1] for row in rows)


def _migrate(connection):
    """Bring an older library up to the current shape, keeping the data."""
    for table, columns in ADDED_COLUMNS.items():
        present = _table_columns(connection, table)
        if not present:
            continue
        for name, ddl in columns:
            if name in present:
                continue
            connection.execute('ALTER TABLE %s ADD COLUMN %s %s'
                               % (table, name, ddl))
    connection.commit()



def _invalidate_search_cache():
    """A cached answer about a library that has changed is a wrong answer."""
    try:
        from electra import search
        search.clear_cache()
    except Exception:
        pass


def get_meta(connection, key, default=''):
    row = connection.execute('SELECT value FROM meta WHERE key = ?',
                             (key,)).fetchone()
    return row[0] if row is not None else default


def set_meta(connection, key, value):
    connection.execute(
        'INSERT INTO meta (key, value) VALUES (?, ?)'
        ' ON CONFLICT(key) DO UPDATE SET value = excluded.value',
        (key, value))
    connection.commit()


# ------------------------------------------------------------- documents

def add_document(connection, **fields):
    """Insert one document and answer with its id."""
    columns = ['title', 'code_name', 'publisher', 'edition', 'year', 'language',
               'source_url', 'access_rights', 'confidence', 'file_path',
               'file_sha256', 'page_count', 'added_at', 'last_verified',
               'status', 'note']
    values = [fields.get(column, '') for column in columns]
    cursor = connection.execute(
        'INSERT INTO documents (%s) VALUES (%s)'
        % (', '.join(columns), ', '.join(['?'] * len(columns))), values)
    connection.commit()
    _invalidate_search_cache()
    return cursor.lastrowid


def get_document(connection, document_id):
    row = connection.execute('SELECT * FROM documents WHERE id = ?',
                             (document_id,)).fetchone()
    return dict(row) if row is not None else None


def list_documents(connection):
    rows = connection.execute(
        'SELECT * FROM documents ORDER BY code_name, edition, title').fetchall()
    return [dict(row) for row in rows]


def delete_document(connection, document_id):
    connection.execute('DELETE FROM clauses WHERE document_id = ?',
                       (document_id,))
    connection.execute('DELETE FROM pages WHERE document_id = ?',
                       (document_id,))
    connection.execute('DELETE FROM media WHERE document_id = ?',
                       (document_id,))
    connection.execute('DELETE FROM documents WHERE id = ?', (document_id,))
    connection.commit()
    _invalidate_search_cache()


# ----------------------------------------------------------------- pages

def add_page(connection, document_id, pdf_index, text, width=0.0, height=0.0,
             printed_label=''):
    cursor = connection.execute(
        'INSERT INTO pages (document_id, pdf_index, printed_label, width,'
        ' height, text) VALUES (?, ?, ?, ?, ?, ?)',
        (document_id, pdf_index, printed_label, width, height, text))
    return cursor.lastrowid


def page_for(connection, page_id):
    row = connection.execute('SELECT * FROM pages WHERE id = ?',
                             (page_id,)).fetchone()
    return dict(row) if row is not None else None


# --------------------------------------------------------------- clauses

def add_clause(connection, document_id, page_id, number, title, body,
               level=1, box=None, boxes=None, kind='clause'):
    box = box or (None, None, None, None)
    keys = systems_module.classify(number, title, body)
    cursor = connection.execute(
        'INSERT INTO clauses (document_id, page_id, number, title, kind,'
        ' level, body, x0, y0, x1, y1, boxes, systems)'
        ' VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
        (document_id, page_id, number, title, kind, level, body,
         box[0], box[1], box[2], box[3],
         json.dumps(boxes or []), systems_module.join(keys)))
    _invalidate_search_cache()
    return cursor.lastrowid


def backfill_systems(connection, force=False):
    """File every clause against the current map of the work.

    Runs once per version of the taxonomy: when the map changes, every clause
    is re-examined, because an area that was called something else last month
    is not the same area. A clause that names no area keeps an empty value and
    is not forced into one.
    """
    version = str(getattr(taxonomy, 'VERSION', 1))
    if not force and get_meta(connection, 'systems_version') == version:
        return 0
    rows = connection.execute(
        'SELECT id, number, title, body, systems FROM clauses').fetchall()
    changed = 0
    for row in rows:
        keys = systems_module.classify(row['number'], row['title'], row['body'])
        joined = systems_module.join(keys)
        if joined != (row['systems'] or ''):
            connection.execute('UPDATE clauses SET systems = ? WHERE id = ?',
                               (joined, row['id']))
            changed += 1
    set_meta(connection, 'systems_version', version)
    set_meta(connection, 'systems_backfilled', '1')
    connection.commit()
    _invalidate_search_cache()
    return changed


def system_counts(connection):
    """Every area, in project order, with how many clauses are filed under it."""
    counts = {}
    rows = connection.execute(
        "SELECT systems, COUNT(*) AS n FROM clauses"
        " WHERE systems <> '' GROUP BY systems").fetchall()
    for row in rows:
        for key in systems_module.split(row['systems']):
            counts[key] = counts.get(key, 0) + row['n']
    documents = {}
    for row in connection.execute(
            "SELECT DISTINCT systems, document_id FROM clauses"
            " WHERE systems <> ''").fetchall():
        for key in systems_module.split(row['systems']):
            documents.setdefault(key, set()).add(row['document_id'])
    result = []
    for area in systems_module.names():
        key = area['key']
        result.append({
            'key': key,
            'name': area['name'],
            'name_ar': area['name_ar'],
            'phase': area['phase'],
            'phase_name': area['phase_name'],
            'fileable': area['fileable'],
            'number': area['number'],
            'clauses': counts.get(key, 0),
            'documents': len(documents.get(key, ())),
        })
    return result


def clauses_in_system(connection, key, limit=300):
    pattern = '%,' + key + ',%'
    rows = connection.execute(
        'SELECT c.id AS clause_id, c.number, c.title, c.kind, c.body,'
        ' c.systems, c.x0, c.y0, c.x1, c.y1, c.boxes,'
        ' p.id AS page_id, p.pdf_index, p.printed_label, p.width, p.height,'
        ' p.text AS page_text,'
        ' d.id AS document_id, d.title AS document_title, d.code_name,'
        ' d.edition, d.year, d.publisher, d.confidence, d.access_rights,'
        ' d.source_url'
        ' FROM clauses c'
        ' JOIN pages p ON p.id = c.page_id'
        ' JOIN documents d ON d.id = c.document_id'
        " WHERE (',' || c.systems || ',') LIKE ?"
        ' ORDER BY d.code_name, p.pdf_index, c.number LIMIT ?',
        (pattern, limit)).fetchall()
    return [dict(row) for row in rows]


# ------------------------------------------------------------------ saved

SAVED_KINDS = ('star', 'highlight', 'note', 'screenshot', 'comparison')


def add_saved(connection, kind='star', clause_id=None, document_id=None,
              page_id=None, quote='', note='', title='', tags='',
              box=None, image_path=''):
    box = box or (None, None, None, None)
    cursor = connection.execute(
        'INSERT INTO saved_references (clause_id, document_id, page_id, kind,'
        ' quote, note, title, tags, image_path, x0, y0, x1, y1, created_at,'
        ' updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,'
        " datetime('now'), datetime('now'))",
        (clause_id, document_id, page_id, kind, quote, note, title, tags,
         image_path, box[0], box[1], box[2], box[3]))
    connection.commit()
    return cursor.lastrowid


def list_saved(connection, kind=None):
    sql = ('SELECT s.*, c.number, c.title AS clause_title, c.kind AS clause_kind,'
           ' p.printed_label, p.pdf_index, d.code_name, d.edition,'
           ' d.title AS document_title'
           ' FROM saved_references s'
           ' LEFT JOIN clauses c ON c.id = s.clause_id'
           ' LEFT JOIN pages p ON p.id = COALESCE(s.page_id, c.page_id)'
           ' LEFT JOIN documents d ON d.id = s.document_id')
    parameters = []
    if kind:
        sql += ' WHERE s.kind = ?'
        parameters.append(kind)
    sql += ' ORDER BY s.id DESC'
    rows = connection.execute(sql, parameters).fetchall()
    return [dict(row) for row in rows]


def delete_saved(connection, saved_id):
    row = connection.execute('SELECT * FROM saved_references WHERE id = ?',
                             (saved_id,)).fetchone()
    if row is None:
        return None
    connection.execute('DELETE FROM saved_references WHERE id = ?', (saved_id,))
    connection.commit()
    return dict(row)


def record_open(connection, clause_id):
    """One line of memory about what this engineer actually works with."""
    if not clause_id:
        return
    connection.execute(
        'INSERT INTO clause_usage (clause_id, opens, last_opened)'
        " VALUES (?, 1, datetime('now'))"
        ' ON CONFLICT(clause_id) DO UPDATE SET opens = opens + 1,'
        ' last_opened = excluded.last_opened', (clause_id,))
    connection.commit()


def usage_map(connection, clause_ids=None):
    sql = 'SELECT clause_id, opens FROM clause_usage'
    parameters = []
    if clause_ids:
        marks = ', '.join(['?'] * len(clause_ids))
        sql += ' WHERE clause_id IN (%s)' % marks
        parameters = list(clause_ids)
    rows = connection.execute(sql, parameters).fetchall()
    return dict((row['clause_id'], row['opens']) for row in rows)


def top_clauses(connection, limit=8):
    rows = connection.execute(
        'SELECT u.clause_id, u.opens, u.last_opened, c.number, c.title,'
        ' c.systems, p.printed_label, d.code_name, d.edition'
        ' FROM clause_usage u'
        ' JOIN clauses c ON c.id = u.clause_id'
        ' JOIN pages p ON p.id = c.page_id'
        ' JOIN documents d ON d.id = c.document_id'
        ' ORDER BY u.opens DESC, u.last_opened DESC LIMIT ?', (limit,)).fetchall()
    return [dict(row) for row in rows]


def top_searches(connection, limit=8):
    rows = connection.execute(
        'SELECT query, COUNT(*) AS times, MAX(created_at) AS last_at,'
        ' SUM(results) AS hits FROM search_history GROUP BY lower(query)'
        ' ORDER BY times DESC, last_at DESC LIMIT ?', (limit,)).fetchall()
    return [dict(row) for row in rows]


def saved_ids(connection):
    rows = connection.execute(
        'SELECT DISTINCT clause_id FROM saved_references'
        ' WHERE clause_id IS NOT NULL').fetchall()
    return set(row[0] for row in rows)


# ------------------------------------------------------------------ media

def add_media(connection, document_id=None, clause_id=None, kind='video',
              title='', url='', local_path=''):
    cursor = connection.execute(
        'INSERT INTO media (document_id, clause_id, kind, title, url,'
        " local_path, added_at) VALUES (?, ?, ?, ?, ?, ?, datetime('now'))",
        (document_id, clause_id, kind, title, url, local_path))
    connection.commit()
    return cursor.lastrowid


def media_for(connection, document_id=None, clause_id=None):
    rows = connection.execute(
        'SELECT * FROM media WHERE (document_id = ? OR ? IS NULL)'
        ' AND (clause_id = ? OR clause_id IS NULL) ORDER BY id',
        (document_id, document_id, clause_id)).fetchall()
    return [dict(row) for row in rows]


# ------------------------------------------------------------------ stats

def stats(connection):
    def count(sql):
        return connection.execute(sql).fetchone()[0]
    return {
        'documents': count('SELECT COUNT(*) FROM documents'),
        'pages': count('SELECT COUNT(*) FROM pages'),
        'clauses': count('SELECT COUNT(*) FROM clauses'),
        'saved': count('SELECT COUNT(*) FROM saved_references'),
        'notes': count("SELECT COUNT(*) FROM saved_references WHERE kind = 'note'"),
        'highlights': count(
            "SELECT COUNT(*) FROM saved_references WHERE kind = 'highlight'"),
        'screenshots': count(
            "SELECT COUNT(*) FROM saved_references WHERE kind = 'screenshot'"),
        'systemed': count("SELECT COUNT(*) FROM clauses WHERE systems <> ''"),
    }
