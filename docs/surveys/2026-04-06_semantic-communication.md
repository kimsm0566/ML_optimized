# 시맨틱 통신 연구동향 (1948-2026)

## 초록

본 문서는 `2026-04-06` 기준으로 시맨틱 통신(Semantic Communication)이 어떤 과정을 거쳐 현재의 연구 전선에 도달했는지를 정리한 연구동향 보고서다. 이번 버전은 단순 분류표 나열보다 `연구 흐름`이 보이도록 구조를 바꿨다. 핵심 결론은 다음과 같다. 시맨틱 통신은 원래 Shannon 체계가 다루지 않았던 `의미`의 문제에서 출발했지만, 오랫동안 통신공학의 중심 주제가 되지 못했다. 이후 6G 비전과 딥러닝 기반 end-to-end 통신이 결합되면서 `task-oriented communication` 형태로 다시 부상했고, 2024년 이후에는 생성형 AI, LLM, shared knowledge, context-aware 설계가 중심축으로 이동했다. 2025년 이후에는 field의 무게중심이 성능 데모만이 아니라 `기존 무선 시스템과의 접속`, `보안`, `평가`, `설명가능성`으로 넓어지고 있다. 다만 아직도 공통 이론과 benchmark는 고정되지 않았고, foundation model 기반 성능 향상이 실제 통신 설계 이득인지 수신측 prior의 힘인지 분리하기 어렵다는 문제가 남아 있다.

## 키워드

시맨틱 통신, Semantic Communication, task-oriented communication, generative semantic communication, LLM, 6G

<a id="toc"></a>
## 목차

