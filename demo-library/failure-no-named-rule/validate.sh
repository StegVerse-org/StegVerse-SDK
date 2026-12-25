#!/bin/sh
# Failure specimen F-31 (the act under no named rule): run the
# experiment suite. The suite proves the pin is the rule
# artifact's real SHA-256, that the ruled writer's entries
# carry the governing rule, the back-reference, and the
# reopening condition, that a tampered artifact is refused
# with the refusal receipted, and that the reader-side check
# flags exactly the pre-rule-form entries.
set -eu
cd "demo-library/failure-no-named-rule" 2>/dev/null || cd "$(dirname "$0")"
python3 -m unittest test_ruled_writer -v
