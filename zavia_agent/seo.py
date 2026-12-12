"""SEO checks for Zavia.

- check_sitemap(): fetch /sitemap.xml, count URLs, find duplicate slugs,
  and fetch a small sample of URLs to catch 404s.
- check_sitemap_live(): fetch EVERY URL in the sitemap and report any
  that does not return 200 — the full sweep that catches dead pages
  the 10-URL sample misses (e.g. articles lost from the database
  that Google still links to). A page that fails the first fetch is
  retried before it is called dead: the site sometimes serves a
  short-lived 404 for a live article, so a page that loads on a
  retry is reported separately as "flapping" (alive, but flickering)
  rather than broken.
- check_article(slug): fetch one article page, confirm it loads, that a
  <title> is present, that a canonical link is present, and that it has
  a meta description + Open Graph tags (warnings, not failures).
  Also warns when the canonical points at a different page/site, or
  when the meta description is too short (< 50 chars) or too long
  (> 160 chars, Google truncates it). It also checks the article's
  own content: exactly one <h1> heading, and a word count of the
  article body (under 300 words counts as thin content — Google may
  treat it as low value). Both are warnings, not failures. And it
  checks the social preview image: an og:image tag, an og:image:alt
  tag and a twitter:card tag — and it actually fetches the og:image
  URL, because a preview picture that 404s (a stale Vercel Blob link,
  for example) leaves Facebook/WhatsApp/X previews picture-less.
  A missing or broken preview image is a warning, not a failure.
  And it checks the structured data: the page should carry JSON-LD
  with an Article node (Article / NewsArticle / BlogPosting — top
  level or inside an @graph) holding headline, datePublished, author
  and image, so Google can show the article as a rich result. A
  JSON-LD block that does not parse as JSON is broken structured
  data — Google ignores it. Missing or broken structured data is a
  warning, not a failure.
  And it checks the title length: Google shows about 60 characters
  of a title in search results, so a longer title gets cut off
  mid-word, and a very short title (under 30 characters) says almost
  nothing about the article. And it checks the pictures inside the
  article body: every <img> should have alt text, so Google and
  screen readers can tell what the picture shows — and every picture's
  URL is actually fetched, because a picture that 404s shows readers
  a broken image. A picture whose fetch fails outright (timeout, DNS,
  ...) is "could not be checked", not broken — the same rule as the
  og:image check. Both are warnings, not failures. And it checks
  for a noindex tag: an article in the sitemap that tells Google NOT
  to index it (a <meta name="robots" content="noindex"> tag) is a
  contradiction — the sitemap says "index this page" while the page
  says "do not index me", so Google drops it from search results.
  That is a warning, not a failure — the article loads, it just
  never ranks.
  And it checks the title against the first <h1>: Google uses both
  to understand what the page is about, so a title that says
  something different from the H1 confuses it. The comparison is
  forgiving on purpose — the site-name suffix (" | Zavia") is
  stripped from the title first, and a match counts when either
  side contains the other, so a title that adds a year or a guide
  word to the H1 is fine. Only a title and an H1 that share nothing
  in common are a mismatch. That is a warning, not a failure.
  And it checks the heading structure inside the article body:
  a long article with no <h2> subheadings is a wall of text that
  readers (and Google) cannot scan, and heading levels that skip
  (H1 straight to H3, H2 straight to H4) read like a missing
  section. Both are warnings, not failures — only the headings
  inside the <article> tag count (the page chrome holds headings
  of its own), and a short article is not nagged about subheadings
  (it is already warned about as thin content).
  And it checks the links inside the article body that point at
  other Zavia articles: an article that links to nothing else on
  the site is a dead end — readers who finish it have nowhere to
  go next, and Google gets no help finding the site's other pages
  from this one. A warning, not a failure — only the links inside
  the <article> tag count (the nav, footer and "related articles"
  sit outside it), a link back to the article itself does not
  count, and links to tools, guides or other sites do not count
  either.
  And it checks the words on the links inside the article body:
  a link that just says "click here" or "read more" is generic
  anchor text — Google reads anchor text to understand what the
  linked page is about, so a generic word wastes the link (and a
  screen reader hears nothing useful either). The words on the
  link should describe where it goes instead. A warning, not a
  failure — only the links inside the <article> tag count, a link
  that is only a picture has no anchor text to judge, and a page
  with no <article> tag makes no claim.
  And it checks the article body for leftover draft words:
  "lorem ipsum", "coming soon", "dummy text", "[insert ...]",
  "TODO:" and the like — the words an author leaves behind when
  a half-finished draft goes live by mistake. A warning, not a
  failure — only the words inside the <article> tag count, and
  the text inside <pre> / <code> blocks is skipped first (a code
  sample can legitimately contain a TODO: comment or a "sample
  text" string, so code is not judged as prose). A page with no
  <article> tag makes no claim.
  And it checks the article body for paragraphs that run on too
  long: a paragraph over 150 words is a wall of text — hard to
  read on a phone and hard to scan, so readers (and Google) skim
  past it. A warning, not a failure — only the <p> tags inside
  the <article> tag count, and the text inside <pre> / <code>
  blocks is skipped first (code samples are not prose). A page
  with no <article> tag makes no claim.
  And it checks the weight of the pictures inside the article
  body: a picture over 200 KB makes the page slow to load on a
  phone — and Google ranks fast pages higher, so a heavy cover
  picture costs readers and ranking at the same time. The size
  is read from the Content-Length header of the same
  headers-only fetch the broken-image check already makes, so
  the weight is known without downloading the picture. A
  picture whose size is unknown (no Content-Length header) is
  not judged, and a broken picture is not judged on size
  either. A warning, not a failure.
- check_articles(slugs): same checks for several slugs at once.
- check_sitemap_seo(): same checks for EVERY article in the sitemap
  (a weekly sweep — no slug list to type).
- check_page(url): the same SEO basics (title, title length, meta
  description, H1 count, canonical) for one NON-article page — a
  tools, games, guides or Quran page. Every check so far was
  article-only, so a game page with no meta description or five H1s
  went unnoticed. It also flags a noindex tag, the same as
  check_article() — a tools page in the sitemap that tells Google
  not to index it never ranks.
- check_sitemap_pages(): the same checks for EVERY non-article URL
  in the sitemap (no list to type).
- check_sitemap_noindex(): fetch EVERY URL in the sitemap and list
  the ones that tell Google NOT to index them (a noindex tag in a
  robots meta tag) — the sitemap says "index this page" while the
  page says "do not index me", so Google drops it from search
  results. A page that could not be fetched is "unchecked", not
  noindexed, and a non-200 page is skipped (its noindex tag, if
  any, does not matter — the page is already broken or redirected,
  and the liveness check reports that).
- check_sitemap_coverage(): the sitemap-vs-live comparison — fetch
  the listing pages (the homepage + every category page in the
  sitemap), collect the article links they show, and list the
  articles that are linked live but MISSING from the sitemap.
  Google discovers pages through the sitemap, so a live article
  that is not in it may never get indexed. A listing page that
  could not be fetched is "unchecked", not a failure — and only
  the first page of each listing is checked, so an article on page
  2 of a category is not seen here (the homepage shows the newest
  articles, so a just-published one still shows up).
- find_duplicate_meta(results): titles / meta descriptions shared by
  more than one article — Google shows the same title/snippet for
  both, so each article needs its own. Used by the bulk check and the
  full audit; costs no extra requests (it reuses the fetched pages).
- check_links(slug=None): fetch one article page (or the homepage when
  no slug is given), find its internal links, and report any that
  return a non-200 status — broken internal links hurt SEO.
- check_redirects(slug=None): the same idea for the links that
  REDIRECT — fetch one article page (or the homepage), find its
  internal links, and report any that answer 301/302 instead of
  loading directly. check_links() follows redirects silently, so a
  link that 301s to a renamed slug looks "OK" there — this one
  catches it, with the address it points at. A redirect still
  works, but it costs Google an extra hop, and the fix is updating
  the link to the final URL. A redirect that only changes the host
  (vercel.app -> zaviamagazine.dev, same path) is the site's own
  domain redirect, not a stale link — it is listed separately and
  does not fail the check.
- check_external_links(slug=None): the same idea for the links that
  leave the site — fetch one article page (or the homepage), find the
  links to OTHER sites inside the article body, and report any that
  do not load. A 404/410 (or another 4xx/5xx) is broken; a 401/403/429/999
  means the site refused to answer a bot, so it is "blocked" — unknown,
  not broken; a fetch that fails outright is "unchecked" for the same
  reason. A dead outbound link sends readers (and Google) nowhere.
- check_crawl_files(): fetch /robots.txt and /llms.txt — the two files
  crawlers read before anything else. A robots.txt that Disallows /
  for every crawler would stop Google crawling the whole site, so
  that is a failure; a missing robots.txt, a robots.txt with no
  Sitemap line, or a missing llms.txt are warnings.
- check_stale_articles(days=180): read the <lastmod> date of every
  article in the sitemap and list the ones not updated in over
  `days` days, oldest first — Google rewards fresh content, so an
  article untouched for months is a candidate for a refresh (new
  facts, a new date, a better title). An article with no (or an
  unreadable) lastmod is "unknown", not stale — the sitemap may
  simply not carry a date for it.
- check_page_speed(slug=None): time how fast the pages load — the
  homepage plus a sample of articles spread across the sitemap (or
  one article, when a slug is given). Each page gets its time to
  first byte, its total load time and its size, and is called fast,
  sluggish or slow — Google ranks fast pages higher, so a page that
  takes seconds to answer is worth knowing about. A page that could
  not be fetched is "unchecked", not slow.
- check_url_quality(): read every URL in the sitemap (one sitemap
  read, no per-page fetch) and flag the addresses themselves when
  they are untidy — capital letters, underscores, spaces or
  percent-encoding, a query string or fragment, a double slash, a
  trailing slash, or a very long last segment. Google reads the
  words in a URL, and a clean lowercase hyphenated address is the
  one it (and readers) can read, share and type.

Nothing here needs a token — these are plain public-page checks.
"""

import html
import json
import re
import time
from datetime import date, datetime, timezone
from urllib.parse import urljoin, urlparse

from .client import ZaviaClient, ZaviaError

# Internal hosts for Zavia (custom domain + the Vercel URL the API uses).
INTERNAL_HOSTS = ("zaviamagazine.dev", "zavia-magazine.vercel.app")
# Link targets that are not content pages — checking them would cry wolf
# (API routes need a POST, static chunks move between deploys, assets are
# not SEO links). The scan checks internal PAGE links only.
SKIP_PREFIXES = ("/api/", "/_next/")
SKIP_EXTENSIONS = (".js", ".css", ".png", ".jpg", ".jpeg", ".webp", ".svg", ".ico", ".pdf", ".xml", ".woff", ".woff2")
LINK_HREF_RE = re.compile(r'<a\s[^>]*href=["\']([^"\']+)["\']', re.IGNORECASE)
# Sitemap liveness retries (Day 25): a page that answers non-200 is
# fetched again before it is called dead — the site sometimes serves
# a short-lived 404 for a live article (a cached-404 / ISR flare
# seen 7 Dec 2026: 28-34 of the first 150 articles 404'd in one run,
# a different set in the next, and two of them 200'd later), so one
# failed fetch is not proof the page is dead. A page that fails the
# first fetch but loads on a retry is "flapping": alive, but worth
# watching — if the same URLs flicker on the next run too, the flare
# is still happening, not a dead page.
LIVENESS_ATTEMPTS = 3  # first try + 2 retries
LIVENESS_RETRY_DELAY = 2  # seconds between retries

CANONICAL_RE = re.compile(r'<link[^>]+rel=["\']canonical["\'][^>]*>', re.IGNORECASE)
HREF_RE = re.compile(r'href=["\']([^"\']+)["\']', re.IGNORECASE)
# Article content checks (Day 8): one <h1> per page, and a real body of
# words. The <article> tag holds the body; nav, footer and "related
# articles" sit outside it, so counting words inside it measures the
# article itself, not the page chrome.
H1_RE = re.compile(r'<h1[\s>]', re.IGNORECASE)
ARTICLE_RE = re.compile(r'<article\b[^>]*>(.*?)</article>', re.IGNORECASE | re.DOTALL)
SCRIPT_RE = re.compile(r'<script.*?</script>', re.IGNORECASE | re.DOTALL)
STYLE_RE = re.compile(r'<style.*?</style>', re.IGNORECASE | re.DOTALL)
TAG_RE = re.compile(r'<[^>]+>')
# Under this many words the article is "thin content" — Google may
# treat a very short page as low value, so it ranks worse.
THIN_CONTENT_WORDS = 300
# Meta description + Open Graph tags (Google + social previews use these).
DESCRIPTION_RE = re.compile(r'<meta[^>]+name=["\']description["\'][^>]*>', re.IGNORECASE)
# The <title> tag itself (Day 15): check_article() gets the title from
# the client, but a non-article page is fetched directly, so the title
# has to be pulled out of the HTML here.
TITLE_TAG_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
# Title length (Day 12): Google shows about 60 characters of a title
# in search results — longer titles get cut off mid-word. A title
# under 30 characters says almost nothing about the article.
TITLE_MIN_CHARS = 30
TITLE_MAX_CHARS = 60
# Image alt text (Day 12): the <img> tags inside the article body.
# An image counts as missing alt text when it has no alt attribute
# at all, or an empty one (alt="" tells screen readers the picture
# is decorative — fine for a spacer, but an article picture should
# be described).
IMG_RE = re.compile(r'<img\b[^>]*>', re.IGNORECASE)
IMG_ALT_RE = re.compile(r'\balt\s*=\s*["\']([^"\']*)["\']', re.IGNORECASE)
IMG_SRC_RE = re.compile(r'\bsrc\s*=\s*["\']([^"\']*)["\']', re.IGNORECASE)
# Broken in-body images (Day 14): at most this many pictures per
# article are fetched — a picture-heavy article stays quick, and the
# rest are reported as skipped rather than silently ignored.
MAX_BODY_IMAGES = 10
# Oversized in-body images (Day 30): a picture in the article body
# heavier than this many bytes is a warning. Readers on a phone (and
# Google, which ranks fast pages higher) pay for every kilobyte, and
# a cover picture does not need to be half a megabyte to look sharp
# at article width. The threshold is deliberately generous — a
# well-compressed article picture is 50-150 KB — so only a real
# heavyweight warns. The size is read from the Content-Length header
# of the same headers-only fetch the broken-image check already
# makes, so checking the weight costs no extra download.
MAX_IMAGE_BYTES = 200 * 1024
OG_TITLE_RE = re.compile(r'<meta[^>]+property=["\']og:title["\'][^>]*>', re.IGNORECASE)
OG_DESC_RE = re.compile(r'<meta[^>]+property=["\']og:description["\'][^>]*>', re.IGNORECASE)
# Social preview image (Day 10): the picture Facebook/WhatsApp/X show
# for the link. og:image:alt describes it for screen readers, and
# twitter:card picks the large-image layout on X.
OG_IMAGE_RE = re.compile(r'<meta[^>]+property=["\']og:image["\'][^>]*>', re.IGNORECASE)
OG_IMAGE_ALT_RE = re.compile(r'<meta[^>]+property=["\']og:image:alt["\'][^>]*>', re.IGNORECASE)
TWITTER_CARD_RE = re.compile(r'<meta[^>]+name=["\']twitter:card["\'][^>]*>', re.IGNORECASE)
CONTENT_RE = re.compile(r'content=["\']([^"\']*)["\']', re.IGNORECASE)
# Noindex (Day 16): <meta name="robots" ...> / <meta name="googlebot" ...>
# tags that tell Google not to index the page. Attribute order varies
# (name first or content first), so the <meta> tags are found first
# and the name/content attributes read out of each one.
META_TAG_RE = re.compile(r'<meta\b[^>]*>', re.IGNORECASE)
META_NAME_RE = re.compile(r'\bname\s*=\s*["\']([^"\']*)["\']', re.IGNORECASE)


def _robots_meta_noindex(html_text):
    """(found, source) — does the page tell crawlers NOT to index it?

    Reads every <meta name="robots" ...> and <meta name="googlebot" ...>
    tag and checks the content value for a "noindex" token (or "none",
    which means noindex + nofollow). "index, follow" is fine and is
    not flagged. Returns (False, None) when no such tag is found.

    A page in the sitemap that says noindex is a contradiction: the
    sitemap tells Google "index this page" while the page says "do
    not index me" — Google drops it from search results and the
    sitemap entry wastes crawl budget.

    This reads the page's meta tags only — a noindex set only via
    the X-Robots-Tag HTTP response header is not seen here.
    """
    for tag in META_TAG_RE.findall(html_text or ""):
        name = META_NAME_RE.search(tag)
        if name is None or name.group(1).strip().lower() not in ("robots", "googlebot"):
            continue
        content = CONTENT_RE.search(tag)
        if content is None:
            continue
        tokens = [t.strip().lower() for t in re.split(r"[,\s]+", content.group(1)) if t.strip()]
        if "noindex" in tokens or "none" in tokens:
            return True, f'meta name="{name.group(1).strip().lower()}"'
    return False, None
# Structured data (Day 11): JSON-LD blocks in <script> tags. Zavia
# writes one block per page (BlogPosting, BreadcrumbList, and a
# @graph with Organization/WebSite), so a page can hold several.
JSONLD_RE = re.compile(
    r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.IGNORECASE | re.DOTALL,
)
# @type values that mark the article itself (Google's article
# rich-result types). A node with one of these is "the article" in
# the structured data, wherever it sits in the page.
ARTICLE_SCHEMA_TYPES = ("Article", "NewsArticle", "BlogPosting")


def _slug_of(url):
    """Last path segment of a URL (the article slug for /article/<slug>)."""
    path = urlparse(url).path.strip("/")
    return path.split("/")[-1] if path else ""


def _article_word_count(html_text):
    """Word count of the article body, or None when it cannot be found.

    Takes the text inside the page's <article> tag, strips scripts,
    styles and all other tags, unescapes HTML entities, and counts the
    words left. Returns None when the page has no <article> tag (some
    pages render differently) — then no thin-content warning is given
    rather than a wrong one.
    """
    match = ARTICLE_RE.search(html_text or "")
    if not match:
        return None
    body = SCRIPT_RE.sub(" ", match.group(1))
    body = STYLE_RE.sub(" ", body)
    body = TAG_RE.sub(" ", body)
    body = html.unescape(body)
    return len([word for word in body.split() if word.strip()])


def _h1_count(html_text):
    """How many <h1> headings the page has (a page should have exactly one)."""
    return len(H1_RE.findall(html_text or ""))


# Heading structure (Day 23): every <h1>-<h6> tag in the article
# body, in the order it appears. Only the headings inside the
# <article> tag count — the page chrome (nav, footer, "related
# articles") holds headings of its own, and they are not the
# article's structure.
HEADING_RE = re.compile(r'<h([1-6])\b[^>]*>', re.IGNORECASE)


def _heading_levels(html_text):
    """Heading levels (1-6) in the article body, in order — or None.

    Returns None when the page has no <article> tag — then no claim
    is made rather than a wrong one (same rule as the word count).
    """
    match = ARTICLE_RE.search(html_text or "")
    if not match:
        return None
    return [int(level) for level in HEADING_RE.findall(match.group(1))]


