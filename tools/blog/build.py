#!/usr/bin/env python3
"""Build /blog index, RSS, and post pages from tools/blog/content/*.json.

Swap or revise a post by editing its JSON (and any assets), then rerun:

    python3 tools/blog/build.py

Chrome (nav, footer, shared CSS, consent, lead form) is copied from
order-to-cash/index.html so the blog stays aligned with the live landers.
Do not edit generated HTML by hand if you can change the JSON instead.
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from datetime import date, datetime
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONTENT_DIR = Path(__file__).resolve().parent / "content"
BLOG_CSS = Path(__file__).resolve().parent / "blog.css"
CHROME_SRC = ROOT / "order-to-cash" / "index.html"
BLOG_DIR = ROOT / "blog"
SITEMAP = ROOT / "sitemap.xml"
SITE = "https://bumatechnology.com"
TODAY = date(2026, 12, 21)

NAV_TEMPLATE = """\
<nav class="site-nav" id="nav">
  <div class="container nav-inner">
    <a href="/" class="logo">
      <img src="/logo-white.png" alt="BuMa" class="logo-img" width="160" height="58" decoding="async" />
    </a>
    <button class="nav-toggle" id="navToggle" aria-label="Open menu" aria-expanded="false" aria-controls="navLinks" type="button">
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M3 6h18M3 12h18M3 18h18"/></svg>
    </button>
    <div class="nav-links" id="navLinks">
      <a href="/celigo-ipaas/">iPaaS</a>
      <a href="/netsuite-integration/">ERP</a>
      <a href="/ai-automation/">AI Automation</a>
      <a href="/dashboards/">Dashboards</a>
      <a href="/work/">Work</a>
      <a href="/about/">About</a>
      <a href="/blog/"{blog_attr}>Blog</a>
      <a href="/contact" class="btn btn-primary">Book a 30-minute call <span class="arrow">→</span></a>
    </div>
  </div>
</nav>
"""

FOOTER = """\
<footer>
  <div class="foot-pattern" aria-hidden="true"></div>
  <div class="foot-watermark" aria-hidden="true">BUMA</div>
  <div class="container">
    <div class="foot-grid">
      <div class="foot-brand">
        <a href="/" class="logo">
          <img src="/logo-white.png" alt="BuMa" class="logo-img" width="160" height="58" loading="lazy" decoding="async" />
        </a>
        <p class="foot-tag">BuMa is an iPaaS strategic partner and NetSuite specialist for mid-market ecommerce and order-to-cash brands.</p>
      </div>
      <div class="foot-col">
        <h4>Capabilities</h4>
        <ul>
          <li><a href="/celigo-ipaas/">Celigo iPaaS</a></li>
          <li><a href="/celigo-audit/">Celigo Audit</a></li>
          <li><a href="/3pl-cutover/">3PL Cutover</a></li>
          <li><a href="/netsuite-integration/">NetSuite ERP</a></li>
          <li><a href="/ai-automation/">AI Automation</a></li>
          <li><a href="/dashboards/">Operational Dashboards</a></li>
        </ul>
      </div>
      <div class="foot-col">
        <h4>Company</h4>
        <ul>
          <li><a href="/about/">About</a></li>
          <li><a href="/work/">Work</a></li>
          <li><a href="/blog/">Blog</a></li>
          <li><a href="/contact">Contact</a></li>
          <li><a href="/privacy-policy/">Privacy Policy</a></li>
        </ul>
      </div>
      <div class="foot-col">
        <h4>Partners</h4>
        <ul>
          <li><a href="/celigo-ipaas/">Celigo iPaaS Integration</a></li>
          <li><a href="/netsuite-integration/">NetSuite Platform Specialist</a></li>
          <li><a href="/ai-automation/">AI Automation</a></li>
        </ul>
      </div>
    </div>
    <div class="foot-bottom">
      <div class="foot-copy">© 2026 BuMa Technology · All rights reserved</div>
    </div>
  </div>
</footer>
"""

STICKY = """\
<a href="/contact" class="sticky-cta" id="stickyCta">
  <span class="sticky-dot"></span>
  <span>Book a 30-minute call</span>
  <span class="arrow">→</span>
