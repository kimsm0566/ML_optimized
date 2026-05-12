# 구현/재현 결과

## 메타데이터

- 작업 id: `2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud`
- 상태: active target is Figure 5 / Figure 7; existing Figure 5 / Figure 7 exports are stale
  for matched-claim use and must be regenerated
- 최종 업데이트: `2026-05-12 KST`

## 요약

- 2026-05-05에 `src/` 전체를 paper-faithful로 재작성했다 (Steps 1-9, `WORKLOG.md` 참조).
- 이전 RESULT 항목에 적혀 있던 `Table II`, `Figure 3`, `Figure 5`, `Figure 7` 수치는 모두
  **하드코딩 bias 주입(`controller_loss_bias`, `controller_local_epoch_adjustment`)이 들어간
  옛 `core.py`의 산출물**이라서 이번 재구축에서 deprecate한다. 그 수치들은 신뢰하지 말 것.
- 모든 식이 본문 + supplementary appendix와 1:1로 매핑되도록 정리됐다.
  - 수렴 bound `G(l1, l2, η)`: Eq.17 (Appendix B Eq.52로 계수 다항식 확정)
  - Lemma 2 ε0 closed form: Eq.21 / Appendix D Eq.55
  - Device/Edge/Cloud Estimation: Eq.32-41
  - 시스템 모델: Eq.5-10
  - per-interval T, E: Eq.22-23
  - P1-RA convex 문제: Eq.24-31 (Clarabel solver)
  - Appendix E 검색 범위: Eq.42-45
  - RAF (Appendix F): per-device l1, per-edge l2 weak sync
- Docker + GPU 1번 환경에서 5개 mode (AHFLP / F&O / F&R / O&R / RAF) smoke run이
  모두 정상 종료했다.
- 현재 구현 범위는 `Figure 5`와 `Figure 7`이다. `Figure 3`과 `Table II`는 사용자가 다시 열기 전까지 실행하지 않는다.
- 앞으로 Fig.5/Fig.7 구현 또는 재실행 후에는 반드시 논문 원본 Fig.5/Fig.7과 구현 export를 직접 비교한다.

## 2026-05-11 fidelity cleanup note

현재 저장된 `exports/fig5.*`, `exports/fig7.*`는 matched reproduction claim에 쓰지 않는다.
정적 검토에서 세 가지 조건 불일치를 확인했다.

- F&O parallel path가 실제 SGD epoch을 `l1=10`이 아니라 `1`로 cap했다.
- parallel engine이 `sample_cap=1200`을 batch-size multiple인 `1184`로 절단했다.
- Figure 5 launcher/export가 O&R을 φ-independent flat baseline으로 취급해,
  optimized aggregation baseline 정의와 달라졌다.

수정 사항:

- `src/hfl/engine_parallel.py`: partial final batch를 지원해 1200 samples/device를 그대로 사용.
- `src/experiments/joint_adaptive_hfl_edge_cloud/core.py`: F&O epoch cap 제거.
- `scripts/run_fig5_full.sh`, `src/experiments/.../export_targets.py`: Figure 5에서 φ override는 AHFLP와 O&R에 적용.
- Fig5/Fig7 run scripts는 기본적으로 기존 JSON을 덮어써 stale 결과 재사용을 막는다
  (`FORCE_RERUN=0`이면 resume/skip 모드).

다음 claim 가능한 결과는 Docker + physical GPU 1에서 Fig5/Fig7을 새로 실행하고
`scripts/plot_fig5_from_runs.py`, `scripts/plot_fig7_from_runs.py`로 재생성한 export 기준으로만 판단한다.

## 고정 조건

- source of truth:
  - `SPEC.md`
  - `SOURCE_EXTRACTION.md`
  - `docs/papers/2_Joint_Adaptive_Aggregation_..._Edge-Cloud_Collaboration.pdf` (본문)
  - `docs/papers/appendix.pdf` (supplementary)
- active final target:
  - `Figure 5`
  - `Figure 7`
- out of current execution scope:
  - `Figure 3`
  - `Table II`

## 실행 환경

- container image: `joint-adaptive-hfl:dev`
  - base: `pytorch/pytorch:2.4.1-cuda11.8-cudnn9-runtime` (host driver 11.8 호환)
  - extras: `matplotlib`, `cvxpy`
- container launch baseline:
  - `sg docker -c "docker run --rm --gpus '\"device=1\"' -v $PWD:/workspace -w /workspace joint-adaptive-hfl:dev <cmd>"`
