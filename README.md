# Zavia Agent

A small, friendly, ready-to-use agent for the **Zavia blog**
([zaviamagazine.dev](https://zaviamagazine.dev)).

It does eighteen useful jobs, and nothing else:

1. **Health check** — is the site up? (homepage, sitemap, API)
2. **Publish / update articles** — from a Markdown file or a JSON file
3. **SEO check** — sitemap, duplicate slugs, broken links, one article's title + canonical + meta description + Open Graph tags, or several articles at once. It also warns when a canonical points at the wrong page (or a different site), when a meta description is too short (< 50 chars) or too long (> 160 chars — Google cuts it off), when a title is too long (> 60 chars — Google cuts titles off in search results) or too short (< 30 chars — it says almost nothing about the article), when two or more articles share the same title or meta description (Google shows the same title/snippet for both), when a page has no `<h1>` heading or more than one, when an article is thin content (under 300 words in the body), when a picture inside the article body has no alt text (Google and screen readers cannot tell what it shows), when a picture inside the article body does not load (a broken image — readers see a broken picture; a picture whose fetch fails outright, e.g. a timeout, is reported as "could not be checked", not broken, and at most 10 pictures per article are fetched), when the social preview image is missing or broken — no `og:image`, no `og:image:alt`, no `twitter:card`, or an `og:image` URL that does not load (Zavia's pictures live on Vercel Blob storage, so a stale link 404s and Facebook/WhatsApp/X previews come out picture-less) — and when the article's structured data is missing or broken: no JSON-LD at all, a JSON-LD block that does not parse as JSON, no Article node (Article / NewsArticle / BlogPosting), or an Article node missing headline, datePublished, author or image (Google cannot show the article as a rich result without it) — and when the `<title>` and the first `<h1>` say different things (Google uses both to understand what the page is about, so a title that promises one topic and an H1 that says another confuses it; the check is forgiving — the " | Zavia" suffix is stripped from the title, and either side may contain the other, so only a title and an H1 that share nothing in common are flagged) — and when the article's heading structure is weak: a long article (300+ words) with no `<h2>` subheadings is a wall of text readers cannot scan, or heading levels that skip (H1 straight to H3, H2 straight to H4 — Google and screen readers follow headings in order, so a skipped level reads like a missing section). Only the headings inside the article body count, and a short article is not nagged about subheadings — and when an article links to no other Zavia article in its body (a dead end for readers and Google — add a link to a related article; only the links inside the article body count, a link back to the article itself does not count) — and when a link inside the article body just says "click here" or "read more" (Google reads anchor text to understand the linked page, so a generic word wastes the link — use words that describe where it goes; only the links inside the article body count, a link that is only a picture has no anchor text to judge, and the same link written twice is listed once) — and when the article body still contains leftover draft words ("lorem ipsum", "coming soon", "[insert ...]", "TODO:") — a published article carrying those reads like a draft that went live by mistake; code samples are skipped, so a TODO: in a code block does not count) — and when a paragraph in the article body runs on too long (over 150 words in one paragraph — a wall of text that is hard to read on a phone and hard to scan; break it into shorter ones, one idea per paragraph, so readers and Google can scan the article; code samples are skipped, so a long paragraph inside a code block does not count).
4. **Full SEO audit** — the same title/canonical/description/OG check on *every* article in the sitemap, so nothing gets forgotten
5. **Broken-link scan** — one article's (or the homepage's) internal links, so dead links get fixed before Google finds them
6. **Find junk / test articles** — test slugs still live in the sitemap, so you can delete them in the admin panel
7. **Save an SEO report** — a bulk check or full audit saved as a dated Markdown file, so you have a record to look back at
8. **Web dashboard** — the same jobs in your browser
9. **Sitemap liveness check** — every URL in the sitemap fetched, so dead pages (articles lost from the database that Google still links to) get found in one run — and a page that fails the first fetch is retried before it is called dead, because the site sometimes serves a short-lived 404 for a live article; a page that loads on a retry is listed separately as "flapping" (alive, but flickering), not broken
10. **Crawl-files check** — `/robots.txt` and `/llms.txt`, the files crawlers read before anything else: a robots.txt that blocks every crawler would stop Google crawling the whole site, so that is a failure; a missing robots.txt, a robots.txt with no Sitemap line, or a missing llms.txt are warnings
11. **Pages check** — every non-article page in the sitemap (the tools pages, the games, the guides, the Quran pages, the homepage) for title, meta description, H1 count and canonical — the pages the article checks never see, so a game page with no meta description or five H1s finally shows up
12. **Noindex check** — every URL in the sitemap, checked for a `noindex` tag: a page that tells Google not to index it never ranks, even though the sitemap lists it — usually a tag left over from when the page was a draft
13. **Sitemap coverage check** — the sitemap compared with the live site: the homepage and category pages link to articles Google should find, so any article that is live and linked but missing from the sitemap is listed (Google discovers pages through the sitemap, so a linked article that is not in it may never get indexed)
14. **External-link scan** — one article's (or the homepage's) links to *other* sites, so a source page that moved or a tool that shut down shows up before a reader clicks it: a 404/410 (or another 4xx/5xx) is broken, while a site that refuses to answer a bot (401/403/429/999 — LinkedIn's 999 included) is reported as "blocked" — could not verify, not broken — and a fetch that fails outright is "could not be checked", not broken
15. **Stale articles check** — every article's last-updated date from the sitemap, so the articles not touched in over 180 days show up oldest first as refresh candidates (Google rewards fresh content — a 2025 guide slowly slides down the results until it gets new facts and a new date)
16. **Redirect check** — one article's (or the homepage's) internal links that answer 301/302 instead of loading directly, with the address each one points at: the broken-link scan follows redirects silently, so a link that 301s to a renamed slug looked "OK" there — this one catches it, so the link can be updated to the final address
17. **Page-speed check** — how fast the pages load: the homepage plus a sample of articles spread across the sitemap (or one article, when a slug is given), each timed for time-to-first-byte, total load time and size — Google ranks fast pages higher, so a page that takes over 3 seconds to answer is worth knowing about
18. **URL-quality check** — every address in the sitemap judged on its own: capital letters, underscores, spaces or percent-encoding, a query string or fragment, a double slash, a trailing slash, or a very long slug (Google reads the words in a URL, so the tidy address is lowercase words joined by hyphens)