</a>
"""

SCRIPTS = """\
<script>/* Mobile nav toggle */
(function(){
var t=document.getElementById('navToggle');
var l=document.getElementById('navLinks');
if(!t||!l) return;
t.addEventListener('click',function(){
var o=l.classList.toggle('is-open');
t.setAttribute('aria-expanded',o?'true':'false');
});
l.addEventListener('click',function(e){
if(e.target.tagName==='A') l.classList.remove('is-open');
});
})();</script>
<script>/* Sticky CTA */
(function(){
  var cta = document.getElementById('stickyCta');
  if (!cta) return;
  function update() {
    var scrolled = window.scrollY > 700;
    var finalCta = document.querySelector('.blog-cta, .final-cta, .contact-section');
    var nearEnd = false;
    if (finalCta) {
      var r = finalCta.getBoundingClientRect();
      if (r.top < window.innerHeight) nearEnd = true;
    }
    cta.classList.toggle('visible', scrolled && !nearEnd);
  }
  window.addEventListener('scroll', update, { passive: true });
  window.addEventListener('resize', update);
  update();
})();</script>
<script src="/leadform.js" defer></script>
"""

PF_HEAD_SCRIPT = """<script>(function(){var _si=window.setInterval;window.setInterval=function(fn,ms){var a=[].slice.call(arguments,2);return _si(function(){if(!document.hidden)fn.apply(null,a)},ms)};document.addEventListener("visibilitychange",function(){document.documentElement.classList.toggle("pf-hidden",document.hidden)});window.addEventListener("DOMContentLoaded",function(){var io=new IntersectionObserver(function(es){es.forEach(function(e){e.target.classList.toggle("pf-off",!e.isIntersecting)})},{rootMargin:"120px"});document.querySelectorAll("section,footer").forEach(function(s){io.observe(s)});document.querySelectorAll("img").forEach(function(i){if(!i.loading)i.loading="lazy";i.decoding="async"})});})();</script>
"""



def nav_html(active_blog: bool = False) -> str:
    attr = ' class="active" aria-current="page"' if active_blog else ""
    return NAV_TEMPLATE.replace("{blog_attr}", attr)


def fail(msg: str) -> None:
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(1)


def load_shared_styles() -> str:
    html = CHROME_SRC.read_text()
    blocks = re.findall(r"<style[^>]*>[\s\S]*?</style>", html)
    if not blocks:
        fail(f"no <style> blocks in {CHROME_SRC}")
    return "\n".join(blocks)


def verify_chrome() -> None:
    html = CHROME_SRC.read_text()
    if '<nav class="site-nav" id="nav">' not in html:
        fail("site nav missing from chrome source")
    if "Book a 30-minute call" not in html and "Book a call" not in html:
        fail("call CTA missing from chrome source")
    if "data-leadform" not in html:
        fail("lead form hook missing from chrome source")
    if '<script src="/consent.js"></script>' not in html:
        fail("consent.js hook missing from chrome source — do not invent a replacement")
    if '<script src="/leadform.js" defer></script>' not in html:
        fail("leadform.js hook missing from chrome source")


def load_posts() -> list[dict]:
    posts = []
    for path in sorted(CONTENT_DIR.glob("*.json")):
        data = json.loads(path.read_text())
        data["_path"] = path
        if not data.get("slug") or not data.get("title"):
            fail(f"{path.name} needs slug and title")
        posts.append(data)
    if not posts:
        fail(f"no JSON posts in {CONTENT_DIR}")
    posts.sort(key=lambda p: p.get("datePublished") or "", reverse=True)
    return posts


def canonical_url(post: dict) -> str:
    """Page URL GitHub Pages actually serves.

    A slashless directory URL 301s to the trailing-slash form. Canonical,
    Open Graph, JSON-LD, RSS, and the sitemap must use that form.
    """
    url = (post.get("canonical") or f"{SITE}/blog/{post['slug']}").strip()
    if url.endswith("/"):
        return url
    return url + "/"


def post_url(post: dict) -> str:
    return canonical_url(post)


def post_href(post: dict) -> str:
    """Root-relative card link, same path as the canonical URL."""
    url = canonical_url(post)
    if url.startswith(SITE):
        return url[len(SITE) :]
    return f"/blog/{post['slug']}/"


def asset_url(post: dict, filename: str) -> str:
    return f"/blog/{post['slug']}/{filename}"


def format_date(iso: str) -> str:
    try:
        return datetime.strptime(iso, "%Y-%m-%d").strftime("%B %-d, %Y")
    except ValueError:
        return iso


_RICH = re.compile(r"(\*\*[^*]+?\*\*|\*[^*]+?\*|\[.*?\]\([^)]+\))")


def rich(text: str) -> str:
    parts = _RICH.split(text or "")
    out: list[str] = []
    for part in parts:
        if part.startswith("**") and part.endswith("**") and len(part) >= 4:
            out.append(f"<strong>{escape(part[2:-2])}</strong>")
        elif part.startswith("*") and part.endswith("*") and len(part) >= 2:
            out.append(f"<em>{escape(part[1:-1])}</em>")
        elif part.startswith("[") and "](" in part and part.endswith(")"):
            label, href = part[1:-1].split("](", 1)
            # [^n](url) is a numbered citation. Plain [label](url) links are unchanged.
            if re.fullmatch(r"\^\d+", label):
                n = label[1:]
                out.append(
                    f'<a class="cite" href="{escape(href, quote=True)}" rel="noopener" target="_blank">[{escape(n)}]</a>'
                )
            else:
                out.append(f'<a href="{escape(href, quote=True)}">{escape(label)}</a>')
        else:
            out.append(escape(part))
    return "".join(out)


def picture(
    post: dict,
    file: str,
    alt: str,
    *,
    webp: str | None = None,
    width: int | None = None,
    height: int | None = None,
    lazy: bool = True,
    class_name: str = "",
) -> str:
    attrs = []
    if class_name:
        attrs.append(f'class="{escape(class_name, quote=True)}"')
    attrs.append(f'src="{escape(asset_url(post, file), quote=True)}"')
    attrs.append(f'alt="{escape(alt, quote=True)}"')
    if width:
        attrs.append(f'width="{width}"')
    if height:
        attrs.append(f'height="{height}"')
    if lazy:
        attrs.append('loading="lazy"')
    else:
        attrs.append('fetchpriority="high"')
    attrs.append('decoding="async"')
    img = "<img " + " ".join(attrs) + ">"
    if webp:
        return (
            "<picture>\n"
            f'  <source type="image/webp" srcset="{escape(asset_url(post, webp), quote=True)}">\n'
            f"  {img}\n"
            "</picture>"
        )
    return img


def head(
    *,
    title: str,
    description: str,
    canonical: str,
    og_type: str,
    og_image: str,
    og_title: str | None = None,
    json_ld: dict | list | None = None,
    extra: str = "",
) -> str:
    styles = load_shared_styles()
    blog_css = BLOG_CSS.read_text()
    og_title = og_title or title
    desc = escape(description, quote=True)
    ttl = escape(title, quote=True)
    ogt = escape(og_title, quote=True)
    ld = ""
    if json_ld is not None:
        payload = json.dumps(json_ld, ensure_ascii=False, indent=2).replace("</", "<\\/")
        ld = f'<script type="application/ld+json">\n{payload}\n</script>\n'
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta name="google-site-verification" content="wBQ6mK4m2lVRWd260HqyhWk76VbdFT-d5YHsJIsLhas" />
{PF_HEAD_SCRIPT}
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<!-- BuMa visitor tracking -->
<script async src="https://buma-go-scale.base44.app/api/apps/6a6781973340553d5e608662/functions/tracker"></script>
<title>{ttl}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{escape(canonical, quote=True)}">
<meta name="robots" content="index, follow, max-image-preview:large">
<link rel="icon" type="image/svg+xml" href="/favicon.svg">
<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
<link rel="alternate" type="application/rss+xml" title="BuMa Technology Blog" href="{SITE}/blog/rss.xml">
<meta property="og:type" content="{escape(og_type, quote=True)}">
<meta property="og:site_name" content="BuMa Technology">
<meta property="og:url" content="{escape(canonical, quote=True)}">
<meta property="og:title" content="{ogt}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{escape(og_image, quote=True)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{ogt}">
<meta name="twitter:description" content="{desc}">
<meta name="twitter:image" content="{escape(og_image, quote=True)}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<script src="/consent.js"></script>
<meta name="theme-color" content="#fafafa">
{styles}
<style id="blog-template">
{blog_css}
</style>
{ld}{extra}</head>
"""


