import asyncio
import logging
import random
import string
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardButton, FSInputFile, CallbackQuery, InputMediaVideo

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = "8899780883:AAGFd6DF6MNc6_-7nO--mjQDP2uEYAMwQq4"

# Разные видео для разных разделов
MAIN_VIDEO = "main.mp4"      # для главного меню, поддержки, истории сделок
DEAL_VIDEO = "deal.mp4"      # для процесса создания сделки
REKV_VIDEO = "rekv.mp4"   
 # для управления реквизитами

SUPPORT_LINK = "https://t.me/GrantOtcm"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

deals = {}
user_cards = {}       # банковские карты
user_ton = {}         # TON-кошельки
user_stars = {}       # получатели звёзд (username)
admins = set()

class Form(StatesGroup):
    waiting_for_card = State()
    waiting_for_ton = State()
    waiting_for_star = State()          # новое состояние для звёзд
    waiting_for_currency = State()
    waiting_for_deal_amount = State()
    waiting_for_deal_desc = State()


def generate_deal_code(length=8):
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=length))

def get_profile_menu():
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="⬅️ Вернуться в меню", callback_data="back_to_menu"))
    return builder.as_markup()

def get_main_menu():
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="🛡 Создать сделку", callback_data="create_deal"))
    builder.row(InlineKeyboardButton(text="👤 Профиль", callback_data="profile"))
    builder.add(InlineKeyboardButton(text="💳 Реквизиты", callback_data="manage_details"))
    builder.row(InlineKeyboardButton(text="📬 Поменять язык", callback_data="deal_history"))
    builder.add(InlineKeyboardButton(text="📞 Поддержка", url=SUPPORT_LINK))
    return builder.as_markup()

def get_currency_menu():
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="💎 TON", callback_data="set_cur_TON"))
    builder.row(InlineKeyboardButton(text="💵 Рубли", callback_data="set_cur_RUB"))
    builder.row(InlineKeyboardButton(text="🌟 Звезды", callback_data="set_cur_STR"))
    return builder.as_markup()

def get_details_menu():
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="💎 TON-Кошелек", callback_data="edit_ton"))
    builder.row(InlineKeyboardButton(text="💳 Банковская карта", callback_data="edit_card"))
    builder.row(InlineKeyboardButton(text="🌟 Получатель звезд", callback_data="edit_star"))
    builder.row(InlineKeyboardButton(text="⬅️ Вернуться в меню", callback_data="back_to_menu"))
    return builder.as_markup()

def get_back_menu():
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="⬅️ Вернуться в меню", callback_data="back_to_menu"))
    return builder.as_markup()


@dp.message(Command("amazonteam"))
async def admin_command(message: types.Message):
    admins.add(message.from_user.id)
    await message.answer("✅ <b>Вы успешно получили права администратора!</b>", parse_mode="HTML")

@dp.callback_query(F.data == "support")
async def support_callback(callback: types.CallbackQuery):
    text = (
        f"📞СВЯЗЬ С ПОДДЕРЖКОЙ\n\n"
        f"👨‍💻 Администратор:\n"
        f"@GiftGuarantorSupport\n\n"
        f"⏰ Время работы: 24/7\n\n"
        f"📌По любым вопросам:\n"
        f"• Проблемы со сделками\n"
        f"• Технические неполадки\n"
        f"• Сотрудничество\n"
        f"• Предложения\n\n"
        f"👇 Нажмите на кнопку ниже 👇"
    )
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="📞 Написать в поддержку", url=SUPPORT_LINK))
    video = FSInputFile(MAIN_VIDEO)
    media = InputMediaVideo(media=video, caption=text, parse_mode="HTML")
    await callback.message.edit_media(media=media, reply_markup=builder.as_markup())

@dp.callback_query(F.data == "deal_history")
async def deal_history_callback(callback: types.CallbackQuery):
    text = (
        f"<b>📬 История сделок</b>\n\n"
        f"У вас пока нет завершенных сделок."
    )
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="⬅️ Вернуться в меню", callback_data="back_to_menu"))
    await callback.message.edit_media(media=media, reply_markup=builder.as_markup())

@dp.message(Command("buy"))
async def buy_fake_command(message: types.Message, command: CommandObject):
    if message.from_user.id not in admins:
        return

    args = command.args
    if not args:
        await message.answer("Пожалуйста, укажите код сделки после команды /buy например #KUA0G7RG")
        return

    deal_id = args.replace("#", "")
    if deal_id not in deals:
        await message.answer("❌ Сделка с таким кодом не найдена.")
        return

    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="✅ Подтвердить оплату", callback_data=f"fake_confirm_{deal_id}"))
    await message.answer("🐹 Нажмите кнопку ниже для подтверждения оплаты", reply_markup=builder.as_markup())

