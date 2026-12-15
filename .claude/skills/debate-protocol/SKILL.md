---
name: debate-protocol
description: pafac stage 2. Rules, files and JSON for the idea debate. Used by I1, I2, I3.
user-invocable: false
---

# Debate protocol

**Purpose:** three agents improve and rank ideas in rounds. **When:** steps 2I and 2R.

## Each turn
1. Read `ideas_state.json`, `debate_log.md` (the newest round first), the literature review, and the protocols.
2. Write **two files**, only your own: `02_ideas/debate/round_XX_<agent>.md` (the argument, for people) and `round_XX_<agent>.json` (schema `debate_turn`):
```json
{"agent": "I1", "round": 1, "new_ideas": [], "merges": [{"from": ["IDEA-301"], "into": "IDEA-101"}], "withdrawals": [],
 "scores": [{"idea_id": "IDEA-101", "feasibility": 7, "novelty": 6, "significance": 5, "rationale": "..."}],
 "attacks": [{"idea_id": "IDEA-201", "point": "..."}]}
```

## Rules (a script checks them and rejects the turn)
- **Ids:** I1 uses IDEA-101, 102, …; I2 uses IDEA-201, …; I3 uses IDEA-301, …. Never reuse an id.
- **Round 0 (`propose`):** new ideas only, each scored by its author. You cannot see the others' ideas yet.
- **Round 1 and later (`debate`):**
  - Score **every active idea** (skip those you merge away or withdraw in this turn, and those first proposed in this same round).
  - Attack at least one idea that is **not yours**. **I2 must attack every idea in the current top-k** on feasibility or prior art.
  - Answer attacks on your own ideas in the `.md`: fix, concede or rebut, with evidence.
- **Merges:** merge when two ideas test the same hypothesis or one completes the other. The target must be active. To change an idea's content, propose a new idea with `parents` set and merge the old ones into it. Credit the parents in the text.
- **Withdraw** only your own ideas.
- Score what you believe after reading the arguments. Do not raise your own ideas or trade scores. A score that moves by 2 or more needs its reason in `rationale`.
- An attack names the failure: a paper that already did it, a budget overrun, a confound, a result that could not falsify the hypothesis. "Seems weak" is not an attack.

## Stop
A script decides: the time cap, the top-k unchanged for `stable_rounds` rounds, or `max_rounds`.

## Checklist
- [ ] Both files written · [ ] `validate.py debate_turn` is OK (if you have Bash) · [ ] no one else's file touched
