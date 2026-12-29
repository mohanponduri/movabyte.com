#!/usr/bin/env python3
"""Builds the site: wraps src/*.html in the shared header and footer, and turns
Spotter's privacy policy and support Markdown into pages.

    python3 build.py ../Fitness\ App/docs/store
"""
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent
STORE = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / "Fitness App" / "docs" / "store"

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<link rel="canonical" href="https://movabyte.com/{path}">
<link rel="icon" href="/assets/img/logo-mark.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/assets/img/apple-touch-icon.png">
<link rel="preload" href="/assets/fonts/inter.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/site.css">
</head>
<body>
<header class="site-header">
  <div class="wrap">
    <a class="brand" href="/"><img src="/assets/img/logo.svg" width="221" height="40" alt="Movabyte Technologies LLP"></a>
    <nav class="nav" aria-label="Main">
      <a href="/#services">Services</a>
      <a href="/spotter/"{spotter_current}>Spotter</a>
      <a href="/#contact">Contact</a>
    </nav>
  </div>
</header>
<main class="wrap">
{body}
</main>
<footer class="site-footer">
  <div class="wrap">
    <div class="left">
      <a href="/"><img src="/assets/img/logo.svg" width="133" height="24" alt="Movabyte Technologies LLP"></a>
      <span>© 2026 Movabyte Technologies LLP</span>
    </div>
    <nav aria-label="Footer">
      <a href="/spotter/privacy/">Spotter privacy policy</a>
      <a href="/spotter/support/">Spotter support</a>
    </nav>
  </div>
</footer>
</body>
</html>
"""


def write(out, title, description, active, body):
    path = out.removesuffix("index.html")
    current = ' aria-current="page"' if active == "spotter" else ""
    dest = ROOT / out
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(PAGE.format(title=html.escape(title), description=html.escape(description),
                                path=path, spotter_current=current, body=body.strip()))
    print("wrote", out)


def inline(text):
    text = html.escape(text, quote=False)
    text = re.sub(r"(https://[^\s<]+?)([.,;)]?)(?=\s|$)", r'<a href="\1">\1</a>\2', text)
    text = re.sub(r"\b([\w.]+@movabyte\.com)\b", r'<a href="mailto:\1">\1</a>', text)
    return text


def markdown(md):
    """The small subset the store docs use: #-headings, paragraphs, '- ' lists."""
    out, para, items = [], [], []

    def flush():
        if para:
            out.append("<p>" + "<br>".join(inline(l) for l in para) + "</p>")
            para.clear()
        if items:
            out.append("<ul>" + "".join(f"<li>{inline(i)}</li>" for i in items) + "</ul>")
            items.clear()

    for line in md.splitlines():
        line = line.rstrip()
        if not line:
            flush()
        elif m := re.match(r"(#{1,3}) (.*)", line):
            flush()
            n = len(m.group(1))
            out.append(f"<h{n}>{inline(m.group(2))}</h{n}>")
        elif line.startswith("- "):
            if para:
                flush()
            items.append(line[2:])
        else:
            para.append(line)
    flush()
    return "\n".join(out)


def doc(md_file, out, title, description, links):
    body = markdown((STORE / md_file).read_text())
    body = body.replace("<p>", '<p class="lede">', 1) if "<h1>" in body.split("\n", 1)[0] else body
    for phrase, href in links:
        assert phrase in body, f"{phrase!r} not found in {md_file}"
        body = body.replace(phrase, f'<a href="{href}">{phrase}</a>', 1)
    write(out, title, description, "spotter",
          f'<article class="doc">\n<p class="eyebrow"><a href="/spotter/" style="color:inherit">Spotter</a></p>\n{body}\n</article>')


for src in sorted((ROOT / "src").glob("*.html")):
    head, body = src.read_text().split("---\n", 1)
    meta = dict(line.split(": ", 1) if ": " in line else (line.rstrip(":"), "")
                for line in head.strip().splitlines())
    write(meta["out"], meta["title"], meta["description"], meta["active"], body)

doc("privacy-policy.md", "spotter/privacy/index.html", "Spotter privacy policy — Movabyte Technologies LLP",
    "What Spotter does with your information: workouts stay on your devices, and Spot sends data only to the AI company you pick, with your own key.",
    [])
doc("support.md", "spotter/support/index.html", "Spotter support — Movabyte Technologies LLP",
    "Help with Spotter, the strength-training app for iPhone and Apple Watch.",
    [("The privacy policy", "/spotter/privacy/"), ("Spotter privacy policy", "/spotter/privacy/")])
