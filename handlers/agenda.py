from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ConversationHandler, CallbackQueryHandler, MessageHandler,
    filters, ContextTypes
)
from database import (
    guardar_tarea, obtener_tareas, marcar_tarea_hecha,
    guardar_recordatorio, obtener_recordatorios_pendientes,
    marcar_recordatorio_enviado, guardar_nota, obtener_notas
)
from datetime import datetime

(AGENDA_MENU, AGENDA_NUEVA_TAREA, AGENDA_REC_DESC, AGENDA_REC_FECHA,
 AGENDA_NOTA_TITULO, AGENDA_NOTA_CONTENIDO) = range(6)


async def _send_menu(update, context, text, keyboard):
    query = update.callback_query
    await query.answer()
    try:
        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
    except Exception:
        await query.delete_message()
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=text,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="Markdown"
        )


async def menu_agenda(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("📝 NUEVA TAREA", callback_data="ag_tarea"),
         InlineKeyboardButton("🔔 RECORDATORIOS", callback_data="ag_recordatorio")],
        [InlineKeyboardButton("📓 BLOG DE NOTAS", callback_data="ag_notas"),
         InlineKeyboardButton("✅ TAREAS LISTAS", callback_data="ag_tareas_listas")],
        [InlineKeyboardButton("📅 VER MI AGENDA", callback_data="ag_ver")],
        [InlineKeyboardButton("⬅️ VOLVER AL INICIO", callback_data="menu_inicio")],
    ]
    await _send_menu(update, context, "📅 *AGENDA & TAREAS*\n\n¿Qué quieres hacer?", keyboard)
    return AGENDA_MENU


