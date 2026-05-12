# 구현/재현 계획

## 메타데이터

- 작업 id: `2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud`
- 초안 일시: `2026-04-07 16:48 KST`
- 상태: active target narrowed to Figure 5 / Figure 7
- 담당자: Codex

## 목표

`Joint Adaptive Aggregation and Resource Allocation for Hierarchical Federated Learning Systems Based on Edge-Cloud Collaboration` 논문을 이 저장소에서 구현 가능한 형태로 착수한다.

현재 구현 목표는 논문의 `Figure 5`와 `Figure 7`을 논문 기준과 맞는 의미 체계와 실험 설정으로 재현하는 것이다.
`Figure 3`과 `Table II`는 source extraction에는 남기지만, 사용자가 다시 요청하기 전까지 실행/구현 범위에서 제외한다.

이번 1차 목표는 위 최종 목표에 도달하기 위한 `source-backed 명세 + 부분 재현 준비용 스모크 구현`이다.

- `device -> edge -> cloud` 3계층 HFL 실행 경로를 코드로 만든다.
- 고정된 edge/cloud aggregation frequency를 갖는 baseline HFL을 먼저 실행 가능하게 만든다.
- cloud interval 단위의 adaptive controller 인터페이스와 rule-based 초기 정책을 붙여, 이후 논문식 최적화기로 교체 가능한 구조를 만든다.

## 지금 하는 이유

- 이 저장소에는 아직 첫 구현 실험 폴더가 없고, 이 논문이 그 첫 구현 타깃으로 정해졌다.
- paper note 기준으로도 구현 우선순위가 비교적 선명하다: HFL simulator -> fixed baseline -> resource model -> adaptive controller.
- 로컬 PDF를 확보해 `Section VI`, `Table I`, `Figure 3`, `Figure 5`, `Figure 7`, `Table II`의 핵심 설정은 source-backed로 잠글 수 있게 됐다.
- 따라서 지금 단계의 핵심은 `명세를 논문 기준으로 잠근 뒤`, 그 설정을 소화할 수 있는 구현 구조를 빠르게 만드는 것이다.

## 제안 변경사항

- 대상 코드 경로:
  - `src/hfl/`: device, edge, cloud, scheduler
  - `src/controllers/`: fixed schedule controller, adaptive controller interface, rule-based controller
  - `src/resources/`: CPU frequency, bandwidth, time/energy accounting
  - `src/metrics/`: loss, time, energy, communication logging
  - `src/experiments/joint_adaptive_hfl_edge_cloud/`: runnable entrypoint and config
  - `docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/`: plan, spec, worklog, result
- 의도한 동작 변화:
  - 현재 문서-only 저장소에 HFL 구현용 최소 코드 구조를 추가한다.
  - flat FL이 아닌 hierarchical FL의 두 단계 집계 경로를 명시적으로 실행 가능하게 만든다.
  - aggregation frequency와 resource allocation을 분리 가능한 모듈로 설계해 adaptive 제어를 실험 가능하게 만든다.
- 유지할 조건:
  - source-backed claim, 해석, locally validated result를 구분한다.
  - main PDF에 없는 appendix/cited-reference detail은 추정으로 잠그지 않는다.
  - Docker + GPU 환경에서만 실험 경로를 검증한다.
  - 결과 보고 시 loss 외에 time, energy, communication trace를 함께 남긴다.
  - 최종 평가는 `Figure 5`, `Figure 7` 재현 충실도로 판정한다.
  - 구현 또는 재실행이 끝나면 항상 논문 원본 Fig.5/Fig.7과 생성된 `exports/fig5.png`, `exports/fig7.png`를 직접 대조한다.
- 목표 충실도:
  - 부분 재현
  - 현재 단계의 검증 문구는 `implementation smoke passed` 수준까지만 목표로 한다.
- 실행 환경 계획:
  - Docker 이미지 또는 Dockerfile:
    - repo-local `Dockerfile` 신설을 우선 검토한다.
    - base는 CUDA 지원 PyTorch 이미지 계열을 사용한다.
  - 컨테이너 실행 명령:
    - 초안: `docker run --gpus all -it --rm -v $PWD:/workspace -w /workspace <image> bash`
  - GPU 사용 계획:
    - 단일 GPU 기준으로 먼저 smoke run을 통과시킨다.
    - GPU가 여러 개인 경우에도 1 GPU 고정으로 시작한다.
  - GPU 미가용 시 처리:
    - 실험 실행은 중단하고 `WORKLOG.md`와 `RESULT.md`에 blocker로 기록한다.

## 후보 접근법

- 접근 A:
  - 남은 source detail을 먼저 회수한 뒤 수식, surrogate objective, 최적화 절차까지 맞춘 상태에서 바로 구현한다.
  - 장점: 추후 구조 재작업이 줄어든다.
  - 단점: 구현 시작이 지연되고 저장소에 runnable path가 늦게 생긴다.
