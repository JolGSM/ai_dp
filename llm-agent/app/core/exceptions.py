class JolGsmException(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code


class AuthTokenInvalid(JolGsmException):
    def __init__(self):
        super().__init__(
            code="AUTH_TOKEN_INVALID",
            message="유효하지 않은 토큰입니다.",
            status_code=401,
        )


class AiNotConfigured(JolGsmException):
    def __init__(self):
        super().__init__(
            code="AI_NOT_CONFIGURED",
            message="LLM 제공자 설정이 올바르지 않습니다. 운영팀에 문의하세요.",
            status_code=503,
        )


class AiServiceUnavailable(JolGsmException):
    def __init__(self):
        super().__init__(
            code="AI_SERVICE_UNAVAILABLE",
            message="LLM 호출에 실패했습니다. 잠시 후 다시 시도하세요.",
            status_code=503,
        )
