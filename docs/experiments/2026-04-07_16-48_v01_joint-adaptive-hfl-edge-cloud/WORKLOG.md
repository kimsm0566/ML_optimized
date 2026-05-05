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
