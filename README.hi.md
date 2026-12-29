<p align="center">
  <img src="docs/images/hero-banner.png" alt="Universal Master Skill — हिंदी, हिंग्लिश, उर्दू RTL और 17 भाषाओं के साथ मार्केटिंग, ग्राफिक्स और ऑटोमेशन स्किल" width="100%" />
</p>

<p align="center">
  <strong>भाषा:</strong> <a href="README.md">English</a> | <strong>हिंदी</strong> | <a href="README.hinglish.md">Hinglish</a>
</p>

<p align="center">
  <a href="https://github.com/cosmoxorigin/universal-master-skill/releases/latest"><img src="https://img.shields.io/badge/release-v1.2.0-C85A32?style=flat-square" alt="Release v1.2.0" /></a>
  <img src="https://img.shields.io/badge/locales-17%20built--in-132B2B?style=flat-square" alt="17 Built-in Locales" />
  <img src="https://img.shields.io/badge/scripts-12%20CLI%20tools-132B2B?style=flat-square" alt="12 CLI Tools" />
  <img src="https://img.shields.io/badge/tests-28%20passing-2E7D32?style=flat-square" alt="28 Tests Passing" />
</p>

AI एजेंट्स के लिए मॉड्यूलर क्रॉस-प्लेटफॉर्म मार्केटिंग, ग्राफिक्स, SEO, GEO/AEO (AI सर्च), एनालिटिक्स, Pinterest बल्क CSV, A/B टेस्टिंग और ऑटोमेशन स्किल — **17 बिल्ट-इन भाषाओं/लोकेल्स** के साथ (`en`, `hi`, `hinglish`, `mr`, `bn`, `ta`, `te`, `gu`, `pa`, `ur`, `ar`, `es`, `fr`, `de`, `pt`, `ja`, `ko`)।

