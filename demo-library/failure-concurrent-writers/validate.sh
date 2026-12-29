#!/bin/sh
# Failure specimen F-04 (a fork from concurrent writers): run
# the experiment suite. The suite reproduces the fork from two
# stale heads and shows every hash still recomputes, proves
# that following the links names the parent and both branches,
# proves that an index gap alone is not a fork, and proves the
# head guard keeps the line or refuses.
set -eu
cd "demo-library/failure-concurrent-writers" 2>/dev/null || cd "$(dirname "$0")"
python3 -m unittest test_chain_writers -v
