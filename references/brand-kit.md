# Brand Kit schema

Keep one Brand Kit JSON per brand/client in authorized workspace storage — never mix testimonials, logos, approved destinations, claims, or accounts across brands. Use [brand.example.json](../assets/brand.example.json) as a synthetic starter template only.

## Required sections
- **Identity & scope**: `brand_id` (unique slug), `display_name`, `market`, `timezone`, `currency`, `languages`, `permission_scope` (`draft_only`, `approved_schedule`, etc.).
- **Commercial context**: `icp` (role, trigger, primary objection) and `offer` (name, primary CTA, `approved_destinations`). Never publish unverified URLs.
- **Visual tokens**: `identity.palette` (`dominant`, `surface`, `accent`, `muted` as solid `#RRGGBB`), `identity.typography` (Latin fonts, Devanagari font with true glyph shaping, minimum mobile body size), and `identity.logo` (record `missing_source_file` explicitly instead of faking a logo).
- **Voice & guardrails**: `voice.register`, `hinglish_rules` and `banned_claims`.
- **Claims ledger**: each high-impact claim carries `id`, `statement`, `source_url`, `checked_on`, `review_due` and `status` (`verified`, `expired`, `synthetic`). Remove `expired` or `synthetic` claims from publishable copy.
- **Rights & accounts**: `rights_cleared_assets` (file IDs with owner/license scope) and `accounts` (`handle`, `verified`). A handle listed in a kit is never proof of live login or posting authorization.

## Session continuity
1. Load the intended Brand Kit before drafting copy, generating graphics, or auditing CRM data.
2. Cross-check `brand_id`, `market`, `language` and `currency` against the selected campaign JSON and `growth.py --baseline` run.
3. Pass only this brand's approved palette, claims, destinations and voice rules to Graphics Mode or channel playbooks.
4. Keep `_synthetic: true` records strictly separated from live client files.
