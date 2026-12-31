set -euo pipefail
python3 -m unittest tests.test_surface_form_proof -v
python3 tools/surface_form_proof.py fixtures/surface_form/derived/descriptor.json --output surface-form-derived --check
python3 tools/surface_form_proof.py fixtures/surface_form/resident/descriptor.json --output surface-form-resident --check --expect NON_CONFORMANT
