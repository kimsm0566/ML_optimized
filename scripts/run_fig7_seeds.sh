#!/bin/bash
# Run Figure 7 sweep for additional seeds (42 and 123).
# Seed 7 results already exist in runs/fig7_*_t*.json.
# New results go to runs/fig7_*_s<SEED>.json.
# Run both seeds sequentially (~23h total).
# Default is to overwrite old JSON because earlier runs may have used non-paper
# fidelity code. Set FORCE_RERUN=0 to resume and skip completed files.

set -u
cd /workspace

RUNS_DIR=/workspace/docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/runs
TIMING_LOG="$RUNS_DIR/fig7_seeds_timing.log"
FORCE_RERUN=${FORCE_RERUN:-1}
mkdir -p "$RUNS_DIR"

iso() { date -Iseconds; }

echo "=== Figure 7 multi-seed sweep started: $(iso) ===" | tee -a "$TIMING_LOG"

run_seed() {
  local SEED=$1
  local run_count=0
  local total=30

  echo ">>> Seed $SEED started: $(iso)" | tee -a "$TIMING_LOG"

  for tmax in 600 1200 1800; do
    for dist in "Edge-IID" "Edge-NIID"; do
      for mode in "AHFLP" "O&R" "F&O" "F&R" "RAF"; do
        run_count=$((run_count + 1))
        safe_dist=$(echo "$dist" | tr '[:upper:]' '[:lower:]')
        safe_mode=$(echo "$mode" | sed 's/&/and/g' | tr '[:upper:]' '[:lower:]')
        out_name="fig7_${safe_dist}_${safe_mode}_t${tmax}_s${SEED}.json"

        echo "  [s${SEED} ${run_count}/${total}] $(iso) START mode=$mode dist=$dist tmax=${tmax}s" | tee -a "$TIMING_LOG"
        start_epoch=$(date +%s)

        # Optional resume mode.
        if [ "$FORCE_RERUN" != "1" ] && [ -f "$RUNS_DIR/$out_name" ]; then
          echo "  [s${SEED} ${run_count}/${total}] SKIP (already exists) -> $out_name" | tee -a "$TIMING_LOG"
          continue
        fi

        set +e
        python -u -m src.experiments.joint_adaptive_hfl_edge_cloud.run_one \
          --preset fig7 --mode "$mode" --distribution "$dist" \
          --t-max "$tmax" --sample-cap 1200 \
          --seed "$SEED" \
          --output-name "$out_name" \
          > "$RUNS_DIR/${out_name%.json}.log" 2>&1
        rc=$?
        set -e

        elapsed=$(( $(date +%s) - start_epoch ))
        if [ $rc -eq 0 ]; then
          echo "  [s${SEED} ${run_count}/${total}] $(iso) DONE  mode=$mode dist=$dist tmax=${tmax}s rc=0 elapsed=${elapsed}s" | tee -a "$TIMING_LOG"
        else
          echo "  [s${SEED} ${run_count}/${total}] $(iso) FAIL  mode=$mode dist=$dist tmax=${tmax}s rc=$rc elapsed=${elapsed}s" | tee -a "$TIMING_LOG"
        fi
      done
    done
  done

  echo ">>> Seed $SEED finished: $(iso)" | tee -a "$TIMING_LOG"
}

run_seed 42
run_seed 123

echo "=== Figure 7 multi-seed sweep finished: $(iso) ===" | tee -a "$TIMING_LOG"
