# -*- coding: utf-8 -*-
"""The runner every test file uses."""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for path in (ROOT, HERE):
    if path not in sys.path:
        sys.path.insert(0, path)

FAILED = []
PASSED = [0]


def check(label, ok, detail=None):
    if ok:
        PASSED[0] += 1
        print('  ok   %s' % label)
        return True
    FAILED.append(label)
    print('  FAIL %s' % label)
    if detail is not None:
        print('       got: %r' % (detail,))
    return False


def equal(label, got, want):
    return check(label, got == want, '%r != %r' % (got, want))


def finish(name):
    print('')
    if FAILED:
        print('%s: %d failed, %d passed' % (name, len(FAILED), PASSED[0]))
        print('  failed: %s' % ', '.join(FAILED))
        return 1
    print('%s: all %d checks passed' % (name, PASSED[0]))
    return 0


def section(title):
    print('')
    print(title)