def _heading_skips(levels):
    """Skipped heading levels, e.g. ["H1 → H3", "H2 → H4"].

    A heading that jumps UP by more than one level skips a level
    (H1 straight to H3, H2 straight to H4) — poor structure:
    Google and screen readers follow headings in order, so a
    skipped level reads like a missing section. Starting at any
    level is fine (an article whose first heading is an H2 has not
    skipped anything), and going DOWN a level (H3 back to H2) is
    fine too — only an upward jump of more than one counts. Each
    skip is listed once, in the order it first appears.
    """
    skips = []
    seen = set()
    previous = None
    for level in levels or []:
        if previous is not None and level > previous + 1:
            skip = f"H{previous} → H{level}"
            if skip not in seen:
                seen.add(skip)
                skips.append(skip)
        previous = level
    return skips


# Internal links (Day 24): the other Zavia articles the article body
# links to. Internal links are how readers (and Google) move around
# the site — an article that links to nothing else is a dead end:
# a reader who finishes it has nowhere to go next, and Google gives
# the site's other pages no help from this one.
def _internal_article_links(html_text, page_url):
    """Slugs of the OTHER Zavia articles linked from the article body — or None.

    Only the links inside the <article> tag count: the nav, footer and
    "related articles" sit outside it, so only the author's own links
    are measured. A link counts when it points at /article/<slug> on
    a Zavia host (a relative link counts too — it resolves against
    the article's own URL) and the slug is not this article's own:
    a link back to the article itself is not a link onward. Links to
    tools, guides, categories and other sites do not count either
    (they are not links to another article). Duplicates are listed
    once, in the order they first appear.

    Returns None when the page has no <article> tag — then no claim
    is made rather than a wrong one (same rule as the word count).
    """
    match = ARTICLE_RE.search(html_text or "")
    if not match:
        return None
    own_path = urlparse(page_url).path.rstrip("/") or "/"
    slugs = []
    seen = set()
    for href in LINK_HREF_RE.findall(match.group(1)):
        href = (href or "").strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        absolute = urljoin(page_url, href)
        parsed = urlparse(absolute)
        if parsed.scheme not in ("http", "https"):
            continue
        if parsed.netloc and parsed.netloc not in INTERNAL_HOSTS:
            continue  # a link to another site is not an internal link
        path = parsed.path.rstrip("/") or "/"
        if not path.startswith("/article/"):
            continue  # a tool, guide, category or listing page, not an article
        if path == own_path:
            continue  # a link to this article itself is not a link onward
        slug = path.split("/article/", 1)[1].strip("/")
        if not slug or "/" in slug or slug in seen:
            continue
        seen.add(slug)
        slugs.append(slug)
    return slugs


# Generic anchor text (Day 26): the visible words on a link. Google
# reads anchor text to understand what the linked page is about — a
# link that just says "click here" tells Google (and a screen reader
# hearing the link out of context) nothing about where it goes. The
# words on the link should describe the destination instead ("our
# guide to freelancing in Pakistan"), so the link does some work for
# the page it points at. These are the words that say nothing: the
# comparison is on the text lowercased, with whitespace collapsed
# and trailing punctuation (".", "!", "?") stripped, so "Click
# Here." still counts — it is the same empty word, only louder.
GENERIC_ANCHOR_TEXTS = (
    "click here", "here", "read more", "click", "click this",
    "this", "this link", "link", "more", "read this",
    "tap here", "see here", "check this out",
)
ANCHOR_TAG_RE = re.compile(r'<a\b([^>]*)>(.*?)</a>', re.IGNORECASE | re.DOTALL)


def _generic_anchor_links(html_text):
    """Links in the article body whose visible text is generic — or None.

    Returns a list of {"href": str, "text": str} (the text as written,
    e.g. "click here"), one per distinct link, in the order they first
    appear — or None when the page has no <article> tag, so no claim
    is made rather than a wrong one (same rule as the word count).

    Only the links inside the <article> tag count: the nav, footer and
    "related articles" sit outside it, so only the author's own links
    are measured. A link whose text is only a picture (an <img> with
    no words) has no anchor text to judge, so it is skipped, and so
    are links with no text at all and links to nowhere (an anchor,
    mailto:, tel: or javascript: — their text says nothing about a
    page). A link counts whatever it points at — an internal article
    or another site — because the wasted words are the problem, not
    the destination. The same link written twice is listed once.
    """
    match = ARTICLE_RE.search(html_text or "")
    if not match:
        return None
    body = match.group(1)
    found = []
    seen = set()
    for attrs, inner in ANCHOR_TAG_RE.findall(body):
        href = HREF_RE.search(attrs or "")
        if href is None:
            continue
        href = (href.group(1) or "").strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        # The visible words: tags inside the link (a <span>, a <b>,
        # ...) are stripped and entities unescaped, so the text reads
        # the way a visitor sees it. A picture-only link leaves
        # nothing behind — it is skipped, not flagged.
        text = " ".join(html.unescape(TAG_RE.sub(" ", inner)).split())
        if not text:
            continue
        normalised = text.lower().rstrip(".!?,;:…").strip()
        if normalised not in GENERIC_ANCHOR_TEXTS:
            continue
        key = (href, normalised)
        if key in seen:
            continue
        seen.add(key)
        found.append({"href": href, "text": text})
    return found


# Placeholder / leftover draft text (Day 27): the words an author
# leaves behind when a half-finished draft goes live by mistake —
# "lorem ipsum" filler, a "coming soon" note, a bracketed "[insert
# ...]" or "[todo ...]" reminder, a "TODO:" or "FIXME" left in the
# prose. A reader (and Google) meeting one of these in a published
# article sees a page that was never finished, so it is worth
# warning about. The markers are matched on the body text
# lowercased, with whitespace collapsed, so "Lorem Ipsum" and
# "COMING SOON" count too. Each marker is listed once, in the
# order of this tuple.
PLACEHOLDER_MARKERS = (
    "lorem ipsum",
    "coming soon",
    "dummy text",
    "sample text",
    "placeholder text",
    "[insert",
    "[todo",
    "todo:",
    "fixme",
)
# Code blocks are not prose: a code sample can legitimately contain
# a TODO: comment or a "sample text" string, so the text inside
# <pre> / <code> blocks is removed before the markers are looked
# for — a draft word in code is not a draft word in the article.
PRE_BLOCK_RE = re.compile(r"<pre\b.*?</pre>", re.IGNORECASE | re.DOTALL)
CODE_BLOCK_RE = re.compile(r"<code\b.*?</code>", re.IGNORECASE | re.DOTALL)


def _placeholder_markers(html_text):
    """Leftover draft words found in the article body — or None.

    Returns a list of the markers (as written in
    PLACEHOLDER_MARKERS, e.g. "lorem ipsum") found in the article
    body, in tuple order, each listed once — or None when the page
    has no <article> tag, so no claim is made rather than a wrong
    one (same rule as the word count).

    Only the words inside the <article> tag count: the nav, footer
    and "related articles" sit outside it, so only the author's own
    words are measured. The text inside <pre> / <code> blocks is
    removed first — code samples are not prose, and a TODO: in a
    code comment is not a leftover draft word.
    """
    match = ARTICLE_RE.search(html_text or "")
    if not match:
        return None
    body = PRE_BLOCK_RE.sub(" ", match.group(1))
    body = CODE_BLOCK_RE.sub(" ", body)
    body = SCRIPT_RE.sub(" ", body)
    body = STYLE_RE.sub(" ", body)
    body = TAG_RE.sub(" ", body)
    text = " ".join(html.unescape(body).split()).lower()
    return [marker for marker in PLACEHOLDER_MARKERS if marker in text]


# Readability (Day 28): paragraphs that run on too long. A
# paragraph of 150+ words is a wall of text inside the article —
# hard to read on a phone and hard to scan, so readers (and
# Google) skim past it instead of reading it. Short paragraphs
# are the fix: break the long one into two or three, one idea per
# paragraph. The threshold is deliberately generous — a normal
# paragraph is 50-100 words — so only a real wall of text warns.
LONG_PARAGRAPH_WORDS = 150
PARAGRAPH_RE = re.compile(r"<p\b[^>]*>(.*?)</p>", re.IGNORECASE | re.DOTALL)


def _long_paragraphs(html_text):
    """Paragraphs in the article body over LONG_PARAGRAPH_WORDS words — or None.

    Returns a list of {"index": int, "words": int} (the paragraph's
    position among the article's paragraphs, 1-based, and its word
    count), longest first — or None when the page has no <article>
    tag, so no claim is made rather than a wrong one (same rule as
    the word count).

    Only the <p> tags inside the <article> tag count: the nav,
    footer and "related articles" sit outside it, so only the
    author's own paragraphs are measured. The text inside <pre> /
    <code> blocks is removed first — code samples are not prose,
    and a <p> string inside code is not a paragraph (same rule as
    the placeholder check). Tags inside a paragraph (a link, a
    <b>, ...) are stripped and entities unescaped, so the count
    reads the way a visitor sees it. A paragraph of exactly
    LONG_PARAGRAPH_WORDS words is fine — only a longer one warns.
    """
    match = ARTICLE_RE.search(html_text or "")
    if not match:
        return None
    body = PRE_BLOCK_RE.sub(" ", match.group(1))
    body = CODE_BLOCK_RE.sub(" ", body)
    body = SCRIPT_RE.sub(" ", body)
    body = STYLE_RE.sub(" ", body)
    long_paras = []
    for index, raw in enumerate(PARAGRAPH_RE.findall(body), 1):
        words = len([word for word in html.unescape(TAG_RE.sub(" ", raw)).split() if word.strip()])
        if words > LONG_PARAGRAPH_WORDS:
            long_paras.append({"index": index, "words": words})
    # Longest first — the worst paragraph is the one to fix first.
    long_paras.sort(key=lambda item: -item["words"])
    return long_paras


# Title vs H1 (Day 17): the first <h1> on the page, as text.
H1_TEXT_RE = re.compile(r'<h1\b[^>]*>(.*?)</h1>', re.IGNORECASE | re.DOTALL)
# A site-name suffix on the <title> ("... | Zavia", "... — Zavia
# Magazine"): the title carries the site name, the H1 does not, so
# the last "... | Zavia"-style segment is stripped before the two
# are compared. Only a segment that actually names Zavia is
# stripped — a title that just happens to contain a dash keeps it.
TITLE_SUFFIX_RE = re.compile(r"\s*[\|\-–—]\s*[^|\-–—]*zavia[^|\-–—]*$", re.IGNORECASE)


def _first_h1_text(html_text):
    """The text of the page's first <h1>, or "" when there is none.

    Tags inside the heading (a <span>, a link, ...) are stripped and
    HTML entities unescaped, so the text reads the way a visitor
    sees it. "" when the page has no <h1> — then no title-vs-H1
    claim is made (the missing H1 is already warned about
    separately).
    """
    match = H1_TEXT_RE.search(html_text or "")
    if not match:
        return ""
    return " ".join(html.unescape(TAG_RE.sub(" ", match.group(1))).split())


def _title_matches_h1(title, h1_text):
    """Does the page <title> say the same thing as its first <h1>?

    Google uses both to understand what the page is about, so a
    title that says something different from the H1 confuses it.
    The comparison is forgiving on purpose: the site-name suffix
    (" | Zavia") is stripped from the title first, both sides are
    lowercased with whitespace collapsed, and a match counts when
    either side contains the other — a title that adds a year or a
    guide word to the H1 ("How to X (2026 Guide)") is fine, and so
    is an H1 that adds a word to the title. Only a title and an H1
    that share nothing in common are a mismatch.
    Returns True when there is nothing to compare (no title or no
    H1) — then no claim is made either way.
    """
    title = " ".join(html.unescape(title or "").split())
    h1 = " ".join(html.unescape(h1_text or "").split())
    if not title or not h1:
        return True
    title = TITLE_SUFFIX_RE.sub("", title).strip() or title
    title = title.lower()
    h1 = h1.lower()
    return title == h1 or title in h1 or h1 in title


def _image_alt_stats(html_text):
    """(images, missing_alt) for the <img> tags in the article body.

    Returns (None, None) when the page has no <article> tag — then no
    claim is made rather than a wrong one (same rule as the word
    count). An image counts as missing alt text when it has no alt
    attribute at all, or an empty one.
    """
    match = ARTICLE_RE.search(html_text or "")
    if not match:
        return None, None
    tags = IMG_RE.findall(match.group(1))
    missing = 0
    for tag in tags:
        alt = IMG_ALT_RE.search(tag)
        if alt is None or not alt.group(1).strip():
            missing += 1
    return len(tags), missing


def _image_srcs(html_text, page_url):
    """Unique picture URLs inside the article body.

    Returns a list of absolute URLs (a relative src is resolved
    against the article's own URL), in the order they first appear.
    data: URIs (embedded pictures) and empty srcs are skipped — they
    are not links to fetch, so they cannot be broken. Returns [] when
    the page has no <article> tag (same rule as the word count).
    """
    match = ARTICLE_RE.search(html_text or "")
    if not match:
        return []
    seen = []
    seen_set = set()
    for tag in IMG_RE.findall(match.group(1)):
        src = IMG_SRC_RE.search(tag)
        if src is None:
            continue
        # HTML entities in the attribute value (e.g. &amp; in a
        # Next.js /_next/image?url=...&w=...&q=... URL) must be
        # unescaped first — a browser decodes them before fetching,
        # and fetching the raw text returns HTTP 400 (a false
        # "broken" flag — caught live on Day 14).
        value = html.unescape((src.group(1) or "").strip())
        if not value or value.startswith("data:"):
            continue
        absolute = urljoin(page_url, value)
        if absolute not in seen_set:
            seen_set.add(absolute)
            seen.append(absolute)
    return seen


def _check_image_urls(session, urls, timeout=10):
    """Fetch picture URLs (headers only) and sort them into broken /
    unchecked / oversized.

    A non-200 status is broken — the picture is gone, so readers see
    a broken image. A fetch that fails outright (timeout, DNS, ...) is
    unchecked — unknown, not broken (the same rule as the og:image
    check, so a slow picture host does not cry wolf).

    A picture that loads but weighs more than MAX_IMAGE_BYTES is
    oversized (Day 30): the size comes from the Content-Length header
    of the same headers-only fetch, so the weight is known without
    downloading the picture. A response with no Content-Length (a
    chunked reply, or a fake/test response with no headers) has an
    unknown size, so no size claim is made either way — the same
    "unknown, not flagged" rule as unchecked. A picture of exactly
    MAX_IMAGE_BYTES is fine — only a heavier one is oversized. A
    broken picture is not judged on size (it does not load at all).

    Returns (broken, unchecked, oversized) — each a list of dicts:
    broken:    [{"url": str, "status": int}, ...]
    unchecked: [{"url": str, "error": str}, ...]
    oversized: [{"url": str, "bytes": int}, ...]   (heaviest first)
    """
    broken = []
    unchecked = []
    oversized = []
    for url in urls:
        try:
            # stream=True: only the headers are read — the picture
            # itself is never downloaded, this is just a liveness
            # check, and the response is closed straight away.
            resp = session.get(url, timeout=timeout, stream=True)
            try:
                if resp.status_code != 200:
                    broken.append({"url": url, "status": resp.status_code})
                else:
                    # The weight, from the headers already in hand.
                    # getattr, not resp.headers directly: a fake/test
                    # response may carry no headers at all, and then
                    # the size is simply unknown.
                    headers = getattr(resp, "headers", None)
                    length = None
                    if headers is not None:
                        try:
                            length = headers.get("Content-Length")
                        except AttributeError:
                            length = None
                    try:
                        size = int(length) if length is not None else None
                    except (TypeError, ValueError):
                        size = None
                    if size is not None and size > MAX_IMAGE_BYTES:
                        oversized.append({"url": url, "bytes": size})
            finally:
                resp.close()
        except Exception as exc:  # network error, timeout, DNS, ...
            unchecked.append({"url": url, "error": str(exc)[:120]})
    # Heaviest first — the worst picture is the one to fix first.
    oversized.sort(key=lambda item: -item["bytes"])
    return broken, unchecked, oversized


def _schema_nodes(data):
    """Yield every dict node in one parsed JSON-LD block.

    A block is usually a single object, but Zavia also uses @graph
    (a list of nodes under one block) — walk both, so an Article
    node sitting inside a @graph is still found.
    """
    if isinstance(data, dict):
        yield data
        graph = data.get("@graph")
        if isinstance(graph, list):
            for node in graph:
                if isinstance(node, dict):
                    yield node
    elif isinstance(data, list):
        for node in data:
            if isinstance(node, dict):
                yield node


def _node_types(node):
    """The @type value(s) of a JSON-LD node, as a list of strings."""
    value = node.get("@type")
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [v for v in value if isinstance(v, str)]
    return []


def _structured_data(html_text):
    """Structured data (JSON-LD) on a page.

    Finds every <script type="application/ld+json"> block, parses it,
    and looks for an article node (Article / NewsArticle /
    BlogPosting — top level or inside an @graph). For that node it
    checks the fields Google needs for an article rich result:
    headline, datePublished, author and image.

    Returns a dict:
    {
      "jsonld_found": bool,   # any ld+json block at all
      "jsonld_blocks": int,   # blocks found
      "jsonld_invalid": int,  # blocks that did not parse as JSON
      "article_schema_found": bool,
      "article_schema_type": str|None,   # e.g. "BlogPosting"
      "schema_headline_found": bool,
      "schema_date_published_found": bool,
      "schema_author_found": bool,
      "schema_image_found": bool,
    }
    A block that does not parse is broken structured data — Google
    ignores it, so it counts as invalid, not as a missing article.
    """
    blocks = JSONLD_RE.findall(html_text or "")
    invalid = 0
    article = None
    article_type = None
    for raw in blocks:
        try:
            data = json.loads(raw)
        except ValueError:
            invalid += 1
            continue
        for node in _schema_nodes(data):
            if article is not None:
                break
            for type_name in _node_types(node):
                if type_name in ARTICLE_SCHEMA_TYPES:
                    article = node
                    article_type = type_name
                    break

    def _has(key):
        return bool(article and article.get(key))

    return {
        "jsonld_found": len(blocks) > 0,
        "jsonld_blocks": len(blocks),
        "jsonld_invalid": invalid,
        "article_schema_found": article is not None,
        "article_schema_type": article_type,
        "schema_headline_found": _has("headline"),
        "schema_date_published_found": _has("datePublished"),
        "schema_author_found": _has("author"),
        "schema_image_found": _has("image"),
    }


def check_sitemap(client=None, sample=10, timeout=15):
    """Check the sitemap and a sample of its URLs.

    Returns a dict:
    {
      "total_urls": int,
      "article_urls": int,
      "duplicate_slugs": [slug, ...],
      "checked": [{"url": str, "status": int|None, "error": str|None}, ...],
      "broken": [url, ...],   # URLs that did not return 200
      "ok": bool,
      "summary": str,
    }
    """
    client = client or ZaviaClient()
    urls = client.get_sitemap_urls()
    article_urls = [u for u in urls if "/article/" in urlparse(u).path]

    seen = {}
    duplicates = []
    for url in article_urls:
        slug = _slug_of(url)
        if slug in seen:
            if slug not in duplicates:
                duplicates.append(slug)
        else:
            seen[slug] = url

    checked = []
    broken = []
    for url in urls[:sample]:
        try:
            resp = client.session.get(url, timeout=timeout)
            status = resp.status_code
            error = None
        except Exception as exc:  # network error, timeout, DNS, ...
            status = None
            error = str(exc)[:120]
        checked.append({"url": url, "status": status, "error": error})
        if status != 200:
            broken.append(url)

    ok = not duplicates and not broken
    parts = [f"{len(urls)} URLs in sitemap ({len(article_urls)} articles)"]
    if duplicates:
        parts.append(f"{len(duplicates)} duplicate slug(s): {', '.join(duplicates)}")
    if broken:
        parts.append(f"{len(broken)} broken URL(s) in the {len(checked)} sampled")
    else:
        parts.append(f"all {len(checked)} sampled URLs returned 200")
    return {
        "total_urls": len(urls),
        "article_urls": len(article_urls),
        "duplicate_slugs": duplicates,
        "checked": checked,
        "broken": broken,
        "ok": ok,
        "summary": "; ".join(parts) + ".",
    }


