#!/bin/sh
# Failure specimen F-34 (the well-formed wrong name): run the
# experiment suite. The suite proves the wrong name passes the
# form check, proves the reader-side resolution check flags
# exactly the record whose name names nothing, and proves the
# correction binds the answering name without editing the
# filed record.
set -eu
cd "demo-library/failure-wrong-name" 2>/dev/null || cd "$(dirname "$0")"
python3 -m unittest test_names -v
