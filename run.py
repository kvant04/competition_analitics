"""
Скрипт запуска приложения Мониторинг конкурентов
"""
import uvicorn

from backend.config import settings
from backend.main import app  # для: uvicorn run:app --reload

if __name__ == "__main__":
    print("Запуск сервера Мониторинг конкурентов...")
    print(f"Адрес: http://localhost:{settings.api_port}")
    print(f"Документация: http://localhost:{settings.api_port}/docs")
    print("-" * 50)

    uvicorn.run(
        "backend.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True,
    )