def banner(sample: bool) -> str:
    if not sample:
        return ""
    return (
        '<div class="blog-banner" role="note">'
        "Sample post for layout review — copy will be revised. Not published."
        "</div>"
    )


def byline(post: dict) -> str:
    author = post.get("author") or {}
    name = escape(author.get("name") or "BuMa Technology")
    role = escape(author.get("role") or author.get("audience") or "")
    line = author.get("line") or ""
    url = author.get("url") or "/about/"
    person = (author.get("person") or "").strip()
    photo = (author.get("photo") or "").strip()
    if person:
        name_html = f'<div class="blog-byline-name">{escape(person)}</div>'
        org = escape(author.get("name") or "")
        extra = escape(author.get("role") or "")
        role_bits = [b for b in (extra, org) if b]
        role_line = f'<div class="blog-byline-role">{" · ".join(role_bits)}</div>' if role_bits else ""
    elif line:
        name_html = f'<div class="blog-byline-name"><a href="{escape(url, quote=True)}">{escape(line)}</a></div>'
        role_line = f'<div class="blog-byline-role">{role}</div>' if role and role not in line else ""
    else:
        name_html = f'<div class="blog-byline-name"><a href="{escape(url, quote=True)}">{name}</a></div>'
        role_line = f'<div class="blog-byline-role">{role}</div>' if role else ""
    if photo:
        alt = escape(author.get("photoAlt") or person or name, quote=True)
        mark = (
            f'<img class="blog-byline-photo" src="{escape(asset_url(post, photo), quote=True)}" '
            f'alt="{alt}" width="48" height="48" loading="lazy" decoding="async">'
        )
    else:
        mark = '<div class="blog-byline-mark" aria-hidden="true">B</div>'
    date_s = format_date(post.get("datePublished") or "")
    reading = post.get("readingTime") or ""
    audience = post.get("audience") or ""
    meta_parts = [p for p in (date_s, reading, audience) if p]
    # If the author line already carries audience, don't repeat it in role and meta.
    if audience and role_line and audience in role_line:
        meta_parts = [p for p in (date_s, reading) if p]
    meta = escape(" · ".join(meta_parts))
    return f"""\
<div class="blog-byline">
  {mark}
  <div class="blog-byline-text">
    {name_html}
    {role_line}
    <div class="blog-byline-meta">{meta}</div>
  </div>
</div>
"""


