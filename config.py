from os import getenv
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = getenv("BOT_TOKEN")
YANDEX_JS_KEY = getenv("YANDEX_JS_KEY")
YANDEX_GEO_KEY = getenv("YANDEX_GEO_KEY")
PUBLIC_WEBAPP_URL = getenv("PUBLIC_WEBAPP_URL")
PUBLIC_WEATHER_KEY = getenv("PUBLIC_WEATHER_KEY")