Built for Uzair (BCS student, Pakistan). Simple English, a little Roman
Urdu where natural, and it never crashes on a bad input — it explains
the problem in plain words and sends you back to the menu.

---

## Setup (one time, ~2 minutes)

```bash
git clone <your-new-repo-url> zavia-agent
cd zavia-agent

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# Open .env and paste your Zavia publish token after ZAVIA_PUBLISH_TOKEN=
# (the token is secret — never share it, never commit .env)
```

No token? The health check, SEO check and article listing work **without**
a token. You only need the token to publish or update articles.

---

## Run it

### Command line (interactive menu)

```bash
python -m zavia_agent.cli
```

```
================ ZAVIA AGENT ================
  1  Health check (is the site up?)
  2  List recent articles (from sitemap)
  3  Publish an article (from a Markdown file)
  4  Update an article (from a JSON file)
  5  SEO check (sitemap + one article)
  6  Show config / status
  7  Find junk / test articles (to delete)
  8  Bulk SEO check (several article slugs at once)
  9  Broken-link scan (one article's internal links)
 10  Full SEO audit (every article in the sitemap)
 11  Full SEO audit + save report to a file
 12  SEO audit report (full audit + dated report, compared with last run)
 13  Sitemap liveness check (every URL in the sitemap — find dead pages)
 14  Crawl-files check (/robots.txt + /llms.txt — what crawlers read first)
 15  Pages check (every non-article page in the sitemap — tools, games, guides, Quran)
 16  Noindex check (sitemap pages that tell Google NOT to index them)
 17  Sitemap coverage check (articles linked live but missing from the sitemap)
 18  External-link scan (one article's links to other sites — find the dead ones)
 19  Stale articles check (articles not updated in over 180 days — refresh candidates)
 20  Redirect check (one article's internal links that redirect — Google prefers direct links)
 21  Page-speed check (how fast the homepage + a sample of articles load — Google ranks fast pages higher)
 22  URL-quality check (every sitemap address — capitals, underscores, query strings, very long slugs)
  0  Exit
=============================================
```

### Command line (one job, no menu)

```bash
python -m zavia_agent.cli --health
python -m zavia_agent.cli --seo
python -m zavia_agent.cli --seo --article my-article-slug
python -m zavia_agent.cli --seo --articles slug-one,slug-two,slug-three
python -m zavia_agent.cli --seo --all   # full audit: every article in the sitemap
python -m zavia_agent.cli --seo --all --report        # same audit, saved as zavia-seo-report-<today>.md
python -m zavia_agent.cli --seo-report   # full audit + dated report under reports/, compared with the last run
python -m zavia_agent.cli --seo --articles slug-one,slug-two --report my-report.md
python -m zavia_agent.cli --links my-article-slug
python -m zavia_agent.cli --links   # scan the homepage's links
python -m zavia_agent.cli --external-links my-article-slug   # scan one article's links to other sites
python -m zavia_agent.cli --external-links   # scan the homepage's external links
python -m zavia_agent.cli --sitemap-check   # every URL in the sitemap, find the dead ones
python -m zavia_agent.cli --crawl-check   # /robots.txt + /llms.txt, the files crawlers read first
python -m zavia_agent.cli --pages-check   # every non-article page in the sitemap: title, meta description, H1, canonical
python -m zavia_agent.cli --noindex-check   # every URL in the sitemap: find the ones that tell Google NOT to index them
python -m zavia_agent.cli --coverage-check   # homepage + category pages vs the sitemap: find articles linked live but missing from it
python -m zavia_agent.cli --stale-check   # articles not updated in over 180 days — refresh candidates, oldest first
python -m zavia_agent.cli --stale-check --stale-days 90   # same check, with a 90-day threshold instead of 180
python -m zavia_agent.cli --redirects my-article-slug   # one article's internal links that redirect — with the address each points at
python -m zavia_agent.cli --redirects   # scan the homepage's internal links for redirects
python -m zavia_agent.cli --speed-check   # how fast the homepage + a sample of articles load
python -m zavia_agent.cli --speed-check my-article-slug   # time that one article
python -m zavia_agent.cli --url-check   # every sitemap address: capitals, underscores, query strings, very long slugs
python -m zavia_agent.cli --junk
python -m zavia_agent.cli --list
python -m zavia_agent.cli --publish examples/sample-article.md
python -m zavia_agent.cli --update update.json
python -m zavia_agent.cli --config
```

### Bulk SEO check (several articles at once)

