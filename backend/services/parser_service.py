"""
Сервис для парсинга веб-страниц (httpx и Selenium для страниц с JS)
"""
from dataclasses import dataclass
from typing import Optional, Tuple

import anyio
import httpx
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

from backend.config import settings


@dataclass
class ParseResult:
    title: Optional[str] = None
    h1: Optional[str] = None
    first_paragraph: Optional[str] = None
    error: Optional[str] = None
    resolved_url: Optional[str] = None


class ParserService:
    """Парсинг веб-страниц"""

    def __init__(self):
        self.timeout = settings.parser_timeout
        self.user_agent = settings.parser_user_agent

    def _normalize_url(self, url: str) -> str:
        if not url.startswith(("http://", "https://")):
            return "https://" + url
        return url

    def _extract_from_html(self, html: str) -> Tuple[Optional[str], Optional[str], Optional[str]]:
        soup = BeautifulSoup(html, "lxml")

        title = None
        title_tag = soup.find("title")
        if title_tag:
            title = title_tag.get_text(strip=True)

        h1 = None
        h1_tag = soup.find("h1")
        if h1_tag:
            h1 = h1_tag.get_text(strip=True)

        first_paragraph = None
        main_content = soup.find(["main", "article"]) or soup.find("body")
        if main_content:
            for p in main_content.find_all("p"):
                text = p.get_text(strip=True)
                if len(text) > 50:
                    first_paragraph = text[:500]
                    break

        return title, h1, first_paragraph

    def _fetch_html_selenium(self, url: str) -> Tuple[str, str]:
        """Возвращает (html, current_url)."""
        opts = Options()
        if settings.selenium_headless:
            opts.add_argument("--headless=new")
        opts.add_argument("--no-sandbox")
        opts.add_argument("--disable-dev-shm-usage")
        opts.add_argument("--disable-gpu")
        opts.add_argument("--window-size=1920,1080")
        opts.add_argument(f"--user-agent={self.user_agent}")
        opts.add_argument("--lang=ru-RU,ru,en-US,en")

        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=opts)
        try:
            driver.set_page_load_timeout(settings.selenium_page_load_timeout)
            driver.get(url)
            html = driver.page_source
            resolved = driver.current_url
            return html, resolved
        finally:
            driver.quit()

    async def _fetch_html_httpx(self, url: str) -> str:
        async with httpx.AsyncClient(
            timeout=self.timeout,
            follow_redirects=True,
        ) as client:
            response = await client.get(
                url,
                headers={"User-Agent": self.user_agent},
            )
            response.raise_for_status()
            return response.text

    async def parse_url(self, url: str) -> ParseResult:
        url = self._normalize_url(url)

        html: Optional[str] = None
        resolved_url: Optional[str] = url

        try:
            if settings.parser_use_selenium:
                try:

                    def run_selenium():
                        return self._fetch_html_selenium(url)

                    html, resolved_url = await anyio.to_thread.run_sync(run_selenium)
                except Exception as sel_err:
                    try:
                        html = await self._fetch_html_httpx(url)
                        resolved_url = url
                    except Exception:
                        return ParseResult(
                            error=f"Selenium: {sel_err}",
                            resolved_url=url,
                        )
            else:
                html = await self._fetch_html_httpx(url)

        except httpx.TimeoutException:
            return ParseResult(error="Превышено время ожидания запроса", resolved_url=url)
        except httpx.HTTPStatusError as e:
            return ParseResult(
                error=f"HTTP ошибка: {e.response.status_code}",
                resolved_url=url,
            )
        except httpx.RequestError as e:
            return ParseResult(error=f"Ошибка запроса: {str(e)}", resolved_url=url)
        except Exception as e:
            return ParseResult(error=f"Неизвестная ошибка: {str(e)}", resolved_url=url)

        if not html:
            return ParseResult(error="Пустой ответ страницы", resolved_url=resolved_url)

        title, h1, first_paragraph = self._extract_from_html(html)
        return ParseResult(
            title=title,
            h1=h1,
            first_paragraph=first_paragraph,
            resolved_url=resolved_url or url,
        )


parser_service = ParserService()
