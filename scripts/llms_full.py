"""Rebuild llms-full.txt: llms.txt followed by the readable text of every page in sitemap.xml, as Markdown.

    python scripts/llms_full.py

AI assistants can read the whole site in one request. build.py runs this after writing the pages,
so the file never falls out of step with the site. Edit llms.txt by hand when pages are added.
"""
import html
import re
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP = {'script', 'style', 'svg', 'button', 'form', 'select', 'input', 'textarea', 'label', 'noscript', 'template'}
SKIP_CLASSES = {'toc', 'aside', 'crumbs', 'cta-band', 'mobile-bar', 'cookie-notice', 'ph-art', 'calc', 'calc-card', 'price-card',
                'explorer', 'thermo', 'map', 'coverage-map', 'sr-only', 'actions', 'accred'}
VOID = {'br', 'img', 'hr', 'meta', 'link', 'input', 'source', 'wbr'}


class Md(HTMLParser):
    def __init__(self, site):
        super().__init__(convert_charrefs=True)
        self.site, self.out, self.stack, self.skip, self.href, self.row = site, [], [], 0, None, None

    def _skipping(self, tag, attrs):
        a = dict(attrs)
        classes = set((a.get('class') or '').split())
        return tag in SKIP or a.get('aria-hidden') == 'true' or a.get('hidden') is not None or classes & SKIP_CLASSES

    def handle_starttag(self, tag, attrs):
        if tag in VOID:
            if tag == 'br' and not self.skip:
                self.out.append('\n')
            return
        skip = bool(self._skipping(tag, attrs))
        self.stack.append((tag, skip))
        if skip:
            self.skip += 1
        if self.skip:
            return
        a = dict(attrs)
        if re.fullmatch(r'h[1-6]', tag):
            self.out.append('\n\n' + '#' * int(tag[1]) + ' ')
        elif tag in ('p', 'div', 'section', 'ul', 'ol', 'table', 'details', 'dl', 'article'):
            self.out.append('\n\n')
        elif tag == 'li':
            self.out.append('\n- ')
        elif tag == 'summary':
            self.out.append('\n\n**')
        elif tag in ('strong', 'b'):
            self.out.append('**')
        elif tag == 'tr':
            self.row = []
        elif tag in ('td', 'th', 'dt', 'dd'):
            self.out.append(' ')
        elif tag == 'a':
            h = a.get('href') or ''
            self.href = (self.site + h) if h.startswith('/') else h if h.startswith('http') else None
            self.out.append('[' if self.href else '')

    def handle_endtag(self, tag):
        if tag in VOID or not self.stack:
            return
        while self.stack:
            t, skip = self.stack.pop()
            if skip:
                self.skip -= 1
            if t == tag:
                break
        if self.skip:
            return
        if tag == 'summary':
            self.out.append('**\n')
        elif tag in ('strong', 'b'):
            self.out.append('**')
        elif tag == 'a' and self.href:
            self.out.append(f']({self.href})')
            self.href = None
        elif tag in ('td', 'th'):
            self.out.append(' |')
        elif tag == 'tr':
            self.out.append('\n')
        elif tag in ('dt',):
            self.out.append(':')

    def handle_data(self, data):
        if not self.skip:
            self.out.append(re.sub(r'\s+', ' ', data))

    def text(self):
        t = ''.join(self.out)
        t = re.sub(r'\*\*\s*\*\*', '', t)
        t = re.sub(r'[ \t]+\n', '\n', t)
        t = re.sub(r'\n[ \t]+', '\n', t)
        t = re.sub(r'\n-[ \t]*\n+(?=#|\*\*)', '\n\n', t)  # list items that hold a heading
        t = re.sub(r'\n{3,}', '\n\n', t)
        return t.strip()


def page_text(path, site):
    doc = path.read_text(encoding='utf-8')
    title = html.unescape(re.search(r'<title>(.*?)</title>', doc, re.S).group(1))
    main = re.search(r'<main[^>]*>(.*)</main>', doc, re.S).group(1)
    p = Md(site)
    p.feed(main)
    return title, p.text()


def main(site=None):
    sitemap = (ROOT / 'sitemap.xml').read_text(encoding='utf-8')
    urls = re.findall(r'<loc>(.*?)</loc>', sitemap)
    site = site or re.match(r'https?://[^/]+', urls[0]).group(0)
    parts = [(ROOT / 'llms.txt').read_text(encoding='utf-8').strip()]
    for url in urls:
        rel = url[len(site):].strip('/')
        f = ROOT / rel / 'index.html' if rel else ROOT / 'index.html'
        title, text = page_text(f, site)
        parts.append(f'# {title}\nURL: {url}\n\n{text}')
    (ROOT / 'llms-full.txt').write_text('\n\n---\n\n'.join(parts) + '\n', encoding='utf-8', newline='\n')
    return len(urls)


if __name__ == '__main__':
    print(f'llms-full.txt: {main()} pages')
