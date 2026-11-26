from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.api.routes import router

app = FastAPI(
    title="Dxora Website Link Analysis API",
    version="1.0.0",
    description="Evidence-grounded website business, competitor, SEO and audience analysis.",
)
app.include_router(router)


@app.exception_handler(Exception)
async def unexpected_error_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={
            "detail": {
                "code": "internal_error",
                "message": "The request could not be completed.",
            }
        },
    )


@app.get("/health", tags=["system"])
async def health():
    return {"status": "ok"}


@app.get("/", tags=["system"])
async def root():
    return {
        "name": "Dxora Website Link Analysis API",
        "status": "running",
        "docs": "/docs",
        "health": "/health",
        "link_analysis": {
            "method": "POST",
            "path": "/link-analysis",
            "request_example": {"url": "https://example.com"},
        },
    }
