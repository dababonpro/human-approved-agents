# Crawl and index rules

Read this when the task touches robots.txt, sitemaps, canonical or noindex
decisions, hreflang, pagination, or a Search Console coverage report.

## robots.txt

Shape that works:

```text
# Blocked outright: training crawlers. Each gets its own group because a
# crawler obeys only the most specific group naming it.
User-agent: CCBot
Disallow: /

User-agent: Bytespider
Disallow: /

# Everyone else, including Googlebot, Bingbot and the citation agents.
# Do NOT give those a group of their own: an Allow-all group makes them
# skip every rule below.
User-agent: *
Content-Signal: search=yes, ai-input=yes, ai-train=no
Allow: /

# Private routes
Disallow: /account/
Disallow: /admin/
Disallow: /profile$
Disallow: /profile?

# Workflow routes, anchored so "/news/new-..." content stays crawlable
Disallow: /news/new$
Disallow: /news/new?

# Faceted navigation: block query strings, allow plain pagination.
# The longer Allow wins over the shorter Disallow.
Allow: /news?page=
Disallow: /news?
Disallow: /news/?

Sitemap: https://example.com/sitemap.xml
```

Checks after every edit:

1. Parse the live sitemap and test each URL against the file. Expect zero
   blocked. One prefix rule removed 25 content URLs on the site these rules
   come from.
2. Confirm the workflow and private URLs are still blocked, including the
   query-string forms.
3. Confirm `/listing?page=2` is allowed and `/listing?sort=x` is not.

Known traps:

- `Disallow: /profile` without `$` also blocks `/profile/...` as intended,
  but `/profile?tab=...` links from the app still reached the index on one
  site: add both the `$` and `?` forms for account pages that take queries.
- Cloudflare email obfuscation rewrites addresses into
  `/cdn-cgi/l/email-protection#...`; crawlers drop the fragment and 404.
  Disallow `/cdn-cgi/`.

## Sitemap

- Source the URL list at request time from the data API; paginate each
  endpoint until exhausted. Rewrite any `next` links onto the public API host
  so localhost never leaks into production.
- Cache the list with a 30 to 60 minute max age and stale-while-revalidate.
  A fresh pod's first request still builds inline; everything after that is
  served from the last good list while a rebuild runs in the background.
- Treat the primary content types (catalogue items, makers, news, articles,
  videos) as required: if any fails after retries, raise and keep the previous cached
  list. Secondary types (jobs, industries) may fall back to empty.
- Retry 429, 5xx and network errors with 1s then 3s.
- `lastmod` per URL from the record's updated or published date. For derived
  pages (compare A vs B, alternatives, listings) use the newest date among the
  records they show. If the API rows the sitemap reads carry no dates, add the
  fields to the API before trusting the sitemap's lastmod at all.
- Advertise the sitemap from robots.txt, `<link rel="sitemap">` in the head,
  and the footer. Serve `sitemap_index.xml` pointing at `sitemap.xml`.
- Do not add the sitemap to a prerender list and do not build it in a config
  hook: both freeze it at build time.
- Only include records whose publication status is published. Fail closed:
  a row without the status field is excluded.

Verification: fetch the sitemap, count URLs, count URLs whose lastmod is
today, and spot-check 20 URLs across content types and locales for 200.

## Canonical, robots meta, hreflang

One plugin or middleware should own all three so they never disagree.

| Page kind | canonical | robots meta | hreflang |
| --- | --- | --- | --- |
| Public detail or hub | self | index | full reciprocal set |
| Plain paginated listing `?page=N` | self (with page) | index | full reciprocal set |
| Listing with any filter, sort or search key | none | `noindex, follow` | none |
| Compose, edit, auth, account | none | `noindex, follow` | none |
| Translated detail page, text translated | self (localized) | index | full set incl. English |
| Translated detail page, text not translated | none | `noindex, follow` | none |

Rules behind the table:

- Hreflang is reciprocal or it is ignored. If the English page lists only
  itself while the German twin lists both, Search Console cannot pair them.
- "No self-referencing hreflang" comes from noindex pages that still emit
  alternates pointing at a canonical listing. Noindex pages emit none.
- Hub pages that exist in every locale advertise every locale. Detail pages
  advertise exactly the locales their main text is translated into, driven by
  a `translated_locales` field from the API, not by whichever language the
  renderer resolved.
- Localize the `<title>` with a per-locale template and fall back to English
  when the template is incomplete. A localized description with an English
  title is a visible inconsistency in the SERP.
- The canonical for a paginated listing keeps the page number; the canonical
  for a filtered listing would strip the filter, which is why filtered views
  are noindex instead.

## Pagination

- Six listings typically matter: the main catalogue, makers, news, videos,
  articles, guides. Each renders page N on the server from `?page=N`.
- Pagination controls render real `href`s; plain clicks can still load in
  place, modified clicks open the href.
- One page size for every device so a URL shows the same items to every
  visitor and crawler.
- Out-of-range page: 404.
- Do not write the default sort into the URL; that creates a second URL for
  page 1.
- Trim the SSR rows to the fields the cards render.

## Soft 404s and redirects

A soft 404 is a 200 with an empty or "not found" body. Search Console lists
them, and they waste crawl budget and dilute the site.

- When the API returns 404 for the record, throw a real 404.
- When a slug might exist under another content type or an older URL
  pattern, look it up there first and 301 to the match. Only when every lookup
  returns 404 does the page 404.
- When the API errors (5xx, timeout), keep the page with its in-page message.
  An outage must never turn live content into 404s.
- Respect a redirect the page already issued during SSR.
- Map old CMS URLs (for example WordPress pillar paths) to their new pages
  with 301s, with and without a trailing slash.

## Reading Search Console

- "Discovered - currently not indexed": the URL is known but was never
  crawled. Cause is almost always missing internal links or uncrawlable
  pagination. The fix is links, not resubmission.
- "Crawled - currently not indexed": fetched but judged thin or duplicate.
  Look at canonical conflicts, near-duplicate facets and empty pages.
- "Page with redirect": often app links with query strings reaching the
  index; block them in robots.txt and remove them from rendered HTML.
- "Soft 404": see above.
- "Not found (404)": check whether the URLs come from one broken link pattern
  (an obfuscated email link, an alias route) rather than many missing pages.