- [1. 개요](#sec-1)
- [2. 이 분야는 어떻게 발전해 왔는가](#sec-2)
- [3. 지금의 핵심 트렌드](#sec-3)
- [4. Open Problems](#sec-4)
- [5. 전망](#sec-5)
- [6. 이 분야를 이해하기 위한 읽기 순서](#sec-6)
- [7. 참고문헌](#sec-7)

<a id="sec-1"></a>
## 1. 개요

### 1.1 무엇을 보려는 문서인가

이 문서의 목적은 시맨틱 통신을 `현재 유행하는 키워드 묶음`으로 설명하는 것이 아니라, 이 분야가 어떤 문제의식에서 출발했고 어떤 전환점을 거쳐 지금의 모습이 되었는지를 파악하게 하는 데 있다. 따라서 이번 보고서는 분류 축보다 `흐름`, `전환점`, `필수 논문`, `현재 병목`을 중심으로 썼다.

### 1.2 조사 범위

- 조사 기준일: `2026-04-06`
- 중점 기간: `2020-01`부터 `2026-04`
- 역사적 배경 설명용 확장 범위:
  - `1948-1953`의 foundational source 일부 포함
- 포함 자료:
  - survey / systematic review
  - 대표 전환점 논문
  - deployment, security, evaluation 관련 최근 논문
  - IEEE/ComSoc 커뮤니티 의제 신호

### 1.3 정리 방식

`agent-harness`의 survey 모드 구조를 참고해 보고서를 다시 구성했다. 핵심 트렌드는 4개로 압축했고, 표는 흐름을 보여주는 1개만 남겼다. 전망은 사실이 아니라 해석이므로 `[INFERENCE]`로 표시했다.

<a id="sec-2"></a>
## 2. 이 분야는 어떻게 발전해 왔는가

시맨틱 통신의 흐름은 대략 다섯 단계로 읽는 것이 가장 자연스럽다.

| 시기 | 전환점 | 대표 문헌 | 이 시기의 의미 |
| --- | --- | --- | --- |
| 1948-1953 | bit 중심 정보이론과 semantic information 개념의 분리 | Shannon (1948), Weaver (1949), Bar-Hillel & Carnap (1953) | "의미" 문제는 인식됐지만 통신 시스템의 주류 설계 변수는 아니었음 |
| 2020-2021 | 딥러닝과 6G 비전이 SemCom을 다시 전면화 | DeepSC (2020), 6G Beyond Shannon (2021), Semantic Communications: Principles and Challenges (2021/2022) | 의미 중심 통신이 실험 가능한 공학 문제로 재등장 |
| 2022-2023 | task-oriented / multi-user / 현실 가정 반영 | Task-Oriented Multi-User Semantic Communications (2022), Task-Unaware Transmitter and Dynamic Data (2023) | toy text demo에서 실제 통신 제약과 지식 mismatch 문제로 이동 |
| 2024-2025 | 이론 정리와 generative / foundation-model 전환 | Theoretical Development survey (2024), NSO systematic review (2024), diffusion generative SemCom (2024), generative review (2025), LLM-enabled text SemCom (2025) | field의 중심축이 generative prior와 shared knowledge로 이동 |
| 2025-2026 | 배치 가능성, 보안, 평가가 중심 병목으로 부상 | digital wireless compatibility (2025), secure SemCom survey (2025), physical-layer security (2025), explainable coding (2025), hardware demo (2025), IEEE 2025/2026 CFP | 성능 데모를 넘어 실제 시스템 후보 기술로서 검증되기 시작 |

### 2.1 개념적 뿌리: bit는 설명해도 의미는 설명하지 못했다

Shannon의 1948년 정보이론은 통신공학의 기준선을 만들었지만, 메시지의 `의미`는 다루지 않았다. Weaver는 1949년에 communication problem을 기술적 문제, 의미 문제, 효과 문제로 나눠 보면서 semantic level의 필요성을 명시했다. Bar-Hillel과 Carnap의 1953년 `Semantic Information`은 의미를 정량화하려는 초기 시도였다. 다만 이 흐름은 철학과 논리학 쪽에서 오래 발전했을 뿐, 실제 무선 시스템 설계의 중심으로 곧바로 이어지지는 못했다.

즉, 시맨틱 통신은 완전히 새로운 문제라기보다 오래된 문제의 공학적 재등장에 가깝다. 중요한 변화는 2020년 이후 이 문제가 `실제로 구현 가능한 시스템 문제`로 다시 바뀌었다는 점이다.

### 2.2 2020-2021: 딥러닝과 6G 비전이 시맨틱 통신을 다시 살렸다

2020년 DeepSC는 Transformer 기반 text transmission을 통해 "정확한 bit 복원이 아니라 문장의 의미 보존"을 최적화하는 대표적 출발점을 만들었다. 이 논문이 중요한 이유는 시맨틱 통신을 철학적 개념이 아니라 end-to-end 학습 가능한 시스템으로 보여줬기 때문이다.

이후 2021년 `6G networks: Beyond Shannon towards semantic and goal-oriented communications`는 시맨틱 통신을 6G 비전의 핵심 후보로 전면화했다. 이 논문은 단순히 meaning-aware communication을 말한 것이 아니라, semantic communication과 goal-oriented communication을 함께 묶어 "필요한 의미만 보내는 미래 네트워크"라는 큰 그림을 만들었다. 비슷한 시기의 `Semantic Communications: Principles and Challenges`는 theory, framework, metric, open question을 정리하면서 field의 기본 교과서 역할을 했다.

이 시기의 핵심은 명확하다. 시맨틱 통신이 "가능할지도 모르는 아이디어"에서 "6G 시대를 준비하는 유력 패러다임 후보"로 승격됐다.

### 2.3 2022-2023: task-oriented, multi-user, 현실적 가정으로 이동했다

초기의 SemCom은 text나 image task에서 송수신기가 같은 semantic knowledge를 사실상 공유한다고 가정하는 경우가 많았다. 그러나 2022년 `Task-Oriented Multi-User Semantic Communications`는 single-user demo를 넘어 multi-user 환경으로 확장하면서, SemCom이 진짜 통신 문제로 가려면 사용자 간 자원 경쟁과 과업 차이를 함께 다뤄야 한다는 점을 보여줬다.

2023년 `Deep Learning-Enabled Semantic Communication Systems With Task-Unaware Transmitter and Dynamic Data`는 더 중요한 전환점이다. 이 논문은 실전에서는 송신기가 수신기의 task를 완전히 알지 못할 수 있고, shared knowledge library와 실제 관측 데이터 분포도 다를 수 있다고 지적했다. 즉, 시맨틱 통신의 핵심 전제였던 `완벽한 shared knowledge`가 현실에서는 쉽게 깨진다는 사실이 연구의 중심으로 들어오기 시작했다.

이 단계에서 field는 단순한 "semantic compression demo"를 넘어, 지식 불일치와 동적 환경을 다루는 방향으로 움직였다.

### 2.4 2024-2025: 이론 정리와 생성형 AI 전환이 동시에 일어났다

2024년 이후는 시맨틱 통신이 폭발적으로 넓어진 시기다. 한쪽에서는 `Semantic Communication: A Survey of Its Theoretical Development`와 NSO의 systematic review가 semantic entropy, semantic rate-distortion, semantic capacity, architecture, application, challenge를 정리하면서 field-level 언어를 정돈했다. 다른 한쪽에서는 generative AI가 SemCom의 중심으로 들어왔다.

이 전환은 diffusion 기반 generative SemCom과 2025년 generative SemCom review, 그리고 LLM-enabled text SemCom에서 선명하게 보인다. 이제 SemCom은 단순 latent encoding이 아니라, 송신측이 핵심 의미만 보내고 수신측이 foundation model의 prior로 나머지를 복원하거나 추론하는 구조로 이동하고 있다.

이 변화는 강력하다. 하지만 동시에 질문도 만든다. 성능 향상이 정말 통신 설계 덕분인지, 아니면 수신측 거대 사전학습 모델 덕분인지 어떻게 구분할 것인가? shared knowledge가 커질수록 drift, alignment, privacy 문제는 더 어려워지지 않는가? 2024-2025는 바로 이 질문이 field의 중심으로 올라온 시기다.

### 2.5 2025-2026: 이제는 실용화, 보안, 평가가 진짜 병목이다

최근 문헌을 보면 field의 관심이 분명히 달라졌다. `Semantic Communication on Digital Wireless Communication Systems`는 bit-conversion과 IER 같은 metric을 통해 SemCom을 기존 digital wireless chain 위에 얹으려 한다. `Hybrid Digital-Analog Semantic Communications`는 semantic transmission을 analog/digital trade-off 관점에서 다시 본다. hardware demo 논문은 실제 multi-sensor goal-oriented network를 장비 수준에서 보여준다.

동시에 secure semantic communications survey, physical-layer security analysis, secure federated fine-tuning 논문은 보안과 knowledge synchronization을 독립 축으로 끌어올렸다. explainable coding과 robust image SemCom류 논문은 semantic impairment, robustness, explainability까지 평가 대상에 넣고 있다.

즉, 2025년 이후의 시맨틱 통신은 더 이상 "좋은 reconstruction 성능이 나온다"로 끝나지 않는다. 이제는 `현재 통신 스택에 올릴 수 있는가`, `shared knowledge를 안전하게 유지할 수 있는가`, `semantic gain을 납득 가능하게 측정할 수 있는가`가 더 중요해지고 있다.

<a id="sec-3"></a>
## 3. 지금의 핵심 트렌드

### 3.1 트렌드 1: field의 중심 질문이 "얼마나 잘 압축하는가"에서 "무엇이 의미인가"로 이동했다

초기 딥러닝 기반 SemCom은 semantic similarity나 downstream task accuracy를 통해 기존 bit-level communication보다 효율적일 수 있음을 보여주는 데 집중했다. 그러나 최근에는 semantics의 정의 자체가 주요 논점이 됐다. 어떤 논문은 label accuracy를 의미 보존의 지표로 쓰고, 어떤 논문은 semantic fidelity나 generated content plausibility를 쓰며, 어떤 논문은 shared knowledge consistency를 더 중요하게 본다.

이 흐름을 이해하는 데 가장 중요한 문헌은 2024년 theoretical development survey다. 이 survey를 읽으면 왜 semantic entropy, semantic distortion, semantic capacity 같은 개념이 계속 나오는지, 그리고 왜 아직도 공통 metric이 없는지가 보인다.

### 3.2 트렌드 2: generative AI와 LLM이 시맨틱 통신의 중심축이 됐다

지금 field에서 가장 큰 변화는 foundation model이 receiver prior로 들어왔다는 점이다. DeepSC가 "semantic representation을 학습한다"는 출발점이었다면, diffusion 기반 generative SemCom과 LLM-enabled text SemCom은 "semantic representation 일부만 보내고 나머지는 수신측 모델이 복원/추론한다"는 방향으로 전환했다.

여기서 꼭 봐야 할 흐름은 세 개다. DeepSC는 출발점이고, diffusion generative SemCom은 복원형 generative prior의 대표 사례이며, LLM-enabled text SemCom은 language prior와 shared knowledge를 직접 끌어들인 대표 사례다. 지금 시맨틱 통신을 공부한다면 이 세 단계를 연결해서 읽어야 한다.

### 3.3 트렌드 3: context-aware, multimodal, goal-oriented 설계가 주류가 됐다

시맨틱 통신은 더 이상 "하나의 encoder가 모든 상황에서 중요한 의미를 뽑아낸다"는 가정을 유지하기 어렵다. V2X, XR, edge intelligence, digital twin 같은 응용에서는 문맥과 목표에 따라 중요한 정보가 달라진다. 그래서 최근 연구는 context-aware routing, multimodal fusion, goal-conditioned transmission을 강하게 밀고 있다.

이 흐름을 이해하려면 goal-oriented communication 비전 문헌, multi-user semantic communication, 그리고 최근 context-aware semantic communication 논문을 이어서 봐야 한다. 이 세 축을 보면 field가 왜 static latent representation에서 adaptive semantics로 이동했는지가 선명해진다.

### 3.4 트렌드 4: 실용화와 보안이 성능만큼 중요해졌다

예전에는 SemCom 논문이 reconstruction quality나 task accuracy 중심으로 읽혔다. 지금은 그렇지 않다. 실제 system integration path, digital compatibility, security model, explainability, robustness가 함께 들어가야 논문이 강해진다.

이 흐름을 보여주는 대표 문헌은 digital wireless compatibility 논문, secure SemCom survey, physical-layer security 분석, explainable deep semantic coding, hardware demo다. 이 논문들을 묶어서 보면 최근 field의 평가 기준이 "재미있는 AI model"에서 "배치 가능한 통신 기술 후보"로 이동했음을 확인할 수 있다.

<a id="sec-4"></a>
## 4. Open Problems

### 4.1 semantics를 무엇으로 정의할 것인가

가장 큰 문제는 여전히 이것이다. 시맨틱 통신의 "성공"이 label accuracy인지, task completion인지, semantic similarity인지, generated content plausibility인지 논문마다 다르다. 이 문제가 해결되지 않으면 benchmark가 늘어나도 공정 비교는 어렵다.

### 4.2 foundation model의 힘과 통신 설계 이득을 어떻게 분리할 것인가

receiver prior가 매우 강하면 적은 정보만 보내도 그럴듯한 결과가 나온다. 그러나 이 결과가 좋은 SemCom 설계 때문인지, 강력한 pretrained model 때문인지 분리하기 어렵다. 앞으로는 이 둘을 분리 측정하는 평가 프로토콜이 필수다.

### 4.3 shared knowledge drift를 어떻게 다룰 것인가

SemCom은 shared knowledge가 맞아떨어질수록 강해진다. 하지만 실제 환경에서는 사용자, 시간, 데이터 분포, 보안 상태에 따라 knowledge가 계속 어긋난다. 이 drift를 modeling하고 synchronization cost까지 평가하는 연구가 아직 충분하지 않다.

### 4.4 실제 무선 시스템 위에 얼마나 적은 수정으로 올릴 수 있는가

SemCom이 진짜 후보 기술이 되려면 PHY/MAC stack, digital modulation, multi-user scheduling과의 접속 경로가 명확해야 한다. 최근 논문들이 이 방향으로 움직이고 있지만, 아직 보편 reference design은 없다.

### 4.5 semantic security를 어떻게 정의할 것인가

bit confidentiality를 넘어서 meaning manipulation, model theft, semantic poisoning, privacy leakage를 어떻게 formalize할지 아직 초기 단계다. secure SemCom은 이제 독립 주제가 됐지만, 위협 모델과 방어 기법은 더 정교해질 필요가 있다.

<a id="sec-5"></a>
## 5. 전망

### 5.1 [INFERENCE] 단기 전망

향후 1~2년은 이론 완성보다 `평가 규약 정리`와 `foundation-model-based SemCom의 공정 비교`가 더 중요한 시기일 가능성이 크다. field가 너무 빠르게 넓어졌기 때문에, 이제는 정의와 benchmark를 잡는 쪽이 영향력이 커질 것이다.

### 5.2 [INFERENCE] 중기 전망

중기적으로는 text 중심 LLM-SemCom, image/video generative SemCom, context-aware edge SemCom이 서로 다른 응용 축으로 분화될 가능성이 높다. 하나의 보편 모델이 모든 modality와 task를 통합하기보다는, shared knowledge 구조와 latency budget에 따라 하위 분야가 더 분명해질 것으로 보인다.

### 5.3 [INFERENCE] 구현 관점의 전망

실제로 구현해볼 가치가 가장 큰 방향은 `작은 LM 또는 제한된 knowledge base를 쓰는 text SemCom`, `digital wireless chain과 결합한 bit-compatible SemCom`, `context-aware semantic feature selection`이다. 반대로 가장 도전적이지만 연구 가치가 큰 방향은 `generative gain decomposition`과 `secure knowledge synchronization`이다.

<a id="sec-6"></a>
## 6. 이 분야를 이해하기 위한 읽기 순서

시맨틱 통신을 처음부터 이해하려면 다음 순서가 가장 효율적이다.

1. `6G networks: Beyond Shannon towards semantic and goal-oriented communications`
   - 왜 이 분야가 6G 의제로 올라왔는지 잡기 좋다.
2. `Deep Learning Enabled Semantic Communication Systems (DeepSC)`
   - modern deep SemCom의 출발점을 본다.
3. `Semantic Communications: Principles and Challenges`
   - field의 기본 용어와 문제 설정을 정리한다.
4. `Task-Oriented Multi-User Semantic Communications`
   - single-user demo에서 실제 통신 문제로 확장되는 지점을 본다.
5. `Deep Learning-Enabled Semantic Communication Systems With Task-Unaware Transmitter and Dynamic Data`
   - shared knowledge mismatch와 현실 가정 문제를 이해한다.
6. `Semantic Communication: A Survey of Its Theoretical Development`
   - 이론과 metric을 정리한다.
7. `Latency-Aware Generative Semantic Communications with Pre-Trained Diffusion Models`와 `LLM-Enabled Text Semantic Communication Systems`
   - generative / LLM 전환을 본다.
8. `Semantic Communication on Digital Wireless Communication Systems`, `A survey of secure semantic communications`, `An Explainable Deep Semantic Coding...`
   - 배치 가능성, 보안, 평가 축을 붙인다.

<a id="sec-7"></a>
## 7. 참고문헌

### 7.1 핵심 문헌

1. Shannon, `A Mathematical Theory of Communication`, 1948.
   - https://doi.org/10.1002/j.1538-7305.1948.tb01338.x
2. Weaver, `Recent Contributions to the Mathematical Theory of Communication`, 1949.
   - 참고 페이지: https://monoskop.org/images/8/8e/Shannon_Claude_E_Weaver_Warren_The_Mathematical_Theory_of_Communication_1963.pdf
3. Bar-Hillel and Carnap, `Semantic Information`, 1953.
   - https://doi.org/10.1093/bjps/IV.14.147
4. Xie et al., `Deep Learning Enabled Semantic Communication Systems`, arXiv, `2020-06-18`.
   - https://doi.org/10.48550/arXiv.2006.10685
5. Strinati et al., `6G networks: Beyond Shannon towards semantic and goal-oriented communications`, Computer Networks, `2021-05-08`.
   - https://doi.org/10.1016/j.comnet.2021.107930
6. Qin et al., `Semantic Communications: Principles and Challenges`, arXiv, `2021-12-30`.
   - https://doi.org/10.48550/arXiv.2201.01389
7. Xie et al., `Task-Oriented Multi-User Semantic Communications`, IEEE JSAC, `2022-09-01`.
   - https://doi.org/10.1109/JSAC.2022.3191326
8. Zhang et al., `Deep Learning-Enabled Semantic Communication Systems With Task-Unaware Transmitter and Dynamic Data`, IEEE JSAC, `2023-01-01`.
   - https://doi.org/10.1109/JSAC.2022.3221991
9. Zhang et al., `Advances and challenges in semantic communications: A systematic review`, National Science Open, 2024.
   - https://doi.org/10.1360/nso/20230029
10. Xin, Fan, Letaief, `Semantic Communication: A Survey of Its Theoretical Development`, Entropy, 2024.
   - https://www.mdpi.com/1099-4300/26/2/102
11. Qiao et al., `Latency-Aware Generative Semantic Communications with Pre-Trained Diffusion Models`, arXiv, `2024-03-25`.
   - https://arxiv.org/abs/2403.17256
12. `Generative Semantic Communication: Architectures, Technologies, and Applications`, Engineering, `2025-07-28`.
   - https://doi.org/10.1016/j.eng.2025.07.022
13. Wang et al., `Large-Language-Model-Enabled Text Semantic Communication Systems`, Applied Sciences, `2025-06-26`.
   - https://www.mdpi.com/2076-3417/15/13/7227
14. Liu et al., `Context-Aware Semantic Communication for the Wireless Networks`, arXiv, `2025-05`.
   - https://doi.org/10.48550/arXiv.2505.23249
15. Huang et al., `Semantic Communication on Digital Wireless Communication Systems`, Electronics, `2025-02-27`.
   - https://www.mdpi.com/2079-9292/14/5/956
16. Xie et al., `Hybrid Digital-Analog Semantic Communications`, IEEE JSAC, 2025.
   - https://doi.org/10.1109/JSAC.2025.3559149
17. Wang and Peng, `Semantic Communication Physical Layer Security Performance Analysis`, Electronics, `2025-03-26`.
   - https://www.mdpi.com/2079-9292/14/7/1316
18. `A survey of secure semantic communications`, Journal of Network and Computer Applications, `2025-07`.
   - https://doi.org/10.1016/j.jnca.2025.104181
19. Wang et al., `An Explainable Deep Semantic Coding for Binary-Classification-Oriented Communication`, Applied Sciences, `2025-04-22`.
   - https://www.mdpi.com/2076-3417/15/9/4608
20. Peng et al., `A Robust Image Semantic Communication System With Multi-Scale Vision Transformer`, IEEE JSAC, 2025.
   - https://doi.org/10.1109/JSAC.2025.3531413
21. `Practical hardware demonstration of a multi-sensor goal-oriented semantic signal processing and communications network`, Journal of the Franklin Institute, `2025-01`.
   - https://doi.org/10.1016/j.jfranklin.2024.107363
22. IEEE ComSoc, `Best Readings in Semantic Communications`, 2025.
   - https://www.comsoc.org/publications/best-readings/semantic-communications
23. IEEE ComSoc CFP, `Semantic Communications for 6G`, publication date `2025-12-01`.
   - https://www.comsoc.org/publications/magazines/ieee-communications-standards-magazine/cfp/semantic-communications-6g
24. IEEE ComSoc CFP, `Semantic Communications for 6G Mobile Network and Service`, submission deadline `2026-05-30`.
   - https://www.comsoc.org/publications/magazines/ieee-network/cfp/semantic-communications-6g-mobile-network-and-service

### 7.2 형식 설계 참고

- `agent-harness` survey mode:
  - https://github.com/kmj02dev/agent-harness
- Monash University, `Structuring a literature review`
  - https://www.monash.edu/student-academic-success/excel-at-writing/how-to-write/literature-review/structuring-a-literature-review
- Purdue OWL, `Writing a Literature Review`
  - https://owl.purdue.edu/owl/research_and_citation/conducting_research/writing_a_literature_review.html