def render_summary(post: dict) -> str:
    summary = post.get("summary") or {}
    text = summary.get("text") or ""
    if not text:
        return ""
    label = escape(summary.get("label") or "The short answer")
    return (
        '<div class="blog-summary">\n'
        f'  <p class="blog-summary-label">{label}</p>\n'
        f"  <p>{rich(text)}</p>\n"
        "</div>\n"
    )


def toc_items(post: dict) -> list[tuple[str, str]]:
    items = []
    for section in post.get("sections") or []:
        items.append((section["id"], section["heading"]))
    faq = post.get("faq") or {}
    if faq.get("items"):
        items.append((faq.get("id") or "faq", faq.get("heading") or "FAQ"))
    if post.get("sources"):
        items.append(("sources", "Sources"))
    if post.get("related"):
        items.append(("related-reading", "Related reading"))
    return items


def render_toc(post: dict) -> str:
    items = toc_items(post)
    if not items:
        return ""
    lis = "\n".join(
        f'    <li><a href="#{escape(i, quote=True)}">{escape(h)}</a></li>' for i, h in items
    )
    return f"""\
<nav class="blog-toc" aria-label="Table of contents">
  <h2>In this article</h2>
  <ol>
{lis}
  </ol>
</nav>
"""


def render_named_diagram(post: dict, key: str) -> str:
    diagrams = post.get("diagrams") or {}
    diagram = diagrams.get(key) if isinstance(diagrams, dict) else None
    if not diagram and post.get("diagram") and key in ("flow", "default"):
        diagram = post.get("diagram")
    if not diagram:
        return ""
    src = diagram.get("svg") or diagram.get("file")
    if not src:
        return ""
    caption = diagram.get("caption") or ""
    cap = f"<figcaption>{escape(caption)}</figcaption>" if caption else ""
    if diagram.get("inline") and str(src).endswith(".svg"):
        svg_path = BLOG_DIR / post["slug"] / src
        if not svg_path.is_file():
            content_svg = CONTENT_DIR / post["slug"] / src
            svg_path = content_svg if content_svg.is_file() else svg_path
        if not svg_path.is_file():
            fail(f"inline diagram missing for {post['slug']}: {src}")
        svg = svg_path.read_text().strip()
        svg = re.sub(r"<svg\b", '<svg class="blog-diagram"', svg, count=1)
        return f'<figure class="blog-figure">\n  {svg}\n  {cap}\n</figure>\n'
    img = picture(
        post,
        src,
        diagram.get("alt") or "",
        webp=diagram.get("webp"),
        width=diagram.get("width") or 1000,
        height=diagram.get("height") or 300,
        lazy=True,
        class_name="blog-diagram",
    )
    return f'<figure class="blog-figure">\n  {img}\n  {cap}\n</figure>\n'


def render_fix(text: str) -> str:
    if not text:
        return ""
    return (
        '<div class="blog-fix">\n'
        '  <span class="blog-fix-label">How we fix it</span>\n'
        f"  <p>{rich(text)}</p>\n"
        "</div>\n"
    )


def render_paragraphs(items: list[str] | None) -> str:
    return "\n".join(f"<p>{rich(p)}</p>" for p in items or [])


def cell_html(value: object) -> str:
    text = str(value)
    # Only citation markers produce markup. Other cells stay escaped.
    if "[^" in text and "](" in text:
        return rich(text)
    return escape(text)


