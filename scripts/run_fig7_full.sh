#!/bin/bash
# Full Figure 7 sweep: 3 T_max × 2 distributions × 5 baselines = 30 runs.
# Sequentially executed inside one container; per-run JSON written under runs/.
# Continues on individual run failure (logged in fig7_timing.log).
# Default is to overwrite old JSON because earlier runs may have used non-paper
# fidelity code. Set FORCE_RERUN=0 to resume and skip completed files.

set -u
cd /workspace

RUNS_DIR=/workspace/docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/runs
TIMING_LOG="$RUNS_DIR/fig7_timing.log"
FORCE_RERUN=${FORCE_RERUN:-1}
mkdir -p "$RUNS_DIR"

iso() { date -Iseconds; }

echo "=== Figure 7 full sweep started: $(iso) ===" | tee -a "$TIMING_LOG"

run_count=0
total=30
for tmax in 600 1200 1800; do
  for dist in "Edge-IID" "Edge-NIID"; do
    for mode in "AHFLP" "O&R" "F&O" "F&R" "RAF"; do
      run_count=$((run_count + 1))
      safe_dist=$(echo "$dist" | tr '[:upper:]' '[:lower:]')
      safe_mode=$(echo "$mode" | sed 's/&/and/g' | tr '[:upper:]' '[:lower:]')
      out_name="fig7_${safe_dist}_${safe_mode}_t${tmax}.json"
      log_name="fig7_${safe_dist}_${safe_mode}_t${tmax}.log"

      echo "[$run_count/$total] $(iso) START mode=$mode dist=$dist tmax=${tmax}s" | tee -a "$TIMING_LOG"
      start_epoch=$(date +%s)

      if [ "$FORCE_RERUN" != "1" ] && [ -f "$RUNS_DIR/$out_name" ]; then
        echo "[$run_count/$total] SKIP existing -> $out_name" | tee -a "$TIMING_LOG"
        continue
      fi

      set +e
      python -u -m src.experiments.joint_adaptive_hfl_edge_cloud.run_one \
        --preset fig7 --mode "$mode" --distribution "$dist" \
        --t-max "$tmax" --sample-cap 1200 \
        --output-name "$out_name" \
        > "$RUNS_DIR/$log_name" 2>&1
      rc=$?
      set -e

      end_epoch=$(date +%s)
      elapsed=$((end_epoch - start_epoch))

      if [ $rc -eq 0 ]; then
        echo "[$run_count/$total] $(iso) DONE  mode=$mode dist=$dist tmax=${tmax}s rc=0 elapsed=${elapsed}s -> $out_name" | tee -a "$TIMING_LOG"
      else
        echo "[$run_count/$total] $(iso) FAIL  mode=$mode dist=$dist tmax=${tmax}s rc=$rc elapsed=${elapsed}s log=$log_name" | tee -a "$TIMING_LOG"
      fi
    done
  done
done

echo "=== Figure 7 full sweep finished: $(iso) ===" | tee -a "$TIMING_LOG"
