# jolgsm-detector

RT-DETR 기반 딴짓(통화) 탐지 모델 학습 파이프라인

## 클래스 정의

| class_id | 이름 | 설명 |
|---|---|---|
| 0 | face_normal | 정상 주시 중인 얼굴 bbox |
| 1 | face_distracted | 통화 중인 얼굴 bbox |
| 2 | phone | 핸드폰 객체 bbox |

## 폴더 구조

```
jolgsm-detector/
├── data/
│   ├── raw/                    # 원본 데이터 (수정/덮어쓰기 금지)
│   ├── processed/
│   │   ├── images/{train,val}/ # 추출된 학습 이미지
│   │   └── labels/{train,val}/ # YOLO 포맷 txt 라벨
│   └── dataset.yaml            # ultralytics 학습 설정
├── scripts/
│   ├── 01_inspect_raw.py       # raw 구조/클래스 확인 (출력만)
│   ├── 02_convert_labels.py    # JSON → YOLO txt + 이미지 추출
│   ├── 03_split_dataset.py     # 인물 기준 train/val 분리 검증
│   ├── 04_sample_dataset.py    # 클래스 균형 샘플링
│   └── 05_visualize_labels.py  # bbox 시각화 검증
├── outputs/
│   ├── visualized_samples/     # 05번 결과 이미지
│   └── logs/                   # 날짜_스크립트명.log
├── runs/                       # ultralytics 학습 출력 (자동 생성)
├── train.py                    # RT-DETR-L 학습 실행
└── pyproject.toml
```

## 실행 순서

```bash
# 1. 환경 확인
uv run python -c "import torch; print(torch.cuda.is_available())"

# 2. raw 데이터 구조 확인
uv run python scripts/01_inspect_raw.py

# 3. 라벨 변환 + 이미지 추출 (시간 소요)
uv run python scripts/02_convert_labels.py

# 4. 인물 기준 분리 검증
uv run python scripts/03_split_dataset.py

# 5. 클래스 균형 샘플링 (데모)
uv run python scripts/04_sample_dataset.py --demo

# 6. bbox 시각화 검증 (눈으로 확인 필수)
uv run python scripts/05_visualize_labels.py

# 7. 데모 학습
uv run python train.py --demo

# 8. 전체 학습
uv run python train.py
```

## 데이터 원본

- 졸음운전 예방을 위한 운전자 상태 정보 영상 (AI Hub)
- 사용 환경: 통제환경 bbox (Training + Validation)
- 제외: 실제도로환경(차량), 준통제환경(keypoint 전용)
