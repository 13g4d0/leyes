#!/usr/bin/env bash
# uso: ./correr.sh /ruta/al/clon/de/dominican-republic-law
set -euo pipefail
repo=$(realpath "$1"); cd "$(dirname "$0")"; mkdir -p datos salidas
[ -d .venv ] || { python3 -m venv .venv; .venv/bin/pip install -q -r requirements.txt; }
P=.venv/bin/python
$P -m pytest -q tests
$P src/01_corpus.py "$repo"
$P src/02_extraer.py
$P src/validar.py "$repo" | tee salidas/validacion.txt
$P src/03_redes.py > salidas/redes.txt & a=$!
$P src/04_supervivencia.py > salidas/supervivencia.txt & b=$!
wait $a; wait $b; ls salidas