```bash
python -m zavia_agent.cli --seo --articles slug-one,slug-two,slug-three
# [OK  ] slug-one
# [WARN] slug-two — no meta description (Google will write its own snippet)
# [FAIL] slug-three — Article 'slug-three' is a 404 (not found).
```

Each article is checked for: a `<title>`, a canonical link, a meta
description, and Open Graph title/description (for Facebook/WhatsApp
link previews). A missing description or OG tag is a **warning**, not a
failure — the article still loads, it just looks worse in search
results and link previews. A missing title, canonical, or a 404 is a
failure (exit code 1). Two more warnings: a canonical that points at a
*different* page than the article (Google then credits the wrong page —
either Zavia host is fine, only the path has to match), and a meta
description shorter than 50 chars or longer than 160 chars (Google
truncates it after ~160). The bulk check and the full audit also list
duplicate titles and duplicate meta descriptions shared by two or more
of the checked articles (a warning, not a failure — fix it by giving
each article its own title and description). Two content warnings as
well: a page with no `<h1>` heading or more than one (a page should
have exactly one — Google uses it to understand what the page is
about), and an article with under 300 words in its body ("thin
content" — Google may treat a very short page as low value). And a
title-length warning: a title over 60 characters gets cut off in
Google's search results, and a title under 30 characters says almost
nothing about the article — aim for 30–60. And an image alt-text
warning: a picture inside the article body with no alt text (or an
empty one) — Google and screen readers cannot tell what it shows.
And a broken-image check: every picture inside the article body is
fetched (headers only, the picture itself is never downloaded) — a
picture that does not return 200 is a warning, so a stale image link
shows up before a reader sees a broken picture. A picture whose fetch
fails outright (timeout, DNS, ...) is reported as "could not be
checked", not broken, and at most 10 pictures per article are fetched
(the rest are reported as skipped). All warnings, not failures — the
article loads, it just shows readers a broken picture. And a social
preview image check: a missing `og:image`, a missing `og:image:alt`, a
missing `twitter:card`, or an `og:image` URL that does not return 200
(the agent fetches the picture URL — headers only, the picture itself
is never downloaded). All warnings, not failures — the article loads,
but its link preview on Facebook, WhatsApp or X comes out picture-less
or small. And a structured data check: the
article page should carry JSON-LD with an Article node (Article /
NewsArticle / BlogPosting — top level or inside an `@graph`) holding
headline, datePublished, author and image. No JSON-LD, a JSON-LD block
that does not parse as JSON, no Article node, or a node missing one of
those four fields is a warning — the article loads and ranks, but
Google cannot show it as a rich result. And a title-vs-H1 check: the
`<title>` and the first `<h1>` should say the same thing — Google
uses both to understand what the page is about. The check is
forgiving on purpose: the " | Zavia" suffix is stripped from the
title first, and a match counts when either side contains the other,
so a title that adds a year or a guide word to the H1 is fine. Only
a title and an H1 that share nothing in common warn — the article
loads, it just confuses Google about its topic. A page with no H1
makes no title-vs-H1 claim (the missing H1 is already warned about).
And a heading-structure check: a long article (300+ words in the
body) with no `<h2>` subheadings warns that it is a wall of text —
break it up with H2 sections so readers (and Google) can scan it —
and heading levels that skip (H1 straight to H3, H2 straight to H4)
warn that the structure jumps a level. Only the headings inside the
article body are read (the page chrome holds headings of its own),
starting at any level is fine, and going back down a level is fine
too. A short article is not nagged about subheadings — it is already
warned about as thin content. A page with no `<article>` tag makes
no heading-structure claim.
And an internal-links check: the links inside the article body that
point at other Zavia articles. An article that links to no other
article warns that it is a dead end — a reader who finishes it has
nowhere to go next on the site, and Google gets no help finding the
site's other pages from this one. Only the links inside the article
body count (the nav, footer and "related articles" sit outside it),
a link back to the article itself does not count, and links to tools,
guides or other sites do not count either. A page with no `<article>`
tag makes no internal-link claim.
And a generic anchor-text check: the links inside the article body
whose visible words are just "click here", "here", "read more" and the
like. Google reads anchor text to understand what the linked page is
about, so a generic word wastes the link — and a screen reader hearing
the link out of context hears nothing useful either. The words on the
link should describe where it goes instead. Only the links inside the
article body count, a link that is only a picture has no anchor text
to judge, and the same link written twice is listed once). A page with
no `<article>` tag makes no anchor-text claim.
And a placeholder-text check: the article body is scanned for leftover
draft words — "lorem ipsum", "coming soon", "dummy text", "sample text",
"placeholder text", a bracketed "[insert ...]" or "[todo ...]" note, a
"TODO:" or "FIXME" left in the prose. A published article that still
carries one of these reads like a draft that went live by mistake, so
it warns and names the markers found. Only the words inside the
article body count, and the text inside `<pre>` / `<code>` blocks is
skipped first — a code sample can legitimately contain a TODO: comment
or a "sample text" string, so code is not judged as prose. A page with
no `<article>` tag makes no placeholder-text claim.
And a long-paragraph (readability) check: every paragraph in the
article body is counted, and a paragraph over 150 words warns that it
is a wall of text — hard to read on a phone and hard to scan, so
readers (and Google) skim past it instead of reading it. The warning
names the longest paragraphs and their word counts (longest first), so
the fix is obvious: break the long paragraph into two or three shorter
ones, one idea per paragraph. A paragraph of exactly 150 words is fine
— only a longer one warns. Only the paragraphs inside the article body
count, and the text inside `<pre>` / `<code>` blocks is skipped first —
code samples are not prose. A page with no `<article>` tag makes no
readability claim.
And an oversized-image check: every picture inside the article body
is weighed, and a picture over 200 KB warns that it is very heavy —
heavy pictures make the page slow on a phone, and Google ranks fast
pages higher, so a heavy cover picture costs readers and ranking at
the same time. The warning names the heaviest pictures and their sizes
(heaviest first), so the fix is obvious: compress or resize the
picture. The weight is read from the `Content-Length` header of the
same headers-only fetch the broken-image check already makes, so the
picture itself is never downloaded. A picture of exactly 200 KB is
fine — only a heavier one warns. A picture whose reply carries no
`Content-Length` header has an unknown size and is not judged, and a
broken picture is not judged on size either.

