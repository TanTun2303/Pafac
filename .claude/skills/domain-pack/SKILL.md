---
name: domain-pack
description: pafac stage 1. Build domain_pack.md, the field conventions every later agent reads. Used by L2.
user-invocable: false
---

# Domain pack

**Purpose:** `01_lit/domain_pack.md`: the conventions of the field, from the literature. **When:** step 1A, after the protocols.

## Sections (use these headings; every line cites E ids)
1. **Standard datasets & splits**
2. **Metrics & definitions**
3. **Typical baselines**
4. **Reporting norms:** number of seeds, statistics, error bars
5. **Threat models & ethics:** e.g. responsible disclosure for security work, consent and licenses for data
6. **Terminology:** the preferred term, and terms to avoid
7. **Venues & scope:** where these papers appear, and what those venues publish

## Rules
- Keep it under about 2 pages: every agent reads it on every call.
- If the evidence shows no convention for a section, write "no evidence found", not general knowledge.
- Where `requirements.md` conflicts with a convention, note it: the user's requirement wins.

## Checklist
- [ ] 7 sections · [ ] each line cites an E id or says that none was found