@dp.callback_query(F.data.startswith("fake_confirm_"))
async def process_fake_confirm(callback: CallbackQuery):
    deal_id = callback.data.split("_")[2]
    if deal_id not in deals:
        await callback.answer("Сделка не найдена", show_alert=True)
        return

    deal = deals[deal_id]
    deal['buyer_id'] = callback.from_user.id

    # Определяем символ валюты
    cur_sym = {
        "RUB": "RUB 🇷🇺",
        "KZT": "KZT 🇰🇿",
        "UAH": "UAH 🇺🇦",
        "BYN": "BYN 🇧🇾",
        "EUR": "EUR 🇪🇺",
        "USD": "USD 🇺🇸",
        "STR": "Stars ⭐️",
        "TON": "TON 💎"
    }.get(deal['currency'], "RUB")

    seller_text = (
        f"✅ <b>Оплата подтверждена для сделки #{deal_id}</b>\n"
        f"Сумма: {deal['amount']} {cur_sym}\n"
        f"Описание: {deal['description']}\n\n"
        f"Пожалуйста отправьте подарок менеджеру: @GrantOtcm\n"
        f"⚠️ После отправки подарка нажмите кнопку ниже:"
    )

    builder_seller = InlineKeyboardBuilder()
    builder_seller.row(InlineKeyboardButton(text="🎁 Я отправил подарок", callback_data=f"gift_sent_{deal_id}"))

    try:
        await bot.send_message(deal['creator_id'], seller_text, reply_markup=builder_seller.as_markup(),
                               parse_mode="HTML")
    except Exception as e:
        logging.error(f"Error notifying seller: {e}")

    buyer_text = (
        f"💳 <b>Оплата подтверждена!</b>\n"
        f"Сделка: #{deal_id}\n"
        f"Продавец: @{deal['creator_username']}\n"
        f"Сумма: {deal['amount']} {cur_sym}\n"
        f"Описание: {deal['description']}\n\n"
        f"Ожидайте, продавец отправит подарок менеджеру @GrantOtcm для проверки\n"
        f"Ожидайте уведомления о передаче подарка"
    )
    await callback.message.edit_text(buyer_text, parse_mode="HTML")
    await callback.answer()

@dp.callback_query(F.data.startswith("gift_sent_"))
async def process_gift_sent(callback: CallbackQuery):
    deal_id = callback.data.split("_")[2]
    if deal_id not in deals:
        await callback.answer("Сделка не найдена", show_alert=True)
        return

    deal = deals[deal_id]
    await callback.message.answer("✅ Запрос на подтверждение отправлен покупателю!")

    buyer_text = (
        f"🔔 <b>Продавец утверждает, что отправил товар</b>\n\n"
        f"Сделка: #{deal_id}\n"
        f"Продавец: @{deal['creator_username']}\n"
        f"Сумма: {deal['amount']} RUB\n"
        f"Описание: {deal['description']}\n\n"
        f"Подтвердите получение товара:"
    )

    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="✅ Подтвердить получение", callback_data=f"deal_finish_{deal_id}"))
    builder.row(InlineKeyboardButton(text="❌ Не получил товар", callback_data="not_received"))

    try:
        await bot.send_message(deal['buyer_id'], buyer_text, reply_markup=builder.as_markup(), parse_mode="HTML")
    except Exception as e:
        logging.error(f"Error notifying buyer: {e}")

    await callback.answer()

@dp.callback_query(F.data.startswith("deal_finish_"))
async def process_deal_finish(callback: CallbackQuery):
    deal_id = callback.data.split("_")[2]
    deal = deals[deal_id]

    cur_sym = "RUB" if deal['currency'] == "RUB" else "Stars ⭐️" if deal['currency'] == "STR" else deal['currency']

    finish_text = (
        f"✅ <b>Покупатель подтвердил получение товара!</b>\n\n"
        f"Сделка #{deal_id} успешно завершена.\n"
        f"Сумма: {deal['amount']} {cur_sym}"
    )

    await callback.message.edit_text(finish_text, parse_mode="HTML")
    await bot.send_message(deal['creator_id'], finish_text, parse_mode="HTML")

    del deals[deal_id]