def _fetch_url_with_retries(session, url, timeout, retry_delay=LIVENESS_RETRY_DELAY):
    """Fetch one URL, retrying a non-200 answer (Day 25).

    A page that 404s (or 500s, or fails to fetch) is tried again up
    to LIVENESS_ATTEMPTS times in total, with a short pause between
    tries — a single failed fetch can be a short-lived flare, not a
    dead page (see LIVENESS_ATTEMPTS above). A retry that returns 200
    means the page is alive: it is reported as "flapping", not broken.

    Returns a dict:
    {
      "url": str,
      "status": int|None,        # the FINAL fetch's status (200 when it recovered)
      "error": str|None,         # the FINAL fetch's error (None when it recovered)
      "attempts": int,           # how many fetches it took (1 when the first try worked)
      "first_status": int|None,  # what the FIRST fetch answered
      "first_error": str|None,   # what the FIRST fetch failed with
      "recovered": bool,         # True when a later fetch returned 200 after a failed first one
    }
    """
    first_status = None
    first_error = None
    status = None
    error = None
    attempts = 0
    for attempt in range(1, LIVENESS_ATTEMPTS + 1):
        attempts = attempt
        try:
            resp = session.get(url, timeout=timeout)
            status, error = resp.status_code, None
        except Exception as exc:  # network error, timeout, DNS, ...
            status, error = None, str(exc)[:120]
        if attempt == 1:
            first_status, first_error = status, error
        if status == 200:
            break
        if attempt < LIVENESS_ATTEMPTS and retry_delay:
            time.sleep(retry_delay)
    return {
        "url": url,
        "status": status,
        "error": error,
        "attempts": attempts,
        "first_status": first_status,
        "first_error": first_error,
        "recovered": status == 200 and (first_status != 200 or first_error is not None),
    }


def check_sitemap_live(client=None, timeout=10, progress=None, retry_delay=LIVENESS_RETRY_DELAY):
    """Check EVERY URL in the sitemap, not just a sample.

    check_sitemap() above only fetches the first 10 URLs — fine as a
    quick sniff, but it misses the dead pages further down the list.
    This one fetches all of them (articles, tools, guides, Quran
    pages, everything the sitemap lists) and reports every URL that
    does not return 200.

    Why it matters: when an article is lost from the database it 404s
    live, but Google still has it indexed and still sends clicks to
    it — so the sitemap quietly fills up with dead links. This sweep
    finds them all in one run, so they can be fixed (re-publish the
    article at the same slug) or removed from the sitemap.

    A 5xx here can also be a temporary database drop (Heroku Postgres
    drops for ~5-15 minutes at a time) rather than a dead page — if
    MANY URLs fail at once with 500s, wait a few minutes and run it
    again before treating them as dead.

    A page that fails the first fetch is retried (Day 25): the site
    sometimes serves a short-lived 404 for a live article (a
    cached-404 / ISR flare — 28-34 of the first 150 articles 404'd
    in one run on 7 Dec 2026, a different set in the next), so a URL
    is only called broken when it fails every attempt. A page that
    failed first but loaded on a retry is listed separately as
    "flapping" — alive, but flickering; if the same URLs flicker on
    the next run too, the flare is still happening.

    progress: optional callback called as progress(done, total) after
    each URL, so a long run can show it is still working.

    retry_delay: seconds between retries (0 in tests, so the retry
    logic runs without waiting).

    Returns a dict:
    {
      "total_urls": int,
      "checked": [{"url": str, "status": int|None, "error": str|None}, ...],
      "broken": [{"url": str, "status": int|None, "error": str|None, "attempts": int}, ...],
      "flapping": [{"url": str, "first_status": int|None, "first_error": str|None, "attempts": int}, ...],
      "ok": bool,   # True when every sitemap URL returned 200 (a flapping page is alive, so it does not fail the check)
      "summary": str,
    }
    Broken means a non-200 status (or a request that failed outright)
    on EVERY attempt. Flapping means the first fetch failed but a
    retry returned 200.
    """
    client = client or ZaviaClient()
    urls = client.get_sitemap_urls()
    checked = []
    broken = []
    flapping = []
    for i, url in enumerate(urls, 1):
        result = _fetch_url_with_retries(client.session, url, timeout, retry_delay)
        checked.append({"url": url, "status": result["status"], "error": result["error"]})
        if result["status"] != 200:
            broken.append({"url": url, "status": result["status"],
                           "error": result["error"], "attempts": result["attempts"]})
        elif result["recovered"]:
            flapping.append({"url": url, "first_status": result["first_status"],
                             "first_error": result["first_error"],
                             "attempts": result["attempts"]})
        if progress:
            progress(i, len(urls))
    ok = not broken
    if broken:
        parts = [f"Checked {len(urls)} URL(s) in the sitemap; {len(broken)} broken"]
    else:
        parts = [f"Checked {len(urls)} URL(s) in the sitemap; all returned 200"]
    if flapping:
        parts.append(f"{len(flapping)} flickered (failed first, then loaded on a retry)")
    return {
        "total_urls": len(urls),
        "checked": checked,
        "broken": broken,
        "flapping": flapping,
        "ok": ok,
        "summary": "; ".join(parts) + ".",
    }


