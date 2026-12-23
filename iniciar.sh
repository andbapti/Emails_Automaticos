#!/bin/bash
cd "$(dirname "$0")"

if command -v python3 >/dev/null 2>&1; then
    python3 enviar_cv.py
elif command -v python >/dev/null 2>&1; then
    python enviar_cv.py
else
    echo "No se encontró Python 3. Instálalo con el gestor de paquetes de tu sistema."
fi