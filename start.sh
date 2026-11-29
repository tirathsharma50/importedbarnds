#!/usr/bin/env bash
set -e

# Change directory to project root
cd "$(dirname "$0")"

echo "=========================================================="
echo " Starting Imported Brands API & Management Dashboard"
echo "=========================================================="
echo " Database:   myfirstcollection (Port 3309)"
echo " Dashboard:  http://127.0.0.1:8000/dashboard"
echo " Swagger UI: http://127.0.0.1:8000/docs"
echo " ReDoc:      http://127.0.0.1:8000/redoc"
echo " Super Admin User: superadmin"
echo " Super Admin Pass: SuperAdmin@2026"
echo "=========================================================="

if [ -f "./venv/bin/python" ]; then
    PYTHON_EXEC="./venv/bin/python"
else
    PYTHON_EXEC="python3"
fi

exec $PYTHON_EXEC run.py
