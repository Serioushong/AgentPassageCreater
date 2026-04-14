"""FastAPI application entry point"""
from fastapi import FastAPI

app = FastAPI(title="DailyHotArticle")


@app.get("/health")
async def health_check() -> dict[str, str]:
    """Health check endpoint"""
    return {"status": "ok"}