from fastapi import FastAPI
from obot_rag.router import router as obot_router

app = FastAPI(title="JolGSM Chatbot")
app.include_router(obot_router)


@app.get("/health")
def health():
    return {"status": "ok"}
