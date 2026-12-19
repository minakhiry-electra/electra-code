# -*- coding: utf-8 -*-
"""One copy of the program at a time, on one library.

The library is a single SQLite file, and SQLite has one writer at a time. Two
copies of the program on the same file therefore fight: one of them holds the
write lock while it indexes, the other waits, and the wait ends in
"database is locked". The launcher can be double-clicked, and an old window can
survive a self-update, so nothing but this file stops that from happening.

The guard is a lock on a file in the library folder. The operating system drops
the lock when the process ends, however it ends, so a crash never leaves a
stale claim behind. The second copy says plainly, in both languages, that the
program is already running and where, and opens the window that has it.
"""

import json
import os


def _try_lock(handle):
    """Take an exclusive lock without waiting. False when someone has it."""
    try:
        import fcntl
    except ImportError:
        fcntl = None
    if fcntl is not None:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except OSError:
            return False
    try:
        import msvcrt
    except ImportError:
        return True                    # nothing to lock with: let it run
    try:
        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        return True
    except OSError:
        return False


class Guard(object):
    """Held for as long as this process is the one running the app."""

    def __init__(self, home):
        self.path = os.path.join(home, 'electra.running')
        self.handle = None
        self.info = {}

    def acquire(self, port=0):
        """True when this process is now the only one. False when not."""
        if not os.path.isdir(os.path.dirname(self.path)):
            try:
                os.makedirs(os.path.dirname(self.path))
            except OSError:
                pass
        handle = open(self.path, 'a+')
        if not _try_lock(handle):
            handle.close()
            return False
        self.handle = handle
        self.announce(port)
        return True

    def announce(self, port):
        """Record where this copy is listening, for the next one to read."""
        self.info = {'pid': os.getpid(), 'port': port}
        if self.handle is None:
            return
        try:
            self.handle.seek(0)
            self.handle.truncate()
            self.handle.write(json.dumps(self.info))
            self.handle.flush()
            os.fsync(self.handle.fileno())
        except (OSError, ValueError):
            pass

    def existing(self):
        """Where the copy that has it says it is listening."""
        try:
            with open(self.path, 'r') as handle:
                data = json.loads(handle.read() or '{}')
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    def release(self):
        if self.handle is None:
            return
        try:
            self.handle.close()
        finally:
            self.handle = None


ALREADY_RUNNING = u"""ELECTRA CODE is already running, and one copy at a time is what keeps the library safe.

The window that has it is here:  %s
This copy will not open a second writer on the same library. Close the other window first if you want to move it, then start this one again.

---

ELECTRA CODE شغال بالفعل، ونسخة واحدة بس هي اللي بتحمي المكتبة.
الشاشة اللي فيها البرنامج هنا:  %s
النسخة دي مش هتفتح كاتب تاني على نفس المكتبة. لو عايز تنقلها، اقفل الشاشة التانية الأول وبعدين افتح دي تاني.
"""