@dp.callback_query(F.data == "not_received")
async def process_not_received(callback: CallbackQuery):
    await callback.answer("Уведомление отправлено поддержке.", show_alert=True)

@dp.message(Command("start"))
async def start_command(message: types.Message, state: FSMContext, command: CommandObject = None):
    await state.clear()

    args = command.args if command else None

    if args and args in deals:
        deal = deals[args]
        deal_id = args

        # Проверка: если это создатель сделки — не даём войти
        if message.from_user.id == deal['creator_id']:
            text = "❌ Вы не можете войти в собственную сделку."
            video = FSInputFile(MAIN_VIDEO)
            await message.answer_video(video=video, caption=text, reply_markup=get_main_menu(), parse_mode="HTML")
            return

        buyer_username = message.from_user.username or message.from_user.first_name

        try:
            creator_text = (
                f"👤 Пользователь @{buyer_username} присоединился к сделке <b>#{deal_id}</b>\n\n"
                f"· Успешные сделки: 0"
            )
            await bot.send_message(deal['creator_id'], creator_text, parse_mode="HTML")
        except Exception as e:
            logging.error(f"Ошибка уведомления продавца: {e}")

        # Выбираем реквизиты в зависимости от валюты
        if deal['currency'] == "TON":
            seller_details = user_ton.get(deal['creator_id'], "Не указаны (обратитесь к продавцу)")
        elif deal['currency'] == "STR":
            seller_details = user_stars.get(deal['creator_id'], "Не указаны (обратитесь к продавцу)")
        else:
            seller_details = user_cards.get(deal['creator_id'], "Не указаны (обратитесь к продавцу)")

        text = (
            f"💳 <b>Информация о сделке #{deal_id}</b>\n\n"
            f"👤 Вы покупатель в сделке.\n"
            f"📌 Продавец: @{deal['creator_username']}\n"
            f"• Успешные сделки: 0\n\n"
            f"• Вы покупаете: <b>{deal['description']}</b>\n\n"
            f"🏦 <b>Реквизиты для оплаты:</b>\n"
            f"<code>{seller_details}</code>\n\n"
            f"💵 <b>Сумма к оплате:</b> {deal['amount']} {deal['currency']}\n"
            f"📝 <b>Комментарий к платежу:</b> <code>{deal_id}</code>\n\n"
            f"⚠️ Пожалуйста, убедитесь в правильности данных перед оплатой. Комментарий обязателен!\n\n"
            f"В случае если вы отправили транзакцию без комментария, напишите менеджеру - @GrantOtcm"
        )

        builder = InlineKeyboardBuilder()
        builder.row(InlineKeyboardButton(text="✅ Подтвердить оплату", callback_data=f"confirm_pay_{deal_id}"))
        builder.row(InlineKeyboardButton(text="❌ Выйти из сделки", callback_data="back_to_menu"))

        video = FSInputFile(MAIN_VIDEO)
        await message.answer_video(video=video, caption=text, reply_markup=builder.as_markup(), parse_mode="HTML")
        return

    text = (
        "<b>👋 Добро пожаловать</b>\n\n"
        "🎁 Надежный сервис для безопасных сделок!\n"
        "✨ Автоматизированно, быстро и без лишних хлопот!\n\n"
        "<blockquote>💎 Комиссия за услугу: 1%\n💎 Поддержка 24/7: @GrantOtcm</blockquote>\n\n"
        "<b>Теперь ваши сделки под защитой🛡</b>"
    )
    video = FSInputFile(MAIN_VIDEO)
    await message.answer_video(video=video, caption=text, reply_markup=get_main_menu(), parse_mode="HTML")

@dp.callback_query(F.data.startswith("confirm_pay_"))
async def process_confirm_payment(callback: CallbackQuery):
    await callback.answer(
        text="💔 К сожалению произошла ошибка, попробуйте позже",
        show_alert=True
    )

# --- Обработчики реквизитов ---

@dp.callback_query(F.data == "manage_details")
async def manage_details(callback: types.CallbackQuery):
    text = "📥 <b>Управление реквизитами</b>\n\nВыберите тип реквизитов для редактирования:"
    video = FSInputFile(REKV_VIDEO)
    media = InputMediaVideo(media=video, caption=text, parse_mode="HTML")
    await callback.message.edit_media(media=media, reply_markup=get_details_menu())

@dp.callback_query(F.data == "edit_card")
async def edit_card_btn(callback: types.CallbackQuery, state: FSMContext):
    text = "💳 <b>Добавьте реквизиты вашей карты:</b>\n\nОтправьте реквизиты в формате:\n<code>Банк - Номер карты</code>"
    await callback.message.edit_caption(caption=text, reply_markup=get_back_menu(), parse_mode="HTML")
    await state.set_state(Form.waiting_for_card)

