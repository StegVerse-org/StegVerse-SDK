#!/bin/sh
# Failure specimen F-02 (the placeholder that passed): run the
# experiment suite. The suite reproduces the historical failure
# under the unguarded writer, proves the reader-side detection
# flags exactly the defective close, and proves the guarded
# writer refuses malformed manifest fields with the refusal
# receipted.
set -eu
cd "$(dirname "$0")"
python3 -m unittest test_segment_close -v
