"""Static content and search checks. No requests, account actions or file access."""
from collections import defaultdict
from html.parser import HTMLParser
from urllib.parse import urlsplit, urljoin, parse_qs
from datetime import date
import re


def clean(s):
    return " ".join(s.split()).casefold()


def web(url):
    try:
        p = urlsplit(url)
        _ = p.port
        return bool(p.scheme in ("http", "https") and p.hostname and
                    p.username is None and not re.search(r"[\s\\]", url))
    except ValueError:
        return False


PLACEHOLDER_RE = re.compile(
    r"\[(?:insert|todo|your |placeholder|यहाँ\s*(?:लिखें|जोड़ें)|escribir|à\s*compléter|hier\s*einfügen|inserir|ここに入力|여기에\s*입력)|\{\{[^}]+\}\}",
    re.I,
)


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.headings = {"title": [], "h1": []}
        self.active = None
        self.skip_tag = None
        self.canonicals, self.descriptions = [], []
        self.missing_alt = self.empty_links = 0
        self.noindex = False
        self.visible_text = []
        self.html_lang = None

    def handle_starttag(self, tag, attrs):
        if self.skip_tag:
            return
        if tag in ("script", "style"):
            self.skip_tag = tag
            return
        a = {k: v or "" for k, v in attrs}
        if tag == "html" and a.get("lang", "").strip():
            self.html_lang = a["lang"].strip().lower()
        if tag in self.headings:
            self.active = tag
            self.headings[tag].append("")
        if tag == "link" and "canonical" in a.get("rel","").lower().split():
            self.canonicals.append(a.get("href","").strip())
        if tag == "img" and "alt" not in a:
            self.missing_alt += 1
        if tag == "a" and "href" in a and a["href"].strip() in ("", "#"):
            self.empty_links += 1
        if tag == "meta":
            name, val = a.get("name","").lower(), a.get("content","").strip()
            if name == "description":
                self.descriptions.append(val)
            if name in ("robots","googlebot") and re.search(r"\b(noindex|none)\b", val, re.I):
                self.noindex = True

    def handle_endtag(self, tag):
        if self.skip_tag:
            if tag == self.skip_tag:
                self.skip_tag = None
            return
        if tag == self.active:
            self.active = None

    def handle_data(self, data):
        if self.skip_tag:
            return
        if data.strip():
            self.visible_text.append(data)
        if self.active:
            self.headings[self.active][-1] += data


def static_html(a, r):
    p = Page()
    p.feed(a["html"])
    p.close()
    issues = r["review"]
    for key, values in {**p.headings, "description":p.descriptions}.items():
        if not any(v.strip() for v in values):
            issues.append("missing_or_empty_" + key)
        if len(values) > 1:
            issues.append("review_multiple_" + key)
    if p.noindex:
        (r["blockers"] if a.get("indexable") is True else issues).append("check_noindex")
    if not p.canonicals:
        issues.append("canonical_not_in_html")
    elif len(p.canonicals) > 1:
        issues.append("multiple_canonicals")
    else:
        href = p.canonicals[0]
        try:
            resolved = urljoin(a.get("url",""),href)
        except ValueError:
            resolved = ""
        if not href or not web(resolved):
            issues.append("check_canonical_target")
        elif a.get("url") and resolved != a["url"]:
            issues.append("confirm_different_canonical")
    if p.missing_alt:
        issues.append("images_without_alt:" + str(p.missing_alt))
    if p.empty_links:
        issues.append("placeholder_links:" + str(p.empty_links))
    expected_lang = a.get("_expected_lang")
    if p.html_lang and expected_lang:
        obs_base = p.html_lang.split("-", 1)[0]
        exp_base = "hi" if expected_lang == "hinglish" else expected_lang.split("-", 1)[0]
        if obs_base != exp_base:
            issues.append(f"check_html_lang_mismatch:{p.html_lang}!={expected_lang}")
    html_text = "\n".join(p.visible_text + p.descriptions)
    return next((t for t in p.headings["title"] if t.strip()), ""), html_text


def pair(x):
    if not isinstance(x, list) or len(x)!=2 or any(type(v) is not int or v<0 for v in x):
        raise ValueError("Expected [impressions, clicks] as nonnegative integers")
    if x[1]>x[0]:
        raise ValueError("Use search clicks bounded by impressions")
    return x


