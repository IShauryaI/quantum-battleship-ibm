#!/bin/bash
# Set up and start the game server on http://localhost:5001
set -e
cd "$(dirname "$0")"
[ -d venv ] || python3 -m venv venv
source venv/bin/activate
pip install -q -r requirements.txt
python app.py
