"""Build the public static frontend without copying private data."""
import argparse
import shutil
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('destination', type=Path)
parser.add_argument('api_origin')
args = parser.parse_args()
parsed = urlsplit(args.api_origin)
if (parsed.scheme != 'https' or not parsed.hostname or parsed.netloc != parsed.hostname
        or any((parsed.path, parsed.query, parsed.fragment))
        or not all(c.isalnum() or c in '.-' for c in parsed.hostname)):
    parser.error('api_origin must be an HTTPS origin with no path.')

destination = args.destination
(destination / 'static').mkdir(parents=True, exist_ok=True)
for name in ('app.js', 'queue.js', 'style.css'):
    shutil.copyfile(ROOT / 'static' / name, destination / 'static' / name)
html = (ROOT / 'static/index.html').read_text(encoding='utf-8')
meta = f"""<meta name="skd-api-origin" content="{args.api_origin}">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; connect-src {args.api_origin}; img-src 'self' data:; base-uri 'none'; form-action 'none'">"""
html = html.replace('</head>', meta + '\n</head>').replace('"/static/', '"./static/').replace('href="/"', 'href="./"')
(destination / 'index.html').write_text(html, encoding='utf-8')
(destination / '.nojekyll').touch()