def check_article(client, slug):
    """Check one article page.

    Besides title + canonical, this also checks the meta description
    (Google shows it in search results — a missing one means Google
    writes its own snippet) and the Open Graph title/description
    (used for Facebook/WhatsApp link previews).

    Two sharper warnings (Day 6) — these are warnings, not failures,
    because the article still loads and ranks:
    - A canonical that points at a DIFFERENT page (or a different
      site) than this article. Google then credits the wrong page.
      Either Zavia host (zaviamagazine.dev / zavia-magazine.vercel.app)
      is fine — only the path has to match this article.
    - A meta description that is too short (< 50 chars, Google has
      almost nothing to show) or too long (> 160 chars, Google cuts
      it off). Length is counted after unescaping HTML entities, so
      &#x27; counts as one character, not six.

    Two content warnings (Day 8) — also warnings, not failures:
    - No <h1> heading, or more than one. Google uses the H1 to
      understand what the page is about, and a page should have
      exactly one.
    - Thin content: fewer than 300 words in the article body (the
      text inside the page's <article> tag). A very short page may
      rank as low value. When the page has no <article> tag the word
      count cannot be measured, so no thin-content warning is given.

    Social preview image warnings (Day 10) — also warnings, not
    failures:
    - No og:image tag — Facebook/WhatsApp show the link with no
      picture. The og:image URL is also fetched: a non-200 status
      (or a request that fails outright) means the preview picture
      is broken — Zavia's images live on Vercel Blob storage, so a
      stale link 404s silently. A relative og:image URL is resolved
      against the article's own URL first.
    - No og:image:alt — screen readers cannot describe the picture.
    - No twitter:card — X falls back to a small summary card
      instead of the large-image layout.

    Structured data warnings (Day 11) — also warnings, not
    failures:
    - No JSON-LD at all — Google cannot show rich results for the
      article.
    - A JSON-LD block that does not parse as JSON — broken
      structured data, which Google ignores.
    - JSON-LD present but no Article node (Article / NewsArticle /
      BlogPosting, top level or inside an @graph) — Google cannot
      show the article as a rich result.
    - An Article node missing headline, datePublished, author or
      image — Google's article rich result needs those fields.

    Title length warnings (Day 12) — also warnings, not failures:
    - A title longer than 60 characters — Google cuts titles off
      after about 60 characters in search results, so the end of
      the title never shows.
    - A title shorter than 30 characters — it says almost nothing
      about what the article is.
    Length is counted after unescaping HTML entities, the same as
    the meta description length.

    Image alt-text warnings (Day 12) — also warnings, not failures:
    - A picture inside the article body with no alt text (or an
      empty alt attribute) — Google and screen readers cannot tell
      what the picture shows. When the page has no <article> tag
      the pictures cannot be measured, so no warning is given.

    Broken in-body images (Day 14) — also warnings, not failures:
    - A picture inside the article body whose URL does not load
      (a non-200 status) — readers see a broken image, and a page
      full of broken pictures looks abandoned. The agent fetches
      each picture's URL (headers only, the picture itself is never
      downloaded), at most 10 pictures per article — the rest are
      reported as skipped, not silently ignored.
    - A picture whose URL could not be fetched at all (timeout, DNS,
      ...) is "could not be checked", not broken — a slow picture
      host is not a broken picture. A fake/test client with no
      session cannot fetch pictures at all, so no claim is made
      either way and no warning is given.

    Noindex warnings (Day 16) — also warnings, not failures:
    - The article is in the sitemap but its page carries a
      <meta name="robots" content="noindex"> tag (or a googlebot one,
      or content="none") — the sitemap says "index this page" while
      the page says "do not index me", so Google drops it from
      search results. Fix it by removing the noindex tag, or by
      removing the article from the sitemap.

    Title vs H1 warnings (Day 17) — also warnings, not failures:
    - The <title> and the first <h1> say different things. Google
      uses both to understand what the page is about, so a title
      that promises one topic and an H1 that says another confuses
      it. The comparison is forgiving: the " | Zavia" suffix is
      stripped from the title, and either side may contain the
      other — only a title and an H1 that share nothing in common
      are a mismatch. When there is no H1, no claim is made (the
      missing H1 is already warned about above).

    Heading structure warnings (Day 23) — also warnings, not
    failures:
    - No <h2> subheadings in a long article (300+ words in the
      body): a wall of text with no sections is hard to scan, for
      readers and for Google. A short article is not nagged about
      this — it is already warned about as thin content.
    - Heading levels that skip (H1 straight to H3, H2 straight to
      H4): Google and screen readers follow headings in order, so
      a skipped level reads like a missing section. Only the
      headings inside the <article> tag are read — the page chrome
      holds headings of its own. When the page has no <article>
      tag, no heading-structure claim is made (same rule as the
      word count).

    Internal-link warnings (Day 24) — also warnings, not failures:
    - No links to other Zavia articles inside the article body:
      the article is a dead end — a reader who finishes it has
      nowhere to go next on the site, and Google gets no help
      finding the site's other pages from this one. Only the links
      inside the <article> tag count (the nav, footer and "related
      articles" sit outside it, so only the author's own links are
      measured), a link back to the article itself does not count,
      and links to tools, guides or other sites do not count
      either. When the page has no <article> tag, no claim is made
      (same rule as the word count).

    Generic anchor-text warnings (Day 26) — also warnings, not
    failures:
    - A link inside the article body whose visible text is generic
      ("click here", "here", "read more", ...): Google reads anchor
      text to understand what the linked page is about, so a
      generic word wastes the link — and a screen reader hearing
      the link out of context hears nothing useful either. The
      words on the link should describe where it goes instead.
      Only the links inside the <article> tag count, a link that
      is only a picture has no anchor text to judge, and a page
      with no <article> tag makes no claim (same rule as the word
      count). The match is case- and punctuation-insensitive, so
      "Click Here." counts too, and the same link written twice
      is listed once.

    Placeholder-text warnings (Day 27) — also warnings, not
    failures:
    - Leftover draft words in the article body ("lorem ipsum",
      "coming soon", "dummy text", "[insert ...]", "TODO:", ...):
      a published article that still says "coming soon" reads
      like a draft that went live by mistake — readers (and
      Google) see a page that was never finished. The words
      should be finished or removed instead. Only the words
      inside the <article> tag count, and the text inside <pre> /
      <code> blocks is skipped first — a code sample can
      legitimately contain a TODO: comment or a "sample text"
      string, so code is not judged as prose. A page with no
      <article> tag makes no claim (same rule as the word
      count).

    Readability warnings (Day 28) — also warnings, not
    failures:
    - A paragraph in the article body over 150 words: a wall of
      text that is hard to read on a phone and hard to scan, so
      readers (and Google) skim past it instead of reading it.
      The fix is breaking the long paragraph into two or three
      shorter ones, one idea per paragraph. Only the <p> tags
      inside the <article> tag count, and the text inside <pre> /
      <code> blocks is skipped first (code samples are not
      prose). A page with no <article> tag makes no claim (same
      rule as the word count).

    Oversized-image warnings (Day 30) — also warnings, not
    failures:
    - A picture inside the article body that weighs more than
      200 KB: readers on a phone wait for every kilobyte, and
      Google ranks fast pages higher, so a heavy cover picture
      costs readers and ranking at the same time. The fix is
      compressing or resizing the picture (a cover does not need
      to be half a megabyte to look sharp at article width).
      The size is read from the Content-Length header of the
      same headers-only fetch the broken-image check (Day 14)
      already makes, so the weight is known without downloading
      the picture. A picture whose size is unknown (no
      Content-Length header) is not judged, a broken picture is
      not judged on size, and a fake/test client with no session
      makes no claim either way — the same rules as the
      broken-image check. A picture of exactly 200 KB is fine —
      only a heavier one warns.

    Returns a dict:
    {
      "slug": str, "url": str, "status": int|None,
      "title": str, "title_found": bool,
      "title_length": int,   # chars, after unescaping entities (0 when no title)
      "h1_text": str,   # text of the first <h1> ("" when there is none)
      "title_matches_h1": bool,   # the title says the same thing as the first <h1>
      "h2_count": int|None,   # <h2> subheadings in the <article> body (None when no <article> tag)
      "heading_levels": [int, ...]|None,   # heading levels in the article body, in order (None when no <article> tag)
      "heading_skips": [str, ...],   # skipped levels, e.g. ["H1 → H3"] (empty when none)
      "internal_links": [str, ...]|None,   # slugs of the OTHER Zavia articles linked from the article body (None when no <article> tag)
      "internal_link_count": int|None,   # how many other articles the body links to (None when no <article> tag)
      "generic_anchor_links": [{"href": str, "text": str}, ...]|None,   # body links whose visible text is generic ("click here", "read more", ...) — None when no <article> tag
      "generic_anchor_count": int|None,   # how many body links use generic anchor text (None when no <article> tag)
      "placeholder_markers": [str, ...]|None,   # leftover draft words found in the article body ("lorem ipsum", "coming soon", "[insert", "todo:", ...) — None when no <article> tag
      "placeholder_count": int|None,   # how many distinct draft markers were found (None when no <article> tag)
      "long_paragraphs": [{"index": int, "words": int}, ...]|None,   # paragraphs in the article body over 150 words (position among the article's paragraphs, 1-based, and word count), longest first — None when no <article> tag
      "long_paragraph_count": int|None,   # how many paragraphs run on too long (None when no <article> tag)
      "image_count": int|None,   # <img> tags in the <article> body (None when no <article> tag)
      "images_missing_alt": int|None,   # of those, how many have no (or empty) alt text
      "image_broken": [{"url": str, "status": int}, ...],   # body pictures that do not load
      "image_unchecked": [{"url": str, "error": str}, ...],   # body pictures whose fetch failed (unknown, not broken)
      "image_oversized": [{"url": str, "bytes": int}, ...],   # body pictures over 200 KB, heaviest first (empty when no session or no <article> tag)
      "images_checked": int,   # body pictures actually fetched (0 when no session or no <article> tag)
      "images_skipped": int,   # body pictures over the MAX_BODY_IMAGES cap (not fetched)
      "canonical": str|None, "canonical_found": bool,
      "canonical_matches": bool,   # canonical path == this article's path
      "canonical_host_ok": bool,   # canonical host is a Zavia host
      "description": str, "description_found": bool,
      "description_full": str,   # full description, entities unescaped
      "description_length": int,   # chars, after unescaping entities
      "og_title_found": bool, "og_description_found": bool,
      "og_image": str,   # the og:image URL as written in the tag ("" when missing)
      "og_image_found": bool,
      "og_image_ok": bool|None,   # True when the image URL returned 200,
                                  # False when it returned something else,
                                  # None when there was no image to check,
                                  # no session to fetch it with, or the
                                  # fetch failed (unknown, not broken)
      "og_image_status": int|None,   # HTTP status of the image fetch
      "og_image_alt_found": bool,
      "twitter_card_found": bool,
      "h1_count": int,   # <h1> headings found (should be exactly 1)
      "word_count": int|None,   # words in the <article> body (None when no <article> tag)
      "jsonld_found": bool,   # any <script type="application/ld+json"> block
      "jsonld_blocks": int,   # JSON-LD blocks found
      "jsonld_invalid": int,   # blocks that did not parse as JSON
      "article_schema_found": bool,   # an Article / NewsArticle / BlogPosting node
      "article_schema_type": str|None,   # e.g. "BlogPosting"
      "schema_headline_found": bool,
      "schema_date_published_found": bool,
      "schema_author_found": bool,
      "schema_image_found": bool,
      "noindex_found": bool,   # a robots/googlebot meta tag says noindex
      "noindex_source": str|None,   # e.g. 'meta name="robots"'
      "warnings": [str, ...],   # missing description / OG tags / bad canonical / odd description length / H1 / thin content / preview image / structured data (not fatal)
      "ok": bool, "summary": str,
    }
    """
    info = client.get_article(slug)
    html_text = info.get("html") or ""
    title_found = bool(info.get("title"))
    canonical = None
    match = CANONICAL_RE.search(html_text)
    if match:
        href = HREF_RE.search(match.group(0))
        if href:
            canonical = href.group(1)
    # Canonical check: the path must be THIS article's path. The host
    # may be either Zavia host (the agent fetches via vercel.app while
    # the canonical uses zaviamagazine.dev) — a host-only difference
    # is fine, a different path or a stranger host is not.
    canonical_matches = False
    canonical_host_ok = True
    if canonical:
        parsed_canon = urlparse(canonical if "://" in canonical else urljoin(info["url"], canonical))
        article_path = urlparse(info["url"]).path.rstrip("/")
        canonical_matches = parsed_canon.path.rstrip("/") == article_path
        canonical_host_ok = not parsed_canon.netloc or parsed_canon.netloc in INTERNAL_HOSTS
    description = ""
    description_found = False
    match = DESCRIPTION_RE.search(html_text)
    if match:
        content = CONTENT_RE.search(match.group(0))
        if content:
            description = content.group(1).strip()
            description_found = bool(description)
    description_length = len(html.unescape(description)) if description_found else 0
    og_title_found = bool(OG_TITLE_RE.search(html_text))
    og_description_found = bool(OG_DESC_RE.search(html_text))
    # Social preview image (Day 10): the tag, its alt text, the X card,
    # and — when the tag is there — whether the picture URL loads.
    og_image = ""
    og_image_found = False
    match = OG_IMAGE_RE.search(html_text)
    if match:
        content = CONTENT_RE.search(match.group(0))
        if content:
            og_image = content.group(1).strip()
            og_image_found = bool(og_image)
    og_image_alt_found = bool(OG_IMAGE_ALT_RE.search(html_text))
    twitter_card_found = bool(TWITTER_CARD_RE.search(html_text))
    og_image_ok = None
    og_image_status = None
    og_image_error = None
    if og_image_found:
        # A fake/test client has no session — then the image cannot be
        # fetched, so no claim is made either way (og_image_ok stays
        # None and no warning is given). A real client always has one.
        session = getattr(client, "session", None)
        if session is not None:
            # Unescape entities first (see _image_srcs): an og:image URL
            # with &amp; in it fetches as HTTP 400 when taken raw.
            image_url = urljoin(info["url"], html.unescape(og_image))
            try:
                # stream=True: only the headers are read — the picture
                # itself is never downloaded, this is just a liveness
                # check, and the response is closed straight away.
                # 10s, not 5: the blob host is sometimes slow from
                # here, and a slow reply is not a broken picture.
                resp = session.get(image_url, timeout=10, stream=True)
                try:
                    og_image_status = resp.status_code
                    og_image_ok = resp.status_code == 200
                finally:
                    resp.close()
            except Exception as exc:  # network error, timeout, DNS, ...
                # Unknown, NOT broken: a timeout says the picture
                # could not be checked, not that it is gone. So
                # og_image_ok stays None (no false "broken" flag),
                # and the warning says so plainly.
                og_image_ok = None
                og_image_error = str(exc)[:120]
    h1_count = _h1_count(html_text)
    # Title vs H1 (Day 17): the first <h1>'s text, and whether the
    # <title> says the same thing as it.
    h1_text = _first_h1_text(html_text)
    title_matches_h1 = _title_matches_h1(info.get("title") or "", h1_text)
    word_count = _article_word_count(html_text)
    # Heading structure (Day 23): the heading levels inside the
    # article body, in order, and any level that is skipped.
    heading_levels = _heading_levels(html_text)
    h2_count = heading_levels.count(2) if heading_levels is not None else None
    heading_skips = _heading_skips(heading_levels)
    # Internal links (Day 24): the other Zavia articles linked from
    # inside the article body. None when there is no <article> tag —
    # then no claim is made (same rule as the word count).
    internal_links = _internal_article_links(html_text, info["url"])
    internal_link_count = len(internal_links) if internal_links is not None else None
    # Generic anchor text (Day 26): the links in the article body
    # that just say "click here" / "read more" / "here". None when
    # there is no <article> tag — then no claim is made (same rule
    # as the word count).
    generic_anchor_links = _generic_anchor_links(html_text)
    generic_anchor_count = len(generic_anchor_links) if generic_anchor_links is not None else None
    # Placeholder / leftover draft text (Day 27): "lorem ipsum",
    # "coming soon", "[insert ...]", "TODO:" and the like in the
    # article body. None when there is no <article> tag — then no
    # claim is made (same rule as the word count).
    placeholder_markers = _placeholder_markers(html_text)
    placeholder_count = len(placeholder_markers) if placeholder_markers is not None else None
    # Readability (Day 28): paragraphs in the article body that
    # run on too long. None when there is no <article> tag — then
    # no claim is made (same rule as the word count).
    long_paragraphs = _long_paragraphs(html_text)
    long_paragraph_count = len(long_paragraphs) if long_paragraphs is not None else None
    schema = _structured_data(html_text)
    # Noindex (Day 16): a robots/googlebot meta tag saying noindex.
    noindex_found, noindex_source = _robots_meta_noindex(html_text)
    # Title length (Day 12): counted after unescaping entities, so
    # &#x27; counts as one character, not six — same as the meta
    # description length. 0 when there is no title to measure.
    title_length = len(html.unescape(info.get("title") or "")) if title_found else 0
    image_count, images_missing_alt = _image_alt_stats(html_text)
    # Broken in-body images (Day 14): fetch each picture's URL in the
    # article body (headers only). A fake/test client has no session —
    # then the pictures cannot be fetched, so no claim is made either
    # way (image_broken / image_unchecked / image_oversized stay empty
    # and no warning is given). A real client always has one. The
    # oversized list (Day 30) comes from the same fetch: the
    # Content-Length header says how heavy each picture is.
    image_srcs = _image_srcs(html_text, info["url"])
    images_skipped = max(0, len(image_srcs) - MAX_BODY_IMAGES)
    image_broken = []
    image_unchecked = []
    image_oversized = []
    images_checked = 0
    session = getattr(client, "session", None)
    if session is not None and info["status"] == 200 and image_srcs:
        image_broken, image_unchecked, image_oversized = _check_image_urls(session, image_srcs[:MAX_BODY_IMAGES])
        images_checked = min(len(image_srcs), MAX_BODY_IMAGES)
    warnings = []
    if info["status"] == 200:
        if canonical is not None:
            if not canonical_host_ok:
                warnings.append(f"canonical points to a different site ({urlparse(canonical).netloc}) — it should be zaviamagazine.dev")
            elif not canonical_matches:
                warnings.append(f"canonical points to a different page ({canonical}) — it should be this article's own URL")
        if not description_found:
            warnings.append("no meta description (Google will write its own snippet)")
        elif description_length < 50:
            warnings.append(f"meta description is very short ({description_length} chars) — aim for 50-160")
        elif description_length > 160:
            warnings.append(f"meta description is long ({description_length} chars) — Google truncates it after ~160")
        # Title length (Day 12): Google shows about 60 characters of
        # a title in search results; a longer title gets cut off.
        if title_found:
            if title_length > TITLE_MAX_CHARS:
                warnings.append(f"title is long ({title_length} chars) — Google cuts titles off after ~{TITLE_MAX_CHARS}")
            elif title_length < TITLE_MIN_CHARS:
                warnings.append(f"title is very short ({title_length} chars) — aim for {TITLE_MIN_CHARS}-{TITLE_MAX_CHARS}")
        if not og_title_found or not og_description_found:
            warnings.append("missing Open Graph tags (link previews on Facebook/WhatsApp will look plain)")
        if not og_image_found:
            warnings.append("no og:image (Facebook/WhatsApp link previews will show no picture)")
        elif og_image_ok is False:
            warnings.append(f"og:image does not load (HTTP {og_image_status}) — link previews will show no picture")
        elif og_image_ok is None and og_image_error is not None:
            # Checked but unreachable (timeout, DNS, ...). og_image_error
            # is only set when a fetch was attempted, so a fake/test
            # client with no session gives no warning here.
            warnings.append(f"og:image could not be checked ({og_image_error}) — could not confirm the preview picture loads")
        if og_image_found and not og_image_alt_found:
            warnings.append("no og:image:alt (screen readers cannot describe the preview picture)")
        if not twitter_card_found:
            warnings.append("no twitter:card (X link previews fall back to a small summary card)")
        # Image alt text (Day 12): pictures in the article body with
        # no alt text. image_count is None when the page has no
        # <article> tag — then nothing is claimed, so no warning.
        if image_count is not None and images_missing_alt:
            plural = "image" if images_missing_alt == 1 else "images"
            warnings.append(f"{images_missing_alt} {plural} in the article have no alt text — Google and screen readers cannot tell what they show")
        # Broken in-body images (Day 14): a picture that does not load
        # shows readers a broken image. Unchecked pictures (fetch
        # failed outright) warn that they could not be checked — no
        # false "broken" flag. Pictures over the cap are reported as
        # skipped, not silently ignored.
        if image_broken:
            count = len(image_broken)
            plural = "image" if count == 1 else "images"
            verb = "does" if count == 1 else "do"
            shown = ", ".join(b["url"] for b in image_broken[:3])
            extra = f" (+{count - 3} more)" if count > 3 else ""
            warnings.append(f"{count} {plural} in the article {verb} not load ({shown}{extra}) — readers see a broken picture")
        if image_unchecked:
            count = len(image_unchecked)
            plural = "image" if count == 1 else "images"
            warnings.append(f"{count} {plural} in the article could not be checked — could not confirm the picture loads")
        if images_skipped:
            plural = "image" if images_skipped == 1 else "images"
            warnings.append(f"{images_skipped} more {plural} in the article were not checked (over the {MAX_BODY_IMAGES}-picture cap)")
        # Oversized in-body images (Day 30): a picture over 200 KB
        # makes the page slow on a phone, and Google ranks fast
        # pages higher. The warning names the heaviest pictures
        # and their sizes, so the fix is obvious — compress or
        # resize the picture.
        if image_oversized:
            count = len(image_oversized)
            plural = "image" if count == 1 else "images"
            verb = "is" if count == 1 else "are"
            shown = ", ".join(
                f"{item['url']} ({item['bytes'] // 1024} KB)"
                for item in image_oversized[:3])
            extra = f" (+{count - 3} more)" if count > 3 else ""
            warnings.append(f"{count} {plural} in the article {verb} very heavy ({shown}{extra}) — heavy pictures make the page slow on a phone and Google ranks fast pages higher; compress or resize the picture")
        if h1_count == 0:
            warnings.append("no <h1> heading — Google uses the H1 to understand what the page is about")
        elif h1_count > 1:
            warnings.append(f"{h1_count} <h1> headings — a page should have exactly one")
        # Title vs H1 (Day 17): the title and the first H1 should
        # say the same thing — Google uses both to understand what
        # the page is about. Only checked when both exist (a missing
        # H1 is already warned about above, and a missing title
        # fails the check outright — _title_matches_h1() makes no
        # claim when either side is empty).
        if title_found and h1_count >= 1 and not title_matches_h1:
            # The title from get_article() is the raw <title> text,
            # so unescape it here — &#x27; should read as ' in the
            # warning, the same way it is counted in title_length.
            shown_title = html.unescape(info.get("title") or "").strip()
            if len(shown_title) > 60:
                shown_title = shown_title[:60] + "..."
            shown_h1 = h1_text
            if len(shown_h1) > 60:
                shown_h1 = shown_h1[:60] + "..."
            warnings.append(f"title and H1 say different things (title: \"{shown_title}\"; H1: \"{shown_h1}\") — Google uses both to understand what the page is about; make them match")
        if word_count is not None and word_count < THIN_CONTENT_WORDS:
            warnings.append(f"thin content — only {word_count} words in the article body (aim for 300+)")
        # Heading structure (Day 23): subheadings + skipped levels.
        # Only when the article body was found (heading_levels is
        # None without an <article> tag — then no claim is made).
        # A short article is not nagged about subheadings: it is
        # already warned about as thin content above.
        if heading_levels is not None:
            if h2_count == 0 and word_count is not None and word_count >= THIN_CONTENT_WORDS:
                warnings.append("no <h2> subheadings — a long article with no subheadings is a wall of text; break it up with H2 sections so readers (and Google) can scan it")
            if heading_skips:
                shown = ", ".join(heading_skips)
                warnings.append(f"heading levels skip ({shown}) — use headings in order (H1, then H2, then H3) so Google and screen readers can follow the structure")
        # Internal links (Day 24): an article that links to no other
        # Zavia article is a dead end — a reader who finishes it has
        # nowhere to go next on the site. Only when the article body
        # was found (internal_links is None without an <article> tag
        # — then no claim is made).
        if internal_links is not None and not internal_links:
            warnings.append("no links to other Zavia articles in the article body — add a link to a related article so readers (and Google) can find more of the site")
        # Generic anchor text (Day 26): a link that just says "click
        # here" or "read more" tells Google nothing about the page
        # it points at. Only when the article body was found
        # (generic_anchor_links is None without an <article> tag —
        # then no claim is made). The warning shows up to 3 of the
        # generic words, so the fix is obvious — reword the link to
        # describe where it goes.
        if generic_anchor_links:
            count = len(generic_anchor_links)
            plural = "link" if count == 1 else "links"
            shown = ", ".join(f"\"{item['text']}\"" for item in generic_anchor_links[:3])
            extra = f" (+{count - 3} more)" if count > 3 else ""
            warnings.append(f"{count} {plural} in the article use generic anchor text ({shown}{extra}) — Google reads anchor text to understand the linked page; use words that describe where the link goes")
        # Placeholder / leftover draft text (Day 27): a published
        # article that still says "lorem ipsum" or "coming soon"
        # reads like a draft that went live by mistake. Only when
        # the article body was found (placeholder_markers is None
        # without an <article> tag — then no claim is made). The
        # warning names the markers found, so the fix is obvious —
        # finish the section or remove the leftover words.
        if placeholder_markers:
            count = len(placeholder_markers)
            shown = ", ".join(f"\"{marker}\"" for marker in placeholder_markers)
            warnings.append(f"the article contains leftover draft text ({shown}) — it reads like a draft that went live by mistake; finish the section or remove the leftover words")
        # Readability (Day 28): a paragraph over 150 words is a
        # wall of text — hard to read on a phone and hard to scan.
        # Only when the article body was found (long_paragraphs is
        # None without an <article> tag — then no claim is made).
        # The warning names the longest paragraphs and their word
        # counts, so the fix is obvious — break the long paragraph
        # into two or three shorter ones.
        if long_paragraphs:
            count = len(long_paragraphs)
            plural = "paragraph" if count == 1 else "paragraphs"
            shown = ", ".join(f"paragraph {item['index']} ({item['words']} words)" for item in long_paragraphs[:3])
            extra = f" (+{count - 3} more)" if count > 3 else ""
            warnings.append(f"{count} {plural} in the article are very long ({shown}{extra}) — long paragraphs are hard to read on a phone; break them into shorter ones so readers (and Google) can scan the article")
        # Structured data (Day 11): JSON-LD with an Article node.
        if not schema["jsonld_found"]:
            warnings.append("no structured data (JSON-LD) — Google cannot show rich results for this article")
        else:
            if schema["jsonld_invalid"]:
                warnings.append(f"structured data is broken ({schema['jsonld_invalid']} invalid JSON-LD block(s)) — Google ignores broken structured data")
            if not schema["article_schema_found"]:
                warnings.append("no Article structured data (Article / NewsArticle / BlogPosting) — Google cannot show this article as a rich result")
            else:
                missing_fields = []
                if not schema["schema_headline_found"]:
                    missing_fields.append("headline")
                if not schema["schema_date_published_found"]:
                    missing_fields.append("datePublished")
                if not schema["schema_author_found"]:
                    missing_fields.append("author")
                if not schema["schema_image_found"]:
                    missing_fields.append("image")
                if missing_fields:
                    warnings.append(f"structured data is missing {', '.join(missing_fields)} — Google's article rich result needs these")
        # Noindex (Day 16): the article is in the sitemap, so it
        # should be indexed — a noindex tag tells Google to drop it
        # from search results. A warning, not a failure: the article
        # loads, it just never ranks.
        if noindex_found:
            warnings.append(f"this article tells Google not to index it ({noindex_source} says noindex) — Google will drop it from search results; remove the noindex tag, or remove the article from the sitemap")
    ok = info["status"] == 200 and title_found and canonical is not None
    if info["status"] == 404:
        summary = f"Article '{slug}' is a 404 (not found)."
    elif not title_found:
        summary = f"Article '{slug}' loaded (HTTP {info['status']}) but has no <title>."
    elif canonical is None:
        summary = f"Article '{slug}' loaded but has no canonical link."
    else:
        summary = f"Article '{slug}' OK — title present, canonical: {canonical}."
    if warnings:
        summary += " Warning: " + "; ".join(warnings) + "."
    return {
        "slug": slug,
        "url": info["url"],
        "status": info["status"],
        "title": info.get("title", ""),
        "title_found": title_found,
        "title_length": title_length,
        "h1_text": h1_text,
        "title_matches_h1": title_matches_h1,
        "h2_count": h2_count,
        "heading_levels": heading_levels,
        "heading_skips": heading_skips,
        "internal_links": internal_links,
        "internal_link_count": internal_link_count,
        "generic_anchor_links": generic_anchor_links,
        "generic_anchor_count": generic_anchor_count,
        "placeholder_markers": placeholder_markers,
        "placeholder_count": placeholder_count,
        "long_paragraphs": long_paragraphs,
        "long_paragraph_count": long_paragraph_count,
        "image_count": image_count,
        "images_missing_alt": images_missing_alt,
        "image_broken": image_broken,
        "image_unchecked": image_unchecked,
        "image_oversized": image_oversized,
        "images_checked": images_checked,
        "images_skipped": images_skipped,
        "canonical": canonical,
        "canonical_found": canonical is not None,
        "canonical_matches": canonical_matches,
        "canonical_host_ok": canonical_host_ok,
        "description": description[:160],
        "description_full": html.unescape(description).strip() if description_found else "",
        "description_found": description_found,
        "description_length": description_length,
        "og_title_found": og_title_found,
        "og_description_found": og_description_found,
        "og_image": og_image,
        "og_image_found": og_image_found,
        "og_image_ok": og_image_ok,
        "og_image_status": og_image_status,
        "og_image_alt_found": og_image_alt_found,
        "twitter_card_found": twitter_card_found,
        "h1_count": h1_count,
        "word_count": word_count,
        "jsonld_found": schema["jsonld_found"],
        "jsonld_blocks": schema["jsonld_blocks"],
        "jsonld_invalid": schema["jsonld_invalid"],
        "article_schema_found": schema["article_schema_found"],
        "article_schema_type": schema["article_schema_type"],
        "schema_headline_found": schema["schema_headline_found"],
        "schema_date_published_found": schema["schema_date_published_found"],
        "schema_author_found": schema["schema_author_found"],
        "schema_image_found": schema["schema_image_found"],
        "noindex_found": noindex_found,
        "noindex_source": noindex_source,
        "warnings": warnings,
        "ok": ok,
        "summary": summary,
    }


def _normalise_meta(value):
    """One comparable form of a title / description: entities unescaped,
    whitespace collapsed, lowercased. So 'Foo  Bar' and 'foo bar' count
    as the same text, while genuinely different texts stay different."""
    return " ".join(html.unescape(value or "").split()).lower()


def find_duplicate_meta(results):
    """Find titles / meta descriptions shared by more than one article.

    Google treats a shared title or description as a sign of thin or
    duplicate content: two articles get the same title/snippet in
    search results, so neither stands out. Each article needs its own.

    results: check_article() dicts (from check_articles or
    check_sitemap_seo — no extra requests, the pages are already
    fetched). Empty titles / descriptions are skipped — a missing
    description is already warned about per article, it is not a
    duplicate. Comparison is on the FULL description
    (description_full), not the 160-char display cut, so two long
    descriptions that only share their first 160 chars are not
    flagged.

    Returns a dict:
    {
      "duplicate_titles": [{"key": str, "value": str, "slugs": [str, ...]}, ...],
      "duplicate_descriptions": [{"key": str, "value": str, "slugs": [str, ...]}, ...],
    }
    `key` is the normalised text (stable across runs — the audit
    report uses it for its issue keys); `value` is the text as first
    seen, for display; `slugs` lists every article sharing it.
    """
    titles = {}
    descriptions = {}
    for result in results:
        slug = result.get("slug") or ""
        if not slug:
            continue
        title_key = _normalise_meta(result.get("title") or "")
        if title_key:
            group = titles.setdefault(title_key, {"key": title_key, "value": (result.get("title") or "").strip(), "slugs": []})
            group["slugs"].append(slug)
        desc_key = _normalise_meta(result.get("description_full") or result.get("description") or "")
        if desc_key:
            group = descriptions.setdefault(desc_key, {"key": desc_key, "value": (result.get("description_full") or result.get("description") or "").strip(), "slugs": []})
            group["slugs"].append(slug)
    # Most-shared first, then alphabetically — deterministic order.
    dup_titles = sorted(
        (g for g in titles.values() if len(g["slugs"]) > 1),
        key=lambda g: (-len(g["slugs"]), g["key"]),
    )
    dup_descs = sorted(
        (g for g in descriptions.values() if len(g["slugs"]) > 1),
        key=lambda g: (-len(g["slugs"]), g["key"]),
    )
    return {"duplicate_titles": dup_titles, "duplicate_descriptions": dup_descs}