### Full SEO audit (every article in the sitemap)

```bash
python -m zavia_agent.cli --seo --all
# Full SEO audit — checking every article in the sitemap...
#   ... 10/68 checked
#   ... 20/68 checked
# Checked 68 article(s) from the sitemap; 2 with warnings: slug-one, slug-two.
```

Same checks as the bulk check, but the slugs come from the sitemap —
you type nothing. Run it once a week as a sweep: it catches the
articles you forgot to check one by one. Only the articles with a
problem are listed one by one; the clean ones just count towards the
summary. The audit also reports **duplicate titles and duplicate meta
descriptions** — two or more articles sharing the same title or the
same description (compared on the full text, case- and spacing-insensitive,
so a near-identical copy counts too). That is a warning, not a failure:
the articles still load, but Google shows the same title/snippet for
both, so give each article its own. The `--seo-report` audit tracks
these as issues too, so a fixed duplicate shows up as "improved" in
the next report. The audit also tracks social preview image problems
(no `og:image`, a broken `og:image` URL, no `og:image:alt`, no
`twitter:card`) as issues, so a fixed preview shows up as "improved"
the same way. It also tracks structured data problems (no JSON-LD, a
broken JSON-LD block, no Article node, or an Article node missing
headline, datePublished, author or image) as issues, so a fixed
rich-result setup shows up as "improved" the same way. It also tracks
title problems (over 60 chars or under 30) and images missing alt text
as issues, so a shortened title or a described picture shows up as
"improved" the same way. It also tracks pictures inside the article
body that do not load as issues, so a fixed image link shows up as
"improved" the same way. It also tracks `noindex` tags — an article
or a non-article page in the sitemap that tells Google not to index
it — so removing the tag shows up as "improved" the same way. It also tracks
title-vs-H1 mismatches — an article or a non-article page whose
`<title>` and first `<h1>` say different things — as issues, so
making them match shows up as "improved" the same way. It also tracks
heading-structure problems — a long article with no `<h2>`
subheadings, or heading levels that skip (H1 straight to H3) — as
issues, so adding subheadings or fixing the heading order shows up
as "improved" the same way. It also tracks articles that link to no
other Zavia article in the body as issues, so adding a link to a
related article shows up as "improved" the same way. It also tracks
links with generic anchor text ("click here", "read more") as issues,
so rewording a link to describe where it goes shows up as "improved"
the same way. It also tracks leftover draft text in the article body
("lorem ipsum", "coming soon", "[insert ...]", "TODO:") as issues, so
finishing the section or removing the leftover words shows up as
"improved" the same way. It also tracks paragraphs that run on too
long (over 150 words in one paragraph) as issues, so breaking them
into shorter ones shows up as "improved" the same way. It also tracks
very heavy pictures inside the article body (over 200 KB) as issues,
so compressing them shows up as "improved" the same way. Exit code is 1 when any article fails (missing title,
canonical, or a 404), so you can run it in a script. It takes about a
minute or two (one quick request per article, plus one more per article
to check its preview picture actually loads).

### Save an SEO report to a file

```bash
python -m zavia_agent.cli --seo --all --report
# Report saved to: /home/uzair/zavia-agent/zavia-seo-report-2026-11-19.md

python -m zavia_agent.cli --seo --articles slug-one,slug-two --report my-report.md
```

Works with the full audit (`--seo --all`, menu 10/11) and the bulk
check (`--seo --articles`, menu 8). With no file name after `--report`
it saves as `zavia-seo-report-<today's date>.md` in the folder you run
it from. The file lists the summary, every failed article with its
problem, every article with a warning, and the clean ones as a short
list — so you can keep one report per day and compare them over time.
The report file is yours to keep; it is not part of the repo, and
nothing is uploaded anywhere.

### SEO audit report (full audit, saved + compared with the last run)

```bash
python -m zavia_agent.cli --seo-report
```

One run audits the whole live site (sitemap reachability + URL count,
duplicate slugs, a sample of URLs for broken links, **every** article
for title/canonical/meta-description/OG tags/preview image/H1/word count/structured data/title length/image alt text/broken images/heading structure, **every**
non-article page for title/meta description/H1 count/canonical, and the
junk-article finder), then writes a dated report — Markdown + HTML — under
`reports/` (e.g. `seo-report-2026-11-20-0005.md`) and stores the
result in `state/last-audit.json` (gitignored) for the next
comparison. The report shows what was checked, every issue found
(with slugs/URLs), and — from the second run on — what improved
(fixed), what got worse (new failures), what is new, and how the
counts moved. The first run has no previous report, and says so
plainly. Exit code is 1 when a FAIL issue is found, 0 otherwise.
The dashboard shows the latest report on its home page and lists all
of them at `/reports`. This is Hisham Sarwar's Lesson 14 pattern
(weekly re-audit + progress report).