> **नवीनतम पैकेज:** [v1.2.0 Release](https://github.com/cosmoxorigin/universal-master-skill/releases/tag/v1.2.0) से `universal-master.skill` डाउनलोड करें।

---

## इस स्किल से बने असली ग्राफिक्स (Live Output Gallery)

नीचे दिए चारों सैंपल सीधे `scripts/render.py` (`--format both --engine browser`) से रेंडर किए गए हैं — एकदम सटीक देवनागरी, उर्दू RTL और स्पैनिश टाइपोग्राफी:

| हिंग्लिश Pinterest Pin (`1000×1500`) | हिंदी देवनागरी Pin (`1000×1500`) | उर्दू RTL डार्क कोट (`1080×1080`) | स्पैनिश तुलना कार्ड (`1200×1200`) |
| :---: | :---: | :---: | :---: |
| <img src="docs/images/sample-pinterest-en.png" alt="Hinglish Pinterest Checklist Pin" width="210" /> | <img src="docs/images/sample-pinterest-hi.png" alt="Hindi Devanagari Checklist Pin" width="210" /> | <img src="docs/images/sample-quote-ur-rtl.png" alt="Urdu RTL Dark Quote Graphic" width="210" /> | <img src="docs/images/sample-comparison-es.png" alt="Spanish LinkedIn Comparison Card" width="210" /> |

---

## समर्थित प्लेटफॉर्म और उपयोग

| प्लेटफॉर्म | मुख्य उपयोग | स्किल क्या बनाता है | टूल / प्रीसेट |
|---|---|---|---|
| **Pinterest** | एवरग्रीन विज़ुअल सर्च ट्रैफिक | इंटेंट बोर्ड, फ्रेश Pin, **8-कॉलम बल्क CSV**, एंटी-स्पैम स्पेसिंग, NFC + `--bom` | `scripts/pinterest_csv.py`, `pinterest-pin` (`1000×1500`) |
| **Instagram** | विज़ुअल प्रूफ, सेवेबल गाइड्स, DM लीड्स | कैरोसेल, Reel कवर/हुक, सेफ-ज़ोन QA | `instagram-carousel`, `instagram-square`, `instagram-reel` |
| **Facebook** | लोकल ट्रस्ट और बुकिंग | पेज पोस्ट, लोकल ऑफर क्रिएटिव, ग्रुप-सेफ नियम | `facebook-feed`, `facebook-landscape` |
| **LinkedIn** | B2B अथॉरिटी और मीटिंग्स | डिसीज़न ब्रीफ, तुलना कार्ड, डॉक्यूमेंट कैरोसेल | `linkedin-square`, `linkedin-portrait` |
| **YouTube** | डेमो और ट्यूटोरियल | टाइटल, थंबनेल ब्रीफ, 15s हुक, चैप्टर्स | `youtube-thumbnail` (`1280×720`) |
| **X, Reddit, Quora, Medium, GBP** | चर्चा, लोकल सर्च व लंबे लेख | नियम-सम्मत उत्तर, डिस्क्लोज़र, सर्विस अपडेट, केस स्टडी | `references/playbooks.md`, `references/growth-ops.md` |
| **TikTok & Product Hunt** | शॉर्ट वीडियो डिस्कवरी व प्रोडक्ट लॉन्च | 2s हुक, टैगलाइन, गैलरी प्लान, मेकर कमेंट | `references/playbooks.md` |
| **Website SEO & GEO/AEO** | Google + AI सर्च (AI Overviews, Perplexity, ChatGPT/Claude) | HTML ऑडिट, `<html lang>` चेक, लोकलाइज़्ड `[TODO]` चेक, स्कीमा व साइटेशन मैट्रिक्स | `scripts/content_qa.py`, `references/geo-aeo.md` |
| **Paid Ads, Email, CRO, Podcast** | स्केलेबल ग्रोथ व फ़नल कन्वर्ज़न | `breakeven_roas`, ईमेल सीक्वेंस, A/B टेस्टिंग, क्लिप प्लान | `scripts/growth.py`, `scripts/experiment.py` |

---

## 17 बिल्ट-इन लोकेल्स (`scripts/locales.py` + `assets/locales.json`)

- **भारतीय लिपियाँ**: हिंदी (`hi`), मराठी (`mr`), बंगाली (`bn`), तमिल (`ta`), तेलुगु (`te`), गुजराती (`gu`), पंजाबी (`pa`)
- **RTL भाषाएँ**: उर्दू (`ur`), अरबी (`ar`) — ऑटो-फ्लिप्ड RTL लेआउट (`direction="rtl"`) और डार्क थीम कॉन्ट्रास्ट
- **ग्लोबल भाषाएँ**: अंग्रेज़ी (`en`), हिंग्लिश (`hinglish`), स्पैनिश (`es`), फ़्रेंच (`fr`), जर्मन (`de`), पुर्तगाली (`pt`), जापानी (`ja`), कोरियन (`ko`)

---

## त्वरित शुरुआत (Quick Start)

```bash
python3 -B scripts/locales.py list
python3 -B scripts/growth.py assets/campaign.advanced.example.json
python3 -B scripts/campaign.py plan assets/story.example.json --out dist/queue.json --csv-out dist/queue.csv
python3 -B scripts/pinterest_csv.py assets/pinterest_pins.example.json --boards assets/pinterest_boards.example.json --bom --csv-out dist/pinterest_bulk.csv
python3 -B scripts/render.py --spec assets/render.example.json --brand assets/brand.example.json --preset pinterest-pin --locale hi --out-prefix dist/pin_01 --format both
python3 -B scripts/experiment.py sample-size --baseline 0.04 --mde-rel 0.25 --daily-traffic 200
python3 -B -m unittest discover -s tests -v
```

*(28/28 यूनिट टेस्ट पास • 12 CLI स्क्रिप्ट्स • कोई पासवर्ड या API की स्टोर नहीं होती • `approval: pending` सेफ़्टी गेट)*
