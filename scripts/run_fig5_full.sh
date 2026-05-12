#!/bin/bash
# Figure 5 full sweep: 8 phi × 2 distributions × 5 baselines = 80 runs.
# Runs for seeds 7, 42, 123 sequentially.
# Default is to overwrite old JSON because earlier runs may have used non-paper
# fidelity code. Set FORCE_RERUN=0 to resume and skip completed files.

set -u
cd /workspace

RUNS_DIR=/workspace/docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/runs
TIMING_LOG="$RUNS_DIR/fig5_timing.log"
FORCE_RERUN=${FORCE_RERUN:-1}
mkdir -p "$RUNS_DIR"

iso() { date -Iseconds; }

echo "=== Figure 5 full sweep started: $(iso) ===" | tee -a "$TIMING_LOG"

run_seed() {
  local SEED=$1
  local run_count=0
  local total=80

  echo ">>> Fig5 Seed $SEED started: $(iso)" | tee -a "$TIMING_LOG"

  for phi in "0.01" "0.1" "1.0" "10.0" "100.0" "1000.0" "10000.0" "100000.0"; do
    for dist in "Edge-IID" "Edge-NIID"; do
      for mode in "AHFLP" "O&R" "F&O" "F&R" "RAF"; do
        run_count=$((run_count + 1))
        safe_dist=$(echo "$dist" | tr '[:upper:]' '[:lower:]')
        safe_mode=$(echo "$mode" | sed 's/&/and/g' | tr '[:upper:]' '[:lower:]')
        safe_phi=$(echo "$phi" | sed 's/\./_/g')
        base_name="fig5_${safe_dist}_${safe_mode}_phi${safe_phi}"
        out_name="${base_name}.json"
        [ "$SEED" != "7" ] && out_name="${base_name}_s${SEED}.json"

        if [ "$FORCE_RERUN" != "1" ] && [ -f "$RUNS_DIR/$out_name" ]; then
          echo "  [s${SEED} ${run_count}/${total}] SKIP -> $out_name" | tee -a "$TIMING_LOG"
          continue
        fi

        echo "  [s${SEED} ${run_count}/${total}] $(iso) START mode=$mode dist=$dist phi=$phi" | tee -a "$TIMING_LOG"
        start_epoch=$(date +%s)

        phi_args=()
        if [ "$mode" = "AHFLP" ] || [ "$mode" = "O&R" ]; then
          phi_args=(--phi "$phi")
        fi

        set +e
        python -u -m src.experiments.joint_adaptive_hfl_edge_cloud.run_one \
          --preset fig5 --mode "$mode" --distribution "$dist" \
          "${phi_args[@]}" --sample-cap 1200 \
          --seed "$SEED" \
          --output-name "$out_name" \
          > "$RUNS_DIR/${out_name%.json}.log" 2>&1
        rc=$?
        set -e

        elapsed=$(( $(date +%s) - start_epoch ))
        if [ $rc -eq 0 ]; then
          echo "  [s${SEED} ${run_count}/${total}] $(iso) DONE  mode=$mode dist=$dist phi=$phi rc=0 elapsed=${elapsed}s" | tee -a "$TIMING_LOG"
        else
          echo "  [s${SEED} ${run_count}/${total}] $(iso) FAIL  mode=$mode dist=$dist phi=$phi rc=$rc elapsed=${elapsed}s" | tee -a "$TIMING_LOG"
        fi
      done
    done
  done

  echo ">>> Fig5 Seed $SEED finished: $(iso)" | tee -a "$TIMING_LOG"
}

for SEED in 7 42 123; do
  run_seed "$SEED"
done

echo "=== Figure 5 full sweep finished: $(iso) ===" | tee -a "$TIMING_LOG"
