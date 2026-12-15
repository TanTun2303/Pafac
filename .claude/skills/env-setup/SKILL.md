---
name: env-setup
description: pafac stage 3. Create and record the experiment environment. Used by E.
user-invocable: false
---

# Environment setup

**Purpose:** an isolated, recorded environment per run. **When:** first in `MODE=setup`.

## Procedure
1. Read `inputs/env/`: `environment.yml` → conda/mamba; `requirements.txt` → venv + pip; `Dockerfile` → build it only if docker works without sudo; `setup.md` → follow it, but never run sudo. No `env/` → a venv with only what the task needs.
2. Create it inside the run: `03_exp/code/.venv` (or a conda prefix there). If the project `.venv` already has every package, you may use it: log that as a choice.
3. **Write the interpreter's absolute path to `03_exp/code/PYTHON`** (one line). The queue and the test wrapper use it.
4. Hardware: `nvidia-smi --query-gpu=name,memory.total,memory.used --format=csv`. If someone else is using the GPU, do not kill anything: use the memory left, or return `not_launched` with the reason.
5. No GPU and `hardware.allow_cpu_fallback` is true → use the CPU, log it as a choice, and project the time again.
6. Check that the framework sees the device (`torch.cuda.is_available()`), and save `pip freeze` to `03_exp/code/freeze.txt`.
7. Fill `env` in `setup.json`: `python`, `torch`, `cuda`, `gpu`.

## Checklist
- [ ] `PYTHON` file works · [ ] versions recorded · [ ] no sudo, no global installs
