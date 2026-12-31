#!/usr/bin/env bash
# uso: ./bajar.sh fuentes && ./correr.sh fuentes        (necesita git, python3 y pdftotext, del paquete poppler-utils)
set -euo pipefail
src=$(realpath "$1"); cd "$(dirname "$0")"; mkdir -p datos salidas
command -v pdftotext >/dev/null || { echo "falta pdftotext (paquete poppler-utils)"; exit 1; }
[ -e .venv ] || { python3 -m venv .venv; .venv/bin/pip install -q -r requirements.txt; }
P=.venv/bin/python
$P -m pytest -q tests
$P src/01_corpus.py "$src" | tee salidas/corpus.txt
$P src/02_extraer.py
$P src/validar.py "$src" | tee salidas/validacion.txt
$P src/03_redes.py > salidas/redes.txt & a=$!
$P src/04_supervivencia.py > salidas/supervivencia.txt & b=$!
$P src/04_supervivencia.py 2011 > salidas/supervivencia_2011.txt & c=$!
$P src/04_supervivencia.py 1997 > salidas/supervivencia_1997.txt & d=$!
wait $a; wait $b; wait $c; wait $d; ls salidas
