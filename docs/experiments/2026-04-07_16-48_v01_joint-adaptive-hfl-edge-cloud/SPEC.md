# 구현/재현 명세

## 메타데이터

- 작업 id: `2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud`
- 기준 문서:
  - `docs/papers/2025_su_joint-adaptive-aggregation-hfl-edge-cloud.md`
  - `docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/PLAN.md`
  - `docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/SOURCE_EXTRACTION.md`
- 1차 원문 소스:
  - `docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/2_Joint_Adaptive_Aggregation_and_Resource_Allocation_for_Hierarchical_Federated_Learning_Systems_Based_on_Edge-Cloud_Collaboration.pdf`
- DOI: `10.1109/TCC.2025.3530681`
- 상태: `pdf-backed active spec; implementation target narrowed to Fig.5/Fig.7`
- 갱신 일시: `2026-05-12 KST`
- 담당자: Codex

## 재현 목표

- active matched target:
  - `Figure 5`
  - `Figure 7`
- reference-only / out of current implementation scope:
  - `Figure 3`
  - `Table II`
- 재현 우선순위:
  - 1차: 논문 `Section VI` 설정을 source-backed로 고정한다.
  - 2차: Docker + GPU에서 최소 runnable HFL 경로를 만든다.
  - 3차: 논문 artifact와 같은 의미 체계, 축, 범례, 표 구조를 재현한다.
- 운영 원칙:
  - 이 문서에 없는 임의 하이퍼파라미터를 넣고 `matched reproduction`이라고 부르지 않는다.
  - local PDF에 없는 내용은 `blocked`로 남긴다.
  - cited reference에만 정의된 모델 구조나 appendix에만 있는 baseline 세부 절차는 추정으로 잠그지 않는다.
  - `Figure 5` 또는 `Figure 7` 구현/재실행이 끝나면 항상 논문 원본 그림과 구현 export를 직접 비교한다.

## 고정 조건

### 시스템 토폴로지

- `1`개의 CPS
- `5`개의 EPS
- 디바이스 수 `N`:
  - 전체 시뮬레이션에서 `10`, `50`, `100`
  - `Figure 3`, `Figure 5`, `Figure 7`은 `N = 50`
  - `Table II`는 `N = 10, 50, 100`
- 디바이스는 EPS들에 균등하게 배정

### 데이터셋

- `MNIST`
  - `28 x 28` grayscale
  - train `60,000`
  - test `10,000`
- `CIFAR-10`
  - `32 x 32` color
  - total `60,000`
  - train `50,000`
  - test `10,000`
- 각 디바이스의 local training sample 수:
  - `1200`

### 데이터 분포

- `Edge-IID`
  - 각 디바이스는 `1`개 class의 sample만 가짐
  - 하나의 edge 안의 `10`개 디바이스가 합쳐서 `10`개 class를 모두 가짐
  - edge 간 데이터셋은 IID
- `Edge-NIID`
  - 각 디바이스는 `1`개 class의 sample만 가짐
  - 하나의 edge 안의 `10`개 디바이스는 `5`개 class만 가짐
  - 임의의 두 edge가 가지는 class 집합은 서로 다름
  - edge 간 데이터셋은 non-IID
- `Device-NIID`
  - 각 디바이스는 `10`개 class를 모두 가짐
  - class별 sample 수는 랜덤 선택
  - `number of devices` 영향 평가에 사용

### 모델과 loss

- `SVM`
  - dataset: `MNIST`
  - loss: hinge loss
  - 성질: convex
- `CNN-MNIST`
  - dataset: `MNIST`
  - 구조: reference `[2]`와 동일
  - source-backed architecture:
    - conv `5x5`, `32` channels
    - max-pool `2x2`
    - conv `5x5`, `64` channels
    - max-pool `2x2`
    - fully connected `512`
    - final softmax head
  - loss: sparse categorical cross-entropy
  - 성질: non-convex
- `CNN-CIFAR`
  - dataset: `CIFAR-10`
  - 구조: reference `[38]`과 동일
  - source-backed architecture:
    - conv `3x3`, `32` filters
    - max-pool `2x2`
    - conv `3x3`, `64` filters
    - max-pool `2x2`
    - conv `3x3`, `128` filters
    - max-pool `2x2`
    - fully connected `(512 x 128)`
    - dropout `p = 0.5`
    - fully connected `(128 x 10)`
  - loss: sparse categorical cross-entropy
  - 성질: non-convex

### 학습 절차

- optimizer: mini-batch SGD
- batch size: `32`
- learning rate:
  - `SVM`: initial `1e-3`, every cloud interval exponential decay `0.995`
  - `CNN-MNIST`: initial `1e-3`, every cloud interval exponential decay `0.995`
  - `CNN-CIFAR`: `1e-2`
