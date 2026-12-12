"""Smoke test for the Zavia agent — no token needed.

Checks the LIVE site with plain public requests only:
  1. Homepage returns 200 and shows article cards.
  2. Sitemap is reachable and lists URLs.
  3. Full SEO audit runs (sample of 3 articles) and returns counts.

Run it:
    python test_smoke.py

Exits 0 when every check passes, 1 otherwise.
"""

import sys
import tempfile

sys.path.insert(0, ".")  # so `zavia_agent` imports from this folder

from zavia_agent.client import ZaviaClient, ZaviaError
from zavia_agent.report import write_seo_report
from zavia_agent.seo import (_article_word_count, _h1_count, _heading_levels,
                             _heading_skips, _internal_article_links,
                             _parse_robots,
                             _speed_verdict, check_article, check_crawl_files,
                             check_external_links, check_page,
                             check_page_speed, check_redirects,
                             check_sitemap_live, check_sitemap_noindex,
                             check_sitemap_pages, check_sitemap_seo,
                             find_duplicate_meta)


def main():
    client = ZaviaClient()
    results = []

    # 1. Homepage
    try:
        info = client.get_homepage_status()
        ok = info["status"] == 200 and info["has_articles"]
        detail = f"HTTP {info['status']}, {info['size_bytes']} bytes, article cards: {'yes' if info['has_articles'] else 'no'}"
    except ZaviaError as exc:
        ok, detail = False, str(exc)
    results.append(("Homepage returns 200 with article cards", ok, detail))

    # 2. Sitemap
    first_slug = None
    try:
        urls = client.get_sitemap_urls()
        ok = len(urls) > 0
        detail = f"{len(urls)} URLs listed"
        article_urls = [u for u in urls if "/article/" in u]
        if article_urls:
            first_slug = article_urls[0].rstrip("/").split("/")[-1]
    except ZaviaError as exc:
        ok, detail = False, str(exc)
    results.append(("Sitemap reachable and lists URLs", ok, detail))

    # 3. Full SEO audit (sample of 3 — the real audit checks all of them)
    try:
        report = check_sitemap_seo(client, limit=3)
        ok = (report["checked"] == 3 and "failed" in report and "warned" in report
              and "duplicate_titles" in report and "duplicate_descriptions" in report)
        detail = (f"{report['checked']} articles checked, {report['failed']} failed, "
                  f"{report['warned']} with warnings, "
                  f"{len(report['duplicate_titles'])} duplicate title(s), "
                  f"{len(report['duplicate_descriptions'])} duplicate description(s)")
    except ZaviaError as exc:
        ok, detail = False, str(exc)
    results.append(("Full SEO audit runs (sample of 3 articles)", ok, detail))

    # 4. SEO report export (offline — formats a sample report, no network)
    try:
        sample = {
            "results": [
                {"slug": "good-article", "url": "https://zaviamagazine.dev/article/good-article",
                 "status": 200, "title": "Good Article", "canonical": "https://zaviamagazine.dev/article/good-article",
                 "description": "A fine description.", "warnings": [], "ok": True, "summary": "OK."},
                {"slug": "plain-article", "url": "https://zaviamagazine.dev/article/plain-article",
                 "status": 200, "title": "Plain Article", "canonical": "https://zaviamagazine.dev/article/plain-article",
                 "description": "", "warnings": ["no meta description (Google will write its own snippet)"],
                 "ok": True, "summary": "OK."},
            ],
            "checked": 2, "failed": 0, "warned": 1, "ok": True,
            "summary": "Checked 2 article(s); 1 with warnings: plain-article.",
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = write_seo_report(sample, tmp + "/report.md")
            text = open(path, encoding="utf-8").read()
            ok = ("good-article" in text and "plain-article" in text
                  and "no meta description" in text and "## Warnings (1)" in text)
            detail = f"wrote {len(text)} bytes to {path}"
    except Exception as exc:
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    results.append(("SEO report export writes a Markdown file", ok, detail))

    # 5. Single-article check returns the sharper warning fields
    # (canonical match + description length, added Day 6), the
    # content fields (H1 count + word count, added Day 8), the
    # preview-image fields (og:image + alt + twitter:card, added
    # Day 10), the structured-data fields (JSON-LD + Article
    # schema, added Day 11), the title-length + image alt-text
    # fields (added Day 12), the heading-structure fields (H2
    # count + heading levels + skipped levels, added Day 23), the
    # internal-links fields (other Zavia articles linked from
    # the body, added Day 24) and the generic-anchor-text fields
    # (body links that just say "click here" / "read more",
    # added Day 26) and the placeholder-text fields (leftover
    # draft words in the body, added Day 27) and the
    # long-paragraph fields (paragraphs over 150 words in the
    # body, added Day 28).
    # Presence + types only — the exact H1/word values are live
    # content and change (a real article can legitimately have 2 H1s
    # or a long description; the precise logic is covered by the
    # offline synthetic tests 8, 9, 11, 12, 14, 17, 23, 24, 25 and 26).
    try:
        if not first_slug:
            raise ZaviaError("No article slug from the sitemap to check.")
        one = check_article(client, first_slug)
        ok = ("canonical_matches" in one and "canonical_host_ok" in one
              and isinstance(one.get("description_length"), int)
              and isinstance(one.get("h1_count"), int) and one["h1_count"] >= 1
              and (one.get("word_count") is None
                   or (isinstance(one["word_count"], int) and one["word_count"] > 0))
              and "og_image_found" in one and "og_image_alt_found" in one
              and "twitter_card_found" in one
              and one.get("og_image_ok") in (True, False, None)
              and "jsonld_found" in one and "article_schema_found" in one
              and isinstance(one.get("jsonld_blocks"), int)
              and isinstance(one.get("schema_headline_found"), bool)
              and isinstance(one.get("title_length"), int)
              and (one.get("images_missing_alt") is None
                   or isinstance(one.get("images_missing_alt"), int))
              and (one.get("image_count") is None
                   or isinstance(one.get("image_count"), int))
              and isinstance(one.get("image_broken"), list)
              and isinstance(one.get("image_unchecked"), list)
              and isinstance(one.get("images_checked"), int)
              and isinstance(one.get("images_skipped"), int)
              and isinstance(one.get("h1_text"), str)
              and isinstance(one.get("title_matches_h1"), bool)
              and (one.get("h2_count") is None
                   or isinstance(one.get("h2_count"), int))
              and (one.get("heading_levels") is None
                   or isinstance(one.get("heading_levels"), list))
              and isinstance(one.get("heading_skips"), list)
              and (one.get("internal_links") is None
                   or isinstance(one.get("internal_links"), list))
              and (one.get("internal_link_count") is None
                   or isinstance(one.get("internal_link_count"), int))
              and (one.get("generic_anchor_links") is None
                   or isinstance(one.get("generic_anchor_links"), list))
              and (one.get("generic_anchor_count") is None
                   or isinstance(one.get("generic_anchor_count"), int))
              and (one.get("placeholder_markers") is None
                   or isinstance(one.get("placeholder_markers"), list))
              and (one.get("placeholder_count") is None
                   or isinstance(one.get("placeholder_count"), int))
              and (one.get("long_paragraphs") is None
                   or isinstance(one.get("long_paragraphs"), list))
              and (one.get("long_paragraph_count") is None
                   or isinstance(one.get("long_paragraph_count"), int)))
        detail = (f"{one['slug']}: canonical_matches={one['canonical_matches']}, "
                  f"description {one['description_length']} chars, "
                  f"title {one['title_length']} chars, "
                  f"h1_count={one['h1_count']}, word_count={one['word_count']}, "
                  f"images={one['image_count']} (missing alt: {one['images_missing_alt']}), "
                  f"broken images={len(one['image_broken'])}, "
                  f"unchecked={len(one['image_unchecked'])}, "
                  f"og_image={'yes' if one['og_image_found'] else 'no'}"
                  f" (loads={one['og_image_ok']}), "
                  f"twitter_card={'yes' if one['twitter_card_found'] else 'no'}, "
                  f"jsonld={one['jsonld_blocks']} block(s), "
                  f"article_schema={one['article_schema_type']}, "
                  f"h1_text={one['h1_text'][:40]!r}, "
                  f"title_matches_h1={one['title_matches_h1']}, "
                  f"h2_count={one['h2_count']}, heading_skips={one['heading_skips']}, "
                  f"internal_links={one['internal_link_count']}, "
                  f"generic_anchor_text={one['generic_anchor_count']}, "
                  f"placeholder_text={one['placeholder_count']}, "
                  f"long_paragraphs={one['long_paragraph_count']}, "
                  f"{len(one['warnings'])} warning(s)")
    except ZaviaError as exc:
        ok, detail = False, str(exc)
    results.append(("Single-article check reports canonical + description length + H1/word count + preview image + structured data + title length + image alt text + broken images + title vs H1 + heading structure + internal links + generic anchor text + placeholder text + long paragraphs", ok, detail))

    # 6. Every module imports (the Day 6 refactor broke cli.py + web.py
    # silently by gutting report.py, and had also deleted this guard —
    # never again: the smoke test must import every module the agent ships).
    try:
        import zavia_agent.cli  # noqa: F401 — the import itself is the check
        import zavia_agent.web  # noqa: F401 — the import itself is the check
        ok, detail = True, "cli + web modules import cleanly"
    except Exception as exc:
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    results.append(("CLI + dashboard modules import", ok, detail))

    # 7. Duplicate title / description detection (offline — synthetic
    # results, no network). Same title in different case/spacing counts
    # as one duplicate; a missing description is not a duplicate; a
    # unique article is not flagged.
    try:
        fake = [
            {"slug": "a-one", "title": "How to Learn Python", "description": "Learn Python fast.",
             "description_full": "Learn Python fast with this simple guide for students."},
            {"slug": "a-two", "title": "how  to learn  python", "description": "Learn Python fast.",
             "description_full": "learn python fast with this simple guide for students."},
            {"slug": "a-three", "title": "Something Else", "description": "",
             "description_full": ""},
            {"slug": "a-four", "title": "Something Else Entirely", "description": "A different description.",
             "description_full": "A different description, unique to this article."},
        ]
        dups = find_duplicate_meta(fake)
        ok = (len(dups["duplicate_titles"]) == 1
              and dups["duplicate_titles"][0]["slugs"] == ["a-one", "a-two"]
              and len(dups["duplicate_descriptions"]) == 1
              and dups["duplicate_descriptions"][0]["slugs"] == ["a-one", "a-two"])
        detail = (f"{len(dups['duplicate_titles'])} duplicate title group(s), "
                  f"{len(dups['duplicate_descriptions'])} duplicate description group(s)")
    except Exception as exc:
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    results.append(("Duplicate titles/descriptions detected", ok, detail))

    # 8. H1 + word-count checks (offline — synthetic pages, no network).
    # A short article with two H1s must warn about both; a long article
    # with one H1 must warn about neither; a page with no <article>
    # tag gives no word count and no thin-content warning.
    try:
        class _FakeClient:
            def __init__(self, html_text):
                self._html = html_text

            def get_article(self, slug):
                return {"slug": slug, "url": "https://zaviamagazine.dev/article/" + slug,
                        "status": 200, "title": "Fake Article About Learning Python Fast", "html": self._html}

        # The body words are split into short paragraphs (at most
        # 100 words each) — one 350-word paragraph would trip the
        # long-paragraph check (Day 28), and a real article is
        # written in short paragraphs too. Word count unchanged.
        long_body = ('<a href="/article/related-one">word</a> ' + "word " * 99
                     + "</p><p>" + "word " * 100 + "</p><p>" + "word " * 100
                     + "</p><p>" + "word " * 50)
        long_page = ("<html><head><title>Fake Article</title>"
                     '<link rel="canonical" href="https://zaviamagazine.dev/article/fake">'
                     '<meta name="description" content="A fine description that is long enough to pass the fifty character minimum.">'
                     '<meta property="og:title" content="Fake Article">'
                     '<meta property="og:description" content="A fine description.">'
                     '<meta property="og:image" content="https://example.com/fake.jpg">'
                     '<meta property="og:image:alt" content="A fake picture.">'
                     '<meta name="twitter:card" content="summary_large_image">'
                     '<script type="application/ld+json">{"@context":"https://schema.org","@type":"BlogPosting",'
                     '"headline":"Fake Article","datePublished":"2026-11-25T00:00:00Z",'
                     '"author":{"@type":"Person","name":"Uzair Malik"},'
                     '"image":"https://example.com/fake.jpg"}</script></head>'
                     "<body><h1>Fake Article</h1><article><h2>A Section</h2><p>" + long_body + "</p></article></body></html>")
        short_body = "word " * 40
        short_page = ("<html><head><title>Fake Article</title>"
                      '<link rel="canonical" href="https://zaviamagazine.dev/article/fake">'
                      '<meta name="description" content="A fine description that is long enough to pass the fifty character minimum.">'
                      '<meta property="og:title" content="Fake Article">'
                      '<meta property="og:description" content="A fine description."></head>'
                      "<body><h1>Fake Article</h1><h1>Second Heading</h1><article><p>"
                      + short_body + "</p></article></body></html>")
        no_article_page = "<html><head><title>Fake</title></head><body><h1>Fake</h1><p>no article tag here</p></body></html>"
        good = check_article(_FakeClient(long_page), "fake")
        thin = check_article(_FakeClient(short_page), "fake")
        no_tag = check_article(_FakeClient(no_article_page), "fake")
        ok = (good["h1_count"] == 1 and good["word_count"] == 352 and not good["warnings"]
              and thin["h1_count"] == 2 and thin["word_count"] == 40
              and any("thin content" in w for w in thin["warnings"])
              and any("2 <h1>" in w for w in thin["warnings"])
              and no_tag["word_count"] is None
              and not any("thin content" in w for w in no_tag["warnings"])
              and _article_word_count("<article><p>one two three</p><script>var x = 1 2 3;</script></article>") == 3
              and _h1_count("<h1>A</h1><H1>B</H1>") == 2)
        detail = (f"good: h1={good['h1_count']}, words={good['word_count']}, warnings={len(good['warnings'])}; "
                  f"thin: h1={thin['h1_count']}, words={thin['word_count']}, warnings={len(thin['warnings'])}; "
                  f"no <article>: words={no_tag['word_count']}")
    except Exception as exc:
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    results.append(("H1 + thin-content checks (offline synthetic pages)", ok, detail))

    # 9. Social preview image checks (offline — synthetic pages + a
    # fake session, no network). A page with no og:image and no
    # twitter:card warns about both; an og:image that 404s warns
    # that it does not load; an og:image that loads, with alt text
    # and a twitter:card, warns about nothing; an og:image whose
    # fetch fails outright is unknown, not broken — it warns that
    # the picture could not be checked, with no "does not load".
    try:
        class _FakeImgResp:
            def __init__(self, status):
                self.status_code = status

            def close(self):
                pass

        class _FakeImgSession:
            def __init__(self, answers):
                self._answers = answers

            def get(self, url, timeout=None, stream=False):
                answer = self._answers.get(url, 404)
                if isinstance(answer, Exception):
                    raise answer
                return _FakeImgResp(answer)

        class _FakeImgClient:
            def __init__(self, html_text, answers):
                self._html = html_text
                self.session = _FakeImgSession(answers)

            def get_article(self, slug):
                return {"slug": slug, "url": "https://zaviamagazine.dev/article/" + slug,
                        "status": 200, "title": "Fake Article About Learning Python Fast", "html": self._html}

        def _img_page(image_url=None, alt=True, card=True):
            head = ("<html><head><title>Fake Article</title>"
                    '<link rel="canonical" href="https://zaviamagazine.dev/article/fake">'
                    '<meta name="description" content="A fine description that is long enough to pass the fifty character minimum.">'
                    '<meta property="og:title" content="Fake Article">'
                    '<meta property="og:description" content="A fine description.">')
            if image_url:
                head += f'<meta property="og:image" content="{image_url}">'
                if alt:
                    head += '<meta property="og:image:alt" content="A fake picture.">'
            if card:
                head += '<meta name="twitter:card" content="summary_large_image">'
            head += ('<script type="application/ld+json">{"@context":"https://schema.org","@type":"BlogPosting",'
                     '"headline":"Fake Article","datePublished":"2026-11-25T00:00:00Z",'
                     '"author":{"@type":"Person","name":"Uzair Malik"},'
                     '"image":"https://example.com/fake.jpg"}</script>')
            # Short paragraphs (at most 100 words each) — one
            # 350-word paragraph would trip the long-paragraph
            # check (Day 28). Word count unchanged.
            return head + "</head><body><h1>Fake Article</h1><article><h2>A Section</h2><p><a href=\"/article/related-one\">word</a> " + "word " * 99 + "</p><p>" + "word " * 100 + "</p><p>" + "word " * 100 + "</p><p>" + "word " * 50 + "</p></article></body></html>"

        good_img = "https://example.com/good.jpg"
        bad_img = "https://example.com/broken.jpg"
        slow_img = "https://example.com/slow.jpg"
        no_img = check_article(_FakeImgClient(_img_page(None, card=False), {}), "fake")
        broken_img = check_article(_FakeImgClient(_img_page(bad_img), {bad_img: 404}), "fake")
        good = check_article(_FakeImgClient(_img_page(good_img), {good_img: 200}), "fake")
        # A fetch that fails outright (timeout, DNS, ...) is unknown,
        # not broken: og_image_ok stays None and the warning says the
        # picture could not be checked — no false "broken" flag.
        slow = check_article(_FakeImgClient(_img_page(slow_img),
                                            {slow_img: ConnectionError("timed out")}), "fake")
        ok = (not no_img["og_image_found"] and not no_img["twitter_card_found"]
              and any("no og:image" in w for w in no_img["warnings"])
              and any("no twitter:card" in w for w in no_img["warnings"])
              and broken_img["og_image_found"] and broken_img["og_image_ok"] is False
              and broken_img["og_image_status"] == 404
              and any("does not load (HTTP 404)" in w for w in broken_img["warnings"])
              and good["og_image_found"] and good["og_image_ok"] is True
              and good["og_image_status"] == 200 and not good["warnings"]
              and slow["og_image_found"] and slow["og_image_ok"] is None
              and slow["og_image_status"] is None
              and any("could not be checked" in w for w in slow["warnings"])
              and not any("does not load" in w for w in slow["warnings"]))
        detail = (f"no image: warnings={len(no_img['warnings'])}; "
                  f"broken image: ok={broken_img['og_image_ok']}, status={broken_img['og_image_status']}; "
                  f"good image: ok={good['og_image_ok']}, warnings={len(good['warnings'])}; "
                  f"unreachable image: ok={slow['og_image_ok']}, warnings={len(slow['warnings'])}")
    except Exception as exc:
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    results.append(("Social preview image checks (offline synthetic pages)", ok, detail))

    # 10. Sitemap liveness check (offline — fake client, no network).
    # A 404 and a request error both count as broken — but only after
    # every retry fails (Day 25: a single failed fetch can be a
    # short-lived 404 flare, not a dead page); a 200 does not; an
    # all-200 sitemap is OK. A page that 404s first and loads on a
    # retry is "flapping" (alive, not broken), with the first status
    # and the attempt it loaded on. Progress is called once per URL.
    try:
        class _FakeResp:
            def __init__(self, status):
                self.status_code = status

        class _FakeSession:
            def __init__(self, answers):
                self._answers = answers

            def get(self, url, timeout=None):
                # An answer may be one value, or a list of values —
                # one per attempt, so a page can 404 first and load
                # on a retry (flapping).
                answer = self._answers.get(url)
                if isinstance(answer, list):
                    answer = answer.pop(0) if answer else 404
                if isinstance(answer, Exception):
                    raise answer
                return _FakeResp(answer)

        class _FakeLiveClient:
            def __init__(self, urls, answers):
                self._urls = urls
                self.session = _FakeSession(answers)

            def get_sitemap_urls(self):
                return list(self._urls)

        urls = ["https://zaviamagazine.dev/article/good-one",
                "https://zaviamagazine.dev/article/dead-one",
                "https://zaviamagazine.dev/tools/cgpa-calculator",
                "https://zaviamagazine.dev/article/timeout-one",
                "https://zaviamagazine.dev/article/flappy-one"]
        answers = {urls[0]: 200, urls[1]: 404, urls[2]: 200,
                   urls[3]: ConnectionError("boom"),
                   urls[4]: [404, 200]}
        seen = []
        mixed = check_sitemap_live(_FakeLiveClient(urls, answers),
                                   progress=lambda d, t: seen.append((d, t)),
                                   retry_delay=0)
        clean = check_sitemap_live(_FakeLiveClient(urls[:1], {urls[0]: 200}),
                                   retry_delay=0)
        ok = (mixed["total_urls"] == 5 and len(mixed["broken"]) == 2
              and mixed["broken"][0]["url"] == urls[1] and mixed["broken"][0]["status"] == 404
              and mixed["broken"][0]["attempts"] == 3
              and mixed["broken"][1]["url"] == urls[3] and mixed["broken"][1]["status"] is None
              and mixed["broken"][1]["attempts"] == 3
              and not mixed["ok"] and len(seen) == 5 and seen[-1] == (5, 5)
              and len(mixed["flapping"]) == 1
              and mixed["flapping"][0]["url"] == urls[4]
              and mixed["flapping"][0]["first_status"] == 404
              and mixed["flapping"][0]["attempts"] == 2
              and "1 flickered" in mixed["summary"]
              and clean["ok"] and clean["broken"] == [] and clean["flapping"] == [])
        detail = (f"mixed sitemap: {mixed['total_urls']} URLs, {len(mixed['broken'])} broken "
                  f"({mixed['broken'][0]['status']}, error — each after 3 attempts), "
                  f"{len(mixed['flapping'])} flapping (404 then 200 on attempt 2); "
                  f"clean sitemap: ok={clean['ok']}")
    except Exception as exc:
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    results.append(("Sitemap liveness check (offline fake sitemap)", ok, detail))

    # 11. Structured data (JSON-LD) checks (offline — synthetic
    # pages, no network). A page with a valid BlogPosting node
    # carrying headline/datePublished/author/image warns about
    # nothing; a page with no JSON-LD warns that it has none; a
    # page whose JSON-LD does not parse warns that it is broken
    # (and that no Article node was found); a page whose Article
    # node sits inside an @graph and is missing author and image
    # warns about exactly those two fields.
    try:
        class _FakeSchemaClient:
            def __init__(self, html_text):
                self._html = html_text

            def get_article(self, slug):
                return {"slug": slug, "url": "https://zaviamagazine.dev/article/" + slug,
                        "status": 200, "title": "Fake Article About Learning Python Fast", "html": self._html}

        def _schema_page(jsonld):
            head = ("<html><head><title>Fake Article</title>"
                    '<link rel="canonical" href="https://zaviamagazine.dev/article/fake">'
                    '<meta name="description" content="A fine description that is long enough to pass the fifty character minimum.">'
                    '<meta property="og:title" content="Fake Article">'
                    '<meta property="og:description" content="A fine description.">'
                    '<meta property="og:image" content="https://example.com/fake.jpg">'
                    '<meta property="og:image:alt" content="A fake picture.">'
                    '<meta name="twitter:card" content="summary_large_image">')
            if jsonld is not None:
                head += '<script type="application/ld+json">' + jsonld + "</script>"
            # Short paragraphs (at most 100 words each) — one
            # 350-word paragraph would trip the long-paragraph
            # check (Day 28). Word count unchanged.
            return head + "</head><body><h1>Fake Article</h1><article><h2>A Section</h2><p><a href=\"/article/related-one\">word</a> " + "word " * 99 + "</p><p>" + "word " * 100 + "</p><p>" + "word " * 100 + "</p><p>" + "word " * 50 + "</p></article></body></html>"

        good_jsonld = ('{"@context":"https://schema.org","@type":"BlogPosting",'
                       '"headline":"Fake Article","datePublished":"2026-11-25T00:00:00Z",'
                       '"author":{"@type":"Person","name":"Uzair Malik"},'
                       '"image":"https://example.com/fake.jpg"}')
        graph_jsonld = ('{"@context":"https://schema.org","@graph":['
                        '{"@type":"Organization","name":"Zavia"},'
                        '{"@type":"BlogPosting","headline":"Fake Article",'
                        '"datePublished":"2026-11-25T00:00:00Z"}]}')
        good = check_article(_FakeSchemaClient(_schema_page(good_jsonld)), "fake")
        no_ld = check_article(_FakeSchemaClient(_schema_page(None)), "fake")
        broken = check_article(_FakeSchemaClient(_schema_page("{not json")), "fake")
        graph = check_article(_FakeSchemaClient(_schema_page(graph_jsonld)), "fake")
        ok = (good["article_schema_found"] and good["article_schema_type"] == "BlogPosting"
              and good["jsonld_blocks"] == 1 and good["jsonld_invalid"] == 0
              and good["schema_headline_found"] and good["schema_date_published_found"]
              and good["schema_author_found"] and good["schema_image_found"]
              and not good["warnings"]
              and not no_ld["jsonld_found"]
              and any("no structured data (JSON-LD)" in w for w in no_ld["warnings"])
              and broken["jsonld_blocks"] == 1 and broken["jsonld_invalid"] == 1
              and any("structured data is broken" in w for w in broken["warnings"])
              and any("no Article structured data" in w for w in broken["warnings"])
              and graph["article_schema_found"] and graph["article_schema_type"] == "BlogPosting"
              and graph["schema_headline_found"] and graph["schema_date_published_found"]
              and not graph["schema_author_found"] and not graph["schema_image_found"]
              and any("structured data is missing author, image" in w for w in graph["warnings"]))
        detail = (f"good: schema={good['article_schema_type']}, warnings={len(good['warnings'])}; "
                  f"no JSON-LD: warnings={len(no_ld['warnings'])}; "
                  f"broken: invalid={broken['jsonld_invalid']}, warnings={len(broken['warnings'])}; "
                  f"@graph: warnings={len(graph['warnings'])}")
    except Exception as exc:
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    results.append(("Structured data (JSON-LD) checks (offline synthetic pages)", ok, detail))

    # 12. Title length + image alt-text checks (offline — synthetic
    # pages, no network). A title over 60 chars warns that Google
    # cuts it off; a title under 30 chars warns it is very short; a
    # 30-60 char title warns about neither. A picture in the article
    # body with no alt attribute (or an empty one) is counted and
    # warned about; a page with no <article> tag makes no alt claim
    # (image_count stays None, no alt warning).
    try:
        class _FakeAltClient:
            def __init__(self, html_text, title):
                self._html = html_text
                self._title = title

            def get_article(self, slug):
                return {"slug": slug, "url": "https://zaviamagazine.dev/article/" + slug,
                        "status": 200, "title": self._title, "html": self._html}

        def _alt_page(title, images):
            head = ("<html><head><title>" + title + "</title>"
                    '<link rel="canonical" href="https://zaviamagazine.dev/article/fake">'
                    '<meta name="description" content="A fine description that is long enough to pass the fifty character minimum.">'
                    '<meta property="og:title" content="Fake Article">'
                    '<meta property="og:description" content="A fine description.">'
                    '<meta property="og:image" content="https://example.com/fake.jpg">'
                    '<meta property="og:image:alt" content="A fake picture.">'
                    '<meta name="twitter:card" content="summary_large_image">'
                    '<script type="application/ld+json">{"@context":"https://schema.org","@type":"BlogPosting",'
                    '"headline":"Fake Article","datePublished":"2026-11-25T00:00:00Z",'
                    '"author":{"@type":"Person","name":"Uzair Malik"},'
                    '"image":"https://example.com/fake.jpg"}</script></head>')
            # Short paragraphs (at most 100 words each) — one
            # 350-word paragraph would trip the long-paragraph
            # check (Day 28). Word count unchanged.
            body = ("<body><h1>" + title + "</h1><article><h2>A Section</h2><p><a href=\"/article/related-one\">word</a> " + "word " * 99 + "</p><p>" + "word " * 100 + "</p><p>" + "word " * 100 + "</p><p>" + "word " * 50 + "</p>"
                    + images + "</article></body></html>")
            return head + body

        good_title = "Fake Article About Learning Python Fast"  # 39 chars
        long_title = "Fake Article About Learning Python Fast for Students in Pakistan Today"  # 70 chars
        short_title = "Fake Article"  # 12 chars
        good = check_article(_FakeAltClient(
            _alt_page(good_title, '<img src="https://example.com/a.jpg" alt="A picture.">'),
            good_title), "fake")
        long_t = check_article(_FakeAltClient(_alt_page(long_title, ""), long_title), "fake")
        short_t = check_article(_FakeAltClient(_alt_page(short_title, ""), short_title), "fake")
        bad_alt = check_article(_FakeAltClient(
            _alt_page(good_title,
                      '<img src="a.jpg"><img src="b.jpg" alt="">'
                      '<img src="c.jpg" alt="Described.">'),
            good_title), "fake")
        no_tag_page = ("<html><head><title>" + good_title + "</title></head><body><h1>"
                       + good_title + "</h1>"
                       '<img src="https://example.com/a.jpg"></body></html>')
        no_tag = check_article(_FakeAltClient(no_tag_page, good_title), "fake")
        ok = (good["title_length"] == 39 and good["image_count"] == 1
              and good["images_missing_alt"] == 0 and not good["warnings"]
              and long_t["title_length"] == 70
              and any("title is long (70 chars)" in w for w in long_t["warnings"])
              and short_t["title_length"] == 12
              and any("title is very short (12 chars)" in w for w in short_t["warnings"])
              and bad_alt["image_count"] == 3 and bad_alt["images_missing_alt"] == 2
              and any("2 images in the article have no alt text" in w for w in bad_alt["warnings"])
              and no_tag["image_count"] is None and no_tag["images_missing_alt"] is None
              and not any("alt text" in w for w in no_tag["warnings"]))
        detail = (f"good: title={good['title_length']} chars, images={good['image_count']}, "
                  f"missing alt={good['images_missing_alt']}, warnings={len(good['warnings'])}; "
                  f"long title: {long_t['title_length']} chars, warnings={len(long_t['warnings'])}; "
                  f"short title: {short_t['title_length']} chars, warnings={len(short_t['warnings'])}; "
                  f"bad alt: images={bad_alt['image_count']}, missing alt={bad_alt['images_missing_alt']}; "
                  f"no <article>: images={no_tag['image_count']}")
    except Exception as exc:
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    results.append(("Title length + image alt-text checks (offline synthetic pages)", ok, detail))

    # 13. Crawl-files check (offline — fake client, no network).
    # A good robots.txt (Sitemap line naming Zavia, no Disallow: /)
    # plus a live llms.txt is OK with no failures or warnings; a
    # robots.txt that Disallows / for every crawler is a failure
    # (blocks_all) — but the same Disallow under a Googlebot-only
    # group is NOT; a missing robots.txt is a failure and a missing
    # llms.txt is only a warning; a robots.txt with no Sitemap line
    # warns; an unreachable robots.txt (request error) is a failure
    # that says it could not be checked. Two User-agent lines in a
    # row are one group, so a Disallow after both still counts.
    try:
        class _FakeTextResp:
            def __init__(self, status, text=""):
                self.status_code = status
                self.text = text

        class _FakeTextSession:
            def __init__(self, answers):
                self._answers = answers

            def get(self, url, timeout=None):
                answer = self._answers.get(url)
                if isinstance(answer, Exception):
                    raise answer
                status, text = answer
                return _FakeTextResp(status, text)

        class _FakeCrawlClient:
            def __init__(self, answers):
                self.base_url = "https://zaviamagazine.dev"
                self.session = _FakeTextSession(answers)

        good_robots = ("User-agent: *\nDisallow: /api/\nDisallow: /admin/\n"
                       "Sitemap: https://zaviamagazine.dev/sitemap.xml\n")
        blocked_robots = ("User-agent: *\nDisallow: /\n"
                          "Sitemap: https://zaviamagazine.dev/sitemap.xml\n")
        google_only_robots = ("User-agent: Googlebot\nDisallow: /\n"
                              "User-agent: *\nDisallow: /api/\n"
                              "Sitemap: https://zaviamagazine.dev/sitemap.xml\n")
        two_agent_robots = ("User-agent: *\nUser-agent: Bingbot\nDisallow: /\n"
                            "Sitemap: https://zaviamagazine.dev/sitemap.xml\n")
        no_sitemap_robots = "User-agent: *\nDisallow: /api/\n"
        base = "https://zaviamagazine.dev"
        good = check_crawl_files(_FakeCrawlClient(
            {base + "/robots.txt": (200, good_robots), base + "/llms.txt": (200, "# Zavia\n")}))
        blocked = check_crawl_files(_FakeCrawlClient(
            {base + "/robots.txt": (200, blocked_robots), base + "/llms.txt": (200, "# Zavia\n")}))
        google_only = check_crawl_files(_FakeCrawlClient(
            {base + "/robots.txt": (200, google_only_robots), base + "/llms.txt": (200, "# Zavia\n")}))
        two_agent = check_crawl_files(_FakeCrawlClient(
            {base + "/robots.txt": (200, two_agent_robots), base + "/llms.txt": (200, "# Zavia\n")}))
        missing = check_crawl_files(_FakeCrawlClient(
            {base + "/robots.txt": (404, ""), base + "/llms.txt": (404, "")}))
        no_sitemap = check_crawl_files(_FakeCrawlClient(
            {base + "/robots.txt": (200, no_sitemap_robots), base + "/llms.txt": (200, "# Zavia\n")}))
        unreachable = check_crawl_files(_FakeCrawlClient(
            {base + "/robots.txt": ConnectionError("boom"), base + "/llms.txt": (200, "# Zavia\n")}))
        parsed = _parse_robots("User-agent: * # a comment\nDisallow: /api/\n"
                               "Sitemap: https://zaviamagazine.dev/sitemap.xml\n")
        ok = (good["ok"] and good["robots_found"] and good["robots_has_sitemap"]
              and good["robots_sitemap_url"] == "https://zaviamagazine.dev/sitemap.xml"
              and not good["robots_blocks_all"] and good["llms_found"]
              and not good["failures"] and not good["warnings"]
              and not blocked["ok"] and blocked["robots_blocks_all"]
              and any("Disallows /" in f for f in blocked["failures"])
              and google_only["ok"] and not google_only["robots_blocks_all"]
              and not two_agent["ok"] and two_agent["robots_blocks_all"]
              and not missing["ok"] and not missing["robots_found"]
              and any("robots.txt returned HTTP 404" in f for f in missing["failures"])
              and not missing["llms_found"]
              and any("llms.txt returned HTTP 404" in w for w in missing["warnings"])
              and no_sitemap["ok"] and not no_sitemap["robots_has_sitemap"]
              and any("no Sitemap: line" in w for w in no_sitemap["warnings"])
              and not unreachable["ok"]
              and any("could not be checked" in f for f in unreachable["failures"])
              and parsed["sitemap_urls"] == ["https://zaviamagazine.dev/sitemap.xml"]
              and parsed["disallowed"] == ["/api/"] and not parsed["blocks_all"])
        detail = (f"good: ok={good['ok']}, failures={len(good['failures'])}, warnings={len(good['warnings'])}; "
                  f"blocked: ok={blocked['ok']}, blocks_all={blocked['robots_blocks_all']}; "
                  f"google-only: ok={google_only['ok']}, blocks_all={google_only['robots_blocks_all']}; "
                  f"two-agent: blocks_all={two_agent['robots_blocks_all']}; "
                  f"missing: ok={missing['ok']}, failures={len(missing['failures'])}, warnings={len(missing['warnings'])}; "
                  f"no sitemap line: warnings={len(no_sitemap['warnings'])}; "
                  f"unreachable: ok={unreachable['ok']}")
    except Exception as exc:
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    results.append(("Crawl-files check (offline fake robots.txt / llms.txt)", ok, detail))

    # 14. Broken in-body image checks (offline — synthetic pages + a
    # fake session, no network). A picture in the article body that
    # 404s warns that it does not load; a picture whose fetch fails
    # outright is unknown, not broken — it warns that it could not be
    # checked, with no "does not load". A page whose pictures all load
    # warns about nothing. data: URIs and <img> tags with no src are
    # skipped (they are not links to fetch), and more than 10 pictures
    # are capped — the rest are reported as skipped. An &amp; in a
    # picture URL is unescaped before fetching (a Next.js image URL
    # with &amp; taken raw returns HTTP 400 — a false "broken" flag
    # caught live on Day 14), so the good page here carries one.
    try:
        class _FakePicResp:
            def __init__(self, status):
                self.status_code = status

            def close(self):
                pass

        class _FakePicSession:
            def __init__(self, answers):
                self._answers = answers

            def get(self, url, timeout=None, stream=False):
                answer = self._answers.get(url, 404)
                if isinstance(answer, Exception):
                    raise answer
                return _FakePicResp(answer)

        class _FakePicClient:
            def __init__(self, html_text, answers):
                self._html = html_text
                self.session = _FakePicSession(answers)

            def get_article(self, slug):
                return {"slug": slug, "url": "https://zaviamagazine.dev/article/" + slug,
                        "status": 200, "title": "Fake Article About Learning Python Fast", "html": self._html}

        def _pic_page(images):
            head = ("<html><head><title>Fake Article</title>"
                    '<link rel="canonical" href="https://zaviamagazine.dev/article/fake">'
                    '<meta name="description" content="A fine description that is long enough to pass the fifty character minimum.">'
                    '<meta property="og:title" content="Fake Article">'
                    '<meta property="og:description" content="A fine description.">'
                    '<meta property="og:image" content="https://example.com/og.jpg">'
                    '<meta property="og:image:alt" content="A fake picture.">'
                    '<meta name="twitter:card" content="summary_large_image">'
                    '<script type="application/ld+json">{"@context":"https://schema.org","@type":"BlogPosting",'
                    '"headline":"Fake Article","datePublished":"2026-11-25T00:00:00Z",'
                    '"author":{"@type":"Person","name":"Uzair Malik"},'
                    '"image":"https://example.com/og.jpg"}</script></head>')
            # Short paragraphs (at most 100 words each) — one
            # 350-word paragraph would trip the long-paragraph
            # check (Day 28). Word count unchanged.
            body = ("<body><h1>Fake Article</h1><article><h2>A Section</h2><p><a href=\"/article/related-one\">word</a> " + "word " * 99 + "</p><p>" + "word " * 100 + "</p><p>" + "word " * 100 + "</p><p>" + "word " * 50 + "</p>"
                    + images + "</article></body></html>")
            return head + body

        good_pic = "https://example.com/good.jpg?a=1&b=2"
        broken_pic = "https://example.com/broken.jpg"
        slow_pic = "https://example.com/slow.jpg"
        answers = {"https://example.com/good.jpg": 200, good_pic: 200,
                   broken_pic: 404,
                   slow_pic: ConnectionError("timed out"),
                   "https://example.com/og.jpg": 200}
        good = check_article(_FakePicClient(
            _pic_page('<img src="https://example.com/good.jpg?a=1&amp;b=2" alt="A good picture.">'
                      '<img src="data:image/png;base64,iVBORw0KGgo=" alt="Embedded.">'
                      '<img alt="No src at all.">'),
            answers), "fake")
        broken = check_article(_FakePicClient(
            _pic_page('<img src="https://example.com/good.jpg" alt="A good picture.">'
                      '<img src="https://example.com/broken.jpg" alt="A broken picture.">'),
            answers), "fake")
        slow = check_article(_FakePicClient(
            _pic_page('<img src="https://example.com/good.jpg" alt="A good picture.">'
                      '<img src="https://example.com/slow.jpg" alt="A slow picture.">'),
            answers), "fake")
        many_answers = dict(answers)
        many_answers.update({f"https://example.com/pic{i}.jpg": 200 for i in range(11)})
        many = check_article(_FakePicClient(
            _pic_page("".join(f'<img src="https://example.com/pic{i}.jpg" alt="Picture {i}.">' for i in range(11))),
            many_answers), "fake")
        ok = (good["image_broken"] == [] and good["image_unchecked"] == []
              and good["images_checked"] == 1 and good["images_skipped"] == 0
              and not good["warnings"]
              and len(broken["image_broken"]) == 1
              and broken["image_broken"][0] == {"url": broken_pic, "status": 404}
              and broken["images_checked"] == 2
              and any("not load" in w for w in broken["warnings"])
              and slow["image_broken"] == [] and len(slow["image_unchecked"]) == 1
              and slow["image_unchecked"][0]["url"] == slow_pic
              and any("could not be checked" in w for w in slow["warnings"])
              and not any("not load" in w for w in slow["warnings"])
              and many["images_checked"] == 10 and many["images_skipped"] == 1
              and any("were not checked" in w for w in many["warnings"]))
        detail = (f"good: checked={good['images_checked']}, broken={len(good['image_broken'])}, warnings={len(good['warnings'])}; "
                  f"broken: {broken['image_broken']}; "
                  f"slow: unchecked={len(slow['image_unchecked'])}, warnings={len(slow['warnings'])}; "
                  f"many: checked={many['images_checked']}, skipped={many['images_skipped']}")
    except Exception as exc:
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    results.append(("Broken in-body image checks (offline synthetic pages)", ok, detail))

    # 15. Non-article pages check (Day 15 — offline synthetic pages
    # + a fake sitemap, no network, plus a small live sample). A good
    # page (title 30-60 chars, description 50-160, one H1, canonical
    # pointing at itself) is OK with no warnings; a page with a long
    # title, no description, two H1s and a canonical pointing at a
    # different page warns about all four but still loads; a page
    # with no title and no canonical fails; a 404 page fails. The
    # sitemap sweep checks only non-article URLs — article URLs are
    # never fetched — and reports progress once per page.
    try:
        class _FakePageResp:
            def __init__(self, status, text=""):
                self.status_code = status
                self.text = text

        class _FakePageSession:
            def __init__(self, answers):
                self._answers = answers
                self.fetched = []

            def get(self, url, timeout=None):
                self.fetched.append(url)
                status, text = self._answers.get(url, (404, ""))
                return _FakePageResp(status, text)

        class _FakePageClient:
            def __init__(self, urls, answers):
                self.base_url = "https://zaviamagazine.dev"
                self.session = _FakePageSession(answers)
                self._urls = urls

            def get_sitemap_urls(self):
                return list(self._urls)

        def _page_html(title=None, description=None, canonical=None, h1s=1, h1_text=None):
            head = "<html><head>"
            if title is not None:
                head += "<title>" + title + "</title>"
            if description is not None:
                head += '<meta name="description" content="' + description + '">'
            if canonical is not None:
                head += '<link rel="canonical" href="' + canonical + '">'
            head += "</head><body>"
            for i in range(h1s):
                # The first H1 says what the page is about (Day 17:
                # the title-vs-H1 check compares it with the <title>)
                # — a page whose H1 is just "Heading 1" would warn
                # that its title and H1 say different things.
                text = h1_text if (h1_text is not None and i == 0) else f"Heading {i + 1}"
                head += f"<h1>{text}</h1>"
            return head + "<p>Some page content here.</p></body></html>"

        good_title = "Fake Tools Page About Calculators Here"  # 38 chars
        long_title = "Fake Tools Page About Calculators for Students in Pakistan Today Here"  # 69 chars
        good_desc = ("A fine description that is long enough to pass the fifty character "
                     "minimum for a tools page.")
        base = "https://zaviamagazine.dev"
        good_url = base + "/tools/fake-tool"
        bad_url = base + "/tools/bad-tool"
        missing_url = base + "/tools/missing-tool"
        dead_url = base + "/tools/dead-tool"
        pages = {
            good_url: (200, _page_html(good_title, good_desc, good_url, h1s=1, h1_text=good_title)),
            bad_url: (200, _page_html(long_title, None, base + "/tools/other-tool", h1s=2)),
            missing_url: (200, _page_html(None, good_desc, None, h1s=1)),
            dead_url: (404, "<html><head><title>Not found</title></head><body></body></html>"),
        }
        fake_client = _FakePageClient(list(pages), pages)
        good = check_page(fake_client, good_url)
        bad = check_page(fake_client, bad_url)
        missing = check_page(fake_client, missing_url)
        dead = check_page(fake_client, dead_url)
        sitemap_urls = [base + "/article/some-article", base + "/article/other-article",
                        good_url, bad_url, missing_url]
        sweep_client = _FakePageClient(sitemap_urls, pages)
        seen = []
        sweep = check_sitemap_pages(sweep_client, progress=lambda d, t: seen.append((d, t)))
        offline_ok = (
            good["ok"] and not good["warnings"] and good["title_length"] == 38
            and good["description_length"] == len(good_desc)
            and good["h1_count"] == 1 and good["canonical_matches"]
            and bad["ok"] and bad["title_length"] == 69
            and any("title is long (69 chars)" in w for w in bad["warnings"])
            and any("no meta description" in w for w in bad["warnings"])
            and any("2 <h1>" in w for w in bad["warnings"])
            and any("canonical points to a different page" in w for w in bad["warnings"])
            and not missing["ok"] and not missing["title_found"]
            and not missing["canonical_found"]
            and not dead["ok"] and dead["status"] == 404
            and sweep["checked"] == 3 and sweep["failed"] == 1 and sweep["warned"] == 1
            and sweep["failed_urls"] == [missing_url] and sweep["warned_urls"] == [bad_url]
            and len(seen) == 3 and seen[-1] == (3, 3)
            and not any("/article/" in u for u in sweep_client.session.fetched)
        )
        detail_offline = (f"good: ok={good['ok']}, warnings={len(good['warnings'])}; "
                          f"bad: warnings={len(bad['warnings'])}; "
                          f"missing: ok={missing['ok']}; dead: status={dead['status']}; "
                          f"sweep: checked={sweep['checked']}, failed={sweep['failed']}, "
                          f"warned={sweep['warned']}, fetched={len(sweep_client.session.fetched)} URLs (no articles)")
        # Live sample: the first 3 non-article pages in the real sitemap.
        try:
            live = check_sitemap_pages(client, limit=3)
            live_ok = (live["checked"] == 3 and "failed" in live and "warned" in live
                       and all("title_found" in r and "h1_count" in r for r in live["results"]))
            detail = detail_offline + (f"; live sample: {live['checked']} pages checked, "
                                       f"{live['failed']} failed, {live['warned']} with warnings")
            ok = offline_ok and live_ok
        except ZaviaError as exc:
            ok, detail = False, detail_offline + f"; live sample failed: {exc}"
    except Exception as exc:
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    results.append(("Non-article pages check (offline synthetic pages + live sample)", ok, detail))

    # 16. Noindex check (Day 16 — offline synthetic pages + a fake
    # sitemap, no network, plus a small live sample). A robots meta
    # tag saying noindex (or a googlebot one, or content="none", or
    # the attributes in the other order — content before name) is
    # flagged with its source, and warns that the page will be
    # dropped from search results — but the page still loads, so it
    # is a warning, not a failure. "index, follow" and no meta tag
    # at all are clean. The sitemap sweep flags only the 200 pages
    # that say noindex: a 404 page is skipped (its tag does not
    # matter — the page is already broken) and a fetch that fails
    # outright is unchecked (unknown, not noindexed). Progress is
    # called once per URL.
    try:
        class _FakeNoindexArticleClient:
            def __init__(self, html_text):
                self._html = html_text

            def get_article(self, slug):
                return {"slug": slug, "url": "https://zaviamagazine.dev/article/" + slug,
                        "status": 200, "title": "Fake Article About Learning Python Fast", "html": self._html}

        class _FakeNoindexResp:
            def __init__(self, status, text=""):
                self.status_code = status
                self.text = text

        class _FakeNoindexSession:
            def __init__(self, answers):
                self._answers = answers

            def get(self, url, timeout=None):
                answer = self._answers.get(url)
                if isinstance(answer, Exception):
                    raise answer
                status, text = answer
                return _FakeNoindexResp(status, text)

        class _FakeNoindexSitemapClient:
            def __init__(self, urls, answers):
                self.base_url = "https://zaviamagazine.dev"
                self.session = _FakeNoindexSession(answers)
                self._urls = urls

            def get_sitemap_urls(self):
                return list(self._urls)

        def _noindex_page(robots_meta="", canonical="https://zaviamagazine.dev/article/fake"):
            head = ("<html><head><title>Fake Article About Learning Python Fast</title>"
                    f'<link rel="canonical" href="{canonical}">'
                    '<meta name="description" content="A fine description that is long enough to pass the fifty character minimum.">'
                    '<meta property="og:title" content="Fake Article">'
                    '<meta property="og:description" content="A fine description.">'
                    '<meta property="og:image" content="https://example.com/fake.jpg">'
                    '<meta property="og:image:alt" content="A fake picture.">'
                    '<meta name="twitter:card" content="summary_large_image">'
                    '<script type="application/ld+json">{"@context":"https://schema.org","@type":"BlogPosting",'
                    '"headline":"Fake Article","datePublished":"2026-11-25T00:00:00Z",'
                    '"author":{"@type":"Person","name":"Uzair Malik"},'
                    '"image":"https://example.com/fake.jpg"}</script>')
            if robots_meta:
                head += robots_meta
            # Short paragraphs (at most 100 words each) — one
            # 350-word paragraph would trip the long-paragraph
            # check (Day 28). Word count unchanged.
            return head + "</head><body><h1>Fake Article</h1><article><h2>A Section</h2><p><a href=\"/article/related-one\">word</a> " + "word " * 99 + "</p><p>" + "word " * 100 + "</p><p>" + "word " * 100 + "</p><p>" + "word " * 50 + "</p></article></body></html>"

        robots_noindex = check_article(
            _FakeNoindexArticleClient(_noindex_page('<meta name="robots" content="noindex, follow">')), "fake")
        googlebot_noindex = check_article(
            _FakeNoindexArticleClient(_noindex_page('<meta name="googlebot" content="noindex">')), "fake")
        reversed_attrs = check_article(
            _FakeNoindexArticleClient(_noindex_page('<meta content="noindex" name="robots">')), "fake")
        none_noindex = check_article(
            _FakeNoindexArticleClient(_noindex_page('<meta name="robots" content="none">')), "fake")
        index_follow = check_article(
            _FakeNoindexArticleClient(_noindex_page('<meta name="robots" content="index, follow">')), "fake")
        no_meta = check_article(
            _FakeNoindexArticleClient(_noindex_page()), "fake")
        base = "https://zaviamagazine.dev"
        good_url = base + "/tools/good-tool"
        noindex_url = base + "/tools/noindex-tool"
        dead_url = base + "/tools/dead-tool"
        timeout_url = base + "/tools/timeout-tool"
        pages = {
            good_url: (200, _noindex_page("", canonical=good_url)),
            noindex_url: (200, _noindex_page('<meta name="robots" content="noindex, follow">', canonical=noindex_url)),
            dead_url: (404, ""),
            timeout_url: ConnectionError("boom"),
        }
        page_client = _FakeNoindexSitemapClient(list(pages), pages)
        good_page = check_page(page_client, good_url)
        noindex_page = check_page(page_client, noindex_url)
        sitemap_urls = [good_url, noindex_url, dead_url, timeout_url]
        sweep_client = _FakeNoindexSitemapClient(sitemap_urls, pages)
        seen = []
        sweep = check_sitemap_noindex(sweep_client, progress=lambda d, t: seen.append((d, t)))
        clean = check_sitemap_noindex(_FakeNoindexSitemapClient([good_url], pages))
        offline_ok = (
            robots_noindex["noindex_found"] and robots_noindex["noindex_source"] == 'meta name="robots"'
            and robots_noindex["ok"] and len(robots_noindex["warnings"]) == 1
            and any("tells Google not to index it" in w for w in robots_noindex["warnings"])
            and googlebot_noindex["noindex_found"]
            and googlebot_noindex["noindex_source"] == 'meta name="googlebot"'
            and reversed_attrs["noindex_found"]
            and reversed_attrs["noindex_source"] == 'meta name="robots"'
            and none_noindex["noindex_found"]
            and not index_follow["noindex_found"] and index_follow["noindex_source"] is None
            and not index_follow["warnings"]
            and not no_meta["noindex_found"] and not no_meta["warnings"]
            and good_page["ok"] and not good_page["noindex_found"] and not good_page["warnings"]
            and noindex_page["ok"] and noindex_page["noindex_found"]
            and len(noindex_page["warnings"]) == 1
            and any("tells Google not to index it" in w for w in noindex_page["warnings"])
            and sweep["total_urls"] == 4 and len(sweep["checked"]) == 2
            and sweep["noindexed"] == [{"url": noindex_url, "source": 'meta name="robots"'}]
            and sweep["skipped"] == [{"url": dead_url, "status": 404}]
            and len(sweep["unchecked"]) == 1 and sweep["unchecked"][0]["url"] == timeout_url
            and not sweep["ok"] and len(seen) == 4 and seen[-1] == (4, 4)
            and clean["ok"] and clean["noindexed"] == [] and len(clean["checked"]) == 1
        )
        detail_offline = (f"robots noindex: found={robots_noindex['noindex_found']}, source={robots_noindex['noindex_source']}, warnings={len(robots_noindex['warnings'])}; "
                          f"googlebot: found={googlebot_noindex['noindex_found']}; "
                          f"reversed attrs: found={reversed_attrs['noindex_found']}; "
                          f"none: found={none_noindex['noindex_found']}; "
                          f"index,follow: found={index_follow['noindex_found']}, warnings={len(index_follow['warnings'])}; "
                          f"no meta: found={no_meta['noindex_found']}, warnings={len(no_meta['warnings'])}; "
                          f"page: good ok={good_page['ok']}, noindex warnings={len(noindex_page['warnings'])}; "
                          f"sweep: checked={len(sweep['checked'])}, noindexed={len(sweep['noindexed'])}, "
                          f"skipped={len(sweep['skipped'])}, unchecked={len(sweep['unchecked'])}")
        # Live sample: the first 5 URLs in the real sitemap.
        try:
            live = check_sitemap_noindex(client, limit=5)
            live_ok = (live["total_urls"] == 5 and len(live["checked"]) + len(live["skipped"]) + len(live["unchecked"]) == 5
                       and all(isinstance(c["noindex_found"], bool) for c in live["checked"])
                       and isinstance(live["ok"], bool))
            detail = detail_offline + (f"; live sample: {live['total_urls']} URLs checked, "
                                       f"{len(live['noindexed'])} noindexed, {len(live['unchecked'])} unchecked")
            ok = offline_ok and live_ok
        except ZaviaError as exc:
            ok, detail = False, detail_offline + f"; live sample failed: {exc}"
    except Exception as exc:
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    results.append(("Noindex check (offline synthetic pages + fake sitemap + live sample)", ok, detail))

    # 17. Title vs H1 check (Day 17 — offline synthetic pages, no
    # network). The <title> and the first <h1> should say the same
    # thing — Google uses both to understand what the page is about.
    # The check is forgiving: the site-name suffix (" | Zavia") is
    # stripped from the title, case and extra words do not matter
    # (either side may contain the other), but a title and an H1
    # that share nothing are a mismatch. A page with no H1 makes no
    # title-vs-H1 claim (the missing H1 is already warned about).
    # The same check runs on non-article pages (check_page).
    try:
        from zavia_agent.seo import _first_h1_text, _title_matches_h1

        class _FakeH1Client:
            def __init__(self, html_text, title):
                self._html = html_text
                self._title = title

            def get_article(self, slug):
                return {"slug": slug, "url": "https://zaviamagazine.dev/article/" + slug,
                        "status": 200, "title": self._title, "html": self._html}

        def _h1_page(title_tag, h1):
            head = ("<html><head><title>" + title_tag + "</title>"
                    '<link rel="canonical" href="https://zaviamagazine.dev/article/fake">'
                    '<meta name="description" content="A fine description that is long enough to pass the fifty character minimum.">'
                    '<meta property="og:title" content="Fake Article">'
                    '<meta property="og:description" content="A fine description.">'
                    '<meta property="og:image" content="https://example.com/fake.jpg">'
                    '<meta property="og:image:alt" content="A fake picture.">'
                    '<meta name="twitter:card" content="summary_large_image">'
                    '<script type="application/ld+json">{"@context":"https://schema.org","@type":"BlogPosting",'
                    '"headline":"Fake Article","datePublished":"2026-11-25T00:00:00Z",'
                    '"author":{"@type":"Person","name":"Uzair Malik"},'
                    '"image":"https://example.com/fake.jpg"}</script></head>')
            body = "<body>"
            if h1 is not None:
                body += "<h1>" + h1 + "</h1>"
            # Short paragraphs (at most 100 words each) — one
            # 350-word paragraph would trip the long-paragraph
            # check (Day 28). Word count unchanged.
            return head + body + "<article><h2>A Section</h2><p><a href=\"/article/related-one\">word</a> " + "word " * 99 + "</p><p>" + "word " * 100 + "</p><p>" + "word " * 100 + "</p><p>" + "word " * 50 + "</p></article></body></html>"

        # Title carries the site suffix, H1 does not — same thing.
        matching = check_article(_FakeH1Client(
            _h1_page("Fake Article About Learning Python Fast | Zavia",
                     "Fake Article About Learning Python Fast"),
            "Fake Article About Learning Python Fast | Zavia"), "fake")
        # Title adds a guide word the H1 does not have — still fine.
        longer_title = check_article(_FakeH1Client(
            _h1_page("Fake Article About Learning Python Fast (2026 Guide)",
                     "Fake Article About Learning Python Fast"),
            "Fake Article About Learning Python Fast (2026 Guide)"), "fake")
        # Title and H1 say different things — a mismatch warning.
        mismatch = check_article(_FakeH1Client(
            _h1_page("Fake Article About Learning Python Fast",
                     "Something Completely Different"),
            "Fake Article About Learning Python Fast"), "fake")
        # No H1 at all — no title-vs-H1 claim (the missing H1 is
        # already warned about; title_matches_h1 stays True).
        no_h1 = check_article(_FakeH1Client(
            _h1_page("Fake Article About Learning Python Fast", None),
            "Fake Article About Learning Python Fast"), "fake")

        class _FakeH1Resp:
            def __init__(self, status, text=""):
                self.status_code = status
                self.text = text

        class _FakeH1Session:
            def __init__(self, answers):
                self._answers = answers

            def get(self, url, timeout=None):
                status, text = self._answers.get(url, (404, ""))
                return _FakeH1Resp(status, text)

        class _FakeH1PageClient:
            def __init__(self, answers):
                self.base_url = "https://zaviamagazine.dev"
                self.session = _FakeH1Session(answers)

        def _h1_page_html(url, title, h1):
            head = ("<html><head><title>" + title + "</title>"
                    '<meta name="description" content="A fine description that is long enough to pass the fifty character minimum.">'
                    f'<link rel="canonical" href="{url}">')
            return head + "</head><body><h1>" + h1 + "</h1><p>Content.</p></body></html>"

        base = "https://zaviamagazine.dev"
        good_page_url = base + "/tools/fake-tool"
        bad_page_url = base + "/tools/other-tool"
        page_answers = {
            good_page_url: (200, _h1_page_html(good_page_url,
                                              "Fake Tools Page About Calculators Here | Zavia",
                                              "Fake Tools Page About Calculators Here")),
            bad_page_url: (200, _h1_page_html(bad_page_url,
                                              "Fake Tools Page About Calculators Here",
                                              "A Different Heading Entirely")),
        }
        page_client = _FakeH1PageClient(page_answers)
        good_page = check_page(page_client, good_page_url)
        bad_page = check_page(page_client, bad_page_url)
        ok = (matching["title_matches_h1"] is True
              and matching["h1_text"] == "Fake Article About Learning Python Fast"
              and not matching["warnings"]
              and longer_title["title_matches_h1"] is True
              and not longer_title["warnings"]
              and mismatch["title_matches_h1"] is False
              and mismatch["h1_text"] == "Something Completely Different"
              and any("title and H1 say different things" in w for w in mismatch["warnings"])
              and no_h1["h1_text"] == "" and no_h1["title_matches_h1"] is True
              and not any("say different things" in w for w in no_h1["warnings"])
              and _first_h1_text('<h1>First <span>Heading</span></h1><h1>Second</h1>') == "First Heading"
              and _first_h1_text("<p>No heading here</p>") == ""
              and _title_matches_h1("How to Learn Python | Zavia", "How to Learn Python")
              and _title_matches_h1("How to Learn Python — Zavia Magazine", "HOW TO LEARN PYTHON")
              and _title_matches_h1("How to Learn Python", "How to Learn Python (2026 Guide)")
              and not _title_matches_h1("How to Learn Python", "How to Cook Biryani")
              and _title_matches_h1("", "Some Heading")
              and _title_matches_h1("Some Title", "")
              and good_page["title_matches_h1"] is True and not good_page["warnings"]
              and bad_page["title_matches_h1"] is False
              and any("title and H1 say different things" in w for w in bad_page["warnings"]))
        detail = (f"matching: matches={matching['title_matches_h1']}, warnings={len(matching['warnings'])}; "
                  f"longer title: matches={longer_title['title_matches_h1']}, warnings={len(longer_title['warnings'])}; "
                  f"mismatch: matches={mismatch['title_matches_h1']}, warnings={len(mismatch['warnings'])}; "
                  f"no H1: h1_text={no_h1['h1_text']!r}, matches={no_h1['title_matches_h1']}; "
                  f"page: good matches={good_page['title_matches_h1']}, bad matches={bad_page['title_matches_h1']}")
    except Exception as exc:
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    results.append(("Title vs H1 check (offline synthetic pages + pages)", ok, detail))

    # 18. Sitemap coverage check (Day 18 — offline fake sitemap +
    # listing pages, no network, plus a small live run). The
    # homepage and category pages link to articles — every linked
    # article should also be in the sitemap, or Google may never
    # discover it. An article linked live but missing from the
    # sitemap is reported with the listing page(s) that link to it;
    # a category page that 404s is skipped (its links cannot be
    # seen — unknown, not missing) and one whose fetch fails
    # outright is unchecked. Comparison is by path, so a link on
    # the vercel.app host still matches a sitemap entry on
    # zaviamagazine.dev. Progress is called once per listing page.
    try:
        from zavia_agent.seo import check_sitemap_coverage

        class _FakeCoverageResp:
            def __init__(self, status, text=""):
                self.status_code = status
                self.text = text

        class _FakeCoverageSession:
            def __init__(self, answers):
                self._answers = answers

            def get(self, url, timeout=None):
                answer = self._answers.get(url)
                if isinstance(answer, Exception):
                    raise answer
                status, text = answer
                return _FakeCoverageResp(status, text)

        class _FakeCoverageClient:
            def __init__(self, urls, answers, base_url="https://zavia-magazine.vercel.app"):
                self.base_url = base_url
                self.session = _FakeCoverageSession(answers)
                self._urls = urls

            def get_sitemap_urls(self):
                return list(self._urls)

        def _listing_page(article_slugs):
            links = "".join(
                f'<a href="/article/{slug}">Read it</a>' for slug in article_slugs)
            return "<html><body><h1>Listing</h1>" + links + "</body></html>"

        dev = "https://zaviamagazine.dev"
        # The homepage is deliberately NOT in this fake sitemap, so
        # the homepage fallback kicks in: it is fetched on the
        # client's base_url (vercel.app), and its relative article
        # links resolve to that host — they must still match the
        # sitemap entries on zaviamagazine.dev (comparison is by
        # path, not host).
        sitemap_urls = [
            dev + "/category/students",
            dev + "/category/life",
            dev + "/category/broken",
            dev + "/category/slow",
            dev + "/article/in-sitemap-one",
            dev + "/article/in-sitemap-two",
            dev + "/article/never-linked",
        ]
        pages = {
            "https://zavia-magazine.vercel.app/": (200, _listing_page(["in-sitemap-one", "missing-article"])),
            dev + "/category/students": (200, _listing_page(["in-sitemap-two"])),
            dev + "/category/life": (200, _listing_page(["in-sitemap-one"])),
            dev + "/category/broken": (404, ""),
            dev + "/category/slow": ConnectionError("timed out"),
        }
        fake_client = _FakeCoverageClient(sitemap_urls, pages)
        seen = []
        report = check_sitemap_coverage(fake_client, progress=lambda d, t: seen.append((d, t)))
        clean_client = _FakeCoverageClient(
            [dev + "/", dev + "/article/in-sitemap-one"],
            {dev + "/": (200, _listing_page(["in-sitemap-one"]))},
            base_url=dev)
        clean = check_sitemap_coverage(clean_client)
        offline_ok = (
            report["total_sitemap_articles"] == 3
            and report["linked_articles"] == 3
            and len(report["missing"]) == 1
            and report["missing"][0]["url"] == dev + "/article/missing-article"
            and report["missing"][0]["found_on"] == ["https://zavia-magazine.vercel.app/"]
            and not report["ok"]
            and len(report["skipped"]) == 1 and report["skipped"][0] == {"url": dev + "/category/broken", "status": 404}
            and len(report["unchecked"]) == 1 and report["unchecked"][0]["url"] == dev + "/category/slow"
            and len(report["listing_pages"]) == 3
            and len(seen) == 5 and seen[-1] == (5, 5)
            and "1 missing from the sitemap" in report["summary"]
            and clean["ok"] and clean["missing"] == []
            and "all of them in the sitemap" in clean["summary"])
        detail_offline = (f"mixed: linked={report['linked_articles']}, missing={len(report['missing'])}, "
                          f"skipped={len(report['skipped'])}, unchecked={len(report['unchecked'])}, "
                          f"ok={report['ok']}; clean: ok={clean['ok']}, missing={len(clean['missing'])}")
        # Live run: structure only — a real missing article is a
        # finding, not a broken test, so ok is not asserted here.
        try:
            live = check_sitemap_coverage(client)
            live_ok = (live["total_sitemap_articles"] > 0 and live["linked_articles"] > 0
                       and isinstance(live["missing"], list) and isinstance(live["ok"], bool)
                       and len(live["listing_pages"]) >= 1)
            detail = detail_offline + (f"; live: {live['total_sitemap_articles']} sitemap articles, "
                                       f"{live['linked_articles']} linked, {len(live['missing'])} missing, "
                                       f"{len(live['listing_pages'])} listing pages, ok={live['ok']}")
            ok = offline_ok and live_ok
        except ZaviaError as exc:
            ok, detail = False, detail_offline + f"; live run failed: {exc}"
    except Exception as exc:
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    results.append(("Sitemap coverage check (offline fake sitemap + live run)", ok, detail))

    # 19. External-link scan (Day 19 — offline synthetic pages + a
    # fake session, no network). The links inside the article body
    # that leave Zavia are checked: a 200 loads, a 404 is broken, a
    # 403 is "blocked" (the site refused to answer a bot — unknown,
    # not broken), a LinkedIn 999 is "blocked" too (LinkedIn's
    # bot-block status — it never means the profile is gone), and a
    # fetch that fails outright is "unchecked" (unknown, not broken). Internal links, mailto: links, anchors,
    # share-button links (Facebook sharer, WhatsApp share — Zavia
    # renders its share buttons inside the <article> tag, so they
    # would otherwise be the same noise on every article) and a
    # duplicate of a good link are not counted; a link in the footer,
    # outside the <article> body, is not counted either (the
    # nav/footer social links would fill every run with "blocked"
    # noise). Only a broken link fails the check — blocked and
    # unchecked links do not. A page with only good links is OK.
    # The cap is honoured: over 40 links, the rest are skipped.
    try:
        from zavia_agent.seo import _external_links

        class _FakeExtResp:
            def __init__(self, status):
                self.status_code = status

            def close(self):
                pass

        class _FakeExtSession:
            def __init__(self, answers):
                self._answers = answers

            def get(self, url, timeout=None, stream=False, headers=None):
                answer = self._answers.get(url, 404)
                if isinstance(answer, Exception):
                    raise answer
                return _FakeExtResp(answer)

        class _FakeExtClient:
            def __init__(self, html_text, answers):
                self._html = html_text
                self.session = _FakeExtSession(answers)

            def get_article(self, slug):
                return {"slug": slug, "url": "https://zaviamagazine.dev/article/" + slug,
                        "status": 200, "title": "Fake Article About Learning Python Fast", "html": self._html}

        def _ext_page(body_links, footer_links=""):
            return ("<html><head><title>Fake Article</title></head><body>"
                    "<nav>" + footer_links + "</nav>"
                    "<article><p>" + "word " * 350 + "</p>" + body_links + "</article>"
                    "</body></html>")

        good_link = "https://example.com/good-page"
        broken_link = "https://example.com/gone-page"
        blocked_link = "https://example.com/bot-blocked"
        linkedin_link = "https://www.linkedin.com/in/fake-person"
        slow_link = "https://example.com/slow-page"
        answers = {good_link: 200, broken_link: 404, blocked_link: 403,
                   linkedin_link: 999,
                   slow_link: ConnectionError("timed out")}
        mixed_page = _ext_page(
            f'<a href="{good_link}">Good</a>'
            f'<a href="{broken_link}">Broken</a>'
            f'<a href="{blocked_link}">Blocked</a>'
            f'<a href="{linkedin_link}">LinkedIn (999)</a>'
            f'<a href="{slow_link}">Slow</a>'
            f'<a href="{good_link}">Good again (duplicate)</a>'
            '<a href="/article/another-article">Internal link</a>'
            '<a href="mailto:someone@example.com">Email me</a>'
            '<a href="#top">Back to top</a>'
            '<a href="https://www.facebook.com/sharer/sharer.php?u=https%3A%2F%2Fexample.com">Share on Facebook</a>'
            '<a href="https://wa.me/?text=Share%20this">Share on WhatsApp</a>',
            footer_links='<a href="https://facebook.com/zavia">Facebook</a>')
        mixed = check_external_links(_FakeExtClient(mixed_page, answers), "fake")
        clean_page = _ext_page(f'<a href="{good_link}">Good</a>')
        clean = check_external_links(_FakeExtClient(clean_page, answers), "fake")
        # The cap: 41 good links in the body, only 40 fetched.
        many_links = "".join(
            f'<a href="https://example.com/page{i}">Link {i}</a>' for i in range(41))
        many_answers = {f"https://example.com/page{i}": 200 for i in range(41)}
        many = check_external_links(
            _FakeExtClient(_ext_page(many_links), many_answers), "fake")
        extracted = _external_links(mixed_page, "https://zaviamagazine.dev/article/fake")
        ok = (mixed["checked"] == 5 and mixed["skipped"] == 0
              and mixed["broken"] == [{"url": broken_link, "status": 404, "error": None}]
              and mixed["blocked"] == [{"url": blocked_link, "status": 403},
                                       {"url": linkedin_link, "status": 999}]
              and len(mixed["unchecked"]) == 1 and mixed["unchecked"][0]["url"] == slow_link
              and not mixed["ok"]
              and "1 broken" in mixed["summary"] and "2 blocked" in mixed["summary"]
              and "1 could not be checked" in mixed["summary"]
              and clean["ok"] and clean["checked"] == 1 and clean["broken"] == []
              and "none broken" in clean["summary"]
              and many["checked"] == 40 and many["skipped"] == 1 and many["ok"]
              and extracted == [good_link, broken_link, blocked_link, linkedin_link, slow_link])
        detail = (f"mixed: checked={mixed['checked']}, broken={len(mixed['broken'])}, "
                  f"blocked={len(mixed['blocked'])}, unchecked={len(mixed['unchecked'])}, ok={mixed['ok']}; "
                  f"clean: checked={clean['checked']}, ok={clean['ok']}; "
                  f"many: checked={many['checked']}, skipped={many['skipped']}; "
                  f"extracted={len(extracted)} links (internal/mailto/anchor/share-button/duplicate/footer dropped)")
    except Exception as exc:
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    results.append(("External-link scan (offline synthetic pages + fake session)", ok, detail))

    # 20. Stale articles check (Day 20 — offline fake sitemap
    # entries, no network, plus a live run). The sitemap's
    # <lastmod> date says when each article was last updated:
    # an article older than 180 days is stale (a refresh
    # candidate — Google rewards fresh content), listed oldest
    # first. Exactly 180 days old is NOT stale (the threshold is
    # "over 180 days"). A full timestamp and a plain date both
    # parse; no <lastmod> (or one that does not parse) is
    # "unknown" — age unknown, not stale; and a non-article URL
    # (a tools page) is ignored — the sitemap carries no lastmod
    # worth judging for it. A custom threshold (30 days) flags
    # more articles. The live run asserts structure only — a
    # real stale article is a finding, not a broken test, so ok
    # is not asserted there.
    try:
        from datetime import date as _date

        from zavia_agent.seo import _parse_lastmod, check_stale_articles

        class _FakeStaleClient:
            def __init__(self, entries):
                self._entries = entries

            def get_sitemap_entries(self):
                return list(self._entries)

        dev = "https://zaviamagazine.dev"
        entries = [
            {"url": dev + "/article/fresh-one", "lastmod": "2026-12-02T22:24:16.840Z"},
            {"url": dev + "/article/at-threshold", "lastmod": "2026-06-06"},
            {"url": dev + "/article/just-stale", "lastmod": "2026-06-05"},
            {"url": dev + "/article/very-old", "lastmod": "2025-01-15T10:00:00Z"},
            {"url": dev + "/article/no-date", "lastmod": None},
            {"url": dev + "/article/bad-date", "lastmod": "not-a-date"},
            {"url": dev + "/tools/some-tool", "lastmod": "2020-01-01"},
        ]
        today = _date(2026, 12, 3)
        fake_client = _FakeStaleClient(entries)
        report = check_stale_articles(fake_client, today=today)
        short = check_stale_articles(fake_client, days=30, today=today)
        offline_ok = (
            _parse_lastmod("2026-12-02T22:24:16.840Z") == _date(2026, 12, 2)
            and _parse_lastmod("2026-12-02") == _date(2026, 12, 2)
            and _parse_lastmod("") is None
            and _parse_lastmod("not-a-date") is None
            and report["total_articles"] == 6
            and report["days"] == 180
            and report["fresh"] == 2
            and [s["slug"] for s in report["stale"]] == ["very-old", "just-stale"]
            and report["stale"][0]["days_old"] == 687
            and report["stale"][1]["days_old"] == 181
            and report["stale"][0]["lastmod"] == "2025-01-15"
            and [u["slug"] for u in report["unknown"]] == ["no-date", "bad-date"]
            and not report["ok"]
            and "2 stale" in report["summary"]
            and "oldest: very-old (687 days)" in report["summary"]
            and short["days"] == 30
            and [s["slug"] for s in short["stale"]] == ["very-old", "just-stale", "at-threshold"]
            and short["fresh"] == 1
            and not short["ok"])
        detail_offline = (f"180 days: total={report['total_articles']}, stale={len(report['stale'])} "
                          f"({[s['slug'] for s in report['stale']]}), fresh={report['fresh']}, "
                          f"unknown={len(report['unknown'])}, ok={report['ok']}; "
                          f"30 days: stale={len(short['stale'])}, fresh={short['fresh']}")
        # Live run: structure only (a real stale article is a
        # finding, not a broken test — ok is not asserted).
        try:
            live = check_stale_articles(client)
            live_ok = (live["total_articles"] > 0 and live["days"] == 180
                       and isinstance(live["stale"], list) and isinstance(live["unknown"], list)
                       and isinstance(live["ok"], bool)
                       and live["fresh"] + len(live["stale"]) + len(live["unknown"]) == live["total_articles"]
                       and all(s["days_old"] > 180 for s in live["stale"])
                       and [s["days_old"] for s in live["stale"]] == sorted(
                           (s["days_old"] for s in live["stale"]), reverse=True))
            detail = detail_offline + (f"; live: {live['total_articles']} articles, "
                                       f"{len(live['stale'])} stale, {live['fresh']} fresh, "
                                       f"{len(live['unknown'])} unknown, ok={live['ok']}")
            ok = offline_ok and live_ok
        except ZaviaError as exc:
            ok, detail = False, detail_offline + f"; live run failed: {exc}"
    except Exception as exc:
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    results.append(("Stale articles check (offline fake sitemap + live run)", ok, detail))

    # 21. Redirect check (Day 21 — offline synthetic pages + a fake
    # session, no network, plus a live run on the homepage). The
    # broken-link scan follows redirects silently, so a link that
    # 301s to a renamed slug looks "OK" there — this check fetches
    # each internal link with redirects switched OFF. A 301 with a
    # relative Location is reported with the full resolved URL; a
    # 302 to a different path on the other Zavia host is a redirect
    # too (the path changed — only the host staying Zavia does not
    # make it a host redirect); a 200 loads directly;
    # a 404 is broken (listed too, so this check does not hide it);
    # a fetch that fails outright is unchecked (unknown, not broken). A 308
    # to the same path on the other Zavia host (vercel.app ->
    # zaviamagazine.dev) is a HOST redirect — the site's own domain
    # redirect, not a stale link: it is listed separately and does
    # not fail the check. External links, mailto: links, anchors
    # and /api/ links are not counted, and a duplicate link is
    # checked once. The cap is honoured: over 60 links, the rest
    # are skipped. A page with only direct links is OK.
    try:
        from urllib.parse import urlparse as _urlparse

        class _FakeRedirResp:
            def __init__(self, status, location=None):
                self.status_code = status
                self.headers = {"Location": location} if location else {}

            def close(self):
                pass

        class _FakeRedirSession:
            def __init__(self, answers):
                self._answers = answers

            def get(self, url, timeout=None, stream=False, allow_redirects=True):
                answer = self._answers.get(url)
                if isinstance(answer, Exception):
                    raise answer
                if answer is None:
                    return _FakeRedirResp(404)
                status, location = answer
                return _FakeRedirResp(status, location)

        class _FakeRedirClient:
            def __init__(self, html_text, answers):
                self._html = html_text
                self.session = _FakeRedirSession(answers)

            def get_article(self, slug):
                return {"slug": slug, "url": "https://zaviamagazine.dev/article/" + slug,
                        "status": 200, "title": "Fake Article About Learning Python Fast", "html": self._html}

        def _redir_page(links):
            return ("<html><head><title>Fake Article</title></head><body>"
                    "<article><p>" + "word " * 350 + "</p>" + links + "</article>"
                    "</body></html>")

        base = "https://zaviamagazine.dev"
        direct_link = base + "/article/direct-page"
        moved_link = base + "/article/old-slug"
        moved_target = base + "/article/new-slug"
        temp_link = base + "/article/temp-page"
        temp_target = "https://zavia-magazine.vercel.app/article/temp-page-new"
        host_link = base + "/article/host-page"
        host_target = "https://zavia-magazine.vercel.app/article/host-page"
        broken_link = base + "/article/gone-page"
        slow_link = base + "/article/slow-page"
        answers = {direct_link: (200, None),
                   moved_link: (301, "/article/new-slug"),
                   temp_link: (302, temp_target),
                   host_link: (308, host_target),
                   broken_link: (404, None),
                   slow_link: ConnectionError("timed out")}
        mixed_page = _redir_page(
            f'<a href="{direct_link}">Direct</a>'
            f'<a href="{moved_link}">Moved</a>'
            f'<a href="{temp_link}">Temp</a>'
            f'<a href="{host_link}">Host redirect</a>'
            f'<a href="{broken_link}">Broken</a>'
            f'<a href="{slow_link}">Slow</a>'
            f'<a href="{moved_link}">Moved again (duplicate)</a>'
            '<a href="https://example.com/outside">Outside link</a>'
            '<a href="mailto:someone@example.com">Email me</a>'
            '<a href="#top">Back to top</a>'
            '<a href="/api/cron/publish">API route</a>')
        mixed = check_redirects(_FakeRedirClient(mixed_page, answers), "fake")
        clean_page = _redir_page(f'<a href="{direct_link}">Direct</a>')
        clean = check_redirects(_FakeRedirClient(clean_page, answers), "fake")
        many_links = "".join(f'<a href="{base}/article/page{i}">Link {i}</a>' for i in range(61))
        many_answers = {f"{base}/article/page{i}": (200, None) for i in range(61)}
        many = check_redirects(_FakeRedirClient(_redir_page(many_links), many_answers), "fake")
        offline_ok = (
            mixed["checked"] == 6 and mixed["skipped"] == 0
            and mixed["redirects"] == [{"url": moved_link, "status": 301, "location": moved_target},
                                       {"url": temp_link, "status": 302, "location": temp_target}]
            and mixed["host_redirects"] == [{"url": host_link, "status": 308, "location": host_target}]
            and mixed["broken"] == [{"url": broken_link, "status": 404, "error": None}]
            and len(mixed["unchecked"]) == 1 and mixed["unchecked"][0]["url"] == slow_link
            and not mixed["ok"]
            and "2 redirect(s)" in mixed["summary"]
            and "1 host redirect(s)" in mixed["summary"]
            and "1 broken" in mixed["summary"]
            and "1 could not be checked" in mixed["summary"]
            and clean["ok"] and clean["checked"] == 1 and clean["redirects"] == []
            and clean["host_redirects"] == []
            and "none redirect" in clean["summary"]
            and many["checked"] == 60 and many["skipped"] == 1 and many["ok"])
        detail_offline = (f"mixed: checked={mixed['checked']}, redirects={len(mixed['redirects'])}, "
                          f"host_redirects={len(mixed['host_redirects'])}, "
                          f"broken={len(mixed['broken'])}, unchecked={len(mixed['unchecked'])}, ok={mixed['ok']}; "
                          f"clean: checked={clean['checked']}, ok={clean['ok']}; "
                          f"many: checked={many['checked']}, skipped={many['skipped']}")
        # Live run on the homepage: structure only (a real redirect
        # is a finding, not a broken test — ok is not asserted). The
        # split itself is checked as an invariant: every host
        # redirect keeps the same path (only the host changes) and
        # every path redirect changes it.
        try:
            live = check_redirects(client)
            live_ok = (live["page_status"] == 200 and live["checked"] >= 0
                       and isinstance(live["redirects"], list)
                       and isinstance(live["host_redirects"], list)
                       and isinstance(live["broken"], list)
                       and isinstance(live["ok"], bool)
                       and all(isinstance(r["status"], int) and isinstance(r["url"], str)
                               for r in live["redirects"])
                       and all(_urlparse(r["url"]).path.rstrip("/")
                               == _urlparse(r["location"]).path.rstrip("/")
                               for r in live["host_redirects"] if r["location"])
                       and all(_urlparse(r["url"]).path.rstrip("/")
                               != _urlparse(r["location"]).path.rstrip("/")
                               for r in live["redirects"] if r["location"])
                       and "Scanned" in live["summary"])
            detail = detail_offline + (f"; live homepage: {live['checked']} links checked, "
                                       f"{len(live['redirects'])} redirect(s), "
                                       f"{len(live['host_redirects'])} host redirect(s), "
                                       f"{len(live['broken'])} broken, ok={live['ok']}")
            ok = offline_ok and live_ok
        except ZaviaError as exc:
            ok, detail = False, detail_offline + f"; live run failed: {exc}"
    except Exception as exc:
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    results.append(("Redirect check (offline synthetic pages + fake session + live homepage run)", ok, detail))

    # 22. Page-speed check (Day 22 — offline fake session, no
    # network, plus a live run on one article). The verdicts are
    # decided on total time: under 1.5s is fast, 1.5-3s is sluggish,
    # over 3s is slow; a non-200 status is broken and a fetch that
    # fails outright is unchecked (unknown, not slow). The sample is
    # spread evenly across the sitemap, not just the first few
    # articles — with 10 articles and a sample of 3, the 1st, 4th
    # and 7th are picked. A single slug times just that one article.
    # The homepage is always timed in a full run. Times are whole
    # milliseconds and the size is the body in KB. A slow or broken
    # page fails the check; a sluggish or unchecked one does not.
    # The live run asserts structure only (a slow page is a finding,
    # not a broken test — ok is not asserted).
    try:
        class _FakeSpeedResp:
            def __init__(self, status, size=2048):
                self.status_code = status
                self.content = b"x" * size

            def close(self):
                pass

        class _FakeSpeedSession:
            def __init__(self, answers):
                self._answers = answers

            def get(self, url, timeout=None, stream=False):
                answer = self._answers.get(url)
                if isinstance(answer, Exception):
                    raise answer
                if answer is None:
                    return _FakeSpeedResp(404, 0)
                return _FakeSpeedResp(*answer)

        class _FakeSpeedClient:
            def __init__(self, urls, answers):
                self.base_url = "https://zaviamagazine.dev"
                self.session = _FakeSpeedSession(answers)
                self._urls = urls

            def get_sitemap_urls(self):
                return list(self._urls)

        base = "https://zaviamagazine.dev"
        article_urls = [f"{base}/article/page{i}" for i in range(10)]
        answers = {base + "/": (200, 2048),
                   article_urls[0]: (200, 4096),
                   article_urls[3]: (200, 1024),
                   article_urls[6]: (404, 0)}
        spread_client = _FakeSpeedClient(article_urls, answers)
        seen = []
        spread = check_page_speed(spread_client, sample=3,
                                  progress=lambda d, t: seen.append((d, t)))
        # A mixed run: a 200, a 404 and a fetch that fails outright,
        # so "broken" and "unchecked" are both covered offline.
        mixed_urls = [f"{base}/article/mixed{i}" for i in range(3)]
        mixed_answers = {base + "/": (200, 2048),
                         mixed_urls[0]: (200, 1024),
                         mixed_urls[1]: (404, 0),
                         mixed_urls[2]: ConnectionError("timed out")}
        mixed = check_page_speed(_FakeSpeedClient(mixed_urls, mixed_answers), sample=3)
        single = check_page_speed(spread_client, slug="page0")
        # The verdict thresholds, decided on total time alone.
        verdicts_ok = (
            _speed_verdict(0, 200) == "fast"
            and _speed_verdict(1499, 200) == "fast"
            and _speed_verdict(1500, 200) == "fast"
            and _speed_verdict(1501, 200) == "sluggish"
            and _speed_verdict(3000, 200) == "sluggish"
            and _speed_verdict(3001, 200) == "slow"
            and _speed_verdict(100, 404) == "broken"
            and _speed_verdict(100, 500) == "broken"
            and _speed_verdict(None, None) == "unchecked"
            and _speed_verdict(None, 200) == "unchecked")
        homepage = spread["pages"][0]
        offline_ok = (
            verdicts_ok
            and spread["checked"] == 4  # homepage + 3 sampled articles
            and [p["url"] for p in spread["pages"][1:]] == [article_urls[0], article_urls[3], article_urls[6]]
            and homepage["url"] == base + "/"
            and homepage["verdict"] == "fast" and homepage["size_kb"] == 2.0
            and isinstance(homepage["ttfb_ms"], int) and homepage["ttfb_ms"] >= 0
            and isinstance(homepage["total_ms"], int) and homepage["total_ms"] >= 0
            and homepage["total_ms"] >= homepage["ttfb_ms"]
            and spread["pages"][1]["verdict"] == "fast" and spread["pages"][1]["size_kb"] == 4.0
            and spread["pages"][2]["verdict"] == "fast" and spread["pages"][2]["size_kb"] == 1.0
            and spread["pages"][3]["verdict"] == "broken" and spread["pages"][3]["status"] == 404
            and len(spread["fast"]) == 3 and len(spread["slow"]) == 0 and len(spread["sluggish"]) == 0
            and len(spread["broken"]) == 1 and len(spread["unchecked"]) == 0
            and not spread["ok"]  # a broken page fails the check
            and spread["average_ms"] is not None and spread["average_ms"] >= 0
            and spread["slowest"] is not None and spread["slowest"]["url"] in [p["url"] for p in spread["pages"]]
            and "Checked 4 page(s)" in spread["summary"]
            and len(seen) == 4 and seen[-1] == (4, 4)
            and mixed["checked"] == 4 and len(mixed["fast"]) == 2
            and len(mixed["broken"]) == 1 and len(mixed["unchecked"]) == 1
            and mixed["pages"][3]["verdict"] == "unchecked"
            and "timed out" in (mixed["pages"][3]["error"] or "")
            and not mixed["ok"]
            and single["checked"] == 1
            and single["pages"][0]["url"] == base + "/article/page0"
            and single["pages"][0]["verdict"] == "fast"
            and single["ok"])
        detail_offline = (f"spread: checked={spread['checked']}, fast={spread['fast']}, "
                          f"broken={spread['broken']}, ok={spread['ok']}, "
                          f"average={spread['average_ms']}ms, "
                          f"slowest={spread['slowest']['url'] if spread['slowest'] else None}; "
                          f"mixed: checked={mixed['checked']}, fast={mixed['fast']}, "
                          f"broken={mixed['broken']}, unchecked={mixed['unchecked']}, ok={mixed['ok']}; "
                          f"single: checked={single['checked']}, ok={single['ok']}; "
                          f"verdict thresholds: {'ok' if verdicts_ok else 'WRONG'}")
        # Live run on one article: structure only (a slow page is a
        # finding, not a broken test — ok is not asserted).
        try:
            live = check_page_speed(client, slug=first_slug)
            live_ok = (live["checked"] == 1
                       and live["pages"][0]["url"].endswith("/article/" + first_slug)
                       and isinstance(live["pages"][0]["total_ms"], int)
                       and live["pages"][0]["total_ms"] >= 0
                       and isinstance(live["pages"][0]["ttfb_ms"], int)
                       and live["pages"][0]["ttfb_ms"] >= 0
                       and live["pages"][0]["verdict"] in ("fast", "sluggish", "slow", "broken", "unchecked")
                       and isinstance(live["ok"], bool)
                       and "Checked 1 page(s)" in live["summary"])
            detail = detail_offline + (f"; live article: verdict={live['pages'][0]['verdict']}, "
                                       f"total={live['pages'][0]['total_ms']}ms, "
                                       f"ttfb={live['pages'][0]['ttfb_ms']}ms, "
                                       f"size={live['pages'][0]['size_kb']}KB, ok={live['ok']}")
            ok = offline_ok and live_ok
        except ZaviaError as exc:
            ok, detail = False, detail_offline + f"; live run failed: {exc}"
    except Exception as exc:
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    results.append(("Page-speed check (offline fake session + verdict thresholds + live article run)", ok, detail))

    # 23. Heading-structure checks (Day 23 — offline synthetic
    # pages, no network). A long article whose headings run H2, H3,
    # H2 in order warns about nothing; a long article with no H2 at
    # all warns that it has no subheadings; a long article that
    # jumps H2 straight to H4 warns that its heading levels skip
    # (and lists the skip); a SHORT article with no H2 does NOT get
    # the subheadings warning (it is already warned about as thin
    # content); a page with no <article> tag makes no
    # heading-structure claim at all (levels None, H2 count None,
    # no heading warnings). The helpers themselves: a jump up of
    # more than one level is a skip, starting at any level is fine,
    # and going back down a level is fine.
    try:
        class _FakeHeadClient:
            def __init__(self, html_text):
                self._html = html_text

            def get_article(self, slug):
                return {"slug": slug, "url": "https://zaviamagazine.dev/article/" + slug,
                        "status": 200, "title": "Fake Article About Learning Python Fast", "html": self._html}

        def _head_page(headings, words=350):
            head = ("<html><head><title>Fake Article About Learning Python Fast</title>"
                    '<link rel="canonical" href="https://zaviamagazine.dev/article/fake">'
                    '<meta name="description" content="A fine description that is long enough to pass the fifty character minimum.">'
                    '<meta property="og:title" content="Fake Article">'
                    '<meta property="og:description" content="A fine description.">'
                    '<meta property="og:image" content="https://example.com/fake.jpg">'
                    '<meta property="og:image:alt" content="A fake picture.">'
                    '<meta name="twitter:card" content="summary_large_image">'
                    '<script type="application/ld+json">{"@context":"https://schema.org","@type":"BlogPosting",'
                    '"headline":"Fake Article","datePublished":"2026-11-25T00:00:00Z",'
                    '"author":{"@type":"Person","name":"Uzair Malik"},'
                    '"image":"https://example.com/fake.jpg"}</script></head>')
            # The body words are split into short paragraphs (at
            # most 100 words each) — one long paragraph would trip
            # the long-paragraph check (Day 28), and a real article
            # is written in short paragraphs too. Word count
            # unchanged (the first paragraph starts with the link
            # word, then the rest of the words follow).
            paras = []
            left = words
            first_para = True
            while left > 0:
                take = min(100, left)
                if first_para:
                    paras.append('<p><a href="/article/related-one">word</a> ' + "word " * (take - 1) + "</p>")
                    first_para = False
                else:
                    paras.append("<p>" + "word " * take + "</p>")
                left -= take
            body = ("<body><h1>Fake Article About Learning Python Fast</h1><article>"
                    + headings + "".join(paras) + "</article></body></html>")
            return head + body

        good = check_article(_FakeHeadClient(
            _head_page("<h2>First Section</h2><h3>A Detail</h3><h2>Second Section</h2>")), "fake")
        no_h2 = check_article(_FakeHeadClient(_head_page("")), "fake")
        skip = check_article(_FakeHeadClient(
            _head_page("<h2>Section</h2><h4>Detail</h4>")), "fake")
        short = check_article(_FakeHeadClient(_head_page("", words=40)), "fake")
        no_tag_page = ("<html><head><title>Fake Article About Learning Python Fast</title>"
                       '<link rel="canonical" href="https://zaviamagazine.dev/article/fake">'
                       '<meta name="description" content="A fine description that is long enough to pass the fifty character minimum.">'
                       '<meta property="og:title" content="Fake Article">'
                       '<meta property="og:description" content="A fine description.">'
                       '<meta property="og:image" content="https://example.com/fake.jpg">'
                       '<meta property="og:image:alt" content="A fake picture.">'
                       '<meta name="twitter:card" content="summary_large_image">'
                       '<script type="application/ld+json">{"@context":"https://schema.org","@type":"BlogPosting",'
                       '"headline":"Fake Article","datePublished":"2026-11-25T00:00:00Z",'
                       '"author":{"@type":"Person","name":"Uzair Malik"},'
                       '"image":"https://example.com/fake.jpg"}</script></head>'
                       "<body><h1>Fake Article About Learning Python Fast</h1>"
                       "<h2>Outside the article</h2><p>no article tag here</p></body></html>")
        no_tag = check_article(_FakeHeadClient(no_tag_page), "fake")
        ok = (good["heading_levels"] == [2, 3, 2] and good["h2_count"] == 2
              and good["heading_skips"] == [] and not good["warnings"]
              and no_h2["heading_levels"] == [] and no_h2["h2_count"] == 0
              and no_h2["heading_skips"] == []
              and any("no <h2> subheadings" in w for w in no_h2["warnings"])
              and skip["heading_levels"] == [2, 4] and skip["h2_count"] == 1
              and skip["heading_skips"] == ["H2 → H4"]
              and any("heading levels skip (H2 → H4)" in w for w in skip["warnings"])
              and short["word_count"] == 40 and short["h2_count"] == 0
              and not any("no <h2> subheadings" in w for w in short["warnings"])
              and any("thin content" in w for w in short["warnings"])
              and no_tag["heading_levels"] is None and no_tag["h2_count"] is None
              and no_tag["heading_skips"] == []
              and not any("<h2>" in w or "heading levels" in w for w in no_tag["warnings"])
              and _heading_skips([1, 3, 2, 4]) == ["H1 → H3", "H2 → H4"]
              and _heading_skips([3, 2]) == []
              and _heading_skips([2, 3, 2]) == []
              and _heading_skips([2, 2, 3, 3]) == []
              and _heading_levels("<article><h2>A</h2><h4>B</h4></article>") == [2, 4]
              and _heading_levels("<p>no article tag</p>") is None)
        detail = (f"good: levels={good['heading_levels']}, h2={good['h2_count']}, warnings={len(good['warnings'])}; "
                  f"no H2: h2={no_h2['h2_count']}, warnings={len(no_h2['warnings'])}; "
                  f"skip: levels={skip['heading_levels']}, skips={skip['heading_skips']}; "
                  f"short: words={short['word_count']}, h2={short['h2_count']}; "
                  f"no <article>: levels={no_tag['heading_levels']}, h2={no_tag['h2_count']}")
    except Exception as exc:
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    results.append(("Heading-structure checks (offline synthetic pages)", ok, detail))

    # 24. Internal-links check (Day 24 — offline synthetic pages,
    # no network). The links inside the article body that point at
    # OTHER Zavia articles: a relative link and an absolute link to
    # two different articles both count (listed once each, in
    # order); a link back to the article itself does NOT count (it
    # is not a link onward), nor does a link to another site, a
    # link to a tool/guide page, or a duplicate of a link already
    # counted. An article with no such links warns that it links
    # to no other Zavia article (a dead end for readers and
    # Google); an article whose only link is to itself warns the
    # same way; a page with no <article> tag makes no
    # internal-link claim at all (links None, count None, no
    # warning). The helper itself: an empty body gives an empty
    # list, a missing <article> tag gives None.
    try:
        class _FakeLinkClient:
            def __init__(self, html_text):
                self._html = html_text

            def get_article(self, slug):
                return {"slug": slug, "url": "https://zaviamagazine.dev/article/" + slug,
                        "status": 200, "title": "Fake Article About Learning Python Fast", "html": self._html}

        def _link_page(body_links):
            head = ("<html><head><title>Fake Article About Learning Python Fast</title>"
                    '<link rel="canonical" href="https://zaviamagazine.dev/article/fake">'
                    '<meta name="description" content="A fine description that is long enough to pass the fifty character minimum.">'
                    '<meta property="og:title" content="Fake Article">'
                    '<meta property="og:description" content="A fine description.">'
                    '<meta property="og:image" content="https://example.com/fake.jpg">'
                    '<meta property="og:image:alt" content="A fake picture.">'
                    '<meta name="twitter:card" content="summary_large_image">'
                    '<script type="application/ld+json">{"@context":"https://schema.org","@type":"BlogPosting",'
                    '"headline":"Fake Article","datePublished":"2026-11-25T00:00:00Z",'
                    '"author":{"@type":"Person","name":"Uzair Malik"},'
                    '"image":"https://example.com/fake.jpg"}</script></head>')
            body = ("<body><h1>Fake Article About Learning Python Fast</h1><article>"
                    "<h2>First Section</h2>" + body_links
                    + "<p>" + "word " * 100 + "</p><p>" + "word " * 100 + "</p><p>" + "word " * 100 + "</p><p>" + "word " * 50 + "</p></article></body></html>")
            return head + body

        linked = check_article(_FakeLinkClient(_link_page(
            '<p>Read <a href="/article/related-one">this one</a> and '
            '<a href="https://zaviamagazine.dev/article/related-two">that one</a> too.</p>'
            '<p>Again: <a href="/article/related-one">this one</a> (a duplicate).</p>'
            '<p>Back to <a href="/article/fake">this article</a> itself.</p>'
            '<p>Outside: <a href="https://example.com/somewhere">another site</a> and '
            '<a href="/tools/cgpa-calculator">a tool</a>.</p>')), "fake")
        none = check_article(_FakeLinkClient(_link_page(
            "<p>No links in this body at all.</p>")), "fake")
        only_self = check_article(_FakeLinkClient(_link_page(
            '<p>Only <a href="/article/fake">a link to itself</a>.</p>')), "fake")
        no_tag_page = ("<html><head><title>Fake Article About Learning Python Fast</title>"
                       '<link rel="canonical" href="https://zaviamagazine.dev/article/fake">'
                       '<meta name="description" content="A fine description that is long enough to pass the fifty character minimum.">'
                       '<meta property="og:title" content="Fake Article">'
                       '<meta property="og:description" content="A fine description.">'
                       '<meta property="og:image" content="https://example.com/fake.jpg">'
                       '<meta property="og:image:alt" content="A fake picture.">'
                       '<meta name="twitter:card" content="summary_large_image">'
                       '<script type="application/ld+json">{"@context":"https://schema.org","@type":"BlogPosting",'
                       '"headline":"Fake Article","datePublished":"2026-11-25T00:00:00Z",'
                       '"author":{"@type":"Person","name":"Uzair Malik"},'
                       '"image":"https://example.com/fake.jpg"}</script></head>'
                       "<body><h1>Fake Article About Learning Python Fast</h1>"
                       '<p>Links outside the article: <a href="/article/related-one">one</a></p></body></html>')
        no_tag = check_article(_FakeLinkClient(no_tag_page), "fake")
        ok = (linked["internal_links"] == ["related-one", "related-two"]
              and linked["internal_link_count"] == 2
              and not any("no links to other Zavia articles" in w for w in linked["warnings"])
              and none["internal_links"] == [] and none["internal_link_count"] == 0
              and any("no links to other Zavia articles" in w for w in none["warnings"])
              and only_self["internal_links"] == [] and only_self["internal_link_count"] == 0
              and any("no links to other Zavia articles" in w for w in only_self["warnings"])
              and no_tag["internal_links"] is None and no_tag["internal_link_count"] is None
              and not any("no links to other Zavia articles" in w for w in no_tag["warnings"])
              and _internal_article_links("<article><p>no links</p></article>",
                                          "https://zaviamagazine.dev/article/fake") == []
              and _internal_article_links("<p>no article tag</p>",
                                          "https://zaviamagazine.dev/article/fake") is None
              and _internal_article_links(
                  '<article><a href="/article/a">A</a><a href="https://zavia-magazine.vercel.app/article/b">B</a></article>',
                  "https://zaviamagazine.dev/article/fake") == ["a", "b"])
        detail = (f"linked: {linked['internal_links']} (warnings={len(linked['warnings'])}); "
                  f"none: count={none['internal_link_count']}, warnings={len(none['warnings'])}; "
                  f"only-self: count={only_self['internal_link_count']}; "
                  f"no <article>: links={no_tag['internal_links']}, count={no_tag['internal_link_count']}")
    except Exception as exc:
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    results.append(("Internal-links check (offline synthetic pages)", ok, detail))

    # 25. Generic anchor-text check (Day 26 — offline synthetic
    # pages, no network). Google reads anchor text to understand
    # what the linked page is about, so a link that just says
    # "click here" or "read more" wastes the link. A page whose
    # links all describe where they go warns about nothing; a
    # page with three generic links ("click here" to an article,
    # "read more" to another site, "Click Here." — same empty
    # word, only louder — to a second article) warns that 3 links
    # use generic anchor text and names them. A duplicate of a
    # generic link is listed once; a link that is only a picture
    # has no anchor text to judge; a mailto: link and an #anchor
    # link that say "click here" / "here" are not links to a
    # page, so they do not count either. A page with no <article>
    # tag makes no anchor-text claim at all (links None, count
    # None, no warning). The helper itself: an empty body gives
    # an empty list, a missing <article> tag gives None, and the
    # match is case-insensitive.
    try:
        from zavia_agent.seo import _generic_anchor_links

        class _FakeAnchorClient:
            def __init__(self, html_text):
                self._html = html_text

            def get_article(self, slug):
                return {"slug": slug, "url": "https://zaviamagazine.dev/article/" + slug,
                        "status": 200, "title": "Fake Article About Learning Python Fast", "html": self._html}

        def _anchor_page(body_links):
            head = ("<html><head><title>Fake Article About Learning Python Fast</title>"
                    '<link rel="canonical" href="https://zaviamagazine.dev/article/fake">'
                    '<meta name="description" content="A fine description that is long enough to pass the fifty character minimum.">'
                    '<meta property="og:title" content="Fake Article">'
                    '<meta property="og:description" content="A fine description.">'
                    '<meta property="og:image" content="https://example.com/fake.jpg">'
                    '<meta property="og:image:alt" content="A fake picture.">'
                    '<meta name="twitter:card" content="summary_large_image">'
                    '<script type="application/ld+json">{"@context":"https://schema.org","@type":"BlogPosting",'
                    '"headline":"Fake Article","datePublished":"2026-11-25T00:00:00Z",'
                    '"author":{"@type":"Person","name":"Uzair Malik"},'
                    '"image":"https://example.com/fake.jpg"}</script></head>')
            body = ("<body><h1>Fake Article About Learning Python Fast</h1><article>"
                    "<h2>First Section</h2>" + body_links
                    + "<p>" + "word " * 100 + "</p><p>" + "word " * 100 + "</p><p>" + "word " * 100 + "</p><p>" + "word " * 50 + "</p></article></body></html>")
            return head + body

        good = check_article(_FakeAnchorClient(_anchor_page(
            '<p>Read <a href="/article/related-one">our guide to freelancing in Pakistan</a> '
            'and <a href="https://example.com/guide">the official Python tutorial</a>.</p>')), "fake")
        generic = check_article(_FakeAnchorClient(_anchor_page(
            '<p>Read <a href="/article/related-one">click here</a> and '
            '<a href="https://example.com/guide">read more</a>.</p>'
            '<p>Also <a href="/article/related-two">Click Here.</a></p>'
            '<p>Again: <a href="/article/related-one">click here</a> (a duplicate).</p>'
            '<p>Picture only: <a href="/article/related-three"><img src="https://example.com/pic.jpg" alt="A picture."></a></p>'
            '<p>Email: <a href="mailto:someone@example.com">click here</a> and '
            'jump: <a href="#top">here</a>.</p>')), "fake")
        no_tag_page = ("<html><head><title>Fake Article About Learning Python Fast</title>"
                       '<link rel="canonical" href="https://zaviamagazine.dev/article/fake">'
                       '<meta name="description" content="A fine description that is long enough to pass the fifty character minimum.">'
                       '<meta property="og:title" content="Fake Article">'
                       '<meta property="og:description" content="A fine description.">'
                       '<meta property="og:image" content="https://example.com/fake.jpg">'
                       '<meta property="og:image:alt" content="A fake picture.">'
                       '<meta name="twitter:card" content="summary_large_image">'
                       '<script type="application/ld+json">{"@context":"https://schema.org","@type":"BlogPosting",'
                       '"headline":"Fake Article","datePublished":"2026-11-25T00:00:00Z",'
                       '"author":{"@type":"Person","name":"Uzair Malik"},'
                       '"image":"https://example.com/fake.jpg"}</script></head>'
                       "<body><h1>Fake Article About Learning Python Fast</h1>"
                       '<p>Links outside the article: <a href="/article/related-one">click here</a></p></body></html>')
        no_tag = check_article(_FakeAnchorClient(no_tag_page), "fake")
        ok = (good["generic_anchor_links"] == [] and good["generic_anchor_count"] == 0
              and not good["warnings"]
              and generic["generic_anchor_links"] == [
                  {"href": "/article/related-one", "text": "click here"},
                  {"href": "https://example.com/guide", "text": "read more"},
                  {"href": "/article/related-two", "text": "Click Here."}]
              and generic["generic_anchor_count"] == 3
              and any("3 links in the article use generic anchor text" in w for w in generic["warnings"])
              and any('"click here", "read more", "Click Here."' in w for w in generic["warnings"])
              and no_tag["generic_anchor_links"] is None and no_tag["generic_anchor_count"] is None
              and not any("generic anchor text" in w for w in no_tag["warnings"])
              and _generic_anchor_links("<article><p>no links</p></article>") == []
              and _generic_anchor_links("<p>no article tag</p>") is None
              and _generic_anchor_links(
                  '<article><a href="/x">READ MORE</a></article>') == [{"href": "/x", "text": "READ MORE"}])
        detail = (f"good: generic={good['generic_anchor_count']}, warnings={len(good['warnings'])}; "
                  f"generic: {generic['generic_anchor_links']} (warnings={len(generic['warnings'])}); "
                  f"no <article>: links={no_tag['generic_anchor_links']}, count={no_tag['generic_anchor_count']}")
    except Exception as exc:
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    results.append(("Generic anchor-text check (offline synthetic pages)", ok, detail))

    # 26. Placeholder / leftover draft-text check (Day 27 — offline
    # synthetic pages, no network). A published article that still
    # says "lorem ipsum" or "coming soon" reads like a draft that
    # went live by mistake. A clean page warns about nothing; a page
    # whose body carries "Lorem Ipsum" (capitalised — the match is
    # case-insensitive), "coming soon" and a "[insert chart here]"
    # note warns that it contains leftover draft text and names all
    # three markers. A "TODO: add a better example" inside a <pre>
    # code block is code, not prose, so it does not count — and
    # neither does a "TODO:" inside a <code> span; but a "TODO:"
    # written in a plain paragraph does. The same marker written
    # twice is listed once. A page with no <article> tag makes no
    # placeholder-text claim at all (markers None, count None, no
    # warning). The helper itself: an empty body gives an empty
    # list, a missing <article> tag gives None.
    try:
        from zavia_agent.seo import _placeholder_markers

        class _FakePlaceholderClient:
            def __init__(self, html_text):
                self._html = html_text

            def get_article(self, slug):
                return {"slug": slug, "url": "https://zaviamagazine.dev/article/" + slug,
                        "status": 200, "title": "Fake Article About Learning Python Fast", "html": self._html}

        def _placeholder_page(body):
            head = ("<html><head><title>Fake Article About Learning Python Fast</title>"
                    '<link rel="canonical" href="https://zaviamagazine.dev/article/fake">'
                    '<meta name="description" content="A fine description that is long enough to pass the fifty character minimum.">'
                    '<meta property="og:title" content="Fake Article">'
                    '<meta property="og:description" content="A fine description.">'
                    '<meta property="og:image" content="https://example.com/fake.jpg">'
                    '<meta property="og:image:alt" content="A fake picture.">'
                    '<meta name="twitter:card" content="summary_large_image">'
                    '<script type="application/ld+json">{"@context":"https://schema.org","@type":"BlogPosting",'
                    '"headline":"Fake Article","datePublished":"2026-11-25T00:00:00Z",'
                    '"author":{"@type":"Person","name":"Uzair Malik"},'
                    '"image":"https://example.com/fake.jpg"}</script></head>')
            body_html = ("<body><h1>Fake Article About Learning Python Fast</h1><article>"
                         "<h2>First Section</h2>" + body
                         + "<p>" + "word " * 100 + "</p><p>" + "word " * 100 + "</p><p>" + "word " * 100 + "</p><p>" + "word " * 50 + "</p></article></body></html>")
            return head + body_html

        clean = check_article(_FakePlaceholderClient(_placeholder_page(
            '<p>A finished article. Every section is written, nothing is left to fill in. '
            'See <a href="/article/related-one">our guide to freelancing in Pakistan</a>.</p>')), "fake")
        drafty = check_article(_FakePlaceholderClient(_placeholder_page(
            "<p>Lorem Ipsum dolor sit amet, consectetur adipiscing elit.</p>"
            "<p>More on this topic coming soon.</p>"
            "<p>[insert chart here]</p>"
            "<p>And again: lorem ipsum, repeated.</p>"
            "<pre>// TODO: add a better example\nprint('sample text')\n</pre>"
            "<p>Inline code too: <code># TODO: fix this later</code> is fine.</p>")), "fake")
        prose_todo = check_article(_FakePlaceholderClient(_placeholder_page(
            "<p>TODO: write this section properly before publishing.</p>")), "fake")
        no_tag_page = ("<html><head><title>Fake Article About Learning Python Fast</title>"
                       '<link rel="canonical" href="https://zaviamagazine.dev/article/fake">'
                       '<meta name="description" content="A fine description that is long enough to pass the fifty character minimum.">'
                       '<meta property="og:title" content="Fake Article">'
                       '<meta property="og:description" content="A fine description.">'
                       '<meta property="og:image" content="https://example.com/fake.jpg">'
                       '<meta property="og:image:alt" content="A fake picture.">'
                       '<meta name="twitter:card" content="summary_large_image">'
                       '<script type="application/ld+json">{"@context":"https://schema.org","@type":"BlogPosting",'
                       '"headline":"Fake Article","datePublished":"2026-11-25T00:00:00Z",'
                       '"author":{"@type":"Person","name":"Uzair Malik"},'
                       '"image":"https://example.com/fake.jpg"}</script></head>'
                       "<body><h1>Fake Article About Learning Python Fast</h1>"
                       "<p>Outside the article: lorem ipsum, coming soon.</p></body></html>")
        no_tag = check_article(_FakePlaceholderClient(no_tag_page), "fake")
        ok = (clean["placeholder_markers"] == [] and clean["placeholder_count"] == 0
              and not clean["warnings"]
              and drafty["placeholder_markers"] == ["lorem ipsum", "coming soon", "[insert"]
              and drafty["placeholder_count"] == 3
              and any("contains leftover draft text" in w for w in drafty["warnings"])
              and any('"lorem ipsum", "coming soon", "[insert"' in w for w in drafty["warnings"])
              and prose_todo["placeholder_markers"] == ["todo:"]
              and prose_todo["placeholder_count"] == 1
              and any("contains leftover draft text" in w for w in prose_todo["warnings"])
              and no_tag["placeholder_markers"] is None and no_tag["placeholder_count"] is None
              and not any("leftover draft text" in w for w in no_tag["warnings"])
              and _placeholder_markers("<article><p>clean body</p></article>") == []
              and _placeholder_markers("<p>no article tag</p>") is None
              and _placeholder_markers(
                  "<article><p>FIXME: this bit is unfinished</p></article>") == ["fixme"])
        detail = (f"clean: markers={clean['placeholder_markers']}, warnings={len(clean['warnings'])}; "
                  f"drafty: {drafty['placeholder_markers']} (warnings={len(drafty['warnings'])}); "
                  f"prose TODO: {prose_todo['placeholder_markers']}; "
                  f"no <article>: markers={no_tag['placeholder_markers']}, count={no_tag['placeholder_count']}")
    except Exception as exc:
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    results.append(("Placeholder-text check (offline synthetic pages)", ok, detail))

    # 27. Long-paragraph (readability) check (Day 28 — offline
    # synthetic pages, no network). A paragraph over 150 words is
    # a wall of text — hard to read on a phone and hard to scan.
    # A page whose paragraphs are all short (80 words each) warns
    # about nothing; a page with a 180-word paragraph and a
    # 210-word one warns that 2 paragraphs are very long and names
    # them longest first (paragraph 3, 210 words, then paragraph
    # 1, 180 words); a paragraph of exactly 150 words is fine —
    # only a longer one warns. A fake 200-word paragraph inside a
    # <pre> code block is code, not prose, so it does not count.
    # A page with no <article> tag makes no readability claim at
    # all (paragraphs None, count None, no warning). The helper
    # itself: no long paragraph gives an empty list, a missing
    # <article> tag gives None.
    try:
        from zavia_agent.seo import _long_paragraphs

        class _FakeReadClient:
            def __init__(self, html_text):
                self._html = html_text

            def get_article(self, slug):
                return {"slug": slug, "url": "https://zaviamagazine.dev/article/" + slug,
                        "status": 200, "title": "Fake Article About Learning Python Fast", "html": self._html}

        def _read_page(paras):
            head = ("<html><head><title>Fake Article About Learning Python Fast</title>"
                    '<link rel="canonical" href="https://zaviamagazine.dev/article/fake">'
                    '<meta name="description" content="A fine description that is long enough to pass the fifty character minimum.">'
                    '<meta property="og:title" content="Fake Article">'
                    '<meta property="og:description" content="A fine description.">'
                    '<meta property="og:image" content="https://example.com/fake.jpg">'
                    '<meta property="og:image:alt" content="A fake picture.">'
                    '<meta name="twitter:card" content="summary_large_image">'
                    '<script type="application/ld+json">{"@context":"https://schema.org","@type":"BlogPosting",'
                    '"headline":"Fake Article","datePublished":"2026-11-25T00:00:00Z",'
                    '"author":{"@type":"Person","name":"Uzair Malik"},'
                    '"image":"https://example.com/fake.jpg"}</script></head>')
            return head + ("<body><h1>Fake Article About Learning Python Fast</h1><article>"
                           "<h2>First Section</h2>" + paras + "</article></body></html>")

        def _short_paras(words_each=80, count=4):
            # Short paragraphs (80 words each), the first starting
            # with a link to another article — so the page is long
            # enough not to be thin content, and links onward.
            paras = ('<p><a href="/article/related-one">word</a> ' + "word " * (words_each - 1) + "</p>")
            for _ in range(count - 1):
                paras += "<p>" + "word " * words_each + "</p>"
            return paras

        good = check_article(_FakeReadClient(_read_page(_short_paras())), "fake")
        wall = check_article(_FakeReadClient(_read_page(
            '<p><a href="/article/related-one">word</a> ' + "word " * 179 + "</p>"
            + "<p>" + "word " * 100 + "</p>"
            + "<p>" + "word " * 210 + "</p>")), "fake")
        exact = check_article(_FakeReadClient(_read_page(
            '<p><a href="/article/related-one">word</a> ' + "word " * 149 + "</p>"
            + "<p>" + "word " * 100 + "</p>"
            + "<p>" + "word " * 100 + "</p>")), "fake")
        code_page = check_article(_FakeReadClient(_read_page(
            _short_paras()
            + "<pre><p>" + "word " * 200 + "</p></pre>")), "fake")
        no_tag_page = ("<html><head><title>Fake Article About Learning Python Fast</title>"
                       '<link rel="canonical" href="https://zaviamagazine.dev/article/fake">'
                       '<meta name="description" content="A fine description that is long enough to pass the fifty character minimum.">'
                       '<meta property="og:title" content="Fake Article">'
                       '<meta property="og:description" content="A fine description.">'
                       '<meta property="og:image" content="https://example.com/fake.jpg">'
                       '<meta property="og:image:alt" content="A fake picture.">'
                       '<meta name="twitter:card" content="summary_large_image">'
                       '<script type="application/ld+json">{"@context":"https://schema.org","@type":"BlogPosting",'
                       '"headline":"Fake Article","datePublished":"2026-11-25T00:00:00Z",'
                       '"author":{"@type":"Person","name":"Uzair Malik"},'
                       '"image":"https://example.com/fake.jpg"}</script></head>'
                       "<body><h1>Fake Article About Learning Python Fast</h1>"
                       "<p>" + "word " * 200 + "</p></body></html>")
        no_tag = check_article(_FakeReadClient(no_tag_page), "fake")
        ok = (good["long_paragraphs"] == [] and good["long_paragraph_count"] == 0
              and not good["warnings"]
              and wall["long_paragraphs"] == [{"index": 3, "words": 210}, {"index": 1, "words": 180}]
              and wall["long_paragraph_count"] == 2
              and any("2 paragraphs in the article are very long" in w for w in wall["warnings"])
              and any("paragraph 3 (210 words), paragraph 1 (180 words)" in w for w in wall["warnings"])
              and exact["long_paragraphs"] == [] and exact["long_paragraph_count"] == 0
              and not any("very long" in w for w in exact["warnings"])
              and code_page["long_paragraphs"] == [] and code_page["long_paragraph_count"] == 0
              and not any("very long" in w for w in code_page["warnings"])
              and no_tag["long_paragraphs"] is None and no_tag["long_paragraph_count"] is None
              and not any("very long" in w for w in no_tag["warnings"])
              and _long_paragraphs("<article><p>" + "word " * 151 + "</p><p>" + "word " * 100 + "</p></article>") == [{"index": 1, "words": 151}]
              and _long_paragraphs("<article><p>short paragraph</p></article>") == []
              and _long_paragraphs("<p>no article tag</p>") is None)
        detail = (f"good: long={good['long_paragraph_count']}, warnings={len(good['warnings'])}; "
                  f"wall: {wall['long_paragraphs']} (warnings={len(wall['warnings'])}); "
                  f"exactly 150: long={exact['long_paragraph_count']}; "
                  f"code block: long={code_page['long_paragraph_count']}; "
                  f"no <article>: long={no_tag['long_paragraphs']}, count={no_tag['long_paragraph_count']}")
    except Exception as exc:
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    results.append(("Long-paragraph (readability) check (offline synthetic pages)", ok, detail))

    # 28. URL-quality check (Day 29 — offline synthetic sitemap, no
    # network). Every check so far judges what is ON a page — this
    # one judges the address itself: Google reads the words in a
    # URL, so the tidy form is lowercase words joined by hyphens.
    # A tidy sitemap (homepage, a normal article, a tools page, a
    # slug of exactly 75 characters) flags nothing; an untidy one
    # flags capitals, an underscore, percent-encoding, a query
    # string, a fragment, a double slash, a trailing slash and a
    # 76-character slug — each with its reason in plain words. The
    # helper itself: a tidy URL gives an empty list.
    try:
        from zavia_agent.seo import _url_issues, check_url_quality

        class _FakeSitemapClient:
            def __init__(self, urls):
                self._urls = urls

            def get_sitemap_urls(self):
                return list(self._urls)

        tidy = check_url_quality(_FakeSitemapClient([
            "https://zaviamagazine.dev/",
            "https://zaviamagazine.dev/article/how-to-learn-python-fast",
            "https://zaviamagazine.dev/tools/qr-code-generator",
            "https://zaviamagazine.dev/article/" + "a" * 75,
        ]))
        untidy = check_url_quality(_FakeSitemapClient([
            "https://zaviamagazine.dev/article/My-First-Post",
            "https://zaviamagazine.dev/article/my_first_post",
            "https://zaviamagazine.dev/article/my%20post",
            "https://zaviamagazine.dev/article/my-post?page=1",
            "https://zaviamagazine.dev/article/my-post#section",
            "https://zaviamagazine.dev//article/my-post",
            "https://zaviamagazine.dev/article/my-post/",
            "https://zaviamagazine.dev/article/" + "b" * 76,
            "https://zaviamagazine.dev/article/a-perfectly-fine-post",
        ]))
        reasons = " | ".join("; ".join(item["issues"]) for item in untidy["flagged"])
        ok = (tidy["total_urls"] == 4 and tidy["flagged"] == [] and tidy["clean"] == 4
              and tidy["ok"] is True
              and untidy["total_urls"] == 9 and len(untidy["flagged"]) == 8
              and untidy["clean"] == 1 and untidy["ok"] is False
              and "capital letters" in reasons
              and "underscore" in reasons
              and "percent-encoding" in reasons
              and "query string" in reasons
              and "fragment" in reasons
              and "double slash" in reasons
              and "trailing slash" in reasons
              and "very long slug (76 characters" in reasons
              and _url_issues("https://zaviamagazine.dev/article/how-to-learn-python-fast") == []
              and _url_issues("https://zaviamagazine.dev/") == [])
        detail = (f"tidy: {tidy['clean']}/{tidy['total_urls']} clean, ok={tidy['ok']}; "
                  f"untidy: {len(untidy['flagged'])} flagged, {untidy['clean']} clean, ok={untidy['ok']}")
    except Exception as exc:
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    results.append(("URL-quality check (offline synthetic sitemap)", ok, detail))

    # 29. Oversized in-body image check (Day 30 — offline synthetic
    # pages + a fake session, no network). A picture in the article
    # body over 200 KB makes the page slow on a phone, and Google
    # ranks fast pages higher. The weight comes from the
    # Content-Length header of the same headers-only fetch the
    # broken-image check makes. A page whose pictures are light
    # (100 KB) warns about nothing; a page with a 400 KB picture
    # and a 300 KB one warns that 2 images are very heavy and
    # names them heaviest first; a picture of exactly 200 KB is
    # fine — only a heavier one warns. A picture whose reply has
    # no Content-Length header has an unknown size, so it is not
    # judged; a broken (404) picture is broken, not oversized,
    # even when its reply claims a huge size. A fake client with
    # no session makes no size claim at all.
    try:
        from zavia_agent.seo import MAX_IMAGE_BYTES, _check_image_urls

        class _FakeSizeResp:
            def __init__(self, status, size=None):
                self.status_code = status
                # size None = no Content-Length header at all (a
                # chunked reply) — the weight is then unknown.
                self.headers = {} if size is None else {"Content-Length": str(size)}

            def close(self):
                pass

        class _FakeSizeSession:
            def __init__(self, answers):
                self._answers = answers

            def get(self, url, timeout=None, stream=False):
                status, size = self._answers.get(url, (404, None))
                return _FakeSizeResp(status, size)

        class _FakeSizeClient:
            def __init__(self, html_text, answers):
                self._html = html_text
                self.session = _FakeSizeSession(answers)

            def get_article(self, slug):
                return {"slug": slug, "url": "https://zaviamagazine.dev/article/" + slug,
                        "status": 200, "title": "Fake Article About Learning Python Fast", "html": self._html}

        def _size_page(images):
            head = ("<html><head><title>Fake Article About Learning Python Fast</title>"
                    '<link rel="canonical" href="https://zaviamagazine.dev/article/fake">'
                    '<meta name="description" content="A fine description that is long enough to pass the fifty character minimum.">'
                    '<meta property="og:title" content="Fake Article">'
                    '<meta property="og:description" content="A fine description.">'
                    '<meta property="og:image" content="https://example.com/og.jpg">'
                    '<meta property="og:image:alt" content="A fake picture.">'
                    '<meta name="twitter:card" content="summary_large_image">'
                    '<script type="application/ld+json">{"@context":"https://schema.org","@type":"BlogPosting",'
                    '"headline":"Fake Article","datePublished":"2026-11-25T00:00:00Z",'
                    '"author":{"@type":"Person","name":"Uzair Malik"},'
                    '"image":"https://example.com/og.jpg"}</script></head>')
            # Short paragraphs (at most 100 words each) — one
            # 350-word paragraph would trip the long-paragraph
            # check (Day 28). Word count unchanged.
            body = ("<body><h1>Fake Article About Learning Python Fast</h1><article><h2>First Section</h2>"
                    "<p><a href=\"/article/related-one\">word</a> " + "word " * 99 + "</p>"
                    "<p>" + "word " * 100 + "</p><p>" + "word " * 100 + "</p><p>" + "word " * 50 + "</p>"
                    + images + "</article></body></html>")
            return head + body

        light_pic = "https://example.com/light.jpg"
        heavy_pic = "https://example.com/heavy.jpg"
        heavier_pic = "https://example.com/heavier.jpg"
        exact_pic = "https://example.com/exact.jpg"
        unknown_pic = "https://example.com/unknown.jpg"
        gone_pic = "https://example.com/gone.jpg"
        answers = {"https://example.com/og.jpg": (200, 80 * 1024),
                   light_pic: (200, 100 * 1024),
                   heavy_pic: (200, 300 * 1024),
                   heavier_pic: (200, 400 * 1024),
                   exact_pic: (200, MAX_IMAGE_BYTES),
                   unknown_pic: (200, None),
                   gone_pic: (404, 900 * 1024)}
        light = check_article(_FakeSizeClient(
            _size_page(f'<img src="{light_pic}" alt="A light picture.">'), answers), "fake")
        heavy = check_article(_FakeSizeClient(
            _size_page(f'<img src="{heavy_pic}" alt="A heavy picture.">'
                       f'<img src="{heavier_pic}" alt="A heavier picture.">'
                       f'<img src="{light_pic}" alt="A light picture.">'), answers), "fake")
        exact = check_article(_FakeSizeClient(
            _size_page(f'<img src="{exact_pic}" alt="Exactly at the limit.">'), answers), "fake")
        unknown = check_article(_FakeSizeClient(
            _size_page(f'<img src="{unknown_pic}" alt="No size header.">'), answers), "fake")
        gone = check_article(_FakeSizeClient(
            _size_page(f'<img src="{gone_pic}" alt="A gone picture.">'), answers), "fake")
        helper_broken, helper_unchecked, helper_oversized = _check_image_urls(
            _FakeSizeSession(answers), [light_pic, heavier_pic, gone_pic])
        ok = (light["image_oversized"] == [] and not light["warnings"]
              and heavy["image_oversized"] == [{"url": heavier_pic, "bytes": 400 * 1024},
                                               {"url": heavy_pic, "bytes": 300 * 1024}]
              and any("2 images in the article are very heavy" in w for w in heavy["warnings"])
              and any("heavier.jpg (400 KB), https://example.com/heavy.jpg (300 KB)" in w
                      for w in heavy["warnings"])
              and exact["image_oversized"] == []
              and not any("very heavy" in w for w in exact["warnings"])
              and unknown["image_oversized"] == [] and unknown["image_broken"] == []
              and not any("very heavy" in w for w in unknown["warnings"])
              and gone["image_oversized"] == []
              and gone["image_broken"] == [{"url": gone_pic, "status": 404}]
              and helper_broken == [{"url": gone_pic, "status": 404}]
              and helper_unchecked == []
              and helper_oversized == [{"url": heavier_pic, "bytes": 400 * 1024}])
        detail = (f"light: oversized={len(light['image_oversized'])}, warnings={len(light['warnings'])}; "
                  f"heavy: {heavy['image_oversized']} (warnings={len(heavy['warnings'])}); "
                  f"exactly 200 KB: oversized={len(exact['image_oversized'])}; "
                  f"unknown size: oversized={len(unknown['image_oversized'])}; "
                  f"gone: broken={len(gone['image_broken'])}, oversized={len(gone['image_oversized'])}")
    except Exception as exc:
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    results.append(("Oversized in-body image check (offline synthetic pages)", ok, detail))

    print("Zavia agent — smoke test (no token needed)")
    print("-" * 55)
    all_ok = True
    for name, ok, detail in results:
        mark = "PASS" if ok else "FAIL"
        all_ok = all_ok and ok
        print(f"[{mark}] {name} — {detail}")
    print("-" * 55)
    print("ALL PASS" if all_ok else "SOME CHECKS FAILED — see above.")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
