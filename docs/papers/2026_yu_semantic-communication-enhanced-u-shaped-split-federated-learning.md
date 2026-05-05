# Semantic Communication-Enhanced U-Shaped Split Federated Learning With Adaptive Compression for Vehicular Networks

## citation

Lu Yu, Zheng Chang, "Semantic Communication-Enhanced U-Shaped Split Federated Learning With Adaptive Compression for Vehicular Networks," *IEEE Transactions on Wireless Communications*, vol. 25, pp. 11609-11623, 2026.

- DOI: [10.1109/TWC.2026.3660781](https://doi.org/10.1109/TWC.2026.3660781)
- IEEE Xplore: [document 11391517](https://ieeexplore.ieee.org/document/11391517/)
- 정리 일자: 2026-04-06

## links

- 타깃 논문 메타데이터: [Crossref](https://api.crossref.org/works/10.1109/TWC.2026.3660781)
- 타깃 논문 초록 복원 메타데이터: [OpenAlex](https://openalex.org/W7128607433)
- 구조와 실험을 보강하는 보조 논문: [arXiv 2603.04936](https://arxiv.org/abs/2603.04936)
- 초기 버전 메타데이터: [ISPA 2025 SC-USFL](https://doi.org/10.1109/ISPA67752.2025.00021)
- 이 논문이 놓인 흐름 요약: [semantic-sfl-vehicular-flow.md](/home/sunmin/codex_setting2/docs/surveys/2026-04-06_semantic-sfl-vehicular-flow.md)

## 읽기 전 메모

이 문서는 영어 bullet 나열 대신, 큰 그림부터 설명하는 한글 메모로 다시 정리했다.  
또한 [`agent-harness`](https://github.com/kmj02dev/agent-harness)의 `Survey Mode`, `Teaching Mode`, `Writing Mode` 문서를 참고해 다음 원칙으로 재구성했다.

1. 큰 그림을 먼저 설명한다.
2. 이 논문이 어떤 연구 흐름 위에 서 있는지 먼저 잡는다.
3. 논문 저자 주장과 내가 보조 자료를 바탕으로 해석한 부분을 분리한다.
4. 읽는 목적이 "이해"인 만큼 구현 시사점까지 연결한다.

증거 표시는 다음처럼 쓴다.

- `[TWC-초록]`: 타깃 TWC 논문 초록에서 직접 확인한 내용
- `[보조논문]`: 같은 주제의 보조 논문이나 관련 선행연구에서 확인한 내용
- `[보조논문-소스]`: 보조 논문의 arXiv 소스나 figure 주석에서 확인한 내용
- `[해석]`: 위 자료들을 바탕으로 한 정리나 추론

## 한 줄 요약

이 논문은 `차량 네트워크용 U-shaped split federated learning`에 `semantic communication 기반 특징 압축`과 `채널 상태에 따른 adaptive compression`을 붙여, 정확도를 크게 무너뜨리지 않으면서 통신부담을 낮추려는 시도다. 핵심은 "어떤 정보를 보내느냐"를 바꾸는 데 있다. `[TWC-초록][보조논문][해석]`

## 왜 이 논문이 나왔는가

차량 네트워크에서 학습을 돌릴 때 가장 먼저 부딪히는 문제는 두 가지다. 하나는 프라이버시이고, 다른 하나는 통신비용이다.  
FL은 원시 데이터를 모으지 않아 프라이버시에 유리하지만, 차량 단말이 무거운 학습을 떠안아야 하고 큰 모델 업데이트를 반복 전송해야 한다. `[TWC-초록][보조논문]`

그래서 SL, SFL 같은 구조가 나왔다. 이들은 모델을 나누어 단말 계산 부담을 줄여주지만, 대신 중간 feature를 자주 주고받아야 한다. 차량 환경처럼 대역폭이 좁고 채널이 빠르게 흔들리는 환경에서는 이 중간 feature 전송이 새로운 병목이 된다. `[보조논문]`

이 논문은 바로 그 지점에 집중한다.  
"중간 feature를 그냥 다 보내지 말고, 작업에 필요한 의미만 압축해서 보내자. 그리고 채널이 나빠지면 압축률도 바꾸자." 이것이 SC-USFL의 출발점이다. `[TWC-초록][해석]`

## 연구 흐름 속에서 보면

이 논문은 갑자기 튀어나온 아이디어가 아니라, 대략 아래 흐름의 뒤쪽에 놓인다.

1. `FL`은 데이터를 안 보내는 대신 모델 파라미터를 주고받는다. 프라이버시에는 유리하지만 단말 계산량과 통신량이 부담이 된다. `[보조논문]`
2. `SL`은 모델을 쪼개 단말 계산을 줄였지만, 여러 클라이언트가 순차적으로 얽히는 학습 구조와 중간 feature 전송 부담이 생겼다. `[보조논문]`
3. `SplitFed`는 FL의 병렬성 + SL의 분할 아이디어를 합치며 `SFL`의 대표적인 출발점이 되었다. 2020년 arXiv, 2022년 AAAI 버전이 잘 알려진 기준점이다. `[보조논문]`
4. 차량 네트워크 문맥에서는 단순한 SFL만으로는 부족했다. 데이터와 라벨이 분리되어 있거나, 라벨 자체도 민감한 경우가 있어서 `data privacy`뿐 아니라 `label privacy`를 구조적으로 보장하려는 연구가 이어졌다. `[보조논문]`
5. 한편 통신 쪽에서는 `Deep JSCC` 계열이 등장하면서, 비트 정확도보다 작업 의미를 더 잘 보존하는 방향의 semantic communication 연구가 커졌다. 낮은 SNR에서도 강건하고 cliff effect가 약하다는 점이 매력으로 작동했다. `[보조논문]`
6. 그 다음 단계로는 semantic communication 자체를 분산 환경에서 어떻게 학습할지, 또는 채널 상태와 압축률을 어떻게 적응적으로 맞출지가 연구되었다. 2023년 adaptive deep coding, 2024년 semantic communication용 FL, 2025년 task-oriented semantic communication용 hybrid FL이 이 축에 있다. `[보조논문]`
7. 차량 SFL 쪽에서는 2024년 `모델 분할점 + 자원할당` 최적화, 2025년 `U-SFL + semantic-aware auto-encoder` 같은 연구가 나오면서, 단순히 모델을 나누는 수준을 넘어 "어디서 자를지, 무엇을 보낼지, 얼마나 보낼지"가 핵심 문제로 올라왔다. `[보조논문]`
8. 이 논문 SC-USFL은 그 흐름 위에서, `U-shaped privacy-aware split 구조`와 `semantic feature 압축`, 그리고 `NSM 기반 adaptive compression`을 한데 묶어 차량 환경에 맞춘 형태라고 볼 수 있다. `[TWC-초록][보조논문][해석]`

즉, 이 논문의 위치를 한 문장으로 정리하면 이렇다.  
`SFL의 통신 병목을 semantic communication으로 줄이고, U-shaped 구조로 label privacy를 잡고, 차량 채널의 변동성은 adaptive compression으로 견디려는 논문`이다. `[해석]`

## 이 논문의 핵심 아이디어

아래 메소드 설명은 타깃 TWC 논문 초록에서 직접 확인되는 내용 위에, 같은 저자 라인의 2026 arXiv case study가 제공하는 구조 설명을 덧대어 정리한 것이다.  
즉, 큰 방향은 `[TWC-초록]`, 세부 동작은 주로 `[보조논문]` 기반이고, 일부 더 미세한 동작 설명은 `[보조논문-소스]`에 기대고 있다.

### 1. U-shaped split

보조 논문 설명에 따르면, U-shaped split은 모델의 앞부분(head)과 뒷부분(tail)을 차량 쪽에 두고, 가운데 body를 서버 쪽에 둔다. 이렇게 하면 손실 계산과 라벨 사용이 차량 쪽에 남아 있으므로 label privacy에 유리하다. `[보조논문]`

이 구조를 역할별로 나누어 보면 다음과 같다.

- `head`: 차량이 가진 원시 입력을 받아 초기 feature map으로 바꾼다.
- `body`: 계산량이 큰 중간 backbone 역할을 서버가 맡는다.
- `tail`: 최종 분류와 loss 계산을 차량에서 수행한다.

이렇게 보면 U-shape은 단순한 privacy 장치가 아니라, `어디서 무엇을 계산하고 어디에서 무엇을 보내는가`를 정하는 골격이다. semantic communication module은 바로 `차량 head -> 서버 body`로 올라가는 uplink 중간 feature를 압축하는 데 붙는다. `[보조논문][해석]`

중요한 점은 gradient 경로도 이 구조를 따른다는 것이다. forward는 `head -> uplink transmission -> body -> downlink -> tail` 순서로 흘러가고, backward는 tail에서 계산된 오차가 다시 head 방향으로 돌아간다. 다만 라벨 그 자체는 차량 밖으로 나가지 않는다. `[보조논문][해석]`

파라미터 업데이트 관점에서 보면 이 구조는 세 층위로 나뉜다. `[보조논문][해석]`

- 차량은 자신의 `head`와 `tail`을 이용해 로컬 loss를 계산한다.
- 서버는 여러 차량이 보내온 복원 feature를 받아 `body`를 수행한다.
- 보조 논문 본문은 `ES aggregating body module updates`를 명시하므로, 적어도 body 쪽은 서버 중심의 집계 대상이라고 읽을 수 있다.

즉, 메소드의 계산 책임은 `입력과 라벨은 차량`, `무거운 중간 backbone은 서버`, `uplink 병목 완화는 SCM`으로 분담된다고 보는 편이 가장 정확하다. `[보조논문][해석]`

### 2. Semantic communication module

타깃 초록은 semantic encoder/decoder와 channel encoder/decoder로 이 모듈이 구성된다고 말한다. 목적은 원 feature를 비트 정확하게 재현하는 것이 아니라, 분류 작업에 필요한 feature만 남겨서 보내는 것이다. `[TWC-초록]`

보조 논문은 이 부분을 Deep JSCC 스타일로 설명한다. 즉, feature를 채널 잡음까지 고려한 표현으로 바꾸어 보내고, 서버는 이를 복원해 body에 넣는다. `[보조논문]`

구성요소를 풀어서 쓰면 메소드는 다음 네 블록으로 보인다.

- `SE (Semantic Encoder)`: head가 만든 feature map에서 작업에 중요한 정보만 남기도록 semantic vector를 만든다.
- `CE (Channel Encoder)`: semantic vector를 실제 무선 채널에 실어 보낼 수 있는 analog symbol 형태로 바꾼다.
- `CD (Channel Decoder)`: 잡음이 섞인 수신 신호를 다시 semantic 복원 단계로 넘길 수 있는 표현으로 되돌린다.
- `SD (Semantic Decoder)`: 서버 body가 처리할 수 있는 feature map 형태로 복원한다.

여기서 중요한 것은 이 모듈이 `원본 feature의 정확한 복사본`을 목표로 하지 않는다는 점이다. 대신 `서버 body가 분류를 계속 수행하는 데 필요한 의미`가 살아 있으면 충분하다는 관점에 가깝다. `[TWC-초록][보조논문][해석]`

이 차이가 일반 SFL과의 가장 큰 메소드 차이다. 일반 SFL은 head 출력 feature를 거의 직접 전송하지만, SC-USFL은 그 feature를 한 번 더 `semantic bottleneck`에 통과시켜 차원을 줄이고 채널 친화적으로 바꾼다. `[보조논문][해석]`

또 하나 중요한 점은 보조 논문 기준으로 이 SCM이 특히 `uplink` 최적화에 초점을 둔다는 것이다. 즉, 가장 큰 병목으로 보는 구간은 차량에서 서버로 올라가는 중간 feature 경로다. `[보조논문]`

여기서 경로를 더 정확히 쓰면 다음과 같다. `[보조논문][보조논문-소스]`

- semantic stage가 들어가는 구간: `head output -> SE -> CE -> wireless uplink -> CD -> SD -> body input`
- semantic stage가 없는 구간: `body output -> downlink -> tail input`

즉, 현재 설계는 `양방향 전체`를 semantic communication으로 바꾸는 것이 아니라, 병목이 더 심한 `uplink path만 선택적으로 semanticize`하는 구조에 가깝다. 이것이 구현 복잡도를 낮추면서도 효과를 크게 얻으려는 현실적 선택으로 보인다. `[보조논문-소스][해석]`

또한 보조 논문 소스 주석에는 SCM pre-training이 `specific downstream AI task`를 위한 `composite loss function`에 의해 유도된다고 적혀 있다. 다만 현재 확보한 본문 텍스트만으로는 정확한 수식 형태를 복원할 수 없다. 따라서 안전하게 말할 수 있는 범위는, SCM이 단순 reconstruction-only 모듈이라기보다 `downstream task alignment`를 염두에 둔 사전학습 모듈이라는 점까지다. `[보조논문-소스][해석]`

### 3. Adaptive compression

이 논문 제목과 초록에서 가장 중요한 추가 포인트는 `adaptive compression`이다. NSM이 실시간 네트워크 조건을 보고 compression ratio를 바꾸어, 통신 효율과 정확도 사이의 균형을 맞춘다. `[TWC-초록]`

보조 논문 설명을 따르면 NSM은 SNR이나 fading 같은 채널 상태를 관찰하고, 그 정보를 semantic encoding 쪽으로 되돌려 보낸다. 그러면 SE는 미리 정한 compression ratio 후보 중 현재 채널에 더 맞는 비율을 고른다. `[보조논문]`

이 제어 루프를 직관적으로 보면 아래와 같다.

1. 채널 상태가 좋다.
2. NSM이 이를 감지한다.
3. SE가 덜 공격적인 압축을 선택한다.
4. 더 많은 semantic information이 전달되어 정확도 손실을 줄일 수 있다.

반대로 채널 상태가 나쁘면 더 강한 압축을 걸어 전송 가능성과 지연 측면을 챙기는 방향으로 움직인다. `[해석]`

즉, 이 논문은 semantic communication을 "정적 압축기"가 아니라 "채널 적응형 압축기"로 다루려는 시도라고 보는 편이 맞다. `[해석]`

보조 논문은 이 adaptive policy가 현재는 연속 제어가 아니라 `정해진 CR 집합 중 선택`에 가깝다고 밝힌다. 그래서 구현 난도는 낮지만, 제어는 coarse-grained하다. `[보조논문]`

NSM이 실제로 바꾸는 것은 전체 학습 구조가 아니라 `semantic encoding 강도`라고 보는 편이 좋다. 다시 말해, head/body/tail의 위치를 바꾸거나 split point를 실시간으로 옮기는 것이 아니라, 이미 정해진 split 구조 위에서 `SE가 얼마나 강하게 압축할지`를 조절하는 controller에 가깝다. `[보조논문][해석]`

## 메소드의 학습 스케줄

이 논문 메소드는 사실상 한 번에 end-to-end로 학습되는 구조라기보다, `두 단계 파이프라인`으로 이해하는 편이 정확하다. `[보조논문][보조논문-소스][해석]`

### 1. Stage A: SCM 사전학습

먼저 semantic communication module 자체를 따로 학습한다.

- SE, CE, CD, SD를 하나의 autoencoder처럼 묶는다.
- 중간에 simulated wireless channel을 넣는다.
- 보조 논문 본문 기준으로 AWGN 환경에서 pre-train한다.
- 목적은 head 쪽 intermediate feature가 채널을 지나도 body가 사용할 수 있는 형태로 복원되게 만드는 것이다.

이 단계의 의미는 `통신 인터페이스를 먼저 안정화`하는 데 있다. `[보조논문][해석]`

### 2. Stage B: SC-USFL 분산학습

그 다음 분산학습 단계에서는 SCM을 고정한 채 U-shaped split learning을 수행한다.

- 차량은 head와 tail을 사용한다.
- 서버는 body를 사용한다.
- uplink 중간 feature는 이미 학습된 SCM을 통과한다.
- NSM은 현재 채널을 보고 compression ratio를 정한다.
- 여러 차량은 병렬로 참여하고, 서버는 body 쪽 업데이트를 집계한다.

즉, Stage B에서는 communication module 자체를 계속 배우기보다, `고정된 semantic 통신 경로 위에서 split learning을 수행`하는 것이 핵심이다. `[보조논문][보조논문-소스][해석]`

## 메소드를 단계별로 보면

### 1. 한 라운드의 forward path

한 번의 round에서 데이터가 흐르는 순서를 그대로 쓰면 다음과 같다. `[보조논문]`

1. 차량은 자신의 입력 데이터를 `head`에 통과시켜 intermediate feature map을 만든다.
2. 이 feature map은 `SE`로 들어가 semantic vector로 압축된다.
3. 압축된 semantic vector는 `CE`를 거쳐 무선 전송용 symbol이 된다.
4. 채널을 지나며 잡음이나 fading이 섞인다.
5. 서버는 수신 신호를 `CD -> SD` 순으로 복원한다.
6. 복원된 feature를 서버 `body`가 처리한다.
7. body의 출력은 다시 차량 쪽으로 내려간다.
8. 차량의 `tail`이 이를 받아 최종 예측과 loss 계산을 수행한다.

이 순서를 보면 SC-USFL은 사실상 `split learning graph` 안에 `semantic communication subgraph`를 삽입한 형태라고 이해할 수 있다. `[해석]`

여기서 중요한 구현 포인트는 `semantic bottleneck이 head와 body 사이에만 들어간다`는 점이다. 따라서 body가 받는 입력은 원래 head feature가 아니라, `semantic compression + channel impairment + semantic reconstruction`을 거친 feature다. 다시 말해 서버 body는 항상 약간의 semantic distortion이 있는 표현을 입력으로 받는다. `[보조논문][해석]`

### 2. backward path와 학습 위치

이 구조에서는 loss 계산이 차량 쪽 tail에서 일어나므로 label은 로컬에 머문다. backward 시에는 tail에서 계산된 gradient가 다시 body와 head 쪽으로 전달된다. `[보조논문]`

다만 보조 논문에 따르면 SCM 자체는 분산학습 중 함께 업데이트되는 핵심 학습대상이 아니라, 사전학습 후 freeze된 모듈로 취급된다. 즉, 학습의 중심은 head, body, tail 쪽에 남기고, SCM은 통신 경로를 안정적으로 만들어 주는 고정 인터페이스처럼 사용한다. `[보조논문][해석]`

이 점은 메소드 이해에서 매우 중요하다.  
SC-USFL은 "semantic module도 같이 최적화하는 완전 공동학습"보다는, `semanticized channel을 포함한 split learning`에 더 가깝다. 즉, semantic communication은 이 시스템에서 주연 학습대상이라기보다 `학습 환경을 규정하는 고정 경로` 역할을 한다. `[해석]`

### 3. 왜 SCM을 사전학습하고 freeze하는가

이 부분은 메소드 설계에서 매우 중요하다. 보조 논문은 SCM을 `AWGN 채널 아래 autoencoder 형태`로 미리 학습한 뒤, SC-USFL 분산학습 단계에서는 파라미터를 고정한다고 설명한다. `[보조논문]`

이 선택에는 두 가지 이유가 있다.

첫째, SCM까지 함께 업데이트하려면 통신 모듈의 gradient도 무선 uplink를 통해 교환해야 할 수 있는데, 그러면 애초에 줄이고 싶었던 통신비용이 다시 커질 수 있다. `[보조논문][해석]`

둘째, 채널 잡음이 있는 상태에서 communication module까지 end-to-end로 계속 흔들리면 분산학습이 불안정해질 수 있다. 먼저 SCM을 고정해두면, 나머지 split learning 부분은 비교적 안정된 feature interface 위에서 학습할 수 있다. `[보조논문][해석]`

즉, 이 논문 메소드는 `semantic communication`을 학습과 통신의 모든 문제를 한 번에 푸는 블록으로 보지 않고, 먼저 잘 학습된 통신 인터페이스로 만든 뒤 상위 학습 시스템에 끼워 넣는 접근에 가깝다. `[해석]`

셋째 이유도 생각해볼 수 있다. SCM을 고정하면 실험에서 `통신 표현의 질`과 `split learning 자체의 학습 효과`를 어느 정도 분리해서 볼 수 있다. 즉, 논문 저자 입장에서는 adaptive compression이나 split topology 효과를 보기 쉬워진다. 이 부분은 명시적 저자 주장이라기보다 메소드 상 자연스러운 해석이다. `[해석]`

### 4. 왜 shallow split과 semantic compression을 같이 쓰는가

보조 논문은 shallow split을 써서 차량 단의 에너지 부담을 줄인다고 설명한다. 하지만 shallow split은 대체로 전송해야 할 중간 feature가 커질 수 있어 통신에는 불리하다. `[보조논문]`

여기서 semantic compression이 보완 역할을 한다.  
즉, `shallow split으로 계산 부담을 줄이고`, 그 때문에 커진 `중간 feature 전송 부담은 SCM으로 다시 줄이는` 조합이다. `[해석]`

이 점 때문에 SC-USFL 메소드는 단순 압축 논문이 아니라 `split point 선택 철학`까지 포함한 설계로 읽는 것이 맞다. `[해석]`

반대로 말하면, 이 메소드는 split이 깊을 때의 장점을 그대로 가져가는 방법이 아니다.  
`덜 계산하고 더 보내야 하는 shallow split의 약점`을 semantic compression으로 보완하는 쪽에 가깝다. 따라서 이 방법의 설계 철학은 "서버로 더 많이 넘겨서 정확도를 높이고, 통신은 semanticization으로 버틴다"는 식으로 요약할 수 있다. `[해석]`

### 5. 이 메소드가 만드는 trade-off

이 메소드의 중심 trade-off는 명확하다.

- 덜 압축하면 정확도에는 유리하지만 통신량과 지연이 커질 수 있다.
- 더 압축하면 통신에는 유리하지만 semantic distortion이 커져 downstream task 성능이 떨어질 수 있다.

보조 논문은 이 현상을 PSNR과 task loss 변화로 설명한다. 따라서 NSM의 역할은 단순한 모니터링이 아니라, 사실상 `현재 채널 상태에서 어느 쪽 손해를 더 감수할지 결정하는 controller`에 가깝다. `[보조논문][해석]`

이 trade-off는 세 수준에서 동시에 나타난다. `[해석]`

- `통신 수준`: 더 적은 symbol을 보내면 latency와 overhead가 줄어든다.
- `표현 수준`: 더 강한 압축은 semantic distortion을 키운다.
- `학습 수준`: distortion이 커지면 body와 tail이 받는 표현 품질이 떨어져 task loss가 커질 수 있다.

즉, compression ratio는 단순한 통신 파라미터가 아니라, 표현 품질과 최종 학습성능까지 연결되는 `cross-layer control knob`라고 보는 편이 맞다. `[해석]`

## 메소드를 한 문장으로 다시 요약하면

SC-USFL은 `head-body-tail`로 나뉜 U-shaped split learning 구조 위에, `head 출력 feature를 semantic하게 압축해서 uplink로 보내는 SCM`과 `채널 상태에 맞춰 압축률을 바꾸는 NSM`을 얹은 방법이다.  
즉, 이 메소드의 본질은 `모델 분할`과 `의미 기반 통신`과 `적응형 제어`를 하나의 학습 루프로 결합하는 데 있다. `[TWC-초록][보조논문][해석]`

## 실험에서 무엇을 보였는가

타깃 논문 초록에서 직접 확인되는 부분은 다음 세 가지다.

1. 데이터셋은 CIFAR10이다. `[TWC-초록]`
2. 채널은 AWGN과 Rayleigh fading을 모두 본다. `[TWC-초록]`
3. 목표는 communication overhead와 classification accuracy 사이 trade-off를 잘 관리하는 것이다. `[TWC-초록]`

보조 arXiv 논문까지 포함하면, 실험은 대체로 다음 구성을 가진다. 다만 이 세부값이 journal 버전과 완전히 동일하다고 단정할 수는 없다.

- 차량 쪽은 ResNet-50 기반 head와 local tail
- 서버 쪽은 ViT-B/16 body
- SCM은 AWGN에서 사전학습한 뒤 분산 학습 중에는 freeze
- 비교군은 FL, SFL, USFL, centralized, local
- round는 200, local epoch는 3, batch size는 64, optimizer는 Adam, learning rate는 `1e-4`
- compression ratio 후보는 `1/3`, `1/6`, `1/8`, `1/12`
- metric은 accuracy, loss, latency, task success probability `[보조논문]`

읽는 관점에서 중요한 결론은 세부 숫자보다 방향성이다.  
이 논문은 "정확도를 아주 조금 양보하더라도 통신비용을 크게 줄일 수 있다"는 그림을 보이려 한다. 그리고 그 trade-off를 고정 비율이 아니라 채널 상태 기반으로 조절하겠다고 주장한다. `[TWC-초록][보조논문][해석]`

## 무엇이 새롭다고 볼 수 있나

이 논문의 새로움은 단일 구성요소 하나보다 `조합 방식`에 있다.

첫째, privacy를 위한 U-shaped split과 semantic communication을 같은 프레임 안에 넣었다.  
둘째, semantic compression을 고정 비율이 아니라 adaptive policy로 끌고 갔다.  
셋째, 실험 무대를 일반 무선 이미지 전송이 아니라 vehicular split federated learning으로 옮겼다. `[TWC-초록][보조논문][해석]`

특히 같은 저자 라인의 2025 TITS 논문이 이미 `U-SFL + semantic-aware auto-encoder`를 다루고 있기 때문에, 이 TWC 2026 논문은 완전한 첫 제안이라기보다 그 계열을 더 정제하고 adaptive compression 관점으로 확장한 버전으로 읽는 편이 자연스럽다. `[보조논문][해석]`

## 한계와 주의할 점

이 논문 계열을 구현하거나 재현할 때 몇 가지는 조심해서 봐야 한다.

첫째, 현재 접근은 대체로 `비교우위`를 주장한다. 절대적으로 가장 좋은 정확도 모델을 만드는 것이 아니라, 같은 조건에서 통신비용을 덜 쓰면서 성능을 유지하는지가 핵심이다. `[해석]`

둘째, 보조 논문 기준으로 adaptive compression은 고정된 ratio 집합 중 하나를 고르는 이산 제어에 가깝다. 즉, 연속적 rate control은 아니다. `[보조논문]`

셋째, 보조 논문은 perfect CSI 가정을 둔다고 한계를 직접 적고 있다. 실제 차량 환경에서는 CSI aging과 추정오차가 adaptive policy를 흔들 가능성이 크다. `[보조논문]`

넷째, privacy는 구조적으로 좋아 보이지만, 현재 접근 가능한 자료만으로는 formal privacy bound나 공격 기반 검증이 충분히 보이지 않는다. `[해석]`

다섯째, journal 본문을 직접 읽지 못했기 때문에 split point, client 수, seed 수, overhead 정의 같은 재현 핵심값은 아직 비어 있다. 이 문서는 `source-grounded summary`이지 `faithful full reproduction note`는 아니다. `[해석]`

## 우리 저장소 기준 구현 시사점

이 논문을 이 저장소에서 따라가려면, 구현 순서는 아래처럼 잡는 것이 맞다.

1. 먼저 plain U-SFL 또는 그에 가까운 split topology를 재현한다.
2. 그 다음 uplink feature 경로에만 semantic bottleneck을 삽입한다.
3. SCM은 우선 사전학습 후 freeze하는 경로로 시작한다.
4. adaptive compression은 learned controller보다 `SNR -> ratio` 매핑 같은 단순 정책으로 smoke test를 먼저 한다.
5. 비교 실험은 반드시 accuracy와 communication cost를 함께 기록한다.

이 논문의 주장축이 "통신을 덜 써도 성능을 유지하는가"이기 때문에, accuracy만 보고 재현 성공이라고 하면 핵심을 놓치게 된다. `[해석]`

## 아직 남는 질문

1. journal 버전에서 uplink만 semantic compression 하는지, downlink도 함께 다루는지
2. NSM이 heuristic인지, learned policy인지, 최적화 기반인지
3. communication overhead를 bytes, channel symbols, latency 중 무엇으로 정의하는지
4. main result가 single-seed인지 multi-seed 평균인지
5. U-shaped split의 정확한 분할 위치가 어디인지
6. label privacy를 구조 설명 이상으로 평가했는지

## 짧은 결론

이 논문은 semantic communication을 그냥 "압축기"로 붙인 논문이 아니라,  
`vehicular SFL에서 어떤 feature를 얼마나 보내야 하는가`라는 질문에 구조(U-shape), 표현(semantic feature), 제어(adaptive compression)를 한꺼번에 묶어 답하려는 논문이다.  
연구 흐름상으로는 `SFL의 통신 병목 해결`과 `semantic communication의 task-oriented 전송`이 만나는 지점에 놓여 있다고 보면 된다. `[해석]`

## 참고 문헌 및 관련 읽을거리

1. Deep JSCC: [10.1109/TCCN.2019.2919300](https://doi.org/10.1109/TCCN.2019.2919300)
2. SplitFed: [10.1609/aaai.v36i8.20825](https://doi.org/10.1609/aaai.v36i8.20825)
3. Predictive and Adaptive Deep Coding: [10.1109/TWC.2023.3234408](https://doi.org/10.1109/TWC.2023.3234408)
4. Federated Split Learning With Data and Label Privacy Preservation in Vehicular Networks: [10.1109/TVT.2023.3304176](https://doi.org/10.1109/TVT.2023.3304176)
5. An Efficient Federated Learning Framework for Training Semantic Communication Systems: [10.1109/TVT.2024.3401140](https://doi.org/10.1109/TVT.2024.3401140)
6. Joint Optimization of Model Partition and Resource Allocation for Split Federated Learning Over Vehicular Edge Networks: [10.1109/TVT.2024.3399011](https://doi.org/10.1109/TVT.2024.3399011)
7. Model Partition and Resource Allocation for Split Learning in Vehicular Edge Networks: [10.1109/TITS.2025.3554247](https://doi.org/10.1109/TITS.2025.3554247)
8. A Hybrid Federated Learning Framework for Task-Oriented Semantic Communication: [10.1109/JIOT.2025.3553504](https://doi.org/10.1109/JIOT.2025.3553504)
