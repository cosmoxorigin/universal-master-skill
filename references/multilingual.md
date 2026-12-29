# Multilingual & localization guide

Match the user's language and market natively — localize idioms, currency, dates, units, search intent and visual direction rather than doing word-for-word translation. Keep one separate Brand Kit and campaign slice per `(brand, market, language)` so data never mixes across locales.

## Supported script classes & rendering behavior
`scripts/render.py` automatically normalizes text to Unicode **NFC**, detects script family, sets `lang` / `direction` / font stacks, and routes complex scripts to headless browser rasterization when Pillow lacks `raqm`/HarfBuzz:

| Script family | Examples | Direction | Font stack priority | Line-height multiplier |
|---|---|---|---|---|
| **Latin / Code-switched** | English, Hinglish, Spanish, French, German, Portuguese | `ltr` | `Noto Sans, Inter, Segoe UI, sans-serif` | `1.22` |
| **Indic** | Hindi/Marathi (Devanagari), Bengali, Gurmukhi (Punjabi), Gujarati, Tamil, Telugu, Kannada, Malayalam | `ltr` | `Noto Sans <Script>, Nirmala UI, sans-serif` | `1.38` |
| **RTL** | Urdu, Arabic, Persian, Hebrew | `rtl` | `Noto Naskh Arabic, Noto Sans Arabic, Segoe UI, sans-serif` | `1.38` |
| **CJK** | Japanese, Chinese, Korean | `ltr` | `Noto Sans CJK SC/JP/KR, Yu Gothic, Malgun Gothic, sans-serif` | `1.34` |

## Localization checklist
1. **Separate datasets by language**: Always split `growth.py` runs, `ingest.py` exports and `campaign.py` queues by `language` and `market` (`--baseline` enforces exact match).
2. **Code-switching & brand names**: Keep brand names, product SKUs and technical terms intact unless the brand explicitly has a localized name. For Hinglish, keep intentional Roman-script phrasing natural and consistent.
3. **Diacritics & shaping**: Preserve Devanagari matras, conjuncts and nukta; Bengali/Tamil vowel signs; Arabic/Urdu diacritics; European accents. Always inspect the rendered preview visually.
4. **Multilingual SEO & GEO**:
   - Research real local-language buyer queries instead of translating English keywords verbatim.
   - Add accurate `lang` attributes on HTML and `hreflang` alternates (plus self-referencing canonicals) when serving the same page in multiple languages.
   - Never mix two languages in one URL unless intentionally targeting code-switched queries (e.g., Hinglish).
5. **Local formats**: Match currency symbols, decimal/thousand separators, date format, phone format, timezone (e.g., `Asia/Kolkata`, `UTC`, `America/New_York`) and measurement units (`sq ft` vs `sq m`).
6. **ASCII-safe tracking IDs**: Keep `brand_id`, `campaign_id`, `asset_id`, `utm_*` and `idempotency_key` in lowercase ASCII slugs; keep `hook`, `title`, `description`, `copy` and `cta` in the target language.
