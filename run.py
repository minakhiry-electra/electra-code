# -*- coding: utf-8 -*-
"""ELECTRA CODE - start here.

    python3 run.py                 open the app on http://127.0.0.1:8765
    python3 run.py index FILE.pdf  add a PDF from the command line
    python3 run.py sample          add the built-in sample document
    python3 run.py stats           what is indexed
"""

import argparse
import os
import sys
import webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from electra import ingest
from electra import instance
from electra import server
from electra import store

def library_root():
    """Where the library lives: outside the program, so a new version can be
    dropped in without touching a single indexed document.

    An older copy that kept its library inside the program folder is moved
    here once, on the first run of this version.
    """
    override = os.environ.get('ELECTRA_HOME')
    if override:
        return override
    home = os.path.join(os.path.expanduser('~'), 'ElectraCode')
    legacy = os.path.join(HERE, 'data')
    if os.path.isdir(legacy) and not os.path.isdir(home):
        try:
            import shutil as _shutil
            _shutil.move(legacy, home)
            print('your library was moved to %s' % home)
        except Exception:
            return legacy
    return home


DATA = library_root()
DATABASE = os.path.join(DATA, 'electra.db')
FILES = os.path.join(DATA, 'files')


def open_database():
    if not os.path.isdir(DATA):
        os.makedirs(DATA)
    return store.connect(DATABASE)


def command_index(args):
    connection = open_database()
    try:
        document_id, report = ingest.ingest(
            connection, args.path, title=args.title or
            os.path.splitext(os.path.basename(args.path))[0],
            code_name=args.code or '', edition=args.edition or '',
            publisher=args.publisher or '', year=args.year or '',
            confidence=args.confidence)
    finally:
        connection.close()
    print('document %d: %d pages, %d clauses'
          % (document_id, report['pages'], report['clauses']))
    if report['unreadable_pages']:
        print('pages with no text layer: %s'
              % ', '.join(str(index + 1) for index in report['unreadable_pages']))
    return 0


def command_sample(args):
    sys.path.insert(0, os.path.join(HERE, 'tests'))
    import make_sample
    target = os.path.join(DATA, 'sample-code.pdf')
    if not os.path.isdir(DATA):
        os.makedirs(DATA)
    make_sample.build(target)
    connection = open_database()
    try:
        document_id, report = ingest.ingest(
            connection, target, title='Sample Electrical Code (test data)',
            code_name='SAMPLE', edition='2026', publisher='Self-authored',
            confidence='C', note='Test data. Not a real code.')
    finally:
        connection.close()
    print('sample indexed: %d pages, %d clauses'
          % (report['pages'], report['clauses']))
    return 0


def command_stats(args):
    connection = open_database()
    try:
        counts = store.stats(connection)
        print('documents: %d' % counts['documents'])
        print('pages:     %d' % counts['pages'])
        print('clauses:   %d' % counts['clauses'])
        print('saved:     %d' % counts['saved'])
        for document in store.list_documents(connection):
            print('  [%d] %s %s - %d pages'
                  % (document['id'], document['code_name'],
                     document['edition'], document['page_count']))
    finally:
        connection.close()
    return 0


def local_addresses():
    """The addresses other devices on this network can use, best effort."""
    found = []
    try:
        import socket
        host = socket.gethostname()
        for info in socket.getaddrinfo(host, None):
            address = info[4][0]
            if address.startswith('127.') or ':' in address:
                continue
            if address not in found:
                found.append(address)
    except Exception:
        pass
    if not found:
        try:
            import socket
            probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            probe.connect(('8.8.8.8', 80))
            found.append(probe.getsockname()[0])
            probe.close()
        except Exception:
            pass
    return found


GUARD = []


def command_serve(args):
    if not ingest.available():
        print('PyMuPDF is needed to read PDFs:  pip install pymupdf')
        return 2
    if not os.path.isdir(DATA):
        os.makedirs(DATA)
    # one copy at a time: a second writer on one library is the thing that
    # turns an upload into "database is locked"
    guard = instance.Guard(DATA)
    if not guard.acquire(args.port):
        other = guard.existing()
        url = 'http://127.0.0.1:%d' % (other.get('port') or args.port)
        print(instance.ALREADY_RUNNING % (url, url))
        if not args.no_browser:
            try:
                webbrowser.open(url)
            except Exception:
                pass
        return 0
    GUARD.append(guard)
    httpd = server.serve(DATABASE, FILES, args.host, args.port)
    guard.announce(httpd.server_address[1])
    address = 'http://%s:%d' % (args.host, args.port)
    print('ELECTRA CODE is running at %s' % address)
    if args.host in ('0.0.0.0', '::'):
        print('on this machine: http://127.0.0.1:%d' % args.port)
        for name in local_addresses():
            print('on the network:  http://%s:%d  (open this on your phone)'
                  % (name, args.port))
    print('library:  %s' % DATA)
    print('press Ctrl+C to stop')
    if not args.no_browser:
        try:
            webbrowser.open(address)
        except Exception:
            pass
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print('\nstopped')
    finally:
        httpd.server_close()
        guard.release()
    return 0


def main():
    parser = argparse.ArgumentParser(description='ELECTRA CODE')
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--no-browser', action='store_true')
    sub = parser.add_subparsers(dest='command')

    serve = sub.add_parser('serve', help='run the app (default)')
    serve.add_argument('--host', default=argparse.SUPPRESS)
    serve.add_argument('--port', type=int, default=argparse.SUPPRESS)
    serve.add_argument('--no-browser', action='store_true',
                       default=argparse.SUPPRESS)
    serve.set_defaults(func=command_serve)

    index = sub.add_parser('index', help='add a PDF')
    index.add_argument('path')
    index.add_argument('--title')
    index.add_argument('--code')
    index.add_argument('--edition')
    index.add_argument('--publisher')
    index.add_argument('--year')
    index.add_argument('--confidence', default='C')
    index.set_defaults(func=command_index)

    sample = sub.add_parser('sample', help='add the built-in sample document')
    sample.set_defaults(func=command_sample)

    counts = sub.add_parser('stats', help='what is indexed')
    counts.set_defaults(func=command_stats)

    args = parser.parse_args()
    if args.command is None:
        args.command = 'serve'
        args.func = command_serve
    return args.func(args)


if __name__ == '__main__':
    raise SystemExit(main())
