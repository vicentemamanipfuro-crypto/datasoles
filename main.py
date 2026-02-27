import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes, ConversationHandler
)
from database import init_db
from handlers import personal, emprendimiento, prestamos, agenda
import config

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    keyboard = [
        [InlineKeyboardButton("💰 GESTIÓN PERSONAL", callback_data="cat_personal")],
        [InlineKeyboardButton("💼 MI EMPRENDIMIENTO", callback_data="cat_emprendimiento")],
        [InlineKeyboardButton("🤝 PRÉSTAMOS & DEUDAS", callback_data="cat_prestamos")],
        [InlineKeyboardButton("📅 AGENDA & TAREAS", callback_data="cat_agenda")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    text = (
        "👋 *¡Bienvenido a DataSoles!*\n\n"
        "🤖 Tu asistente financiero personal inteligente.\n\n"
        "📊 Controla tus ingresos, gastos, ventas,\n"
        "préstamos y agenda desde un solo lugar.\n\n"
        "👇 *¿Qué quieres gestionar hoy?*"
    )
    if update.message:
        await update.message.reply_photo(
            photo=open("datasoles.png", "rb"),
            caption=text,
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
    else:
        await update.callback_query.delete_message()
        await context.bot.send_photo(
            chat_id=update.effective_chat.id,
            photo=open("datasoles.png", "rb"),
            caption=text,
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )


def main():
    init_db()
    app = Application.builder().token(config.TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(personal.get_conversation_handler())
    app.add_handler(emprendimiento.get_conversation_handler())
    app.add_handler(prestamos.get_conversation_handler())
    app.add_handler(agenda.get_conversation_handler())

    # Fallback para volver al inicio
    app.add_handler(CallbackQueryHandler(start, pattern="^menu_inicio$"))

    app.job_queue.run_repeating(agenda.revisar_recordatorios, interval=60, first=10)

    logger.info("✅ Bot iniciado correctamente!")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
