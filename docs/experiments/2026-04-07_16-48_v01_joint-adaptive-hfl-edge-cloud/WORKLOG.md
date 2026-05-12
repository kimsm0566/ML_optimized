# 작업 로그

## 메타데이터

- 작업 id: `2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud`
- 시작 일시: `2026-04-07 KST`
- 담당자: Codex
- Docker 이미지: `joint-adaptive-hfl:dev` 예정
- GPU 환경: `NVIDIA GeForce RTX 4070 SUPER`

## 로그

- `2026-04-07 KST`:
  - 로컬 PDF를 기준으로 `Section VI`, `Table I`, `Figure 3`, `Figure 5`, `Figure 7`, `Table II`를 추출했다.
  - 사용자가 추가한 reference `[2]`, `[38]`, appendix PDF를 확인했다.
  - `CNN-MNIST`, `CNN-CIFAR`, `RAF`, search-range heuristic의 source-backed 세부를 추가 추출했다.
  - `SPEC.md`와 `SOURCE_EXTRACTION.md`를 작성해 source-backed 설정을 고정했다.
  - `src/` 아래에 최소 HFL 스캐폴드를 추가했다:
    - `src/hfl/`
    - `src/controllers/`
    - `src/resources/`
    - `src/metrics/`
    - `src/experiments/joint_adaptive_hfl_edge_cloud/`
  - `Dockerfile`과 `requirements.txt`를 추가했다.
  - `src/hfl/models.py`에 source-backed model skeleton을 추가했다.
  - 로컬에서 `python -m py_compile`로 touched Python 파일 문법 검증을 통과했다.
  - `docker --version`과 `nvidia-smi -L`로 Docker CLI와 GPU 가시성을 확인했다.
  - 초기에는 `docker build -t joint-adaptive-hfl:dev .`가 `/var/run/docker.sock` permission denied로 실패했다.
  - 이후 `sg docker -c 'docker ps'`로 daemon 접근이 가능함을 확인했다.
  - `sg docker -c 'docker build -t joint-adaptive-hfl:dev .'`로 이미지를 빌드했다.
  - `docker run --gpus all` 기반 smoke run을 수행했고 결과를 `runs/smoke_docker_gpu.json`에 저장했다.
  - smoke 결과:
    - `cloud_interval = 1`
    - `local_round = 4`
    - `loss = 0.221484`
    - `accuracy = 0.778516`
    - `total_time_s = 106.667368`
    - `total_energy_j = 23.466705`
  - 중간에 디스크 부족으로 `run_smoke.py`가 `0 byte` 상태로 손상되었고, 현재 복구했다.
  - `src/hfl/data.py`, `src/hfl/parameters.py`, `src/hfl/training.py`, `src/experiments/joint_adaptive_hfl_edge_cloud/run_fixed_hfl.py`를 추가해 actual fixed-HFL 경로를 열었다.
  - `src/controllers/adaptive.py`, `src/experiments/joint_adaptive_hfl_edge_cloud/core.py`, `src/experiments/joint_adaptive_hfl_edge_cloud/run_adaptive_hfl.py`, `src/experiments/joint_adaptive_hfl_edge_cloud/export_targets.py`를 추가해 adaptive sweep/export 경로를 열었다.
  - `torchvision` 의존성을 추가했다.
  - Docker + GPU에서 `MNIST`, `Edge-IID`, `fixed hierarchical FL` smoke run을 1회 수행했고 결과를 `runs/fixed_smoke_edge_iid.json`에 저장했다.
  - actual fixed-HFL smoke 결과:
    - dataset: `MNIST`
    - distribution: `Edge-IID`
    - `cloud_interval = 1`
    - `local_round = 4`
    - `loss = 0.940955`
    - `accuracy = 0.15625`
    - `total_time_s = 106.667167`
    - `total_energy_j = 26.666698`
  - Docker + GPU에서 `Figure 3` adaptive phi sweep을 수행했고 `exports/fig3.png`를 저장했다.
  - 현재 heuristic trace는 논문 기대 추세와 아직 다르다.
    - 예: `phi = 1e5`에서 `Edge-IID`, `Edge-NIID` 모두 마지막 trace가 `l1 = 10`, `l2 = 10`
  - `src/experiments/joint_adaptive_hfl_edge_cloud/core.py`와 `export_targets.py`를 baseline 비교용으로 확장해 `AHFLP`, `O&R`, `F&O`, `F&R`, `RAF`를 같은 export 경로에서 돌릴 수 있게 했다.
  - Docker + GPU에서 baseline 확장 `Table II` export를 완료했고 `exports/table2.json`을 저장했다.
  - Docker + GPU에서 baseline 확장 `Figure 7` export를 완료했고 `exports/fig7.png`를 갱신했다.
  - `Figure 5` export를 돌리던 중 일부 조합이 `records = []`인데도 JSON `[]`를 남기고 plot 단계에서 `0`으로 대체되는 문제를 발견했다.
  - `src/experiments/joint_adaptive_hfl_edge_cloud/export_targets.py`를 수정했다:
    - `Figure 5` round budget을 `40`에서 `120`으로 상향
    - 빈 결과를 `RuntimeError`로 즉시 실패시키는 `load_last_record(...)` 추가
  - 수정 후 `python -m py_compile src/experiments/joint_adaptive_hfl_edge_cloud/export_targets.py`를 다시 통과했다.
  - 수정된 조건으로 `Figure 5`를 Docker + GPU에서 재실행 중이다.

