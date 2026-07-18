#!/usr/bin/env bash
# Regenerate the whole KiCad project from tools/design.py and validate it.
set -euo pipefail
cd "$(dirname "$0")/tools"
# Use the project venv if present, otherwise fall back to python3 on PATH.
# Create the venv with:  python3 -m venv venv && venv/bin/pip install -r requirements.txt
if [ -x ../venv/bin/python ]; then
  PY=../venv/bin/python
else
  PY=python3
fi
echo "generating schematic..."; $PY gen_sch.py
echo "generating pcb...";       $PY gen_pcb.py
echo "generating project/dru..."; $PY gen_project.py
echo "generating bom...";        $PY gen_bom.py
echo
$PY validate.py
