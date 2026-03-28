"""HTML для QTextBrowser (экранирование пользовательского текста)."""
from __future__ import annotations

import html
from typing import Any, List, Optional


def esc(x: Any) -> str:
    return html.escape(str(x) if x is not None else "")


def _score_bar(label: str, value: int) -> str:
    v = max(0, min(10, int(value) if value is not None else 0))
    pct = v * 10
    return f"""
    <div style="margin-bottom:12px;">
      <div style="display:flex;justify-content:space-between;color:#94a3b8;font-size:13px;">
        <span>{esc(label)}</span><span style="color:#22d3ee;">{v}/10</span>
      </div>
      <div style="height:8px;background:#0d1320;border-radius:4px;overflow:hidden;">
        <div style="height:100%;width:{pct}%;background:linear-gradient(90deg,#06b6d4,#22d3ee);border-radius:4px;"></div>
      </div>
    </div>
    """


def _list_block(title: str, items: Optional[List[str]], color: str = "#22d3ee") -> str:
    if not items:
        return ""
    lis = "".join(f"<li style='margin:6px 0;color:#94a3b8;'>{esc(i)}</li>" for i in items)
    return f"""
    <div style="margin:16px 0;padding:16px;background:#1a2234;border-left:3px solid {color};border-radius:8px;">
      <h3 style="margin:0 0 10px 0;color:{color};font-size:15px;">{esc(title)}</h3>
      <ul style="margin:0;padding-left:20px;">{lis}</ul>
    </div>
    """


def format_text_analysis(d: dict) -> str:
    parts = [
        '<div style="padding:8px 0;">',
        '<h3 style="color:#22d3ee;">Оценки</h3>',
        _score_bar("Понятность текста", d.get("clarity_score", 0)),
        _score_bar("Конверсионный потенциал", d.get("conversion_potential", 0)),
        _score_bar("Потенциал анимации / визуала", d.get("animation_potential", 0)),
        "</div>",
        _list_block("Сильные стороны", d.get("strengths")),
        _list_block("Слабые стороны", d.get("weaknesses"), "#f59e0b"),
        _list_block("Уникальная ценность", d.get("unique_value")),
        _list_block("Рекомендации", d.get("recommendations")),
    ]
    if d.get("summary"):
        parts.append(
            f"""<div style="margin:16px 0;padding:16px;background:rgba(6,182,212,0.08);
            border-radius:8px;border-left:3px solid #22d3ee;"><p style="margin:0;color:#f1f5f9;">
            {esc(d["summary"])}</p></div>"""
        )
    return "".join(parts)


def format_image_analysis(d: dict) -> str:
    parts = [
        f"""<div style="margin:16px 0;padding:16px;background:#1a2234;border-radius:8px;">
        <h3 style="color:#22d3ee;margin-top:0;">Описание</h3>
        <p style="color:#94a3b8;margin:0;">{esc(d.get("description", ""))}</p></div>""",
        '<div style="padding:8px 0;"><h3 style="color:#22d3ee;">Оценки</h3>',
        _score_bar("Качество дизайна", d.get("design_score", 0)),
        _score_bar("Понятность визуала", d.get("clarity_score", 0)),
        _score_bar("Конверсионный потенциал", d.get("conversion_potential", 0)),
        _score_bar("Потенциал анимации", d.get("animation_potential", 0)),
        "</div>",
        _list_block("Инсайты", d.get("insights")),
        _list_block("Рекомендации", d.get("recommendations")),
    ]
    return "".join(parts)


def format_parsed_content(data: dict) -> str:
    parts = [
        f"""<div style="font-family:monospace;font-size:12px;background:#0d1320;padding:12px;
        border-radius:8px;margin-bottom:12px;color:#94a3b8;">
        <div><span style="color:#06b6d4;">URL:</span> {esc(data.get("url"))}</div>
        <div><span style="color:#06b6d4;">Title:</span> {esc(data.get("title"))}</div>
        <div><span style="color:#06b6d4;">H1:</span> {esc(data.get("h1"))}</div>
        <div><span style="color:#06b6d4;">Абзац:</span> {esc(data.get("first_paragraph"))}</div>
        </div>"""
    ]
    if data.get("analysis"):
        parts.append(format_text_analysis(data["analysis"]))
    return "".join(parts)


def format_batch(batch: dict) -> str:
    out = [
        f"""<div style="padding:12px;margin-bottom:16px;background:rgba(6,182,212,0.1);
        border-radius:8px;"><strong>Пакет:</strong> успешно {batch.get("succeeded", 0)} из {batch.get("total", 0)}
        (ошибок: {batch.get("failed", 0)})</div>"""
    ]
    for r in batch.get("results", []):
        u = r.get("url", "")
        out.append(
            f'<h3 style="color:#22d3ee;border-bottom:1px solid #1e293b;padding-bottom:6px;">{esc(u)}</h3>'
        )
        if r.get("success") and r.get("data"):
            out.append(format_parsed_content(r["data"]))
        else:
            out.append(
                f'<p style="color:#ef4444;">{esc(r.get("error", "Ошибка"))}</p>'
            )
    return "".join(out)


def wrap_html(body: str) -> str:
    return f"""<html><head><meta charset="utf-8"/></head>
    <body style="background:#0a0f1c;color:#f1f5f9;font-family:Segoe UI,sans-serif;
    font-size:14px;margin:12px;">{body}</body></html>"""
