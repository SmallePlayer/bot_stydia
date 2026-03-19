from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
import asyncio

BOT_TOKEN = "8188062723:AAEb_VOaZpeT_bv2cHklLo22YekpxNq0oqo"
# ID обоих получателей заявок (узнать свой ID можно у @userinfobot)
ADMINS = [
    657688821,   # первый получатель
    1170193895,           # TODO: замените на Telegram ID второго получателя
]

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


# ── Состояния FSM ─────────────────────────────────────────────────────────────

class OrderState(StatesGroup):
    waiting_for_name = State()
    waiting_for_phone = State()
    waiting_for_description = State()


# ── Клавиатура услуг ──────────────────────────────────────────────────────────

def services_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Услуга 1", callback_data="service_1")],
        [InlineKeyboardButton(text="Услуга 2", callback_data="service_2")],
        [InlineKeyboardButton(text="Услуга 3", callback_data="service_3")],
    ])


# ── /get_id — помощник для получения ID чата ─────────────────────────────────

@dp.message(Command("get_id"))
async def cmd_get_id(message: types.Message):
    await message.answer(f"ID этого чата: <code>{message.chat.id}</code>", parse_mode="HTML")


# ── /start ────────────────────────────────────────────────────────────────────

@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("Привет! Я бот, с помощью которого ты можешь сделать заказ.")
    await message.answer("Выберите услугу:", reply_markup=services_keyboard())


# ── Выбор услуги ──────────────────────────────────────────────────────────────

@dp.callback_query(F.data.in_({"service_1", "service_2", "service_3"}))
async def service_chosen(callback: types.CallbackQuery, state: FSMContext):
    service_name = "Услуга 1" if callback.data == "service_1" else "Услуга 2" if callback.data == "service_2" else "Услуга 3"
    await state.update_data(service=service_name)
    await state.set_state(OrderState.waiting_for_name)
    await callback.message.answer(
        f"Вы выбрали: <b>{service_name}</b>\n\nПожалуйста, введите ваше ФИО:",
        parse_mode="HTML",
    )
    await callback.answer()


# ── ФИО ──────────────────────────────────────────────────────────────────────

@dp.message(OrderState.waiting_for_name)
async def receive_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(OrderState.waiting_for_phone)
    await message.answer("Введите ваш номер телефона для связи:")


# ── Телефон ───────────────────────────────────────────────────────────────────

@dp.message(OrderState.waiting_for_phone)
async def receive_phone(message: types.Message, state: FSMContext):
    await state.update_data(phone=message.text)
    await state.set_state(OrderState.waiting_for_description)
    await message.answer(
        "Опишите ваш проект. Можно прикрепить фото или видео."
    )


# ── Получение описания и отправка заявки админу ───────────────────────────────

@dp.message(OrderState.waiting_for_description)
async def receive_description(message: types.Message, state: FSMContext):
    data = await state.get_data()
    service = data.get("service", "Не указана")
    name = data.get("name", "Не указано")
    phone = data.get("phone", "Не указан")
    header = (
        f"📬 <b>Новая заявка!</b>\n"
        f"Услуга: {service}\n"
        f"ФИО: {name}\n"
        f"Телефон: {phone}\n\n"
    )

    for admin_id in ADMINS:
        if admin_id == 0:
            continue
        if message.text:
            await bot.send_message(admin_id, f"{header}Описание:\n{message.text}", parse_mode="HTML")
        elif message.photo:
            await bot.send_photo(
                admin_id,
                message.photo[-1].file_id,
                caption=f"{header}Описание:\n{message.caption or '—'}",
                parse_mode="HTML",
            )
        elif message.video:
            await bot.send_video(
                admin_id,
                message.video.file_id,
                caption=f"{header}Описание:\n{message.caption or '—'}",
                parse_mode="HTML",
            )
        else:
            await bot.send_message(admin_id, header, parse_mode="HTML")
            await bot.forward_message(admin_id, message.chat.id, message.message_id)

    await state.clear()
    await message.answer("Спасибо! Ваша заявка принята. Мы свяжемся с вами в ближайшее время.")


# ── Запуск ────────────────────────────────────────────────────────────────────

async def main() -> None:
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
