---
name: seo-geo-aeo
description: "Procedure and field rules for making a content site findable by search engines (SEO), AI answer engines (GEO) and LLM citation (AEO): robots.txt crawler groups, sitemaps with honest lastmod, canonical and noindex, crawlable pagination, hreflang for translated pages, soft 404s, structured data, llms.txt, IndexNow, AI crawler policy, Semrush and Search Console tracking. Use this skill whenever a task touches robots.txt, sitemap.xml, canonical URLs, hreflang or locale URLs, meta titles, 'Discovered - currently not indexed', soft 404s, Search Console reports, Semrush position tracking, schema.org or JSON-LD, llms.txt, AI crawlers such as GPTBot or ClaudeBot, IndexNow, crawl budget, programmatic or faceted pages, or how a site shows up in ChatGPT, Perplexity, Copilot or Google AI answers, even when the user does not say 'SEO'."
---

# SEO, GEO and AEO for content sites

Three disciplines, one goal: a page that exists, can be fetched, is worth
indexing, and can be understood by both a ranking algorithm and a language
model. SEO gets the page crawled and ranked. GEO (generative engine
optimization) decides which AI crawlers may read it and how the site
describes itself to them. AEO (answer engine optimization) shapes the page so
an LLM can extract and cite an answer.

Most of what goes wrong is plumbing, not copy. Work in this order, because
each layer is invisible until the one above it is fixed.

## 1. Baseline before touching anything

Record the numbers you will compare against later. Without a dated baseline
you cannot tell whether a change worked or whether an unrelated crawl cycle
moved the needle.

- Search Console: counts for "Discovered - currently not indexed", "Crawled -
  currently not indexed", soft 404, "Page with redirect", 404, and the hreflang
  errors. Note the date.
- Rank tracker (Semrush or similar): number of ranking keywords and the
  position of the two or three head terms.
- The live sitemap: total URLs, and how many carry today's date as `lastmod`.

Read `references/tracking.md` for the tracker setup and the review cadence.

## 2. Can crawlers reach the pages?

Check in this order. Each item caused a real problem on the site these rules come from.

**robots.txt**

