<p align="center">
  <img src="docs/images/hero-banner.png" alt="Universal Master Skill v2.0 Pro Suite — 17 भाषाओं का सेल्फ-लर्निंग मार्केटिंग OS" width="100%" />
</p>

<p align="center">
  <strong>भाषा:</strong> <a href="README.md">English</a> | <strong>हिंदी</strong> | <a href="README.hinglish.md">Hinglish</a>
</p>

<p align="center">
  <a href="https://github.com/cosmoxorigin/universal-master-skill/actions/workflows/ci.yml"><img src="https://github.com/cosmoxorigin/universal-master-skill/actions/workflows/ci.yml/badge.svg" alt="CI Status" /></a>
  <a href="https://github.com/cosmoxorigin/universal-master-skill/releases/latest"><img src="https://img.shields.io/badge/release-v2.0.0-C85A32?style=flat-square" alt="Release v2.0.0" /></a>
  <img src="https://img.shields.io/badge/locales-17%20built--in-132B2B?style=flat-square" alt="17 Built-in Locales" />
  <img src="https://img.shields.io/badge/scripts-19%20CLI%20tools-132B2B?style=flat-square" alt="19 CLI Tools" />
  <img src="https://img.shields.io/badge/tests-36%20passing-2E7D32?style=flat-square" alt="36 Tests Passing" />
</p>

**Universal Master Skill v2.0 Pro Suite** — AI एजेंट्स के लिए **17 भाषाओं**, **Pinterest कीवर्ड व ट्रेंडिंग निश इंटेलिजेंस**, **सेल्फ-लर्निंग मेमोरी**, **एग्ज़िक्यूटिव HTML डैशबोर्ड**, **कैरोसेल PDF**, **SEO/GEO साइटमैप ऑडिट** और **CEO बजट एलोकेटर** वाला पूर्ण मार्केटिंग सिस्टम।

> **नवीनतम पैकेज:** [v2.0.0 Release](https://github.com/cosmoxorigin/universal-master-skill/releases/tag/v2.0.0) से `universal-master.skill` डाउनलोड करें।

---

## इस स्किल के असली आउटपुट (Live Visuals)

<p align="center">
  <img src="docs/images/sample-dashboard.png" alt="Executive Growth HTML Dashboard" width="94%" />
</p>

| 4-स्लाइड कैरोसेल कॉन्टैक्ट शीट (`um.py deck --pdf`) | विज़ुअल सेफ-ज़ोन QA ओवरले (`um.py check --overlay-out`) |
| :---: | :---: |
| <img src="docs/images/sample-carousel-sheet.png" alt="Carousel Contact Sheet" width="430" /> | <img src="docs/images/sample-overlay-qa.png" alt="Safe-Zone Visual QA Overlay" width="310" /> |

| हिंग्लिश Pin (`1000×1500`) | हिंदी देवनागरी Pin (`1000×1500`) | उर्दू RTL कोट (`1080×1080`) | स्पैनिश तुलना (`1200×1200`) |
| :---: | :---: | :---: | :---: |
| <img src="docs/images/sample-pinterest-en.png" alt="Hinglish Pin" width="200" /> | <img src="docs/images/sample-pinterest-hi.png" alt="Hindi Pin" width="200" /> | <img src="docs/images/sample-quote-ur-rtl.png" alt="Urdu RTL Quote" width="200" /> | <img src="docs/images/sample-comparison-es.png" alt="Spanish Comparison" width="200" /> |

---

## v2.0 Pro की मुख्य क्षमताएँ

1. **Pinterest कीवर्ड रिसर्च व ट्रेंडिंग निश फाइंडर (`um.py pin-intel`)** — `--live` पब्लिक ऑटोकम्प्लीट, 6 बायर-इंटेंट क्लस्टर्स, ऑटो बोर्ड प्लान, **45–90 दिन का सीज़नल लीड-टाइम रडार (`IN` / `GLOBAL`)**, और सस्टेंड अपट्रेंड बनाम `spike_reversed` निश रैंकिंग।
2. **सेल्फ-लर्निंग मेमोरी (`um.py learn`)** — हर ब्रांड की अलग JSONL मेमोरी में आइडियाज़ और असली रिज़ल्ट्स (सेव्स, क्लिक्स, लीड्स, डील्स) से Beta-Binomial + UCB1 सीखता है, विनर प्रमोट करता है, फ़टीग/लूज़र रिटायर करता है और अगला **70% Exploit / 30% Explore** Pin बैच बनाता है।
3. **यूनिफाइड CLI (`um.py`) + एग्ज़िक्यूटिव HTML डैशबोर्ड (`um.py report`)** — एक कमांड से पूरा फ्लो और ऑफ़लाइन प्रिंट-टू-PDF रिपोर्ट (SVG चार्ट्स व हिंदी/हिंग्लिश/अंग्रेज़ी UI)।
4. **कैरोसेल + LinkedIn PDF डेक और सेफ-ज़ोन ओवरले QA** — `render.py --deck --pdf` और `check.py --overlay-out`।
5. **डीप SEO / GEO और साइटमैप ऑडिटर (`um.py seo`)** — `sitemap.xml`, `hreflang` रेसिप्रोसिटी, JSON-LD स्कीमा, AI-सर्च सिग्नल, ऑर्फ़न पेजेज़ और कैनिबलाइज़ेशन क्लस्टर्स।
6. **रन लेजर (`um.py ledger`) और CEO बजट एलोकेटर (`um.py budget`)** — मल्टी-रन हिस्ट्री, क्लेम एक्सपायरी अलर्ट और Stop/Fix/Scale बजट विभाजन।

---

## त्वरित शुरुआत (Quick Start)

```bash
python3 -B scripts/um.py doctor
python3 -B scripts/um.py pin-intel keywords --seed "home construction" --locale hi --live
python3 -B scripts/um.py pin-intel seasonal --month 7 --market IN
python3 -B scripts/um.py pin-intel niches assets/niches.example.json --as-of 2026-06-30 --locale hi --out dist/niches.json
python3 -B scripts/um.py learn add-ideas --memory dist/demo.jsonl --brand demo --input dist/niches.json
python3 -B scripts/um.py learn learn --memory dist/demo.jsonl --brand demo --outcomes assets/outcomes.example.json --allow-synthetic
python3 -B scripts/um.py learn suggest --memory dist/demo.jsonl --count 5 --pins-out dist/next_pins.json
python3 -B scripts/um.py audit assets/campaign.advanced.example.json > dist/growth.json
python3 -B scripts/um.py budget dist/growth.json --total-budget 10000 --out dist/budget.json
python3 -B scripts/um.py report --growth dist/growth.json --budget dist/budget.json --locale hi --out dist/report.html
python3 -B -m unittest discover -s tests -v
```