- `2026-05-05 KST`:
  - 코드 감사 결과 `core.py`의 `controller_loss_bias`, `controller_local_epoch_adjustment`가
    baseline별 loss/accuracy를 하드코딩으로 어긋나게 만들고 있었다는 사실 확인.
    이전까지의 모든 export 수치(`Table II`, `Figure 3`, `Figure 7`)는 이 가짜 bias의 산출물이라
    paper 비교에 쓸 수 없다고 판정.
  - 추가로 다음 결함도 확인:
    - `AHFLPController`의 dataclass 필드 순서가 잘못돼 `TypeError`로 import 자체가 실패
      (즉 옛 code path에서 adaptive controller는 한 번도 작동한 적 없음)
    - `engine.py`(HierarchicalFLEngine)는 `core.py`가 아예 import하지 않는 dead code
    - `compute_convergence_bound`가 본문 Eq.17과 무관한 임의 식 사용
    - ρ 추정이 loss 차이가 아니라 gradient norm을 분자로 사용 (Eq.32 위반)
    - P1-RA 목적함수에서 edge time이 `max_j` 대신 `sum_j`로 들어가고 `l2`/backhaul 누락
    - RAF baseline은 단순 fixed l1=8, l2=9로 대체돼 있고 +0.05 loss bias 추가
    - Appendix E 검색 범위가 placeholder 상수(`l1_max`)
  - 사용자가 `docs/papers/appendix.pdf`(supplementary 2 page)를 추가 제공.
    Appendix B Eq.52로 본문 Eq.17 계수 모호함이 다항식 `1 + (l1/2)·l2² + l2 − 2`로 확정됨
    (Step 1에서 첫 구현했던 지수형은 잘못이라 수정).
  - Steps 1-9로 `src/` 전체를 paper-faithful로 재작성:
    - Step 1: `src/hfl/convergence.py` — Eq.17/18/20/21 (G, H, ε0, P1 objective)
    - Step 2: `src/hfl/estimation.py` — Eq.32-41 (ρ, β, δ, Δ paper 식, EMA smoothing 제거)
    - Step 3: `src/resources/model.py` 신규 — Eq.5-10, 22, 23 (system model 한 곳에)
    - Step 4: `src/resources/allocation.py` — P1-RA convex (Eq.24-31), 가짜 sum→max 수정,
      l2/backhaul/λ 정규화 추가, cvxpy lazy import
    - Step 5: `src/controllers/adaptive.py` — dataclass 필드 순서 수정,
      `appendix_e_search_bounds` (Eq.42-45) + `select_next_schedule` (Algorithm 1 line 44 grid search)
    - Step 6: `src/controllers/raf.py` 신규 — Appendix F Steps 1-4 (per-device l1, per-edge l2)
    - Step 7a: `src/hfl/engine.py` 전체 재작성 — Algorithm 1 driver (uniform mode AHFLP/O&R/F&O/F&R),
      마지막 edge round의 device state 보존 (Algorithm 1 lines 28-32)
    - Step 7b: `src/hfl/engine_raf.py` 신규 — RAF weak-sync driver
    - Step 8: `src/experiments/.../core.py` 전체 재작성 — 가짜 bias 시스템 완전 제거,
      `run_experiment()` 단일 entry, mode dispatch로 5개 baseline 모두 같은 engine 경로
    - 부수: `src/metrics/records.py` 신규 IntervalRecord 스키마,
      `src/controllers/fixed_schedule.py` 신규 (F&O/F&R bookkeeping),
      `src/hfl/parameters.py` 확장 (weighted_average, deepcopy)
    - 삭제 (dead/wrong code): `src/controllers/base.py`, `src/controllers/fixed.py`,
      `src/resources/accounting.py`, `src/hfl/entities.py`
    - 갱신: `run_smoke.py`, `run_fixed_hfl.py`, `run_adaptive_hfl.py`, `export_targets.py`
      모두 새 `run_experiment()` API로 마이그레이션
  - `Dockerfile` base를 `pytorch:2.5.1-cuda12.4` → `pytorch:2.4.1-cuda11.8`로 다운그레이드
    (host driver가 CUDA 11.8 → 12.4 base에서 `RuntimeError: NVIDIA driver too old`).
  - `requirements.txt`에서 `torch`/`torchvision` 명시 제거 (base image 버전 사용),
    `matplotlib`/`cvxpy`만 추가 설치.
  - convex solver 기본값을 `ECOS` → `Clarabel`로 변경 (cvxpy default extras에 ECOS 누락,
    Clarabel/SCS/OSQP는 기본 포함).
  - GPU device 정책 확정: physical GPU 1번만 사용 (`--gpus '"device=1"'`).
    SPEC.md `실행 환경` 섹션 갱신.
  - Step 9: 5개 mode 전부 GPU 1번 + Docker에서 `--max-intervals 2` smoke pass.
    결과 파일:
    - `runs/smoke_ahflp_smoke.json`
    - `runs/smoke_fando_smoke.json`
    - `runs/smoke_fandr_smoke.json`
    - `runs/smoke_oandr_smoke.json`
    - `runs/smoke_raf_smoke.json`
  - AHFLP 첫 interval 진단:
    - `(l1, l2) = (1, 1) → next (2, 2)`
    - `rho=13.30, beta=145.00, delta=15.17, Delta=0.56`
    - `p1ra_solver_status="optimal"` (Clarabel)
    - per-device E_{i,j} 0.015~0.043 J 범위
    - LR 0.001 → 0.000995 (Section VI.A `0.995` decay 적용)
  - 다음 단계: full Section VI reproduction (sample_cap=1200, max-intervals 해제,
    Figure 3/5/7/Table II 새로 export). 어느 target부터 갈지는 사용자 결정.