- A crawler obeys only the most specific group that names it and ignores every
  other group ([RFC 9309, section 2.2.1](https://www.rfc-editor.org/rfc/rfc9309.html), and
  [Google documents the same](https://developers.google.com/search/docs/crawling-indexing/robots/robots_txt)). A dedicated
  `User-agent: Googlebot` group with `Allow: /` therefore makes Googlebot skip
  every private-route and faceted-URL rule in the `*` group. Keep search and
  citation crawlers in `*` and give groups only to crawlers you block outright.
- `Disallow:` rules are prefix matches. `Disallow: /news/new` also blocks
  `/news/new-york-...`. Anchor workflow routes with `$` and add a `?` twin for
  the query-string form.
- Block faceted, sort and search query strings on listings, but allow the
  plain page form (`Allow: /news?page=`). The longer rule wins, so pagination
  stays reachable while filters stay out.
- After any edit, test the live sitemap against the new file and confirm zero
  sitemap URLs are blocked. A one-line rule can silently remove dozens of
  content pages.
- Disallow `/cdn-cgi/` when Cloudflare email obfuscation is on: crawlers drop
  the fragment from those links and get 404s.

**Sitemap**

- Generate it at request time from the data source, never at build time. A
  build-time sitemap freezes until the next deploy, and an API outage during a
  build ships a near-empty sitemap without anyone noticing.
- Cache it with stale-while-revalidate so a slow rebuild never hits the edge
  timeout. If any required source fails, throw and keep the last good list;
  never cache a partial list.
- Retry 429 and 5xx from the data API with short backoff.
- `lastmod` must come from the content's own updated date. If every URL
  carries the build time, the field is always "now" and the engine learns to
  ignore it site-wide.
- Serve `sitemap_index.xml` as well; some tools and Search Console properties
  request that path, and a catch-all HTML response reads as "couldn't fetch".
- Fetch a sample of sitemap URLs, especially translated and aliased ones, and
  confirm they return 200. Routes generated from aliases are the usual source
  of sitemap entries that 404.

**Pagination and internal links**

- "Discovered - currently not indexed" almost always means the page was found
  in the sitemap but is reachable from nowhere else. Fix it with
  server-rendered links, not by resubmitting the sitemap.
- Listing pagination must be real `<a href>` links rendered on the server.
  Button-only pagination means nothing past page 1 is ever crawled.
- A plain `?page=N` on a listing is a real page: indexable, self-canonical,
  same page size on every device so the URL always shows the same items.
  Out-of-range pages return 404. Any other query key keeps the URL noindex.
- Programmatic pages (compare, alternatives, price, for-sale, hubs) need links
  from the detail pages and the footer. A page that exists only in the
  sitemap stays undiscovered.
- Trim the server-rendered payload to what the cards show. Full bodies in a
  listing's SSR data make every page slow and the crawl budget worse.

Read `references/crawl-and-index.md` for the canonical, noindex, hreflang and
soft-404 rules that go with this layer.

## 3. Is each page worth indexing, and only once?

- Public pages: self-canonical plus hreflang. Noindex pages (compose, auth,
  filters): `noindex, follow`, no canonical to another URL, and no hreflang.
  Alternates pointing at a different URL are what Search Console reports as
  "no self-referencing hreflang".
- Translated pages are indexable only in locales where the main text is
  really translated. Every indexable twin, English included, lists the full
  set in reciprocal hreflang, and the sitemap carries matching `xhtml:link`
  alternates. Translate the `<title>` too, not only the description.
- Soft 404s: a page that renders an empty shell at 200 when the record is gone.
  Return a real 404 when the API says 404. When the slug may live under another
  content type or an old URL pattern, look it up there and 301. When the API
  errors, keep the page and its message: an outage must never 404 live content.
- Titles: unique, branded, under about 70 characters, one brand suffix.
  Strip any second suffix the CMS or locale template adds. Meta descriptions
  must never fall back to the global one.
- Title-casing a slug produces "Crm Pricing" and "Seo Checklist". Keep an
  acronym list for the domain and upper-case those words.

## 4. Answer engines and AI crawlers

- Decide the crawler policy explicitly and write the decision date into
  robots.txt. Search and citation agents (OAI-SearchBot, PerplexityBot,
  Claude-SearchBot, ChatGPT-User, Claude-User, Applebot) are the traffic you
  want. Training crawlers (CCBot, Bytespider, Diffbot, and the rest) are a
  separate choice.
- Training and search use different crawler names at the main vendors, and each
  is controlled on its own. [OpenAI](https://developers.openai.com/api/docs/bots) documents GPTBot for training and
  OAI-SearchBot for search, and says sites opted out of OAI-SearchBot "will not
  be shown in ChatGPT search answers, though can still appear as navigational
  links". [Anthropic](https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler) lists ClaudeBot for training and Claude-SearchBot
  for search. [Perplexity](https://docs.perplexity.ai/guides/bots) says PerplexityBot surfaces sites in its
  search results and is not used for foundation models. So blocking GPTBot or
  ClaudeBot by name does not block those vendors' search crawlers, and a
  blanket "block AI" list that names the search crawlers does.
- Google-Extended is a control token, not a crawler. Google says it
  [limits training and grounding](https://developers.google.com/search/docs/fundamentals/gen-ai-controls) for some of its generative products
  and does not affect Google Search, so blocking it can cost grounding as well
  as training.
- User-triggered fetchers are a third kind. OpenAI says robots.txt rules "may
  not apply" to ChatGPT-User, and Perplexity says Perplexity-User "generally
  ignores robots.txt rules". robots.txt does not control those.
- Add a `Content-Signal:` line (search, ai-input, ai-train) in the `*` group
  so the policy is machine-readable.
- `llms.txt` at the site root: what the site is, how big, the URL patterns per
  content type, the canonical language, and how an agent should get structured
  data instead of scraping. Date it and refresh the counts when they change.
- IndexNow tells Bing and the other participating engines about a changed URL
  at once. Assistants that draw on those indexes can see the change sooner; this
  skill has not measured that. Google does not take part.
  Run a daily job that reads the sitemap's `lastmod` and submits URLs changed
  in the last two days; serve the key at `/<key>.txt`.
- Structured data: `ItemList` on listings built from the same server-rendered
  rows the cards show (no extra request, no payload growth, noindex facets get
  none). `FAQPage` from question-and-answer pairs in the content, only where
  the heading ends in `?`. `Product` with `Offer` on catalogue items,
  `Organization` on maker pages, `BreadcrumbList` on nested pages,
  `NewsArticle` or `TechArticle` on editorial pages.
- Agent-facing discovery files under `/.well-known/` (an MCP server card, an
  agent skills index, an AI catalog) and a human "connect your agent" page.

Read `references/answer-engines.md` for the llms.txt outline, the crawler list
and the IndexNow job shape.

## 5. Verify, then watch

- Re-run the robots.txt check against the live sitemap: zero blocked URLs.
- Fetch a sample of pages as a crawler and confirm status, canonical, robots
  meta, hreflang set, and that pagination links are in the HTML.
- Validate one page per structured-data type with the Rich Results test.
- Submit the sitemap once, then leave it: resubmission does not speed crawling.
- Two to four weeks later, compare the Search Console counts and the tracker
  with the baseline. Record the result in the project's knowledge note.
- Review the tracked keyword list monthly against Search Console queries:
  any query with impressions and no tracked keyword is a candidate. Track
  only terms the site has a page for.

## How strong the evidence is

- **Vendor documentation and a standard, read in December 2026:** the
  one-group rule ([RFC 9309](https://www.rfc-editor.org/rfc/rfc9309.html), [Google](https://developers.google.com/search/docs/crawling-indexing/robots/robots_txt)), and the crawler names and
  what each controls ([OpenAI](https://developers.openai.com/api/docs/bots), [Anthropic](https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler),
  [Perplexity](https://docs.perplexity.ai/guides/bots), [Google](https://developers.google.com/search/docs/fundamentals/gen-ai-controls)). Vendors change these pages, so read
  them again before you rely on a crawler name.
- **Experience from one site:** everything else. These rules come from fixing
  one catalogue and publishing site with several thousand pages between
  September and December 2026. They were not tested on other sites, and no
  result here is a promise of ranking or citation.

Keep project-specific code paths in that project's own notes, not in this
skill.