def render_table(section: dict) -> str:
    headers = section.get("headers") or ["Failure mode", "What happens"]
    rows = section.get("rows") or []
    wide = " blog-table-wide" if len(headers) > 2 else ""
    head_cells = "".join(f'<th scope="col">{escape(h)}</th>' for h in headers)
    body_rows = []
    for row in rows:
        cells = row.get("cells")
        if not cells:
            cells = [row.get("mode") or "", row.get("what") or ""]
        body_rows.append("<tr>" + "".join(f"<td>{cell_html(c)}</td>" for c in cells) + "</tr>")
    return (
        '<div class="blog-table-wrap">\n'
        f'<table class="blog-table{wide}">\n'
        f"<thead><tr>{head_cells}</tr></thead>\n"
        "<tbody>\n"
        + "\n".join(body_rows)
        + "\n</tbody>\n</table>\n</div>\n"
    )


def render_subsection(sub: dict, post: dict | None = None) -> str:
    sid = escape(sub.get("id") or "", quote=True)
    heading = escape(sub.get("heading") or "")
    hid = f' id="{sid}"' if sid else ""
    parts = [f"<h3{hid}>{heading}</h3>" if heading else ""]
    parts.append(render_paragraphs(sub.get("paragraphs")))
    if sub.get("fix"):
        parts.append(render_fix(sub["fix"]))
    parts.append(render_paragraphs(sub.get("paragraphsAfter")))
    if post is not None and sub.get("diagram"):
        parts.append(render_named_diagram(post, sub["diagram"]))
    return "\n".join(p for p in parts if p)


def render_sections(post: dict) -> str:
    out: list[str] = []
    for section in post.get("sections") or []:
        sid = escape(section["id"], quote=True)
        heading = escape(section["heading"])
        typ = section.get("type") or "prose"
        placement = section.get("diagramPlacement") or "after-body"
        out.append(f'<h2 id="{sid}">{heading}</h2>')
        if section.get("diagram") and placement == "after-heading":
            out.append(render_named_diagram(post, section["diagram"]))
        if section.get("intro"):
            out.append(f'<p>{rich(section["intro"])}</p>')
        if typ == "failure-table":
            out.append(render_table(section))
        elif typ == "checklist":
            items = "\n".join(f"<li>{rich(item)}</li>" for item in section.get("items") or [])
            out.append(f'<div class="blog-checklist">\n<ul>\n{items}\n</ul>\n</div>')
        else:
            out.append(render_paragraphs(section.get("paragraphs")))
            if section.get("list"):
                items = "\n".join(f"<li>{rich(item)}</li>" for item in section.get("items") or [])
                out.append(f'<ul class="blog-list">\n{items}\n</ul>')
            if section.get("diagram") and placement == "after-paragraphs":
                out.append(render_named_diagram(post, section["diagram"]))
            for sub in section.get("subsections") or []:
                out.append(render_subsection(sub, post))
        if section.get("diagram") and placement not in ("after-heading", "after-paragraphs", "after-table"):
            out.append(render_named_diagram(post, section["diagram"]))
        # A prose section can carry a table after its body. Failure tables
        # already rendered above, so this does not change posts that use type.
        if typ not in ("failure-table", "checklist") and section.get("headers") and section.get("rows"):
            out.append(render_table(section))
        if section.get("paragraphsAfter"):
            out.append(render_paragraphs(section["paragraphsAfter"]))
        if section.get("diagram") and placement == "after-table":
            out.append(render_named_diagram(post, section["diagram"]))
        if section.get("closing"):
            out.append(f'<div class="blog-callout"><p>{rich(section["closing"])}</p></div>')
    return "\n".join(p for p in out if p)


def render_faq(post: dict) -> str:
    faq = post.get("faq") or {}
    items = faq.get("items") or []
    if not items:
        return ""
    sid = escape(faq.get("id") or "faq", quote=True)
    heading = escape(faq.get("heading") or "FAQ")
    intro = f'<p>{rich(faq["intro"])}</p>' if faq.get("intro") else ""
    parts = []
    for i, item in enumerate(items, 1):
        q = escape(item.get("q") or "")
        a = rich(item.get("a") or "")
        open_attr = " open" if i == 1 else ""
        parts.append(
            f'<details class="blog-faq-item"{open_attr}>\n'
            f"  <summary>{q}</summary>\n"
            f"  <p>{a}</p>\n"
            f"</details>"
        )
    closing = ""
    if faq.get("closing"):
        closing = f'\n<p class="blog-faq-closing">{rich(faq["closing"])}</p>'
    return (
        f'<section class="blog-faq" id="{sid}" aria-labelledby="{sid}-h">\n'
        f'<h2 id="{sid}-h">{heading}</h2>\n'
        f"{intro}\n" + "\n".join(parts) + closing + "\n</section>"
    )


