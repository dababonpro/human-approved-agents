# Tracking: Semrush and Search Console

Read this when setting up or reviewing rank tracking, choosing keywords, or
checking whether a change worked.

## Baseline discipline

Every SEO change is a hypothesis. Record the dated "before" in the project's
knowledge note, ship, then compare two to four weeks later. Crawl cycles are
slow and noisy; a one-week comparison mostly measures the weather.

Baseline fields:

- Date.
- Search Console: Discovered-not-indexed, Crawled-not-indexed, soft 404,
  Page with redirect, 404, hreflang errors. Total indexed pages.
- Tracker: number of ranking keywords in the main database, position of the
  head terms, estimated traffic.
- Sitemap: total URLs, share with today's lastmod.

## Semrush position tracking

If the Semrush MCP connector is available in the session, use it for the
organic and keyword research reports instead of reading the UI; the position
tracking campaign setup itself is still done in the Semrush UI (Projects ->
site -> Position Tracking -> Settings -> Keywords).

Keyword selection:

1. Track only terms the site has a page for. A campaign full of aspirational
   keywords reports nothing useful and burns the plan's keyword limit.
2. Set A, hold and grow: terms the site already ranks for in the organic
   report (positions 20 to 90 are the ones that move). Brand terms belong
   here.
3. Set B, commercial middle funnel: the terms the money pages were built for,
   from the keyword research that justified those pages. These are the ones
   to report on.
4. Set C, low-difficulty model and maker terms that already rank 50 to 85:
   cheap wins, and the first to drop when the limit is tight. Drop a model term
   before a commercial one.
5. One campaign per market and language, device set desktop plus mobile.
   Start with the one database where rankings are measurable; add a locale
   campaign only once that locale's pages are indexable.

Maintenance:

- Monthly, compare the tracked list with Search Console queries. Any query
  with impressions and no tracked keyword is a candidate.
- Keep each campaign at or under the plan's keyword limit.
- Site Audit crawl limits default low (100 pages on some plans); raise it or
  the audit covers only the home page and a few hubs.

## Search Console

- Submit `sitemap.xml` once. If a property already uses `sitemap_index.xml`,
  that path must also answer with XML.
- Watch the coverage reports listed above. Read `crawl-and-index.md` for what
  each one usually means.
- Export the query list with impressions monthly for the keyword review.
- A sync of Search Console data into the project's own reporting lets the
  monthly review run from one place; set it up once the basics are stable.

## What to record after a change

In the project's knowledge note, one dated line per change:

```text
2026-10-06 Server-rendered pagination on six listings. Before: N
Discovered-not-indexed (2026-09-30). Recheck due 2026-10-20.
```

Fill in the recheck when it happens. A change without a recorded outcome is
not a lesson yet.
