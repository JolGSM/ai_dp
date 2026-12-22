from fastapi import FastAPI

app = FastAPI(title="JolGSM Chatbot")


@app.get("/health")
def health():
    return {"status": "ok"}
