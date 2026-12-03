# Blog template

Static GitHub Pages blog. **Copy lives in JSON, not in the generated HTML.**

## Swap or revise a post

1. Edit `tools/blog/content/<slug>.json` (title, H1, summary, intro, sections, FAQ, CTA, related landers, byline, SEO fields).
2. Replace hero, share image, or flow diagrams in `tools/blog/content/<slug>/` if needed, then rebuild WebP if the hero PNG changed.
3. From the repo root, run:

```bash
python3 tools/blog/build.py
```

4. Open a PR with the regenerated `blog/` files, `sitemap.xml`, and any sitewide nav/footer changes. Do not merge or publish without Alec’s yes.

To add a named expert later, set `author.person` and optionally `author.photo`. Leave them blank to keep the company / team byline.

Set `"sample": false` to drop the layout-review banner.

Use GTM’s `title`, `h1`, `description`, `canonical`, `summary`, FAQ answers, and in-body links as supplied. Do not substitute placeholders.

## What the template includes

- Site nav (including Blog, with `active` on blog pages), footer, 30-minute `data-leadform` CTA, consent.js, and leadform.js (unchanged)
- Required hero visual (WebP + PNG, eager), inline flow diagrams with caption (SVG, lazy-loaded), and `og:image` (`header.png`)
- Answer-first summary box, table of contents, section headings, failure-modes table, “How we fix it” / checklist / callout blocks, FAQ (`Article` + `FAQPage` + `BreadcrumbList` JSON-LD)
- Author / expert byline area, related landers, sticky and in-body CTAs
- `/blog/` index, `/blog/rss.xml`, sitemap entries

Blog is in the global header (before the contact CTA) and in the footer Company list (before Contact). Those links are edited on every existing page as well as emitted by this builder.

## Sample post

`netsuite-order-to-cash-failure-points` uses GTM’s final CNT-101 sample copy and visuals. Treat it as layout review only until Alec approves a publish.