Suggested schedule (run the same command each time; every run audits
fresh and compares with the previous one):

```cron
# Thursday 11:00 — the weekly re-audit
0 11 * * 4  cd /path/to/zavia-agent && .venv/bin/python -m zavia_agent.cli --seo-report
```

### Broken-link scan (one article's internal links)

```bash
python -m zavia_agent.cli --links my-article-slug
python -m zavia_agent.cli --links        # scan the homepage instead
# Scanned 14 internal link(s) on https://zavia-magazine.vercel.app/article/my-article-slug; all returned 200.
```

It fetches the page, finds its internal links (same-site pages only —
external links, images, scripts, stylesheets and `/api/` routes are
skipped), and reports any that return a non-200 status. Exit code is 1
when a broken link is found, so you can run it in a script. Fix broken
links by updating the article (menu 4 / `--update`) — a dead internal
link tells Google the site is not looked after.

### External-link scan (one article's links to other sites)

```bash
python -m zavia_agent.cli --external-links my-article-slug
python -m zavia_agent.cli --external-links        # scan the homepage instead
# Scanned 6 external link(s) on https://zavia-magazine.vercel.app/article/my-article-slug; none broken.
```

The internal-link scan above deliberately skips every link that leaves
the site — so a source link in an article that 404s (a course page that
moved, a tool that shut down) went unnoticed. This one checks only the
links inside the article body that point at *other* sites, and reports:

- **Broken** — a 404, a 410, or another 4xx/5xx: the page is gone, so
  the link sends readers nowhere. Exit code is 1 when any link is
  broken, so you can run it in a script. Fix a broken link by updating
  the article (menu 4 / `--update`) — replace it with the page's new
  address, or remove it.
- **Blocked** — a 401, 403, 429 or 999: the site refused to answer a bot
  (a login wall, a bot block, a rate limit, or LinkedIn's 999 — the
  status LinkedIn answers to automated requests instead of the
  profile page). That is *not* a broken link — it just could not be
  verified — so it does not fail the check. The scan sends a
  browser-like User-Agent so fewer sites block it in the first place.
- **Could not be checked** — the fetch failed outright (a timeout, a
  DNS error, ...). Unknown, not broken, for the same reason.

Only the links inside the article body are checked — the nav and
footer are full of social links (Facebook, Instagram, X, LinkedIn)
that almost always block bots, and checking them would fill every run
with "blocked" noise about links Uzair never wrote. Zavia's own share
buttons (Facebook sharer, X intent, WhatsApp, LinkedIn share) render
inside the article body too, so they are skipped as well — they are
the same buttons on every article, not the article's sources. The
homepage has no article body, so scanning it checks the whole page.
At most 40 external links are fetched per page (the rest are reported
as skipped). The dashboard has the same check as a button in its SEO
card, with an optional slug box.

### Redirect check (internal links that redirect)

```bash
python -m zavia_agent.cli --redirects my-article-slug
python -m zavia_agent.cli --redirects        # scan the homepage instead
# Scanned 14 internal link(s) on https://zavia-magazine.vercel.app/article/my-article-slug; 1 redirect(s): https://zavia-magazine.vercel.app/article/old-slug -> https://zaviamagazine.dev/article/new-slug; 13 host redirect(s) (vercel.app -> zaviamagazine.dev — the site's own domain redirect, not a stale link).
```

The broken-link scan above follows redirects silently — `requests`
follows a 301/302 and reports the final 200 — so a link that 301s to
a renamed slug looked "OK" there, and the agent was blind to
redirects. This one fetches each internal link with redirects switched
off, and reports:

- **Redirect** — a 301 or 302, with the address it points at (a
  relative `Location`, e.g. `/tools/x/`, is shown as the full URL).
  The link still works, so this is a warning, not a failure — but it
  costs Google an extra hop, and it usually means the link still
  points at an old slug that was renamed. Fix it by updating the link
  to the final address (menu 4 / `--update`) — then the article links
  straight to the page Google should credit. Exit code is 1 when any
  link redirects, so you can run it in a script.
- **Host redirect** — a redirect that only changes the host
  (`zavia-magazine.vercel.app` → `zaviamagazine.dev`, same path).
  That is the site's own domain redirect, not a stale link: the
  agent fetches the homepage on vercel.app (the custom domain
  sometimes returns HTTP 000 from some networks), so every relative
  link resolves to vercel.app and 308s to zaviamagazine.dev. Host
  redirects are listed separately (first 5 shown) and do **not**
  fail the check — there is no link to fix. Scanning the homepage
  shows ~60 of them, and 0 path redirects, which is the expected
  result.
- **Broken** — a 4xx/5xx, listed here too so this check does not hide
  a dead link (the same finding as the broken-link scan).
- **Could not be checked** — the fetch failed outright (a timeout, a
  DNS error, ...). Unknown, not broken, for the same reason.

Only internal page links are checked (same-site pages only — external
links, images, scripts, stylesheets and `/api/` routes are skipped),
and at most 60 links are fetched per page (the rest are reported as
skipped). The dashboard has the same check as a button in its SEO
card, with an optional slug box.

### Sitemap liveness check (every URL in the sitemap)

```bash
python -m zavia_agent.cli --sitemap-check
# Sitemap liveness check — fetching every URL in the sitemap...
#   ... 25/174 checked
# Checked 174 URL(s) in the sitemap; 3 broken.
# Dead URLs (fix or remove these — Google still sends clicks to them):
#   - https://zaviamagazine.dev/article/my-old-article  (HTTP 404)
```