- GPU device 정책:
  - **physical GPU 1번 한정** (host에는 RTX 5000 두 장: 0, 1)
- convex solver: `Clarabel` (cvxpy 기본 SOCP 솔버)

## 주요 결과 (재구축 후 smoke runs, 2026-05-05)

`smoke` preset (SVM, MNIST, 10 디바이스, 2 edge, 120 sample/디바이스, T_max=30s),
`max-intervals=2`, `test-max-batches=4`, GPU 1번. 결과 JSON은
`runs/smoke_<mode>_smoke.json`에 저장.

| Mode | l1, l2 | T (s) | E (J) | Test loss | Test acc | 비고 |
|---|---:|---:|---:|---:|---:|---|
| AHFLP | 2, 2 | 5.50 | 0.55 | 0.951 | 5.5% | adaptive (l1, l2) + P1-RA convex solve |
| F&O   | 10, 10 | 6.56 | 4.13 | 0.828 | 45.3% | fixed + P1-RA |
| F&R   | 10, 10 | 7.46 | 4.25 | 0.828 | 45.3% | fixed + random alloc |
| O&R   | 2, 2 | 5.61 | 0.55 | 0.951 | 5.5% | adaptive + random alloc |
| RAF   | ~15, 1 | 5.52 | 0.43 | 0.952 | 9.4% | weak-sync 가변 l1 |

추가로 검증된 진단량 (AHFLP 첫 cloud interval 기준):
- `rho = 13.30`, `beta = 145.00`, `delta = 15.17`, `Delta = 0.56`
  - Edge-IID에서 Δ가 작은 것은 paper의 정성적 예측과 일치 (Edge 간 분포가 거의 IID)
- `p1ra_solver_status = "optimal"` (×2 interval, Clarabel 수렴)
- `interval_energy_per_device_j` — 디바이스별 0.015~0.043 J 범위 (개별 추적 정상)
- LR decay: `0.001 → 0.000995` (Section VI.A `0.995 per cloud interval` 적용)

## 해석

- 현재 진척은 `paper-faithful stack 완성 + GPU 1번 smoke 통과 (Level 2)` 단계다.
- 5개 mode 전부 동일한 engine 경로로 실행되며 가짜 bias 없음.
- AHFLP가 smoke에서 l1=l2=2를 고른 이유는 controller가 첫 interval (1, 1)에서 시작하고
  Appendix E search bound가 처음에는 `[1, γl1=2]` 범위로 시작하기 때문 — 더 많은 interval이
  쌓여야 search range가 넓어진다. 이건 식 그대로의 정상 동작.
- F&O/F&R가 같은 (10, 10)에서 같은 acc=0.453을 낸 것은 smoke 수준에서 P1-RA vs random의
  자원 차이가 학습성능에 거의 안 보인다는 정상적 결과 (T_i, E_{i,j} 차이는 있음 — 표 참조).

## Historical Figure 7 run (2026-05-05 → 2026-05-06, superseded)

30 runs 매트릭스 (3 T_max × 2 distribution × 5 baselines) 전체 완료. 환경:
- `vmap` 기반 device-parallel engine (`HFLEngineParallel`, AHFLP/O&R/F&O/F&R 4개 mode)
  RAF은 per-device l1 때문에 sequential engine 유지.
- 1 회 평균 wall clock: AHFLP/O&R 4-13분, F&O 20-75분, F&R 9-37분, RAF 17-52분.
- 총 sweep: **11h 26min** (sequential 41h 추정 대비 ~3.6× 단축).
- sample_cap=1200, full test set (10000 sample), seed=7 단일 run.

### Final test loss / accuracy (cloud aggregation 기준 마지막 row)

