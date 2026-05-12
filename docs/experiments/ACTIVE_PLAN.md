# Active Plan

## Current Objective

Reproduce `Figure 5` and `Figure 7` for `2025_su_joint-adaptive-aggregation-hfl-edge-cloud` through a runnable HFL implementation path, then always compare generated Fig.5/Fig.7 outputs directly against the paper figures.

## Current Phase

- Phase 0: original harness snapshot
  - done: create short root `AGENTS.md`
  - done: create initial behavior and harness summary docs
  - done: create experiment and evaluation templates
- Phase 1: general research-assistant adaptation
  - done: reframe mission around survey, paper reading, and implementation
  - done: add operating-model guidance from harness engineering and agent research
  - done: add `docs/surveys/` and `docs/papers/` entry points
- Phase 2: first live usage
  - done: create the first dated survey artifact
  - done: create the first paper note
  - done: open the first implementation folder for a target paper
- Phase 3: first paper implementation kickoff
  - done: select target paper `2025_su_joint-adaptive-aggregation-hfl-edge-cloud`
  - done: draft first implementation `PLAN.md`
  - done: draft first implementation `SPEC.md`
  - done: align final target with `Figure 3`, `Figure 5`, `Figure 7`, `Table II`
  - done: extract `Section VI`, `Table I`, `Figure 3`, `Figure 5`, `Figure 7`, and `Table II` from the local PDF
  - done: scaffold `src/` and Docker execution path
  - done: run the first GPU-backed smoke implementation
- Phase 4: paper-faithful rebuild (2026-05-05)
  - done: identify fabricated `controller_loss_bias` / `controller_local_epoch_adjustment`
    in the prior `core.py` and the broken `AHFLPController` dataclass
  - done: ingest `docs/papers/appendix.pdf` and resolve Eq.17 polynomial coefficient
    via Appendix B Eq.52
  - done: rewrite `src/hfl/convergence.py` (Eq.17/18/20/21)
  - done: rewrite `src/hfl/estimation.py` (Eq.32-41, no smoothing)
  - done: add `src/resources/model.py` (Eq.5-10, 22, 23)
  - done: rewrite `src/resources/allocation.py` (P1-RA Eq.24-31, Clarabel solver)
  - done: rewrite `src/controllers/adaptive.py` (Algorithm 1 + Appendix E Eq.42-45)
  - done: add `src/controllers/raf.py` (Appendix F)
  - done: rewrite `src/hfl/engine.py` (Algorithm 1 driver, uniform modes)
  - done: add `src/hfl/engine_raf.py` (RAF weak-sync driver)
  - done: rewrite `src/experiments/joint_adaptive_hfl_edge_cloud/core.py`
    (no bias, single `run_experiment()` entry, mode dispatch for all 5 baselines)
  - done: delete `controllers/base.py`, `controllers/fixed.py`, `resources/accounting.py`,
    `hfl/entities.py` (dead/wrong code)
  - done: switch Dockerfile base to `pytorch:2.4.1-cuda11.8` for host CUDA 11.8 driver
  - done: pin GPU usage to physical GPU 1 only
  - done: smoke run all 5 modes (AHFLP / O&R / F&O / F&R / RAF) on Docker + GPU 1
- Phase 5: Figure 7 full reproduction (2026-05-05 → 2026-05-06)
  - done: identify sequential-engine bottleneck (~41 hours estimated for 30 runs)
  - done: implement `src/hfl/engine_parallel.py` — `torch.func.vmap + grad +
    functional_call` based device-parallel engine (~7× speedup, paper math identical)
  - done: dispatch in `core.py` (parallel for AHFLP/O&R/F&O/F&R; sequential
    for RAF and CIFAR/Dropout)
  - done: `joint-adaptive-hfl-keepalive` container to hold the image reference
    against kubelet image GC
  - done: `scripts/run_fig7_full.sh` 30-run launcher + `scripts/plot_fig7_from_runs.py`
  - done: 30/30 runs on GPU 1 in 11h 26min
  - historical observation before 2026-05-11 fidelity review: "T_max ↑ → all schemes improve"
    and "AHFLP adaptive l2 drops Edge-IID 8-9 → Edge-NIID 4-6".
    The matched-claim status is superseded by Phase 7.
  - output: `exports/fig7.png`, `exports/fig7_summary.csv`,
    `runs/fig7_<dist>_<mode>_t<Tmax>.json` (30 files)

## Immediate Next Actions

- Phase 6: Figure 5 / Figure 7 capped-run outputs (2026-05-08 → 2026-05-09, superseded)
  - 240 runs (80 × 3 seeds), ~48h on GPU 1.
  - F&O epoch cap was applied in this phase; this is now treated as non-paper-faithful.
  - Fig7 F&O re-run (18 runs × 3 seeds) with same cap.
  - Output plots: `exports/fig5.png`, `exports/fig7.png`, CSVs.
  - These outputs are stale for matched-claim use after the 2026-05-11 fidelity review.
  - Historical observation: at optimal φ, AHFLP ≈ F&O accuracy under the capped run.
    Edge-NIID F&O loss still below AHFLP (structural asymmetry, not a code bug).
- Phase 7: Fig5/Fig7 paper-fidelity cleanup (2026-05-11)
  - in progress: current `exports/fig5.*` and `exports/fig7.*` are stale for matched-claim use.
  - fixed: removed F&O actual-training epoch cap; F&O now trains with paper `l1=10`.
  - fixed: parallel engine keeps all `1200` samples/device instead of truncating to `1184`.
  - fixed: Figure 5 launcher/export applies φ sweep to AHFLP and O&R; F&O/F&R/RAF remain flat baselines.
  - current scope: Figure 5 and Figure 7 only; Table II and Figure 3 are out of execution scope unless explicitly reopened.
  - next: rerun Figure 7 and Figure 5 from scratch on Docker + physical GPU 1, regenerate plots/CSVs, then directly compare against paper Fig.5/Fig.7.

### 다음 우선순위

- Rerun Figure 7 and Figure 5 under Phase 7 fixed code.
- Regenerate `exports/fig5.png`, `exports/fig5_summary.csv`, `exports/fig7.png`, and `exports/fig7_summary.csv`.
- Compare paper Fig.5/Fig.7 against generated Fig.5/Fig.7 in the same implementation cycle before claiming success.
- archive/overwrite legacy biased or non-faithful exports.

## Update Rule

Update this file when the top priority or next concrete actions change.
