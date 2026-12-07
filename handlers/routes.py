import aiohttp
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import (
    Message,
    CallbackQuery,
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    WebAppInfo
)
from aiogram.fsm.context import FSMContext
from config import YANDEX_GEO_KEY, PUBLIC_WEBAPP_URL, PUBLIC_WEATHER_KEY
from forms.users import Form
from database import save_user, get_user_city

router = Router()


async def get_weather(city: str) -> str | None:
    url = f"https://api.openweathermap.org/data/2.5/weather?q={city},RU&appid={PUBLIC_WEATHER_KEY}&units=metric&lang=ru"
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            if resp.status == 200:
                data = await resp.json()
                temp = data["main"]["temp"]
                feels_like = data["main"]["feels_like"]
                desc = data["weather"][0]["description"].capitalize()
                humidity = data["main"]["humidity"]
                wind = data["wind"]["speed"]

                return (
                    f"🌍 <b>Погода в городе {data['name']}:</b>\n\n"
                    f"🌡 Температура: {temp}°C (ощущается как {feels_like}°C)\n"
                    f"☁️ Описание: {desc}\n"
                    f"💧 Влажность: {humidity}%\n"
                    f"💨 Ветер: {wind} м/с"
                )
            elif resp.status == 404:
                return None
            else:
                return "⚠️ Ошибка при получении данных. Попробуйте позже."


async def send_city_weather(message: Message, city_name_query: str) -> bool:
    weather_text = await get_weather(city_name_query)
    if weather_text is None:
        return False

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="🔍 Выбрать другой город",
                callback_data="change_weather_city"
            )
        ]
    ])

    await message.answer(
        weather_text,
        reply_markup=keyboard,
        parse_mode="HTML"
    )
    return True


async def get_city_coords(city_name: str):
    url = "https://geocoding-api.open-meteo.com/v1/search"
    params = {
        "name": city_name,
        "count": 1,
        "language": "ru",
        "format": "json"
    }
    async with aiohttp.ClientSession() as session:
        async with session.get(url, params=params) as resp:
            if resp.status != 200:
                print(f"Ошибка геокодера: {resp.status}")
                return None
            data = await resp.json()
            results = data.get("results")
            if not results:
                return None

            place = results[0]
            official_name = place.get("name", city_name)
            region = place.get("admin1", "")
            country = place.get("country", "")
            description = ", ".join(filter(None, [region, country]))
            return official_name, description, float(place["latitude"]), float(place["longitude"])


async def send_city_map(message: Message, city_name_query: str) -> bool:
    city_data = await get_city_coords(city_name_query)
    if not city_data:
        return False

    city_name, description, lat, lon = city_data
    city_map_url = f"{PUBLIC_WEBAPP_URL}/?lat={lat}&lon={lon}"

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text=f"🗺 Открыть карту: {city_name}",
                web_app=WebAppInfo(url=city_map_url)
            )
        ],
        [
            InlineKeyboardButton(
                text="🔍 Выбрать другой город",
                callback_data="change_map_city"
            )
        ]
    ])

    await message.answer(
        f"🏙 <b>{city_name}</b> ({description})",
        reply_markup=keyboard,
        parse_mode="HTML"
    )
    return True


def get_main_reply_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Карта транспорта")],
            [KeyboardButton(text="🌤 Узнать погоду"), KeyboardButton(text="Новости")]
        ],
        resize_keyboard=True
    )


def get_main_inlibe_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Открыть телеграмм канал", url="https://t.me/rian_ru")]
        ]
    )


@router.message(Command("start"))
async def start(message: Message, state: FSMContext):
    await message.answer("Введите ваше имя: ")
    await state.set_state(Form.name)


@router.message(Form.name, F.text)
async def name(message: Message, state: FSMContext):
    new_name = message.text.strip()
    if not new_name.isalpha():
        await message.answer("Пожалуйста, введите настоящее имя!")
        return

    await state.update_data(name=new_name)
    await message.answer("Введите ваш город: ")
    await state.set_state(Form.city)


@router.message(Form.city, F.text)
async def city(message: Message, state: FSMContext):
    new_city = message.text.strip()
    if not all(c.isalpha() or c in " -" for c in new_city):
        await message.answer("Пожалуйста, напишите корректный город!")
        return

    data = await state.get_data()
    user_name = data["name"]
    save_user(message.from_user.id, user_name, new_city)

    await message.answer(
        f"Добро пожаловать!\n {user_name} из города {new_city}",
        reply_markup=get_main_reply_keyboard()
    )
    await state.clear()


@router.message(Command("help"))
async def help_cmd(message: Message):
    await message.answer(
        "*Команды*:\n"
        "/map - _Карта транспорта_\n"
        "/weather - _Погода_\n"
        "/news - _Новости_",
        parse_mode="Markdown",
        reply_markup=get_main_reply_keyboard()
    )


@router.message(Command("news"))
@router.message(F.text.lower() == "новости")
async def news(message: Message):
    await message.answer(
        "*Вот канал со свежими новостями*",
        parse_mode="Markdown",
        reply_markup=get_main_inlibe_keyboard()
    )


@router.message(Command("map"))
@router.message(F.text.lower() == "карта транспорта")
async def open_user_city_map(message: Message, state: FSMContext):
    saved_city = get_user_city(message.from_user.id)

    if saved_city:
        success = await send_city_map(message, saved_city)
        if not success:
            await message.answer(
                f"Не удалось найти город «{saved_city}». Введите корректное название города:"
            )
            await state.set_state(Form.map_city)
    else:
        await message.answer("Вы ещё не указали свой город. Введите название города:")
        await state.set_state(Form.map_city)


@router.callback_query(F.data == "change_map_city")
async def ask_another_city(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("Введите название другого города:")
    await state.set_state(Form.map_city)
    await callback.answer()


@router.message(Form.map_city, F.text)
async def show_map_for_custom_city(message: Message, state: FSMContext):
    success = await send_city_map(message, message.text.strip())
    if not success:
        await message.answer("Город не найден. Попробуйте ввести название ещё раз:")
        return
    await state.clear()

@router.message(Command("weather"))
@router.message(F.text.lower() == "🌤 узнать погоду")
async def open_user_city_weather(message: Message, state: FSMContext):
    saved_city = get_user_city(message.from_user.id)

    if saved_city:
        success = await send_city_weather(message, saved_city)
        if not success:
            await message.answer(
                f"Не удалось найти город «{saved_city}». Введите корректное название города:"
            )
            await state.set_state(Form.weather_city)
    else:
        await message.answer("Вы ещё не указали свой город. Введите название города:")
        await state.set_state(Form.weather_city)


@router.callback_query(F.data == "change_weather_city")
async def ask_another_weather_city(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("Введите название другого города:")
    await state.set_state(Form.weather_city)
    await callback.answer()


@router.message(Form.weather_city, F.text)
async def show_weather_for_custom_city(message: Message, state: FSMContext):
    success = await send_city_weather(message, message.text.strip())
    if not success:
        await message.answer("Город не найден. Попробуйте ввести название ещё раз:")
        return
    await state.clear()


@router.message()
async def text(message: Message):
    await message.answer("_Извините, я не могу отвечать на ваши сообщения<3_", parse_mode="Markdown")
