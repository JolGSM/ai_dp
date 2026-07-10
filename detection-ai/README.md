# detection-ai

졸음·딴짓 감지 AI (YOLOv8 부위 감지 + 시간 규칙 이벤트 판정).
설계와 파이프라인 상세는 [ai-planing.md](ai-planing.md) 참고.

## 사용법 (detection-ai/ 에서 실행)

```bash
# 1. 의존성 설치 (CUDA torch 포함)
uv sync

# 2. 데이터 서브셋 추출 (환경별 인물 단위 샘플링)
uv run python scripts/extract_dataset.py --persons-per-env 10

# 3. YOLO 형식 변환
uv run python scripts/convert_to_yolo.py

# 4. 라벨 눈검수 (data/label_preview/ 에 저장됨)
uv run python scripts/visualize_labels.py --count 8

# 5. 학습
uv run python scripts/train.py --epochs 40

# 6. 실시간 웹캠 데모 (q 키로 종료)
uv run python -m detection_ai.realtime --weights runs/detect/train/weights/best.pt

# 테스트
uv run pytest
```

## 백엔드 연동

이벤트 종료 시 `POST /ai/cv/sessions/{session_id}/events` 로 전송한다.
아래 환경변수가 모두 설정된 경우에만 전송하고, 없으면 콘솔 출력만 한다.

```
DETECTION_BACKEND_URL   # 예: http://localhost:8000/api/v1
DETECTION_ACCESS_TOKEN  # Bearer 토큰
DETECTION_SESSION_ID    # 학습 세션 ID
```
