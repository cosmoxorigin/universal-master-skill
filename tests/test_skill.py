import json
import os
import subprocess
import sys
import tempfile
import unicodedata
import unittest
import zipfile
from datetime import date
from decimal import Decimal

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPTS = os.path.join(ROOT, "scripts")
ASSETS = os.path.join(ROOT, "assets")
sys.path.insert(0, SCRIPTS)

import budget
import campaign
import check
import content_qa
import experiment
import growth
import ingest
import learner
import ledger
import locales as loc_mod
import pinterest_csv
import pinterest_intel
import recycle
import render
import report
import resize
import seo_audit
import um
import validate_skill
import xml.etree.ElementTree as ET


def run_script(script_name, args, stdin_data=None):
    return subprocess.run(
        [sys.executable, "-B", os.path.join(SCRIPTS, script_name), *args],
        input=stdin_data,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


class TestGrowthAnalytics(unittest.TestCase):
    def test_example_campaign_cli_and_stdin(self):
        p = os.path.join(ASSETS, "campaign.example.json")
        r = run_script("growth.py", [p])
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(data["sales"]["channels"]["instagram"]["cost_per_qualified"], "600.00")
        self.assertEqual(data["sales"]["totals"]["wins"], 1)
        self.assertFalse(data["sales"]["partial"])

        with open(p, encoding="utf-8") as f:
            raw = f.read()
        r2 = run_script("growth.py", ["-"], stdin_data=raw)
        self.assertEqual(r2.returncode, 0, r2.stderr)
        self.assertEqual(json.loads(r2.stdout), data)

    def test_advanced_multitouch_margin_roas_and_close_rate(self):
        p = os.path.join(ASSETS, "campaign.advanced.example.json")
        r = run_script("growth.py", [p])
        self.assertEqual(r.returncode, 0, r.stderr)
        sales = json.loads(r.stdout)["sales"]
        # Revenue credited ONCE per deal (15000 + 25000 = 40000)
        self.assertEqual(sales["totals"]["wins"], 2)
        self.assertEqual(sales["totals"]["revenue"], "40000")
        self.assertEqual(sales["totals"]["spend"], "2000")
        self.assertEqual(sales["totals"]["roas"], "20.00")
        self.assertEqual(sales["totals"]["gross_profit"], "16000.00")
        self.assertEqual(sales["totals"]["contribution_after_spend"], "14000.00")
        # Assists reported separately without inflating attributed revenue
        self.assertEqual(sales["channels"]["pinterest"]["wins"], 0)
        self.assertEqual(sales["channels"]["pinterest"]["assisted_wins"], 1)
        self.assertEqual(sales["channels"]["pinterest"]["assisted_revenue"], "15000")
        self.assertEqual(sales["channels"]["pinterest"]["first_touch_leads"], 1)
        self.assertEqual(sales["channels"]["instagram"]["roas"], "25.00")
        self.assertEqual(sales["channels"]["instagram"]["close_rate"], "0.50")
        self.assertEqual(sales["channels"]["linkedin"]["breakeven_roas"], "2.50")

    def test_channel_normalization_and_dup_spend(self):
        res = growth.sales({
            "currency": "INR", "period": "2026-06", "attribution": "last",
            "spend": {"Instagram": "500"},
            "sales": [{"channel": " instagram ", "lead_id": "l1", "qualified": True}],
        })
        self.assertEqual(list(res["channels"].keys()), ["instagram"])
        self.assertEqual(res["channels"]["instagram"]["cost_per_qualified"], Decimal("500.00"))
        with self.assertRaises(ValueError):
            growth.sales({
                "currency": "INR", "period": "2026-06", "attribution": "last",
                "spend": {"Instagram": "500", "instagram": "100"},
                "sales": [],
            })

    def test_per_channel_vs_cross_channel_bad_leads(self):
        same = growth.sales({
            "currency": "INR", "period": "2026-06", "attribution": "a",
            "spend": {"ig": "500", "fb": "400"},
            "sales": [
                {"channel": "ig", "lead_id": "l1", "qualified": True},
                {"channel": "fb", "lead_id": "l2", "qualified": True},
                {"channel": "fb", "lead_id": "l2", "qualified": False},
            ],
        })
        self.assertEqual(same["channels"]["ig"]["cost_per_qualified"], Decimal("500.00"))
        self.assertIsNone(same["channels"]["fb"]["cost_per_qualified"])
        self.assertTrue(same["partial"])

        cross = growth.sales({
            "currency": "INR", "period": "2026-06", "attribution": "a",
            "spend": {"ig": "500", "fb": "400"},
            "sales": [
                {"channel": "ig", "lead_id": "l1", "qualified": True},
                {"channel": "fb", "lead_id": "l1", "qualified": True},
            ],
        })
        self.assertIsNone(cross["channels"]["ig"]["cost_per_qualified"])
        self.assertIsNone(cross["channels"]["fb"]["cost_per_qualified"])

    def test_disqualified_won_deal_warning(self):
        s = growth.sales({
            "currency": "INR", "period": "2026-06", "attribution": "a",
            "sales": [{"channel": "ig", "lead_id": "l1", "qualified": False, "deal_id": "d1", "revenue": "5000"}],
        })
        self.assertEqual(s["warnings"], ["won_deal_on_disqualified_lead:d1"])

    def test_baseline_comparison_and_regressions(self):
        base_in = {
            "brand": "b", "market": "IN", "language": "hi", "as_of": "2026-05-31",
            "currency": "INR", "period": "2026-05", "attribution": "last",
            "assets": [{"id": "home", "channel": "website", "url": "https://example.com/", "html": "<title>T</title><meta name='robots' content='noindex'>", "indexable": True}],
            "spend": {"instagram": "500"},
            "sales": [{"channel": "instagram", "lead_id": "l1", "qualified": True, "deal_id": "d1", "revenue": "10000"}],
        }
        base_out = json.loads(json.dumps(growth.run(base_in), default=str))
        cur_in = {
            "brand": "b", "market": "IN", "language": "hi", "as_of": "2026-06-30",
            "currency": "INR", "period": "2026-06", "attribution": "last",
            "assets": [{"id": "home", "channel": "website", "url": "https://example.com/", "html": "<title>T</title><meta name='description' content='d'><h1>H</h1><link rel='canonical' href='https://example.com/'>"}],
            "spend": {"instagram": "1000"},
            "sales": [{"channel": "instagram", "lead_id": "l2", "qualified": True, "deal_id": "d2", "revenue": "6000"}],
        }
        cur_out = growth.run(cur_in, baseline=base_out)
        comp = cur_out["comparison"]
        self.assertIn("instagram:revenue_down", comp["regressions"])
        self.assertIn("instagram:roas_down", comp["regressions"])
        self.assertIn("instagram:cpql_up", comp["regressions"])
        self.assertEqual(comp["assets"][0]["resolved_blockers"], ["check_noindex"])

        # Mismatched brand must fail
        base_wrong = dict(base_out, brand="other")
        with self.assertRaises(ValueError):
            growth.run(cur_in, baseline=base_wrong)

    def test_trend_validation_and_nan_reject(self):
        with self.assertRaises(ValueError):
            growth.trend({"topic": "t", "source": "s", "metric": "m", "channel": "c", "days": 7, "points": [["2026-06-14", 1, "x"]]}, date(2026, 6, 30))
        with self.assertRaises(ValueError):
            growth.number(True)
        r = run_script("growth.py", ["-"], stdin_data='{"brand":"b","market":"IN","language":"hi","as_of":"2026-06-30","trends":[{"topic":"t","source":"s","metric":"m","channel":"c","days":7,"points":[["2026-06-14",NaN]]}]}')
        self.assertNotEqual(r.returncode, 0)


class TestContentQA(unittest.TestCase):
    def test_placeholders_and_script_skipping(self):
        res = content_qa.audit({"assets": [
            {"id": "p1", "channel": "website", "title": "[TODO] Title", "html": "<title>[TODO] Title</title><h1>OK</h1>"},
            {"id": "p2", "channel": "website", "html": "<title>OK</title><meta name='description' content='d'><h1>Real</h1><script>var s='{{tpl}}<h1>fake</h1>';</script><style>/* [TODO] */</style><link rel='canonical' href='https://example.com/'>", "url": "https://example.com/"},
            {"id": "p3", "channel": "website", "html": "<title>OK</title><h1>{{heading}}</h1>"},
            {"id": "p4", "channel": "website", "html": "<title>OK</title><meta name='description' content='[TODO] add desc'><h1>OK</h1>"},
        ]}, date(2026, 6, 30))
        by_id = {x["id"]: x for x in res}
        self.assertIn("unresolved_copy_placeholder", by_id["p1"]["blockers"])
        self.assertEqual(by_id["p2"]["blockers"], [])
        self.assertNotIn("review_multiple_h1", by_id["p2"]["review"])
        self.assertIn("unresolved_copy_placeholder", by_id["p3"]["blockers"])
        self.assertIn("unresolved_copy_placeholder", by_id["p4"]["blockers"])

    def test_utm_and_review_due_type_validation(self):
        with self.assertRaises(ValueError):
            content_qa.audit({"assets": [{"id": "u", "channel": "website", "utm": "bad"}]}, date(2026, 6, 30))
        with self.assertRaises(ValueError):
            content_qa.audit({"assets": [{"id": "u", "channel": "website", "utm": {"source": 123}}]}, date(2026, 6, 30))
        with self.assertRaises(ValueError):
            content_qa.audit({"assets": [{"id": "u", "channel": "website", "review_due": 20260630}]}, date(2026, 6, 30))


class TestCheckAndResize(unittest.TestCase):
    def test_brief_preset_and_pixel_contrast(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as td:
            good_img = os.path.join(td, "good.png")
            bad_img = os.path.join(td, "bad.png")
            Image.new("RGB", (1080, 1350), (250, 244, 231)).save(good_img)
            Image.new("RGB", (1080, 1350), (20, 42, 42)).save(bad_img)

            r_good = run_script("check.py", ["--brief", os.path.join(ASSETS, "brief.json"), "--preset", "instagram-carousel", "--pixel-contrast", good_img])
            self.assertEqual(r_good.returncode, 0, r_good.stderr)
            d_good = json.loads(r_good.stdout)
            self.assertEqual(d_good["files"][0]["flags"], [])
            self.assertGreater(d_good["files"][0]["pixel_contrast"]["regions"]["title"]["median_contrast"], 13.0)

            r_bad = run_script("check.py", ["--brief", os.path.join(ASSETS, "brief.json"), "--preset", "instagram-carousel", "--pixel-contrast", bad_img])
            self.assertEqual(r_bad.returncode, 0, r_bad.stderr)
            d_bad = json.loads(r_bad.stdout)
            self.assertIn("low_pixel_contrast_risk:title", d_bad["files"][0]["flags"])

    def test_list_presets_and_validation(self):
        r = run_script("check.py", ["--list-presets"])
        self.assertEqual(r.returncode, 0, r.stderr)
        presets = json.loads(r.stdout)
        self.assertIn("pinterest-pin", presets)
        self.assertIn("instagram-reel", presets)

        with self.assertRaises(ValueError):
            check.inspect_layout({"width": 100, "height": 100, "blocks": [{"id": "b", "box": [0, 0, 10, 10], "decorative": "false"}]})
        with self.assertRaises(ValueError):
            check.inspect_layout({"width": 100, "height": 100, "safe": [10, 10], "blocks": []})
        nfc = unicodedata.normalize("NFC", "\u0915\u093c\u0940\u092e\u0924")
        nfd = unicodedata.normalize("NFD", "\u0958\u0940\u092e\u0924")
        lay = check.inspect_layout({"width": 100, "height": 100, "safe": [0, 0, 0, 0], "blocks": [{"id": "h", "box": [0, 0, 50, 50], "fg": "#000000", "bg": "#FFFFFF", "intended_copy": nfc, "observed_copy": nfd}]})
        self.assertEqual(lay["flags"], [])

    def test_resize_all_four_contain_and_cover(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as td:
            src = os.path.join(td, "master.png")
            out_dir = os.path.join(td, "out")
            Image.new("RGB", (1600, 1600), (30, 80, 100)).save(src)
            manifest = resize.export_variants(src, ["all-four"], out_dir, mode="contain", bg="#FAF4E7", fmt="png")
            self.assertEqual(len(manifest["outputs"]), 4)
            sizes = {o["preset"]: (o["width"], o["height"]) for o in manifest["outputs"]}
            self.assertEqual(sizes["pinterest-pin"], (1000, 1500))
            self.assertEqual(sizes["instagram-carousel"], (1080, 1350))
            self.assertEqual(sizes["facebook-feed"], (1080, 1350))
            self.assertEqual(sizes["linkedin-square"], (1200, 1200))
            for o in manifest["outputs"]:
                self.assertTrue(os.path.isfile(o["path"]))
                with Image.open(o["path"]) as im:
                    self.assertEqual(im.size, (o["width"], o["height"]))

            # Cover mode flags crop review
            m_cov = resize.export_variants(src, ["youtube-thumbnail"], out_dir, mode="cover", focus=(0.5, 0.25), fmt="jpeg")
            self.assertIn("verify_crop_and_text_edges", m_cov["outputs"][0]["warnings"])


class TestIngest(unittest.TestCase):
    def test_csv_pii_stripping_and_growth_pipeline(self):
        with tempfile.TemporaryDirectory() as td:
            sales_csv = os.path.join(td, "sales.csv")
            spend_csv = os.path.join(td, "spend.csv")
            with open(sales_csv, "w", encoding="utf-8", newline="") as f:
                f.write("lead_id,channel,qualified,deal_id,revenue,email,phone,assists\n")
                f.write("l1,Instagram,true,d1,15000,a@b.com,9999999999,pinterest|linkedin\n")
                f.write("l2,unknown,, , ,x@y.com,,\n")
            with open(spend_csv, "w", encoding="utf-8", newline="") as f:
                f.write("channel,spend\ninstagram,600\n")

            r = run_script("ingest.py", [
                "--brand", "acme", "--market", "IN", "--language", "hi", "--as-of", "2026-06-30",
                "--sales", sales_csv, "--spend", spend_csv,
                "--currency", "INR", "--period", "2026-06", "--attribution", "last",
            ])
            self.assertEqual(r.returncode, 0, r.stderr)
            doc = json.loads(r.stdout)
            self.assertIn("email", doc["_excluded_columns"]["sales"])
            self.assertIn("phone", doc["_excluded_columns"]["sales"])
            self.assertNotIn("a@b.com", r.stdout)
            self.assertEqual(doc["sales"][0]["assists"], ["pinterest", "linkedin"])
            self.assertIsNone(doc["sales"][1]["qualified"])

            # Feed straight into growth.py
            rg = run_script("growth.py", ["-"], stdin_data=r.stdout)
            self.assertEqual(rg.returncode, 0, rg.stderr)
            out = json.loads(rg.stdout)
            self.assertEqual(out["sales"]["channels"]["instagram"]["roas"], "25.00")


class TestExperiment(unittest.TestCase):
    def test_sample_size_and_low_traffic_warning(self):
        ss = experiment.calc_sample_size(0.04, 0.01, 0.05, 0.80, daily_traffic=200)
        self.assertGreater(ss["sample_per_variant"], 5000)
        self.assertEqual(ss["estimated_days"], 68)
        self.assertNotIn("feasibility_warning", ss)

        ss_slow = experiment.calc_sample_size(0.04, 0.01, 0.05, 0.80, daily_traffic=100)
        self.assertIn("feasibility_warning", ss_slow)

    def test_evaluate_winner_fisher_srm_and_guardrail(self):
        win = experiment.evaluate_ab(3000, 120, 3000, 175, min_sample=2500)
        self.assertEqual(win["method"], "two_proportion_z")
        self.assertEqual(win["verdict"], "variant_winner")

        guard = experiment.evaluate_ab(3000, 120, 3000, 175, guardrail_a=0.95, guardrail_b=0.80)
        self.assertEqual(guard["verdict"], "lift_with_guardrail_breach")

        fish = experiment.evaluate_ab(20, 1, 20, 8)
        self.assertEqual(fish["method"], "fisher_exact")
        self.assertLess(fish["p_value"], 0.05)

        srm = experiment.evaluate_ab(1000, 50, 1400, 110)
        self.assertEqual(srm["verdict"], "srm_warning_do_not_trust")


class TestCampaignAndWebhooks(unittest.TestCase):
    def test_plan_auto_utm_preserves_query_and_fragment(self):
        url = campaign.add_utm("https://example.com/estimate?lang=hi#checklist", "pinterest", "organic", "q3_plan", "pin_1")
        self.assertIn("lang=hi", url)
        self.assertIn("utm_source=pinterest", url)
        self.assertIn("utm_content=pin_1", url)
        self.assertTrue(url.endswith("#checklist"))

        with self.assertRaises(ValueError):
            campaign.add_utm("https://example.com/?email=a@b.com", "pinterest", "organic", "c", "v1")

    def test_30_day_plan_csv_and_webhook_approval_gate(self):
        with open(os.path.join(ASSETS, "story.example.json"), encoding="utf-8") as f:
            story = json.load(f)
        doc = campaign.build_plan(story)
        self.assertEqual(doc["total_items"], 9)  # 4 pin + 3 ig + 2 li
        self.assertTrue(all(x["approval"] == "pending" and x["state"] == "draft" for x in doc["queue"]))
        self.assertTrue(all("+05:30" in x["scheduled_local"] for x in doc["queue"]))

        # Unapproved items must NOT export to webhooks
        wh0 = campaign.export_webhook_payloads(doc)
        self.assertEqual(wh0["ready_count"], 0)
        self.assertEqual(wh0["skipped_count"], 9)

        # Approve 2 items + duplicate 1 -> only 2 unique export
        doc["queue"][0]["approval"] = "approved"
        doc["queue"][1]["approval"] = "approved"
        doc["queue"].append(dict(doc["queue"][0]))
        wh1 = campaign.export_webhook_payloads(doc, dry_run=True)
        self.assertEqual(wh1["ready_count"], 2)
        self.assertTrue(all(p["dry_run"] is True for p in wh1["payloads"]))

        with tempfile.TemporaryDirectory() as td:
            csv_path = os.path.join(td, "q.csv")
            campaign.write_csv(doc["queue"][:2], csv_path)
            self.assertTrue(os.path.isfile(csv_path))


class TestPinterestCsv(unittest.TestCase):
    def test_example_pins_valid_and_anti_spam_spacing(self):
        with open(os.path.join(ASSETS, "pinterest_pins.example.json"), encoding="utf-8") as f:
            pins = json.load(f)
        with open(os.path.join(ASSETS, "pinterest_boards.example.json"), encoding="utf-8") as f:
            boards = json.load(f)
        res = pinterest_csv.build_pinterest_csv(pins, boards, campaign_id="q3_test", min_days_same_url=7)
        self.assertTrue(res["ok"], res["errors"])
        self.assertEqual(res["count"], 2)
        self.assertIn("utm_source=pinterest", res["rows"][0]["Link"])
        self.assertFalse(any("same_url_within_" in w for w in res["warnings"]))

        # Move pin 2 to 2 days after pin 1 -> must warn!
        pins["pins"][1]["publish_date"] = "2026-07-03T20:00:00"
        res_close = pinterest_csv.build_pinterest_csv(pins, boards, min_days_same_url=7)
        self.assertTrue(any("same_url_within_7d" in w for w in res_close["warnings"]))

        # Bad board & >100 char title -> error!
        pins["pins"][0]["board"] = "Unknown Board"
        pins["pins"][0]["title"] = "x" * 105
        res_bad = pinterest_csv.build_pinterest_csv(pins, boards)
        self.assertFalse(res_bad["ok"])
        self.assertEqual(len(res_bad["errors"]), 2)

    def test_timezone_offset_converted_to_utc(self):
        res = pinterest_csv.build_pinterest_csv({"pins": [
            {"id": "p1", "title": "IST Pin", "board": "B", "media_url": "https://cdn.example.com/1.png",
             "link": "https://example.com/1", "publish_date": "2026-07-01T20:00:00+05:30", "keywords": ["k"]},
            {"id": "p2", "title": "UTC Pin", "board": "B", "media_url": "https://cdn.example.com/2.png",
             "link": "https://example.com/2", "publish_date": "2026-07-01T20:00:00Z", "keywords": ["k"]},
        ]})
        self.assertEqual(res["rows"][0]["Publish date"], "2026-07-01T14:30:00")
        self.assertEqual(res["rows"][1]["Publish date"], "2026-07-01T20:00:00")


class TestRender(unittest.TestCase):
    def test_all_templates_svg_and_check_integration(self):
        with open(os.path.join(ASSETS, "brand.example.json"), encoding="utf-8") as f:
            brand = json.load(f)
        specs = [
            {"template": "checklist", "preset": "pinterest-pin", "eyebrow": "Guide", "headline": "Check Quotes", "items": ["Item 1", "Item 2"], "cta": "Save"},
            {"template": "comparison", "preset": "linkedin-square", "headline": "Scope vs Price", "left_title": "Low Bid", "left_items": ["Excludes cleanup"], "right_title": "Full Bid", "right_items": ["Includes cleanup"]},
            {"template": "quote", "preset": "instagram-square", "quote": "Compare scope before price.", "attribution": "Field Guide"},
            {"template": "quote", "preset": "pinterest-pin", "theme": "dark", "quote": "सस्ता कोटेशन अक्सर अधूरा होता है।", "attribution": "फील्ड गाइड", "cta": "सेव करें"},
            {"template": "quote", "preset": "facebook-landscape", "quote": "Long landscape quote test to verify the block never overlaps the footer line or escapes the canvas bounds. " * 3, "attribution": "Tester", "cta": "Learn More"},
            {"template": "carousel-slide", "preset": "instagram-carousel", "slide": "1/5", "headline": "Hidden Costs", "body": "Always list fixtures separately.", "cta": "Swipe"},
            {"template": "carousel-slide", "preset": "facebook-landscape", "headline": "Landscape Slide", "body": "Long landscape body copy test that must stay cleanly inside the safe area above the footer bar. " * 3, "cta": "Read More"},
        ]
        with tempfile.TemporaryDirectory() as td:
            for i, sp in enumerate(specs):
                out_prefix = os.path.join(td, f"card_{i}")
                res = render.render(sp, out_prefix, brand_doc=brand, fmt="svg")
                self.assertTrue(res["ok"])
                ET.parse(res["outputs"]["svg"])
                with open(res["outputs"]["brief"], encoding="utf-8") as f:
                    brief = json.load(f)
                lay = check.inspect_layout(brief)
                self.assertEqual(lay["flags"], [], f"Template {sp['template']} flagged: {lay['flags']}")

    def test_hindi_detection_and_browser_or_pillow_png(self):
        spec = {
            "template": "checklist",
            "preset": "pinterest-pin",
            "eyebrow": "चेकलिस्ट",
            "headline": "घर का बजट",
            "items": ["सही स्कोप लिखें", "मटेरियल ग्रेड जांचें"],
            "cta": "सेव करें",
        }
        with tempfile.TemporaryDirectory() as td:
            res = render.render(spec, os.path.join(td, "hi_pin"), fmt="both", engine="auto")
            self.assertTrue(res["contains_devanagari"])
            self.assertTrue(os.path.isfile(res["outputs"]["svg"]))
            self.assertTrue(os.path.isfile(res["outputs"]["png"]))
            # Browser engine produces crisp Hindi PNG; Pillow warns if raqm absent
            from PIL import features as pil_features
            if res["outputs"]["png_engine"] == "pillow" and not pil_features.check("raqm"):
                self.assertTrue(any("devanagari" in w for w in res["warnings"]))
            rc = run_script("check.py", ["--brief", res["outputs"]["brief"], "--preset", "pinterest-pin", "--pixel-contrast", res["outputs"]["png"]])
            self.assertEqual(rc.returncode, 0, rc.stderr)

    def test_multilingual_scripts_indic_rtl_cjk(self):
        cases = [
            ("indic", "ltr", {"template": "quote", "preset": "instagram-square", "quote": "பட்ஜெட் ஒப்பீடு முக்கியம்", "attribution": "தமிழ்"}),
            ("rtl", "rtl", {"template": "quote", "preset": "instagram-square", "quote": "پہلے مکمل دائرہ کار کا موازنہ کریں", "attribution": "اردو"}),
            ("cjk", "ltr", {"template": "quote", "preset": "instagram-square", "quote": "価格だけでなく範囲を比較しましょう", "attribution": "ガイド"}),
        ]
        with tempfile.TemporaryDirectory() as td:
            for expected_script, expected_dir, sp in cases:
                res = render.render(sp, os.path.join(td, expected_script), fmt="svg")
                self.assertIn(expected_script, res["scripts_detected"])
                self.assertEqual(res["direction"], expected_dir)
                with open(res["outputs"]["svg"], encoding="utf-8") as f:
                    svg_text = f.read()
                ET.fromstring(svg_text)
                if expected_dir == "rtl":
                    self.assertIn('direction="rtl"', svg_text)
                with open(res["outputs"]["brief"], encoding="utf-8") as f:
                    brief = json.load(f)
                self.assertEqual(check.inspect_layout(brief)["flags"], [])


class TestMultilingual(unittest.TestCase):
    def test_locale_registry_and_detection(self):
        locs = loc_mod.load_locales()
        self.assertGreaterEqual(len(locs), 17)
        self.assertEqual(loc_mod.detect_locale("घर का बजट देखें"), "hi")
        self.assertEqual(loc_mod.detect_locale("2 quotes compare karne ka checklist banao"), "hinglish")
        self.assertEqual(loc_mod.detect_locale("پہلے مکمل دائرہ کار دیکھیں"), "ur")
        self.assertEqual(loc_mod.detect_locale("تحقق من هذه النقاط قبل الاعتماد"), "ar")
        self.assertEqual(loc_mod.detect_locale("பட்ஜெட் சரிபார்ப்பு"), "ta")
        self.assertEqual(loc_mod.detect_locale("চেকলিস্ট যাচাই করুন"), "bn")
        self.assertEqual(loc_mod.detect_locale("결정 전 반드시 확인"), "ko")
        self.assertEqual(loc_mod.detect_locale("価格ではなく範囲を比較"), "ja")
        self.assertEqual(loc_mod.detect_locale("Compare scope before price"), "en")

    def test_render_rtl_layout_flip_and_localized_labels(self):
        with tempfile.TemporaryDirectory() as td:
            res = render.render(
                {"template": "checklist", "preset": "instagram-square",
                 "eyebrow": "چیک لسٹ", "headline": "مکمل دائرہ کار", "items": ["پہلا نکتہ", "دوسرا نکتہ"], "cta": "محفوظ کریں"},
                os.path.join(td, "ur_cl"), fmt="svg", locale="ur"
            )
            self.assertEqual(res["locale"], "ur")
            self.assertEqual(res["direction"], "rtl")
            with open(res["outputs"]["svg"], encoding="utf-8") as f:
                svg = f.read()
            self.assertIn('direction="rtl"', svg)
            self.assertIn('text-anchor="start"', svg)
            self.assertNotIn('text-anchor="end"', svg)
            with open(res["outputs"]["brief"], encoding="utf-8") as f:
                brief = json.load(f)
            self.assertEqual(check.inspect_layout(brief)["flags"], [])

            # Comparison template falls back to localized labels ("Opción A/B") for Spanish
            res_es = render.render(
                {"template": "comparison", "preset": "linkedin-square", "headline": "Alcance vs Precio",
                 "left_items": ["Sin limpieza"], "right_items": ["Todo incluido"]},
                os.path.join(td, "es_cmp"), fmt="svg", locale="es"
            )
            with open(res_es["outputs"]["svg"], encoding="utf-8") as f:
                svg_es = f.read()
            self.assertIn("Opción A", svg_es)
            self.assertIn("Opción B", svg_es)

    def test_campaign_defaults_timezone_from_locale(self):
        plan = campaign.build_plan({
            "brand_id": "b", "campaign_id": "c_jp", "language": "ja",
            "start_date": "2026-07-01", "days": 5, "destination_url": "https://example.com/jp",
            "channels": [{"channel": "x", "max_posts": 1, "angles": [{"id": "a1", "hook": "範囲を比較"}]}],
        })
        self.assertEqual(plan["timezone"], "Asia/Tokyo")
        self.assertEqual(plan["language"], "ja")
        self.assertIn("+09:00", plan["queue"][0]["scheduled_local"])

    def test_content_qa_localized_placeholders_and_html_lang(self):
        out = content_qa.audit({
            "language": "hi",
            "assets": [
                {"id": "hi1", "channel": "website", "url": "https://example.com/hi", "html": "<html lang='en'><title>घर</title><meta name='description' content='[यहाँ लिखें]'><h1>बजट</h1><link rel='canonical' href='https://example.com/hi'>"},
                {"id": "de1", "channel": "website", "copy": "Bitte [hier einfügen] vor dem Start"},
            ],
        }, date(2026, 6, 30))
        by_id = {x["id"]: x for x in out}
        self.assertIn("unresolved_copy_placeholder", by_id["hi1"]["blockers"])
        self.assertTrue(any(r.startswith("check_html_lang_mismatch:") for r in by_id["hi1"]["review"]))
        self.assertIn("unresolved_copy_placeholder", by_id["de1"]["blockers"])


class TestRecycle(unittest.TestCase):
    def test_recycle_winners_remediation_and_trends(self):
        with open(os.path.join(ASSETS, "campaign.advanced.example.json"), encoding="utf-8") as f:
            adv = json.load(f)
        g_out = json.loads(json.dumps(growth.run(adv), default=str))
        plan = recycle.build_recycle_plan(g_out, destination_url="https://example.com/estimate")
        winner_channels = {w["channel"] for w in plan["winners"]}
        self.assertIn("instagram", winner_channels)
        self.assertIn("linkedin", winner_channels)
        self.assertEqual(len(plan["queue"]), 6)  # 3 remixes each for 2 winners
        self.assertTrue(all("utm_source=" in item["tracked_url"] for item in plan["queue"]))
        self.assertTrue(any(t["action"] == "run_small_test_asset_with_corroboration" for t in plan["trend_actions"]))

        # Partial data must block declaring false winners
        g_out["sales"]["partial"] = True
        g_out["sales"]["excluded_leads"] = ["l9"]
        plan_p = recycle.build_recycle_plan(g_out)
        self.assertEqual(plan_p["winners"], [])
        self.assertTrue(any(r["type"] == "data_hygiene" for r in plan_p["remediation"]))


class TestProSuiteV2(unittest.TestCase):
    def test_deck_contact_sheet_and_linkedin_pdf(self):
        with open(os.path.join(ASSETS, "deck.example.json"), encoding="utf-8") as f:
            deck = json.load(f)
        with open(os.path.join(ASSETS, "brand.example.json"), encoding="utf-8") as f:
            brand = json.load(f)
        with tempfile.TemporaryDirectory() as td:
            res = render.render_deck(deck, td, brand_doc=brand, fmt="both", engine="pillow", make_sheet=True, make_pdf=True)
            self.assertTrue(res["ok"])
            self.assertEqual(res["slide_count"], 4)
            self.assertTrue(os.path.isfile(res["outputs"]["contact_sheet"]))
            self.assertTrue(os.path.isfile(res["outputs"]["pdf"]))
            with open(res["outputs"]["pdf"], "rb") as pf:
                self.assertTrue(pf.read(5).startswith(b"%PDF-"))

    def test_visual_safe_zone_overlay_generation(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as td:
            img_p = os.path.join(td, "reel.png")
            out_p = os.path.join(td, "reel_overlay.png")
            Image.new("RGB", (1080, 1920), (250, 244, 231)).save(img_p)
            brief_p = os.path.join(td, "brief.json")
            with open(brief_p, "w", encoding="utf-8") as f:
                json.dump({
                    "width": 1080, "height": 1920, "safe": [72, 250, 140, 420],
                    "blocks": [
                        {"id": "ok_box", "box": [100, 300, 700, 180], "fg": "#132B2B", "bg": "#FAF4E7"},
                        {"id": "bad_box", "box": [100, 1600, 700, 180], "fg": "#132B2B", "bg": "#FAF4E7"},
                    ],
                }, f)
            r = run_script("check.py", ["--brief", brief_p, "--preset", "instagram-reel", "--overlay-out", out_p, img_p])
            self.assertEqual(r.returncode, 0, r.stderr)
            d = json.loads(r.stdout)
            self.assertTrue(os.path.isfile(d["overlay_written"]))
            with Image.open(out_p) as im:
                self.assertEqual(im.size, (1080, 1920))

    def test_seo_geo_sitemap_hreflang_orphans_and_cannibalization(self):
        sm = seo_audit.audit_sitemap(os.path.join(ASSETS, "sitemap.example.xml"), as_of="2026-06-30", stale_days=180)
        self.assertEqual(sm["unique_urls"], 4)
        self.assertEqual(len(sm["stale_urls"]), 1)
        self.assertEqual(sm["hreflang_issues"], [])

        with open(os.path.join(ASSETS, "geo_pages.example.json"), encoding="utf-8") as f:
            pages = json.load(f)["pages"]
        gs = seo_audit.audit_pages(pages, sm["urls"])
        self.assertEqual(gs["page_count"], 3)
        self.assertIn("https://example.com/orphan-page", gs["orphan_pages"])
        self.assertTrue(any(c["type"] == "intent" and c["value"] == "home estimate" for c in gs["cannibalization_clusters"]))
        est = next(p for p in gs["pages"] if p["url"] == "https://example.com/estimate")
        self.assertIn("FAQPage", est["schema_types"])
        self.assertGreaterEqual(est["geo_signals"]["tables"], 1)

        # Non-reciprocal hreflang detection
        with tempfile.TemporaryDirectory() as td:
            bad_sm = os.path.join(td, "bad.xml")
            with open(bad_sm, "w", encoding="utf-8") as f:
                f.write("""<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">
                <url><loc>https://example.com/en</loc><xhtml:link rel="alternate" hreflang="en" href="https://example.com/en"/><xhtml:link rel="alternate" hreflang="hi" href="https://example.com/hi"/></url>
                <url><loc>https://example.com/hi</loc><xhtml:link rel="alternate" hreflang="hi" href="https://example.com/hi"/></url>
                </urlset>""")
            res_bad = seo_audit.audit_sitemap(bad_sm, as_of="2026-06-30")
            self.assertTrue(any(i["issue"] == "non_reciprocal_hreflang" for i in res_bad["hreflang_issues"]))

    def test_ledger_isolation_dedup_history_and_alerts(self):
        with tempfile.TemporaryDirectory() as td:
            lp = os.path.join(td, "acme.jsonl")
            run1 = {"brand": "acme", "as_of": "2026-04-30", "assets": [{"id": "home", "blockers": ["check_noindex"]}],
                    "sales": {"period": "2026-04", "currency": "INR", "partial": False, "totals": {"revenue": "30000", "spend": "2000", "roas": "15.00", "cost_per_qualified": "400.00", "wins": 3, "leads": 5}}}
            run2 = {"brand": "acme", "as_of": "2026-05-31", "assets": [{"id": "home", "blockers": ["check_noindex"]}],
                    "sales": {"period": "2026-05", "currency": "INR", "partial": False, "totals": {"revenue": "20000", "spend": "2000", "roas": "10.00", "cost_per_qualified": "500.00", "wins": 2, "leads": 4}}}
            run3 = {"brand": "acme", "as_of": "2026-06-30", "assets": [{"id": "home", "blockers": ["check_noindex"]}],
                    "sales": {"period": "2026-06", "currency": "INR", "partial": False, "totals": {"revenue": "10000", "spend": "2000", "roas": "5.00", "cost_per_qualified": "666.67", "wins": 1, "leads": 3}}}

            r1 = ledger.record_entry(lp, "growth", run1)
            self.assertTrue(r1["recorded"])
            # Exact duplicate must skip
            r1_dup = ledger.record_entry(lp, "growth", run1)
            self.assertTrue(r1_dup["duplicate_skipped"])
            # Cross-brand entry must raise
            with self.assertRaises(ValueError):
                ledger.record_entry(lp, "growth", dict(run2, brand="other_brand"))
            # Synthetic entry rejected unless explicitly allowed
            with self.assertRaises(ValueError):
                ledger.record_entry(lp, "growth", dict(run2, _synthetic=True))

            ledger.record_entry(lp, "growth", run2)
            ledger.record_entry(lp, "growth", run3)
            hist = ledger.build_history(lp)
            self.assertEqual(hist["growth_runs"], 3)
            self.assertIn("two_consecutive_revenue_declines", hist["regressions"])
            self.assertIn("two_consecutive_cpql_increases", hist["regressions"])

            with open(os.path.join(ASSETS, "brand.example.json"), encoding="utf-8") as f:
                kit = json.load(f)
            al = ledger.build_alerts(lp, kit, as_of="2026-12-25", warn_days=14)
            codes = {a["code"] for a in al["alerts"]}
            self.assertIn("lingering_asset_blockers", codes)
            self.assertIn("claim_review_due_soon:claim-001", codes)

    def test_ceo_budget_allocator_and_partial_block(self):
        with open(os.path.join(ASSETS, "campaign.advanced.example.json"), encoding="utf-8") as f:
            adv = json.load(f)
        g_out = json.loads(json.dumps(growth.run(adv), default=str))
        plan = budget.allocate_budget(g_out, "10000")
        self.assertEqual(plan["channels"]["instagram"]["action"], "SCALE")
        self.assertEqual(plan["channels"]["linkedin"]["action"], "SCALE")
        self.assertEqual(plan["channels"]["pinterest"]["action"], "FIX")
        self.assertEqual(plan["channels"]["unknown"]["action"], "HOLD_DATA")
        total_check = Decimal(plan["scale_allocated"]) + Decimal(plan["experiment_reserve"]) + Decimal(plan["unallocated_hold"])
        self.assertEqual(total_check, Decimal("10000.00"))

        # Partial data blocks all scaling
        g_out["sales"]["partial"] = True
        plan_p = budget.allocate_budget(g_out, "10000")
        self.assertTrue(plan_p["partial_data_blocked"])
        self.assertEqual(plan_p["scale_allocated"], "0.00")

    def test_executive_html_report_xss_safe_and_um_doctor(self):
        with open(os.path.join(ASSETS, "campaign.advanced.example.json"), encoding="utf-8") as f:
            adv = json.load(f)
        g_out = json.loads(json.dumps(growth.run(adv), default=str))
        g_out["brand"] = "<script>alert(1)</script>"
        b_out = budget.allocate_budget(g_out, "10000")
        rec_out = recycle.build_recycle_plan(g_out)
        exp_out = experiment.evaluate_ab(3000, 120, 3000, 175)
        html_str = report.build_html(g_out, b_out, rec_out, exp_out, locale="hi")
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html_str)
        self.assertNotIn("<script>alert(1)</script>", html_str)
        self.assertIn("<svg", html_str)

        doc = um.run_doctor()
        self.assertTrue(doc["ok"])
        self.assertGreaterEqual(doc["locales_loaded"], 17)
        self.assertGreaterEqual(doc["presets_loaded"], 10)

    def test_pinterest_intel_keywords_niches_and_seasonal(self):
        kw_res = pinterest_intel.expand_keywords(["home renovation quote"], locale="hinglish", live=False)
        self.assertGreaterEqual(kw_res["keyword_count"], 5)
        self.assertGreaterEqual(len(kw_res["boards"]), 2)
        self.assertTrue(all(len(p["title_draft"]) <= 100 for p in kw_res["pin_ideas"]))

        with open(os.path.join(ASSETS, "niches.example.json"), encoding="utf-8") as f:
            ndoc = json.load(f)
        n_res = pinterest_intel.score_niches(ndoc, as_of="2026-06-30", locale="hinglish")
        self.assertEqual(n_res["niche_count"], 3)
        # Sustained uptrend with low supply must rank above spike_reversed
        self.assertEqual(n_res["niches"][0]["niche"], "home construction budget checklist")
        self.assertEqual(n_res["niches"][0]["signal"], "sustained_uptrend")
        self.assertEqual(n_res["niches"][-1]["signal"], "spike_reversed")
        self.assertEqual(n_res["niches"][-1]["recommendation"], "HOLD_SPIKE_REVERSED")
        # Unknown competition stays unknown (never fabricated)
        balcony = next(x for x in n_res["niches"] if "balcony" in x["niche"])
        self.assertEqual(balcony["competition"], "unknown")

        seas = pinterest_intel.seasonal_radar(7, "IN")
        self.assertEqual(seas["publish_month"], 7)
        self.assertEqual(len(seas["publish_now_niches"]), 3)

    def test_self_learning_memory_explore_exploit_and_isolation(self):
        with open(os.path.join(ASSETS, "niches.example.json"), encoding="utf-8") as f:
            ndoc = json.load(f)
        n_res = pinterest_intel.score_niches(ndoc, as_of="2026-06-30", locale="hinglish")
        with open(os.path.join(ASSETS, "outcomes.example.json"), encoding="utf-8") as f:
            odoc = json.load(f)

        with tempfile.TemporaryDirectory() as td:
            mem = os.path.join(td, "brand_mem.jsonl")
            # 1. Ingest ideas directly from pinterest_intel niches output
            added = learner.add_ideas(mem, "acme", n_res)
            self.assertGreaterEqual(added["added"], 6)
            # Duplicate ingest skips everything
            dup = learner.add_ideas(mem, "acme", n_res)
            self.assertEqual(dup["added"], 0)
            # Brand isolation must reject cross-brand writes
            with self.assertRaises(ValueError):
                learner.add_ideas(mem, "other_brand", n_res)
            # Synthetic outcomes rejected unless allow_synthetic=True
            with self.assertRaises(ValueError):
                learner.record_outcomes(mem, "acme", odoc, allow_synthetic=False)

            # 2. Learn from outcomes
            lrn = learner.record_outcomes(mem, "acme", odoc, allow_synthetic=True)
            self.assertEqual(lrn["outcomes_learned"], 4)
            self.assertEqual(lrn["wins_recorded"], 3)
            self.assertEqual(lrn["losses_recorded"], 1)

            # 3. Verify learned summary ranks checklist > question
            summ = learner.summarize_memory(mem)
            self.assertGreater(summ["by_hook"]["checklist"]["posterior_win_rate"], summ["by_hook"]["question"]["posterior_win_rate"])
            self.assertTrue(len(summ["learned_rules"]) >= 1)

            # 4. Suggest next 70/30 batch & export pinterest_csv-compatible draft JSON
            sug = learner.suggest_next_batch(mem, count=5, channel="pinterest", destination_url="https://example.com/estimate", start_date="2026-07-01")
            self.assertEqual(len(sug["recommendations"]), 5)
            modes = {r["selection_mode"] for r in sug["recommendations"]}
            self.assertIn("exploit_proven_pattern", modes)
            self.assertIn("explore_untested_or_ucb", modes)
            # Generated Pinterest draft batch passes pinterest_csv.py with allow_draft_urls=True
            p_check = pinterest_csv.build_pinterest_csv(sug["pinterest_draft_batch"], allow_draft_urls=True)
            self.assertTrue(p_check["ok"], p_check["errors"])


class TestValidateAndPackage(unittest.TestCase):
    def test_validate_and_zip_package(self):
        rep = validate_skill.validate(ROOT)
        self.assertTrue(rep["ok"], f"Validation errors: {rep['errors']}")
        self.assertEqual(rep["errors"], [])

        with tempfile.TemporaryDirectory() as td:
            pkg = validate_skill.package_skill(ROOT, td, rep["name"])
            self.assertTrue(os.path.isfile(pkg["archive"]))
            with zipfile.ZipFile(pkg["archive"]) as zf:
                names = zf.namelist()
                self.assertIn("universal-master/SKILL.md", names)
                self.assertFalse(any("__pycache__" in n or n.endswith(".pyc") for n in names))
                self.assertFalse(any("/tests/" in n for n in names))


if __name__ == "__main__":
    unittest.main()
