"""Deep local SEO, GEO/AEO (AI Search), sitemap.xml, hreflang, JSON-LD and internal-link auditor.

Standard library only. Local-only (never crawls or makes network requests).
"""
import argparse
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import date, timedelta
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, urlunsplit


QUESTION_RE = re.compile(
    r"(\?|\b(?:how|what|why|when|which|vs|versus|compare|cost|checklist|kaise|kya|kyun|kaun)\b|कैसे|क्या|क्यों|कौन)",
    re.I,
)


def _norm_url(url):
    p = urlsplit(url.strip())
    if p.scheme not in ("http", "https") or not p.hostname:
        return ""
    path = p.path or "/"
    return urlunsplit((p.scheme.lower(), p.netloc.lower(), path, p.query, ""))


def _local_tag(tag):
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _parse_iso_date(val):
    if not val:
        return None
    s = val.strip()[:10]
    try:
        return date.fromisoformat(s)
    except ValueError:
        return None


def audit_sitemap(xml_path, as_of=None, stale_days=180):
    today = date.fromisoformat(as_of) if as_of else date.today()
    tree = ET.parse(xml_path)
    root = tree.getroot()
    root_name = _local_tag(root.tag)

    if root_name == "sitemapindex":
        children = []
        for elem in root:
            if _local_tag(elem.tag) == "sitemap":
                loc = next((c.text.strip() for c in elem if _local_tag(c.tag) == "loc" and c.text), "")
                lastmod = next((c.text.strip() for c in elem if _local_tag(c.tag) == "lastmod" and c.text), "")
                children.append({"loc": loc, "lastmod": lastmod})
        return {
            "type": "sitemapindex",
            "child_sitemaps": len(children),
            "sitemaps": children,
            "note": "Audit each child urlset XML individually.",
        }

    if root_name != "urlset":
        raise ValueError(f"Unsupported XML root element: {root_name!r}")

    urls = []
    seen = set()
    duplicates = []
    invalid_urls = []
    non_https = []
    missing_lastmod = []
    stale_urls = []
    # hreflang map: source_norm_url -> {lang: target_norm_url}
    hreflang_map = {}

    for elem in root:
        if _local_tag(elem.tag) != "url":
            continue
        loc = ""
        lastmod = ""
        alternates = {}
        for child in elem:
            ctag = _local_tag(child.tag)
            if ctag == "loc" and child.text:
                loc = child.text.strip()
            elif ctag == "lastmod" and child.text:
                lastmod = child.text.strip()
            elif ctag == "link" and child.attrib.get("rel", "").lower() == "alternate":
                hl = child.attrib.get("hreflang", "").strip().lower()
                hf = child.attrib.get("href", "").strip()
                if hl and hf:
                    alternates[hl] = _norm_url(hf) or hf

        norm = _norm_url(loc)
        if not norm:
            invalid_urls.append(loc)
            continue
        if norm in seen:
            duplicates.append(norm)
        seen.add(norm)
        if urlsplit(norm).scheme != "https":
            non_https.append(norm)
        if not lastmod:
            missing_lastmod.append(norm)
        else:
            d = _parse_iso_date(lastmod)
            if d is None:
                invalid_urls.append(f"{norm} (invalid lastmod: {lastmod})")
            elif (today - d) > timedelta(days=stale_days):
                stale_urls.append({"url": norm, "lastmod": lastmod, "age_days": (today - d).days})
        if alternates:
            hreflang_map[norm] = alternates
        urls.append({"url": norm, "lastmod": lastmod or None, "hreflang_count": len(alternates)})

    # Check hreflang self-reference, x-default, and reciprocity
    hreflang_issues = []
    for src, alts in hreflang_map.items():
        if src not in alts.values():
            hreflang_issues.append({"url": src, "issue": "missing_self_hreflang"})
        if "x-default" not in alts:
            hreflang_issues.append({"url": src, "issue": "missing_x_default"})
        for lang, target in alts.items():
            if target == src:
                continue
            target_alts = hreflang_map.get(target)
            if target_alts is None:
                hreflang_issues.append({"url": src, "target": target, "lang": lang, "issue": "target_missing_from_sitemap_or_no_hreflang"})
            elif src not in target_alts.values():
                hreflang_issues.append({"url": src, "target": target, "lang": lang, "issue": "non_reciprocal_hreflang"})

    return {
        "type": "urlset",
        "total_urls": len(urls),
        "unique_urls": len(seen),
        "duplicates": sorted(set(duplicates)),
        "invalid_urls": invalid_urls,
        "non_https": sorted(set(non_https)),
        "missing_lastmod": missing_lastmod,
        "stale_urls": stale_urls,
        "hreflang_pages": len(hreflang_map),
        "hreflang_issues": hreflang_issues,
        "urls": sorted(seen),
    }


class GeoPageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = ""
        self.h1s = []
        self.subheadings = []
        self.tables = 0
        self.lists = 0
        self.paragraphs = []
        self.links = []
        self.json_ld_raw = []
        self.meta_author = ""
        self.time_dates = []
        self.html_lang = ""
        self.hreflangs = {}
        self.canonical = ""
        self.noindex = False
        self._active = None
        self._buf = []
        self._in_jsonld = False
        self._skip = None

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if tag == "script":
            t = a.get("type", "").strip().lower()
            if "ld+json" in t:
                self._in_jsonld = True
                self._buf = []
            else:
                self._skip = "script"
            return
        if tag == "style":
            self._skip = "style"
            return
        if self._skip:
            return
        if tag == "html" and a.get("lang", "").strip():
            self.html_lang = a["lang"].strip().lower()
        elif tag in ("title", "h1", "h2", "h3", "p"):
            self._active = tag
            self._buf = []
        elif tag == "table":
            self.tables += 1
        elif tag in ("ul", "ol"):
            self.lists += 1
        elif tag == "a" and a.get("href", "").strip():
            self.links.append(a["href"].strip())
        elif tag == "time" and a.get("datetime", "").strip():
            self.time_dates.append(a["datetime"].strip())
        elif tag == "meta":
            name = a.get("name", "").strip().lower()
            prop = a.get("property", "").strip().lower()
            content = a.get("content", "").strip()
            if name == "author" and content:
                self.meta_author = content
            if prop in ("article:published_time", "article:modified_time") and content:
                self.time_dates.append(content)
            if name in ("robots", "googlebot") and re.search(r"\b(noindex|none)\b", content, re.I):
                self.noindex = True
        elif tag == "link":
            rels = a.get("rel", "").lower().split()
            href = a.get("href", "").strip()
            if "canonical" in rels and href:
                self.canonical = href
            if "alternate" in rels and a.get("hreflang") and href:
                self.hreflangs[a["hreflang"].strip().lower()] = href

    def handle_endtag(self, tag):
        if tag == "script" and self._in_jsonld:
            self.json_ld_raw.append("".join(self._buf).strip())
            self._in_jsonld = False
            self._buf = []
            return
        if self._skip and tag == self._skip:
            self._skip = None
            return
        if self._active == tag:
            txt = " ".join("".join(self._buf).split())
            if tag == "title" and not self.title:
                self.title = txt
            elif tag == "h1":
                self.h1s.append(txt)
            elif tag in ("h2", "h3"):
                self.subheadings.append(txt)
            elif tag == "p" and txt:
                self.paragraphs.append(txt)
            self._active = None
            self._buf = []

    def handle_data(self, data):
        if self._in_jsonld or self._active:
            self._buf.append(data)


def _extract_schema_types(obj, found):
    if isinstance(obj, list):
        for item in obj:
            _extract_schema_types(item, found)
    elif isinstance(obj, dict):
        t = obj.get("@type")
        if isinstance(t, str):
            found.append(t)
        elif isinstance(t, list):
            found.extend(str(x) for x in t)
        if "@graph" in obj:
            _extract_schema_types(obj["@graph"], found)