The plain SEO check only fetches the first 10 URLs in the sitemap — a
quick sniff. This one fetches **all** of them (articles, tools, guides,
Quran pages, everything the sitemap lists) and lists every URL that
does not return 200. That is the check to run after a database problem:
an article lost from the database 404s live, but Google still has it
indexed and still sends clicks to it, so the sitemap quietly fills up
with dead links. Fix a dead article by re-publishing it at the same
slug (menu 3 / `--publish`), or remove the page from the sitemap. Exit
code is 1 when any URL is broken, so you can run it in a script. It
takes about a minute (one quick request per URL). One caution: if many
pages fail at once with 500/502/503, the database is probably having
one of its short drops — wait a few minutes and run it again before
treating those pages as dead. The dashboard has the same check as a
button in its SEO card.

A page is only called dead after it fails **three** fetches in a row
(first try + 2 retries, 2 seconds apart). The site sometimes serves a
short-lived 404 for a live article — on 7 Dec 2026 a run found 28–34
of the first 150 articles 404ing, a different set on the next run, and
two of them loading fine later — so one failed fetch is not proof the
page is dead. A page that fails first and loads on a retry is listed
separately as "flapping" (alive, but flickering): it does not fail the
check, and if the same URLs flicker on the next run too, the flare is
still happening rather than a list of dead pages.

### Crawl-files check (/robots.txt + /llms.txt)

```bash
python -m zavia_agent.cli --crawl-check
# Checking the crawl files (/robots.txt and /llms.txt)...
#
# robots.txt OK; it names the sitemap; llms.txt OK.
```

`/robots.txt` and `/llms.txt` are the two files crawlers read before
anything else on the site — Google reads robots.txt to learn where the
sitemap is and what it may crawl, and AI crawlers (ChatGPT, Claude,
...) read llms.txt to learn what the site covers. This check fetches
both and reports:

- **Failure** (exit code 1): robots.txt is missing or cannot be
  fetched, or — the dangerous one — it `Disallow`s `/` for every
  crawler (`User-agent: *`), which would stop Google crawling the
  whole site. A `Disallow: /` under one named crawler only (e.g.
  Googlebot) is *not* flagged — it only blocks that crawler.
- **Warning**: robots.txt has no `Sitemap:` line, or names a sitemap
  that is not Zavia's (it should point at
  zaviamagazine.dev/sitemap.xml), or llms.txt is missing or cannot be
  fetched. The 22 Nov SEO roast found llms.txt missing, so it is
  worth checking it stays live.

Fix a blocking robots.txt by removing the `Disallow: /` line (or
narrowing it to one path, e.g. `Disallow: /admin/`). One caution: a
5xx on both files at once probably means the database is having one
of its short drops — wait a few minutes and run it again. The
dashboard has the same check as a button in its SEO card.

### Pages check (every non-article page in the sitemap)

```bash
python -m zavia_agent.cli --pages-check
# Pages check — checking every non-article page in the sitemap...
#   ... 25/116 checked
# Checked 116 non-article page(s) from the sitemap; 3 with warnings: https://zaviamagazine.dev/games/shadow-ops, ...
```

Every check above looks at articles only — but most of Zavia's pages
are not articles: the 44 tools, the 11 games, the guides, the 114
Quran pages, the hubs and the homepage. This check fetches every
non-article URL in the sitemap and checks the same SEO basics as the
article check: a `<title>` (30–60 chars — Google cuts longer titles
off), a meta description (50–160 chars — Google truncates longer
ones, and writes its own snippet when there is none), exactly one
`<h1>` heading, and a canonical link pointing at the page's own URL
on a Zavia host. A 404, a missing title or a missing canonical is a
failure (exit code 1); the rest are warnings — the page loads, it
just looks worse in search results. The 27 Nov SEO review found game
pages with no meta description (7 of 11) and wrong H1 counts
(Shadow Ops had 5, Tetris and Brick Breaker had 0) — none of that
showed up in the article audit, because these pages are not articles.
The `--seo-report` audit tracks these page problems as issues too, so
a fixed page shows up as "improved" in the next report. It takes
about a minute (one quick request per page). The dashboard has the
same check as a button in its SEO card.

### Noindex check (every URL in the sitemap)

```bash
python -m zavia_agent.cli --noindex-check
# Noindex check — fetching every URL in the sitemap and looking for a noindex tag...
#   ... 25/203 checked
# Checked 203 URL(s) in the sitemap; none tells Google not to index it.
```

A page listed in the sitemap tells Google "index this page" — but if
the page itself carries a `<meta name="robots" content="noindex">`
tag (or a `googlebot` one, or `content="none"`), Google drops it from
search results and the sitemap entry just wastes crawl budget. That
contradiction is usually an accident: a page that was `noindex`ed
while it was a draft, then published without removing the tag. This
check fetches every URL in the sitemap and lists the ones that say
`noindex`. It is also wired into every article check, every
non-article page check and the `--seo-report` audit, so a noindexed
article or tools page shows up there too — and removing the tag
shows as "improved" in the next report. A page that could not be
fetched is reported as "could not be checked", not noindexed, and a
page that does not return 200 is skipped (its tag does not matter —
the page is already broken, and the liveness check reports that).
Fix a noindexed page by removing the `noindex` tag, or by removing
the page from the sitemap if it should stay hidden. Exit code is 1
when any sitemap URL tells Google not to index it, so you can run it
in a script. It takes about a minute (one quick request per URL).
The dashboard has the same check as a button in its SEO card.