- local training unit:
  - 각 local training은 `all local training data`에 대해 gradient를 계산하는 `1 epoch`에 해당

### 시스템 파라미터

`Table I` 기준으로 아래 값을 고정한다.

- `f_{i,j}^{min}`: `[0.1, 0.5] GHz`
- `f_{i,j}^{max}`: `[1, 5] GHz`
- `p_{i,j}`: `[0.2, 0.4] W`
- `d_{i,j}`: `[100, 200] m`
- `B_i`: `60 MHz`
- `N_0`: `10^-10 W`
- `κ_{i,j}`: `10^-28`
- `r_i`: `[0.5, 1] Mbps`
- `l_1^{max}`: `10`
- `l_2^{max}`: `10`

### 추가 이질성 및 자원 관련 파라미터

- 채널 계수:
  - `h_{i,j} ≈ d_{i,j}^{-4}`
- 최대 에너지 예산 `E_{i,j}^{max}`:
  - `SVM`: `[10, 20] J`
  - `CNN` 계열: `[200, 400] J`
- computation cost coefficient `c`:
  - `SVM`: `1e-5 Gcycle`
  - `CNN-MNIST`: `1e-4 Gcycle`
  - `CNN-CIFAR`: `9e-5 Gcycle`
- model size `z`:
  - `SVM`: `0.25 MB`
  - `CNN-MNIST`: `2.5 MB`
  - `CNN-CIFAR`: `1.8 MB`

### baseline

- `AHFLP`
  - 논문 제안 방식
- `O&R`
  - optimized aggregation frequency
  - random resource allocation
- `F&O` `[10]`
  - fixed aggregation frequency
  - optimized resource allocation
  - `l1 = 10`
  - `l2 = 10`
- `F&R` `[8]`
  - fixed aggregation frequency
  - random resource allocation
  - `l1 = 10`
  - `l2 = 10`
- `RAF` `[14]`
  - weak synchronization
  - device별 local training frequency 다름
  - edge별 aggregation frequency 다름
  - time/energy 기반 heterogeneous resource를 반영해 aggregation frequency 최적화
  - 각 group의 straggler와 그 group의 aggregation frequency는 heuristic으로 계산
  - appendix `F` 기준 절차:
    - EPS별 max local training time / energy를 구함
    - 각 device에 대해 `l1T(i,j)`, `l1E(i,j)`를 계산
    - device-level edge aggregation frequency를 `min{l1T(i,j), l1E(i,j)}`로 둠
    - 같은 방법으로 cloud aggregation frequency를 계산
- 결과 집계:
  - 서로 다른 initial model parameter로 여러 번 반복 학습한 평균값 사용
  - 반복 횟수는 본문에서 미기재

### 실행 환경

- container requirement: `Docker required`
- GPU requirement: `required`
- minimum GPU: `1 x NVIDIA GPU`
- GPU device 정책:
  - **반드시 physical GPU 1번만 사용**
  - GPU 0번은 절대 사용 금지 (다른 워크로드 점유)
  - host에는 `Quadro RTX 5000` 2장이 index 0, 1로 노출됨
- container launch baseline:
  - `docker run --gpus '"device=1"' --rm -it -v $PWD:/workspace -w /workspace <image> bash`
  - 컨테이너 내부 시점: 노출된 GPU 1장이 `cuda:0`로 보임
  - Python entrypoint의 `--device cuda` 또는 `cuda:0` 인자는 그대로 두면 됨
- 비-Docker 실행 (예: 단위 검증):
  - `CUDA_VISIBLE_DEVICES=1` 환경변수를 반드시 설정
- CPU fallback:
  - 금지
  - GPU 미가용 시 `blocked`로 기록

## target artifact별 고정 설정

### Figure 3 (reference-only)

- 원문 caption:
  - `Values of l1 and l2 obtained by our proposed AHFLP w.r.t control parameter φ under edge-IID and edge-NIID data distribution.`
- 모델:
  - `SVM`
- 데이터 분포:
  - `Edge-IID`
  - `Edge-NIID`
- 고정 상수:
  - `λ_i^T = 0.5` for all `i ∈ M`
  - `T_max = 60 s`
  - `N = 50`
  - `φ ∈ [10^-2, 10^5]`
- 그래프 구조:
  - `1 x 2` line plot
  - 왼쪽 panel: `(a) Edge-IID`
  - 오른쪽 panel: `(b) Edge-NIID`
  - x축: `φ`, log scale
  - y축: `Value of l`
  - series:
    - `l1`
    - `l2`