def _failed_result(slug, exc):
    """A check_article-shaped dict for an article that could not be checked."""
    return {
        "slug": slug, "url": "", "status": None, "title": "",
        "title_found": False, "title_length": 0,
        "h1_text": "", "title_matches_h1": True,
        "h2_count": None, "heading_levels": None, "heading_skips": [],
        "long_paragraphs": None, "long_paragraph_count": None,
        "image_count": None, "images_missing_alt": None,
        "image_broken": [], "image_unchecked": [], "image_oversized": [],
        "images_checked": 0, "images_skipped": 0,
        "canonical": None,
        "canonical_found": False, "canonical_matches": False,
        "canonical_host_ok": True, "description": "",
        "description_full": "",
        "description_found": False, "description_length": 0,
        "og_title_found": False,
        "og_description_found": False,
        "og_image": "",
        "og_image_found": False,
        "og_image_ok": None,
        "og_image_status": None,
        "og_image_alt_found": False,
        "twitter_card_found": False,
        "h1_count": 0,
        "word_count": None,
        "jsonld_found": False,
        "jsonld_blocks": 0,
        "jsonld_invalid": 0,
        "article_schema_found": False,
        "article_schema_type": None,
        "schema_headline_found": False,
        "schema_date_published_found": False,
        "schema_author_found": False,
        "schema_image_found": False,
        "noindex_found": False,
        "noindex_source": None,
        "warnings": [], "ok": False,
        "summary": f"Article '{slug}' could not be checked: {exc}",
    }


def check_articles(client, slugs):
    """Check several article slugs at once (bulk SEO check).

    slugs: list of slug strings (empty entries ignored).
    Returns a dict:
    {
      "results": [check_article(...) dict, ...],
      "checked": int, "failed": int, "warned": int,
      "duplicate_titles": [{"key", "value", "slugs"}, ...],
      "duplicate_descriptions": [{"key", "value", "slugs"}, ...],
      "ok": bool,   # True only when every article passed title+canonical
      "summary": str,
    }
    A missing meta description or OG tag is a warning, not a failure —
    the article still loads and ranks, it just looks worse in search
    results and link previews. Duplicate titles / descriptions are
    reported as groups (see find_duplicate_meta) — they are warnings
    too, and do not change `ok`.
    """
    results = []
    for slug in slugs:
        slug = (slug or "").strip().strip("/")
        if not slug:
            continue
        try:
            results.append(check_article(client, slug))
        except ZaviaError as exc:
            results.append(_failed_result(slug, exc))
    failed = [r for r in results if not r["ok"]]
    warned = [r for r in results if r["ok"] and r["warnings"]]
    duplicates = find_duplicate_meta(results)
    ok = not failed
    parts = [f"Checked {len(results)} article(s)"]
    if failed:
        parts.append(f"{len(failed)} failed: " + ", ".join(r["slug"] for r in failed))
    if warned:
        parts.append(f"{len(warned)} with warnings: " + ", ".join(r["slug"] for r in warned))
    if duplicates["duplicate_titles"]:
        parts.append(f"{len(duplicates['duplicate_titles'])} duplicate title(s)")
    if duplicates["duplicate_descriptions"]:
        parts.append(f"{len(duplicates['duplicate_descriptions'])} duplicate meta description(s)")
    if not failed and not warned and not duplicates["duplicate_titles"] and not duplicates["duplicate_descriptions"]:
        parts.append("all OK — titles, canonicals, meta descriptions and OG tags present")
    return {
        "results": results,
        "checked": len(results),
        "failed": len(failed),
        "warned": len(warned),
        "duplicate_titles": duplicates["duplicate_titles"],
        "duplicate_descriptions": duplicates["duplicate_descriptions"],
        "ok": ok,
        "summary": "; ".join(parts) + ".",
    }


def check_sitemap_seo(client=None, limit=150, progress=None):
    """Check SEO tags on EVERY article in the sitemap.

    Same per-article checks as check_articles (title, canonical, meta
    description, OG tags, preview image, H1 count, article word count,
    structured data, title-vs-H1, heading structure, internal links,
    generic anchor text, placeholder text, long paragraphs), but the slugs come from the sitemap itself — no list to type.
    A weekly sweep: it catches the articles Uzair forgot to check one by one.
    catches the articles Uzair forgot to check one by one.

    limit: max articles to check (the sitemap holds ~70 articles; the
    cap keeps a bad day quick). progress: optional callback called as
    progress(done, total) after each article.

    Returns a dict:
    {
      "results": [check_article(...) dict, ...],
      "checked": int, "failed": int, "warned": int,
      "failed_slugs": [slug, ...], "warned_slugs": [slug, ...],
      "duplicate_titles": [{"key", "value", "slugs"}, ...],
      "duplicate_descriptions": [{"key", "value", "slugs"}, ...],
      "ok": bool,   # True only when no article failed title/canonical
      "summary": str,
    }
    """
    client = client or ZaviaClient()
    urls = client.get_sitemap_urls()
    article_urls = [u for u in urls if "/article/" in urlparse(u).path]
    slugs = []
    seen = set()
    for url in article_urls:
        slug = _slug_of(url)
        if slug and slug not in seen:
            seen.add(slug)
            slugs.append(slug)
    slugs = slugs[:limit]
    results = []
    for i, slug in enumerate(slugs, 1):
        try:
            results.append(check_article(client, slug))
        except ZaviaError as exc:
            results.append(_failed_result(slug, exc))
        if progress:
            progress(i, len(slugs))
    failed = [r for r in results if not r["ok"]]
    warned = [r for r in results if r["ok"] and r["warnings"]]
    duplicates = find_duplicate_meta(results)
    ok = not failed
    parts = [f"Checked {len(results)} article(s) from the sitemap"]
    if failed:
        parts.append(f"{len(failed)} failed: " + ", ".join(r["slug"] for r in failed))
    if warned:
        parts.append(f"{len(warned)} with warnings: " + ", ".join(r["slug"] for r in warned))
    if duplicates["duplicate_titles"]:
        parts.append(f"{len(duplicates['duplicate_titles'])} duplicate title(s)")
    if duplicates["duplicate_descriptions"]:
        parts.append(f"{len(duplicates['duplicate_descriptions'])} duplicate meta description(s)")
    if not failed and not warned and not duplicates["duplicate_titles"] and not duplicates["duplicate_descriptions"]:
        parts.append("all OK — titles, canonicals, meta descriptions and OG tags present")
    return {
        "results": results,
        "checked": len(results),
        "failed": len(failed),
        "warned": len(warned),
        "failed_slugs": [r["slug"] for r in failed],
        "warned_slugs": [r["slug"] for r in warned],
        "duplicate_titles": duplicates["duplicate_titles"],
        "duplicate_descriptions": duplicates["duplicate_descriptions"],
        "ok": ok,
        "summary": "; ".join(parts) + ".",
    }


def check_page(client, url, timeout=10):
    """Check one NON-article page for the SEO basics.

    Articles are covered by check_article(); this one covers the rest
    of the site — the tools pages, the games, the guides, the Quran
    pages and the homepage. The 27 Nov SEO review found game pages
    with no meta description (7 of 11) and wrong H1 counts (Shadow
    Ops had 5, Tetris and Brick Breaker had 0) — none of that showed
    up in the article checks, because these pages are not articles.

    Same rules as check_article(), minus the article-only checks (no
    word count — these pages have no <article> body to measure — no
    structured-data Article node, no preview image, no body pictures):
    - Title present and 30-60 chars (Google cuts longer titles off).
    - Meta description present and 50-160 chars (Google truncates
      longer ones, and writes its own snippet when there is none).
    - Exactly one <h1> heading.
    - Canonical present, pointing at this page's own path on a Zavia
      host (either host is fine — only the path has to match).
    - No noindex tag: a page in the sitemap that tells Google not to
      index it (a <meta name="robots" content="noindex"> tag) never
      ranks — remove the tag, or remove the page from the sitemap.
    - The title says the same thing as the first <h1> (Day 17):
      Google uses both to understand what the page is about, so a
      title that promises one topic and an H1 that says another
      confuses it. Forgiving on purpose — the " | Zavia" suffix is
      stripped from the title, and either side may contain the
      other — only a title and an H1 that share nothing in common
      are a mismatch.

    A non-200 status, a missing title or a missing canonical is a
    failure (ok False, exit 1); everything else is a warning — the
    page loads, it just looks worse in search results. A page that
    could not be fetched at all (timeout, DNS, ...) is a failure
    too, and says so plainly instead of pretending it was checked.

    Returns a dict:
    {
      "url": str, "path": str, "status": int|None,
      "title": str, "title_found": bool, "title_length": int,
      "h1_text": str,   # text of the first <h1> ("" when there is none)
      "title_matches_h1": bool,   # the title says the same thing as the first <h1>
      "canonical": str|None, "canonical_found": bool,
      "canonical_matches": bool, "canonical_host_ok": bool,
      "description": str, "description_full": str,
      "description_found": bool, "description_length": int,
      "h1_count": int,
      "noindex_found": bool,   # a robots/googlebot meta tag says noindex
      "noindex_source": str|None,   # e.g. 'meta name="robots"'
      "warnings": [str, ...],
      "ok": bool, "summary": str,
    }
    """
    path = urlparse(url).path.rstrip("/") or "/"
    try:
        # Plain session GET (no client retries — a page that needs
        # three attempts is slow enough to count as broken, and a
        # retry would hide a flapping database).
        resp = client.session.get(url, timeout=timeout)
        status, html_text = resp.status_code, resp.text
    except Exception as exc:  # network error, timeout, DNS, ...
        return {
            "url": url, "path": path, "status": None,
            "title": "", "title_found": False, "title_length": 0,
            "h1_text": "", "title_matches_h1": True,
            "canonical": None, "canonical_found": False,
            "canonical_matches": False, "canonical_host_ok": True,
            "description": "", "description_full": "",
            "description_found": False, "description_length": 0,
            "h1_count": 0, "noindex_found": False, "noindex_source": None,
            "warnings": [], "ok": False,
            "summary": f"Page {url} could not be checked: {str(exc)[:120]}",
        }
    title = ""
    title_found = False
    match = TITLE_TAG_RE.search(html_text or "")
    if match:
        # Strip any tags inside the title (there should not be any)
        # and unescape entities, so &#x27; counts as one character.
        title = html.unescape(TAG_RE.sub(" ", match.group(1))).strip()
        title_found = bool(title)
    title_length = len(title) if title_found else 0
    canonical = None
    match = CANONICAL_RE.search(html_text or "")
    if match:
        href = HREF_RE.search(match.group(0))
        if href:
            canonical = href.group(1)
    canonical_matches = False
    canonical_host_ok = True
    if canonical:
        parsed_canon = urlparse(canonical if "://" in canonical else urljoin(url, canonical))
        canonical_matches = parsed_canon.path.rstrip("/") == path
        canonical_host_ok = not parsed_canon.netloc or parsed_canon.netloc in INTERNAL_HOSTS
    description = ""
    description_found = False
    match = DESCRIPTION_RE.search(html_text or "")
    if match:
        content = CONTENT_RE.search(match.group(0))
        if content:
            description = content.group(1).strip()
            description_found = bool(description)
    description_length = len(html.unescape(description)) if description_found else 0
    h1_count = _h1_count(html_text or "")
    # Title vs H1 (Day 17): the first <h1>'s text, and whether the
    # <title> says the same thing as it.
    h1_text = _first_h1_text(html_text or "")
    title_matches_h1 = _title_matches_h1(title, h1_text)
    # Noindex (Day 16): a robots/googlebot meta tag saying noindex.
    noindex_found, noindex_source = _robots_meta_noindex(html_text or "")
    warnings = []
    if status == 200:
        if canonical is not None:
            if not canonical_host_ok:
                warnings.append(f"canonical points to a different site ({urlparse(canonical).netloc}) — it should be zaviamagazine.dev")
            elif not canonical_matches:
                warnings.append(f"canonical points to a different page ({canonical}) — it should be this page's own URL")
        if not description_found:
            warnings.append("no meta description (Google will write its own snippet)")
        elif description_length < 50:
            warnings.append(f"meta description is very short ({description_length} chars) — aim for 50-160")
        elif description_length > 160:
            warnings.append(f"meta description is long ({description_length} chars) — Google truncates it after ~160")
        if title_found:
            if title_length > TITLE_MAX_CHARS:
                warnings.append(f"title is long ({title_length} chars) — Google cuts titles off after ~{TITLE_MAX_CHARS}")
            elif title_length < TITLE_MIN_CHARS:
                warnings.append(f"title is very short ({title_length} chars) — aim for {TITLE_MIN_CHARS}-{TITLE_MAX_CHARS}")
        if h1_count == 0:
            warnings.append("no <h1> heading — Google uses the H1 to understand what the page is about")
        elif h1_count > 1:
            warnings.append(f"{h1_count} <h1> headings — a page should have exactly one")
        # Title vs H1 (Day 17): the title and the first H1 should
        # say the same thing — Google uses both to understand what
        # the page is about. Only checked when both exist (a missing
        # H1 is already warned about above, and a missing title
        # fails the check outright — _title_matches_h1() makes no
        # claim when either side is empty).
        if title_found and h1_count >= 1 and not title_matches_h1:
            shown_title = title
            if len(shown_title) > 60:
                shown_title = shown_title[:60] + "..."
            shown_h1 = h1_text
            if len(shown_h1) > 60:
                shown_h1 = shown_h1[:60] + "..."
            warnings.append(f"title and H1 say different things (title: \"{shown_title}\"; H1: \"{shown_h1}\") — Google uses both to understand what the page is about; make them match")
        # Noindex (Day 16): the page is in the sitemap, so it should
        # be indexed — a noindex tag tells Google to drop it from
        # search results. A warning, not a failure: the page loads,
        # it just never ranks.
        if noindex_found:
            warnings.append(f"this page tells Google not to index it ({noindex_source} says noindex) — Google will drop it from search results; remove the noindex tag, or remove the page from the sitemap")
    ok = status == 200 and title_found and canonical is not None
    if status == 404:
        summary = f"Page {url} is a 404 (not found)."
    elif status != 200:
        summary = f"Page {url} returned HTTP {status}."
    elif not title_found:
        summary = f"Page {url} loaded (HTTP {status}) but has no <title>."
    elif canonical is None:
        summary = f"Page {url} loaded but has no canonical link."
    else:
        summary = f"Page {url} OK — title present, canonical: {canonical}."
    if warnings:
        summary += " Warning: " + "; ".join(warnings) + "."
    return {
        "url": url,
        "path": path,
        "status": status,
        "title": title,
        "title_found": title_found,
        "title_length": title_length,
        "h1_text": h1_text,
        "title_matches_h1": title_matches_h1,
        "canonical": canonical,
        "canonical_found": canonical is not None,
        "canonical_matches": canonical_matches,
        "canonical_host_ok": canonical_host_ok,
        "description": description[:160],
        "description_full": html.unescape(description).strip() if description_found else "",
        "description_found": description_found,
        "description_length": description_length,
        "h1_count": h1_count,
        "noindex_found": noindex_found,
        "noindex_source": noindex_source,
        "warnings": warnings,
        "ok": ok,
        "summary": summary,
    }


def _failed_page_result(url, exc):
    """A check_page-shaped dict for a page that could not be checked."""
    path = urlparse(url).path.rstrip("/") or "/"
    return {
        "url": url, "path": path, "status": None,
        "title": "", "title_found": False, "title_length": 0,
        "h1_text": "", "title_matches_h1": True,
        "canonical": None, "canonical_found": False,
        "canonical_matches": False, "canonical_host_ok": True,
        "description": "", "description_full": "",
        "description_found": False, "description_length": 0,
        "h1_count": 0, "noindex_found": False, "noindex_source": None,
        "warnings": [], "ok": False,
        "summary": f"Page {url} could not be checked: {exc}",
    }


def check_sitemap_pages(client=None, limit=250, progress=None):
    """Check SEO basics on EVERY non-article URL in the sitemap.

    Same per-page checks as check_page (title, title length, meta
    description, H1 count, canonical, title-vs-H1), but the URLs come from the
    sitemap itself — no list to type. Article URLs are skipped (they
    are check_article()'s job); everything else is checked: the
    tools pages, the games, the guides, the Quran pages, the hubs
    and the homepage.

    limit: max pages to check (the sitemap holds ~115 non-article
    URLs; the cap keeps a bad day quick). progress: optional
    callback called as progress(done, total) after each page.

    Returns a dict:
    {
      "results": [check_page(...) dict, ...],
      "checked": int, "failed": int, "warned": int,
      "failed_urls": [str, ...], "warned_urls": [str, ...],
      "ok": bool,   # True only when no page failed title/canonical
      "summary": str,
    }
    A missing meta description or a wrong H1 count is a warning, not
    a failure — the page still loads, it just looks worse in search
    results. A 404, a missing title or a missing canonical is a
    failure (exit 1).
    """
    client = client or ZaviaClient()
    urls = client.get_sitemap_urls()
    page_urls = []
    seen = set()
    for url in urls:
        if "/article/" in urlparse(url).path:
            continue  # articles are check_article()'s job
        if url not in seen:
            seen.add(url)
            page_urls.append(url)
    page_urls = page_urls[:limit]
    results = []
    for i, url in enumerate(page_urls, 1):
        try:
            results.append(check_page(client, url))
        except ZaviaError as exc:
            results.append(_failed_page_result(url, exc))
        if progress:
            progress(i, len(page_urls))
    failed = [r for r in results if not r["ok"]]
    warned = [r for r in results if r["ok"] and r["warnings"]]
    ok = not failed
    parts = [f"Checked {len(results)} non-article page(s) from the sitemap"]
    if failed:
        parts.append(f"{len(failed)} failed: " + ", ".join(r["url"] for r in failed))
    if warned:
        parts.append(f"{len(warned)} with warnings: " + ", ".join(r["url"] for r in warned))
    if not failed and not warned:
        parts.append("all OK — titles, canonicals, meta descriptions and H1 counts present")
    return {
        "results": results,
        "checked": len(results),
        "failed": len(failed),
        "warned": len(warned),
        "failed_urls": [r["url"] for r in failed],
        "warned_urls": [r["url"] for r in warned],
        "ok": ok,
        "summary": "; ".join(parts) + ".",
    }


