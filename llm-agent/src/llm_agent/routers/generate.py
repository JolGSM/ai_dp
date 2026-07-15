from fastapi import APIRouter, Depends, status

from ..auth import verify_token
from ..ollama_client import get_ollama_client
from ..prompt_builder import build_prompts
from ..response_parser import parse_response
from ..schemas import GenerateRequest, GenerateResponse

router = APIRouter(prefix="/llm", tags=["llm"])


@router.post("/generate", response_model=GenerateResponse, status_code=status.HTTP_200_OK)
async def generate_feedback(
    request: GenerateRequest,
    user_data: dict = Depends(verify_token),
) -> GenerateResponse:
    """
    Generate LLM feedback using Ollama.

    - Requires valid JWT token in Authorization header
    - Request includes feedback_type and context dict
    - Returns structured JSON response based on feedback type
    """
    client = get_ollama_client()

    # Build prompts from context
    system_prompt, user_message = build_prompts(request.feedback_type, request.context)

    # Call Ollama
    raw_response = await client.generate(system_prompt, user_message)

    # Parse and structure response
    content = parse_response(request.feedback_type, raw_response)

    return GenerateResponse(content=content)
