---
name: compute-estimate
description: pafac stage 2. Estimate VRAM and GPU-hours for an idea. Used by I2.
user-invocable: false
---

# Compute estimate

**Purpose:** decide whether an idea fits the hardware and budget. **When:** scoring feasibility, and in the task spec.

## VRAM
- Training ≈ parameters × (4 B weights + 4 B gradients + 8 B Adam) + activations. Mixed precision halves the activations, not the Adam state.
- Activations ≈ batch × Σ(layer output elements) × bytes. For transformers: batch × sequence × hidden × layers × about 10–20 values, × 2 B at fp16.
- Add 1–1.5 GB for CUDA and fragmentation. Keep the total under 90% of `hardware.vram_gb`.
- To fit 12 GB: mixed precision → smaller batch with accumulation → gradient checkpointing (about 30% slower) → LoRA or a frozen backbone → a smaller model. State which, and whether it changes the hypothesis.

## GPU-hours
`hours = runs × steps_per_run × seconds_per_step / 3600`, with `runs = (baseline + method + ablations) × seeds`. Add evaluation, and 20% for failures.
Use a measured throughput when one exists (evidence, or an earlier pilot); otherwise state the assumed throughput and its source.

## Output
`compute: {"vram_gb", "gpu_hours"}` plus the arithmetic in your `.md`, so that others can check it. Compare against `budget.gpu_hours_per_idea` and what is left of the run cap (`state.json`).

## Checklist
- [ ] All configs and seeds counted · [ ] assumptions stated · [ ] over budget is said plainly
