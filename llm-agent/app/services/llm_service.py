from app.agents import feedback_graph
from app.schemas.llm_feedback import GenerateResponse


async def generate_feedback(feedback_type: str, context: dict) -> GenerateResponse:
    content = await feedback_graph.run_feedback_graph(feedback_type, context)
    return GenerateResponse(content=content)
