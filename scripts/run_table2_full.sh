#!/bin/bash
# Table II full sweep: 3 device counts x 5 baselines x 3 seeds = 45 runs.
# Intended to run inside the Docker container with GPU exposed.
# Default is to overwrite old JSON. Set FORCE_RERUN=0 to resume/skip.

set -u
cd /workspace

RUNS_DIR=/workspace/docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/runs
TIMING_LOG="$RUNS_DIR/table2_timing.log"
FORCE_RERUN=${FORCE_RERUN:-1}
mkdir -p "$RUNS_DIR"

iso() { date -Iseconds; }

echo "=== Table II full sweep started: $(iso) ===" | tee -a "$TIMING_LOG"

run_count=0
total=45
for seed in 7 42 123; do
  for devices in 10 50 100; do
    for mode in "AHFLP" "O&R" "F&O" "F&R" "RAF"; do
      run_count=$((run_count + 1))
      safe_mode=$(echo "$mode" | sed 's/&/and/g' | tr '[:upper:]' '[:lower:]')
      out_name="table2_n${devices}_${safe_mode}_s${seed}.json"

      if [ "$FORCE_RERUN" != "1" ] && [ -f "$RUNS_DIR/$out_name" ]; then
        echo "[$run_count/$total] SKIP seed=$seed mode=$mode N=$devices -> $out_name" | tee -a "$TIMING_LOG"
        continue
      fi

      echo "[$run_count/$total] $(iso) START seed=$seed mode=$mode N=$devices" | tee -a "$TIMING_LOG"
      start_epoch=$(date +%s)

      set +e
      python -u -m src.experiments.joint_adaptive_hfl_edge_cloud.run_one \
        --preset table2 --mode "$mode" --distribution "Device-NIID" \
        --devices "$devices" --sample-cap 1200 \
        --seed "$seed" \
        --output-name "$out_name" \
        > "$RUNS_DIR/${out_name%.json}.log" 2>&1
      rc=$?
      set -e

      elapsed=$(( $(date +%s) - start_epoch ))
      if [ $rc -eq 0 ]; then
        echo "[$run_count/$total] $(iso) DONE  seed=$seed mode=$mode N=$devices rc=0 elapsed=${elapsed}s" | tee -a "$TIMING_LOG"
      else
        echo "[$run_count/$total] $(iso) FAIL  seed=$seed mode=$mode N=$devices rc=$rc elapsed=${elapsed}s" | tee -a "$TIMING_LOG"
      fi
    done
  done
done

echo "=== Table II full sweep finished: $(iso) ===" | tee -a "$TIMING_LOG"
