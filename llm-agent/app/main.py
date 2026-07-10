from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.exceptions import JolGsmException
from app.routers import llm

app = FastAPI(title="JolGsm AI Server (LLM 생성)")
app.include_router(llm.router)


@app.exception_handler(JolGsmException)
def handle_jolgsm_exception(request: Request, exc: JolGsmException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "error": {"code": exc.code, "message": exc.message}},
    )


@app.exception_handler(RequestValidationError)
def handle_validation_error(request: Request, exc: RequestValidationError):
    # 필수값 누락/형식 오류도 공통 에러 형식 + 400으로 통일 (API.md 공통 상태 코드)
    return JSONResponse(
        status_code=400,
        content={"success": False, "error": {"code": "VALIDATION_ERROR", "message": str(exc.errors())}},
    )
