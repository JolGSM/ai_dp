# 기여 가이드

이 프로젝트에 기여하실 때 따를 가이드라인입니다.

## 개발 환경 설정

### llm-agent

```bash
cd llm-agent
cp .env.example .env
uv sync
```

Ollama 서버 필수:
```bash
ollama pull exaone3.5:7.8b
ollama serve
```

### detection-ai

```bash
cd detection-ai
cp .env.example .env
uv sync
```

모델 파일 필수: `model_checkpoints/best.pt` (RT-DETR)

## 코드 스타일

### Python 버전
- Python 3.11+
- Type hints 필수
- Black 포맷팅 권장

### 커밋 메시지
```
<type>(<scope>): <subject>

<body>

<footer>
```

**Type**: feat, fix, docs, style, refactor, perf, test, chore
**Scope**: llm-agent, detection-ai, config, docs
**Subject**: 명령조, 소문자, 50자 이내

예시:
```
feat(detection-ai): PERCLOS 윈도우 크기 설정 가능하게 변경

- Config에 perclos_window_sec 파라미터 추가
- 기본값: 60초 (1800 프레임 @ 30fps)
- 프로덕션: 120초 권장

Fixes #42
```

## 테스트

### llm-agent
```bash
cd llm-agent
uv run pytest tests/ -v
```

### detection-ai
```bash
cd detection-ai
uv run pytest tests/ -v

# 데모 모드 테스트 (실제 웹캠 필요)
python -m detection_ai --demo --session-id test-session
```

## 풀 리퀘스트 체크리스트

- [ ] 브랜치는 `develop-*` 이름으로 생성
- [ ] 커밋 메시지가 가이드라인 준수
- [ ] 타입 힌팅 완료 (`mypy` 통과)
- [ ] 로깅 추가됨 (적절한 레벨)
- [ ] 에러 처리 추가됨
- [ ] 문서 업데이트됨
- [ ] 테스트 추가됨 (해당하는 경우)
- [ ] .env 파일 변경 시 .env.example, .env.production도 업데이트

## 설계 원칙

### 마이크로서비스
- llm-agent와 detection-ai는 완전히 독립적
- HTTP/비동기를 통해서만 통신
- 각자 설정과 의존성 보유

### 성능
- detection-ai: 웹캠 캡처 → 추론 → 이벤트 전송 파이프라인 최소 지연
- llm-agent: Ollama 응답 시간 로깅으로 모니터링

### 안정성
- JWT 토큰 검증 (llm-agent)
- 예외 처리: 초기화 오류 발생 후 명확한 로깅
- 재시도 없음 (백엔드 책임)
- 데모 모드 지원으로 네트워크 없이도 로컬 테스트

## 문서

- 코드 변경 시 ARCHITECTURE.md 업데이트
- 새 기능은 llm-agent/README.md 또는 detection-ai/README.md에 추가
- 환경변수 추가 시 .env.example 업데이트

## 문제 보고

버그 리포트:
1. 재현 방법 명시
2. 예상 동작 vs 실제 동작
3. 로그 출력 (DEBUG 레벨)
4. 환경 정보 (Python 버전, OS 등)

## 성능 최적화

### detection-ai
- YOLO 모델 경량화는 신중히 (성능 vs 정확도 트레이드오프)
- PERCLOS 윈도우 크기 조정은 설정에서만
- 메모리 누수 모니터링 (프레임 처리 루프)

### llm-agent
- Ollama 타임아웃 조정 (느린 네트워크 환경 고려)
- 로깅 레벨: 프로덕션에서는 INFO 이상만

## 보안

- `.env` 파일은 절대 커밋하지 말 것
- API 키는 환경변수로만 관리
- JWT_SECRET_KEY는 프로덕션에서 충분히 복잡하게
- BACKEND_API_KEY 사용 권장 (선택이 아닌 필수)

## 질문 & 논의

- GitHub Issues: 버그, 기능 요청
- Discussions: 아이디어, 설계 결정 논의

---

**감사합니다!** 🙏
