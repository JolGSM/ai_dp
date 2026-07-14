# jolgsm-detector

RT-DETR-L 기반 운전자 딴짓(통화) 탐지 모델 학습 파이프라인.  
AI Hub의 운전자 상태 정보 영상 데이터를 YOLO 포맷으로 변환하고, Ultralytics RT-DETR-L을 파인튜닝한다.

## 개요

JolGSM 프로젝트의 비전 AI 컴포넌트로, 실시간 영상에서 운전자가 **핸드폰을 사용 중인지 여부**를 탐지한다.  
학습 완료 후 `webcam_eval.py`를 통해 웹캠 영상에서 딴짓 탐지와 눈 EAR 기반 졸음 감지를 동시에 실행할 수 있다.

## 클래스 정의

| class_id | 이름 | 설명 |
|---|---|---|
| 0 | `face_normal` | 정상 주시 중인 얼굴 bbox |
| 1 | `face_distracted` | 통화 중인 얼굴 bbox |
| 2 | `phone` | 핸드폰 객체 bbox (`isVisible=True`인 경우만) |

> 원천 데이터의 액션 중 `졸음재현`, `하품재현`, `흡연재현`은 학습 스코프 밖이므로 제외한다.

## 기술 스택

| 항목 | 내용 |
|---|---|
| 모델 | RT-DETR-L (Ultralytics) |
| 학습 프레임워크 | PyTorch + Ultralytics |
| 실시간 추론 | OpenCV + MediaPipe Face Landmarker |
| 패키지 관리 | uv (CUDA 12.8 빌드의 PyTorch 사용) |
| 시각화 | Rich (학습 대시보드) |

## 폴더 구조

```
jolgsm-detector/
├── data/
│   ├── raw/                    # 원본 데이터 (수정/덮어쓰기 금지)
│   ├── processed/
│   │   ├── images/{train,val}/ # 추출된 학습 이미지
│   │   └── labels/{train,val}/ # YOLO 포맷 txt 라벨
│   └── dataset.yaml            # Ultralytics 학습 설정
├── scripts/
│   ├── 01_inspect_raw.py       # raw 구조·JSON 포맷·클래스 종류 확인 (출력만)
│   ├── 02_convert_labels.py    # JSON 라벨 → YOLO txt + 이미지 추출
│   ├── 03_split_dataset.py     # 인물 기준 train/val 분리 검증
│   ├── 04_sample_dataset.py    # 클래스 균형 샘플링
│   └── 05_visualize_labels.py  # bbox 시각화 검증
├── outputs/
│   ├── visualized_samples/     # 05번 결과 이미지
│   ├── screenshots/            # webcam_eval.py 스크린샷
│   └── logs/                   # 날짜_스크립트명.log
├── runs/                       # Ultralytics 학습 출력 (자동 생성)
│   └── distraction_rtdetr/
│       └── weights/
│           ├── best.pt         # 최고 mAP50 체크포인트
│           └── last.pt         # 마지막 에포크 체크포인트
├── train.py                    # RT-DETR-L 파인튜닝 실행
├── webcam_eval.py              # 웹캠 실시간 탐지 + 눈 EAR 졸음 감지
├── test_model.py               # 이미지 파일 단건 추론 테스트
└── pyproject.toml
```

## 데이터 파이프라인

스크립트 01~05를 순서대로 실행해 `data/raw` → `data/processed` 변환을 완료한다.

### 01 — raw 데이터 확인

```bash
uv run python scripts/01_inspect_raw.py
```

`data/raw` 안의 zip 파일을 열지 않고 구조를 파악한다. 변환 없이 출력만 수행하므로 언제든 반복 실행 가능.

### 02 — 라벨 변환 + 이미지 추출

```bash
uv run python scripts/02_convert_labels.py
```

- 통제환경 bbox zip (Training + Validation)에서 JSON 라벨을 읽어 YOLO txt로 변환
- 동시에 원천 이미지를 `data/processed/images/{train,val}/`에 추출
- `isVisible=False`인 phone 박스 제외, 클래스 외 액션 자동 스킵

### 03 — train/val 분리 검증

```bash
uv run python scripts/03_split_dataset.py
```

동일 인물의 이미지가 train/val 양쪽에 섞이지 않았는지 인물 ID 기준으로 검증한다.

### 04 — 클래스 균형 샘플링

```bash
# 실제 샘플링
uv run python scripts/04_sample_dataset.py

# 결과만 미리 확인 (데이터 변경 없음)
uv run python scripts/04_sample_dataset.py --demo
```

클래스 불균형을 줄이기 위해 과다 대표 클래스의 이미지를 비율에 맞게 다운샘플링한다.

### 05 — bbox 시각화

```bash
uv run python scripts/05_visualize_labels.py
```

샘플 이미지에 bbox를 그려 `outputs/visualized_samples/`에 저장한다. **눈으로 직접 확인 필수.**

## 학습

### 환경 확인

```bash
uv run python -c "import torch; print(torch.cuda.is_available())"
```

### 학습 실행

```bash
# 데모 모드 — 5 epochs, batch=4 (동작 확인용)
uv run python train.py --demo

# 전체 학습 — 25 epochs, batch=8, early stopping patience=5
uv run python train.py

# 중단된 학습 이어받기 (last.pt 기준)
uv run python train.py --resume
```

학습 중 Rich 라이브러리로 에포크별 현황판(loss 추이, mAP, ETA)을 터미널에 출력한다.  
결과 가중치는 `runs/distraction_rtdetr/weights/best.pt`에 저장된다.

**주요 학습 설정값:**

| 항목 | 데모 | 전체 |
|---|---|---|
| Epochs | 5 | 25 |
| Batch | 4 | 8 |
| imgsz | 640 | 640 |
| Augmentation | HSV·fliplr·rotate | 동일 |

## 추론

### 웹캠 실시간 평가

```bash
uv run python webcam_eval.py
```

- RT-DETR-L로 `face_normal / face_distracted / phone` 탐지
- MediaPipe Face Landmarker로 눈 EAR(Eye Aspect Ratio) 계산 → 0.2 미만 연속 15프레임 시 졸음 경보
- `S`: 현재 프레임 스크린샷 저장 (`outputs/screenshots/`)
- `Q`: 종료 및 세션 통계 출력

첫 실행 시 MediaPipe face_landmarker.task 모델 파일을 자동 다운로드한다.

### 이미지 단건 테스트

```bash
uv run python test_model.py --source <이미지 경로>
```

결과 이미지를 `outputs/test_results/`에 저장한다.

## 데이터 원본

- **출처:** 졸음운전 예방을 위한 운전자 상태 정보 영상 (AI Hub)
- **사용 범위:** 통제환경 bbox — Training + Validation
- **제외:** 실제도로환경(차량), 준통제환경(keypoint 전용)
- **사용 액션:** `정상주시`, `통화재현` (졸음·하품·흡연 재현 제외)