- 논문 관찰 포인트:
  - `l1`은 `φ` 증가에 따라 `10 -> 1`로 감소
  - `Edge-IID`에서는 `l2`가 항상 `10`
  - `Edge-NIID`에서는 `l2`가 높은 값으로 유지되다가 큰 `φ`에서 낮아질 수 있음

### Figure 5

- 원문 caption:
  - `Loss function and classification accuracy of CNN-MNIST w.r.t control parameter φ.`
- 모델:
  - `CNN-MNIST`
- 데이터 분포:
  - `Edge-IID`
  - `Edge-NIID`
- 고정 상수:
  - `λ_i^T = 0.5` for all `i ∈ M`
  - `T_max = 600 s`
  - `N = 50`
  - `φ ∈ [10^-2, 10^5]`
- 그래프 구조:
  - `2 x 2` line plot
  - 좌상: `Edge-IID` loss
  - 우상: `Edge-NIID` loss
  - 좌하: `Edge-IID` accuracy
  - 우하: `Edge-NIID` accuracy
  - x축: `φ`, log scale
  - legend 순서:
    - `AHFLP`
    - `O&R`
    - `F&O`
    - `F&R`
    - `RAF`
- 원문 설명 기반 기대 현상:
  - SVM에서 보인 `φ` 관련 관찰이 `CNN-MNIST`에도 적용됨
  - `O&R`은 optimized aggregation frequency baseline이므로 `φ`에 따라 변함
  - fixed/RAF baselines `F&O`, `F&R`, `RAF`는 `φ`에 영향받지 않는 flat comparison line으로 표시됨

### Figure 7

- 원문 caption:
  - `Loss function and classification accuracy of CNN w.r.t T_max under edge-IID and edge-NIID data distribution.`
- 모델:
  - `CNN-MNIST`
- 데이터 분포:
  - `Edge-IID`
  - `Edge-NIID`
- 고정 상수:
  - `T_max ∈ {600 s, 1200 s, 1800 s}`
  - `φ = 10`
  - `λ_i^T = 0.5` for all `i ∈ M`
  - `N = 50`
- 그래프 구조:
  - `2 x 2` grouped bar chart
  - 좌상: `Edge-IID` loss
  - 우상: `Edge-NIID` loss
  - 좌하: `Edge-IID` accuracy
  - 우하: `Edge-NIID` accuracy
  - x축: discrete `T_max`
  - legend 순서:
    - `AHFLP`
    - `O&R`
    - `F&O`
    - `F&R`
    - `RAF`
- 원문 설명 기반 기대 현상:
  - `T_max` 증가에 따라 모든 scheme 성능이 개선
  - `AHFLP`가 모든 `T_max`와 두 데이터 분포에서 baselines보다 우수

### Table II (reference-only)

- 원문 caption:
  - `PERFORMANCE OF CNN-CIFAR W.R.T N`
- 모델:
  - `CNN-CIFAR`
- 데이터 분포:
  - `Device-NIID`
- 고정 상수:
  - `N ∈ {10, 50, 100}`
  - `φ = 0.1`
  - `T_max = 600`
  - `λ_i^T = 0.5`
- 표 구조:
  - row group: `N = 10`, `N = 50`, `N = 100`
  - metric row: `Loss`, `Accuracy`
  - column order:
    - `AHFLP`
    - `O&R`
    - `F&O`
    - `F&R`
    - `RAF`
- 원문 수치:

| N | Metric | AHFLP | O&R | F&O | F&R | RAF |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 10 | Loss | 2.0629 | 2.1857 | 2.2175 | 2.2223 | 2.8991 |
| 10 | Accuracy | 0.4219 | 0.4201 | 0.4193 | 0.4186 | 0.3827 |
| 50 | Loss | 1.6420 | 1.6548 | 1.6526 | 1.6552 | 1.9335 |
| 50 | Accuracy | 0.4787 | 0.4758 | 0.4763 | 0.4753 | 0.4215 |
| 100 | Loss | 1.4489 | 1.5732 | 1.4587 | 1.6511 | 1.8291 |
| 100 | Accuracy | 0.4906 | 0.4838 | 0.4900 | 0.4769 | 0.4401 |

## 그래프/표 외형 재현 규칙

- `Figure 3`
  - plot type: line
  - panel count: `2`
  - panel order: `Edge-IID`, `Edge-NIID`
  - x scale: log
  - y semantics: `Value of l`
- `Figure 5`
  - plot type: line
  - panel count: `4`
  - top row: loss
  - bottom row: accuracy
  - left column: `Edge-IID`
  - right column: `Edge-NIID`
- `Figure 7`
  - plot type: grouped bar
  - panel count: `4`
  - top row: loss
  - bottom row: accuracy
  - left column: `Edge-IID`
  - right column: `Edge-NIID`
