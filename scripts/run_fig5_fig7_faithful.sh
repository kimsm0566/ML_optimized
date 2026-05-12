#!/bin/bash
# Regenerate paper-fidelity Figure 7 and Figure 5 outputs from scratch.
#
# Intended to run inside the Docker container with physical GPU 1 exposed:
#   docker run --rm --gpus '"device=1"' -v "$PWD:/workspace" -w /workspace ...
#
# By default this overwrites old run JSON files because previous outputs may
# have used non-paper-faithful settings. Set FORCE_RERUN=0 to resume/skip.

set -u
cd /workspace

RUNS_DIR=/workspace/docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/runs
LOG="$RUNS_DIR/fig5_fig7_faithful_orchestrator.log"
mkdir -p "$RUNS_DIR"

iso() { date -Iseconds; }

{
  echo "=== Fig5/Fig7 faithful regeneration started: $(iso) ==="
  echo "FORCE_RERUN=${FORCE_RERUN:-1}"
  echo "Python: $(python --version 2>&1)"
  echo "GPU view:"
  nvidia-smi --query-gpu=index,name,memory.used,memory.total --format=csv,noheader || true

  echo "=== Step 1/5: Figure 7 seed=7 sweep ==="
  FORCE_RERUN=${FORCE_RERUN:-1} bash scripts/run_fig7_full.sh

  echo "=== Step 2/5: Figure 7 seeds 42 and 123 sweep ==="
  FORCE_RERUN=${FORCE_RERUN:-1} bash scripts/run_fig7_seeds.sh

  echo "=== Step 3/5: Figure 5 seeds 7, 42, 123 sweep ==="
  FORCE_RERUN=${FORCE_RERUN:-1} bash scripts/run_fig5_full.sh

  echo "=== Step 4/5: Regenerate Figure 7 plot/CSV ==="
  python scripts/plot_fig7_from_runs.py

  echo "=== Step 5/5: Regenerate Figure 5 plot/CSV ==="
  python scripts/plot_fig5_from_runs.py

  echo "=== Fig5/Fig7 faithful regeneration finished: $(iso) ==="
} 2>&1 | tee -a "$LOG"
