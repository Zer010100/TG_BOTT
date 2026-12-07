from os import getenv
import asyncio
from database import init_db
from aiohttp import web
from aiogram import Bot, Dispatcher
from dotenv import load_dotenv
from handlers.routes import router
from config import YANDEX_JS_KEY, BOT_TOKEN


async def serve_map(request: web.Request) -> web.Response:
    with open("index.html", "r", encoding="utf-8") as f:
        html = f.read().replace("{{YANDEX_KEY}}", YANDEX_JS_KEY)
    return web.Response(text=html, content_type="text/html")

async def start_web_server():
    app = web.Application()
    app.router.add_get("/", serve_map)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "127.0.0.1", 8080).start()


async def main():
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)

    init_db()
    await start_web_server()
    print("Бот и сервер карты успешно запущены!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())