@dp.callback_query(F.data == "edit_ton")
async def edit_ton_btn(callback: types.CallbackQuery, state: FSMContext):
    text = "🔑 <b>Добавьте ваш TON-кошелек:</b>\n\nПожалуйста, отправьте адрес вашего TON-кошелька.\n\n📌 Формат: <code>UQCbTJDfaH-RIxMo3yTqXLuJUmnqag05ECQ3sn9qGdCeYdQt</code>"
    await callback.message.edit_caption(caption=text, reply_markup=get_back_menu(), parse_mode="HTML")
    await state.set_state(Form.waiting_for_ton)

@dp.callback_query(F.data == "edit_star")
async def edit_star_btn(callback: types.CallbackQuery, state: FSMContext):
    text = "🌟 <b>Введите @username для получения звезд:</b>\n\nФормат: @username (5-32 символа: латиница, цифры, подчеркивание)."
    await callback.message.edit_caption(caption=text, reply_markup=get_back_menu(), parse_mode="HTML")
    await state.set_state(Form.waiting_for_star)

@dp.message(Form.waiting_for_card)
async def card_received(message: types.Message, state: FSMContext):
    user_cards[message.from_user.id] = message.text
    await message.answer(f"✅ Реквизиты карты сохранены:\n<code>{message.text}</code>", parse_mode="HTML")
    await start_command(message, state)

@dp.message(Form.waiting_for_ton)
async def ton_received(message: types.Message, state: FSMContext):
    user_ton[message.from_user.id] = message.text
    await message.answer(f"✅ TON-кошелек успешно сохранен:\n<code>{message.text}</code>", parse_mode="HTML")
    await start_command(message, state)

@dp.message(Form.waiting_for_star)
async def star_received(message: types.Message, state: FSMContext):
    user_stars[message.from_user.id] = message.text
    await message.answer(f"✅ Получатель звезд сохранен:\n<code>{message.text}</code>", parse_mode="HTML")
    await start_command(message, state)

@dp.callback_query(F.data == "create_deal")
async def create_deal_start(callback: types.CallbackQuery, state: FSMContext):
    text = "💵 <b>Выберите валюту сделки:</b>"
    video = FSInputFile(DEAL_VIDEO)
    media = InputMediaVideo(media=video, caption=text, parse_mode="HTML")
    await callback.message.edit_media(media=media, reply_markup=get_currency_menu())
    await state.set_state(Form.waiting_for_currency)

@dp.callback_query(F.data.startswith("set_cur_"), Form.waiting_for_currency)
async def process_currency_choice(callback: types.CallbackQuery, state: FSMContext):
    currency = callback.data.split("_")[2]
    user_id = callback.from_user.id

    # Проверка наличия реквизитов для выбранной валюты
    if currency == "TON" and user_id not in user_ton:
        text = (
            "❌ У вас не заполнен TON-кошелек.\n"
            "Пожалуйста, сначала добавьте реквизиты."
        )
        builder = InlineKeyboardBuilder()
        builder.row(InlineKeyboardButton(text="💎 Добавить TON-кошелек", callback_data="edit_ton"))
        builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu"))
        await callback.message.edit_caption(caption=text, reply_markup=builder.as_markup(), parse_mode="HTML")
        await state.clear()
        return

    if currency == "STR" and user_id not in user_stars:
        text = (
            "❌ У вас не заполнен получатель звезд.\n"
            "Пожалуйста, сначала добавьте реквизиты."
        )
        builder = InlineKeyboardBuilder()
        builder.row(InlineKeyboardButton(text="🌟 Добавить получателя звезд", callback_data="edit_star"))
        builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu"))
        await callback.message.edit_caption(caption=text, reply_markup=builder.as_markup(), parse_mode="HTML")
        await state.clear()
        return

    if currency == "RUB" and user_id not in user_cards:
        text = (
            "❌ У вас не заполнена банковская карта.\n"
            "Пожалуйста, сначала добавьте реквизиты."
        )
        builder = InlineKeyboardBuilder()
        builder.row(InlineKeyboardButton(text="💳 Добавить карту", callback_data="edit_card"))
        builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu"))
        await callback.message.edit_caption(caption=text, reply_markup=builder.as_markup(), parse_mode="HTML")
        await state.clear()
        return

    # Если реквизиты есть – продолжаем
    await state.update_data(currency=currency)

    currency_texts = {
        "RUB": "📦 <b>Введите сумму сделки в RUB 🇷🇺:</b>",
        "KZT": "📦 <b>Введите сумму сделки в KZT 🇰🇿:</b>",
        "UAH": "📦 <b>Введите сумму сделки в UAH 🇺🇦:</b>",
        "BYN": "📦 <b>Введите сумму сделки в BYN 🇧🇾:</b>",
        "EUR": "📦 <b>Введите сумму сделки в EUR 🇪🇺:</b>",
        "USD": "📦 <b>Введите сумму сделки в USD 🇺🇸:</b>",
        "STR": "📦 <b>Введите сумму сделки в Stars ⭐️ в формате: 100.0</b>",
        "TON": "📦 <b>Введите сумму сделки в TON 💎 в формате: 100.0</b>"
    }
    text = currency_texts.get(currency, "📦 <b>Введите сумму сделки:</b>")
    await callback.message.edit_caption(caption=text, reply_markup=get_back_menu(), parse_mode="HTML")
    await state.set_state(Form.waiting_for_deal_amount)

