"""
Логика десктопа: те же шаги, что API FastAPI, без HTTP-сервера.
"""
from __future__ import annotations

import asyncio
import base64
import mimetypes
from pathlib import Path
from typing import Optional

from backend.config import settings
from backend.models.schemas import (
    ParseBatchItemResult,
    ParseBatchResponse,
    ParsedContent,
    ParseDemoResponse,
)
from backend.services.history_service import history_service
from backend.services.openai_service import openai_service
from backend.services.parser_service import parser_service

ALLOWED_IMAGE = {"image/jpeg", "image/png", "image/gif", "image/webp"}


async def parse_and_analyze_url(input_url: str) -> ParseDemoResponse:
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


async def analyze_text_desktop(text: str) -> tuple[bool, Optional[dict], Optional[str]]:
    try:
        analysis = await openai_service.analyze_text(text)
        history_service.add_entry(
            request_type="text",
            request_summary=text[:100] + "..." if len(text) > 100 else text,
            response_summary=analysis.summary,
        )
        return True, analysis.model_dump(), None
    except Exception as e:
        return False, None, str(e)


async def analyze_image_path(path: str) -> tuple[bool, Optional[dict], Optional[str]]:
    p = Path(path)
    mime = mimetypes.guess_type(str(p))[0] or "image/jpeg"
    if mime not in ALLOWED_IMAGE:
        return False, None, f"Неподдерживаемый тип. Разрешены: {', '.join(ALLOWED_IMAGE)}"
    try:
        raw = p.read_bytes()
        b64 = base64.b64encode(raw).decode("utf-8")
        analysis = await openai_service.analyze_image(b64, mime)
        history_service.add_entry(
            request_type="image",
            request_summary=f"Изображение: {p.name}",
            response_summary=analysis.description[:200]
            if analysis.description
            else "Анализ изображения",
        )
        return True, analysis.model_dump(), None
    except Exception as e:
        return False, None, str(e)


async def parse_competitors_batch() -> tuple[bool, Optional[dict], Optional[str]]:
    urls = settings.competitor_url_list
    if not urls:
        return False, None, (
            "Задайте COMPETITOR_URLS в .env (URL через запятую)."
        )
    conc = max(1, min(settings.parse_batch_concurrency, len(urls)))
    sem = asyncio.Semaphore(conc)

    async def run_one(url: str) -> ParseBatchItemResult:
        async with sem:
            try:
                r = await parse_and_analyze_url(url)
                if r.success and r.data:
                    return ParseBatchItemResult(
                        url=url, success=True, data=r.data
                    )
                return ParseBatchItemResult(
                    url=url,
                    success=False,
                    error=r.error or "Неизвестная ошибка",
                )
            except Exception as e:
                return ParseBatchItemResult(url=url, success=False, error=str(e))

    results = await asyncio.gather(*[run_one(u) for u in urls])
    succeeded = sum(1 for x in results if x.success)
    batch = ParseBatchResponse(
        total=len(urls),
        succeeded=succeeded,
        failed=len(urls) - succeeded,
        results=list(results),
    )
    return True, batch.model_dump(), None


def run_coro(coro):
    """Запуск async из QThread."""
    return asyncio.run(coro)
