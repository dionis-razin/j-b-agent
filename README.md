# AI Job Agent (Windows Edition)

Агент ищет свежие вакансии (hh.ru, Хабр Карьера, Telegram-каналы, Greenhouse), оценивает их через Gemini,
переделывает резюме строго по твоему `master_resume.yaml`, собирает одностраничный PDF и присылает
уведомление с файлом в Telegram.

## Быстрый старт на Windows (PowerShell)

1. Распакуй архив и открой папку `job-agent` в терминале (PowerShell или VS Code).
2. Создай виртуальное окружение и активируй его:
   ```powershell
   python -m venv .venv
   .venv\Scripts\activate
   ```
   *(Если PowerShell ругается на политику выполнения скриптов, выполни один раз:
   `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`)*
3. Установи зависимости и движок Chromium для генерации PDF:
   ```powershell
   pip install -r requirements.txt
   playwright install chromium
   ```
4. Создай файл `.env` из шаблона и впиши свои ключи (`GEMINI_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`):
   ```powershell
   copy .env.example .env
   ```
5. Заполни `master_resume.yaml` своими данными и проектами.
6. Запусти тестовый прогон (один цикл):
   ```powershell
   python main.py --once
   ```
   Или просто двойным кликом запусти `test_once.bat` (для постоянной работы — `run_forever.bat`).
