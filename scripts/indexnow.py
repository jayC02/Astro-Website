"""Tell Bing (and other IndexNow engines) that pages have changed. Bing's index feeds ChatGPT search and Copilot.

    python scripts/indexnow.py            # every URL in sitemap.xml
    python scripts/indexnow.py /prices/   # just these paths

Run it after a deploy is live. The key file at the site root proves we own the domain.
"""
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOST = 'www.scotlandepc.com'
KEY = '05a89ce1af9916f8a9dc076371963276'

if sys.argv[1:]:
    urls = ['https://' + HOST + '/' + p.strip('/') + ('/' if p.strip('/') else '') for p in sys.argv[1:]]
else:
    urls = re.findall(r'<loc>(.*?)</loc>', (ROOT / 'sitemap.xml').read_text(encoding='utf-8'))
body = json.dumps({'host': HOST, 'key': KEY, 'keyLocation': f'https://{HOST}/{KEY}.txt', 'urlList': urls}).encode()
req = urllib.request.Request('https://api.indexnow.org/indexnow', data=body, headers={'Content-Type': 'application/json; charset=utf-8'})
with urllib.request.urlopen(req, timeout=30) as r:
    print(r.status, f'{len(urls)} URLs submitted')