def check_sitemap_noindex(client=None, limit=400, timeout=10, progress=None):
    """Check EVERY URL in the sitemap for a noindex tag.

    A page listed in the sitemap tells Google "index this page" —
    but if the page itself carries a <meta name="robots"
    content="noindex"> tag (or a googlebot one, or content="none"),
    Google drops it from search results and the sitemap entry just
    wastes crawl budget. That contradiction is usually an accident:
    a page that was noindexed while it was a draft, then published
    without removing the tag.

    Only pages that return 200 are checked for the tag. A page that
    returns something else is skipped, not flagged — its noindex
    tag, if any, does not matter (the page is already broken or
    redirected, and the liveness check reports that). A page whose
    fetch fails outright (timeout, DNS, ...) is "unchecked" — its
    noindex status is unknown, not noindexed (the same rule as the
    og:image and broken-image checks, so a slow page does not cry
    wolf).

    limit: max URLs to check (the sitemap holds ~300 URLs; the cap
    keeps a bad day quick). progress: optional callback called as
    progress(done, total) after each URL.

    Returns a dict:
    {
      "total_urls": int,
      "checked": [{"url": str, "noindex_found": bool, "noindex_source": str|None}, ...],
      "noindexed": [{"url": str, "source": str}, ...],   # 200 pages that say noindex
      "skipped": [{"url": str, "status": int}, ...],   # non-200 pages (not checked for the tag)
      "unchecked": [{"url": str, "error": str}, ...],   # fetch failed (unknown, not noindex)
      "ok": bool,   # True when no sitemap URL carries a noindex tag
      "summary": str,
    }
    """
    client = client or ZaviaClient()
    urls = client.get_sitemap_urls()
    urls = urls[:limit]
    checked = []
    noindexed = []
    skipped = []
    unchecked = []
    for i, url in enumerate(urls, 1):
        try:
            # Plain session GET (no client retries — a URL that needs
            # three attempts is slow enough to count as broken anyway,
            # and a retry would hide a flapping database).
            resp = client.session.get(url, timeout=timeout)
            status, html_text = resp.status_code, resp.text
        except Exception as exc:  # network error, timeout, DNS, ...
            unchecked.append({"url": url, "error": str(exc)[:120]})
            if progress:
                progress(i, len(urls))
            continue
        if status != 200:
            # A 404 (or redirect, or 500) page's noindex tag, if any,
            # does not matter — the page is already broken, and the
            # liveness check is the one that reports it.
            skipped.append({"url": url, "status": status})
            if progress:
                progress(i, len(urls))
            continue
        found, source = _robots_meta_noindex(html_text)
        checked.append({"url": url, "noindex_found": found, "noindex_source": source})
        if found:
            noindexed.append({"url": url, "source": source})
        if progress:
            progress(i, len(urls))
    ok = not noindexed
    if noindexed:
        parts = [f"Checked {len(urls)} URL(s) in the sitemap; {len(noindexed)} tell Google not to index them"]
    else:
        parts = [f"Checked {len(urls)} URL(s) in the sitemap; none tells Google not to index it"]
    if skipped:
        parts.append(f"{len(skipped)} skipped (did not return 200)")
    if unchecked:
        parts.append(f"{len(unchecked)} could not be checked")
    return {
        "total_urls": len(urls),
        "checked": checked,
        "noindexed": noindexed,
        "skipped": skipped,
        "unchecked": unchecked,
        "ok": ok,
        "summary": "; ".join(parts) + ".",
    }


def check_sitemap_coverage(client=None, timeout=10, progress=None):
    """Sitemap coverage: articles the live site links to but the sitemap misses.

    The sitemap is how Google discovers Zavia's pages — an article
    that is live and linked from the homepage or a category page but
    NOT in the sitemap may never get indexed. That happens when an
    article is published but the sitemap has not picked it up yet
    (Vercel deploys take ~30 minutes), or when an article is lost
    from the sitemap after a database problem while the page itself
    still loads.

    Listing pages: the homepage ("/") plus every /category/* page
    listed in the sitemap. Each is fetched, its internal /article/
    links are collected, and those links are compared with the
    article URLs in the sitemap. Only the first page of each listing
    is checked — an article on page 2 of a category is not seen
    here. The homepage shows the newest articles, so a
    just-published article still shows up.

    Comparison is by path only ("/article/my-slug"), so a link
    written on the vercel.app host still matches a sitemap entry on
    zaviamagazine.dev. A listing page that returns a non-200 status
    is skipped (its links cannot be seen), and one whose fetch fails
    outright (timeout, DNS, ...) is "unchecked" — unknown, not
    missing (the same rule as the noindex and og:image checks, so a
    slow page does not cry wolf).

    progress: optional callback called as progress(done, total) after
    each listing page.

    Returns a dict:
    {
      "total_sitemap_articles": int,
      "listing_pages": [{"url": str, "status": int|None, "articles_found": int}, ...],
      "linked_articles": int,   # unique article paths found on the listing pages
      "missing": [{"url": str, "found_on": [str, ...]}, ...],
                # articles linked live but not in the sitemap; found_on
                # lists the listing pages that link to them
      "skipped": [{"url": str, "status": int}, ...],   # non-200 listing pages
      "unchecked": [{"url": str, "error": str}, ...],   # listing pages whose fetch failed
      "ok": bool,   # True when no linked article is missing from the sitemap
      "summary": str,
    }
    A missing article is a warning, not a failure — the article
    loads and ranks, Google just may not discover it through the
    sitemap. Fix it by waiting for the next deploy (a fresh publish
    takes ~30 minutes to reach the sitemap) or, if it is still
    missing after that, by re-publishing the article at the same slug.
    """
    client = client or ZaviaClient()
    urls = client.get_sitemap_urls()
    sitemap_host = urlparse(urls[0]).netloc if urls else "zaviamagazine.dev"
    article_paths = set()
    for url in urls:
        if "/article/" in urlparse(url).path:
            article_paths.add(urlparse(url).path.rstrip("/") or "/")
    # Listing pages: the homepage + every category page the sitemap
    # lists. (Tools, games, guides and Quran pages do not list
    # articles, so they are not listing pages.)
    listing_urls = []
    seen = set()
    for url in urls:
        path = urlparse(url).path.rstrip("/") or "/"
        if path == "/" or path.startswith("/category/"):
            if url not in seen:
                seen.add(url)
                listing_urls.append(url)
    # The homepage may not be in the sitemap on a bad day — check it
    # anyway, since it is the page that shows the newest articles.
    # Compare by path, not by URL string: the sitemap lists the
    # homepage on zaviamagazine.dev while the client's base URL is
    # the vercel.app host — the same page on two hosts must not be
    # fetched twice.
    homepage_url = client.base_url + "/"
    homepage_in_sitemap = any(
        (urlparse(u).path.rstrip("/") or "/") == "/" for u in urls)
    if not homepage_in_sitemap:
        listing_urls.insert(0, homepage_url)
    missing = {}  # path -> {"url": str, "found_on": [str, ...]}
    listing_pages = []
    skipped = []
    unchecked = []
    linked = set()
    for i, page_url in enumerate(listing_urls, 1):
        try:
            # Plain session GET (no client retries — a listing page
            # that needs three attempts is slow enough to count as
            # unchecked, and a retry would hide a flapping database).
            resp = client.session.get(page_url, timeout=timeout)
            status, html_text = resp.status_code, resp.text
        except Exception as exc:  # network error, timeout, DNS, ...
            unchecked.append({"url": page_url, "error": str(exc)[:120]})
            if progress:
                progress(i, len(listing_urls))
            continue
        if status != 200:
            # A broken listing page's links cannot be seen — its
            # articles are unknown, not missing (the liveness check
            # is the one that reports the broken page).
            skipped.append({"url": page_url, "status": status})
            if progress:
                progress(i, len(listing_urls))
            continue
        found = 0
        for link in _internal_page_links(html_text, page_url):
            path = urlparse(link).path.rstrip("/") or "/"
            if "/article/" not in path:
                continue
            found += 1
            linked.add(path)
            if path not in article_paths:
                entry = missing.setdefault(
                    path, {"url": f"https://{sitemap_host}{path}", "found_on": []})
                if page_url not in entry["found_on"]:
                    entry["found_on"].append(page_url)
        listing_pages.append({"url": page_url, "status": status, "articles_found": found})
        if progress:
            progress(i, len(listing_urls))
    missing_list = [missing[path] for path in sorted(missing)]
    ok = not missing_list
    parts = [f"Checked {len(listing_urls)} listing page(s) "
             f"(homepage + {max(0, len(listing_urls) - 1)} category page(s)) — "
             f"{len(linked)} article link(s) found"]
    if missing_list:
        parts.append(f"{len(missing_list)} missing from the sitemap: "
                     + ", ".join(m["url"] for m in missing_list))
    else:
        parts.append("all of them in the sitemap")
    if skipped:
        parts.append(f"{len(skipped)} listing page(s) skipped (did not return 200)")
    if unchecked:
        parts.append(f"{len(unchecked)} listing page(s) could not be checked")
    return {
        "total_sitemap_articles": len(article_paths),
        "listing_pages": listing_pages,
        "linked_articles": len(linked),
        "missing": missing_list,
        "skipped": skipped,
        "unchecked": unchecked,
        "ok": ok,
        "summary": "; ".join(parts) + ".",
    }


def find_junk_articles(client=None):
    """Find test / junk articles that need deleting.

    Two sources:
    (a) Sitemap scan — a slug looks like junk when it contains one of these
        markers: "please-ignore", "test-article", "lorem", "asdf", "xxx",
        "delete-me". NOTE: a bare "test" or "draft" is deliberately NOT a
        marker — it matches real content (cricket "Test" matches, sports
        drafts, "latest", "contest"), so it would cry wolf.
    (b) Known test slugs — the two test articles are live (HTTP 200) but no
        longer in the sitemap, so a sitemap-only scan misses them. These are
        checked directly by URL: 200 = still live, 404 = cleaned up.
    Test articles hurt SEO (thin pages Google can index) and look
    unprofessional, so this reports them for cleanup. Deleting is a manual
    admin-panel step — this function only FINDS them, it never deletes anything.

    Returns a dict:
    {
      "total_articles": int,
      "junk": [{"slug": str, "url": str, "marker": str, "source": str}, ...],
      "ok": bool,   # True when no junk found
      "summary": str,
    }
    """
    client = client or ZaviaClient()
    urls = client.get_sitemap_urls()
    article_urls = [u for u in urls if "/article/" in urlparse(u).path]
    markers = ("please-ignore", "test-article", "lorem", "asdf", "xxx", "delete-me")
    junk = []
    seen = set()
    for url in article_urls:
        slug = _slug_of(url)
        lowered = slug.lower()
        for marker in markers:
            if marker in lowered:
                junk.append({"slug": slug, "url": url, "marker": marker, "source": "sitemap"})
                seen.add(slug)
                break
    # (b) Known test slugs, checked live (they are not in the sitemap any more).
    for slug in KNOWN_JUNK_SLUGS:
        if slug in seen:
            continue
        info = client.get_article(slug)
        if info["status"] == 200:
            junk.append({"slug": slug, "url": info["url"], "marker": "known test article", "source": "live check"})
            seen.add(slug)
    if junk:
        summary = (
            f"Found {len(junk)} junk/test article(s) still live — "
            "delete them in the admin panel (zaviamagazine.dev/admin → Articles tab)."
        )
    else:
        summary = "No junk/test articles found. Clean!"
    return {
        "total_articles": len(article_urls),
        "junk": junk,
        "ok": not junk,
        "summary": summary,
    }


# Test articles that are live but no longer appear in the sitemap, so the
# sitemap scan alone would miss them. Remove a slug here once it is deleted
# (it will then 404 and the live check will stop reporting it).
KNOWN_JUNK_SLUGS = (
    "test-article-please-ignore-two",
    "test-article-please-ignore-three",
)


def check_article_by_slug(slug, client=None):
    """Convenience wrapper that builds a client when none is given."""
    return check_article(client or ZaviaClient(), slug)


def _internal_page_links(html, page_url):
    """Pull the internal PAGE links out of a page's HTML.

    Keeps: relative links ("/article/...", "/guides/...") and absolute
    links to Zavia's own hosts. Drops: anchors (#...), mailto:/tel:/
    javascript:, links to other sites, API routes, /_next/ chunks and
    asset files (images, scripts, stylesheets, PDFs). Returns a list of
    unique absolute URLs, in the order they first appear.
    """
    seen = []
    seen_set = set()
    for href in LINK_HREF_RE.findall(html or ""):
        href = (href or "").strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        absolute = urljoin(page_url, href)
        parsed = urlparse(absolute)
        if parsed.scheme not in ("http", "https"):
            continue
        if parsed.netloc and parsed.netloc not in INTERNAL_HOSTS:
            continue  # external link — not this scan's job
        path = parsed.path or "/"
        lowered = path.lower()
        if lowered.startswith(SKIP_PREFIXES):
            continue
        if any(lowered.endswith(ext) for ext in SKIP_EXTENSIONS):
            continue
        # Drop the #fragment — two links to the same page are one check.
        clean = f"{parsed.scheme}://{parsed.netloc}{path}"
        if parsed.query:
            clean += "?" + parsed.query
        if clean not in seen_set:
            seen_set.add(clean)
            seen.append(clean)
    return seen


def check_links(client=None, slug=None, max_links=60, timeout=10):
    """Scan one page's internal links and report the broken ones.

    slug: an article slug to scan, or None to scan the homepage.
    Only internal page links are checked (see _internal_page_links);
    at most max_links are fetched so a link-heavy page stays quick.

    Returns a dict:
    {
      "page_url": str, "page_status": int|None,
      "links": [{"url": str, "status": int|None, "error": str|None}, ...],
      "broken": [{"url": str, "status": int|None, "error": str|None}, ...],
      "checked": int, "skipped": int,   # skipped = found but over max_links
      "ok": bool,   # True when the page loaded AND no link is broken
      "summary": str,
    }
    Broken means a non-200 status or a request that failed outright.
    """
    client = client or ZaviaClient()
    if slug:
        info = client.get_article(slug)
        page_url, page_status, html = info["url"], info["status"], info.get("html") or ""
    else:
        page_url = client.base_url + "/"
        try:
            resp = client.session.get(page_url, timeout=timeout)
            page_status, html = resp.status_code, resp.text
        except Exception as exc:  # network error, timeout, DNS, ...
            return {
                "page_url": page_url, "page_status": None, "links": [],
                "broken": [], "checked": 0, "skipped": 0, "ok": False,
                "summary": f"Homepage could not be loaded: {str(exc)[:120]}",
            }
    if page_status != 200:
        return {
            "page_url": page_url, "page_status": page_status, "links": [],
            "broken": [], "checked": 0, "skipped": 0, "ok": False,
            "summary": f"Page {page_url} returned HTTP {page_status} — cannot scan its links.",
        }
    urls = _internal_page_links(html, page_url)
    to_check, skipped = urls[:max_links], max(0, len(urls) - max_links)
    links = []
    broken = []
    for url in to_check:
        try:
            # Plain session GET (no client retries — a link that needs
            # three attempts is slow enough to count as broken anyway).
            resp = client.session.get(url, timeout=timeout)
            status, error = resp.status_code, None
        except Exception as exc:
            status, error = None, str(exc)[:120]
        links.append({"url": url, "status": status, "error": error})
        if status != 200:
            broken.append({"url": url, "status": status, "error": error})
    ok = not broken
    parts = [f"Scanned {len(links)} internal link(s) on {page_url}"]
    if broken:
        parts.append(f"{len(broken)} broken: " + ", ".join(b["url"] for b in broken))
    else:
        parts.append("all returned 200")
    if skipped:
        parts.append(f"{skipped} more link(s) skipped (over the {max_links} cap)")
    return {
        "page_url": page_url, "page_status": page_status, "links": links,
        "broken": broken, "checked": len(links), "skipped": skipped,
        "ok": ok, "summary": "; ".join(parts) + ".",
    }


# ---------------------------------------------------------------- redirects
# (Day 21): the links that REDIRECT. check_links() above follows
# redirects silently (requests follows them by default), so a link
# that 301s to a renamed slug looks "OK" in the broken-link scan —
# the agent was blind to redirects. A redirect still works, but it
# costs Google an extra hop, and it usually means the link still
# points at an old slug that was renamed: the fix is updating the
# link to the final URL. This check fetches each internal link with
# redirects switched OFF, so a 301/302 shows up with the address it
# points at instead of being followed quietly.
#
# Classification:
# - 2xx: the link loads directly — fine, no hop.
# - 3xx with a Location header: a redirect — listed with the target
#   (a relative Location, e.g. "/tools/x/", is resolved against the
#   link itself, so it reads as the full URL). A redirect to the
#   same page (a trailing-slash hop, /tools/x -> /tools/x/) is still
#   listed: it is one hop Google does not need, even though the
#   page loads. A 3xx with no Location header is listed too, with
#   location None — the link redirects, but to nowhere readable.
# - 3xx that only changes the HOST (zavia-magazine.vercel.app ->
#   zaviamagazine.dev, same path) is the site's own domain redirect,
#   not a stale link: the agent fetches the homepage on vercel.app
#   (the custom domain sometimes returns HTTP 000 from some
#   networks — see client.py), so every relative link resolves to
#   vercel.app and 308s to zaviamagazine.dev. Those are listed
#   separately as "host redirects" and do NOT fail the check — there
#   is no link to fix, the site serves the same pages on both hosts
#   and redirects between them on purpose. Only a redirect that
#   changes the PATH (an old slug) is the actionable finding.
# - 4xx/5xx: broken — the link does not load at all (the same
#   finding as check_links, listed here too so this check does not
#   hide it).
# - Fetch failed outright (timeout, DNS, ...): "unchecked" —
#   unknown, not broken (the same rule as the other checks, so a
#   slow page does not cry wolf).


def _same_path(url_a, url_b):
    """Do two URLs point at the same page (same path + query)?

    The path is compared without a trailing slash, so /tools and
    /tools/ count as the same page — a trailing-slash hop is not a
    renamed slug, it is the same address written two ways.
    """
    parsed_a = urlparse(url_a)
    parsed_b = urlparse(url_b)
    return (parsed_a.path.rstrip("/") == parsed_b.path.rstrip("/")
            and parsed_a.query == parsed_b.query)


def _cross_zavia_host(url_a, url_b):
    """Do two URLs sit on different Zavia hosts?

    True for vercel.app -> zaviamagazine.dev (and the other way) —
    the site's two hosts. A redirect to a host that is not Zavia's
    at all is not a host redirect: it leaves the site, so it is
    reported as an ordinary redirect.
    """
    host_a = urlparse(url_a).netloc
    host_b = urlparse(url_b).netloc
    return host_a != host_b and host_a in INTERNAL_HOSTS and host_b in INTERNAL_HOSTS


