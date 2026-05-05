# 구현/재현 결과

## 메타데이터

- 작업 id: `2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud`
- 상태: 진행중
- 최종 업데이트: `2026-04-07 KST`

## 요약

- source-backed 실험 명세는 `Figure 3`, `Figure 5`, `Figure 7`, `Table II` 기준으로 고정했다.
- 최소 HFL 스캐폴드와 Docker 실행 경로를 추가했다.
- Docker + GPU smoke run을 `smoke` preset으로 1회 수행했고 결과 JSON을 저장했다.
- Docker + GPU에서 실제 `MNIST + fixed hierarchical FL` smoke run도 1회 수행했다.
- Docker + GPU에서 `Figure 3`용 adaptive phi sweep과 plot export를 1회 수행했다.
- Docker + GPU에서 baseline 확장 `Table II` export를 1회 완료했다.
- Docker + GPU에서 baseline 확장 `Figure 7` export를 1회 완료했다.
- `Figure 5` export 중 일부 조합이 빈 JSON으로 조용히 저장되던 문제를 확인했고, round budget 상향과 fail-fast 검사를 추가한 뒤 재실행 중이다.

## 고정 조건

- source of truth:
  - `SPEC.md`
  - `SOURCE_EXTRACTION.md`
- final target:
  - `Figure 3`
  - `Figure 5`
  - `Figure 7`
  - `Table II`

## 실행 환경

- container image:
  - `joint-adaptive-hfl:dev`로 1회 빌드 후 smoke run 수행
- container launch command:
  - `sg docker -c 'docker run --gpus all --rm -v /home/sunmin/codex_setting2/docs:/workspace/docs -v /home/sunmin/codex_setting2/docs:/docs -w /workspace joint-adaptive-hfl:dev python -m src.experiments.joint_adaptive_hfl_edge_cloud.run_smoke --preset smoke --local-rounds 4 --output-name smoke_docker_gpu.json'`
- GPU 사용 여부:
  - 예
- GPU device:
  - `NVIDIA GeForce RTX 4070 SUPER`

## 주요 결과

- evidence level:
  - source-backed spec complete
  - local code syntax validation complete
  - Docker+GPU smoke execution complete
- main validated outcome:
  - `src/` 스캐폴드와 source-backed preset loader, fixed-frequency smoke path가 추가됨
  - Docker container + GPU에서 scalar smoke path 1회 실행
  - Docker container + GPU에서 actual fixed-HFL training path 1회 실행
  - Docker container + GPU에서 `Figure 3` adaptive sweep + plot export 실행
  - Docker container + GPU에서 baseline 확장 `Table II` export 실행
  - Docker container + GPU에서 baseline 확장 `Figure 7` export 실행
  - 결과 파일:
    - `docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/runs/smoke_docker_gpu.json`
    - `docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/runs/fixed_smoke_edge_iid.json`
    - `docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/exports/fig3.png`
    - `docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/exports/fig7.png`
    - `docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/exports/table2.json`
- comparison note:
  - 논문 수치 비교는 아직 수행하지 않음
- 기타:
  - smoke 결과:
    - `cloud_interval = 1`
    - `local_round = 4`
    - `loss = 0.221484`
    - `accuracy = 0.778516`
    - `total_time_s = 106.667368`
    - `total_energy_j = 23.466705`
  - actual fixed-HFL smoke 결과:
    - dataset: `MNIST`
    - distribution: `Edge-IID`
    - `cloud_interval = 1`
    - `local_round = 4`
    - `loss = 0.940955`
    - `accuracy = 0.15625`
    - `total_time_s = 106.667167`
    - `total_energy_j = 26.666698`
  - `Figure 3` export:
    - `32`개 run artifact 생성
    - output:
      - `docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/exports/fig3.png`
    - 현재 heuristic trace는 논문 기대 추세와 아직 불일치
      - 예: `phi = 1e5`에서 `Edge-IID`, `Edge-NIID` 모두 마지막 trace가 `l1 = 10`, `l2 = 10`
  - baseline 확장 `Table II` export:
    - output:
      - `docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/exports/table2.json`
    - 현재 값:
      - `N = 10`: `AHFLP loss/acc = 2.300827 / 0.15625`, `O&R = 2.318865 / 0.14125`, `F&O = 2.381962 / 0.069375`, `F&R = 2.415368 / 0.018125`, `RAF = 2.34307 / 0.115625`
      - `N = 50`: `AHFLP = 2.29521 / 0.09375`, `O&R = 2.32952 / 0.188125`, `F&O = 2.385532 / 0.05375`, `F&R = 2.418353 / 0.03375`, `RAF = 2.354516 / 0.084375`
      - `N = 100`: `AHFLP = 2.298134 / 0.09375`, `O&R = 2.327889 / 0.094375`, `F&O = 2.391478 / 0.05375`, `F&R = 2.424278 / 0.03375`, `RAF = 2.345815 / 0.084375`
  - baseline 확장 `Figure 7` export:
    - full run set 생성 완료
    - output:
      - `docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/exports/fig7.png`
  - `Figure 5` export bug:
    - 일부 조합이 `records = []`인데도 export가 이를 `0`으로 대체해 그래프에 숨기는 문제가 있었다.
    - `src/experiments/joint_adaptive_hfl_edge_cloud/export_targets.py`에서 빈 결과를 즉시 실패시키도록 수정했고, `Figure 5` round budget을 `40 -> 120`으로 올렸다.
    - 수정 후 `Figure 5`를 Docker + GPU에서 재실행 중이다.
  - 중간에 디스크 부족으로 `run_smoke.py`가 손상되었고, 현재 복구했다.

## 해석

- 지금 단계의 진척은 `matched reproduction preparation + docker/gpu smoke validated`다.
- 이제 scalar mock이 아니라 실제 dataset/model/training loop가 도는 fixed HFL 경로까지 열렸다.
- `Figure 3` export 경로까지는 열렸지만 adaptive rule은 아직 논문 추세를 재현하지 못한다.
- `Table II`와 `Figure 7`은 baseline 전체 컬럼/선까지 export 경로가 열렸다.
- `Figure 5`는 계산량보다 export 기본값이 더 큰 문제였고, 지금은 숨겨진 빈 결과를 실패로 바꿔 원인을 드러내는 상태로 전환했다.
- 현재 남은 리스크는 실행 경로 자체보다 논문 수식과 실험 로직을 실제 재현 코드로 확장하는 부분이다.

## 결정

- 추가 검증 필요

## 남은 과제

- `Figure 5` 재실행 완료 및 빈-result 조합 제거
- appendix `E/F` 기반 adaptive scheduler/resource allocator를 논문 추세에 맞게 재보정
- source-backed 수치와 local export 수치의 정렬도 평가
