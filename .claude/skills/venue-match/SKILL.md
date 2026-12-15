---
name: venue-match
description: pafac stage 4. Suggest journals and conferences, advisory only. Used by R1.
user-invocable: false
---

# Venue match

**Purpose:** `venue_suggestions[]` in `meta.json`. **When:** the last part of each R1 review.

## Procedure
1. Start from "Venues & scope" in `domain_pack.md` and the venues in `papers.jsonl` (with their tiers). These have evidence.
2. For each candidate ask: does it publish this topic, this type of contribution (method, empirical study, negative result), and at this scale of experiments?
3. Suggest 3–5, at least one journal and one conference where the field has both, spread over tiers. Fields: `venue`, `type`, `tier` (as in `papers.jsonl`, or null), `fit_reason` (with paper keys or E ids).

## Rules
- **Advisory only.** No acceptance probability, and no "likely to be accepted".
- A venue you know but have no evidence for is allowed if `fit_reason` says "no evidence in the review; check the scope".
- Do not state deadlines, fees or impact factors.

## Checklist
- [ ] Each reason is about scope, with evidence · [ ] no predictions
