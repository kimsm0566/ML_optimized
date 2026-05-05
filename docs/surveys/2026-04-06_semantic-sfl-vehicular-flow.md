# Semantic Communication + Split Federated Learning in Vehicular Networks 연구 흐름

## 개요

이 문서는 `Semantic Communication-Enhanced U-Shaped Split Federated Learning With Adaptive Compression for Vehicular Networks`를 이해하기 위해, 그 앞단의 연구 흐름을 시간순으로 정리한 짧은 survey note다.  
표를 늘어놓기보다, "무엇이 문제였고 다음 논문이 무엇을 고쳤는가"라는 흐름으로 읽히도록 구성했다.

## 핵심 질문

이 흐름 전체를 관통하는 질문은 하나다.

`차량 환경처럼 통신이 불안정하고 자원이 제한된 분산학습에서, 성능을 유지하면서 통신량을 어떻게 줄일 것인가?`

이 질문에 대한 답이 단계적으로 바뀌어 왔다.

## 1. 출발점: 데이터를 안 보내는 FL

FL은 원시 데이터를 서버로 모으지 않는다는 점에서 출발했다. 하지만 차량 단말 입장에서는 여전히 계산 부담이 크고, 모델 업데이트 자체가 커서 통신량이 무겁다.  
즉, `raw data transmission` 문제는 줄였지만 `model update transmission` 문제는 남았다.

## 2. 다음 단계: 모델을 나누는 SL과 SFL

SL은 모델을 클라이언트와 서버 사이에 나누어 단말 계산을 줄였다. 대신 중간 activation을 자주 보내야 했고, 여러 클라이언트가 순차적으로 엮이면서 학습 속도와 운영 복잡성이 문제가 되었다.

이 흐름에서 `SplitFed`가 중요한 기준점이다. FL의 병렬성에 SL의 모델 분할을 결합해 SFL 계열의 대표적인 출발점이 되었다.  
문제는 여기서 끝나지 않았다. 파라미터 대신 intermediate feature를 보내게 되면서, 통신 병목의 모양만 바뀐 셈이 되었기 때문이다.

## 3. 차량 환경으로 오면 문제가 더 까다로워진다

차량 네트워크에서는 채널이 빠르게 흔들리고, 자원은 제한적이며, 데이터와 라벨의 위치가 항상 같지도 않다. 그래서 일반 SFL을 그대로 쓰기 어렵다.

이 시기 연구들은 두 방향으로 갈라진다.

1. `privacy-aware split learning`
2. `resource-aware split learning`

첫 번째 방향에서는 data privacy뿐 아니라 label privacy까지 구조적으로 다루려는 시도가 나온다.  
두 번째 방향에서는 split point, bandwidth, computation allocation을 함께 최적화하는 연구가 등장한다.

## 4. 별도 축에서 자라난 semantic communication

동시에 통신 분야에서는 Deep JSCC 이후 semantic communication이 커졌다. 여기서 핵심 발상은 간단하다.

`모든 비트를 정확히 보내는 대신, 작업에 필요한 의미만 보내자.`

이 관점은 이미지 전송에서 특히 강했다. 낮은 SNR이나 제한된 bandwidth에서도 task-relevant representation을 직접 보내는 방식이 유리하다는 결과가 이어졌고, 2023년에는 채널 상태와 콘텐츠에 따라 code rate를 바꾸는 adaptive deep coding 같은 연구도 나왔다.

즉, semantic communication 축은 `무엇을 보낼까`와 `얼마나 보낼까`를 동시에 다시 묻기 시작했다.

## 5. 두 흐름이 만나기 시작한 시점

그 다음 자연스러운 결합은 이렇다.

`SFL은 intermediate feature를 보내야 한다.`
`semantic communication은 task-relevant feature만 보내는 데 강하다.`
`그렇다면 SFL의 intermediate feature를 semantic하게 압축하면 되지 않을까?`

2024년과 2025년 무렵에는 semantic communication 모델을 FL로 학습시키거나, task-oriented semantic communication 자체를 hybrid FL로 돌리려는 연구가 나온다. 이 시점부터 semantic communication은 단순 전송기술이 아니라 `distributed learning system component`로 들어오기 시작한다.

## 6. 차량 SFL 쪽에서의 구체화

차량 split learning 쪽에서는 `모델 분할점`, `자원할당`, `semantic-aware compression`이 점점 하나의 묶음으로 다뤄진다.

특히 2025년 `Model Partition and Resource Allocation for Split Learning in Vehicular Edge Networks`는 U-SFL과 semantic-aware auto-encoder를 함께 이야기한다.  
여기서는 이미 다음 질문이 드러난다.

`어디서 자를 것인가?`
`무엇을 보낼 것인가?`
`자원을 어떻게 배분할 것인가?`

