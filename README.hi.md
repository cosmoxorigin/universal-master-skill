# Universal Master Skill (हिंदी)

**भाषा:** [English](README.md) | **हिंदी** | [Hinglish](README.hinglish.md)

AI एजेंट्स के लिए मॉड्यूलर क्रॉस-प्लेटफॉर्म मार्केटिंग, ग्राफिक्स, SEO, GEO/AEO (AI सर्च), एनालिटिक्स, Pinterest बल्क CSV, A/B टेस्टिंग और ऑटोमेशन स्किल — **मल्टी-लैंग्वेज सपोर्ट** (हिंदी, हिंग्लिश, अंग्रेज़ी, भारतीय लिपियाँ, RTL उर्दू/अरबी और ग्लोबल भाषाएँ)।

> **नवीनतम पैकेज:** [v1.0.0 Release](https://github.com/cosmoxorigin/universal-master-skill/releases/tag/v1.0.0) से `universal-master.skill` डाउनलोड करें।

---

## समर्थित प्लेटफॉर्म (Supported Platforms)

### मुख्य ऑर्गेनिक और कम्युनिटी चैनल
| प्लेटफॉर्म | मुख्य उपयोग | स्किल क्या बनाता है | टूल / प्रीसेट | मुख्य परिणाम |
|---|---|---|---|---|
| **Pinterest** | एवरग्रीन विज़ुअल सर्च ट्रैफिक | इंटेंट बोर्ड प्लान, फ्रेश Pin आइडिया, टाइटल (≤100), डिस्क्रिप्शन (≤500), **ऑफिशियल 8-कॉलम बल्क CSV**, एंटी-स्पैम स्पेसिंग | `scripts/pinterest_csv.py`, `pinterest-pin` (`1000×1500`) | क्वालिफाइड विज़िट्स व सेव्स |
| **Instagram** | विज़ुअल प्रूफ, सेवेबल गाइड्स, DM लीड्स | कैरोसेल, Reel कवर/हुक, शॉट लिस्ट, कैप्शन, सेफ-ज़ोन QA | `instagram-carousel` (`1080×1350`), `instagram-reel` (`1080×1920`) | क्वालिफाइड इन्क्वायरी |
| **Facebook** | लोकल ट्रस्ट और अपॉइंटमेंट्स | पेज पोस्ट, लोकल ऑफर क्रिएटिव, ग्रुप-सेफ नियम, चैट/फॉर्म हैंडऑफ | `facebook-feed` (`1080×1350`), `facebook-landscape` (`1200×630`) | बुक विज़िट्स / कॉल्स |
| **LinkedIn** | B2B अथॉरिटी और मीटिंग्स | डिसीज़न ब्रीफ, डॉक्यूमेंट कैरोसेल, प्रूफ विज़ुअल्स | `linkedin-square` (`1200×1200`), `linkedin-portrait` (`1080×1350`) | क्वालिफाइड मीटिंग्स |
| **YouTube** | डेमो और सर्च-आधारित ट्यूटोरियल | टाइटल, थंबनेल ब्रीफ, 15s हुक, चैप्टर्स | `youtube-thumbnail` (`1280×720`) | डेमो रिक्वेस्ट्स |
| **X (Twitter)** | संक्षिप्त इनसाइट और थ्रेड्स | स्टैंडअलोन पोस्ट, थ्रेड्स, FAQ रिप्लाई | `scripts/campaign.py` | रिप्लाई व क्लिक्स |
| **Reddit** | कम्युनिटी में समस्या समाधान | नियम-सम्मत सीधे जवाब + एफिलिएशन डिस्क्लोज़र | `references/growth-ops.md` | ट्रस्ट व चर्चा |
| **Quora** | खरीदारों के सटीक सवाल | स्टेप-बाय-स्टेप जवाब और सीमाएँ | `references/growth-ops.md` | रेफ़रल विज़िट्स |
| **Google Business Profile** | लोकल सर्विस सर्च | सर्विस अपडेट्स, NAP/योग्यता चेक, असली फ़ोटो ब्रीफ | `references/playbooks.md` | कॉल्स व एस्टिमेट बुकिंग |
| **Medium** | विस्तृत लेख और केस स्टडी | सोर्स-आधारित उदाहरण और मैच्ड CTA | `references/playbooks.md` | क्वालिफाइड पाठक |
| **TikTok** | तेज़ शॉर्ट-फॉर्म डिस्कवरी | 2s हुक, वर्टिकल स्क्रिप्ट, कैप्शन ब्रीफ | 9:16 वर्किंग प्रीसेट | सेव्स व क्लिक्स |
| **Product Hunt** | प्रोडक्ट लॉन्च व फ़ीडबैक | टैगलाइन, गैलरी प्लान, मेकर फर्स्ट कमेंट | `references/playbooks.md` | लॉन्च फ़ीडबैक व साइनअप |

### सर्च, AI सर्च, पेड ऐड्स और ऑटोमेशन
- **वेबसाइट / टेक्निकल SEO**: `scripts/content_qa.py` + `scripts/growth.py` (HTML चेक, `noindex`, कैनोनिकल, `[TODO]` डिटेक्शन, क्लिक गैप)
- **GEO / AEO (AI सर्च)**: Google AI Overviews, Perplexity, ChatGPT और Claude सर्च के लिए साइटेशन-रेडी स्ट्रक्चर (`references/geo-aeo.md`)
- **Google Keywords**: इंटेंट क्लस्टरिंग और मापे गए बनाम प्रस्तावित कीवर्ड्स का स्पष्ट विभाजन
- **Paid Ads (Google / Meta / TikTok)**: मार्जिन-आधारित `breakeven_roas`, स्टॉप-लॉस और ऐड-टू-पेज मैच
- **Email & Lifecycle**: 4–6 ईमेल सीक्वेंस, सब्जेक्ट/CTA टेस्ट, सप्रेशन/अनसब्सक्राइब चेकलिस्ट
- **Podcast & Video Repurposing**: 1 लंबे वीडियो/एपिसोड से 3–5 शॉर्ट क्लिप्स
- **ऑटोमेशन ब्रिज**: Google Sheets/Notion CSV और Make/n8n/Zapier के लिए अप्रूव्ड-ओनली वेबहुक JSON (`dry_run: true`)

---

## किसके लिए उपयोगी है?

- **फ़ाउंडर्स व सोलो मेकर्स**: एक वेरिफ़ाइड स्टोरी से Product Hunt, LinkedIn, Pinterest, X, YouTube और Email लॉन्च तैयार करें।
- **एजेंसी व फ़्रीलांसर**: हर क्लाइंट के लिए अलग Brand Kit (`assets/brand.example.json`), ज़ीरो डेटा मिक्सिंग और `--baseline` रिपोर्ट्स।
- **लोकल बिज़नेस** (कंस्ट्रक्शन, इंटीरियर, क्लिनिक, कंसल्टेंसी, IT/SaaS): हिंदी, हिंग्लिश, क्षेत्रीय या अंग्रेज़ी भाषा में सटीक क्रिएटिव्स और लोकल लीड ट्रैकिंग।
- **SEO / GEO कंसल्टेंट**: PII-सुरक्षित CSV इम्पोर्ट (`ingest.py`), ब्लॉकर फ़िक्स और AI सर्च ऑप्टिमाइज़ेशन।
- **ग्रोथ मार्केटर्स**: ROAS, क्लोज़ रेट, CPQL, मल्टी-टच असिस्ट्स (बिना डबल-काउंटिंग) और वैज्ञानिक A/B टेस्टिंग (`experiment.py`)।
- **कंटेंट क्रिएटर्स**: विनर पोस्ट को 3 नए क्रॉस-प्लेटफ़ॉर्म रीमिक्स में बदलें (`recycle.py`) और सटीक SVG/PNG ग्राफिक्स बनाएं (`render.py`)।

---

## भाषा और लिपि समर्थन (`references/multilingual.md`)

- **देवनागरी / भारतीय लिपियाँ**: हिंदी, मराठी, बंगाली, तमिल, तेलुगु, गुजराती, गुरुमुखी/पंजाबी, कन्नड़, मलयालम — Unicode `NFC` नॉर्मलाइज़ेशन और प्रॉपर लाइन-हाइट।
- **RTL भाषाएँ**: उर्दू, अरबी, हिब्रू — SVG में ऑटोमैटिक `direction="rtl"` और सही फ़ॉन्ट स्टैक।
- **ग्लोबल भाषाएँ**: अंग्रेज़ी, हिंग्लिश, स्पैनिश, फ़्रेंच, जर्मन, जापानी, कोरियन (CJK फ़ॉन्ट स्टैक)।

---

## त्वरित शुरुआत (Quick Start)

```bash
python3 -B scripts/growth.py assets/campaign.advanced.example.json
python3 -B scripts/campaign.py plan assets/story.example.json --out dist/queue.json --csv-out dist/queue.csv
python3 -B scripts/pinterest_csv.py assets/pinterest_pins.example.json --boards assets/pinterest_boards.example.json --csv-out dist/pinterest_bulk.csv
python3 -B scripts/render.py --spec assets/render.example.json --brand assets/brand.example.json --preset pinterest-pin --out-prefix dist/pin_01 --format both
python3 -B scripts/experiment.py sample-size --baseline 0.04 --mde-rel 0.25 --daily-traffic 200
python3 -B -m unittest discover -s tests -v
```

*(Windows पर यदि `python3` उपलब्ध न हो तो `python` उपयोग करें।)*

---

## सुरक्षा और क्वालिटी नियम
- **कोई फ़र्जी आँकड़े नहीं**: मिसिंग डेटा `null`/`unknown` रहता है और अनवेरिफ़ाइड दावे `[UNVERIFIED]` टैग होते हैं।
- **ब्रांड अलगाव**: हर क्लाइंट का अलग Brand Kit।
- **PII सुरक्षा**: `ingest.py` ईमेल, फ़ोन, नाम और नोट्स अपने-आप हटा देता है।
- **अप्रूवल गेट**: हर नया क्यू आइटम `approval: pending`, `state: draft` से शुरू होता है। कोई पासवर्ड या API की स्टोर नहीं होती।