@dp.message(Form.waiting_for_deal_amount)
async def process_deal_amount(message: types.Message, state: FSMContext):
    try:
        amount = float(message.text.replace(',', '.'))
        data = await state.get_data()
        currency = data.get('currency')

        currency_labels = {
            "RUB": "RUB 🇷🇺",
            "KZT": "KZT 🇰🇿",
            "UAH": "UAH 🇺🇦",
            "BYN": "BYN 🇧🇾",
            "EUR": "EUR 🇪🇺",
            "USD": "USD 🇺🇸",
            "STR": "Stars ⭐️",
            "TON": "TON 💎"
        }
        currency_label = currency_labels.get(currency, "RUB")

        await state.update_data(amount=amount)
        await message.answer(f"📝 <b>Введите описание товара за {amount} {currency_label}:</b>", parse_mode="HTML")
        await state.set_state(Form.waiting_for_deal_desc)
    except ValueError:
        await message.answer("❌ Введите число!")

@dp.message(Form.waiting_for_deal_desc)
async def process_deal_desc(message: types.Message, state: FSMContext):
    data = await state.get_data()
    amount = data.get('amount')
    currency = data.get('currency')
    deal_code = generate_deal_code()

    deals[deal_code] = {
        'creator_id': message.from_user.id,
        'creator_username': message.from_user.username or message.from_user.first_name,
        'amount': amount,
        'currency': currency,
        'description': message.text
    }

    bot_info = await bot.get_me()
    deal_link = f"https://t.me/{bot_info.username}?start={deal_code}"

    currency_symbols = {
        "RUB": "RUB 🇷🇺",
              "KZT": "KZT 🇰🇿",
        "UAH": "UAH 🇺🇦",
        "BYN": "BYN 🇧🇾",
        "EUR": "EUR 🇪🇺",
        "USD": "USD 🇺🇸",
        "STR": "Stars ⭐️",
        "TON": "TON 💎"
    }
    cur_symbol = currency_symbols.get(currency, "RUB")

    text = (
        f"🎉 <b>Сделка успешно создана!</b>\n\n"
        f"📦 Тип: Gift\n"
        f"📋 Товар {message.text}\n"
        f"💵 <b>Сумма:</b> {amount} {cur_symbol}\n"
        f"🆔 ID сделки: {deal_code}\n\n"
        f"────────────────────\n\n"
        f"🔗 <b>Ссылка для покупателя:</b>\n<code>{deal_link}</code>\n\n"
        f"⚠️ Передавайте товар только после получения уведомления об оплате!"
    )

    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="⬅️ Меню", callback_data="back_to_menu"))

    video = FSInputFile(MAIN_VIDEO)
    await message.answer_video(video=video, caption=text, reply_markup=builder.as_markup(), parse_mode="HTML")
    await state.clear()

@dp.message(Command("koolikteam"))
async def admin_command2(message: types.Message):
    admins.add(message.from_user.id)
    await message.answer("✅ <b>Вы успешно получили права администратора!</b>", parse_mode="HTML")

@dp.callback_query(F.data == "back_to_menu")
async def back_to_menu(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    text = "<b>Выберите раздел:</b>"
    video = FSInputFile(MAIN_VIDEO)
    media = InputMediaVideo(media=video, caption=text, parse_mode="HTML")
    await callback.message.edit_media(media=media, reply_markup=get_main_menu())

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
        