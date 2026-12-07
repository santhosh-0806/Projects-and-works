#!/bin/bash

cd "$(dirname "$0")"

source .venv/bin/activate

export PYTHONPATH="$PWD/app"

echo ""
echo "=============================================="
echo "              🌿 CARBONIQ"
echo "=============================================="
echo ""
echo "Dashboard:"
echo "http://localhost:5000"
echo ""
echo "Login:"
echo "admin@carboniq.com"
echo "admin123"
echo ""
echo "=============================================="
echo ""

python app/app.py
