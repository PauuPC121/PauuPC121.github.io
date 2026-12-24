#!/bin/bash
# Renderiza la panorámica de Barcelona, una imagen por luz. Necesita la gráfica libre. Se puede cortar y seguir: lo que ya está no se repite.
# Uso:  bash fuente/render_capas.sh <carpeta_datos> <salida> [ancho=4320] [muestras=128] [capas...]
set -e
AQUI="$(cd "$(dirname "$0")" && pwd -W 2>/dev/null || pwd)"; D="$1"; S="$2"; W="${3:-4320}"; M="${4:-128}"; shift; shift; shift || true; shift || true
B="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.2/blender.exe}"; mkdir -p "$S"
SOL="190,26" # rumbo y altura: el mismo de atmosfera.js (DIA) y de sala.py
Q=("$@"); [ ${#Q[@]} -eq 0 ] && Q=(cielo mascaras sol)
for c in "${Q[@]}"; do
  [ -s "$S/C_$c.exr" ] && { echo "$c: ya estaba"; continue; }
  case $c in sol) luz="sol:$SOL"; m=$M ;; mascaras) luz=$c; m=48 ;; *) luz=$c; m=$M ;; esac
  t=$SECONDS; "$B" -b --factory-startup -P "$AQUI/barcelona.py" -- "$D" "$S/tmp_$c" "$luz" "$W" "$m" -46,26,-24,14 > "$S/$c.log" 2>&1 || { echo "$c: falló, mira $S/$c.log"; exit 1; }
  mv "$S/tmp_$c.exr" "$S/C_$c.exr"; echo "$c: $((SECONDS - t)) s"
done
