#!/bin/sh
# Corre las comparaciones de umbrales en Stone. Requiere stone 0.2.0 o posterior.
set -eu
cd "$(dirname "$0")/.."
if ! command -v stone >/dev/null 2>&1; then
  echo "falta stone 0.2.0 o posterior en el PATH" >&2
  exit 1
fi
stone check stone/umbrales.stone
stone test stone/umbrales.stone
sh stone/mutaciones.sh
