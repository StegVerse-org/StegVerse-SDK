#!/bin/sh
# Failure specimen F-33 (the field the builder dropped): run
# the experiment suite. The suite reproduces the historical
# failure under the buggy builder, proves a form-only check
# passes the defective close while the completeness check
# condemns it, proves the guarded builder refuses an
# incomplete close with the refusal receipted, and proves
# the following binding entry supplies the missing binding
# without editing the close.
set -eu
cd "demo-library/failure-dropped-field" 2>/dev/null || cd "$(dirname "$0")"
python3 -m unittest test_close_builder -v
