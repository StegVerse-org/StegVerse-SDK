#!/bin/sh
# Failure specimen F-05 (the state nobody advances): run the
# experiment suite. The suite checks the public-record values,
# shows that a count of states by presence cannot tell a stuck
# record from one in flight, proves that age against a bound
# names all twenty, shows the modelled idle check calling the
# chain finished, and proves the confirmer advances a state by
# appending and leaves every earlier entry unedited.
set -eu
cd "demo-library/failure-stuck-state" 2>/dev/null || cd "$(dirname "$0")"
python3 -m unittest test_state_census -v