- 접근 B:
  - paper note에서 안정적으로 파악된 구조를 먼저 코드화한다.
  - 1단계로 fixed hierarchical baseline과 interval scheduler를 만들고, 2단계로 rule-based adaptive controller를 붙인다.
  - 남은 appendix/reference detail 회수 후 surrogate objective와 최적화기를 교체한다.
  - 장점: 구현 위험을 낮추고 smoke validation을 빨리 얻을 수 있다.
  - 단점: controller 내부는 한 번 더 교체될 가능성이 높다.
- 우선 접근법과 그 이유:
  - 접근 B를 우선한다.
  - 현재는 `Section VI` 핵심 실험 설정은 고정 가능하지만, cited model architecture와 appendix-dependent baseline detail은 아직 비어 있다.
  - 따라서 구조적 충실도를 먼저 확보하고, 남은 세부 충실도는 reference/appx 회수로 올리는 것이 과장 없는 경로다.

## 계획된 구현 단계

1. `src/` 루트와 최소 패키지 구조를 만든다.
2. `device`, `edge`, `cloud` 역할 객체와 두 단계 aggregation 경로를 구현한다.
3. 고정 edge aggregation frequency + 고정 cloud aggregation frequency를 가진 baseline scheduler를 구현한다.
4. 작은 synthetic 또는 toy dataset 기반 smoke run 경로를 만든다.
5. CPU frequency, bandwidth, time/energy accounting을 붙인다.
6. `cloud interval`을 독립 개념으로 로그에 남기는 scheduler로 확장한다.
7. adaptive controller interface를 추가하고, rule-based controller로 interval별 frequency와 resource allocation을 바꾸는 경로를 만든다.
8. `Figure 5`, `Figure 7` 설정은 `SOURCE_EXTRACTION.md`와 `SPEC.md` 기준으로 고정한다.
9. cited reference `[2]`, `[38]`와 appendix-dependent baseline detail을 회수한다.
10. 그 전까지는 `bound-inspired proxy` 또는 `estimated loss reduction proxy`를 임시 objective로 둔다.
11. 이후 remaining detail을 확인해 surrogate 정의, estimated parameter, subproblem 구조를 논문식으로 교체한다.

## 계획된 검증

- 스모크 체크:
  - 2 edge, edge당 소수 device로 end-to-end 실행이 되는지 확인한다.
  - 두 단계 집계가 로그상 `device -> edge -> cloud` 순서로 실제 호출되는지 확인한다.
  - fixed baseline과 adaptive controller가 서로 다른 aggregation schedule trace를 남기는지 확인한다.
  - time/energy budget 계산이 1회 이상 로그에 남는지 확인한다.
  - touched Python 파일에는 `python -m py_compile`를 수행한다.
- 비교 대상:
  - baseline 1: fixed-frequency hierarchical FL
  - baseline 2: hierarchical FL + fixed resource allocation
  - ablation: adaptive aggregation only
  - full path: adaptive aggregation + adaptive resource controller
  - 최종 타깃: `Figure 5`, `Figure 7`
  - 구현 후 필수 비교: 논문 PDF의 Fig.5/Fig.7과 구현 export의 panel 구조, 축, legend, 추세, 수치 scale, baseline ranking을 직접 대조한다.
- 예상 산출물 경로:
  - `src/hfl/`
  - `src/controllers/`
  - `src/resources/`
  - `src/experiments/joint_adaptive_hfl_edge_cloud/`
  - `docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/`
- 문서화 경로:
  - `docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/SPEC.md`
  - `docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/WORKLOG.md`
  - `docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/RESULT.md`

## 리스크와 열린 질문

- 기술적 리스크:
  - main PDF만으로는 cited model architecture와 appendix detail이 완전히 닫히지 않는다.
  - `estimated parameters`의 정의와 실제 구현 형태 사이에 여전히 해석 여지가 있다.
  - 현재 저장소에 `src/`가 없어서 첫 구현 시 패키지 구조까지 함께 설계해야 한다.
- 평가상 리스크:
  - CPU-only fallback은 금지되어 있어 Docker/GPU 준비가 실험의 선행 조건이다.
  - toy dataset smoke 결과를 논문 재현 결과처럼 해석하면 안 된다.
  - loss만 보고 개선을 주장하면 이 논문의 시스템 성격을 놓치게 된다.
- 검토가 필요한 질문:
  - 1차 구현에서 사용할 dataset은 toy synthetic으로 시작할지, 바로 공개 이미지 분류 데이터셋으로 갈지
  - cloud interval의 코드 정의를 `cloud aggregation 사이 구간`으로 확정해도 되는지
  - adaptive controller 1차 버전을 heuristic/rule-based로 둘지, 간단한 search 기반으로 둘지
  - 최초 Docker 환경을 PyTorch 기반으로 둘지, JAX 등 다른 스택이 필요한지
  - cited reference `[2]`, `[38]`의 모델 정의를 구현에서 어떤 수준까지 그대로 따라갈지

## 사용자 검토 메모

- 피드백:
- 합의된 결정:
- 남은 쟁점:

## 실행 게이트

- 구현 시작 가능?: 예
- 아니라면 먼저 명확히 할 점:
  - cited model architecture와 appendix detail은 구현과 병행해서 회수한다.
