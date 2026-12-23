#!/bin/bash
cd "$(dirname "$0")"

if command -v python3 >/dev/null 2>&1; then
    python3 enviar_cv.py
elif command -v python >/dev/null 2>&1; then
    python enviar_cv.py
else
    echo ""
    echo "No se encontró Python 3."
    echo "Instálalo desde: https://www.python.org/downloads/"
    echo ""
    read -n 1 -s -r -p "Pulsa una tecla para cerrar..."
fi