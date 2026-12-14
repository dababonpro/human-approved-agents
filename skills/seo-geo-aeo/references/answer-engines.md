# Answer engines, AI crawlers and structured data

Read this when the task is about llms.txt, which AI crawlers to allow,
IndexNow, schema.org markup, or how the site is represented to ChatGPT,
Perplexity, Copilot, Claude or Gemini.

## Crawler policy

Write the policy as a dated decision at the top of robots.txt so the next
person knows it was deliberate. Three buckets:

| Bucket | Examples | Default |
| --- | --- | --- |
| Search and citation agents | Googlebot, Bingbot, Applebot, OAI-SearchBot, ChatGPT-User, PerplexityBot, Perplexity-User, Claude-SearchBot, Claude-User, DuckDuckBot | allow, in the `*` group |
| Training crawlers | CCBot, Bytespider, Diffbot, Amazonbot, FacebookBot, omgili, AI2Bot, PetalBot, meta-externalagent, cohere-ai, img2dataset, DataForSeoBot | block, one group each |
| Model training, with a separate search crawler at the same vendor | GPTBot, ClaudeBot | explicit decision |
| Control tokens, not crawlers | Google-Extended, Applebot-Extended | explicit decision |

Notes:

- Google-Extended is an opt-out token, not a crawler. Google says it
  [limits training and grounding](https://developers.google.com/search/docs/fundamentals/gen-ai-controls) for some generative products and does
  not affect Google Search. Blocking it can cost grounding as well as training.
- GPTBot and ClaudeBot are training crawlers. Blocking them by name leaves the
  same vendors' search crawlers (OAI-SearchBot, Claude-SearchBot) alone, because
  each name is controlled on its own ([OpenAI](https://developers.openai.com/api/docs/bots), [Anthropic](https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler)).
  Whether to allow training is a business decision: blocking keeps new pages out
  of future training data, and allowing may help a model know the site without
  searching. Neither effect is measured here.
- ChatGPT-User and Perplexity-User fetch a page because a person asked. Both
  vendors say robots.txt may not apply to them ([OpenAI](https://developers.openai.com/api/docs/bots),
  [Perplexity](https://docs.perplexity.ai/guides/bots)), so listing them in robots.txt is a statement of intent,
  not a control.
- `Content-Signal: search=yes, ai-input=yes, ai-train=no` in the `*` group
  states the same policy in a machine-readable line.
- Never give an allowed crawler its own group (see crawl-and-index.md).
- To check a site: search robots.txt for each search crawler's name. If it has
  no group, the `*` group decides. If either says `Disallow: /`, that vendor's
  search cannot show the site's answers.

## llms.txt

A plain-text or markdown file at `/llms.txt`. Outline that has worked:

1. One-line identity: what the site is, how many records of each type, which
   languages. Keep the counts current and show "Last updated".
2. Trust statement: where the data comes from, how it is reviewed, what can be
   incomplete, and that canonical pages are in one language.
3. What a record contains (the fields an agent can expect on a detail page).
4. Section per content type with the hub URL and the URL pattern for items,
   with one real example URL each.
5. Data access for agents: the preferred structured route (an MCP server or
   API) with endpoint, auth model and how to get a key, so agents stop
   scraping HTML.
6. Pointers to `/.well-known/` discovery files and the XML sitemap.
7. Usage policy: what may be quoted, how to cite, contact address.

Regenerate the counts from the database rather than editing by hand, or they
drift within a month.

## Agent-facing discovery files

Serve these from `/.well-known/` as routes, not static files, so they stay in
sync with the code:

- `mcp/server-card.json` and `mcp.json`: machine-readable description of the
  MCP server.
- `agent-skills/index.json` plus one `SKILL.md` per skill: how to connect and
  how to cite the site correctly.
- `ai-catalog.json`: index of every agent-facing resource.
- `api-catalog`: RFC 9727 API catalog.

Pair them with a human page ("Connect your AI agent") that links from the
header or footer.

## IndexNow

- Bing, Yandex, Naver, Seznam and Yep accept it (check
  [indexnow.org](https://www.indexnow.org/) for the current list). Assistants
  that draw on those indexes can see a changed page sooner; this skill has not
  measured that. Google does not accept IndexNow and keeps reading the sitemap.
- The key is public by protocol design: serve it at `/<key>.txt`; 8 to 128
  characters of `[A-Za-z0-9-]`.
- Daily job: fetch the public sitemap, keep URLs whose `lastmod` falls in the
  last two days (covering the sitemap cache lag), POST them to
  `https://api.indexnow.org/indexnow` in batches of at most 10,000.
- No database access needed, so it can run as a scheduled job on the
  application image. Give it `--days`, `--limit` and `--dry-run` flags.
- Because it reads `lastmod`, it is only as good as the sitemap's dates. Fix
  lastmod first.

## Structured data

Principles:

- Build JSON-LD from the same server-rendered data the page already has.
  Never fetch extra rows for markup; it slows the page and the markup then
  describes items the user cannot see.
- Markup describes what is on the page. An `ItemList` lists exactly the rows
  the cards show, capped (50 is a safe cap), absolute URLs, in display order.
- Noindex views get no structured data.
- Validate one page per type with Google's Rich Results test after shipping.

Types that earn their place on a catalogue or publishing site:

| Page | Types |
| --- | --- |
| Listings and hubs | `ItemList` of `ListItem` |
| Catalogue item | `Product` with `Brand`, `Offer` or `AggregateOffer`, `ImageObject`, `PropertyValue` for specs |
| Maker page | `Organization` with `PostalAddress` |
| News story | `NewsArticle` with `Person` or `Organization` author |
| Guide or long-form | `TechArticle` or `Article`, plus `FAQPage` when the body has Q&A |
| Nested pages | `BreadcrumbList` |
| Site root | `WebSite` with `SearchAction`, `Organization` |
| Video page | `VideoObject` |

FAQPage extraction: scan the HTML for `<h3>Question?</h3><p>Answer</p>` or
`<p><strong>Question?</strong></p><p>Answer</p>`. Only pairs whose question
ends in `?` qualify. This keeps the markup honest and also shapes the editorial
prompt: write questions as headings with a direct first paragraph, which is
what an answer engine quotes.

## Content shape for extraction (AEO)

- Lead each section with the answer, then the context.
- Use the literal question as the heading when a page targets a question.
- Put the key facts (price range, dimensions, release year, availability) in
  a spec table that is also emitted as `PropertyValue` markup.
- Name the entity the same way everywhere: page title, H1, breadcrumb,
  `ItemList` name and `llms.txt` example.
- Keep one canonical language for facts; translated pages point back through
  hreflang rather than diverging.
