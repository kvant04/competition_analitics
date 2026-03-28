"""
Сервис для работы с OpenAI API
"""
import json
import re
from typing import Any, Optional

from openai import OpenAI

from backend.config import settings
from backend.models.schemas import CompetitorAnalysis, ImageAnalysis


def _clamp_int_score(value: Any, default: int = 0) -> int:
    try:
        x = int(value)
    except (TypeError, ValueError):
        return default
    return max(0, min(10, x))


class OpenAIService:
    """Сервис для анализа через OpenAI"""

    def __init__(self):
        self._client: Optional[OpenAI] = None
        self.model = settings.openai_model
        self.vision_model = settings.openai_vision_model

    @property
    def client(self) -> OpenAI:
        if self._client is None:
            key = (settings.openai_api_key or "").strip()
            if not key:
                raise ValueError(
                    "Не задан OPENAI_API_KEY. Создайте .env в корне проекта "
                    "(шаблон — env.example.txt)."
                )
            self._client = OpenAI(api_key=key)
        return self._client

    def _parse_json_response(self, content: str) -> dict:
        json_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", content)
        if json_match:
            content = json_match.group(1)

        json_match = re.search(r"\{[\s\S]*\}", content)
        if json_match:
            content = json_match.group(0)

        try:
            return json.loads(content)
        except json.JSONDecodeError:
            return {}

    def _loads_json_message(self, content: Optional[str]) -> dict:
        raw = (content or "").strip()
        if not raw:
            return {}
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return self._parse_json_response(raw)

    async def analyze_text(self, text: str) -> CompetitorAnalysis:
        prompt = f"""
Ты — эксперт по анализу конкурентов в маркетинге и UX.

Проанализируй текст конкурента и верни строго JSON.

Формат ответа:

{{
  "strengths": ["..."],
  "weaknesses": ["..."],
  "unique_value": ["..."],
  "recommendations": ["..."],
  "summary": "...",
  "clarity_score": 0-10,
  "conversion_potential": 0-10,
  "animation_potential": 0-10
}}

Где:
- clarity_score — насколько понятен текст
- conversion_potential — насколько текст продаёт
- animation_potential — насколько текст можно усилить анимацией/визуалом

Текст:
{text}
"""

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=2000,
            response_format={"type": "json_object"},
        )

        data = self._loads_json_message(response.choices[0].message.content)

        return CompetitorAnalysis(
            strengths=data.get("strengths", []) or [],
            weaknesses=data.get("weaknesses", []) or [],
            unique_value=data.get("unique_value", []) or [],
            recommendations=data.get("recommendations", []) or [],
            summary=data.get("summary", "") or "",
            clarity_score=_clamp_int_score(data.get("clarity_score"), 0),
            conversion_potential=_clamp_int_score(
                data.get("conversion_potential"), 0
            ),
            animation_potential=_clamp_int_score(
                data.get("animation_potential"), 0
            ),
        )

    async def analyze_image(
        self, image_base64: str, mime_type: str = "image/jpeg"
    ) -> ImageAnalysis:
        prompt = """
Ты — эксперт по UX/UI и маркетинговому дизайну.

Проанализируй изображение и верни строго JSON.

Формат:

{
  "description": "...",
  "insights": ["..."],
  "design_score": 0-10,
  "clarity_score": 0-10,
  "conversion_potential": 0-10,
  "animation_potential": 0-10,
  "recommendations": ["..."]
}

Где:
- design_score — качество дизайна
- clarity_score — понятность визуала
- conversion_potential — насколько это продаёт
- animation_potential — можно ли усилить через анимацию

Отвечай только JSON без текста.
"""

        response = self.client.chat.completions.create(
            model=self.vision_model,
            messages=[
                {"role": "system", "content": prompt},
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": "Проанализируй изображение по инструкции выше.",
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{image_base64}"
                            },
                        },
                    ],
                },
            ],
            temperature=0.7,
            max_tokens=2000,
            response_format={"type": "json_object"},
        )

        data = self._loads_json_message(response.choices[0].message.content)

        return ImageAnalysis(
            description=data.get("description", "") or "",
            insights=data.get("insights", []) or [],
            design_score=_clamp_int_score(data.get("design_score"), 5),
            clarity_score=_clamp_int_score(data.get("clarity_score"), 5),
            conversion_potential=_clamp_int_score(
                data.get("conversion_potential"), 5
            ),
            animation_potential=_clamp_int_score(
                data.get("animation_potential"), 5
            ),
            recommendations=data.get("recommendations", []) or [],
        )

    async def analyze_parsed_content(
        self,
        title: Optional[str],
        h1: Optional[str],
        paragraph: Optional[str],
    ) -> CompetitorAnalysis:
        content_parts = []
        if title:
            content_parts.append(f"Заголовок страницы (title): {title}")
        if h1:
            content_parts.append(f"Главный заголовок (H1): {h1}")
        if paragraph:
            content_parts.append(f"Первый абзац: {paragraph}")

        combined_text = "\n\n".join(content_parts)

        if not combined_text.strip():
            return CompetitorAnalysis(
                summary="Не удалось извлечь контент для анализа"
            )

        return await self.analyze_text(combined_text)


openai_service = OpenAIService()
