#!/usr/bin/env bash
# =============================================================================
#  Pipeline completo (macOS / Linux): captura -> dashboard_data.json -> dashboard_final.html
#
#  Uso (desde la carpeta raiz del proyecto):
#    ./actualizar_dashboard.sh [contrasena] [--solo-dashboard] [opciones del scraper]
#
#  Ejemplos:
#    ./actualizar_dashboard.sh
#    ./actualizar_dashboard.sh MiContrasena --max-archivos 10
#    ./actualizar_dashboard.sh MiContrasena --grupo "Salud"
#    ./actualizar_dashboard.sh MiContrasena --solo-dashboard
#
#  - Si no das contrasena, se usa "geostats2025".
#  - --solo-dashboard salta la captura y usa los CSV que ya estan en la carpeta.
#  - Cualquier otra opcion se pasa tal cual a actualizar_datos.py.
# =============================================================================
set -euo pipefail
cd "$(dirname "$0")"

PYTHON="python3"
command -v python3 >/dev/null 2>&1 || PYTHON="python"

PASSWORD="${1:-geostats2025}"
[ $# -gt 0 ] && shift

SKIP=0
EXTRA=()
for arg in "$@"; do
  if [ "$arg" = "--solo-dashboard" ]; then SKIP=1; else EXTRA+=("$arg"); fi
done

if [ "$SKIP" = "1" ]; then
  echo "== 1/3: se omite la captura, se usan los CSV existentes =="
else
  echo "== 1/3: capturando catalogo y diccionarios del portal =="
  "$PYTHON" actualizar_datos.py ${EXTRA[@]+"${EXTRA[@]}"}
fi

echo
echo "== 2/3: armando dashboard_data.json =="
cd dash
"$PYTHON" generar_dashboard_data.py \
  --catalogo ../catalogo_datos.csv \
  --variables ../tabla_variables.csv \
  --salida dashboard_data.json

echo
echo "== 3/3: armando dashboard_final.html =="
if [ ! -d node_modules ]; then
  echo "Instalando dependencias de Node por primera vez..."
  npm install
fi
node build.js "$PASSWORD"

echo
echo "Listo: $(pwd)/dashboard_final.html"
