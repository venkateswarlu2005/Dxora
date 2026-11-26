from fastapi import APIRouter, Depends, HTTPException

from app.config import get_settings
from app.core.exceptions import LinkAnalysisError
from app.schemas import LinkRequest, LinkResponse
from app.services.analysis_service import AnalysisService

router = APIRouter()


_service: AnalysisService | None = None


def get_service() -> AnalysisService:
    global _service
    if _service is None:
        _service = AnalysisService(get_settings())
    return _service


@router.post("/link-analysis", response_model=LinkResponse)
async def link_analysis(request: LinkRequest, service: AnalysisService = Depends(get_service)):
    try:
        return await service.analyze(str(request.url))
    except LinkAnalysisError as exc:
        raise HTTPException(
            status_code=exc.status_code, detail={"code": exc.code, "message": exc.public_message}
        ) from exc
