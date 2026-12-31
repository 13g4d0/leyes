#!/usr/bin/env bash
# Clona las seis fuentes públicas en ./fuentes, en los commits usados aquí. Con ULTIMO=1, la versión más reciente.
set -euo pipefail
mkdir -p "${1:-fuentes}"; cd "${1:-fuentes}"; export GIT_LFS_SKIP_SMUDGE=1
bajar() { # carpeta repo commit [rutas...]
  local d=$1 r=$2 c=$3; shift 3
  [ -d "$d" ] && { echo "$d ya está"; return; }
  git clone -q --filter=blob:none --no-checkout "https://github.com/$r" "$d"
  [ $# -gt 0 ] && git -C "$d" sparse-checkout set --no-cone "$@"
  git -C "$d" checkout -q "$([ "${ULTIMO:-}" ] && echo HEAD || echo "$c")"; echo "$d listo"
}
bajar lexifina   lexifina/dominican-republic-law          22c712632324e7656dea43c05ff82fe135513992
bajar lawcodex   LawCodex/do                              b4a2c7b24599c13b43d6a8c2b5623275e9678e86
bajar leydo      ley-do/ley.do                            8fb8511cbbaee3e613ae9daaffca42196fe5f938 '/docs/leyes/' '/docs/decretos/' '/datos/leyes/' '/datos/decretos/'
bajar lexrd      Angelrmatoz/lexrd-app                    501baf1f634d146cd925f1e236683fa4d062ab8b '/backend/src/main/resources/knowledge-base/'
bajar leyesrdbot laamigra-max/Leyes-RD-Bot                ab4fe98a17b0fba3ae7650a3fb2775b3c6a92de7 '/sources_pdf/'
bajar sentencias lexifina/dominican-republic-law-caselaw  1769e6d5fbc359d6bbeb250b3f6a35a16273b494
