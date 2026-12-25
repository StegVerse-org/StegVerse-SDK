#!/bin/sh
# Failure specimen F-38 (the page that stands but does not
# route): run the experiment suite. The suite reproduces the
# historical failure in miniature (two routes lost, all five
# page files standing), proves the reader-side catalog walk
# flags exactly the unrouted sections, proves the remediation
# restores the routes without touching a page file, and proves
# absence is reported differently from unroutedness.
set -eu
cd "demo-library/failure-unrouted-page" 2>/dev/null || cd "$(dirname "$0")"
python3 -m unittest test_face -v
