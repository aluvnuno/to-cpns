"""WSGI entry point for PythonAnywhere behind its HTTPS frontend."""
import os
from pathlib import Path

from app import create_app

private_dir = Path(os.environ['SKD_PRIVATE_DIR'])
if not (private_dir / 'skd.sqlite3').is_file():
    raise RuntimeError('Upload the SKD seed database to SKD_PRIVATE_DIR first.')

application = create_app(private_dir, public_host=os.environ['SKD_PUBLIC_HOST'], sqlite_wal=False,
    pages_origin=os.environ.get('SKD_PAGES_ORIGIN'))