- 공통 legend order:
  - `AHFLP`
  - `O&R`
  - `F&O`
  - `F&R`
  - `RAF`
- matched reproduction gate:
  - panel 개수와 panel 순서가 같아야 한다.
  - 축 의미와 축 스케일이 같아야 한다.
  - 비교군 이름과 순서가 같아야 한다.
  - plot type이 같아야 한다.
  - 구현 직후 논문 PDF의 Fig.5/Fig.7과 `exports/fig5.png`, `exports/fig7.png`를 직접 대조해야 한다.
  - 비교 기록에는 panel 구조, 축 범위/스케일, legend 순서, 정성 추세, baseline ranking, 주요 수치 scale 차이를 남긴다.
- still blocked:
  - 논문 원본 vector에서 직접 추출한 font size
  - line width와 marker size의 exact numeric value
  - exact RGB code

## 구현상 추가로 필요한 보강

- cited architecture recovery: ✓ done (paper note 참조).
  - `CNN-MNIST`는 reference `[2]`의 5×5×32 / 5×5×64 / FC512 / softmax (구현: `McMahanCNNMnist`)
  - `CNN-CIFAR`는 reference `[38]`의 3×3×32/64/128 + FC(512×128) + dropout 0.5 + FC(128×10) (구현: `SuClientSelectionCifar`)
- baseline detail recovery: ✓ done (2026-05-05 supplementary appendix.pdf 도착으로 닫힘).
  - Appendix B Eq.52: `G` 계수가 다항식 `1 + (l1/2)·l2² + l2 − 2`로 확정 (본문 Eq.17 OCR 모호함 해소)
  - Appendix D Eq.55: ε0 closed form 확정
  - Appendix E: `min(γ·l1, l1max, l1', l1'')` 정당화 + `l1', l1''` 도출 (Eq.42-45)
  - Appendix F: `RAF` Step 1-4 verbatim, `l1_{i,j}=min(l1T, l1E)` per-device + 같은 절차로 `l2_i`
  - 구현 매핑 세부는 `SOURCE_EXTRACTION.md` 참조
- reproducibility gap (여전히 paper에 없음, runtime에서 명시 필요):
  - repeat count (paper "average over multiple repeats" but 미기재)
  - random seed policy
  - parameter initialization rule (PyTorch 기본 사용 중)
  - preprocessing detail (현재 구현은 MNIST: ToTensor + Normalize(0.1307, 0.3081),
    CIFAR-10: ToTensor + Normalize((0.4914, 0.4822, 0.4465), (0.2470, 0.2435, 0.2616)))
  - framework/library version: container `pytorch:2.4.1-cuda11.8-cudnn9-runtime`,
    `cvxpy>=1.3.0` with Clarabel solver

## 검증 계획

- docs validation:
  - `PLAN.md`, `SPEC.md`, `SOURCE_EXTRACTION.md`, paper note 용어 일치 확인
  - `Figure 5`, `Figure 7` 설정값 교차검토
- code smoke:
  - Docker + GPU에서 `device -> edge -> cloud` 경로 실행
  - `SVM` 또는 `CNN-MNIST` 한 개 이상 end-to-end 통과
  - `l1`, `l2`, `time`, `energy`, `loss`, `accuracy` 로그 저장
  - touched Python 파일 `python -m py_compile`
- matched comparison gate:
  - cited architecture와 appendix-dependent baseline detail을 회수한 뒤에만 `matched` 판정
  - `Figure 5`, `Figure 7` panel 구조와 추세를 직접 대조
  - 구현 후 비교를 생략한 `fig5`/`fig7` export는 matched-claim evidence로 쓰지 않는다.

## 산출물

- source extraction:
  - `docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/SOURCE_EXTRACTION.md`
- result path:
  - `docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/RESULT.md`
- notes path:
  - `docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/WORKLOG.md`

## 판정 기준

- `Level 2`
  - Docker + GPU에서 hierarchical FL 경로가 실행되고
  - 적어도 하나의 source-backed setup이 명시적으로 로그로 남으며
  - figure/table target용 metric schema가 저장되면 가능
- `Level 3`
  - cited architecture와 appendix-dependent detail까지 고정되고
  - `Figure 5`, `Figure 7`을 논문과 같은 의미 체계로 재현하고 원본 그림과 직접 비교해야만 가능
- rejection rule:
  - CPU fallback
  - 논문에 없는 하이퍼파라미터를 임의 고정한 matched claim
  - Fig.5/Fig.7 구현 후 원본 그림과의 직접 비교 누락
  - line plot과 bar plot을 바꿔서 그리는 경우