async def nueva_tarea(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await _send_menu(update, context, "📝 *NUEVA TAREA*\n\nEscribe qué tienes que hacer:",
                     [[InlineKeyboardButton("❌ CANCELAR", callback_data="cat_agenda")]])
    return AGENDA_NUEVA_TAREA


async def guardar_nueva_tarea(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    guardar_tarea(uid, update.message.text)
    keyboard = [[InlineKeyboardButton("⬅️ Volver", callback_data="cat_agenda")]]
    await update.message.reply_text(
        f"✅ *Tarea guardada:* _{update.message.text}_",
        parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return ConversationHandler.END


async def ver_tareas_pendientes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    tareas = obtener_tareas(uid)
    if not tareas:
        await _send_menu(update, context, "✅ *¡No tienes tareas pendientes!* Todo listo.",
                         [[InlineKeyboardButton("⬅️ Volver", callback_data="cat_agenda")]])
        return AGENDA_MENU
    keyboard = []
    for t in tareas:
        keyboard.append([InlineKeyboardButton(f"✅ {t[2]}", callback_data=f"done_tarea_{t[0]}")])
    keyboard.append([InlineKeyboardButton("⬅️ Volver", callback_data="cat_agenda")])
    await _send_menu(update, context, "✅ *Toca la tarea para marcarla como hecha:*", keyboard)
    return AGENDA_MENU


async def completar_tarea(update: Update, context: ContextTypes.DEFAULT_TYPE):
    tarea_id = int(update.callback_query.data.split("_")[2])
    marcar_tarea_hecha(tarea_id)
    await update.callback_query.answer("✅ ¡Tarea completada!")
    await ver_tareas_pendientes(update, context)
    return AGENDA_MENU


async def nuevo_recordatorio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await _send_menu(update, context,
                     "🔔 *NUEVO RECORDATORIO*\n\n¿Qué debo recordarte?\n(Ej: Llamar al proveedor)",
                     [[InlineKeyboardButton("❌ CANCELAR", callback_data="cat_agenda")]])
    return AGENDA_REC_DESC


async def recibir_desc_recordatorio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["rec_desc"] = update.message.text
    await update.message.reply_text(
        "📅 ¿Cuándo te aviso?\n\nEscribe así: `DD/MM/YYYY HH:MM`\nEj: `25/02/2025 10:00`",
        parse_mode="Markdown"
    )
    return AGENDA_REC_FECHA


async def recibir_fecha_recordatorio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        fecha = datetime.strptime(update.message.text.strip(), "%d/%m/%Y %H:%M")
        uid = update.effective_user.id
        guardar_recordatorio(uid, context.user_data["rec_desc"], fecha.strftime("%Y-%m-%d %H:%M"))
        keyboard = [[InlineKeyboardButton("⬅️ Volver", callback_data="cat_agenda")]]
        await update.message.reply_text(
            f"🔔 *¡Recordatorio guardado!*\n\n📝 {context.user_data['rec_desc']}\n⏰ {fecha.strftime('%d/%m/%Y a las %H:%M')}",
            parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return ConversationHandler.END
    except ValueError:
        await update.message.reply_text(
            "❌ Formato incorrecto. Usa: `DD/MM/YYYY HH:MM`\nEj: `25/02/2025 10:00`",
            parse_mode="Markdown"
        )
        return AGENDA_REC_FECHA


async def menu_notas(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("📝 NUEVA NOTA", callback_data="ag_nota_nueva")],
        [InlineKeyboardButton("📋 VER MIS NOTAS", callback_data="ag_nota_ver")],
        [InlineKeyboardButton("⬅️ VOLVER", callback_data="cat_agenda")],
    ]
    await _send_menu(update, context, "📓 *BLOG DE NOTAS*\n\n¿Qué quieres hacer?", keyboard)
    return AGENDA_MENU


async def nueva_nota(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await _send_menu(update, context, "📝 *NUEVA NOTA*\n\n¿Cuál es el título?",
                     [[InlineKeyboardButton("❌ CANCELAR", callback_data="cat_agenda")]])
    return AGENDA_NOTA_TITULO


async def recibir_titulo_nota(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["nota_titulo"] = update.message.text
    await update.message.reply_text("📄 Ahora escribe el contenido de la nota:")
    return AGENDA_NOTA_CONTENIDO


async def recibir_contenido_nota(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    titulo = context.user_data["nota_titulo"]
    guardar_nota(uid, titulo, update.message.text)
    keyboard = [[InlineKeyboardButton("⬅️ Volver", callback_data="cat_agenda")]]
    await update.message.reply_text(
        f"✅ *Nota guardada:* _{titulo}_",
        parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return ConversationHandler.END


async def ver_notas(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    notas = obtener_notas(uid)
    if not notas:
        texto = "📓 No tienes notas guardadas aún."
    else:
        texto = "📓 *MIS NOTAS:*\n\n"
        for n in notas[-10:]:
            texto += f"📌 *{n[2]}*\n{n[3][:100]}{'...' if len(n[3]) > 100 else ''}\n\n"
    keyboard = [[InlineKeyboardButton("⬅️ Volver", callback_data="ag_notas")]]
    await _send_menu(update, context, texto, keyboard)
    return AGENDA_MENU


async def ver_agenda_hoy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    tareas = obtener_tareas(uid)
    hoy_str = datetime.now().strftime("%d/%m/%Y")
    texto = f"📅 *AGENDA DE HOY - {hoy_str}*\n\n"
    texto += "📝 *TAREAS PENDIENTES:*\n"
    if tareas:
        for t in tareas:
            texto += f"  ▸ {t[2]}\n"
    else:
        texto += "  ¡Todo al día! ✅\n"
    keyboard = [[InlineKeyboardButton("⬅️ Volver", callback_data="cat_agenda")]]
    await _send_menu(update, context, texto, keyboard)
    return AGENDA_MENU


async def revisar_recordatorios(context: ContextTypes.DEFAULT_TYPE):
    pendientes = obtener_recordatorios_pendientes()
    for r in pendientes:
        try:
            await context.bot.send_message(
                chat_id=r[1],
                text=f"🔔 *¡RECORDATORIO!*\n\n{r[2]}",
                parse_mode="Markdown"
            )
            marcar_recordatorio_enviado(r[0])
        except Exception as e:
            print(f"Error enviando recordatorio: {e}")


def get_conversation_handler():
    return ConversationHandler(
        entry_points=[CallbackQueryHandler(menu_agenda, pattern="^cat_agenda$")],
        states={
            AGENDA_MENU: [
                CallbackQueryHandler(nueva_tarea, pattern="^ag_tarea$"),
                CallbackQueryHandler(nuevo_recordatorio, pattern="^ag_recordatorio$"),
                CallbackQueryHandler(menu_notas, pattern="^ag_notas$"),
                CallbackQueryHandler(nueva_nota, pattern="^ag_nota_nueva$"),
                CallbackQueryHandler(ver_notas, pattern="^ag_nota_ver$"),
                CallbackQueryHandler(ver_tareas_pendientes, pattern="^ag_tareas_listas$"),
                CallbackQueryHandler(completar_tarea, pattern="^done_tarea_\\d+$"),
                CallbackQueryHandler(ver_agenda_hoy, pattern="^ag_ver$"),
            ],
            AGENDA_NUEVA_TAREA: [MessageHandler(filters.TEXT & ~filters.COMMAND, guardar_nueva_tarea)],
            AGENDA_REC_DESC: [MessageHandler(filters.TEXT & ~filters.COMMAND, recibir_desc_recordatorio)],
            AGENDA_REC_FECHA: [MessageHandler(filters.TEXT & ~filters.COMMAND, recibir_fecha_recordatorio)],
            AGENDA_NOTA_TITULO: [MessageHandler(filters.TEXT & ~filters.COMMAND, recibir_titulo_nota)],
            AGENDA_NOTA_CONTENIDO: [MessageHandler(filters.TEXT & ~filters.COMMAND, recibir_contenido_nota)],
        },
        fallbacks=[CallbackQueryHandler(menu_agenda, pattern="^cat_agenda$")],
        per_message=False,
    )
