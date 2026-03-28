"""
Главный модуль FastAPI приложения
Мониторинг конкурентов - MVP ассистент
"""
import asyncio
import base64

import uvicorn
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.config import settings
from backend.models.schemas import (
    HistoryResponse,
    ImageAnalysisResponse,
    ParseBatchItemResult,
    ParseBatchResponse,
    ParseDemoRequest,
    ParseDemoResponse,
    ParsedContent,
    TextAnalysisRequest,
    TextAnalysisResponse,
)
from backend.services.history_service import history_service
from backend.services.openai_service import openai_service
from backend.services.parser_service import parser_service

app = FastAPI(
    title="Мониторинг конкурентов",
    description="MVP ассистент для анализа конкурентов с поддержкой текста и изображений",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

FRONTEND_DIR = settings.frontend_dir


async def _parse_and_analyze_url(input_url: str) -> ParseDemoResponse:
    """Парсинг + анализ + запись в историю (один URL)."""
    result = await parser_service.parse_url(input_url)

    if result.error:
        return ParseDemoResponse(success=False, error=result.error)

    analysis = await openai_service.analyze_parsed_content(
        title=result.title,
        h1=result.h1,
        paragraph=result.first_paragraph,
    )

    display_url = result.resolved_url or input_url
    parsed_content = ParsedContent(
        url=display_url,
        title=result.title,
        h1=result.h1,
        first_paragraph=result.first_paragraph,
        analysis=analysis,
    )

    response_summary = (
        (analysis.summary or "").strip()[:500]
        if analysis and (analysis.summary or "").strip()
        else f"Title: {result.title or 'N/A'}; H1: {result.h1 or '—'}"
    )
    history_service.add_entry(
        request_type="parse",
        request_summary=f"URL: {input_url}",
        response_summary=response_summary,
    )

    return ParseDemoResponse(success=True, data=parsed_content)


@app.get("/")
async def root():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.post("/analyze_text", response_model=TextAnalysisResponse)
async def analyze_text(request: TextAnalysisRequest):
    try:
        analysis = await openai_service.analyze_text(request.text)

        history_service.add_entry(
            request_type="text",
            request_summary=request.text[:100] + "..."
            if len(request.text) > 100
            else request.text,
            response_summary=analysis.summary,
        )

        return TextAnalysisResponse(success=True, analysis=analysis)
    except Exception as e:
        return TextAnalysisResponse(success=False, error=str(e))


@app.post("/analyze_image", response_model=ImageAnalysisResponse)
async def analyze_image(file: UploadFile = File(...)):
    allowed_types = ["image/jpeg", "image/png", "image/gif", "image/webp"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Неподдерживаемый тип файла. Разрешены: {', '.join(allowed_types)}",
        )

    try:
        content = await file.read()
        image_base64 = base64.b64encode(content).decode("utf-8")

        analysis = await openai_service.analyze_image(
            image_base64=image_base64,
            mime_type=file.content_type or "image/jpeg",
        )

        history_service.add_entry(
            request_type="image",
            request_summary=f"Изображение: {file.filename}",
            response_summary=analysis.description[:200]
            if analysis.description
            else "Анализ изображения",
        )

        return ImageAnalysisResponse(success=True, analysis=analysis)
    except Exception as e:
        return ImageAnalysisResponse(success=False, error=str(e))


@app.post("/parse_demo", response_model=ParseDemoResponse)
async def parse_demo(request: ParseDemoRequest):
    try:
        return await _parse_and_analyze_url(request.url)
    except Exception as e:
        return ParseDemoResponse(success=False, error=str(e))


@app.post("/parse_competitors", response_model=ParseBatchResponse)
async def parse_competitors():
    """
    Обходит все URL из `COMPETITOR_URLS` в `.env` (через запятую).
    Для каждого: парсинг, анализ, отдельная запись в историю.
    """
    urls = settings.competitor_url_list
    if not urls:
        raise HTTPException(
            status_code=400,
            detail=(
                "Список пуст: задайте COMPETITOR_URLS в .env, "
                "например: COMPETITOR_URLS=https://a.com,https://b.com"
            ),
        )

    conc = max(1, min(settings.parse_batch_concurrency, len(urls)))
    sem = asyncio.Semaphore(conc)

    async def run_one(url: str) -> ParseBatchItemResult:
        async with sem:
            try:
                r = await _parse_and_analyze_url(url)
                if r.success and r.data:
                    return ParseBatchItemResult(url=url, success=True, data=r.data)
                return ParseBatchItemResult(
                    url=url,
                    success=False,
                    error=r.error or "Неизвестная ошибка",
                )
            except Exception as e:
                return ParseBatchItemResult(url=url, success=False, error=str(e))

    results = await asyncio.gather(*[run_one(u) for u in urls])
    succeeded = sum(1 for x in results if x.success)

    return ParseBatchResponse(
        total=len(urls),
        succeeded=succeeded,
        failed=len(urls) - succeeded,
        results=list(results),
    )


@app.get("/history", response_model=HistoryResponse)
async def get_history():
    items = history_service.get_history()
    return HistoryResponse(items=items, total=len(items))


@app.delete("/history")
async def clear_history():
    history_service.clear_history()
    return {"success": True, "message": "История очищена"}


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "Competitor Monitor",
        "version": "1.0.0",
    }


app.mount(
    "/static",
    StaticFiles(directory=str(FRONTEND_DIR)),
    name="static",
)


if __name__ == "__main__":
    uvicorn.run(
        "backend.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True,
    )
