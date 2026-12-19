#!/usr/bin/env python3
"""Automated SEO, internal-link, JSON-LD, verbatim-content, guardrail, and anti-PII audit for dose-guide."""

from __future__ import annotations

import html
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "interactions.json"
TERMS_DIR = ROOT / "data" / "terms"
OUT_DIR = ROOT / "docs"
LANGS = ("en", "uk", "ru", "es")
FORBIDDEN_HEADINGS = (
    "how to take",
    "як приймати",
    "как принимать",
    "cómo tomar",
)
FORBIDDEN = (
    "80+",
    "tier-1",
    "varnico@",
    "isitaya@",
    "данные только на телефоне",
    "дані лише на телефоні",
    "arsytyi.github.io/dose-guide",
    "good together",
    "добре поєднуються",
    "хорошо сочетаются",
    "compatibles juntos",
)


def main() -> int:
    errors: list[str] = []
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    subs = data["substances"]
    rules = data["rules"]
    # 4 landings + 4 guide pages + 4 contact pages + 4 terms pages + N*4 substance pages
    expected_content_pages = len(LANGS) * (4 + len(subs))
    root_helper_pages = {
        Path("index.html"),
        Path("guide/index.html"),
        Path("contact/index.html"),
        Path("terms/index.html"),
    }

    html_files = sorted(OUT_DIR.rglob("*.html"))
    if len(html_files) != expected_content_pages + len(root_helper_pages):
        errors.append(
            f"Expected {expected_content_pages + len(root_helper_pages)} HTML files, found {len(html_files)}"
        )

    href_re = re.compile(r'\b(?:href|src)="([^"]+)"')
    ld_re = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.DOTALL)
    title_re = re.compile(r"<title>(.*?)</title>", re.DOTALL)
    h2_re = re.compile(r"<h2\b[^>]*>(.*?)</h2>", re.DOTALL)
    desc_re = re.compile(r'<meta name="description" content="([^"]+)"')
    canon_re = re.compile(r'<link rel="canonical" href="([^"]+)"')
    hreflang_re = re.compile(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)"')

    for f in html_files:
        text = f.read_text(encoding="utf-8")
        rel = f.relative_to(OUT_DIR)
        low = text.lower()
        for bad in FORBIDDEN:
            if bad in low:
                errors.append(f"{rel}: contains forbidden string {bad!r}")

        # Refund block must live ONLY on contact pages (never landing/guide/substance)
        if 'id="refund-heading"' in text and rel.parts[-2:] != ("contact", "index.html"):
            errors.append(f"{rel}: contains unexpected refund-heading block")

        m_title = title_re.search(text)
        if not m_title:
            errors.append(f"{rel}: missing <title>")
        else:
            t_low = html.unescape(m_title.group(1)).lower()
            for bad_h in FORBIDDEN_HEADINGS:
                if bad_h in t_low:
                    errors.append(f"{rel}: <title> contains D-32 forbidden phrase {bad_h!r}")
        for m_h2 in h2_re.finditer(text):
            h2_low = html.unescape(re.sub(r"<[^>]+>", "", m_h2.group(1))).lower()
            for bad_h in FORBIDDEN_HEADINGS:
                if bad_h in h2_low:
                    errors.append(f"{rel}: <h2> contains D-32 forbidden phrase {bad_h!r}")
        if not desc_re.search(text):
            errors.append(f"{rel}: missing meta description")
        if not canon_re.search(text):
            errors.append(f"{rel}: missing canonical")

        hl = {m.group(1) for m in hreflang_re.finditer(text)}
        if hl != {"en", "uk", "ru", "es", "x-default"}:
            errors.append(f"{rel}: incomplete hreflang set {sorted(hl)}")

        if rel not in root_helper_pages:
            m_ld = ld_re.search(text)
            if not m_ld:
                errors.append(f"{rel}: missing JSON-LD")
            else:
                try:
                    json.loads(m_ld.group(1).replace("<\\/", "</"))
                except json.JSONDecodeError as e:
                    errors.append(f"{rel}: invalid JSON-LD: {e}")

        for m in href_re.finditer(text):
            url = m.group(1)
            if url.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target_part = url.split("#", 1)[0].split("?", 1)[0]
            if not target_part:
                continue
            resolved = (f.parent / target_part).resolve()
            if resolved.is_dir():
                resolved = resolved / "index.html"
            if not resolved.exists():
                errors.append(f"{rel}: broken internal ref {url!r} -> {resolved}")

    # Verify verbatim catalog texts on all N * 4 substance pages
    for sub in subs:
        key = sub["key"]
        for lang in LANGS:
            p = OUT_DIR / lang / "s" / key / "index.html"
            if not p.exists():
                errors.append(f"Missing substance page {p}")
                continue
            txt = p.read_text(encoding="utf-8")
            for field in ("about", "intake", "cautions"):
                expected = html.escape(sub["info"][lang][field], quote=True)
                if expected not in txt:
                    errors.append(f"{lang}/s/{key}: verbatim {field} text mismatch")
            for r in rules:
                if r["a"] == key or r["b"] == key:
                    expected_r = html.escape(r[lang], quote=True)
                    if expected_r not in txt:
                        errors.append(f"{lang}/s/{key}: verbatim rule {r['a']}-{r['b']} missing")

    # Verify verbatim Terms of Use on all 4 language pages
    tag_re = re.compile(r"<[^>]+>")
    for lang in LANGS:
        tp = OUT_DIR / lang / "terms" / "index.html"
        if not tp.exists():
            errors.append(f"Missing terms page {tp}")
            continue
        plain = html.unescape(tag_re.sub("", tp.read_text(encoding="utf-8")))
        for ln in (TERMS_DIR / f"{lang}.txt").read_text(encoding="utf-8").splitlines():
            s = ln.strip()
            if not s:
                continue
            if s.startswith("> "):
                s = s[2:].strip()
            elif s.startswith("## "):
                s = s[3:].strip()
            if s not in plain:
                errors.append(f"{lang}/terms: verbatim line missing: {s[:60]!r}")

    sm_path = OUT_DIR / "sitemap.xml"
    if not sm_path.exists():
        errors.append("Missing sitemap.xml")
    else:
        tree = ET.parse(sm_path)
        urls = tree.getroot().findall("{http://www.sitemaps.org/schemas/sitemap/0.9}url")
        if len(urls) != expected_content_pages:
            errors.append(f"sitemap.xml: expected {expected_content_pages} URLs, found {len(urls)}")

    if not (OUT_DIR / "robots.txt").exists():
        errors.append("Missing robots.txt")
    if not (OUT_DIR / ".nojekyll").exists():
        errors.append("Missing .nojekyll")
    cname_path = OUT_DIR / "CNAME"
    if not cname_path.exists() or cname_path.read_text(encoding="utf-8").strip() != "getdoseapp.com":
        errors.append("Missing or invalid docs/CNAME (expected getdoseapp.com)")

    if errors:
        print(f"FAILED with {len(errors)} error(s):")
        for e in errors[:25]:
            print("  -", e)
        return 1

    print(
        f"OK: verified {len(html_files)} HTML files ({expected_content_pages} content pages), "
        f"all internal links/assets, hreflang x5, JSON-LD, sitemap.xml ({expected_content_pages} URLs), "
        f"100% verbatim texts ({len(subs)} substances x 4 langs + {len(rules)} rules), 0 forbidden strings."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
