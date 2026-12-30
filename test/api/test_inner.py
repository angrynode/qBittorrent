#!/usr/bin/env python3
#
# test_inner.py QBT_API_PORT QBT_PROFILE_DIR RTORRENT_IP_PORT

import sys

qbt_port = sys.argv[1]
qbt_profile_dir = sys.argv[2]
rtorrent_ip_port = sys.argv[3]

if __name__ == "__main__":
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parent))

from runner import Runner

runner = Runner(qbt_port, qbt_profile_dir, rtorrent_ip_port)

import glob

testCases = [x[6:-3] for x in glob.glob("cases/_*.py") if x != "cases/__init__.py"]

# The tests are sorted in alphanumeric order, not in natural sort order,
# such that `11` would be before `1`.
testCases.sort()

print(f"The following tests will be run: {', '.join(testCases)}")

import importlib

for testCase in testCases:
    print(f"\n\n======\nNow running test case {testCase}\n======\n\n")
    testCaseModule = importlib.import_module(f"cases.{testCase}")
    testCaseModule.run(runner)