SC-USFL은 바로 이 질문들 중 `무엇을 보낼 것인가`와 `얼마나 압축할 것인가`를 더 전면화한 형태로 이해할 수 있다.

## 7. SC-USFL의 위치

SC-USFL의 의미는 새로운 블록 하나를 추가했다는 데만 있지 않다.  
이 논문은 세 흐름을 하나로 묶는다.

1. `U-shaped split`으로 label privacy를 구조적으로 확보한다.
2. `semantic communication module`로 uplink feature를 task-oriented하게 압축한다.
3. `NSM`으로 채널 상태에 따라 compression ratio를 바꾼다.

즉, SC-USFL은 `privacy-aware architecture + semantic representation + adaptive control`의 결합이다.

## 지금 보이는 핵심 트렌드 4개

### 트렌드 1. 파라미터 전달에서 intermediate feature 전달로

초기에는 모델 업데이트 자체가 통신의 주체였지만, split 계열이 커지면서 중간 feature가 주요 통신 객체가 되었다. 문제도 같이 이동했다.

### 트렌드 2. bit fidelity에서 task relevance로

semantic communication은 전송 목표를 "원본 복원"에서 "작업 수행에 필요한 의미 보존"으로 바꿨다. 이 변화가 SFL과 결합되기 시작했다.

### 트렌드 3. 고정 압축에서 적응형 압축으로

채널 상태가 흔들리는 환경에서는 고정 compression ratio가 비효율적이다. adaptive compression, channel-aware control, resource allocation이 점점 중심 문제로 올라온다.

### 트렌드 4. privacy를 사후 보호가 아니라 구조로 내장

단순히 데이터를 안 보내는 수준을 넘어, label이 어디서 계산되는지까지 포함해 privacy를 아키텍처 차원에서 설계하려는 흐름이 강해졌다.

## 아직 남아 있는 공백

1. 대부분의 논문은 비교우위는 잘 보이지만, 실제 고속 이동 환경의 CSI 오차까지 충분히 다루지 못한다.
2. privacy는 구조적으로 설명되지만 formal guarantee나 공격 기반 검증은 아직 약한 경우가 많다.
3. visual task 중심이 강하고, multimodal vehicular intelligence로 가면 문제가 훨씬 어려워진다.
4. adaptive policy가 discrete action 수준에 머무는 경우가 많아, 연속적이고 안정적인 rate control은 더 연구가 필요하다.
5. communication cost, latency, energy, accuracy를 동시에 최적화하는 통합 벤치마크는 아직 부족하다.

## 정리

이 분야의 흐름은 단순히 `FL 다음에 semantic communication`이 아니다.  
더 정확히는 다음과 같이 읽는 편이 낫다.

`분산학습의 privacy 문제`
-> `split learning의 계산/구조 문제`
-> `SFL의 intermediate feature 통신 병목`
-> `semantic communication의 task-oriented 압축`
-> `vehicular 환경의 적응형 제어 필요`
-> `SC-USFL`

그래서 SC-USFL은 하나의 isolated paper라기보다,  
`vehicular split learning`과 `semantic communication`이 실제로 만나는 지점을 보여주는 사례로 보는 것이 적절하다.

## 참고한 대표 출처

1. SplitFed: [10.1609/aaai.v36i8.20825](https://doi.org/10.1609/aaai.v36i8.20825)
2. Deep JSCC: [10.1109/TCCN.2019.2919300](https://doi.org/10.1109/TCCN.2019.2919300)
3. Predictive and Adaptive Deep Coding: [10.1109/TWC.2023.3234408](https://doi.org/10.1109/TWC.2023.3234408)
4. Federated Split Learning With Data and Label Privacy Preservation in Vehicular Networks: [10.1109/TVT.2023.3304176](https://doi.org/10.1109/TVT.2023.3304176)
5. An Efficient Federated Learning Framework for Training Semantic Communication Systems: [10.1109/TVT.2024.3401140](https://doi.org/10.1109/TVT.2024.3401140)
6. Joint Optimization of Model Partition and Resource Allocation for Split Federated Learning Over Vehicular Edge Networks: [10.1109/TVT.2024.3399011](https://doi.org/10.1109/TVT.2024.3399011)
7. Model Partition and Resource Allocation for Split Learning in Vehicular Edge Networks: [10.1109/TITS.2025.3554247](https://doi.org/10.1109/TITS.2025.3554247)
8. A Hybrid Federated Learning Framework for Task-Oriented Semantic Communication: [10.1109/JIOT.2025.3553504](https://doi.org/10.1109/JIOT.2025.3553504)
9. SC-USFL case study: [arXiv 2603.04936](https://arxiv.org/abs/2603.04936)
10. TWC 2026 target paper metadata: [OpenAlex](https://openalex.org/W7128607433)