def render_sources(post: dict) -> str:
    sources = post.get("sources") or []
    if not sources:
        return ""
    note = post.get("sourcesNote") or ""
    note_html = f'<p class="srcnote">{escape(note)}</p>\n' if note else ""
    items = []
    for item in sources:
        title = escape(item.get("title") or "")
        href = escape(item.get("url") or "", quote=True)
        items.append(f'<li><a href="{href}" rel="noopener" target="_blank">{title}</a></li>')
    return (
        '<h2 id="sources">Sources</h2>\n'
        f"{note_html}"
        '<ol class="sources">\n'
        + "\n".join(items)
        + "\n</ol>"
    )


def render_related(post: dict) -> str:
    related = post.get("related") or []
    if not related:
        return ""
    cards = []
    for item in related:
        href = escape(item.get("href") or "#", quote=True)
        title = escape(item.get("title") or "")
        blurb = escape(item.get("blurb") or "")
        cards.append(
            f'<a class="blog-related-card" href="{href}">\n'
            f"  <h3>{title}</h3>\n"
            f"  <p>{blurb}</p>\n"
            f"</a>"
        )
    return (
        '<section class="blog-related" id="related-reading" aria-labelledby="related-reading-h">\n'
        '<h2 id="related-reading-h">Related reading</h2>\n'
        '<div class="blog-related-grid">\n'
        + "\n".join(cards)
        + "\n</div>\n</section>"
    )


def render_cta(post: dict) -> str:
    cta = post.get("cta") or {}
    if not cta:
        return ""
    heading = escape(cta.get("heading") or "")
    body = rich(cta.get("body") or "")
    button = escape(cta.get("button") or "Book a 30-minute call")
    href = escape(cta.get("href") or "/contact", quote=True)
    return f"""\
<section class="blog-cta" aria-labelledby="blog-cta-h">
  <h2 id="blog-cta-h">{heading}</h2>
  <p>{body}</p>
  <a href="{href}" class="btn btn-primary btn-big" data-leadform>{button} <span class="arrow">→</span></a>
</section>
"""


def article_schema(post: dict) -> dict:
    author = post.get("author") or {}
    author_name = author.get("name") or "Buma Technology"
    faq_entities = [
        {
            "@type": "Question",
            "name": item.get("q"),
            "acceptedAnswer": {"@type": "Answer", "text": item.get("a")},
        }
        for item in (post.get("faq") or {}).get("items") or []
        if item.get("q") and item.get("a")
    ]
    og_name = post.get("ogImage") or (post.get("hero") or {}).get("file") or "header.png"
    image = f"{SITE}{asset_url(post, og_name)}"
    canonical = canonical_url(post)
    headline = post.get("title") or post.get("h1")
    graph: list[dict] = [
        {
            "@type": "Article",
            "headline": headline,
            "description": post.get("description") or "",
            "image": [image],
            "datePublished": post.get("datePublished"),
            "dateModified": post.get("dateModified") or post.get("datePublished"),
            "url": canonical,
            "mainEntityOfPage": {"@type": "WebPage", "@id": canonical},
            "author": {
                "@type": "Organization",
                "name": author_name,
                "url": author.get("url") or f"{SITE}/about/",
            },
            "publisher": {
                "@type": "Organization",
                "name": "BuMa Technology",
                "url": f"{SITE}/",
                "logo": {
                    "@type": "ImageObject",
                    "url": f"{SITE}/logo-indigo.png",
                },
            },
            "articleSection": post.get("kicker") or "Blog",
            "isAccessibleForFree": True,
        },
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE}/"},
                {"@type": "ListItem", "position": 2, "name": "Blog", "item": f"{SITE}/blog/"},
                {"@type": "ListItem", "position": 3, "name": post.get("h1") or headline, "item": canonical},
            ],
        },
    ]
    if post.get("about"):
        graph[0]["about"] = post["about"]
    if post.get("citation"):
        graph[0]["citation"] = post["citation"]
    if faq_entities:
        graph.append({"@type": "FAQPage", "mainEntity": faq_entities})
    return {"@context": "https://schema.org", "@graph": graph}


