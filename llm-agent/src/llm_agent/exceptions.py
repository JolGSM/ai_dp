from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse


class AppError(Exception):
    def __init__(self, code: str, message: str, status_code: int):
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class AuthTokenInvalid(AppError):
    def __init__(self, message: str = "Invalid or expired token"):
        super().__init__("AUTH_TOKEN_INVALID", message, status.HTTP_401_UNAUTHORIZED)


class AiNotConfigured(AppError):
    def __init__(self, message: str = "ANTHROPIC_API_KEY or Ollama is not configured"):
        super().__init__("AI_NOT_CONFIGURED", message, status.HTTP_503_SERVICE_UNAVAILABLE)


class AiServiceUnavailable(AppError):
    def __init__(self, message: str = "Claude API or Ollama service is temporarily unavailable"):
        super().__init__("AI_SERVICE_UNAVAILABLE", message, status.HTTP_503_SERVICE_UNAVAILABLE)


def register_exception_handlers(app: FastAPI):
    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError):
        return JSONResponse(
            status_code=exc.status_code,
            content={"success": False, "error": {"code": exc.code, "message": exc.message}},
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"success": False, "error": {"code": "INTERNAL_ERROR", "message": str(exc)}},
        )
