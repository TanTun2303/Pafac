# Task v<n>: <idea title> (IDEA-<n>)

## Hypothesis
<one falsifiable sentence>

## Protocol
- **Chosen:** P-<n>, from `<paper key>`. Why it is the strongest: <reported baselines compared within the same dataset/split/metric group>
- **Alternative:** P-<n>: <one line>
- **Dataset and split:**
- **Sealed part:** <what is held out; evaluated once, only after G3>

## Baseline
| Name | Source | Reported value | Public code |
|---|---|---|---|

The comparison uses our own re-run of this baseline (same harness, same seeds). The reported value is shown for transparency.

## Method

## Ablations
<each one isolates a single component of the method; name them ablation_<x>>

## Metrics
- **Primary:** <exact definition, copied from the protocol>
- **Secondary:**

## Seeds and budget

## Success criterion (fixed before any experiment)
<e.g. mean primary metric of the method > baseline re-run on test, and the validation result has the same sign in every seed>

## Reason for this version
<only for version 2 and later>
