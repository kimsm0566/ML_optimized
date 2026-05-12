# Joint Adaptive Aggregation and Resource Allocation for Hierarchical Federated Learning Systems Based on Edge-Cloud Collaboration

## citation

Yi Su, Wenhao Fan, Qingcheng Meng, Penghui Chen, Yuan'an Liu, "Joint Adaptive Aggregation and Resource Allocation for Hierarchical Federated Learning Systems Based on Edge-Cloud Collaboration," *IEEE Transactions on Cloud Computing*, vol. 13, no. 1, pp. 369-382, 2025.

- DOI: [10.1109/TCC.2025.3530681](https://doi.org/10.1109/TCC.2025.3530681)
- IEEE Xplore: [document 10843309](https://ieeexplore.ieee.org/document/10843309/)
- 정리 일자: 2026-04-07

## links

- 타깃 논문 메타데이터: [Crossref](https://api.crossref.org/works/10.1109/TCC.2025.3530681)
- 타깃 논문 초록 복원 메타데이터: [OpenAlex](https://openalex.org/W4406416007)
- 구현 계획 artifact: [PLAN.md](../experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/PLAN.md)
- 구현 명세 artifact: [SPEC.md](../experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/SPEC.md)
- PDF 추출 artifact: [SOURCE_EXTRACTION.md](../experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/SOURCE_EXTRACTION.md)
- 로컬 PDF: [paper PDF](../experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/2_Joint_Adaptive_Aggregation_and_Resource_Allocation_for_Hierarchical_Federated_Learning_Systems_Based_on_Edge-Cloud_Collaboration.pdf)
- 관련 선행연구 1: [HFEL, 2020](https://doi.org/10.1109/TWC.2020.3003744)
- 관련 선행연구 2: [Optimizing Aggregation Frequency for Hierarchical Model Training in Heterogeneous Edge Computing, 2022](https://doi.org/10.1109/TMC.2022.3149584)
- 관련 선행연구 3: [Min-Max Cost Optimization for Efficient Hierarchical Federated Learning in Wireless Edge Networks, 2021](https://doi.org/10.1109/TPDS.2021.3131654)

## 업데이트 메모

- `2026-04-07 KST`: 로컬 PDF 본문을 직접 읽어 이 문서를 전면 갱신했다.
- 이제 이 문서는 `초록 기반 해설`이 아니라 `본문 기반 paper note`다.
- `2026-05-05 KST`: 사용자가 supplementary PDF (`docs/papers/appendix.pdf`, 2 page)를 추가.
  Appendix B (Theorem 1 증명), Appendix D (Lemma 2 증명), Appendix E (search range 정당화),
  Appendix F (RAF 절차) 모두 source-backed로 닫혔다. 자세한 식 매핑은
  `docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/SOURCE_EXTRACTION.md`.
  특히 본문 Eq.(17)의 layout 모호함은 Appendix B Eq.(52)로 다항식 형
  `[1 + (l1/2)·l2² + l2 − 2]·H(l1, δ, η)`로 확정. 지수형이 아님.

## 읽기 전 메모

이 문서는 한글 서술형 paper note다.  
이번 버전은 로컬 PDF 본문을 직접 읽고 다시 썼다. 다만 supplementary PDF는 확보하지 못했다.

증거 표시는 다음처럼 쓴다.

- `[본문]`: 타깃 논문 PDF 본문에서 직접 확인한 내용
- `[관련연구]`: 논문이 직접 인용하는 흐름이나 관련 선행연구에서 확인한 내용
- `[부록미확보]`: supplementary나 appendix 없이는 확정하기 어려운 부분
- `[해석]`: 본문 내용을 구현/재현 관점에서 풀어쓴 해석

## 한 줄 요약

이 논문은 `device -> edge -> cloud`의 계층형 FL에서 `edge 집계 주기`, `cloud 집계 주기`, `디바이스 CPU frequency`, `무선 bandwidth allocation`을 따로따로 고정하지 않고, `최종 global loss`를 줄이기 위한 하나의 적응 최적화 문제로 묶어 푸는 논문이다. 핵심은 전체 학습을 `cloud interval`로 쪼개고, 각 interval마다 수렴 bound와 남은 시간/에너지 예산을 바탕으로 다음 주기와 자원배분을 다시 정하는 `AHFLP`를 설계한 데 있다. `[본문][해석]`

## 왜 이 논문이 나왔는가

기본 FL은 원시 데이터를 이동시키지 않는다는 장점이 있지만, 모든 디바이스가 중앙 서버와 직접 통신해야 해서 중앙 통신 병목과 단일 실패점 문제가 생긴다. `[본문][관련연구]`

이를 완화하기 위해 계층형 FL이 등장했다. 논문이 전제하는 구조는 `디바이스 - EPS(edge parameter server) - CPS(cloud parameter server)`의 3계층 구조다. 각 EPS는 자신에게 연결된 디바이스의 모델을 먼저 집계하고, 그 뒤 여러 EPS의 모델을 CPS가 다시 집계한다. `[본문]`

하지만 edge를 중간에 넣는다고 문제가 자동으로 끝나지는 않는다. 실제 시스템에서는 다음 선택들이 서로 얽힌다. `[본문][해석]`

1. 디바이스 로컬 학습 후 edge 집계를 얼마나 자주 할 것인가
2. edge 집계를 몇 번 한 뒤 cloud 집계를 할 것인가
3. 각 디바이스의 CPU frequency를 얼마나 줄 것인가
4. 각 edge의 무선 bandwidth를 각 디바이스에 어떻게 나눌 것인가
5. 위 선택이 time budget, energy budget, non-IID 데이터 분포 아래에서 최종 loss에 어떻게 반영되는가

이 논문은 바로 이 문제를 `adaptive aggregation + resource allocation`의 결합 문제로 본다. `[본문]`

## 연구 흐름 속에서 보면

이 논문은 대략 다음 흐름 위에 놓인다.

1. FL은 privacy-friendly하지만 중앙 통신 병목이 있다. `[관련연구]`
2. HFEL 계열은 edge를 중간 집계자로 두어 edge-cloud 협력형 구조를 제안했다. `[관련연구]`
3. 이후 연구들은 계층형 FL에서 aggregation frequency를 어떻게 잡을지, 또는 computation/communication resource를 어떻게 배분할지를 따로따로 다뤘다. `[관련연구]`
4. 이 논문은 그 둘을 분리하지 않고, `주기 + 자원`을 함께 최적화해야 최종 학습성능을 제대로 제어할 수 있다고 본다. `[본문][해석]`

즉, 이 논문의 위치를 한 문장으로 정리하면 이렇다.  
`계층형 FL의 학습 제어 문제를 시스템 자원 제어 문제와 같은 문제 안에서 다루기 시작한 논문`이다. `[해석]`

## 문제 설정

### 1. 학습 구조

논문은 하나의 CPS, 여러 EPS, 그리고 각 EPS에 연결된 디바이스 집합을 가정한다. 디바이스 위치는 학습 중 고정된다고 둔다. `[본문]`

학습은 세 단계로 반복된다. `[본문]`

1. `local training`
2. `edge aggregation`
3. `cloud aggregation`

논문 표기에서

- `l1`: 몇 번의 local training 후 edge aggregation을 할지
- `l2`: 몇 번의 edge aggregation 후 cloud aggregation을 할지

를 뜻한다. `[본문]`

### 2. loss 정의

논문은 먼저 device-level local loss, edge-level aggregated loss, cloud-level global loss를 순차적으로 정의한다. `[본문]`

- 디바이스 `j` at edge `i`의 local loss: `F_{i,j}(w_{i,j})`
- edge `i`의 loss: 자신에게 속한 디바이스 loss의 sample-size weighted average
- global loss `F(w)`: 모든 edge loss의 sample-size weighted average

즉, objective는 최종 global model parameter `w_F`에서의 `F(w_F)`를 줄이는 것이다. `[본문][해석]`

### 3. local / edge / cloud update 구조

논문은 `w_{i,j}(l)`의 evolution을 piecewise하게 정의한다. `[본문]`

- `l`이 edge aggregation 시점이 아니면, 각 디바이스는 gradient descent로 local update를 한다.
- `l`이 `l1`의 배수이지만 `l1*l2`의 배수가 아니면, edge aggregation이 일어난다.
- `l`이 `l1*l2`의 배수이면, cloud aggregation이 일어난다.

즉, update rule 자체가 `세 단계 주기 구조`를 직접 반영한다. `[본문][해석]`

## 메소드 핵심

### 1. computation / communication 모델

이 논문은 단순히 aggregation frequency만 최적화하지 않고, 시간과 에너지를 명시적으로 모델링한다. `[본문]`

디바이스 `j` at edge `i`에 대해:

- local computation time:
  `T_comp(i,j) = c D_{i,j} / f_{i,j}`
- local computation energy:
  `E_comp(i,j) = κ_{i,j} c D_{i,j} f_{i,j}^2`

즉, CPU frequency를 높이면 local time은 줄지만 energy는 늘어난다. `[본문][해석]`

무선 uplink는 OFDMA로 모델링되고, transmission rate는

- `r_{i,j} = b_{i,j} log2(1 + p_{i,j} h_{i,j} / N_0)`

로 두며, 이에 따라

- upload time
- upload energy

가 bandwidth와 channel gain의 함수로 정의된다. `[본문]`

edge-to-cloud는 wired backbone으로 모델링되며, 해당 전송률은 고정값 `r_i`로 둔다. EPS의 유선 전송 에너지는 무시한다. `[본문]`

### 2. 전체 문제 P0

논문이 처음 세우는 문제 `P0`는 다음 목표를 가진다. `[본문]`

- 목적:
  `min F(w_F)`
- 변수:
  `l1, l2, F={f_{i,j}}, B={b_{i,j}}`
- 제약:
  전체 학습 시간 `T < T_max`
  각 디바이스 에너지 `E_{i,j} < E_{i,j}^{max}`
  `l1`, `l2`는 정수 범위
  CPU frequency 범위
  bandwidth 범위
  edge 내 bandwidth sum constraint

즉, aggregation schedule과 resource allocation을 동시에 바꾸어 최종 global loss를 직접 줄이려는 문제다. `[본문][해석]`

하지만 논문이 바로 지적하듯, `F(w_F)`와 최적화 변수들 사이의 closed-form 관계는 없다. 이게 이 논문의 핵심 난점이다. `[본문]`

### 3. cloud interval 분해

이 난점을 우회하기 위해 논문은 전체 학습을 `Q`개의 cloud interval로 나눈다. `[본문]`

cloud interval은 두 cloud aggregation 사이의 구간이다. 논문은 quasi-static system을 가정해, 인접한 cloud interval 사이에서는 이전 interval이 다음 interval의 초기 모델과 남은 자원만 결정한다고 본다. `[본문]`

이렇게 되면 각 cloud interval을 독립적인 작은 최적화 문제처럼 다룰 수 있다. 논문은 바로 이 관점에서 `adaptive optimization`을 구성한다. `[본문][해석]`

### 4. 수렴 분석의 역할

논문은 각 cloud interval에 대해:

- 실제 hierarchical learning으로 얻은 글로벌 파라미터 `w^q`
- 같은 초기값에서 모든 데이터를 중앙집중 gradient descent로 처리한 가상 파라미터 `v^q`

를 비교한다. `[본문]`

핵심 가정은 다음이다. `[본문]`

1. `F_{i,j}(w)`는 convex
2. `ρ`-continuous
3. `β`-smooth

그리고 데이터 이질성을 측정하기 위해 두 종류의 gradient divergence를 정의한다. `[본문]`

- `δ_{i,j}`:
  local loss gradient와 edge loss gradient의 차이 상계
- `Δ_i`:
  edge loss gradient와 global loss gradient의 차이 상계

논문은 이를 이용해:

- `||w^q - v^q|| <= G(l1, l2, η)`
- `F(w^q) - F(w*)`의 upper bound

를 도출한다. `[본문]`

중요한 해석은 이것이다.  
논문은 최종 loss를 직접 쓰지 못하므로, 각 cloud interval에서의 upper bound를 surrogate objective처럼 사용한다. 즉, `수렴 bound -> adaptive decision`으로 이어지는 구조다. `[본문][해석]`

### 5. P1: interval 단위 최적화

남은 시간 `T^r`과 남은 에너지 `E^r_{i,j}`를 도입하면, 각 cloud interval 시작 시 풀 문제 `P1`은

- 목적:
  `min ε0 + ρ G(l1, l2, η)`
- 제약:
  현재 interval time <= remaining time
  현재 interval energy <= remaining available energy
  원래의 CPU/bandwidth/frequency 제약

가 된다. `[본문]`

여기서 `ε0`는 논문 Lemma 2에서 정의되는 상수항이다. OCR 추출에서는 기호가 다소 깨져 보이지만, 핵심은 `현재 interval의 수렴 upper bound = 상수항 + ρ G(l1,l2,η)` 꼴로 쓸 수 있다는 점이다. `[본문][해석]`

즉, `P0`는 최종 loss 직접 최소화 문제였고, `P1`은 interval별 upper-bound 최소화 문제다. `[본문][해석]`

### 6. P1-RA: 자원배분 subproblem

논문은 `l1`, `l2`가 주어지면 자원배분을 따로 풀 수 있다고 본다. `[본문]`

각 edge `i`에 대해 resource allocation 문제 `P1-RA`를 만든다. 목적함수는

- edge-level time `T_i`
- device-level energy `E_{i,j}`

의 weighted sum을 최소화하는 것이다. `[본문]`

조금 더 구체적으로는 각 edge가

- `λ_i^T T_i + Σ_j λ_{i,j}^E E_{i,j}`

를 최소화한다. 여기서 `λ_i^T + Σ_j λ_{i,j}^E = 1`이고, 디바이스별 energy weight는 남은 에너지가 적을수록 더 크게 가도록 정규화된다. 즉, 배터리가 더 빠듯한 디바이스에 자원을 우선 배려하는 형태다. `[본문][해석]`

논문은 이 목적함수를 `f_{i,j}^2`, `1 / b_{i,j}` 꼴 항들의 합으로 전개하고, 제약이 linear이므로 `P1-RA`가 convex라고 증명한다. 따라서 각 EPS는 SCS나 MOSEK 같은 convex solver로 최적의 `f*_{i,j}, b*_{i,j}`를 구할 수 있다고 말한다. `[본문]`

즉, 메소드 구조는:

1. 상위에서 `l1`, `l2`를 정하고
2. 하위에서 각 edge가 convex resource allocation을 푸는

2단 분해로 볼 수 있다. `[본문][해석]`

### 7. AHFLP의 실제 절차

논문이 제안한 `Adaptive Hierarchical Federated Learning Process (AHFLP)`의 핵심은 세 단계 estimation과 interval별 제어다. `[본문]`

초기화도 명시되어 있다. `l1 = 1`, `l2 = 1`에서 시작하고, 남은 시간 `T^r`과 남은 에너지 `E^r_{i,j}`는 각각 전체 예산 `T^max`, `E^max_{i,j}`로 초기화한다. 즉, 첫 interval은 가장 보수적인 짧은 주기에서 시작한 뒤, 이후 추정된 상태에 맞춰 interval 길이를 늘리거나 줄인다. `[본문][해석]`

#### Device Estimation

각 device는 현재 global model `w`와 자신의 local model `w_{i,j}`를 모두 보고:

- `ρ_{i,j}`
- `β_{i,j}`

를 추정한다. `[본문]`

#### Edge Estimation

각 EPS는 디바이스 gradient의 weighted average로 `∇F_i(w)`를 계산하고:

- `δ_{i,j}`

를 추정한다. `[본문]`

#### Cloud Estimation

CPS는 edge gradient의 weighted average로 `∇F(w)`를 계산하고:

- `Δ_i`

를 추정한다. 그 뒤 weighted average로 전역 `Δ, δ, ρ, β`를 얻는다. `[본문]`

그 다음 AHFLP는 각 cloud interval 시작 시 다음을 수행한다. `[본문]`

1. CPS가 현재 `l1`, `l2`를 가지고 interval을 시작한다.
2. 각 EPS는 `P1-RA`를 풀어 새 `CPU frequency`와 `bandwidth allocation`을 구한다.
3. time/energy budget이 이미 불가능하면 학습을 종료한다.
4. 가능하면 local training -> edge aggregation -> cloud aggregation을 수행한다.
5. interval 종료 후 Device/Edge/Cloud Estimation을 통해 `Δ, δ, ρ, β`를 업데이트한다.
6. 남은 시간과 남은 에너지를 갱신한다.
7. CPS는 다음 interval의 `l1`, `l2`를 다시 선택한다.

논문은 이때 `l1`, `l2`를 무한 탐색하지 않고, 최근 interval의 `l1`, `l2`, 현재 자원배분 결과, 남은 시간 `T^r`, 남은 에너지 `E^r_{i,j}`를 이용해 `[1, l1m]`, `[1, l2m]` 범위를 먼저 만든 뒤 그 안에서 탐색한다. `l1m`, `l2m`은 각각 `γ l1`, `γ l2`, 미리 정한 `l1max`, `l2max`, 그리고 남은 budget으로 더 이상 허용 가능한 상한 중 최소값으로 잘린다. 즉, search range 자체가 resource-aware하게 줄어드는 구조다. `[본문][해석]`

### 8. 중요한 구현 디테일

논문은 Device Estimation을 위해 각 device가 `w`와 `w_{i,j}`를 둘 다 봐야 하므로, local model을 global model로 덮어쓰기 전에 estimation을 수행해야 한다고 설명한다. `[본문]`

또한 cloud interval의 마지막 edge aggregation 전에 디바이스들이 추정값을 EPS로 올려야 Edge Estimation이 가능하다고 적는다. 추정 파라미터의 크기는 model parameter보다 훨씬 작아서 추가 통신비용은 무시 가능하다고 본다. `[본문]`

이런 점을 보면 AHFLP는 단순히 `주기와 자원을 계산하는 정책`이 아니라, `추정값을 수집하고 다음 interval 설정을 갱신하는 control loop` 전체를 포함한다. `[본문][해석]`

### 9. 계산 복잡도

논문은 AHFLP의 계산 복잡도를

- `O(Q (M·Θ + l1max·l2max))`

로 정리한다. 여기서 `Θ`는 convex solver의 계산 복잡도다. `[본문]`

즉, 병목은

- 각 edge의 convex resource allocation
- 각 interval에서의 `l1`, `l2` 탐색

에 있다. `[본문][해석]`

## 실험 설정

이 부분은 본문 `Section VI`와 로컬 extraction note를 기준으로 적었다. `[본문]`

### 1. 시스템 토폴로지

- CPS: `1`
- EPS: `5`
- 디바이스 수 `N`: `10`, `50`, `100`
- 디바이스는 EPS에 균등 배정

### 2. 데이터셋

- `MNIST`
  - train `60,000`
  - test `10,000`
  - `28x28` grayscale
- `CIFAR-10`
  - train `50,000`
  - test `10,000`
  - total `60,000`
  - `32x32` color
- 각 디바이스 local training sample 수:
  `1200`

### 3. 데이터 분포

- `Edge-IID`
  각 디바이스는 한 class만 가지지만, 한 edge 안 디바이스들이 합쳐서 10개 class를 모두 가지므로 edge 간 분포는 IID
- `Edge-NIID`
  각 디바이스는 한 class만 가지며, 한 edge 안 10개 디바이스는 5개 class만 가짐. edge 간 class 집합이 다름
- `Device-NIID`
  각 디바이스는 10개 class를 모두 가지되, class별 sample 수가 랜덤

즉, 이 논문은 device-level과 edge-level 이질성을 분리해서 본다. `[본문][해석]`

### 4. 모델

- `SVM`
  - dataset: MNIST
  - loss: hinge loss
  - convex
- `CNN-MNIST`
  - dataset: MNIST
  - structure: reference `[2]`와 동일
  - loss: sparse categorical cross-entropy
  - non-convex
- `CNN-CIFAR`
  - dataset: CIFAR-10
  - structure: reference `[38]`와 동일
  - loss: sparse categorical cross-entropy
  - non-convex

### 5. 학습 설정

- optimizer: mini-batch SGD
- batch size: `32`
- learning rate:
  - SVM: initial `1e-3`, every cloud interval decay `0.995`
  - CNN-MNIST: initial `1e-3`, every cloud interval decay `0.995`
  - CNN-CIFAR: `1e-2`
- local training unit:
  all local training data에 대한 `1 epoch`

### 6. 시스템 파라미터

`Table I`과 본문에서 직접 확인되는 값은 다음과 같다. `[본문]`

- `f_{i,j}^{min}`: `[0.1, 0.5] GHz`
- `f_{i,j}^{max}`: `[1, 5] GHz`
- `p_{i,j}`: `[0.2, 0.4] W`
- `d_{i,j}`: `[100, 200] m`
- `B_i`: `60 MHz`
- `N_0`: `10^-10 W`
- `κ_{i,j}`: `10^-28`
- `r_i`: `[0.5, 1] Mbps`
- `l1max = 10`
- `l2max = 10`
- `h_{i,j} ≈ d_{i,j}^{-4}`
- `E_{i,j}^{max}`:
  - SVM: `[10, 20] J`
  - CNN: `[200, 400] J`
- `c`:
  - SVM: `1e-5 Gcycle`
  - CNN-MNIST: `1e-4 Gcycle`
  - CNN-CIFAR: `9e-5 Gcycle`
- `z`:
  - SVM: `0.25 MB`
  - CNN-MNIST: `2.5 MB`
  - CNN-CIFAR: `1.8 MB`

### 7. baselines

논문은 AHFLP를 4개 baseline과 비교한다. `[본문]`

- `O&R`
  optimized aggregation frequency + random resource allocation
- `F&O`
  fixed aggregation frequency + optimized resource allocation
  `l1=10`, `l2=10`
- `F&R`
  fixed aggregation frequency + random resource allocation
  `l1=10`, `l2=10`
- `RAF`
  resource-based aggregation frequency optimization, weak synchronization 기반 heuristic

반복 학습을 여러 초기 모델 파라미터로 수행하고 평균 결과를 제시하지만, 반복 횟수는 본문에 명시되지 않는다. `[본문][부록미확보]`

## 실험 결과에서 핵심적으로 보이는 것

### 1. control parameter `φ`

논문은 `φ`를 사람이 설정하는 control parameter로 둔다. 이는 `ω`, `β`, `η`와 관련되지만 `w*`를 알 수 없어 직접 계산할 수 없기 때문이라고 설명한다. `[본문]`

SVM 실험에서:

- `φ`가 커질수록 `l1`은 대체로 `10 -> 1`로 감소한다.
- `Edge-IID`에서는 `Δ=0`이므로 `l2`가 계속 `10`으로 유지된다.
- `Edge-NIID`에서는 큰 `φ`에서 `l2`도 내려갈 수 있다.

즉, `φ`는 주기 제어기의 민감도를 정하는 tuning knob 역할을 한다. `[본문][해석]`

### 2. AHFLP는 거의 모든 비교에서 가장 좋다

논문 본문은 AHFLP가 O&R, F&O, F&R, RAF보다 일관되게 더 낮은 final loss와 더 높은 accuracy를 낸다고 보고한다. `[본문]`

예를 들어:

- SVM에서 `T_max` 변화 실험
- CNN-MNIST에서 `T_max` 변화 실험
- CNN-CIFAR에서 `N` 변화 실험

모두에서 AHFLP가 가장 좋은 결과를 보인다. `[본문]`

### 3. aggregation control이 resource allocation보다 더 중요하게 보인다

본문 해석상 특히 흥미로운 점은, AHFLP와 O&R의 차이는 상대적으로 작고, AHFLP와 F&O의 차이는 더 큰 경우가 많다는 것이다. 논문도 이를 통해 `aggregation frequency optimization`이 resource allocation optimization보다 final model 성능에 더 큰 영향을 줄 수 있다고 해석한다. `[본문]`

즉, 이 논문은 단순 자원할당 논문이 아니라 `집계 주기 제어 논문`의 성격이 더 강하다. `[해석]`

### 4. device 수가 늘어나면 성능이 좋아진다

`CNN-CIFAR + Device-NIID` 실험에서 device 수 `N`이 늘수록 모든 방법의 성능이 좋아진다. 논문은 각 디바이스당 1200 sample이므로 device 수 증가가 총 학습 샘플 수 증가로 이어지기 때문이라고 해석한다. `[본문]`

Table II 기준으로 `N=100`에서:

- AHFLP loss: `1.4489`
- O&R: `1.5732`
- F&O: `1.4587`
- F&R: `1.6511`
- RAF: `1.8291`

accuracy는

- AHFLP: `0.4906`
- O&R: `0.4838`
- F&O: `0.4900`
- F&R: `0.4769`
- RAF: `0.4401`

이다. `[본문]`

## 무엇이 새롭다고 볼 수 있나

이 논문의 novelty는 다음 세 가지 조합에 있다. `[본문][해석]`

1. 계층형 FL에서 `aggregation frequency`와 `resource allocation`을 한 문제로 묶었다.
2. 최종 loss의 closed-form이 없다는 문제를 `cloud interval 기반 convergence upper bound`로 우회했다.
3. 이를 실제 learning process로 구현한 adaptive loop `AHFLP`를 설계했다.

즉, 핵심은 새로운 모델이나 새로운 optimizer라기보다, `학습수렴 분석 + 시스템 자원 최적화 + adaptive control loop`의 결합이다. `[해석]`

## 한계와 주의할 점

첫째, 이론 부분은 convex / ρ-continuous / β-smooth 가정 위에 세워져 있다. 하지만 실험은 CNN-MNIST, CNN-CIFAR 같은 non-convex 모델도 포함한다. 즉, 이론과 실험의 대응은 완전히 동일하지 않다. `[본문][해석]`

둘째, `φ`는 인위적으로 정의한 control parameter다. 논문은 tuning이 어렵지 않다고 말하지만, 실제 구현에서는 모델과 데이터셋마다 민감도 조정이 필요할 수 있다. `[본문][해석]`

셋째, CNN 구조는 본문이 아니라 reference `[2]`, `[38]`에 위임되어 있다. matched reproduction을 위해서는 해당 reference의 정확한 layer spec을 확인해야 한다. 현재 구현에서는 `SOURCE_EXTRACTION.md`의 cited architecture extraction을 따랐다. `[본문]`

넷째, RAF baseline은 Appendix F가 도착하면서 완전 source-backed가 됐다 (`2026-05-05`). Step 1-4가 verbatim으로 명시돼 있다. `[부록]`

다섯째, repeat count, seed policy, parameter initialization rule, preprocessing detail은 본문에도 supplementary에도 명시되지 않는다. 재현 시 명시적 선택 필요. `[본문][부록]`

## 구현 노트

이 논문은 모델 구조 논문이라기보다 `학습 프로세스 제어기` 논문에 가깝다. 따라서 구현의 핵심 모듈도 모델이 아니라 제어 루프다. `[해석]`

구현 순서는 다음이 가장 안전하다.

1. `device -> edge -> cloud`의 3계층 HFL simulator를 만든다.
2. fixed `l1`, `l2`로 동작하는 baseline HFL을 먼저 만든다.
3. computation/communication time과 energy accounting을 붙인다.
4. `P1-RA`에 해당하는 edge-level resource allocator를 붙인다.
5. 그 다음 cloud interval 단위 controller로 `l1`, `l2`를 적응적으로 선택하게 만든다.
6. 마지막으로 Device/Edge/Cloud Estimation을 붙인다.

구현에서 반드시 기록해야 할 것은:

- interval별 `l1`, `l2`
- device별 `f_{i,j}`
- device별 `b_{i,j}`
- interval time / remaining time
- interval energy / remaining energy
- loss / accuracy

이다. 이 논문은 accuracy만 재현해서는 안 되고, 최소한 `loss + time + energy + chosen schedule`을 같이 봐야 한다. `[본문][해석]`

## 구현 관점 체크리스트

아래 체크리스트는 `지금 이 저장소에서 실제로 구현을 시작한다면 무엇부터 만들 것인가`를 기준으로 썼다.  
현재는 본문 PDF까지는 확보됐지만 supplementary는 없으므로, 이 체크리스트는 `본문 충실 + appendix 일부 대체` 경로에 맞춰져 있다. `[본문][해석]`

### 1. 구현 목표 먼저 고정

- [ ] 이번 구현의 목표를 `smoke 구현`, `부분 재현`, `본문 기준 matched reproduction` 중 하나로 명시한다.
- [ ] 실험 고정 조건을 문서화한다: dataset, client 수, edge 수, local epoch, 총 cloud interval 또는 총 round, seed, time budget, energy budget.
- [ ] 구현 시작 전에 `docs/experiments/YYYY-MM-DD_HH-MM_vNN_hfl-edge-cloud/PLAN.md`를 만든다.

### 2. 최소 시스템 뼈대 만들기

- [ ] `device -> edge -> cloud`의 3계층 객체를 코드 구조로 분리한다.
- [ ] 디바이스는 `local_train()`, edge는 `edge_aggregate()`, cloud는 `cloud_aggregate()` 인터페이스를 갖게 한다.
- [ ] 디바이스와 edge의 연결관계를 명시적으로 표현한다.
- [ ] edge마다 서로 다른 device 집합을 가질 수 있게 만든다.
- [ ] `l1`, `l2`가 실제로 local/edge/cloud 주기를 제어하는지 smoke log로 확인한다.

### 3. HFL baseline 먼저 고정

- [ ] adaptive 없이 동작하는 `fixed l1 + fixed l2` baseline을 만든다.
- [ ] 본문 baseline에 맞춰 `l1=10`, `l2=10` 설정을 바로 재현할 수 있게 한다.
- [ ] fixed-HFL baseline이 MNIST 작은 subset에서 정상 수렴하는지 확인한다.
- [ ] baseline에서 round별 loss, accuracy, wall-clock time을 기록한다.

### 4. cloud interval 개념을 코드로 명시

- [ ] `cloud interval`을 코드 레벨의 1급 개념으로 둔다.
- [ ] 한 interval 안에 `여러 local update + 여러 edge aggregation + 마지막 cloud aggregation`이 들어가게 한다.
- [ ] 로그에 `interval_id`, `l1`, `l2`, `cloud_agg_trigger`를 남긴다.
- [ ] interval 경계에서만 상위 의사결정이 다시 일어나도록 분리한다.

### 5. computation / communication 모델 구현

- [ ] `T_comp = c D / f`
- [ ] `E_comp = κ c D f^2`
- [ ] `r = b log2(1 + p h / N0)`
- [ ] `T_comm = z / r`
- [ ] `E_comm = p T_comm`

를 코드에 그대로 반영한다.

- [ ] edge-to-cloud 유선 전송 시간 `z / r_i`를 모델에 넣는다.
- [ ] 전체 interval time과 device energy 공식을 본문 식에 맞춰 구현한다.

### 6. 자원 변수와 제약

- [ ] 디바이스별 `f_{i,j}` 범위를 구현한다.
- [ ] 디바이스별 `b_{i,j}`를 구현한다.
- [ ] edge별 `Σ b_{i,j} = B_i` 제약을 넣는다.
- [ ] `T <= T^r`, `E_{i,j} <= E^r_{i,j}` 검사를 interval 시작 시 수행한다.
- [ ] budget 위반 시 즉시 종료되는 경로를 구현한다.

### 7. 수렴 bound surrogate

- [ ] 본문 기준 `P1` objective는 `ε0 + ρ G(l1,l2,η)`임을 명시한다.
- [ ] 아직 `G`의 구현이 불완전하면 임시 proxy를 쓰지 말고 `blocked` 또는 `partial`로 표시한다.
- [ ] convex proof 없이 임의 surrogate를 넣고 matched reproduction이라고 부르지 않는다.

### 8. P1-RA 구현

- [ ] edge별 resource allocation 문제를 독립적으로 푼다.
- [ ] 목적함수는 본문처럼 edge time과 device energy의 weighted sum으로 둔다.
- [ ] `λ_i^T + Σ_j λ_{i,j}^E = 1` 구조를 코드에서 유지한다.
- [ ] 남은 에너지가 적은 device에 더 큰 가중이 가도록 `λ_{i,j}^E / E_{i,j}^r` 형태를 반영한다.
- [ ] convex solver 호출부를 모듈화한다.

### 9. Device / Edge / Cloud Estimation

- [ ] Device Estimation에서 `ρ_{i,j}`, `β_{i,j}`를 계산한다.
- [ ] Edge Estimation에서 `δ_{i,j}`를 계산한다.
- [ ] Cloud Estimation에서 `Δ_i`를 계산한다.
- [ ] weighted average로 `Δ, δ, ρ, β`를 얻는다.
- [ ] 추정 파라미터 업로드 경로를 model upload와 분리한다.

### 10. AHFLP controller 구현

- [ ] interval 시작 시 CPS가 현재 `Δ, δ, ρ, β`, 남은 자원, 현재 `l1,l2`를 입력으로 받게 한다.
- [ ] search range `[1, l1m]`, `[1, l2m]` 로직을 구현한다.
- [ ] `γ` 기반 탐색 범위 축소/확장 로직을 본문 식에 맞춰 구현한다.
- [ ] `φ`를 명시적 control parameter로 둔다.
- [ ] `φ` tuning sweep 실험을 바로 돌릴 수 있게 한다.

### 11. baseline 재현

- [ ] `O&R`: optimized aggregation + random resource allocation
- [ ] `F&O`: fixed aggregation + optimized resource allocation
- [ ] `F&R`: fixed aggregation + random resource allocation
- [ ] `RAF`: weak synchronization heuristic baseline

를 각각 독립 실험 경로로 만든다.

- [ ] RAF는 appendix F 없이는 세부가 부족하므로 현재 단계에선 `partial baseline`로 표시한다.

### 12. 본문 기준 실험 설정

- [ ] system: `1 CPS`, `5 EPS`
- [ ] device 수: `10, 50, 100`
- [ ] device당 sample: `1200`
- [ ] datasets: `MNIST`, `CIFAR-10`
- [ ] distributions: `Edge-IID`, `Edge-NIID`, `Device-NIID`
- [ ] models: `SVM`, `CNN-MNIST`, `CNN-CIFAR`
- [ ] optimizer: SGD
- [ ] batch size: `32`
- [ ] lr and decay를 본문 설정대로 맞춘다.

### 13. 필수 결과 로그

- [ ] interval별 `l1`, `l2`
- [ ] interval별 `Δ, δ, ρ, β`
- [ ] device별 CPU frequency
- [ ] device별 bandwidth allocation
- [ ] interval별 time / remaining time
- [ ] interval별 energy / remaining energy
- [ ] final loss
- [ ] final accuracy

### 14. 논문 충실도 점검

- [ ] SVM 실험에서 `φ` sweep 시 `l1`이 감소하는지 확인한다.
- [ ] Edge-IID에서는 `l2`가 높게 유지되는지 확인한다.
- [ ] AHFLP가 O&R, F&O, F&R, RAF보다 일관되게 좋은지 확인한다.
- [ ] CNN-CIFAR + Device-NIID에서 `N` 증가 시 성능이 좋아지는지 확인한다.
- [ ] convex theory와 non-convex 실험의 간극은 결과 문서에 명시한다.

## open questions

1. supplementary PDF와 appendix를 확보하면 `G(l1,l2,η)`의 구현과 RAF baseline을 더 정확히 맞출 수 있는가
2. CNN-MNIST와 CNN-CIFAR의 exact architecture는 reference `[2]`, `[38]`를 어느 수준까지 따라야 하는가
3. 반복 학습 횟수와 seed policy는 무엇이었는가
4. `γ`의 기본값과 `φ` 탐색 절차를 본문 외 자료에서 더 확인할 수 있는가
5. theory의 convex assumption을 non-convex 실험에 연결하는 저자 설명이 supplementary에 더 있는가

## 짧은 결론

이 논문은 HFL을 단순히 `edge를 하나 더 둔 FL`로 보지 않는다.  
대신 `집계 주기`, `계산 자원`, `통신 자원`, `남은 예산`, `데이터 이질성`, `수렴 upper bound`가 모두 얽힌 제어 문제로 본다.  
그래서 핵심 기여는 새로운 모델이 아니라, `cloud interval 단위로 주기와 자원을 다시 정하는 AHFLP control loop`를 설계한 데 있다. `[본문][해석]`