def audit_pages(pages, sitemap_urls=None):
    known_urls = set()
    parsed = []
    for p in pages:
        url = _norm_url(p.get("url", ""))
        if not url:
            raise ValueError(f"Page missing valid http(s) url: {p.get('url')!r}")
        known_urls.add(url)
        parsed.append((url, p))

    all_valid_targets = set(known_urls)
    if sitemap_urls:
        all_valid_targets.update(sitemap_urls)

    inbound = defaultdict(set)
    intent_groups = defaultdict(list)
    h1_groups = defaultdict(list)
    page_reports = []

    for url, entry in parsed:
        host = urlsplit(url).netloc
        gp = GeoPageParser()
        gp.feed(entry.get("html", ""))
        gp.close()

        # JSON-LD inspection
        schema_types = []
        schema_errors = []
        schema_dates = []
        schema_has_author = False
        for idx, raw in enumerate(gp.json_ld_raw, 1):
            try:
                obj = json.loads(raw)
                _extract_schema_types(obj, schema_types)
                blob = json.dumps(obj)
                if '"datePublished"' in blob or '"dateModified"' in blob:
                    schema_dates.append(f"jsonld_{idx}")
                if '"author"' in blob:
                    schema_has_author = True
            except json.JSONDecodeError as e:
                schema_errors.append(f"invalid_json_ld_block_{idx}:{e.msg}")

        # Internal link graph
        internal_out = set()
        dead_internal = []
        for href in gp.links:
            if href.startswith(("#", "mailto:", "tel:", "javascript:")):
                continue
            resolved = _norm_url(urljoin(url, href))
            if not resolved:
                continue
            if urlsplit(resolved).netloc == host:
                if resolved != url:
                    internal_out.add(resolved)
                    inbound[resolved].add(url)
                    if len(all_valid_targets) > 1 and resolved not in all_valid_targets:
                        dead_internal.append(resolved)

        question_headings = [h for h in gp.subheadings if QUESTION_RE.search(h)]
        concise_answers = [para for para in gp.paragraphs if 40 <= len(para) <= 320]
        has_provenance_date = bool(gp.time_dates or schema_dates)
        has_author = bool(gp.meta_author or schema_has_author)

        blockers = []
        geo_recommendations = []
        if gp.noindex:
            blockers.append("page_marked_noindex")
        if schema_errors:
            blockers.extend(schema_errors)
        if not schema_types:
            geo_recommendations.append("add_json_ld_schema_matching_visible_content")
        if not gp.tables and not gp.lists:
            geo_recommendations.append("add_extractable_checklist_or_comparison_table")
        if not question_headings:
            geo_recommendations.append("add_buyer_question_h2_headings_with_direct_answers")
        if not concise_answers:
            geo_recommendations.append("add_concise_2_sentence_direct_answer_block")
        if not has_provenance_date:
            geo_recommendations.append("add_visible_date_and_dateModified_metadata")
        if not has_author:
            geo_recommendations.append("add_named_author_or_organization_provenance")
        if dead_internal:
            geo_recommendations.append("fix_unmatched_internal_links:" + ",".join(sorted(set(dead_internal))[:5]))

        intent = " ".join(str(entry.get("intent", "")).split()).casefold()
        if intent:
            intent_groups[intent].append(url)
        if gp.h1s and gp.h1s[0].strip():
            h1_groups[" ".join(gp.h1s[0].split()).casefold()].append(url)

        page_reports.append({
            "url": url,
            "html_lang": gp.html_lang or None,
            "title": gp.title or None,
            "h1": gp.h1s[0] if gp.h1s else None,
            "schema_types": sorted(set(schema_types)),
            "outbound_internal_links": len(internal_out),
            "dead_internal_links": sorted(set(dead_internal)),
            "geo_signals": {
                "question_headings": len(question_headings),
                "tables": gp.tables,
                "lists": gp.lists,
                "concise_answer_blocks": len(concise_answers),
                "has_author": has_author,
                "has_date": has_provenance_date,
                "hreflang_count": len(gp.hreflangs),
            },
            "blockers": blockers,
            "recommendations": geo_recommendations,
        })

    # Attach inbound link counts and identify orphan pages (excluding root "/")
    orphans = []
    for rep in page_reports:
        in_cnt = len(inbound.get(rep["url"], ()))
        rep["inbound_internal_links"] = in_cnt
        path = urlsplit(rep["url"]).path
        if len(page_reports) > 1 and in_cnt == 0 and path not in ("", "/"):
            orphans.append(rep["url"])
            rep["recommendations"].append("orphan_page_add_internal_links_from_hub")

    cannibalization = []
    for kind, groups in (("intent", intent_groups), ("h1", h1_groups)):
        for key, urls_list in groups.items():
            if len(urls_list) > 1:
                cannibalization.append({"type": kind, "value": key, "urls": sorted(urls_list)})

    return {
        "page_count": len(page_reports),
        "orphan_pages": sorted(orphans),
        "cannibalization_clusters": cannibalization,
        "pages": page_reports,
    }


