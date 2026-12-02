#!/usr/bin/env python3
"""Turn a built tour page (docs/<slug>/index.html) into ONE self-contained HTML file.

Inlines style.css and site.js, embeds every local image (logo, photos, maps, world-map
decoration) as a base64 data URI, and rewrites relative links to absolute URLs, so the
file works when uploaded anywhere. External links (Google Fonts, WhatsApp, Google Maps,
bluediamondvoyage.com) are left as they are.

Usage: python3 make_standalone.py <docs-dir> <slug> <out.html> [--base https://.../Tours/]
"""
import base64, io, mimetypes, re, sys, pathlib
from PIL import Image

_cache = {}
def data_uri(path, box=1200):
    """Embed a file. Photos and maps are re-encoded as WebP no wider than `box` px to keep the file light."""
    key = (path, box)
    if key in _cache:
        return _cache[key]
    if path.suffix.lower() in ('.webp', '.jpg', '.jpeg'):
        im = Image.open(path).convert('RGB')
        im.thumbnail((box, box * 2))
        buf = io.BytesIO(); im.save(buf, 'WEBP', quality=72, method=6)
        _cache[key] = 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode()
        return _cache[key]
    mime = mimetypes.guess_type(str(path))[0] or ('image/webp' if path.suffix == '.webp' else 'application/octet-stream')
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode()

def main():
    args = sys.argv[1:]
    base = 'https://yashdoshi-byte.github.io/Tours/'
    if '--base' in args:
        i = args.index('--base'); base = args[i + 1]; del args[i:i + 2]
    docs, slug, out = pathlib.Path(args[0]), args[1], pathlib.Path(args[2])
    page_dir = docs / slug
    html = (page_dir / 'index.html').read_text(encoding='utf-8')

    # 1. stylesheet -> <style>, with url(...) images embedded
    def inline_css(m):
        css_path = (page_dir / m.group(1)).resolve()
        css = css_path.read_text(encoding='utf-8')
        css = re.sub(r'url\((?![\'"]?(?:data:|https?:))[\'"]?([^)\'"]+)[\'"]?\)',
                     lambda u: f'url({data_uri((css_path.parent / u.group(1)).resolve())})', css)
        return f'<style>\n{css}\n</style>'
    html = re.sub(r'<link rel="stylesheet" href="(\.\./[^"]+\.css)">', inline_css, html)

    # 2. scripts -> inline
    html = re.sub(r'<script src="(\.\./[^"]+\.js)"(?: defer)?></script>',
                  lambda m: '<script>\n' + (page_dir / m.group(1)).resolve().read_text(encoding='utf-8') + '\n</script>', html)

    # 3. local images -> data URIs
    def img(m):
        w = re.search(r'width="(\d+)"', m.group(0))
        box = 160 if w and int(w.group(1)) <= 120 else 1200   # small day thumbnails get a small copy
        return m.group(0).replace(m.group(1), data_uri((page_dir / m.group(1)).resolve(), box))
    html = re.sub(r'<img[^>]*?src="(\.\./[^"]+)"[^>]*>', img, html)

    # 4. remaining relative links -> absolute
    html = re.sub(r'href="\.\./([^"]*)"', lambda m: f'href="{base}{m.group(1)}"', html)

    left = re.findall(r'(?:src|href)="\.\.?/[^"]*"', html)
    if left:
        sys.exit(f'Relative references left: {left[:5]}')
    out.write_text(html, encoding='utf-8')
    print(f'{out}  {out.stat().st_size/1024/1024:.2f} MB')

if __name__ == '__main__':
    main()
