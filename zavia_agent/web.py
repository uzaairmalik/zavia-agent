"""Tiny Flask dashboard for Zavia.

Run it:
    python -m zavia_agent.web
Then open http://127.0.0.1:5000 in your browser.

Home page shows: site health, article count, a form to publish an
article, a button to run the SEO check, and the latest SEO audit
report (see report.py). Results appear on the page.

No build step, no template files — the HTML lives in this one file.
Publishing needs ZAVIA_PUBLISH_TOKEN in your .env file.
"""

import os

from flask import Flask, abort, render_template_string, request, send_from_directory

from .client import ZaviaClient, ZaviaError
from .health import check_site
from .report import REPORTS_DIR, latest_report_info, list_reports
from .seo import (check_crawl_files, check_external_links, check_redirects,
                   check_sitemap, check_sitemap_coverage,
                   check_sitemap_live, check_sitemap_noindex,
                   check_sitemap_pages, check_page_speed, check_stale_articles,
                   check_url_quality)

app = Flask(__name__)

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Zavia Agent — Dashboard</title>
<style>
  body { font-family: system-ui, sans-serif; max-width: 760px; margin: 2rem auto; padding: 0 1rem; color: #1a1a1a; background: #fafaf7; }
  h1 { font-size: 1.6rem; } h2 { font-size: 1.2rem; margin-top: 2rem; }
  .card { background: #fff; border: 1px solid #ddd; border-radius: 12px; padding: 1rem 1.2rem; margin: 1rem 0; }
  .ok { color: #0a7d2c; font-weight: bold; } .bad { color: #b00020; font-weight: bold; }
  label { display: block; margin: .6rem 0 .2rem; font-weight: 600; }
  input, select, textarea { width: 100%; padding: .5rem; border: 1px solid #bbb; border-radius: 8px; font: inherit; }
  textarea { min-height: 160px; }
  button { margin-top: 1rem; padding: .6rem 1.2rem; border: 0; border-radius: 999px; background: #1a1a1a; color: #fff; font-weight: 700; cursor: pointer; }
  .note { color: #555; font-size: .9rem; } .msg { white-space: pre-wrap; }
  .row { display: flex; gap: 1rem; flex-wrap: wrap; } .row > div { flex: 1; min-width: 200px; }
</style>
</head>
<body>
<h1>Zavia Agent</h1>
<p class="note">Blog: <a href="https://zaviamagazine.dev">zaviamagazine.dev</a> &middot; Deleting articles is NOT here — that is a manual step in the admin panel.</p>

<div class="card">
<h2>Site health</h2>
{% if health %}
  <p>Homepage: <span class="{{ 'ok' if health.homepage.ok else 'bad' }}">{{ 'OK' if health.homepage.ok else 'FAIL' }}</span> — {{ health.homepage.detail }}</p>
  <p>Sitemap: <span class="{{ 'ok' if health.sitemap.ok else 'bad' }}">{{ 'OK' if health.sitemap.ok else 'FAIL' }}</span> — {{ health.sitemap.detail }}</p>
  <p>API: <span class="{{ 'ok' if health.api.ok else 'bad' }}">{{ 'OK' if health.api.ok else 'FAIL' }}</span> — {{ health.api.detail }}</p>
  <p><strong>{{ health.verdict }}</strong></p>
{% else %}
  <p>Health check did not run. {{ health_error or '' }}</p>
{% endif %}
<p>Articles in sitemap: <strong>{{ article_count if article_count is not none else '?' }}</strong></p>
<p class="note">Token: {{ 'set — ready to publish' if token_set else 'NOT SET — add ZAVIA_PUBLISH_TOKEN to your .env file' }}</p>
</div>

<div class="card">
<h2>Publish an article</h2>
<form method="post" action="/publish">
  <label>Title <input name="title" required></label>
  <label>Slug <input name="slug" required placeholder="my-article-slug"></label>
  <div class="row">
    <div><label>Category <input name="category" value="general"></label></div>
    <div><label>Language
      <select name="language"><option value="en">English</option><option value="ur">Urdu</option></select>
    </label></div>
  </div>
  <label>Excerpt <input name="excerpt"></label>
  <label>Tags (comma-separated, must be BRAND-NEW — old tags make publish fail)
    <input name="tags" placeholder="leave empty if unsure"></label>
  <label>Content (Markdown) <textarea name="content" required></textarea></label>
  <button type="submit">Publish article</button>
</form>
{% if publish_msg %}<p class="msg">{{ publish_msg }}</p>{% endif %}
</div>

<div class="card">
<h2>SEO check</h2>
<form method="post" action="/seo"><button type="submit">Run SEO check</button></form>
{% if seo_msg %}<p class="msg">{{ seo_msg }}</p>{% endif %}
<form method="post" action="/sitemap-check"><button type="submit">Check every sitemap URL (find dead pages)</button></form>
<p class="note">Fetches all ~170 URLs in the sitemap and lists the ones that do not return 200 — the dead pages Google still sends clicks to. Takes a minute or so.</p>
{% if sitemap_msg %}<p class="msg">{{ sitemap_msg }}</p>{% endif %}
<form method="post" action="/crawl-check"><button type="submit">Check the crawl files (robots.txt + llms.txt)</button></form>
<p class="note">The files crawlers read before anything else — a robots.txt that blocks everything would stop Google crawling the whole site.</p>
{% if crawl_msg %}<p class="msg">{{ crawl_msg }}</p>{% endif %}
<form method="post" action="/pages-check"><button type="submit">Check the non-article pages (tools, games, guides, Quran)</button></form>
<p class="note">Every page in the sitemap that is not an article, checked for title, meta description, H1 count and canonical — the checks the article audit never sees. Takes a minute or so.</p>
{% if pages_msg %}<p class="msg">{{ pages_msg }}</p>{% endif %}
<form method="post" action="/noindex-check"><button type="submit">Check for noindex pages (sitemap pages Google is told NOT to index)</button></form>
<p class="note">Every URL in the sitemap, checked for a noindex tag — a page that tells Google not to index it never ranks, even though the sitemap lists it. Takes a minute or so.</p>
{% if noindex_msg %}<p class="msg">{{ noindex_msg }}</p>{% endif %}
<form method="post" action="/coverage-check"><button type="submit">Check sitemap coverage (articles linked live but missing from the sitemap)</button></form>
<p class="note">The homepage and category pages link to articles Google should find — if one is live and linked but not in the sitemap, Google may never discover it. Takes a few seconds.</p>
{% if coverage_msg %}<p class="msg">{{ coverage_msg }}</p>{% endif %}
<form method="post" action="/stale-check"><button type="submit">Check for stale articles (not updated in over 180 days)</button></form>
<p class="note">Google rewards fresh content — an article untouched for months slowly slides down the results. This lists the refresh candidates, oldest first, from the sitemap's last-updated dates. Takes a few seconds.</p>
{% if stale_msg %}<p class="msg">{{ stale_msg }}</p>{% endif %}
<form method="post" action="/speed-check">
<label>Article slug (leave empty to time the homepage + a sample of articles) <input name="slug" placeholder="my-article-slug"></label>
<button type="submit">Check page speed (how fast the pages load — Google ranks fast pages higher)</button></form>
<p class="note">The homepage plus a sample of articles spread across the sitemap, each timed for time-to-first-byte, total load time and size. A page over 3 seconds is slow; timing is noisy, so re-run before treating one slow result as a real problem. Takes a few seconds.</p>
{% if speed_msg %}<p class="msg">{{ speed_msg }}</p>{% endif %}
<form method="post" action="/url-check"><button type="submit">Check the URLs (every sitemap address — capitals, underscores, query strings, very long slugs)</button></form>
<p class="note">Google reads the words in a URL, so the tidy address is lowercase words joined by hyphens, with nothing extra riding along. This reads the sitemap once and flags any address that is not — no page fetching, takes seconds.</p>
{% if url_msg %}<p class="msg">{{ url_msg }}</p>{% endif %}
<form method="post" action="/redirects">
<label>Article slug (leave empty to scan the homepage) <input name="slug" placeholder="my-article-slug"></label>
<button type="submit">Check for redirecting links (internal links that 301/302 — Google prefers direct links)</button></form>
<p class="note">A link that redirects still works, but it costs Google an extra hop — and it usually means the link still points at an old slug. The broken-link scan follows redirects silently, so it never shows these. Takes a few seconds per link.</p>
{% if redirects_msg %}<p class="msg">{{ redirects_msg }}</p>{% endif %}
<form method="post" action="/external-links">
<label>Article slug (leave empty to scan the homepage) <input name="slug" placeholder="my-article-slug"></label>
<button type="submit">Check the external links (links to other sites — find the dead ones)</button></form>
<p class="note">The links inside the article that leave Zavia — a source page that moved or a tool that shut down sends readers nowhere. A site that refuses to answer a bot is reported as "blocked" (could not verify), not broken. Takes a few seconds per link.</p>
{% if external_msg %}<p class="msg">{{ external_msg }}</p>{% endif %}
</div>

<div class="card">
<h2>SEO audit reports</h2>
{% if reports %}
  <p>Latest report: <strong>{{ reports.date }}</strong>
  {% if reports.counts %}
    — {{ reports.counts.total_issues }} issues ({{ reports.counts.fail_issues }} FAIL, {{ reports.counts.warn_issues }} warnings), {{ reports.counts.articles_checked }} articles checked.
    <span class="{{ 'ok' if reports.ok else 'bad' }}">{{ 'No FAIL issues' if reports.ok else 'FAIL issues need fixing' }}</span>
  {% endif %}
  </p>
  {% if reports.html %}<p><a href="/reports/{{ reports.html }}">View the latest report (HTML)</a></p>{% endif %}
{% else %}
  <p>No SEO audit report yet. Run one from the command line:</p>
  <p><code>python -m zavia_agent.cli --seo-report</code></p>
{% endif %}
<p><a href="/reports">All reports</a></p>
</div>
</body>
</html>
"""

REPORTS_PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Zavia Agent — SEO audit reports</title>
<style>
  body { font-family: system-ui, sans-serif; max-width: 760px; margin: 2rem auto; padding: 0 1rem; color: #1a1a1a; background: #fafaf7; }
  h1 { font-size: 1.6rem; }
  .card { background: #fff; border: 1px solid #ddd; border-radius: 12px; padding: 1rem 1.2rem; margin: 1rem 0; }
  .note { color: #555; font-size: .9rem; }
</style>
</head>
<body>
<h1>SEO audit reports</h1>
<p><a href="/">&larr; Back to the dashboard</a></p>
<div class="card">
{% if reports %}
  <ul>
  {% for report in reports %}
    <li><strong>{{ report.date }}</strong> —
      {% if report.html %}<a href="/reports/{{ report.html }}">HTML</a>{% endif %}{% if report.md and report.html %} &middot; {% endif %}{% if report.md %}<a href="/reports/{{ report.md }}">Markdown</a>{% endif %}
    </li>
  {% endfor %}
  </ul>
{% else %}
  <p>No reports yet. Run one from the command line:</p>
  <p><code>python -m zavia_agent.cli --seo-report</code></p>
{% endif %}
<p class="note">Reports are written by the scheduled-style audit (Lesson 14 pattern). Each run compares with the previous one — new, fixed and ongoing issues. Run it again any time to get a fresh report.</p>
</div>
</body>
</html>
"""


def _client():
    return ZaviaClient()


@app.route("/", methods=["GET"])
def home():
    client = _client()
    health = None
    health_error = ""
    article_count = None
    try:
        # Short retries here so the page stays responsive; the CLI uses longer ones.
        health = check_site(client, retries=2, delay=5)
        article_count = health["sitemap"].get("count")
    except ZaviaError as exc:
        health_error = str(exc)
    except Exception as exc:  # never crash the page
        health_error = f"{type(exc).__name__}: {exc}"
    return render_template_string(
        PAGE, health=health, health_error=health_error,
        article_count=article_count, token_set=bool(client.token),
        publish_msg="", seo_msg="", sitemap_msg="", crawl_msg="", pages_msg="", noindex_msg="", coverage_msg="", external_msg="", stale_msg="", redirects_msg="", speed_msg="", url_msg="", reports=latest_report_info(),
    )


@app.route("/reports", methods=["GET"])
def reports():
    """List all saved SEO audit reports, newest first."""
    return render_template_string(REPORTS_PAGE, reports=list_reports())


@app.route("/reports/<name>", methods=["GET"])
def report_file(name):
    """Serve one saved report file (HTML or Markdown).

    Only plain filenames inside reports/ are allowed — no subfolders,
    no other file types, no path tricks.
    """
    if "/" in name or "\\" in name or ".." in name:
        abort(404)
    if not (name.endswith(".html") or name.endswith(".md")):
        abort(404)
    path = os.path.join(REPORTS_DIR, name)
    if not os.path.isfile(path):
        abort(404)
    return send_from_directory(REPORTS_DIR, name)


@app.route("/publish", methods=["POST"])
def publish():
    client = _client()
    form = request.form
    tags = [t.strip() for t in (form.get("tags") or "").split(",") if t.strip()]
    article = {
        "title": (form.get("title") or "").strip(),
        "slug": (form.get("slug") or "").strip(),
        "excerpt": (form.get("excerpt") or "").strip(),
        "content": (form.get("content") or "").strip(),
        "category": (form.get("category") or "general").strip(),
        "language": form.get("language") or "en",
        "tags": tags,
    }
    try:
        result = client.publish_article(article)
        msg = "Published! Zavia said:\n" + str(result)[:500]
    except ZaviaError as exc:
        msg = "Could not publish:\n" + str(exc)
    except Exception as exc:
        msg = f"Unexpected error ({type(exc).__name__}): {exc}"
    # Re-render the home page with the message (fresh health, quick).
    try:
        health = check_site(client, retries=1, delay=0)
        article_count = health["sitemap"].get("count")
    except Exception:
        health, article_count = None, None
    return render_template_string(
        PAGE, health=health, health_error="", article_count=article_count,
        token_set=bool(client.token), publish_msg=msg, seo_msg="",
        sitemap_msg="", crawl_msg="", pages_msg="", noindex_msg="", coverage_msg="", external_msg="", stale_msg="", redirects_msg="", speed_msg="", url_msg="", reports=latest_report_info(),
    )


@app.route("/seo", methods=["POST"])
def seo():
    client = _client()
    try:
        report = check_sitemap(client)
        lines = [report["summary"]]
        if report["duplicate_slugs"]:
            lines.append("Duplicate slugs: " + ", ".join(report["duplicate_slugs"]))
        if report["broken"]:
            lines.append("Broken URLs:")
            lines.extend("  - " + url for url in report["broken"])
        msg = "\n".join(lines)
    except ZaviaError as exc:
        msg = "SEO check failed:\n" + str(exc)
    except Exception as exc:
        msg = f"Unexpected error ({type(exc).__name__}): {exc}"
    try:
        health = check_site(client, retries=1, delay=0)
        article_count = health["sitemap"].get("count")
    except Exception:
        health, article_count = None, None
    return render_template_string(
        PAGE, health=health, health_error="", article_count=article_count,
        token_set=bool(client.token), publish_msg="", seo_msg=msg,
        sitemap_msg="", crawl_msg="", pages_msg="", noindex_msg="", coverage_msg="", external_msg="", stale_msg="", redirects_msg="", speed_msg="", url_msg="", reports=latest_report_info(),
    )


@app.route("/sitemap-check", methods=["POST"])
def sitemap_check():
    """Check every URL in the sitemap and list the dead ones."""
    client = _client()
    try:
        report = check_sitemap_live(client)
        lines = [report["summary"]]
        if report["broken"]:
            lines.append("Dead URLs (Google still sends clicks to these):")
            for item in report["broken"]:
                detail = f"HTTP {item['status']}" if item["status"] else f"error: {item['error']}"
                lines.append(f"  - {item['url']}  ({detail}; failed all {item['attempts']} attempts)")
            if any(item["status"] in (500, 502, 503) for item in report["broken"]):
                lines.append("Note: several pages returned 500/502/503 — that can be a "
                             "temporary database drop, not dead pages. Wait a few minutes "
                             "and run this again before treating them as dead.")
        if report.get("flapping"):
            lines.append("Flickering pages (failed first, then loaded on a retry — alive, not dead):")
            for item in report["flapping"]:
                detail = f"HTTP {item['first_status']}" if item["first_status"] else f"error: {item['first_error']}"
                lines.append(f"  - {item['url']}  (first try: {detail}; loaded on attempt {item['attempts']})")
            lines.append("Note: if the same URLs flicker on the next run too, the site is "
                         "still serving short-lived 404s for live articles — a flare to "
                         "watch, not a list of dead pages.")
        msg = "\n".join(lines)
    except ZaviaError as exc:
        msg = "Sitemap check failed:\n" + str(exc)
    except Exception as exc:
        msg = f"Unexpected error ({type(exc).__name__}): {exc}"
    try:
        health = check_site(client, retries=1, delay=0)
        article_count = health["sitemap"].get("count")
    except Exception:
        health, article_count = None, None
    return render_template_string(
        PAGE, health=health, health_error="", article_count=article_count,
        token_set=bool(client.token), publish_msg="", seo_msg="",
        sitemap_msg=msg, crawl_msg="", pages_msg="", noindex_msg="", coverage_msg="", external_msg="", stale_msg="", redirects_msg="", speed_msg="", url_msg="", reports=latest_report_info(),
    )


@app.route("/crawl-check", methods=["POST"])
def crawl_check():
    """Check /robots.txt and /llms.txt — the files crawlers read first."""
    client = _client()
    try:
        report = check_crawl_files(client)
        lines = [report["summary"]]
        if report["failures"]:
            lines.append("Failures (fix these — crawlers cannot read the site properly):")
            lines.extend("  - " + item for item in report["failures"])
        if report["warnings"]:
            lines.append("Warnings:")
            lines.extend("  - " + item for item in report["warnings"])
        if report["robots_blocks_all"]:
            lines.append("Note: a robots.txt that Disallows / for every crawler stops "
                         "Google crawling the whole site. Remove that line (or narrow "
                         "it to one path, e.g. Disallow: /admin/) and re-run this check.")
        msg = "\n".join(lines)
    except ZaviaError as exc:
        msg = "Crawl-files check failed:\n" + str(exc)
    except Exception as exc:
        msg = f"Unexpected error ({type(exc).__name__}): {exc}"
    try:
        health = check_site(client, retries=1, delay=0)
        article_count = health["sitemap"].get("count")
    except Exception:
        health, article_count = None, None
    return render_template_string(
        PAGE, health=health, health_error="", article_count=article_count,
        token_set=bool(client.token), publish_msg="", seo_msg="",
        sitemap_msg="", crawl_msg=msg, pages_msg="", noindex_msg="", coverage_msg="", external_msg="", stale_msg="", redirects_msg="", speed_msg="", url_msg="", reports=latest_report_info(),
    )


@app.route("/pages-check", methods=["POST"])
def pages_check():
    """Check SEO basics on every non-article page in the sitemap."""
    client = _client()
    try:
        report = check_sitemap_pages(client)
        lines = [report["summary"]]
        if report["failed"]:
            lines.append("Failed (missing title/canonical, or a 404) — fix these first:")
            for result in report["results"]:
                if not result["ok"]:
                    lines.append(f"  - {result['url']} — {result['summary']}")
        if report["warned"]:
            lines.append("Warnings (page loads, but looks worse in search results):")
            for result in report["results"]:
                if result["ok"] and result["warnings"]:
                    lines.append(f"  - {result['url']} — " + "; ".join(result["warnings"]))
        msg = "\n".join(lines)
    except ZaviaError as exc:
        msg = "Pages check failed:\n" + str(exc)
    except Exception as exc:
        msg = f"Unexpected error ({type(exc).__name__}): {exc}"
    try:
        health = check_site(client, retries=1, delay=0)
        article_count = health["sitemap"].get("count")
    except Exception:
        health, article_count = None, None
    return render_template_string(
        PAGE, health=health, health_error="", article_count=article_count,
        token_set=bool(client.token), publish_msg="", seo_msg="",
        sitemap_msg="", crawl_msg="", pages_msg=msg, noindex_msg="", coverage_msg="", external_msg="", stale_msg="", redirects_msg="", speed_msg="", url_msg="", reports=latest_report_info(),
    )


@app.route("/noindex-check", methods=["POST"])
def noindex_check():
    """Check every URL in the sitemap for a noindex tag."""
    client = _client()
    try:
        report = check_sitemap_noindex(client)
        lines = [report["summary"]]
        if report["noindexed"]:
            lines.append("Noindexed pages (Google drops them from search results):")
            for item in report["noindexed"]:
                lines.append(f"  - {item['url']}  ({item['source']} says noindex)")
            lines.append("Fix a noindexed page by removing the noindex tag (it was "
                         "probably left over from when the page was a draft), or by "
                         "removing the page from the sitemap if it should stay hidden.")
        if report["unchecked"]:
            lines.append("Could not be checked (unknown, not noindexed):")
            for item in report["unchecked"]:
                lines.append(f"  - {item['url']}  ({item['error']})")
        msg = "\n".join(lines)
    except ZaviaError as exc:
        msg = "Noindex check failed:\n" + str(exc)
    except Exception as exc:
        msg = f"Unexpected error ({type(exc).__name__}): {exc}"
    try:
        health = check_site(client, retries=1, delay=0)
        article_count = health["sitemap"].get("count")
    except Exception:
        health, article_count = None, None
    return render_template_string(
        PAGE, health=health, health_error="", article_count=article_count,
        token_set=bool(client.token), publish_msg="", seo_msg="",
        sitemap_msg="", crawl_msg="", pages_msg="", noindex_msg=msg, coverage_msg="", external_msg="", stale_msg="", redirects_msg="", speed_msg="", url_msg="", reports=latest_report_info(),
    )


@app.route("/coverage-check", methods=["POST"])
def coverage_check():
    """Compare the sitemap with the articles the live site links to."""
    client = _client()
    try:
        report = check_sitemap_coverage(client)
        lines = [report["summary"]]
        if report["missing"]:
            lines.append("Missing from the sitemap (Google may never discover these):")
            for item in report["missing"]:
                lines.append(f"  - {item['url']}  (linked from: {', '.join(item['found_on'])})")
            lines.append("Fix a missing article by waiting for the next deploy (a fresh "
                         "publish takes ~30 minutes to reach the sitemap) or, if it is "
                         "still missing after that, by re-publishing it at the same slug.")
        if report["skipped"]:
            lines.append("Listing pages skipped (did not return 200):")
            for item in report["skipped"]:
                lines.append(f"  - {item['url']}  (HTTP {item['status']})")
        if report["unchecked"]:
            lines.append("Listing pages that could not be checked (unknown, not missing):")
            for item in report["unchecked"]:
                lines.append(f"  - {item['url']}  ({item['error']})")
        msg = "\n".join(lines)
    except ZaviaError as exc:
        msg = "Sitemap coverage check failed:\n" + str(exc)
    except Exception as exc:
        msg = f"Unexpected error ({type(exc).__name__}): {exc}"
    try:
        health = check_site(client, retries=1, delay=0)
        article_count = health["sitemap"].get("count")
    except Exception:
        health, article_count = None, None
    return render_template_string(
        PAGE, health=health, health_error="", article_count=article_count,
        token_set=bool(client.token), publish_msg="", seo_msg="",
        sitemap_msg="", crawl_msg="", pages_msg="", noindex_msg="", coverage_msg=msg, external_msg="", stale_msg="", redirects_msg="", speed_msg="", url_msg="", reports=latest_report_info(),
    )


@app.route("/speed-check", methods=["POST"])
def speed_check():
    """Time how fast the homepage + a sample of articles load."""
    client = _client()
    slug = (request.form.get("slug") or "").strip() or None
    try:
        report = check_page_speed(client, slug)
        lines = [report["summary"]]
        if report["slow"]:
            lines.append("Slow pages (over 3s — Google ranks fast pages higher; a page that is slow on two runs in a row is the one to look at):")
            for page in report["slow"]:
                lines.append(f"  - {page['url']}  ({page['total_ms'] / 1000:.1f}s total, {page['ttfb_ms'] / 1000:.1f}s to first byte, {page['size_kb']} KB)")
        if report["sluggish"]:
            lines.append("Sluggish pages (1.5-3s — they load, they just keep readers waiting):")
            for page in report["sluggish"]:
                lines.append(f"  - {page['url']}  ({page['total_ms'] / 1000:.1f}s total, {page['ttfb_ms'] / 1000:.1f}s to first byte, {page['size_kb']} KB)")
        if report["broken"]:
            lines.append("Broken pages (they do not load at all — fix these first):")
            for page in report["broken"]:
                lines.append(f"  - {page['url']}  (HTTP {page['status']})")
        if report["unchecked"]:
            lines.append("Could not be timed (unknown, not slow):")
            for page in report["unchecked"]:
                lines.append(f"  - {page['url']}  ({page['error']})")
        if report["slow"] or report["sluggish"]:
            lines.append("Note: timing is noisy — one slow result can be a cold start "
                         "or a slow network on this end, not a slow page. Re-run before "
                         "treating a slow page as a real problem.")
        msg = "\n".join(lines)
    except ZaviaError as exc:
        msg = "Page-speed check failed:\n" + str(exc)
    except Exception as exc:
        msg = f"Unexpected error ({type(exc).__name__}): {exc}"
    try:
        health = check_site(client, retries=1, delay=0)
        article_count = health["sitemap"].get("count")
    except Exception:
        health, article_count = None, None
    return render_template_string(
        PAGE, health=health, health_error="", article_count=article_count,
        token_set=bool(client.token), publish_msg="", seo_msg="",
        sitemap_msg="", crawl_msg="", pages_msg="", noindex_msg="", coverage_msg="", external_msg="", stale_msg="", speed_msg=msg, url_msg="", redirects_msg="", reports=latest_report_info(),
    )


@app.route("/redirects", methods=["POST"])
def redirects():
    """Scan one article's (or the homepage's) internal links for redirects."""
    client = _client()
    slug = (request.form.get("slug") or "").strip() or None
    try:
        report = check_redirects(client, slug)
        lines = [report["summary"]]
        if report["redirects"]:
            lines.append("Redirecting links (update these to point at the final address — Google prefers direct links):")
            for item in report["redirects"]:
                target = item["location"] or "(redirects, but gives no Location to follow)"
                lines.append(f"  - {item['url']}  (HTTP {item['status']} -> {target})")
        if report["host_redirects"]:
            lines.append(f"Host redirects ({len(report['host_redirects'])} — vercel.app -> zaviamagazine.dev, the site's own domain redirect; not a stale link, nothing to fix):")
            for item in report["host_redirects"][:5]:
                lines.append(f"  - {item['url']}  (HTTP {item['status']} -> {item['location']})")
            if len(report["host_redirects"]) > 5:
                lines.append(f"  ... and {len(report['host_redirects']) - 5} more (same pattern)")
        if report["broken"]:
            lines.append("Broken links (they send readers nowhere):")
            for item in report["broken"]:
                detail = f"HTTP {item['status']}" if item["status"] else f"error: {item['error']}"
                lines.append(f"  - {item['url']}  ({detail})")
        if report["unchecked"]:
            lines.append("Could not be checked (unknown, not broken):")
            for item in report["unchecked"]:
                lines.append(f"  - {item['url']}  ({item['error']})")
        msg = "\n".join(lines)
    except ZaviaError as exc:
        msg = "Redirect check failed:\n" + str(exc)
    except Exception as exc:
        msg = f"Unexpected error ({type(exc).__name__}): {exc}"
    try:
        health = check_site(client, retries=1, delay=0)
        article_count = health["sitemap"].get("count")
    except Exception:
        health, article_count = None, None
    return render_template_string(
        PAGE, health=health, health_error="", article_count=article_count,
        token_set=bool(client.token), publish_msg="", seo_msg="",
        sitemap_msg="", crawl_msg="", pages_msg="", noindex_msg="", coverage_msg="", external_msg="", stale_msg="", redirects_msg=msg, speed_msg="", url_msg="", reports=latest_report_info(),
    )


@app.route("/external-links", methods=["POST"])
def external_links():
    """Scan one article's (or the homepage's) external links."""
    client = _client()
    slug = (request.form.get("slug") or "").strip() or None
    try:
        report = check_external_links(client, slug)
        lines = [report["summary"]]
        if report["broken"]:
            lines.append("Broken links (they send readers nowhere):")
            for item in report["broken"]:
                detail = f"HTTP {item['status']}" if item["status"] else f"error: {item['error']}"
                lines.append(f"  - {item['url']}  ({detail})")
        if report["blocked"]:
            lines.append("Blocked (the site refused to answer a bot — could not verify, not broken):")
            for item in report["blocked"]:
                lines.append(f"  - {item['url']}  (HTTP {item['status']})")
        if report["unchecked"]:
            lines.append("Could not be checked (unknown, not broken):")
            for item in report["unchecked"]:
                lines.append(f"  - {item['url']}  ({item['error']})")
        msg = "\n".join(lines)
    except ZaviaError as exc:
        msg = "External-link scan failed:\n" + str(exc)
    except Exception as exc:
        msg = f"Unexpected error ({type(exc).__name__}): {exc}"
    try:
        health = check_site(client, retries=1, delay=0)
        article_count = health["sitemap"].get("count")
    except Exception:
        health, article_count = None, None
    return render_template_string(
        PAGE, health=health, health_error="", article_count=article_count,
        token_set=bool(client.token), publish_msg="", seo_msg="",
        sitemap_msg="", crawl_msg="", pages_msg="", noindex_msg="", coverage_msg="", external_msg=msg, stale_msg="", redirects_msg="", speed_msg="", url_msg="", reports=latest_report_info(),
    )


@app.route("/url-check", methods=["POST"])
def url_check():
    """Flag every untidy URL in the sitemap."""
    client = _client()
    try:
        report = check_url_quality(client)
        lines = [report["summary"]]
        if report["flagged"]:
            lines.append("Untidy addresses (the page loads, but its address works against it):")
            for item in report["flagged"]:
                lines.append(f"  - {item['url']}")
                lines.append(f"    {'; '.join(item['issues'])}")
            lines.append("Fix one by renaming the slug in the admin panel — and only "
                         "with a redirect from the old address, or a slug that already "
                         "ranks takes its traffic with it.")
        msg = "\n".join(lines)
    except ZaviaError as exc:
        msg = "URL-quality check failed:\n" + str(exc)
    except Exception as exc:
        msg = f"Unexpected error ({type(exc).__name__}): {exc}"
    try:
        health = check_site(client, retries=1, delay=0)
        article_count = health["sitemap"].get("count")
    except Exception:
        health, article_count = None, None
    return render_template_string(
        PAGE, health=health, health_error="", article_count=article_count,
        token_set=bool(client.token), publish_msg="", seo_msg="",
        sitemap_msg="", crawl_msg="", pages_msg="", noindex_msg="", coverage_msg="", external_msg="", stale_msg="", redirects_msg="", speed_msg="", url_msg=msg, reports=latest_report_info(),
    )


@app.route("/stale-check", methods=["POST"])
def stale_check():
    """List the articles not updated in over 180 days (refresh candidates)."""
    client = _client()
    try:
        report = check_stale_articles(client)
        lines = [report["summary"]]
        if report["stale"]:
            lines.append("Stale articles (refresh these — new facts, a new date, a better title):")
            for item in report["stale"]:
                lines.append(f"  - {item['slug']}  (last updated {item['lastmod']}, {item['days_old']} days ago)")
            lines.append("Refresh a stale article from the command line (menu 4 / --update) — "
                         "then it shows as fresh here the next time you run this check.")
        if report["unknown"]:
            lines.append("Articles with no usable lastmod (age unknown, not stale):")
            for item in report["unknown"]:
                lines.append(f"  - {item['slug']}  (lastmod: {item['lastmod'] or 'missing'})")
        msg = "\n".join(lines)
    except ZaviaError as exc:
        msg = "Stale articles check failed:\n" + str(exc)
    except Exception as exc:
        msg = f"Unexpected error ({type(exc).__name__}): {exc}"
    try:
        health = check_site(client, retries=1, delay=0)
        article_count = health["sitemap"].get("count")
    except Exception:
        health, article_count = None, None
    return render_template_string(
        PAGE, health=health, health_error="", article_count=article_count,
        token_set=bool(client.token), publish_msg="", seo_msg="",
        sitemap_msg="", crawl_msg="", pages_msg="", noindex_msg="", coverage_msg="", external_msg="", stale_msg=msg, redirects_msg="", speed_msg="", url_msg="", reports=latest_report_info(),
    )


def main():
    port = int(os.environ.get("PORT", "5000"))
    print(f"Zavia Agent dashboard — open http://127.0.0.1:{port} in your browser.")
    app.run(host="127.0.0.1", port=port, debug=False)


if __name__ == "__main__":
    main()
