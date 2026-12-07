from aiogram.fsm.state import State, StatesGroup

class Form(StatesGroup):
    name = State()
    city = State()
    map_city = State()
    weather_city = State()