def load_html_dir(html_dir, base_url):
    base = base_url.rstrip("/")
    pages = []
    for dp, _, fns in os.walk(html_dir):
        for fn in sorted(fns):
            if not fn.lower().endswith((".html", ".htm")):
                continue
            fp = os.path.join(dp, fn)
            rel = os.path.relpath(fp, html_dir).replace("\\", "/")
            if rel.endswith("index.html"):
                rel = rel[:-10]
            url = f"{base}/{rel}".rstrip("/") or f"{base}/"
            if url == base:
                url = base + "/"
            with open(fp, encoding="utf-8-sig") as f:
                pages.append({"url": url, "html": f.read()})
    return pages


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sitemap", help="Local sitemap.xml path")
    parser.add_argument("--pages", help="Local JSON array (or {pages:[...]}) of HTML snapshots")
    parser.add_argument("--html-dir", help="Directory of local .html files")
    parser.add_argument("--base-url", default="https://example.com", help="Base URL for --html-dir")
    parser.add_argument("--as-of", help="ISO date YYYY-MM-DD for sitemap staleness checks")
    parser.add_argument("--stale-days", type=int, default=180)
    parser.add_argument("--out", help="Optional output JSON path")
    args = parser.parse_args()

    try:
        if not any((args.sitemap, args.pages, args.html_dir)):
            parser.error("Supply at least one of --sitemap, --pages, or --html-dir")
        report = {}
        sm_urls = None
        if args.sitemap:
            sm = audit_sitemap(args.sitemap, args.as_of, args.stale_days)
            report["sitemap"] = sm
            sm_urls = sm.get("urls")
        pages_list = []
        if args.pages:
            with open(args.pages, encoding="utf-8-sig") as f:
                raw = json.load(f)
            pages_list.extend(raw["pages"] if isinstance(raw, dict) else raw)
        if args.html_dir:
            pages_list.extend(load_html_dir(args.html_dir, args.base_url))
        if pages_list:
            report["geo_seo"] = audit_pages(pages_list, sm_urls)
        report["note"] = "Local static SEO/GEO audit only. Verify live HTTP codes, JS rendering, robots.txt and actual AI engine citations separately."

        rendered = json.dumps(report, indent=2, ensure_ascii=False)
        if args.out:
            os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
            with open(args.out, "w", encoding="utf-8") as f:
                f.write(rendered + "\n")
            print(json.dumps({"written": args.out}, indent=2))
        else:
            print(rendered)
    except (OSError, ValueError, KeyError, ET.ParseError, json.JSONDecodeError) as err:
        sys.exit("SEO/GEO audit error: " + str(err))


if __name__ == "__main__":
    main()