def search(a, r, minimum):
    if "previous" not in a or "current" not in a:
        r["untested"].append("period_comparison")
        return
    i0,c0 = pair(a["previous"])
    i1,c1 = pair(a["current"])
    if a.get("comparable") is not True or min(i0,i1)<minimum:
        r["untested"].append("insufficient_or_unmatched_search_windows")
        return
    delta = c1/i1 - c0/i0
    r["search"] = dict(click_change=c1-c0, impression_change=i1-i0,
                       ctr_change_pp=round(100*delta,3),
                       baseline_click_gap=round(max(0, c0*i1/i0-c1),1))
    if c1*i0 < c0*i1:
        r["review"].append("check_query_mix_position_and_snippet")
    if i1 < i0 and c1 < c0:
        r["review"].append("check_visibility_demand_and_indexing")


def audit(data, today):
    out, groups = {}, defaultdict(list)
    minimum = data.get("min_impressions",100)
    if type(minimum) is not int or minimum<1:
        raise ValueError("min_impressions must be a positive integer")
    for a in data["assets"]:
        key = a["id"]
        if not isinstance(key,str) or not key.strip() or key in out:
            raise ValueError("Asset ID missing or repeated")
        channel = clean(a["channel"])
        if not channel:
            raise ValueError("Missing channel")
        out[key] = r = dict(id=key, channel=channel, blockers=[], review=[],
                             untested=["render_mobile","rights_and_claims","live_conversion"])
        errors, review = r["blockers"], r["review"]
        for field in ("critical_issue","indexable","cta_required","comparable"):
            if field in a and type(a[field]) is not bool:
                raise ValueError("Expected Boolean for "+field)
        for field in ("title","copy","intent","url","cta_url","html"):
            if field in a and not isinstance(a[field],str):
                raise ValueError("Expected text for "+field)
        if a.get("critical_issue"):
            errors.append("reported_critical_issue")
        if "review_due" in a:
            if not isinstance(a["review_due"],str):
                raise ValueError("Expected text for review_due")
            if date.fromisoformat(a["review_due"])<=today:
                review.append("reverify_sources")
        if "status" in a:
            status = a["status"]
            if type(status) is not int or not 100<=status<=599:
                raise ValueError("Invalid observed HTTP status")
            if status >=400:
                errors.append("investigate_http_" + str(status))
            elif status >=300:
                review.append("inspect_redirect_or_cached_response")
        elif "url" in a:
            r["untested"].append("http_status")
        for field in ("url","cta_url"):
            if field in a and not web(a[field]):
                errors.append("invalid_"+field)
        if a.get("cta_required") and not a.get("cta_url"):
            errors.append("missing_cta_url")
        if "utm" in a and a["utm"] is not None:
            utm = a["utm"]
            if not isinstance(utm,dict):
                raise ValueError("Expected object for utm")
            cta = a.get("cta_url","")
            query = parse_qs(urlsplit(cta).query, keep_blank_values=True) if web(cta) else {}
            for tag in ("source","medium","campaign","content"):
                val = utm.get(tag)
                if val is not None and not isinstance(val,str):
                    raise ValueError("Expected text for utm."+tag)
                if not val or query.get("utm_"+tag) != [val]:
                    review.append("check_utm_"+tag)
        title = a.get("title","")
        html_text = ""
        if "html" in a:
            safe = dict(a)
            if not web(a.get("url","")):
                safe.pop("url",None)
            if isinstance(data.get("language"),str) and data["language"].strip():
                safe["_expected_lang"] = data["language"].strip().lower()
            parsed_title, html_text = static_html(safe,r)
            title = parsed_title or title
        elif channel == "website":
            r["untested"].append("static_html")
        if not a.get("copy","").strip() and not a.get("html","").strip():
            r["untested"].append("asset_text")
        if any(PLACEHOLDER_RE.search(s) for s in (a.get("copy",""), a.get("title",""), html_text)):
            errors.append("unresolved_copy_placeholder")
        for kind, v in (("title",title), ("copy",a.get("copy","")), ("intent",a.get("intent",""))):
            if clean(v):
                groups[channel,kind,clean(v)].append(key)
        if channel=="website" or "current" in a or "previous" in a:
            search(a,r,minimum)
    for (_,kind,_), ids in groups.items():
        if len(ids)>1:
            for key in ids:
                others = [i for i in ids[:6] if i!=key][:5]
                out[key]["review"].append(f"shared_{kind}({len(ids)}):"+ ",".join(others))
    for r in out.values():
        r["priority"] = "1-fix" if r["blockers"] else "2-review" if r["review"] else "3-monitor_or_collect"
    return sorted(out.values(), key=lambda r:(r["priority"],-r.get("search",{}).get("baseline_click_gap",0),r["id"]))
