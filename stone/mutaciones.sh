#!/bin/sh
# Copia umbrales.stone a un temporal, mueve un umbral, corre stone test y espera que falle.
set -eu
cd "$(dirname "$0")/.."
if ! command -v stone >/dev/null 2>&1; then
  echo "falta stone 0.2.0 o posterior en el PATH" >&2
  exit 1
fi
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
sed 's/edad <= 16/edad <= 15/' stone/umbrales.stone > "$tmp/umbrales.stone"
if cmp -s stone/umbrales.stone "$tmp/umbrales.stone"; then
  echo "FALLO: el sed no encontró 'edad <= 16' en umbrales.stone" >&2
  exit 1
fi
if out=$(stone test "$tmp/umbrales.stone" 2>&1); then
  echo "FALLO: el test no detectó el umbral movido" >&2
  exit 1
fi
if ! printf '%s\n' "$out" | grep -q '^FAIL'; then
  echo "FALLO: stone terminó con error sin un test FAIL" >&2
  printf '%s\n' "$out" >&2
  exit 1
fi
echo "ok: el test detectó el umbral movido (guía de 16 a 15 años)"