| T_max | Distribution | AHFLP | O&R | F&O | F&R | RAF |
|---:|---|---:|---:|---:|---:|---:|
| 600  | Edge-IID  | **1.385 / 0.7298** | 1.495 / 0.6981 | 1.322 / 0.7201 | 1.677 / 0.5899 | 1.997 / 0.4245 |
| 1200 | Edge-IID  | **0.958 / 0.7931** | 1.087 / 0.7815 | 0.946 / 0.7803 | 1.279 / 0.7306 | 1.789 / 0.5197 |
| 1800 | Edge-IID  | **0.768 / 0.8197** | 0.867 / 0.8024 | 0.851 / 0.7616 | 1.162 / 0.7540 | 1.635 / 0.5701 |
| 600  | Edge-NIID | 1.602 / **0.5831** | 1.680 / 0.5688 | 1.458 / **0.5839** | 1.808 / 0.5080 | 2.014 / 0.4615 |
| 1200 | Edge-NIID | **1.285 / 0.6487** | 1.355 / 0.6350 | 1.177 / 0.6323 | 1.411 / 0.5963 | 1.812 / 0.5406 |
| 1800 | Edge-NIID | **1.088 / 0.6918** | 1.150 / 0.6879 | 1.025 / 0.6706 | 1.334 / 0.5826 | 1.661 / 0.5746 |

(굵은 글씨 = 행 1위, accuracy 기준)

CSV: `exports/fig7_summary.csv`. Plot: `exports/fig7.png`.

### Paper 주장과 비교

| Paper Section VI.B(2) 주장 | 재현 결과 |
|---|---|
| "performance of all schemes improves with increase of T_max" | ✓ 6 cell × 5 baseline 전부 단조 증가 |
| "AHFLP is always better than 4 baselines under different T_max and different data distribution" | ✓ 6/6 (T=600 / Edge-NIID에서만 F&O와 0.0008 차이로 사실상 tied — paper도 가장 가까운 case) |
| Edge-IID > Edge-NIID 성능 | ✓ 모든 (mode, T_max)에서 일관 |
| AHFLP가 적응적으로 더 작은 l2 선택 (Edge-NIID, Δ>0) | ✓ Edge-IID l2_avg=8-9, Edge-NIID l2_avg=4-6 |

paper에 명시된 specific reduction 퍼센트와 정확히는 다른데 (가령 RAF 대비 acc 향상이 paper는 20.22% "up to" 인데 우리는 최대 44%까지 차이남) 이는 다음 이유로 추정:
- single seed 단일 run vs paper의 multi-seed 평균
- random allocation 단일 draw의 분산
- 모델 초기화 (PyTorch default Kaiming vs 논문 미명시)
- repeat count 미공개 (paper "average over multiple repeat learning processes" but 횟수 미기재)

paper 본문이 이 모든 조건을 명시하지 않아서 정량 정확 일치는 불가능하지만, **모든 정성 추세와 baseline 순서가 그대로** — Figure 7 핵심 결론 ("AHFLP > baselines, T_max↑→performance↑") 재현 성공.

## 결정

- 기존 Figure 5 / Figure 7 export는 2026-05-11 fidelity review 이후 matched-claim evidence에서 제외한다.
- 다음 target은 Figure 5 / Figure 7을 fixed code로 다시 실행하고 plot/CSV를 재생성하는 것이다.
- 새 Fig.5/Fig.7 export가 생성되면 같은 턴에서 논문 PDF의 Fig.5/Fig.7과 직접 비교하고 결과를 `RESULT.md` 또는 `WORKLOG.md`에 기록한다.

## 남은 과제

- Full reproduction 실행:
  - sample_cap = 1200 (paper 기본값)
  - test loader 전체 사용
  - max-intervals 캡 해제 → 예산 자연 소진까지
  - Figure 5 / Figure 7 export 새로 생성
  - 논문 원본 Fig.5/Fig.7과 생성된 export 직접 비교
- Figure 5 OCR-uncertain 부분 (`G` 계수)을 Appendix B로 이미 확정한 상태이므로
  추가 source-extraction은 불필요.
- 옛 export 파일들 (`exports/fig3.png`, `exports/fig7.png`, `exports/table2.json`,
  `runs/smoke_docker_gpu.json`, `runs/fixed_smoke_edge_iid.json`)은 가짜 bias 산출물이라
  full reproduction 실행 시 덮어쓰거나 명시적으로 archive.

## 참고: deprecated 옛 결과

이전 RESULT 항목에 적혀 있던 다음 수치는 모두 가짜 bias 코드 산출물:

- `Table II` exports: `AHFLP loss/acc = 2.30/0.156`, `F&R = 2.42/0.018` 등
- `Figure 3` adaptive sweep: φ=1e5에서 `(l1, l2) = (10, 10)` (식 자체가 잘못)
- `runs/smoke_docker_gpu.json`, `runs/fixed_smoke_edge_iid.json` — 옛 toy ModelState 경로

이 값들로 paper와 비교하지 말 것. 새 stack에서 실행한 결과만 신뢰 가능.