def render_post(post: dict) -> str:
    hero = post.get("hero") or {}
    hero_file = hero.get("file")
    hero_html = ""
    if hero_file:
        hero_html = picture(
            post,
            hero_file,
            hero.get("alt") or post.get("h1") or post["title"],
            webp=hero.get("webp"),
            width=1200,
            height=630,
            lazy=False,
            class_name="blog-hero-img",
        )
    intro = render_paragraphs(post.get("intro"))
    sources_html = render_sources(post)
    sources_after = (
        f'\n    <div class="blog-prose blog-sources">\n      {sources_html}\n    </div>'
        if sources_html
        else ""
    )
    canonical = canonical_url(post)
    og_file = post.get("ogImage") or hero_file or "header.png"
    og = f"{SITE}{asset_url(post, og_file)}"
    visible_title = post.get("h1") or post["title"]
    crumbs = f"""\
<nav class="blog-crumbs" aria-label="Breadcrumb">
  <a href="/">Home</a><span class="sep" aria-hidden="true">/</span>
  <a href="/blog/">Blog</a><span class="sep" aria-hidden="true">/</span>
  <span aria-current="page">{escape(visible_title)}</span>
</nav>
"""
    doc_title = post["title"]  # GTM title verbatim
    body = f"""{head(
        title=doc_title,
        description=post.get("description") or post["title"],
        canonical=canonical,
        og_type="article",
        og_image=og,
        og_title=post["title"],
        json_ld=article_schema(post),
    )}
<body class="loaded">
<a class="skip-link" href="#main">Skip to main content</a>
{nav_html(active_blog=True)}
<main id="main" class="blog-main">
  {banner(bool(post.get("sample")))}
  <article class="blog-wrap">
    {crumbs}
    {hero_html}
    <div class="blog-kicker">{escape(post.get("kicker") or "Blog")}</div>
    <h1 class="blog-title">{escape(visible_title)}</h1>
    {byline(post)}
    {render_summary(post)}
    {render_toc(post)}
    <div class="blog-prose">
      {intro}
      {render_sections(post)}
    </div>
    {render_faq(post)}
    {render_related(post)}
    {render_cta(post)}{sources_after}
  </article>
</main>
{FOOTER}
{STICKY}
{SCRIPTS}
</body>
</html>
"""
    return body


def index_schema(posts: list[dict]) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "Blog",
        "name": "BuMa Technology Blog",
        "url": f"{SITE}/blog/",
        "description": "Broken-flow notes on ecommerce and order-to-cash integrations for NetSuite and Celigo.",
        "publisher": {"@type": "Organization", "name": "BuMa Technology", "url": f"{SITE}/"},
        "blogPost": [
            {
                "@type": "BlogPosting",
                "headline": p["title"],
                "url": post_url(p),
                "datePublished": p.get("datePublished"),
            }
            for p in posts
        ],
    }


def render_index(posts: list[dict]) -> str:
    cards = []
    for post in posts:
        href = post_href(post)
        img = ""
        hero = post.get("hero") or {}
        if hero.get("file"):
            img = picture(
                post,
                hero["file"],
                hero.get("alt") or post.get("h1") or post["title"],
                webp=hero.get("webp"),
                width=1200,
                height=630,
                lazy=True,
                class_name="blog-card-img",
            )
        meta = " · ".join(
            p
            for p in [
                format_date(post.get("datePublished") or ""),
                post.get("readingTime") or "",
                "Sample" if post.get("sample") else "",
            ]
            if p
        )
        cards.append(
            f'<a class="blog-card" href="{escape(href, quote=True)}">\n'
            f"  {img}\n"
            f"  <div>\n"
            f'    <div class="blog-card-kicker">{escape(post.get("kicker") or "Blog")}</div>\n'
            f"    <h2>{escape(post.get('h1') or post['title'])}</h2>\n"
            f"    <p>{escape(post.get('description') or '')}</p>\n"
            f'    <div class="blog-card-meta">{escape(meta)}</div>\n'
            f"  </div>\n"
            f"</a>"
        )
    sample = any(p.get("sample") for p in posts)
    listing = "\n".join(cards) if cards else '<p class="blog-empty">No posts yet.</p>'
    return f"""{head(
        title="Blog | BuMa Technology",
        description="Broken-flow notes on ecommerce and order-to-cash integrations for NetSuite and Celigo.",
        canonical=f"{SITE}/blog/",
        og_type="website",
        og_image=f"{SITE}/og-image.png",
        json_ld=index_schema(posts),
    )}
<body class="loaded">
<a class="skip-link" href="#main">Skip to main content</a>
{nav_html(active_blog=True)}
<main id="main" class="blog-main blog-index">
  {banner(sample)}
  <div class="blog-wrap">
    <header class="blog-index-head">
      <div class="blog-kicker">Blog</div>
      <h1 class="blog-title">Field notes on broken flows</h1>
      <p class="lede">Practical write-ups of the handoffs that stall ecommerce and order-to-cash — and how to fix them.</p>
    </header>
    {listing}
  </div>
</main>
{FOOTER}
{STICKY}
{SCRIPTS}
</body>
</html>
"""


