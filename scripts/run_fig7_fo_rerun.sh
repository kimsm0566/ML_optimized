#!/bin/bash
# Re-run ONLY F&O for Figure 7 (3 seeds) after fidelity fixes.
# This helper is useful when only F&O results need refreshing.
# After completing, chains into run_fig5_full.sh.

set -u
cd /workspace

RUNS_DIR=/workspace/docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/runs
TIMING_LOG="$RUNS_DIR/fig7_fo_rerun_timing.log"
mkdir -p "$RUNS_DIR"

iso() { date -Iseconds; }

FORCE_RERUN=${FORCE_RERUN:-1}

echo "=== Fig7 F&O re-run started: $(iso) ===" | tee -a "$TIMING_LOG"

for SEED in 7 42 123; do
  run_count=0
  echo ">>> F&O Seed $SEED: $(iso)" | tee -a "$TIMING_LOG"
  for tmax in 600 1200 1800; do
    for dist in "Edge-IID" "Edge-NIID"; do
      run_count=$((run_count + 1))
      safe_dist=$(echo "$dist" | tr '[:upper:]' '[:lower:]')
      base="fig7_${safe_dist}_fando_t${tmax}"
      out_name="${base}.json"
      [ "$SEED" != "7" ] && out_name="${base}_s${SEED}.json"

      if [ "$FORCE_RERUN" != "1" ] && [ -f "$RUNS_DIR/$out_name" ]; then
        echo "  [s${SEED} ${run_count}/6] SKIP -> $out_name" | tee -a "$TIMING_LOG"
        continue
      fi

      echo "  [s${SEED} ${run_count}/6] $(iso) START F&O dist=$dist tmax=${tmax}s" | tee -a "$TIMING_LOG"
      start_epoch=$(date +%s)

      set +e
      python -u -m src.experiments.joint_adaptive_hfl_edge_cloud.run_one \
        --preset fig7 --mode "F&O" --distribution "$dist" \
        --t-max "$tmax" --sample-cap 1200 \
        --seed "$SEED" \
        --output-name "$out_name" \
        > "$RUNS_DIR/${out_name%.json}.log" 2>&1
      rc=$?
      set -e

      elapsed=$(( $(date +%s) - start_epoch ))
      if [ $rc -eq 0 ]; then
        echo "  [s${SEED} ${run_count}/6] $(iso) DONE  F&O dist=$dist tmax=${tmax}s rc=0 elapsed=${elapsed}s" | tee -a "$TIMING_LOG"
      else
        echo "  [s${SEED} ${run_count}/6] $(iso) FAIL  F&O dist=$dist tmax=${tmax}s rc=$rc elapsed=${elapsed}s" | tee -a "$TIMING_LOG"
      fi
    done
  done
  echo ">>> F&O Seed $SEED done: $(iso)" | tee -a "$TIMING_LOG"
done

echo "=== Fig7 F&O re-run done. Chaining into Fig5 sweep. ===" | tee -a "$TIMING_LOG"
bash /workspace/scripts/run_fig5_full.sh
