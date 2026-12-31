#!/bin/sh
set -eu

cd "$(dirname "$0")/../.."
freight_python=${FREIGHT_PYTHON:-python3}
"$freight_python" -B code/check_examples.py --prefix 17
"$freight_python" -B code/17.2.1/test_assistant.py
"$freight_python" -B code/17.2.1/evaluate.py --tune
"$freight_python" -B code/17.2.1/evaluate.py --split held_out --check
FREIGHT_PYTHON="$freight_python" sh code/17.1.2/run_lab.sh