def check_redirects(client=None, slug=None, max_links=60, timeout=10):
    """Scan one page's internal links and report the ones that redirect.

    slug: an article slug to scan, or None to scan the homepage.
    Only internal page links are checked (see _internal_page_links);
    at most max_links are fetched so a link-heavy page stays quick.

    Returns a dict:
    {
      "page_url": str, "page_status": int|None,
      "links": [{"url": str, "status": int|None, "error": str|None,
                 "location": str|None, "note": str}, ...],
      "redirects": [{"url": str, "status": int, "location": str|None}, ...],
                # redirects that change the PATH (an old slug) — the actionable finding
      "host_redirects": [{"url": str, "status": int, "location": str|None}, ...],
                # redirects that only change the host (vercel.app ->
                # zaviamagazine.dev, same path) — the site's own domain
                # redirect, not a stale link; listed, but not a failure
      "broken": [{"url": str, "status": int|None, "error": str|None}, ...],
      "unchecked": [{"url": str, "error": str}, ...],   # fetch failed — unknown, not broken
      "checked": int, "skipped": int,   # skipped = found but over max_links
      "ok": bool,   # True when the page loaded AND no link redirects to a different path or is broken
      "summary": str,
    }
    A redirect is a warning, not a failure — the link still works,
    it just costs an extra hop (and usually points at an old slug).
    Fix it by updating the link to the final URL (menu 4 /
    --update): the article then links straight to the page Google
    should credit. Only a path-changing redirect or a broken link
    changes `ok` (exit 1) — a host redirect or an unchecked link
    does not.
    """
    client = client or ZaviaClient()
    if slug:
        info = client.get_article(slug)
        page_url, page_status, html = info["url"], info["status"], info.get("html") or ""
    else:
        page_url = client.base_url + "/"
        try:
            resp = client.session.get(page_url, timeout=timeout)
            page_status, html = resp.status_code, resp.text
        except Exception as exc:  # network error, timeout, DNS, ...
            return {
                "page_url": page_url, "page_status": None, "links": [],
                "redirects": [], "host_redirects": [], "broken": [], "unchecked": [],
                "checked": 0, "skipped": 0, "ok": False,
                "summary": f"Homepage could not be loaded: {str(exc)[:120]}",
            }
    if page_status != 200:
        return {
            "page_url": page_url, "page_status": page_status, "links": [],
            "redirects": [], "host_redirects": [], "broken": [], "unchecked": [],
            "checked": 0, "skipped": 0, "ok": False,
            "summary": f"Page {page_url} returned HTTP {page_status} — cannot scan its links.",
        }
    urls = _internal_page_links(html, page_url)
    to_check, skipped = urls[:max_links], max(0, len(urls) - max_links)
    links = []
    redirects = []
    host_redirects = []
    broken = []
    unchecked = []
    # A fake/test client has no session — then the links cannot be
    # fetched, so no claim is made either way (every link is
    # unchecked). A real client always has one.
    session = getattr(client, "session", None)
    for url in to_check:
        if session is None:
            links.append({"url": url, "status": None, "error": "no HTTP session — could not check",
                          "location": None, "note": "unchecked"})
            unchecked.append({"url": url, "error": "no HTTP session — could not check"})
            continue
        try:
            # allow_redirects=False: the point of this check. With
            # redirects on, a 301 looks like a 200 and the redirect
            # is invisible — that is exactly what check_links does.
            # stream=True: only the headers are read — the page
            # itself is never downloaded, this is just a status
            # check, and the response is closed straight away.
            resp = session.get(url, timeout=timeout, stream=True, allow_redirects=False)
            try:
                status = resp.status_code
                # A relative Location ("/tools/x/") is resolved
                # against the link itself, so it reads as the full
                # URL — the same rule as the link extraction above.
                location = resp.headers.get("Location") if hasattr(resp, "headers") else None
                if location:
                    location = urljoin(url, location)
            finally:
                resp.close()
            if 200 <= status < 300:
                note = "ok"
            elif 300 <= status < 400:
                # A redirect that only changes the host (vercel.app
                # -> zaviamagazine.dev, same path) is the site's own
                # domain redirect, not a stale link — listed
                # separately, and it does not fail the check. A
                # redirect that changes the path is the actionable
                # finding: the link still points at an old slug.
                if location and _same_path(url, location) and _cross_zavia_host(url, location):
                    note = "host-redirect"
                    host_redirects.append({"url": url, "status": status, "location": location})
                else:
                    note = "redirect"
                    redirects.append({"url": url, "status": status, "location": location})
            else:
                note = "broken"
                broken.append({"url": url, "status": status, "error": None})
            links.append({"url": url, "status": status, "error": None,
                          "location": location if note in ("redirect", "host-redirect") else None, "note": note})
        except Exception as exc:  # network error, timeout, DNS, ...
            links.append({"url": url, "status": None, "error": str(exc)[:120],
                          "location": None, "note": "unchecked"})
            unchecked.append({"url": url, "error": str(exc)[:120]})
    ok = not redirects and not broken
    parts = [f"Scanned {len(links)} internal link(s) on {page_url}"]
    if redirects:
        shown = ", ".join(f"{r['url']} -> {r['location'] or '(no Location)'}" for r in redirects[:5])
        extra = f" (+{len(redirects) - 5} more)" if len(redirects) > 5 else ""
        parts.append(f"{len(redirects)} redirect(s): {shown}{extra}")
    else:
        parts.append("none redirect")
    if host_redirects:
        parts.append(f"{len(host_redirects)} host redirect(s) (vercel.app -> zaviamagazine.dev — the site's own domain redirect, not a stale link)")
    if broken:
        parts.append(f"{len(broken)} broken: " + ", ".join(b["url"] for b in broken))
    if unchecked:
        parts.append(f"{len(unchecked)} could not be checked")
    if skipped:
        parts.append(f"{skipped} more link(s) skipped (over the {max_links} cap)")
    return {
        "page_url": page_url, "page_status": page_status, "links": links,
        "redirects": redirects, "host_redirects": host_redirects,
        "broken": broken, "unchecked": unchecked,
        "checked": len(links), "skipped": skipped,
        "ok": ok, "summary": "; ".join(parts) + ".",
    }


# ---------------------------------------------------------------- external links
# (Day 19): the links that LEAVE the site. check_links() above only
# checks internal links — it deliberately drops every link to another
# site — so a source link in an article that 404s (a course page that
# moved, a tool that shut down) went unnoticed. A dead outbound link
# sends readers nowhere and tells Google the page is not looked after.
#
# Two rules keep this honest instead of crying wolf:
# - The check sends a browser-like User-Agent. Many sites answer 403
#   to the default python-requests one, and a 403 from a site that
#   blocks bots is not a broken link — it is a link that could not
#   be verified. The same goes for 401 (a login wall), 429 (rate
#   limit) and 999 (LinkedIn's bot-block status): those are
#   "blocked", not broken.
# - Only the links inside the article body (<article> tag) are
#   checked. The page chrome (nav, footer) is full of social links
#   (Facebook, Instagram, X, LinkedIn) that almost always block bots
#   — checking them would fill every run with "blocked" noise about
#   links Uzair never wrote. A page with no <article> tag (the
#   homepage) falls back to the whole page.
EXTERNAL_UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"}
# Statuses that mean "the site refused to answer a bot" rather than
# "this link is dead" — unknown, not broken (see above). 999 is
# LinkedIn's bot-block status: it answers 999 to automated requests
# instead of the profile page, so a LinkedIn link is never "broken"
# on a 999 — it just could not be verified.
BLOCKED_STATUSES = (401, 403, 429, 999)
# Dead for good: 404 (gone) and 410 (gone on purpose). Other 4xx/5xx
# are broken too — the link does not load.
# Asset files are not links to check (a link to a .js file is a
# script, not a reference); a .pdf IS checked — a linked guide that
# moved is exactly the kind of dead reference this finds.
EXTERNAL_SKIP_EXTENSIONS = (".js", ".css", ".png", ".jpg", ".jpeg", ".webp", ".svg", ".ico", ".woff", ".woff2", ".xml")
# Share buttons, not references: Zavia renders its share buttons
# (Facebook / X / WhatsApp / LinkedIn ...) INSIDE the <article>
# tag, so the body scope alone does not keep them out. They are the
# same four links on every article and they are not the article's
# sources — checking them would fill every run with the same noise.
# (host substring, path prefix) — a link matches when its host
# contains the first part and its path starts with the second.
SHARE_LINK_PATTERNS = (
    ("facebook.com", "/sharer/"),
    ("twitter.com", "/intent/"),
    ("x.com", "/intent/"),
    ("wa.me", "/"),
    ("linkedin.com", "/sharing/share-offsite/"),
    ("t.me", "/share/"),
    ("telegram.me", "/share/"),
    ("pinterest.com", "/pin/create/"),
    ("reddit.com", "/submit"),
)
MAX_EXTERNAL_LINKS = 40


def _external_links(html_text, page_url):
    """Pull the EXTERNAL links out of a page's HTML.

    Only links inside the article body (<article> tag) when the page
    has one — the nav/footer social links are not the article's
    references (see the note above). A page with no <article> tag
    falls back to the whole page.

    Keeps: http(s) links to hosts that are not Zavia's own. Drops:
    anchors (#...), mailto:/tel:/javascript:, relative links (they
    are internal by definition), asset files, share-button links
    (Facebook/X/WhatsApp/LinkedIn share endpoints — they are the same
    buttons on every article, not the article's sources), and Zavia's
    own hosts.
    Returns a list of unique absolute URLs, in the order they first
    appear. HTML entities in the href (&amp; in a query string) are
    unescaped first — a browser decodes them before fetching, and
    fetching the raw text can return HTTP 400 (the same trap as the
    Day 14 picture URLs).
    """
    body = html_text or ""
    match = ARTICLE_RE.search(body)
    if match:
        body = match.group(1)
    seen = []
    seen_set = set()
    for href in LINK_HREF_RE.findall(body):
        href = (href or "").strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        # Unescape entities before resolving (see the note above).
        href = html.unescape(href)
        absolute = urljoin(page_url, href)
        parsed = urlparse(absolute)
        if parsed.scheme not in ("http", "https"):
            continue
        if not parsed.netloc or parsed.netloc in INTERNAL_HOSTS:
            continue  # internal link — check_links()'s job, not this one
        lowered = (parsed.path or "/").lower()
        if any(lowered.endswith(ext) for ext in EXTERNAL_SKIP_EXTENSIONS):
            continue
        # Share buttons (see SHARE_LINK_PATTERNS above) — the same
        # buttons on every article, not the article's sources.
        if any(host_part in parsed.netloc and lowered.startswith(path_prefix)
               for host_part, path_prefix in SHARE_LINK_PATTERNS):
            continue
        # Drop the #fragment — two links to the same page are one check.
        clean = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
        if parsed.query:
            clean += "?" + parsed.query
        if clean not in seen_set:
            seen_set.add(clean)
            seen.append(clean)
    return seen


def check_external_links(client=None, slug=None, max_links=MAX_EXTERNAL_LINKS, timeout=10):
    """Scan one page's EXTERNAL links and report the broken ones.

    slug: an article slug to scan, or None to scan the homepage.
    Only links to other sites inside the article body are checked
    (see _external_links); at most max_links are fetched so a
    link-heavy page stays quick.

    Classification (see the note above — a bot-blocked site is not a
    broken link):
    - 2xx: the link loads — OK.
    - 404 / 410 / other 4xx / 5xx: broken — the page is gone.
    - 401 / 403 / 429 / 999: "blocked" — the site refused to answer a
      bot (login wall, bot block, rate limit, LinkedIn's 999).
      Unknown, not broken.
    - Fetch failed outright (timeout, DNS, ...): "unchecked" —
      unknown, not broken (the same rule as the og:image and
      broken-image checks).

    Returns a dict:
    {
      "page_url": str, "page_status": int|None,
      "links": [{"url": str, "status": int|None, "error": str|None, "note": str}, ...],
      "broken": [{"url": str, "status": int|None, "error": str|None}, ...],
      "blocked": [{"url": str, "status": int}, ...],   # 401/403/429 — could not verify
      "unchecked": [{"url": str, "error": str}, ...],   # fetch failed — unknown, not broken
      "checked": int, "skipped": int,   # skipped = found but over max_links
      "ok": bool,   # True when the page loaded AND no link is broken
      "summary": str,
    }
    Blocked and unchecked links do not change `ok` — only a broken
    link fails the check (exit 1).
    """
    client = client or ZaviaClient()
    if slug:
        info = client.get_article(slug)
        page_url, page_status, html_text = info["url"], info["status"], info.get("html") or ""
    else:
        page_url = client.base_url + "/"
        try:
            resp = client.session.get(page_url, timeout=timeout)
            page_status, html_text = resp.status_code, resp.text
        except Exception as exc:  # network error, timeout, DNS, ...
            return {
                "page_url": page_url, "page_status": None, "links": [],
                "broken": [], "blocked": [], "unchecked": [],
                "checked": 0, "skipped": 0, "ok": False,
                "summary": f"Homepage could not be loaded: {str(exc)[:120]}",
            }
    if page_status != 200:
        return {
            "page_url": page_url, "page_status": page_status, "links": [],
            "broken": [], "blocked": [], "unchecked": [],
            "checked": 0, "skipped": 0, "ok": False,
            "summary": f"Page {page_url} returned HTTP {page_status} — cannot scan its links.",
        }
    urls = _external_links(html_text, page_url)
    to_check, skipped = urls[:max_links], max(0, len(urls) - max_links)
    links = []
    broken = []
    blocked = []
    unchecked = []
    # A fake/test client has no session — then the links cannot be
    # fetched, so no claim is made either way (every link is
    # unchecked, and no warning is given beyond that). A real client
    # always has one.
    session = getattr(client, "session", None)
    for url in to_check:
        if session is None:
            links.append({"url": url, "status": None, "error": "no HTTP session — could not check", "note": "unchecked"})
            unchecked.append({"url": url, "error": "no HTTP session — could not check"})
            continue
        try:
            # stream=True: only the headers are read — the page
            # itself is never downloaded, this is just a liveness
            # check, and the response is closed straight away.
            # The browser User-Agent (see above): without it, many
            # sites answer 403 to a script and a good link looks dead.
            resp = session.get(url, timeout=timeout, stream=True, headers=EXTERNAL_UA)
            try:
                status = resp.status_code
            finally:
                resp.close()
            if 200 <= status < 300:
                note = "ok"
            elif status in BLOCKED_STATUSES:
                note = "blocked"
                blocked.append({"url": url, "status": status})
            else:
                note = "broken"
                broken.append({"url": url, "status": status, "error": None})
            links.append({"url": url, "status": status, "error": None, "note": note})
        except Exception as exc:  # network error, timeout, DNS, ...
            links.append({"url": url, "status": None, "error": str(exc)[:120], "note": "unchecked"})
            unchecked.append({"url": url, "error": str(exc)[:120]})
    ok = not broken
    parts = [f"Scanned {len(links)} external link(s) on {page_url}"]
    if broken:
        parts.append(f"{len(broken)} broken: " + ", ".join(b["url"] for b in broken))
    else:
        parts.append("none broken")
    if blocked:
        parts.append(f"{len(blocked)} blocked (site refused to answer — could not verify, not broken)")
    if unchecked:
        parts.append(f"{len(unchecked)} could not be checked")
    if skipped:
        parts.append(f"{skipped} more link(s) skipped (over the {max_links} cap)")
    return {
        "page_url": page_url, "page_status": page_status, "links": links,
        "broken": broken, "blocked": blocked, "unchecked": unchecked,
        "checked": len(links), "skipped": skipped,
        "ok": ok, "summary": "; ".join(parts) + ".",
    }


# ---------------------------------------------------------------- crawl files
# (Day 13): /robots.txt and /llms.txt — the two files crawlers read
# before anything else. A robots.txt that Disallows / for every
# crawler would stop Google crawling the whole site, so that is a
# failure, not a warning. Everything else here is a warning: the
# site still loads and ranks, it just tells crawlers less than it
# should.
ROBOTS_PATH = "/robots.txt"
LLMS_PATH = "/llms.txt"


def _parse_robots(text):
    """Read a robots.txt file.

    Returns a dict:
    {
      "sitemap_urls": [str, ...],   # every Sitemap: line, as written
      "blocks_all": bool,           # the User-agent: * block Disallows /
      "disallowed": [str, ...],     # Disallow paths in the * block
    }
    Only the User-agent: * block matters here — it applies to every
    crawler, including Googlebot. A bare "Disallow: /" (or "Disallow:
    /*") in that block blocks the whole site. An empty "Disallow:"
    means "allow everything" and is fine. Lines after a # are
    comments; field names are case-insensitive; Sitemap: lines are
    global (they belong to no group).
    """
    sitemap_urls = []
    disallowed = []
    blocks_all = False
    current_agents = []  # user-agents of the group being read
    # True once the current group has seen a rule (or a Sitemap line):
    # the next User-agent line then starts a NEW group. Two
    # User-agent lines in a row belong to the SAME group (the second
    # one just adds an agent), so they must not reset the group.
    group_open = False
    for raw_line in (text or "").splitlines():
        # A # starts a comment — everything after it is ignored.
        line = raw_line.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        field, _, value = line.partition(":")
        field = field.strip().lower()
        value = value.strip()
        if field == "user-agent":
            if group_open:
                current_agents = [value.lower()]
                group_open = False
            else:
                current_agents.append(value.lower())
        elif field == "disallow":
            group_open = True
            if "*" in current_agents:
                disallowed.append(value)
                if value in ("/", "/*"):
                    blocks_all = True
        elif field == "sitemap":
            # Global — belongs to no group — but it still closes the
            # run of User-agent lines, so a group after it is new.
            group_open = True
            if value:
                sitemap_urls.append(value)
        elif field in ("allow", "crawl-delay", "noindex"):
            # Any other rule line also closes the User-agent run.
            group_open = True
    return {"sitemap_urls": sitemap_urls, "blocks_all": blocks_all, "disallowed": disallowed}


def check_crawl_files(client=None, timeout=10):
    """Check /robots.txt and /llms.txt on the live site.

    - /robots.txt must return 200. It must name the sitemap (a
      Sitemap: line pointing at a Zavia host), and it must NOT
      Disallow / for every crawler — that would stop Google crawling
      the whole site. A missing or unreachable robots.txt, or one
      that blocks everything, is a failure (exit 1).
    - /llms.txt must return 200. AI crawlers (ChatGPT, Claude, ...)
      read it to learn what the site covers — the 22 Nov SEO roast
      found it missing, so it is worth checking it stays live. A
      missing llms.txt is a warning, not a failure: Google does not
      need it.

    A 5xx here can be a temporary database drop rather than a real
    problem — if both files fail at once, wait a few minutes and run
    it again before treating them as broken.

    Returns a dict:
    {
      "robots_status": int|None, "robots_found": bool,
      "robots_has_sitemap": bool,   # a Sitemap: line naming a Zavia host
      "robots_sitemap_url": str|None,   # the first Sitemap: line, if any
      "robots_blocks_all": bool,    # User-agent: * Disallows /
      "robots_disallowed": [str, ...],   # Disallow paths in the * block
      "llms_status": int|None, "llms_found": bool,
      "failures": [str, ...],   # missing/unreachable robots.txt, blocks-all
      "warnings": [str, ...],   # no Sitemap line, sitemap host, missing llms.txt
      "ok": bool,   # True only when there are no failures
      "summary": str,
    }
    """
    client = client or ZaviaClient()
    failures = []
    warnings = []

    def _fetch(path):
        # Plain session GET (no client retries — a file that needs
        # three attempts is slow enough to count as broken, and a
        # retry would hide a flapping database).
        url = client.base_url + path
        try:
            resp = client.session.get(url, timeout=timeout)
            return resp.status_code, resp.text, None
        except Exception as exc:  # network error, timeout, DNS, ...
            return None, None, str(exc)[:120]

    robots_status, robots_text, robots_error = _fetch(ROBOTS_PATH)
    robots_found = robots_status == 200
    robots = _parse_robots(robots_text) if robots_found else {"sitemap_urls": [], "blocks_all": False, "disallowed": []}
    robots_sitemap_url = robots["sitemap_urls"][0] if robots["sitemap_urls"] else None
    robots_has_sitemap = False
    if robots_sitemap_url:
        parsed_sitemap = urlparse(robots_sitemap_url)
        robots_has_sitemap = (
            parsed_sitemap.path.rstrip("/").endswith("/sitemap.xml")
            and (not parsed_sitemap.netloc or parsed_sitemap.netloc in INTERNAL_HOSTS)
        )
    if robots_status is None:
        failures.append(f"robots.txt could not be checked ({robots_error}) — could not confirm crawlers can read it")
    elif robots_status != 200:
        failures.append(f"robots.txt returned HTTP {robots_status} — crawlers cannot read it (Google assumes everything is allowed, but add the file so it finds the sitemap)")
    else:
        if robots["blocks_all"]:
            failures.append("robots.txt Disallows / for every crawler — Google would stop crawling the whole site")
        if not robots["sitemap_urls"]:
            warnings.append("robots.txt has no Sitemap: line — Google has to find the sitemap on its own")
        elif not robots_has_sitemap:
            warnings.append(f"robots.txt names a sitemap that is not Zavia's ({robots_sitemap_url}) — it should point at zaviamagazine.dev/sitemap.xml")

    llms_status, _llms_text, llms_error = _fetch(LLMS_PATH)
    llms_found = llms_status == 200
    if llms_status is None:
        warnings.append(f"llms.txt could not be checked ({llms_error}) — could not confirm AI crawlers can read it")
    elif llms_status != 200:
        warnings.append(f"llms.txt returned HTTP {llms_status} — AI crawlers (ChatGPT, Claude, ...) cannot read what the site covers")

    ok = not failures
    parts = []
    if robots_found:
        parts.append("robots.txt OK" if not failures else "robots.txt has problems")
        if robots_has_sitemap:
            parts.append("it names the sitemap")
    else:
        parts.append("robots.txt missing" if robots_status == 404 else "robots.txt could not be checked")
    parts.append("llms.txt OK" if llms_found else "llms.txt missing")
    if failures:
        parts.append("FAIL: " + "; ".join(failures))
    if warnings:
        parts.append("Warning: " + "; ".join(warnings))
    return {
        "robots_status": robots_status,
        "robots_found": robots_found,
        "robots_has_sitemap": robots_has_sitemap,
        "robots_sitemap_url": robots_sitemap_url,
        "robots_blocks_all": robots["blocks_all"],
        "robots_disallowed": robots["disallowed"],
        "llms_status": llms_status,
        "llms_found": llms_found,
        "failures": failures,
        "warnings": warnings,
        "ok": ok,
        "summary": "; ".join(parts) + ".",
    }


