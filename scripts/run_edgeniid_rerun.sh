#!/bin/bash
# Re-run ONLY Edge-NIID experiments for Fig7 and Fig5 with new maximally-separated
# class partitioning (edge 0:{0-4} vs edge 1:{5-9} disjoint — fixes paper Δ scale).
#
# Fig7 Edge-NIID: 3 T_max × 5 baselines × 3 seeds = 45 runs
# Fig5 Edge-NIID: 8 phi  × 5 baselines × 3 seeds = 120 runs
# Total: 165 runs. Estimated ~28h.

set -u
cd /workspace

RUNS_DIR=/workspace/docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/runs
TIMING_LOG="$RUNS_DIR/edgeniid_rerun_timing.log"
mkdir -p "$RUNS_DIR"

iso() { date -Iseconds; }

echo "=== Edge-NIID re-run started: $(iso) ===" | tee -a "$TIMING_LOG"

run_one() {
  local PRESET=$1; local MODE=$2; local DIST=$3; local OUT_NAME=$4; shift 4
  local EXTRA="$@"

  if [ -f "$RUNS_DIR/$OUT_NAME" ]; then
    echo "  SKIP -> $OUT_NAME" | tee -a "$TIMING_LOG"
    return
  fi

  local start_epoch=$(date +%s)
  set +e
  python -u -m src.experiments.joint_adaptive_hfl_edge_cloud.run_one \
    --preset "$PRESET" --mode "$MODE" --distribution "$DIST" \
    --sample-cap 1200 $EXTRA \
    --output-name "$OUT_NAME" \
    > "$RUNS_DIR/${OUT_NAME%.json}.log" 2>&1
  local rc=$?
  set -e
  local elapsed=$(( $(date +%s) - start_epoch ))
  if [ $rc -eq 0 ]; then
    echo "  DONE rc=0 elapsed=${elapsed}s -> $OUT_NAME" | tee -a "$TIMING_LOG"
  else
    echo "  FAIL rc=$rc elapsed=${elapsed}s -> $OUT_NAME" | tee -a "$TIMING_LOG"
  fi
}

# ---- Fig7 Edge-NIID ----
echo ">>> Fig7 Edge-NIID: $(iso)" | tee -a "$TIMING_LOG"
for SEED in 7 42 123; do
  for tmax in 600 1200 1800; do
    for MODE in "AHFLP" "O&R" "F&O" "F&R" "RAF"; do
      safe_mode=$(echo "$MODE" | sed 's/&/and/g' | tr '[:upper:]' '[:lower:]')
      base="fig7_edge-niid_${safe_mode}_t${tmax}"
      out_name="${base}.json"
      [ "$SEED" != "7" ] && out_name="${base}_s${SEED}.json"
      echo "[Fig7 NIID s$SEED tmax=$tmax mode=$MODE] $(iso)" | tee -a "$TIMING_LOG"
      run_one "fig7" "$MODE" "Edge-NIID" "$out_name" --t-max "$tmax" --seed "$SEED"
    done
  done
done

# ---- Fig5 Edge-NIID ----
echo ">>> Fig5 Edge-NIID: $(iso)" | tee -a "$TIMING_LOG"
for SEED in 7 42 123; do
  for phi in "0.01" "0.1" "1.0" "10.0" "100.0" "1000.0" "10000.0" "100000.0"; do
    for MODE in "AHFLP" "O&R" "F&O" "F&R" "RAF"; do
      safe_mode=$(echo "$MODE" | sed 's/&/and/g' | tr '[:upper:]' '[:lower:]')
      safe_phi=$(echo "$phi" | sed 's/\./_/g')
      base="fig5_edge-niid_${safe_mode}_phi${safe_phi}"
      out_name="${base}.json"
      [ "$SEED" != "7" ] && out_name="${base}_s${SEED}.json"
      echo "[Fig5 NIID s$SEED phi=$phi mode=$MODE] $(iso)" | tee -a "$TIMING_LOG"
      run_one "fig5" "$MODE" "Edge-NIID" "$out_name" --phi "$phi" --seed "$SEED"
    done
  done
done

echo "=== Edge-NIID re-run finished: $(iso) ===" | tee -a "$TIMING_LOG"
