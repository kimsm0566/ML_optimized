# PDF Source Extraction

## 메타데이터

- 작업 id: `2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud`
- source PDFs:
  - 본문: `docs/papers/2_Joint_Adaptive_Aggregation_and_Resource_Allocation_for_Hierarchical_Federated_Learning_Systems_Based_on_Edge-Cloud_Collaboration.pdf`
  - supplementary: `docs/papers/appendix.pdf` (2026-05-05 사용자 추가)
- extraction scope:
  - `Section VI`, `Table I`
  - `Figure 3`, `Figure 5`, `Figure 7`, `Table II`
  - Appendix B (Theorem 1 증명), Appendix D (Lemma 2 증명),
    Appendix E (search range 정당화), Appendix F (RAF 절차)
- extraction date: 본문 `2026-04-07 KST`, Appendix `2026-05-05 KST`
- extraction rule:
  - 이 문서는 local PDF에서 직접 읽은 사실만 적는다.
  - 해석이 필요한 항목은 `해석 메모`로 따로 표시한다.

## Section VI.A Simulation Setting

### 시스템 구성

- `1` CPS
- `5` EPSs
- device 수 `N`:
  - `10`
  - `50`
  - `100`
- device는 EPS들에 균등 배정

### 데이터셋

- `MNIST`
  - `28x28`
  - grayscale
  - training `60,000`
  - test `10,000`
- `CIFAR-10`
  - `32x32`
  - color
  - total `60,000`
  - training `50,000`
  - test `10,000`
- each device local training samples:
  - `1200`

### 데이터 분포

- `Edge-IID`
  - each device has samples of one class
  - devices within one edge cover all `10` classes
  - datasets among edges are IID
- `Edge-NIID`
  - each device has samples of one class
  - `10` devices within one edge have `5` classes
  - classes for any two edges are not the same
  - datasets among edges are non-IID
- `Device-NIID`
  - each device has samples of `10` classes
  - sample count per class randomly selected
  - used to evaluate influence of number of devices

### 모델

- `SVM`
  - dataset: `MNIST`
  - hinge loss
  - convex
- `CNN-MNIST`
  - dataset: `MNIST`
  - built same as reference `[2]`
  - sparse categorical cross-entropy
  - non-convex
- `CNN-CIFAR`
  - dataset: `CIFAR-10`
  - built same as reference `[38]`
  - sparse categorical cross-entropy
  - non-convex

### cited architecture extraction

- reference `[2]` `Communication-Efficient Learning of Deep Networks from Decentralized Data`
  - `MNIST CNN`:
    - two `5x5` convolution layers
    - first conv has `32` channels
    - second conv has `64` channels
    - each conv is followed by `2x2` max pooling
    - then fully connected layer with `512` units
    - `ReLU` activation
    - final softmax output layer
- reference `[38]` `Client Selection for Mobile Edge Computing-Assisted Hierarchical Federated Learning with Non-Independent and Identically Distributed Data`
  - `MNIST` model:
    - fully connected `(784 x 256)`
    - dropout `p = 0.5`
    - fully connected `(256 x 10)`
    - softmax
  - `CIFAR-10` model:
    - convolution filters `32`, kernel `(3, 3)`
    - max-pool `(2, 2)`
    - convolution filters `64`, kernel `(3, 3)`
    - max-pool `(2, 2)`
    - convolution filters `128`, kernel `(3, 3)`
    - max-pool `(2, 2)`
    - fully connected `(512 x 128)`
    - dropout `p = 0.5`
    - fully connected `(128 x 10)`
    - softmax
  - text note:
    - `ReLU activation is used after all fully connected layers`

### 학습 설정

- optimizer: mini-batch SGD
- batch size: `32`
- initial learning rate:
  - `SVM`: `1e-3`
  - `CNN-MNIST`: `1e-3`
  - `CNN-CIFAR`: `1e-2`
- decay:
  - `SVM`, `CNN-MNIST`는 every cloud interval exponential decay `0.995`
- local training:
  - `all local training data`에 대해 gradient를 계산하는 `1 epoch`

### 시스템 파라미터

`Table I` transcript:

| Symbol | Value | Symbol | Value |
| --- | --- | --- | --- |
| `f_{i,j}^{min}` | `[0.1, 0.5] GHz` | `f_{i,j}^{max}` | `[1, 5] GHz` |
| `p_{i,j}` | `[0.2, 0.4] W` | `d_{i,j}` | `[100, 200] m` |
| `B_i` | `60 MHz` | `N_0` | `10^-10 W` |
| `κ_{i,j}` | `10^-28` | `r_i` | `[0.5, 1] Mbps` |
| `l_1^{max}` | `10` | `l_2^{max}` | `10` |

### 추가 파라미터

- `h_{i,j} ≈ d_{i,j}^{-4}`
- `E_{i,j}^{max}`:
  - `SVM`: `[10, 20] J`
  - `CNN`: `[200, 400] J`