# ---------------------------------------------------------------- stale articles
# (Day 20): articles the sitemap says were last updated a long time
# ago. Google rewards fresh content — an article untouched for
# months (a 2025 guide, a news piece from last year) slowly slides
# down the results, and the fix is a refresh, not a rewrite: new
# facts, a new date, a better title. The sitemap carries a <lastmod>
# date per article, so this check needs no per-article fetch at all
# — one sitemap read lists every stale article in seconds.
#
# The threshold is 180 days by default (about six months — long
# enough that a genuinely evergreen guide is not nagged about, short
# enough that last year's news shows up). Only articles are checked:
# the sitemap carries no <lastmod> for tools, games, Quran pages and
# the rest, so they have no date to judge by. An article with no
# <lastmod> (or one that does not parse as a date) is "unknown",
# not stale — the sitemap may simply not carry a date for it, and
# guessing would cry wolf.
STALE_DAYS_DEFAULT = 180


def _parse_lastmod(value):
    """The date in a sitemap <lastmod> value, or None when it cannot be read.

    Accepts a full timestamp ("2026-12-02T22:24:16.840Z" — the form
    Zavia writes, with a Z for UTC) and a plain date ("2026-12-02").
    Returns a datetime.date (UTC). None when the value is empty or
    does not parse — then the article's age is unknown, not stale.
    """
    text = (value or "").strip()
    if not text:
        return None
    try:
        # A trailing Z is not accepted by fromisoformat on older
        # Pythons — spell it out as +00:00 instead.
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.date()
    except ValueError:
        pass
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def check_stale_articles(client=None, days=STALE_DAYS_DEFAULT, today=None):
    """List the articles not updated in over `days` days (default 180).

    Reads the sitemap once — no per-article fetch — and compares
    each article's <lastmod> date with today. Stale articles are
    listed oldest first (the ones most in need of a refresh), each
    with its slug, last-updated date and age in days.

    today: the "today" to measure against (a datetime.date) — None
    means today's UTC date. It exists so tests can pin the date
    instead of depending on the real calendar.

    Returns a dict:
    {
      "total_articles": int,   # articles in the sitemap
      "days": int,             # the threshold used
      "stale": [{"slug": str, "url": str, "lastmod": str, "days_old": int}, ...],
                               # oldest first
      "fresh": int,            # articles updated within `days` days
      "unknown": [{"slug": str, "url": str, "lastmod": str|None}, ...],
                               # no (or unreadable) <lastmod> — age unknown, not stale
      "ok": bool,   # True when no article is stale
      "summary": str,
    }
    A stale article is a warning, not a failure — the article loads
    and ranks, it just slowly slides down the results as it ages.
    Fix it by refreshing the article (menu 4 / --update): new facts,
    a new date, a better title — then it shows as fresh here.
    """
    client = client or ZaviaClient()
    entries = client.get_sitemap_entries()
    if today is None:
        today = datetime.now(timezone.utc).date()
    stale = []
    unknown = []
    fresh = 0
    total = 0
    for entry in entries:
        url = entry.get("url") or ""
        if "/article/" not in urlparse(url).path:
            continue  # only articles carry a lastmod worth judging
        total += 1
        lastmod_text = entry.get("lastmod")
        lastmod = _parse_lastmod(lastmod_text)
        if lastmod is None:
            unknown.append({"slug": _slug_of(url), "url": url, "lastmod": lastmod_text})
            continue
        days_old = (today - lastmod).days
        if days_old > days:
            stale.append({"slug": _slug_of(url), "url": url,
                          "lastmod": lastmod.isoformat(), "days_old": days_old})
        else:
            fresh += 1
    # Oldest first — the articles most in need of a refresh are on top.
    stale.sort(key=lambda item: -item["days_old"])
    ok = not stale
    parts = [f"Checked {total} article(s) in the sitemap"]
    if stale:
        parts.append(f"{len(stale)} stale (not updated in over {days} days)")
    else:
        parts.append(f"none stale (all updated within {days} days)")
    parts.append(f"{fresh} fresh")
    if unknown:
        parts.append(f"{len(unknown)} with no usable lastmod (age unknown, not stale)")
    if stale:
        oldest = stale[0]
        parts.append(f"oldest: {oldest['slug']} ({oldest['days_old']} days)")
    return {
        "total_articles": total,
        "days": days,
        "stale": stale,
        "fresh": fresh,
        "unknown": unknown,
        "ok": ok,
        "summary": "; ".join(parts) + ".",
    }


# ---------------------------------------------------------------- page speed
# (Day 22): how fast the pages load. Every check so far asks whether a
# page EXISTS and whether its tags are right — none of them asks how
# LONG it takes to answer. Google ranks fast pages higher (and readers
# leave slow ones), so a page that takes seconds to load is a finding
# worth reporting, even when everything on it is correct.
#
# What is measured, per page (one plain GET, no client retries — a
# page that needs three attempts is slow enough to count as slow,
# and a retry would hide a flapping database). Redirects are
# followed (requests' default) — the time measured is what a reader
# actually waits for, including the site's own vercel.app ->
# zaviamagazine.dev hop (the redirect check is the one that reports
# redirects; this one measures speed).
# - TTFB: time to first byte — how long until the server starts
#   answering (headers received). A high TTFB with a small page
#   means the server is slow to start, not that the page is big.
# - Total time: until the whole page body is read — what a reader
#   actually waits for.
# - Size: the page body in KB, so a slow page can be told apart
#   from a big one.
#
# Verdicts (on total time — TTFB is reported, not judged):
# - fast: under 1.5s — fine, nothing to do.
# - sluggish: 1.5s-3s — a warning, not a failure: the page loads,
#   it just keeps readers waiting.
# - slow: over 3s — the finding: Google's Core Web Vitals treat a
#   largest-contentful-paint over ~2.5s as poor, and 3s of plain
#   HTML time leaves almost no budget for the rest of the page.
# - broken: a non-200 status — the page does not load at all.
# - unchecked: the fetch failed outright (timeout, DNS, ...) —
#   unknown, not slow (the same rule as the other checks).
#
# Timing is noisy — one slow result can be a cold Netlify start or
# a slow network on this end, not a slow page. Re-run before
# treating a slow page as a real problem; a page that is slow on
# two runs in a row is the one to look at. The check measures the
# HTML only, not the images, scripts and stylesheets the browser
# then downloads — a page can be fast here and still feel slow in
# a browser, and the other way round.
SPEED_SLUGISH_TOTAL_MS = 1500
SPEED_SLOW_TOTAL_MS = 3000
SPEED_SAMPLE_ARTICLES = 12


def _speed_verdict(total_ms, status):
    """The verdict for one page, from its total time and HTTP status.

    total_ms None (or status None) means the fetch failed outright —
    "unchecked", not slow. A non-200 status is "broken" — the page
    does not load at all, so its time does not matter. Otherwise the
    total time decides: over 3000ms is "slow", over 1500ms is
    "sluggish", the rest is "fast".
    """
    if status is None or total_ms is None:
        return "unchecked"
    if status != 200:
        return "broken"
    if total_ms > SPEED_SLOW_TOTAL_MS:
        return "slow"
    if total_ms > SPEED_SLUGISH_TOTAL_MS:
        return "sluggish"
    return "fast"


def _time_page(session, url, timeout=15):
    """Fetch one page and time it.

    stream=True: the GET returns once the headers arrive, so the
    time to first byte is measured before the body is read — then
    the body is read (resp.content) for the total time and the size.
    The response is closed straight away; the body is measured, not
    kept.

    Returns a dict:
    {
      "url": str, "status": int|None,
      "ttfb_ms": int|None,   # time to first byte (headers received)
      "total_ms": int|None,  # time until the whole body was read
      "size_kb": float|None, # page body size in KB
      "error": str|None,     # set when the fetch failed outright
    }
    Times are whole milliseconds (rounded). A fetch that fails
    outright (timeout, DNS, ...) returns status None and the error,
    so the caller can report it as "unchecked" instead of slow.
    """
    start = time.monotonic()
    try:
        resp = session.get(url, timeout=timeout, stream=True)
        try:
            ttfb_ms = (time.monotonic() - start) * 1000
            body = resp.content
            total_ms = (time.monotonic() - start) * 1000
        finally:
            resp.close()
        return {
            "url": url,
            "status": resp.status_code,
            "ttfb_ms": round(ttfb_ms),
            "total_ms": round(total_ms),
            "size_kb": round(len(body) / 1024, 1),
            "error": None,
        }
    except Exception as exc:  # network error, timeout, DNS, ...
        return {
            "url": url,
            "status": None,
            "ttfb_ms": None,
            "total_ms": None,
            "size_kb": None,
            "error": str(exc)[:120],
        }


def check_page_speed(client=None, slug=None, sample=SPEED_SAMPLE_ARTICLES, timeout=15, progress=None):
    """Time how fast the pages load — the homepage plus a sample of articles.

    slug: one article slug to time on its own, or None to time the
    homepage plus a sample of articles from the sitemap. The sample
    is spread evenly across the sitemap (oldest, middle, newest —
    not just the first 12), so one slow corner of the site is not
    missed. sample: how many articles to time (default 12 — the
    homepage plus 12 articles keeps a run to a few seconds).

    progress: optional callback called as progress(done, total)
    after each page.

    Returns a dict:
    {
      "pages": [{"url": str, "status": int|None,
                 "ttfb_ms": int|None, "total_ms": int|None,
                 "size_kb": float|None, "error": str|None,
                 "verdict": str}, ...],   # "fast" / "sluggish" / "slow" / "broken" / "unchecked"
      "checked": int,
      "fast": [...],       # the fast pages (same shape as a page entry)
      "sluggish": [...],   # the sluggish pages (1.5-3s)
      "slow": [...],       # the slow pages (over 3s)
      "broken": [...],     # the pages that did not return 200
      "unchecked": [...],  # the pages that could not be timed
      "average_ms": float|None,   # average total time of the pages that loaded
      "slowest": dict|None,       # the slowest page that loaded (same shape as a page entry)
      "ok": bool,   # True when no page is slow and none is broken
      "summary": str,
    }
    A slow or broken page fails the check (exit 1) — a slow page
    still loads and ranks, but Google ranks fast pages higher, so
    it is worth fixing, not just noting. A sluggish page is a
    warning only, and an unchecked page is unknown, not slow — a
    timeout says the page could not be timed, not that it is slow.
    """
    client = client or ZaviaClient()
    if slug:
        urls = [f"{client.base_url}/article/{slug.strip().strip('/')}"]
    else:
        all_urls = client.get_sitemap_urls()
        article_urls = [u for u in all_urls if "/article/" in urlparse(u).path]
        picked = []
        if article_urls:
            if len(article_urls) <= sample:
                picked = list(article_urls)
            else:
                # Evenly spread across the sitemap — index i*step,
                # so the sample covers the oldest, the middle and
                # the newest articles, not just the first `sample`.
                step = len(article_urls) / sample
                picked = [article_urls[int(i * step)] for i in range(sample)]
        urls = [client.base_url + "/"] + picked
    # A fake/test client has no session — then the pages cannot be
    # timed, so no claim is made either way (every page is
    # unchecked). A real client always has one.
    session = getattr(client, "session", None)
    pages = []
    for i, url in enumerate(urls, 1):
        if session is None:
            entry = {"url": url, "status": None, "ttfb_ms": None, "total_ms": None,
                     "size_kb": None, "error": "no HTTP session — could not check",
                     "verdict": "unchecked"}
        else:
            entry = _time_page(session, url, timeout)
            entry["verdict"] = _speed_verdict(entry["total_ms"], entry["status"])
        pages.append(entry)
        if progress:
            progress(i, len(urls))
    fast = [p for p in pages if p["verdict"] == "fast"]
    sluggish = [p for p in pages if p["verdict"] == "sluggish"]
    slow = [p for p in pages if p["verdict"] == "slow"]
    broken = [p for p in pages if p["verdict"] == "broken"]
    unchecked = [p for p in pages if p["verdict"] == "unchecked"]
    timed = [p["total_ms"] for p in pages if p["total_ms"] is not None]
    average_ms = round(sum(timed) / len(timed)) if timed else None
    slowest = max((p for p in pages if p["total_ms"] is not None),
                  key=lambda p: p["total_ms"], default=None)
    ok = not slow and not broken
    parts = [f"Checked {len(pages)} page(s)"]
    counts = []
    if fast:
        counts.append(f"{len(fast)} fast")
    if sluggish:
        counts.append(f"{len(sluggish)} sluggish")
    if slow:
        counts.append(f"{len(slow)} slow")
    if broken:
        counts.append(f"{len(broken)} broken")
    if unchecked:
        counts.append(f"{len(unchecked)} could not be checked")
    parts.append(", ".join(counts) if counts else "none timed")
    if average_ms is not None:
        parts.append(f"average {average_ms / 1000:.1f}s")
    if slowest is not None:
        parts.append(f"slowest: {slowest['url']} ({slowest['total_ms'] / 1000:.1f}s)")
    return {
        "pages": pages,
        "checked": len(pages),
        "fast": fast,
        "sluggish": sluggish,
        "slow": slow,
        "broken": broken,
        "unchecked": unchecked,
        "average_ms": average_ms,
        "slowest": slowest,
        "ok": ok,
        "summary": "; ".join(parts) + ".",
    }


# ---------------------------------------------------------------- URL quality
# (Day 29): the addresses themselves. Every check so far fetches a
# page and judges what is ON it — none of them judges the URL in
# the sitemap. Google reads the words in a URL to understand the
# page, and readers share and type addresses, so the tidy form is
# lowercase words joined by hyphens, with nothing extra riding
# along. The untidy forms this flags, per sitemap URL:
# - capital letters in the path (/article/My-Post) — the same page
#   at two capitalisations is two addresses to Google, so links and
#   ranking signals split between them;
# - underscores (/article/my_post) — Google treats a hyphen as a
#   word separator but an underscore as part of the word, so
#   "my_post" reads as one word nobody searches for;
# - a space or percent-encoding in the path (/article/my%20post) —
#   hard to read, hard to share, and a sign the slug was never
#   cleaned up;
# - a query string or fragment (?page=1, #section) — a sitemap
#   should list the clean canonical address, not a variation of it;
# - a double slash in the path (//article/...) — a malformed
#   address that can load as a different page;
# - a trailing slash (/article/my-post/) — Zavia's own addresses
#   carry none, so one with a slash is a second address for the
#   same page (the homepage "/" itself is fine, of course);
# - a very long last segment (over 75 characters) — hard to read
#   and share, and Google cuts long URLs off in search results.
#   The threshold is generous on purpose: Zavia's longest live
#   slug is 73 characters, so only a real outlier warns.
# One sitemap read, no per-page fetch — this takes seconds. An
# untidy URL is a warning, not a failure: the page loads and
# ranks, its address is just working against it. Fixing one means
# renaming the slug in the admin panel and letting the old address
# redirect — never rename a slug that already ranks without that
# redirect, or its traffic goes with it.
URL_SLUG_MAX_CHARS = 75


def _url_issues(url):
    """The untidy things about one sitemap URL, as plain words — or [].

    Returns a list of issue strings (e.g. "capital letters in the
    path", "underscore in the path — hyphens separate words for
    Google, underscores join them"), in the order checked above.
    An empty list means the address is tidy: lowercase, hyphenated,
    no query string, no trailing slash, a readable length.
    """
    parsed = urlparse(url or "")
    path = parsed.path or ""
    issues = []
    if any(char.isupper() for char in path):
        issues.append("capital letters in the path")
    if "_" in path:
        issues.append("underscore in the path — hyphens separate words for Google, underscores join them")
    if " " in path or "%" in path:
        issues.append("space or percent-encoding in the path")
    if parsed.query:
        issues.append("query string in the sitemap URL")
    if parsed.fragment:
        issues.append("fragment (#...) in the sitemap URL")
    if "//" in path:
        issues.append("double slash in the path")
    if len(path) > 1 and path.endswith("/"):
        issues.append("trailing slash (Zavia addresses carry none)")
    slug = path.strip("/").split("/")[-1] if path.strip("/") else ""
    if len(slug) > URL_SLUG_MAX_CHARS:
        issues.append(f"very long slug ({len(slug)} characters — over {URL_SLUG_MAX_CHARS})")
    return issues


def check_url_quality(client=None):
    """Flag every untidy URL in the sitemap (see the note above).

    Reads the sitemap once — no per-page fetch — and judges each
    address itself: capitals, underscores, spaces/percent-encoding,
    query strings, fragments, double slashes, trailing slashes and
    very long slugs.

    Returns a dict:
    {
      "total_urls": int,   # URLs in the sitemap
      "flagged": [{"url": str, "issues": [str, ...]}, ...],
                           # the untidy ones, in sitemap order
      "clean": int,        # URLs with nothing untidy about them
      "ok": bool,   # True when no URL is flagged
      "summary": str,
    }
    An untidy URL is a warning, not a failure — the page loads and
    ranks, its address is just working against it.
    """
    client = client or ZaviaClient()
    urls = client.get_sitemap_urls()
    flagged = []
    for url in urls:
        issues = _url_issues(url)
        if issues:
            flagged.append({"url": url, "issues": issues})
    clean = len(urls) - len(flagged)
    ok = not flagged
    parts = [f"Checked {len(urls)} URL(s) in the sitemap"]
    if flagged:
        parts.append(f"{len(flagged)} with an untidy address")
    else:
        parts.append("every address is tidy (lowercase, hyphenated, no query string, readable length)")
    parts.append(f"{clean} clean")
    return {
        "total_urls": len(urls),
        "flagged": flagged,
        "clean": clean,
        "ok": ok,
        "summary": "; ".join(parts) + ".",
    }
