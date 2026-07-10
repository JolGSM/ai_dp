from fastapi import APIRouter, Depends

from app.core.security import get_current_user
from app.schemas.common import SuccessResponse
from app.schemas.llm_feedback import GenerateRequest, GenerateResponse
from app.services import llm_service

router = APIRouter(prefix="/llm", tags=["LLM"])


@router.post("/generate", response_model=SuccessResponse[GenerateResponse], status_code=200)
async def generate_feedback(
    payload: GenerateRequest,
    user_id: int = Depends(get_current_user),  # 사용자 토큰 패스스루 검증 (컨벤션 9)
):
    result = await llm_service.generate_feedback(payload.feedback_type, payload.context)
    return SuccessResponse(data=result)