### Sitemap coverage check (articles linked live but missing from the sitemap)

```bash
python -m zavia_agent.cli --coverage-check
# Sitemap coverage check — comparing the sitemap with the articles the homepage and category pages actually link to...
#
# Checked 7 listing page(s) (homepage + 6 category page(s)) — 42 article link(s) found; all of them in the sitemap.
```

Google discovers Zavia's pages through the sitemap — so an article that is live and linked from the homepage or a category page, but **not** in the sitemap, may never get indexed. That happens when an article was just published and the sitemap has not picked it up yet (Vercel deploys take ~30 minutes), or when an article was lost from the sitemap after a database problem while the page itself still loads. This check fetches the homepage and every category page in the sitemap, collects the article links they show, and lists any article that is linked live but missing from the sitemap — with the listing page(s) that link to it, so you know where it is visible. A missing article is a warning, not a failure (exit code 1): the article loads and ranks, Google just may not discover it through the sitemap. Fix it by waiting for the next deploy, or — if it is still missing after that — by re-publishing the article at the same slug. Only the first page of each listing is checked (an article on page 2 of a category is not seen here); the homepage shows the newest articles, so a just-published one still shows up. A listing page that does not return 200 is skipped and one that could not be fetched is reported as "could not be checked", not missing. The dashboard has the same check as a button in its SEO card.

### Stale articles check (articles not updated in over 180 days)

```bash
python -m zavia_agent.cli --stale-check
# Stale articles check — articles in the sitemap not updated in over 180 days...
#
# Checked 349 article(s) in the sitemap; none stale (all updated within 180 days); 349 fresh.

python -m zavia_agent.cli --stale-check --stale-days 30
# Checked 349 article(s) in the sitemap; 262 stale (not updated in over 30 days); 87 fresh; oldest: word-counter-guide (60 days).
```

