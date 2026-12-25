#!/bin/sh
# Failure specimen F-29 (the check that condemns the valid
# form): run the experiment suite. The suite proves the data
# verifies while checker v1 condemns it on form alone, that
# the v2 amendment carried as a RULE_CHANGE accepts it, that
# genuinely malformed entries are still refused, and that the
# data file's bytes are identical across the amendment.
set -eu
cd "demo-library/failure-check-condemns-form" 2>/dev/null || cd "$(dirname "$0")"
python3 -m unittest test_checker -v
