# Campaign control

## Records
Keep user-authorized records in a connected workspace or CRM when available. Otherwise provide a reusable record and label it session-only. Never embed customer records or credentials in the skill.

Brand record: brand_id, owner, verified accounts by channel, market, timezone, language, offer, ICP, style, rights-cleared assets, dated claims with sources, approved destinations, CRM, currency, permission scope, last review.
Queue: brand_id, campaign_id, channel, account, asset_id, version, source, copy, destination, tracked_url, local_time_with_zone, owner, approval, state, external_id, evidence, last_error.
Sales: opaque_lead_id, brand_id, campaign_id, channel, asset_id, first_touch, last_touch, qualified, appointment, deal_id, won, net_revenue, currency, date.

## Execution
1. Validate account, claim evidence, rights, destination, mobile CTA, tracking, local time and authorized scope. Respect platform rules and consent. Avoid bulk unsolicited outreach. Require explicit authorization to send messages or commit spend. For ads check approved cap, dates, objective and pause conditions.
2. Use a unique key combining brand, campaign, account, channel, asset and version. Check queue and live state before submitting. Move from draft through approval when applicable to scheduled or published only on observed confirmation. Keep blocked, failed and uncertain states separate. On timeouts reconcile external IDs before retry. Preserve successful items when another channel fails.
3. For requested recurring runs configure supported scheduling only within defined cadence, timezone and scope. Verify next run, logging, failure alert and pause method. If unavailable, return the prepared queue and explicit missing connection. Never claim continuous operation from a workflow draft.
4. For consented enquiries route to a named owner using business qualification criteria. Mark unknown qualification separately. Prepare response and follow-up tasks. Verify CRM writeback. Track WhatsApp taps separately from confirmed conversations.

## Measurement
Use consistent UTM source per platform, medium by paid or organic, campaign by initiative and content by asset version. Preserve existing query and fragment. Keep personal data out of links. For untracked channels mark source unknown or self-reported. Verify a test conversion when authorized.
Deduplicate by brand and lead ID, then by deal ID for revenue. Use one declared attribution model and conversion window across channels. If a Pinterest visit precedes a LinkedIn close, credit revenue once under the chosen model and show assists separately. Separate currencies, time periods, paid costs and labor. Reconcile CRM totals before scaling.
Report channel, spend, sessions, qualified leads, bookings, unique wins, revenue and limitations. Cost per qualified lead = relevant cost / qualified leads. Close rate = won opportunities / eligible opportunities. ROAS = ad-attributed revenue / ad spend. Give N/A for missing inputs or zero denominator.
Test one major variable at a time. Define maturity window, minimum sample and viable cost using the business's margin and close rate. With insufficient data propose the next test. Diagnose reach, landing friction, qualification and follow-up separately. Record one change, owner and review date per bottleneck.
