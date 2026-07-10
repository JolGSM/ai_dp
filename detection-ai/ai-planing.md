# 졸음·딴짓 감지 AI 개발 계획 (detection-ai)

JolGsm 학습 세션 중 웹캠으로 사용자의 **졸음(drowsy)** / **딴짓(distraction)** 을 감지하고,
이벤트가 끝나는 시점에 백엔드 `POST /ai/cv/sessions/{session_id}/events` 로 전송하는 AI 컴포넌트.

- 기술 스택: Python 3.12, uv, PyTorch(CUDA), Ultralytics YOLOv8, OpenCV, httpx
- 감지는 클라이언트 측에서 수행 (AI.md 연동 가이드 기준). 이 레포는 모델 학습 파이프라인과
  실시간 웹캠 감지 데모(이벤트 판정 + 백엔드 전송)를 제공한다.

---

## 1. 데이터셋

AI Hub **"졸음운전 예방을 위한 운전자 상태 정보 영상"** (`../dataset/` 하위 zip)

| 구분 | 환경 | 가공 형식 | 이번 학습 사용 여부 |
|---|---|---|---|
| bbox (실제도로환경) | 실제 주행 버스, 근적외선 | Face/Leye/Reye/Mouth/Cigar/Phone bbox | ✅ 사용 |
| bbox (통제환경) | LAB 시뮬레이터 | 동일 bbox | ✅ 사용 |
| keypoint (준통제환경) | 정지 차량 | 얼굴 70점 keypoint | ❌ 제외 (bbox 없음) |

### 라벨 JSON 구조 (bbox)

- `ObjectInfo.BoundingBox.{Face, Leye, Reye, Mouth, Cigar, Phone}`
  - `isVisible`: 객체 존재 여부 (false면 제외)
  - `Opened`: 눈/입 개폐 여부
  - `Position`: `[xtl, ytl, xbr, ybr]`
- 주의사항 (탐색으로 확인된 실제 데이터 특성):
  - zip 내 파일명이 cp949로 인코딩됨 → 추출 시 `cp437 → cp949` 재디코딩 필요
  - 좌표/크기 값이 파일에 따라 str(`"235.46"`) 또는 int로 섞여 있음 → float 정규화 필요
  - 이미지 크기: 실제도로 720×1280, 통제환경 800×1280, 근적외선 1채널

### 데이터 규모 전략

원본은 이미지 약 30만 장(원천 zip 17GB+)이므로 **서브셋 → 전체** 2단계로 진행:

1. **서브셋 검증**: 인물(폴더) 단위 샘플링으로 환경별 균형을 맞춰 1~2만 장 추출.
   인물 단위로 뽑아 train/val 간 동일 인물 누수를 방지 (데이터셋 자체의 Training/Validation 분할 유지).
2. **본 학습**: 서브셋에서 파이프라인·성능이 검증되면 전체 데이터로 학습.

---

## 2. 파이프라인: 부위 감지 + 시간 규칙

프레임 단일 분류 대신, **YOLOv8이 얼굴 부위 상태를 감지하고 시간 축 규칙으로 이벤트를 판정**하는
2단 구조를 사용한다. 데이터셋 라벨 구조(부위 bbox + 개폐 상태)와 정확히 일치하고,
졸음은 본질적으로 시간적 패턴(눈 감김 지속)이므로 프레임 분류보다 견고하다.

```
웹캠 프레임 (30fps → 추론은 ~10fps 샘플링)
  ↓
[1] YOLOv8 부위 감지 (7 클래스)
  ├ 0 face            얼굴
  ├ 1 eye_open        뜬 눈 (Leye/Reye 통합)
  ├ 2 eye_closed      감은 눈
  ├ 3 mouth_open      열린 입
  ├ 4 mouth_closed    닫힌 입
  ├ 5 phone           휴대폰
  └ 6 cigar           담배
  ↓
[2] 시간 윈도우 분석 (temporal rules)
  ├ PERCLOS(60초 윈도우 눈 감김 비율) > 0.4        → 졸음
  ├ 연속 눈 감김 ≥ 1.5초 (마이크로슬립)             → 졸음
  ├ 하품: mouth_open 지속 ≥ 2.5초                  → 졸음 보조 신호
  ├ 얼굴 미검출 지속 ≥ 3초 (자리 이탈/고개 돌림)     → 딴짓
  └ phone/cigar 검출 지속 ≥ 2초                    → 딴짓
  ↓
[3] 이벤트 상태머신
  idle → candidate(조건 감지) → active(start_time 확정)
       → 조건 해제 + 쿨다운 경과 → ended(end_time 확정)
  ↓
[4] 이벤트 종료 시 백엔드 전송
  POST /ai/cv/sessions/{session_id}/events
  { "event_type": "drowsy|distraction", "start_time": ISO8601, "end_time": ISO8601 }
```

