# -*- coding: utf-8 -*-
"""Run every test file and print one summary."""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = ['test_ingest.py', 'test_search.py', 'test_systems.py', 'test_assistant.py', 'test_update.py', 'test_changelog.py', 'test_lan.py', 'test_align.py', 'test_tables.py', 'test_real_text.py', 'test_locking.py', 'test_jobs.py', 'test_api.py', 'test_phase2.py']


def main():
    total = 0
    failures = []
    print('ELECTRA CODE tests')
    print('=' * 62)
    for name in FILES:
        process = subprocess.Popen([sys.executable, os.path.join(HERE, name)],
                                   stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT)
        output = process.communicate()[0]
        if not isinstance(output, str):
            output = output.decode('utf-8', 'replace')
        passed = output.count('  ok   ')
        total += passed
        ok = process.returncode == 0
        print('%-24s %4d checks   %s' % (name, passed,
                                         'passed' if ok else 'FAILED'))
        if not ok:
            failures.append(name)
            for line in output.splitlines():
                if 'FAIL' in line or 'failed:' in line:
                    print('    %s' % line)
    print('=' * 62)
    print('%d checks passed in %d files' % (total, len(FILES)))
    if failures:
        print('FAILED: %s' % ', '.join(failures))
        return len(failures)
    print('all tests passed')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
