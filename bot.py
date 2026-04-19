import os
import logging
import json
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters

# Импорты из локальных файлов
from database import (
    get_user_registration, 
    get_all_registrations, 
    get_all_groups,
    get_unmatched_users, 
    save_groups,
    save_registration
)
from matcher import match_groups

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("8795240870:AAH9IqDwnj-WGYOBRf4uNHshObKEPRSwClQ", "")
WEBAPP_URL = os.getenv("https://vladimir-113.github.io/together1/index.html", "")
ADMIN_ID = int(os.getenv("5227851737", "0"))


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    keyboard = [[
        InlineKeyboardButton(
            "🍽 Найти компанию",
            web_app=WebAppInfo(url=WEBAPP_URL)
        )
    ], [
        InlineKeyboardButton("👥 Мои ужины", callback_data="my_dinners"),
        InlineKeyboardButton("❓ Как это работает", callback_data="how_it_works"),
    ]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        f"Привет, {user.first_name}! 👋\n\n"
        f"*TogetherTy* — дружеские ужины с незнакомцами в Рязани.\n\n"
        f"🍽 6 человек за одним столом\n"
        f"🤖 Алгоритм подбирает по интересам\n"
        f"📅 Каждую среду в 19:30\n\n"
        f"Нажми кнопку чтобы заполнить анкету 👇",
        parse_mode="Markdown",
        reply_markup=reply_markup
    )


async def how_it_works(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.message.reply_text(
        "📖 *Как это работает*\n\n"
        "1️⃣ Заполни анкету — интересы и темперамент\n"
        "2️⃣ Оплати участие — 500 ₽\n"
        "3️⃣ Алгоритм подберёт компанию из 6 человек\n"
        "4️⃣ За 24 часа получишь адрес ресторана\n"
        "5️⃣ Приходи в среду в 19:30 и знакомься!\n\n"
        "🍕 Еда оплачивается отдельно в ресторане\n"
        "❌ Отмена возможна за 24 часа до ужина",
        parse_mode="Markdown"
    )


async def my_dinners(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id

    reg = get_user_registration(user_id)

    if not reg:
        keyboard = [[InlineKeyboardButton(
            "🍽 Записаться на ужин",
            web_app=WebAppInfo(url=WEBAPP_URL)
        )]]
        await query.message.reply_text(
            "У тебя пока нет активных ужинов.\n\nЗаполни анкету чтобы записаться 👇",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return

    next_wednesday = get_next_wednesday()
    time_left = next_wednesday - datetime.now()
    days = time_left.days
    hours = time_left.seconds // 3600

    status_text = "🔄 Подбираем компанию..." if not reg.get("group_id") else "✅ Компания подобрана!"

    await query.message.reply_text(
        f"🍽 *Твой ближайший ужин*\n\n"
        f"📅 Среда, {next_wednesday.strftime('%d %B')}\n"
        f"🕢 19:30\n"
        f"👥 Статус: {status_text}\n"
        f"⏱ До ужина: {days} дн. {hours} ч.\n\n"
        f"{'📍 Адрес будет за 24 часа до ужина' if days > 1 else f'📍 Адрес: {reg.get(\"restaurant\", \"скоро пришлём\")}'}",
        parse_mode="Markdown"
    )


def get_next_wednesday():
    today = datetime.now()
    days_ahead = 2 - today.weekday()
    if days_ahead <= 0:
        days_ahead += 7
    return today + timedelta(days=days_ahead)


async def send_payment_confirmation(app: Application, user_id: int, name: str):
    await app.bot.send_message(
        chat_id=user_id,
        text=f"✅ *Оплата подтверждена!*\n\n"
             f"Привет, {name}! Ты в игре.\n\n"
             f"Алгоритм уже подбирает тебе компанию по интересам.\n"
             f"За 24 часа до ужина пришлём:\n"
             f"• Адрес ресторана\n"
             f"• Список участников\n\n"
             f"До встречи в среду! 🎉",
        parse_mode="Markdown"
    )


async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ Доступ запрещён")
        return

    regs = get_all_registrations()
    groups = get_all_groups()

    keyboard = [
        [InlineKeyboardButton("👥 Запустить подбор групп", callback_data="admin_match")],
    ]

    await update.message.reply_text(
        f"🔧 *Админ-панель*\n\n"
        f"📝 Регистраций: {len(regs)}\n"
        f"👥 Групп: {len(groups)}\n"
        f"📅 Следующий ужин: {get_next_wednesday().strftime('%d.%m')}",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def admin_match(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query.from_user.id != ADMIN_ID:
        await query.answer("⛔ Доступ запрещён")
        return
    await query.answer()

    users = get_unmatched_users()
    if len(users) < 2:
        await query.message.reply_text("❌ Недостаточно участников для подбора (минимум 2)")
        return

    groups = match_groups(users)
    save_groups(groups)

    await query.message.reply_text(
        f"✅ Подбор завершён!\n"
        f"📊 Сформировано групп: {len(groups)}\n"
        f"👤 Участников распределено: {sum(len(g) for g in groups)}"
    )


async def handle_webapp_data(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = json.loads(update.message.web_app_data.data)
    user_id = update.effective_user.id

    save_registration(user_id, data)

    await send_payment_confirmation(context.application, user_id, data.get("name", "друг"))


def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin_panel))
    app.add_handler(CallbackQueryHandler(how_it_works, pattern="how_it_works"))
    app.add_handler(CallbackQueryHandler(my_dinners, pattern="my_dinners"))
    app.add_handler(CallbackQueryHandler(admin_match, pattern="admin_match"))
    app.add_handler(MessageHandler(filters.StatusUpdate.WEB_APP_DATA, handle_webapp_data))

    logger.info("Bot started!")
    app.run_polling()


if __name__ == "__main__":
    main()