def render_rss(posts: list[dict]) -> str:
    items = []
    for post in posts:
        pub = post.get("datePublished") or TODAY.isoformat()
        try:
            rfc = datetime.strptime(pub, "%Y-%m-%d").strftime("%a, %d %b %Y 00:00:00 -0500")
        except ValueError:
            rfc = pub
        items.append(
            "    <item>\n"
            f"      <title>{escape(post['title'])}</title>\n"
            f"      <link>{escape(post_url(post), quote=True)}</link>\n"
            f"      <guid>{escape(post_url(post), quote=True)}</guid>\n"
            f"      <pubDate>{rfc}</pubDate>\n"
            f"      <description>{escape(post.get('description') or '')}</description>\n"
            "    </item>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0">\n'
        "  <channel>\n"
        "    <title>BuMa Technology Blog</title>\n"
        f"    <link>{SITE}/blog/</link>\n"
        "    <description>Broken-flow notes on ecommerce and order-to-cash integrations.</description>\n"
        "    <language>en-us</language>\n"
        + "\n".join(items)
        + "\n  </channel>\n</rss>\n"
    )


def update_sitemap(posts: list[dict]) -> None:
    xml = SITEMAP.read_text()
    xml = re.sub(
        r"\s*<url>\s*<loc>https://bumatechnology.com/blog/[^<]*</loc>[\s\S]*?</url>",
        "",
        xml,
    )
    entries = [
        "  <url>\n"
        f"    <loc>{SITE}/blog/</loc>\n"
        f"    <lastmod>{TODAY.isoformat()}</lastmod>\n"
        "    <changefreq>weekly</changefreq>\n"
        "    <priority>0.7</priority>\n"
        "  </url>"
    ]
    for post in posts:
        lastmod = post.get("dateModified") or post.get("datePublished") or TODAY.isoformat()
        entries.append(
            "  <url>\n"
            f"    <loc>{canonical_url(post)}</loc>\n"
            f"    <lastmod>{escape(lastmod)}</lastmod>\n"
            "    <changefreq>monthly</changefreq>\n"
            "    <priority>0.6</priority>\n"
            "  </url>"
        )
    if "</urlset>" not in xml:
        fail("sitemap.xml missing </urlset>")
    xml = xml.replace("</urlset>", "\n".join(entries) + "\n</urlset>\n")
    xml = re.sub(r"\n{3,}", "\n\n", xml)
    SITEMAP.write_text(xml)


def copy_post_assets(post: dict) -> None:
    dest = BLOG_DIR / post["slug"]
    dest.mkdir(parents=True, exist_ok=True)
    src_dir = Path(post.get("assetSource") or "")
    if src_dir and not src_dir.is_absolute():
        src_dir = ROOT / src_dir
    if (not src_dir or not src_dir.is_dir()) and (CONTENT_DIR / post["slug"]).is_dir():
        src_dir = CONTENT_DIR / post["slug"]
    files: list[str] = []
    hero = post.get("hero") or {}
    if hero.get("file"):
        files.append(hero["file"])
    if hero.get("webp"):
        files.append(hero["webp"])
    if post.get("ogImage"):
        files.append(post["ogImage"])
    diagrams = post.get("diagrams") or {}
    if isinstance(diagrams, dict):
        for diagram in diagrams.values():
            if not isinstance(diagram, dict):
                continue
            for key in ("svg", "file", "png", "webp"):
                if diagram.get(key):
                    files.append(diagram[key])
    elif post.get("diagram"):
        diagram = post["diagram"]
        for key in ("svg", "file", "png", "webp"):
            if diagram.get(key):
                files.append(diagram[key])
    author_photo = (post.get("author") or {}).get("photo")
    if author_photo:
        files.append(author_photo)
    missing = []
    for name in dict.fromkeys(files):
        target = dest / name
        if src_dir and (src_dir / name).is_file():
            shutil.copy2(src_dir / name, target)
        elif not target.is_file():
            missing.append(name)
    if missing:
        fail(
            f"assets missing for {post['slug']}: {', '.join(missing)}. "
            f"Put them in {dest} or tools/blog/content/{post['slug']}/"
        )


def main() -> None:
    verify_chrome()
    posts = load_posts()
    BLOG_DIR.mkdir(parents=True, exist_ok=True)
    for post in posts:
        copy_post_assets(post)
        html = render_post(post)
        out = BLOG_DIR / post["slug"] / "index.html"
        out.write_text(html)
        print(f"wrote {out.relative_to(ROOT)}")
    index = BLOG_DIR / "index.html"
    index.write_text(render_index(posts))
    print(f"wrote {index.relative_to(ROOT)}")
    rss = BLOG_DIR / "rss.xml"
    rss.write_text(render_rss(posts))
    print(f"wrote {rss.relative_to(ROOT)}")
    update_sitemap(posts)
    print(f"updated {SITEMAP.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
