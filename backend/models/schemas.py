"""
Pydantic схемы для API
"""
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class TextAnalysisRequest(BaseModel):
    """Запрос на анализ текста"""

    text: str = Field(..., min_length=10, description="Текст для анализа")


class ParseDemoRequest(BaseModel):
    """Запрос на парсинг URL"""

    url: str = Field(..., description="URL для парсинга")


class CompetitorAnalysis(BaseModel):
    """Структурированный анализ конкурента"""

    strengths: List[str] = Field(
        default_factory=list, description="Сильные стороны"
    )
    weaknesses: List[str] = Field(
        default_factory=list, description="Слабые стороны"
    )
    unique_value: List[str] = Field(
        default_factory=list, description="Уникальная ценность (УТП)"
    )
    recommendations: List[str] = Field(
        default_factory=list, description="Рекомендации"
    )
    summary: str = Field("", description="Общее резюме")
    clarity_score: int = Field(0, ge=0, le=10, description="Понятность текста")
    conversion_potential: int = Field(
        0, ge=0, le=10, description="Конверсионный потенциал"
    )
    animation_potential: int = Field(
        0, ge=0, le=10, description="Потенциал усиления анимацией/визуалом"
    )


class ImageAnalysis(BaseModel):
    """Анализ изображения"""

    description: str = Field("", description="Описание изображения")
    insights: List[str] = Field(
        default_factory=list, description="Инсайты по дизайну и UX"
    )
    design_score: int = Field(0, ge=0, le=10, description="Качество дизайна")
    clarity_score: int = Field(0, ge=0, le=10, description="Понятность визуала")
    conversion_potential: int = Field(
        0, ge=0, le=10, description="Насколько продаёт"
    )
    animation_potential: int = Field(
        0, ge=0, le=10, description="Потенциал усиления анимацией"
    )
    recommendations: List[str] = Field(
        default_factory=list, description="Рекомендации"
    )


class ParsedContent(BaseModel):
    """Результат парсинга страницы"""

    url: str
    title: Optional[str] = None
    h1: Optional[str] = None
    first_paragraph: Optional[str] = None
    analysis: Optional[CompetitorAnalysis] = None
    error: Optional[str] = None


class TextAnalysisResponse(BaseModel):
    """Ответ на анализ текста"""

    success: bool
    analysis: Optional[CompetitorAnalysis] = None
    error: Optional[str] = None


class ImageAnalysisResponse(BaseModel):
    """Ответ на анализ изображения"""

    success: bool
    analysis: Optional[ImageAnalysis] = None
    error: Optional[str] = None


class ParseDemoResponse(BaseModel):
    """Ответ на парсинг"""

    success: bool
    data: Optional[ParsedContent] = None
    error: Optional[str] = None


class ParseBatchItemResult(BaseModel):
    """Результат парсинга одного URL из списка конкурентов"""

    url: str
    success: bool
    data: Optional[ParsedContent] = None
    error: Optional[str] = None


class ParseBatchResponse(BaseModel):
    """Ответ на пакетный парсинг COMPETITOR_URLS"""

    total: int
    succeeded: int
    failed: int
    results: List[ParseBatchItemResult]


class HistoryItem(BaseModel):
    """Элемент истории"""

    id: str
    timestamp: datetime
    request_type: str
    request_summary: str
    response_summary: str


class HistoryResponse(BaseModel):
    """Ответ со списком истории"""

    items: List[HistoryItem]
    total: int