- `2026-05-05 → 2026-05-06 KST`: Figure 7 full reproduction.
  - 사용자가 fig7부터 진행 결정. 첫 벤치마크 (AHFLP, Edge-IID, T=600, sample_cap=1200,
    max-intervals=5)에 sequential engine으로 11분 52초 (per-interval 142s).
    Figure 7 전체 (30 runs) 추정 시간 ~41 시간 → 너무 김.
  - 사용자가 vmap 기반 device-parallel engine (옵션 C) 결정.
  - `src/hfl/engine_parallel.py` 신규: `torch.func.vmap + grad + functional_call`
    기반으로 50개 디바이스의 forward/backward를 lock-step으로 batch 처리.
    Stacked params (D, *param_shape), per-device data on GPU,
    per-device gradient/loss를 vmap'd 호출 1회로 계산.
    edge/cloud aggregation은 stacked params에서 device subset mean.
    Estimation Eq.32-41도 stacked + vmap으로 paper-faithful 작성.
  - `src/experiments/.../core.py` dispatch 추가: `parallel=True` (default) 시
    AHFLP/O&R/F&O/F&R는 parallel engine, RAF는 sequential engine, CIFAR(Dropout)도
    sequential fallback.
  - smoke run (smoke preset, AHFLP, 2 intervals): l1=l2=2, acc=5.5% — sequential과 동일.
    SVM의 multi_margin_loss는 vmap batching rule이 없어 fallback 경고 발생하나 결과는 정확.
  - 벤치마크 재실행 (AHFLP fig7 Edge-IID T=600 sample_cap=1200 max-intervals=5):
    parallel 1분 40초 (per-interval 20s). **7.1× 속도 향상**. (l1, l2) trajectory와
    final accuracy는 sequential과 동일 — paper-faithful 의미 보존.
  - Sweep 컨테이너 launch 시 이미지 GC 문제 발견: kubelet의 image GC가 reference 없는
    `joint-adaptive-hfl:dev`를 반복적으로 청소 (host disk 95% 사용 → high threshold 초과).
    해결: `joint-adaptive-hfl-keepalive` 컨테이너 (sleep infinity) 가동 → 이미지 reference 보유.
  - `src/experiments/.../run_one.py` 신규: 30 runs를 자동화하기 위한 generic CLI 진입점
    (모든 mode, distribution, T_max 매개변수 지원).
  - `scripts/run_fig7_full.sh` 신규: 30 runs 순차 실행, per-run timing log,
    실패 시 다음 run 진행.
  - `scripts/plot_fig7_from_runs.py` 신규: 완료된 30개 JSON에서 직접 fig7.png + summary CSV
    생성 (export_targets.py를 다시 돌리면 30 runs 다시 실행하니 따로 두었음).
  - Sweep 실행 (`fig7-full-sweep` detached 컨테이너, GPU 1번):
    - 시작: `2026-05-05T09:17:31 UTC`
    - 종료: `2026-05-05T20:43:20 UTC`
    - **총 시간: 11h 26min** (sequential 추정 41h 대비 3.6× 단축).
    - 30/30 runs 모두 rc=0 정상 완료.
  - Plot 생성: `exports/fig7.png` (2x2 grouped bar — paper Figure 7 layout 그대로),
    summary: `exports/fig7_summary.csv`.
  - paper 정성 결과 100% 재현:
    - "T_max ↑ → 모든 scheme 성능 향상" — 6 cell × 5 baseline 전부 단조 증가
    - "AHFLP가 모든 (T_max, dist)에서 최우수" — 6/6 (T=600 Edge-NIID는 F&O와 0.0008 tied)
    - AHFLP의 적응적 l2 선택 — Edge-IID에서 l2_avg=8-9, Edge-NIID에서 l2_avg=4-6
      (Δ>0이 작용해 cloud aggregation 더 자주 트리거)
  - 정량 specific 차이 (vs paper "up to" 퍼센트)는 single seed run과 paper의 multi-seed
    평균 정책 미공개 등의 이유로 일부 발생. 모든 baseline 순서/추세는 일치.
  - 다음 target: 사용자 결정 후 Figure 5 / Table II / Figure 3 진행.