Google rewards fresh content — an article untouched for months slowly slides down the search results, even if it was good when it was written. This check reads the `<lastmod>` date the sitemap carries for every article (one sitemap read, no per-article fetch — it takes seconds) and lists the articles not updated in over 180 days, oldest first, each with its last-updated date and age in days. Those are the refresh candidates: update one (menu 4 / `--update`) with new facts, a new date and a better title, and it shows as fresh here the next time you run the check. The threshold is 180 days by default (about six months — long enough that a genuinely evergreen guide is not nagged about, short enough that last year's news shows up); `--stale-days` changes it, e.g. `--stale-days 90` for a stricter sweep. An article with no `<lastmod>` in the sitemap (or one that does not parse as a date) is reported as "age unknown", not stale — the sitemap may simply not carry a date for it. Only articles are checked: the sitemap carries no `<lastmod>` for tools, games, Quran pages and the rest, so they have no date to judge by. A stale article is a warning, not a failure (exit code 1): the article loads and ranks, it just slowly slides down the results as it ages. The dashboard has the same check as a button in its SEO card.

### Page-speed check (how fast the pages load)

```bash
python -m zavia_agent.cli --speed-check
# Page-speed check — timing the homepage + a sample of articles from the sitemap...
#
# Checked 13 page(s); 12 fast, 1 sluggish; average 0.6s; slowest: https://zaviamagazine.dev/article/word-counter-guide (1.9s).
# Sluggish pages (1.5-3s — they load, they just keep readers waiting):
#   - https://zaviamagazine.dev/article/word-counter-guide  (1.9s total, 0.4s to first byte, 38.2 KB)

python -m zavia_agent.cli --speed-check my-article-slug   # time that one article
# Checked 1 page(s); 1 fast; average 0.5s; slowest: https://zaviamagazine.dev/article/my-article-slug (0.5s).
```

Every check above asks whether a page *exists* and whether its tags are right — none of them asks how *long* it takes to answer. Google ranks fast pages higher (and readers leave slow ones), so a page that takes seconds to load is a finding worth reporting, even when everything on it is correct. This one times the homepage plus a sample of 12 articles spread evenly across the sitemap (oldest, middle, newest — not just the first 12), and reports for each page:

- **Time to first byte** — how long until the server starts answering (headers received). A high time-to-first-byte with a small page means the server is slow to start, not that the page is big.
- **Total time** — until the whole page body is read, which is what a reader actually waits for.
- **Size** — the page body in KB, so a slow page can be told apart from a big one.

Verdicts, on total time:

- **Fast** — under 1.5 seconds. Fine, nothing to do.
- **Sluggish** — 1.5 to 3 seconds. A warning, not a failure: the page loads, it just keeps readers waiting.
- **Slow** — over 3 seconds. The finding (exit code 1): Google's Core Web Vitals treat a largest-contentful-paint over ~2.5s as poor, and 3 seconds of plain HTML time leaves almost no budget for the rest of the page.
- **Broken** — a non-200 status: the page does not load at all (exit code 1).
- **Could not be timed** — the fetch failed outright (a timeout, a DNS error, ...). Unknown, not slow.

Timing is noisy — one slow result can be a cold Netlify start or a slow network on this end, not a slow page. Re-run before treating a slow page as a real problem; a page that is slow on two runs in a row is the one to look at. The check measures the HTML only, not the images, scripts and stylesheets the browser then downloads — a page can be fast here and still feel slow in a browser, and the other way round. The dashboard has the same check as a button in its SEO card, with an optional slug box.

### URL-quality check (every sitemap address)

```bash
python -m zavia_agent.cli --url-check
# URL-quality check — every address in the sitemap (Google reads the words in a URL, so lowercase hyphenated addresses are the tidy form)...
#
# Checked 713 URL(s) in the sitemap; every address is tidy (lowercase, hyphenated, no query string, readable length); 713 clean.
```

Every check above fetches a page and judges what is *on* it — none of them judges the address itself. Google reads the words in a URL to understand the page, and readers share and type addresses, so the tidy form is lowercase words joined by hyphens, with nothing extra riding along. This check reads the sitemap once (no per-page fetch — it takes seconds) and flags any address with capital letters (the same page at two capitalisations is two addresses to Google, so its signals split), an underscore (Google treats a hyphen as a word separator but an underscore as part of the word, so `my_post` reads as one word nobody searches for), a space or percent-encoding (`my%20post`), a query string or fragment (a sitemap should list the clean canonical address, not a variation), a double slash, a trailing slash (Zavia's own addresses carry none, so one with a slash is a second address for the same page), or a very long slug (over 75 characters — hard to read and share, and Google cuts long URLs off in search results; the threshold is generous, so only a real outlier warns). An untidy URL is a warning, not a failure (exit code 1): the page loads and ranks, its address is just working against it. Fix one by renaming the slug in the admin panel — and only with a redirect from the old address, or a slug that already ranks takes its traffic with it. The dashboard has the same check as a button in its SEO card.

### Web dashboard

```bash
python -m zavia_agent.web
# open http://127.0.0.1:5000 in your browser
```

Home page shows site health + article count, a form to publish an
article, and buttons to run the SEO check, the sitemap liveness
check, the crawl-files check, the pages check, the noindex check, the
sitemap coverage check, the stale articles check, the redirect check,
the external-link scan, the page-speed check and the URL-quality check.

### Smoke test (no token needed)

```bash
python test_smoke.py
# [PASS] Homepage returns 200 with article cards
# [PASS] Sitemap reachable and lists URLs
# [PASS] Full SEO audit runs (sample of 3 articles)
# [PASS] SEO report export writes a Markdown file
```

---

## Publishing an article

Write a Markdown file with a small front-matter block at the top
(see `examples/sample-article.md`):

```markdown
---
title: "My Article Title"
slug: "my-article-slug"
excerpt: "One short line about the article."
category: "students"
language: "en"
tags: "my-new-tag, another-new-tag"
---

# My Article Title

...the article body in Markdown...
```

Then publish it:

```bash
python -m zavia_agent.cli --publish my-article.md
```

### The tags bug — read this before you publish

Zavia's publish API returns **500** if your `tags` list contains a tag
that **already exists** on Zavia. So:

- Use **brand-new tags** (ones never used before), **or**
- Use an **empty tags list** (`tags: ""`).

The agent warns you about this before publishing, and if the API does
return 500 it tells you this is the likely cause instead of crashing.

---

## Updating an article

Write a JSON file (the `slug` is required, everything else is optional):

```json
{
  "slug": "my-article-slug",
  "title": "New Title",
  "excerpt": "New short description.",
  "faq": [
    {"question": "What is this?", "answer": "A short answer."}
  ]
}
```

Then run:

```bash
python -m zavia_agent.cli --update update.json
```

---

## Zavia API notes (for the curious)

- Base URL used for API calls: `https://zavia-magazine.vercel.app`
  (the custom domain `zaviamagazine.dev` sometimes returns HTTP 000 from
  some networks, so the API calls use the vercel.app URL).
- Publish: `POST /api/cron/publish`, multipart form-data, field
  `article` = JSON string. Auth: `Authorization: Bearer <token>`.
- Update: `POST /api/cron/update`, multipart form-data, field
  `update` = JSON string. Same Bearer auth.
- Sitemap: `GET /sitemap.xml`. Homepage: `GET /`.
- Vercel deploys take ~30 minutes — a new article may not show up
  instantly. Sabar karo, aa jayega.
- Heroku Postgres (the database) drops for ~5–15 minutes at a time and
  then recovers. Health checks retry 3 times, 20 seconds apart, and say
  "DB possibly down, retry later" instead of failing hard.

## What this agent does NOT do

**Deleting articles is a manual admin-panel step.** There is no public
delete endpoint that works without the admin login cookie, so this agent
has no delete feature on purpose. To delete an article, open
[zaviamagazine.dev/admin](https://zaviamagazine.dev/admin), log in with
the admin password, go to the **Articles** tab, find the article, and
delete it there.

## Files

```
zavia-agent/
├── zavia_agent/
│   ├── __init__.py     # package version
│   ├── client.py       # Zavia API client (publish/update/sitemap/homepage)
│   ├── health.py       # site health checks (with retries for DB flaps)
│   ├── seo.py          # sitemap + article SEO checks
│   ├── report.py       # save an SEO check as a Markdown report file
│   ├── cli.py          # interactive menu + --flags
│   └── web.py          # tiny Flask dashboard (port 5000)
├── examples/
│   └── sample-article.md
├── test_smoke.py       # dry-run health check, no token needed
├── IMPROVEMENTS.md     # one line per daily improvement (date + commit)
├── requirements.txt    # requests + flask only
├── .env.example        # copy to .env, add your token
├── .gitignore          # keeps .env out of git
└── README.md
```

## Dependencies

Only two: `requests` and `flask` (see `requirements.txt`).