### 사용 기법 요약

| 기법 | 용도 | 근거 |
|---|---|---|
| YOLOv8n → (필요 시 s) | 부위 감지 | 실시간(웹캠) 추론 속도 우선, COCO 사전학습 가중치 전이학습 |
| PERCLOS | 졸음 판정 핵심 지표 | 졸음 연구에서 검증된 표준 지표 (눈 감김 시간 비율) |
| 마이크로슬립 감지 | 급성 졸음 | 연속 눈 감김 1.5초 이상은 PERCLOS보다 빠르게 반응 |
| 상태머신 + 히스테리시스/쿨다운 | 이벤트 확정 | 프레임 단위 노이즈(깜빡임, 오검출)로 인한 이벤트 파편화 방지 |
| 인물 단위 데이터 분할 | 학습/검증 | 동일 인물 누수 방지로 일반화 성능 정확 측정 |

### 학습 설정

- 모델: `yolov8n.pt` (COCO 사전학습) 파인튜닝, `imgsz=640`
- 서브셋 30~50 epoch로 1차 검증 → 지표 확인 후 전체 데이터 본 학습
- 핵심 지표: mAP50 + **eye_closed / face 클래스 recall** (졸음·딴짓 판정의 입력이므로 재현율 우선)

---

## 3. 레포 구조

```
detection-ai/
├── ai-planing.md             # 이 문서
├── pyproject.toml            # uv 프로젝트 (pytorch-cu128 인덱스 설정)
├── configs/data.yaml         # YOLO 데이터셋 정의 (7 클래스)
├── scripts/
│   ├── extract_dataset.py    # zip 추출 (cp949 파일명 복원) + 인물 단위 서브셋 샘플링
│   ├── convert_to_yolo.py    # 라벨 JSON → YOLO txt 변환
│   ├── visualize_labels.py   # 변환 결과 bbox 시각화 (눈검수용)
│   └── train.py              # YOLOv8 학습
├── src/detection_ai/
│   ├── detector.py           # YOLO 추론 래퍼 (프레임 → FrameObservation)
│   ├── temporal.py           # PERCLOS·지속시간 규칙 + 이벤트 상태머신
│   ├── backend_client.py     # 이벤트 POST (httpx, 타임아웃 10초)
│   └── realtime.py           # OpenCV 웹캠 실시간 데모
├── tests/
│   ├── test_convert.py
│   └── test_temporal.py
└── data/                     # 추출/변환 결과 (git 제외)
```

### 백엔드 연동 (AI.md 기준)

- 이벤트 **종료 시점**에 1건씩 전송: `event_type`, `start_time`, `end_time` (ISO 8601, UTC 기록)
- 인증: `Authorization: Bearer {access_token}`
- 환경변수: `DETECTION_BACKEND_URL`, `DETECTION_ACCESS_TOKEN`, `DETECTION_SESSION_ID`
  - 미설정 시 전송을 생략하고 콘솔에 이벤트 로그만 출력 (백엔드 없이 단독 데모 가능)
- 타임아웃 10초 (code-conventions 일반 호출 기준)

---

## 4. 알려진 리스크와 완화책

| 리스크 | 내용 | 완화책 |
|---|---|---|
| 도메인 갭 | 데이터셋은 근적외선(흑백) **운전자** 영상, 실사용은 컬러 웹캠 + **책상** 환경 | 학습 시 grayscale 증강, 추론 시 그레이스케일 변환 옵션, 추후 자체 웹캠 데이터 파인튜닝 |
| 클래스 불균형 | phone/cigar는 등장 빈도 낮음 | 서브셋 샘플링 시 시나리오 다양성 유지, 클래스별 지표 모니터링 |
| 임계값 튜닝 | PERCLOS·지속시간 임계값은 환경 의존적 | 상수를 `temporal.py` 상단에 모아 정의, 데모에서 실측 후 조정 |

### 향후 확장 (이번 범위 아님)

- keypoint(준통제환경) 데이터로 시선/고개 방향(head pose) 추정 추가 → 딴짓 판정 정밀화
- ONNX 내보내기로 브라우저(프론트엔드) 직접 추론
- LLM 에이전트(`llm-agent/`, langchain/langgraph/ollama)와 피드백 연계

---

## 5. 검증 계획

1. `uv run pytest` — 라벨 변환기, temporal 이벤트 판정 로직 단위 테스트
2. `scripts/visualize_labels.py` — 변환된 YOLO 라벨을 이미지에 그려 눈검수
3. 서브셋 학습 후 ultralytics val 리포트 (mAP50, 클래스별 P/R) 확인
4. `uv run python -m detection_ai.realtime` — 웹캠에서 눈 감기 → drowsy,
   자리 비움/폰 들기 → distraction 이벤트가 start/end 시각과 함께 출력되는지 확인