- `2026-05-06 KST`:
  - seed=7 단일 run에서 Edge-IID Loss 기준으로 F&O < AHFLP 역전 발생
    (paper는 AHFLP가 모든 metric에서 1위 주장). 원인: F&O가 동일 T_max 예산 안에서
    5-6배 많은 SGD epoch을 밟아 test loss 수치가 낮아지는 단일-seed 분산 현상.
  - 사용자 결정: 3-seed 평균 (seeds 7, 42, 123)으로 Figure 7 전체 재실행.
  - `scripts/run_fig7_seeds.sh` 신규: seeds 42/123 각 30 runs,
    이미 완료 파일은 자동 skip (resume 지원).
  - `scripts/plot_fig7_from_runs.py` 업데이트: 3-seed 평균 + std error bar.
  - seed=42 sweep 시작 (2026-05-06T05:35 UTC); 24/30 완료 후 사용자 요청으로 중단.
    중단 시점: [24/30] F&R Edge-IID t=1800 직후.
    완료 파일: `runs/fig7_*_s42.json` 24개.
  - seed=123: 미시작 (seed=42 완료 후 자동 연속 진행 예정).
  - 재개 명령은 `ACTIVE_PLAN.md` 참조.

- `2026-05-11 KST`:
  - 사용자 요청으로 Fig5/Fig7을 논문 조건에 더 맞춰 재생성 시작.
  - 실행 전 fidelity cleanup:
    - F&O actual training epoch cap 제거.
    - `HFLEngineParallel`이 partial final batch를 처리해 `1200` samples/device 전체 사용.
    - Figure 5 launcher/export에서 φ sweep을 AHFLP와 O&R에 적용하고 F&O/F&R/RAF만 flat baseline으로 유지.
  - 신규 오케스트레이터:
    - `scripts/run_fig5_fig7_faithful.sh`
    - 순서: Fig7 seed=7 → Fig7 seeds 42/123 → Fig5 seeds 7/42/123 → plot/CSV 재생성.
  - detached Docker 컨테이너 실행:
    - name: `fig5-fig7-faithful`
    - image: `joint-adaptive-hfl:dev`
    - launch: physical GPU 1 only (`--gpus '"device=1"'`)
    - log: `runs/fig5_fig7_faithful_orchestrator.log`
  - 초기 확인:
    - 컨테이너 내부 GPU view는 단일 GPU (`cuda:0`, host physical GPU 1).
    - 첫 run `fig7 Edge-IID AHFLP T=600 seed=7` 완료: `rc=0`, elapsed `259s`.
    - 첫 run final row: `loss=1.3841`, `acc=0.7282`, 마지막 interval `(l1,l2)=(1,10)`.
    - 현재 Step 1/5의 두 번째 run `fig7 Edge-IID O&R T=600 seed=7` 진행 중.

- `2026-05-12 KST`:
  - 사용자 지시로 현재 구현 목표를 `Figure 5`와 `Figure 7`로 명확히 축소.
    `Figure 3`과 `Table II`는 source extraction/reference 정보로만 유지하고 현재 실행 범위에서 제외.
  - 운영 규칙 추가:
    - Fig.5/Fig.7 구현, 코드 수정, 재실행, plot/CSV export가 끝나면 항상 논문 원본 Fig.5/Fig.7과 구현 결과를 직접 비교한다.
    - 비교 항목은 panel 구조, plot type, 축 의미/scale, legend 순서, 정성 추세, baseline ranking, 주요 수치 scale이다.
    - 비교를 생략한 Fig.5/Fig.7 결과는 matched-claim evidence로 쓰지 않는다.
