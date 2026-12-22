"""W-Ai API bootstrap. No external providers or private source dependencies."""
from fastapi import FastAPI

app = FastAPI(title="W-Ai API", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "w-ai-api", "version": "0.1.0"}
