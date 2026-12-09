#!/usr/bin/env python3
"""
backend/run.py
--------------
Development entry point.

    python backend/run.py            -> http://127.0.0.1:5000

Set FLASK_ENV=production and a real SECRET_KEY in .env before deploying.
"""

import os
import sys

# Make the project root importable (so `import backend...` works)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.app import create_app  # noqa: E402

app = create_app()

if __name__ == "__main__":
    host = os.getenv("FLASK_RUN_HOST", "127.0.0.1")
    port = int(os.getenv("FLASK_RUN_PORT", "5000"))
    app.run(host=host, port=port, debug=app.config.get("DEBUG", False))