- `c`:
  - `SVM`: `1e-5 Gcycle`
  - `CNN-MNIST`: `1e-4 Gcycle`
  - `CNN-CIFAR`: `9e-5 Gcycle`
- `z`:
  - `SVM`: `0.25 MB`
  - `CNN-MNIST`: `2.5 MB`
  - `CNN-CIFAR`: `1.8 MB`

## Section VI.B Baselines

- `O&R`
  - optimized model aggregation frequency
  - random resource allocation
- `F&O` `[10]`
  - fixed model aggregation frequency
  - optimized resource allocation
  - `l1 = 10`, `l2 = 10`
- `F&R` `[8]`
  - fixed model aggregation frequency
  - random resource allocation
  - `l1 = 10`, `l2 = 10`
- `RAF` `[14]`
  - resource-based aggregation frequency optimization
  - weak synchronization
  - device local training frequency differs
  - edge aggregation frequency differs
  - straggler/group frequency heuristic referenced
- result aggregation:
  - average over multiple repeat learning processes with different initial model parameters
  - repeat count not stated

## Appendix Extraction

### Appendix E

- `l1` search range upper bound:
  - `min(γl1, l1max, l1', l1'')`
- rationale:
  - `γl1`:
    - initial parameter estimates may be inaccurate
    - prevents `l1` from growing too quickly
  - `l1'`:
    - time-constraint-based upper bound from boundary condition `T = T^r`
  - `l1''`:
    - energy-constraint-based upper bound when energy consumption of each device stays within budget
  - `l2` search upper bound is derived similarly
  - next-interval values are approximated with current values because CPS cannot directly know next interval `l1`, `l2`, `F`, `B`

### Appendix F

- `RAF` procedure transcript:
  - Step 1:
    - for each EPS, find max local training time over connected devices
    - for each EPS, find max local training energy over connected devices
  - Step 2:
    - compute time-based edge aggregation frequency `l1T(i, j)`
    - compute energy-based edge aggregation frequency `l1E(i, j)`
  - Step 3:
    - device-level edge aggregation frequency is `min{l1T(i, j), l1E(i, j)}`
  - Step 4:
    - use the same method to find cloud aggregation frequency for each EPS

## Target Artifact Extraction

### Figure 3

- caption:
  - `Values of l1 and l2 obtained by our proposed AHFLP w.r.t control parameter φ under edge-IID and edge-NIID data distribution.`
- setting:
  - model: `SVM`
  - `λ_i^T = 0.5` for all `i ∈ M`
  - `T_max = 60 s`
  - `N = 50`
  - `φ` varies from `10^-2` to `10^5`
- layout:
  - `1 x 2`
  - left `(a) Edge-IID`
  - right `(b) Edge-NIID`
  - line plot
  - y-axis semantics: `Value of l`
  - x-axis: `φ`, log scale
- visible trend:
  - `l1` decreases with `φ`
  - `Edge-IID`의 `l2`는 상단에 고정
  - `Edge-NIID`의 `l2`는 큰 `φ`에서 하강

### Figure 5

- caption:
  - `Loss function and classification accuracy of CNN-MNIST w.r.t control parameter φ.`
- setting:
  - model: `CNN-MNIST`
  - `λ_i^T = 0.5`
  - `T_max = 600 s`
  - `N = 50`
  - `φ` sweep
- layout:
  - `2 x 2`
  - top row: loss
  - bottom row: accuracy
  - left column: `Edge-IID`
  - right column: `Edge-NIID`
  - line plot
  - legend:
    - `AHFLP`
    - `O&R`
    - `F&O`
    - `F&R`
    - `RAF`
- source note:
  - 본문은 SVM case에서의 `φ` 관찰이 `CNN-MNIST`에도 그대로 적용된다고 기술

### Figure 7

- caption:
  - `Loss function and classification accuracy of CNN w.r.t T_max under edge-IID and edge-NIID data distribution.`
- setting:
  - model: `CNN-MNIST`
  - `T_max = 600 s, 1200 s, 1800 s`
  - `φ = 10`
  - `λ_i^T = 0.5`
  - `N = 50`
- layout:
  - `2 x 2`
  - top row: loss
  - bottom row: accuracy
  - left column: `Edge-IID`
  - right column: `Edge-NIID`
  - grouped bar chart
  - legend:
    - `AHFLP`
    - `O&R`
    - `F&O`
    - `F&R`
    - `RAF`

### Table II

- caption:
  - `PERFORMANCE OF CNN-CIFAR W.R.T N`
- setting:
  - model: `CNN-CIFAR`
  - data distribution: `Device-NIID`
  - `N = 10, 50, 100`
  - `φ = 0.1`
  - `T_max = 600`
  - `λ_i^T = 0.5`
- transcript:

| N | Metric | AHFLP | O&R | F&O | F&R | RAF |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 10 | Loss | 2.0629 | 2.1857 | 2.2175 | 2.2223 | 2.8991 |
| 10 | Accuracy | 0.4219 | 0.4201 | 0.4193 | 0.4186 | 0.3827 |
| 50 | Loss | 1.6420 | 1.6548 | 1.6526 | 1.6552 | 1.9335 |
| 50 | Accuracy | 0.4787 | 0.4758 | 0.4763 | 0.4753 | 0.4215 |
| 100 | Loss | 1.4489 | 1.5732 | 1.4587 | 1.6511 | 1.8291 |
| 100 | Accuracy | 0.4906 | 0.4838 | 0.4900 | 0.4769 | 0.4401 |

## Appendix B (Proof of Theorem 1)

원문 Eq.(48)-(52). 본문 Eq.(17)의 layout 모호함을 명확히 해결.

- 일반형 (interval q 안의 임의 시점 l):
  ```
  G(l, η) = H(l − (q−1)l1·l2, Δ, η)
          + H(l − ((q−1)l2 + P(l) − 1)·l1, δ, η)
          + ((l1/2)·P²(l) + P(l) − 2) · H(l1, δ, η)
  ```
  with `P(x) = ⌈x/l1 − (q−1)l2⌉`.
- cloud-aggregation 시점 `l = q·l1·l2`에서 `P = l2`이고 두 번째/세 번째 항이 합쳐져
  본문 Eq.(17)이 됨:
  ```
  G(l1·l2, η) = H(l1·l2, Δ, η) + [1 + (l1/2)·l2² + l2 − 2] · H(l1, δ, η)
  ```
- 따라서 본문 Eq.(17)의 OCR 모호함 (`(1+l1/2)^l2` vs 다항식)은 **다항식**으로 확정.
- `H` 정의 (Eq.50):  `H(x, y, η) = (y/β)·((ηβ + 1)^x − 1) − η·y·x`
- 구현: `src/hfl/convergence.py` `G(l1, l2, ...)`, `H(x, y, ...)`

## Appendix D (Proof of Lemma 2)

원문 Eq.(54)-(58). 본문 Eq.(20)-(21) ε0 정당화.

- ε0 closed form (Eq.55):
  ```
  ε0 = (1 + √(1 + 4·η·φ·ρ·G(l1, l2, η))) / (2·l1·l2·η·φ)
  ```
- 결론 (Eq.58):
  ```
  F(w^q) − F(w*) ≤ ε0 + ρ·G(l1, l2, η)
  ```
- 구현: `src/hfl/convergence.py` `epsilon_zero(...)`, `compute_p1_objective(...)`

## Appendix E (Explanation of Search Range)

본문 Eq.(42)-(45)의 boundary 도출 근거. 핵심 텍스트:

- l1 search range upper bound는 `min(γ·l1, l1max, l1', l1'')`
- `l1'`: time constraint boundary (`T = T^r`)에서 도출 (Eq.42)
- `l1''`: device 별 energy budget이 정확히 한계에 닿는다는 가정에서 도출 (Eq.43)
- next-interval `(l1, l2, F, B)`은 CPS가 미리 알 수 없으므로 **현재 값으로 근사**
- l2 search range도 같은 절차로 (Eq.44, Eq.45) 도출
- 구현: `src/controllers/adaptive.py` `appendix_e_search_bounds(...)`

## Appendix F (RAF Procedure)

Yang et al. [14]의 RAF 본문 Step 1-4 verbatim:

- Step 1 (per-edge straggler):
  ```
  T^{l1}_i = max_j ( T^comp_{i,j} + T^comm_{i,j} )
  E^{l1}_i = max_j ( E^comp_{i,j} + E^comm_{i,j} )
  ```
- Step 2 (per-device 시간/에너지 기반 frequency):
  ```
  l1T(i, j) = ⌊ ( T^{l1}_i − T^comm_{i,j} ) / T^comp_{i,j} ⌋
  l1E(i, j) = ⌊ ( E^{l1}_i − E^comm_{i,j} ) / E^comp_{i,j} ⌋
  ```
- Step 3 (binding constraint 선택):
  ```
  l1_{i,j} = min{ l1T(i, j), l1E(i, j) }
  ```
- Step 4: 같은 절차로 EPS 단위 cloud aggregation frequency `l2_i`를 도출.
  EPS 에너지는 본문 Eq.(10) footnote로 무시하므로, 구현은 device round의
  per-edge max time/energy를 EPS-level "single round" 비용으로 사용.
- 구현: `src/controllers/raf.py` `compute_raf_schedule(...)`

## 해석 메모

- `Figure 3`, `Figure 5`, `Figure 7`, `Table II` 재현은 이제 target setup이 source-backed 상태다.
- Appendix B/D/E/F가 모두 도착해 본문 + supplementary 기준으로 식 매핑이 닫혔다.
- 아직 source-backed가 아닌 부분:
  - repeat count, seed policy, preprocessing detail (본문 미기재)
