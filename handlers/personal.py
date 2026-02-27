from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ConversationHandler, CallbackQueryHandler, MessageHandler,
    filters, ContextTypes
)
from database import guardar_personal, obtener_personal
from excel_generator import generar_excel_personal

(PERSONAL_MENU, ESPERANDO_MONTO, ESPERANDO_NOTA, ESPERANDO_DIAS_CUSTOM) = range(4)


async def _send_menu(update, context, text, keyboard):
    """Helper: borra mensaje anterior y manda uno nuevo."""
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


async def menu_personal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("💰 INGRESOS", callback_data="p_ingresos"),
         InlineKeyboardButton("💸 GASTOS", callback_data="p_gastos")],
        [InlineKeyboardButton("🐷 MI CHANCHITO", callback_data="p_chanchito")],
        [InlineKeyboardButton("📊 REPORTES & EXCEL", callback_data="p_reportes")],
        [InlineKeyboardButton("⬅️ VOLVER AL INICIO", callback_data="menu_inicio")],
    ]
    await _send_menu(update, context, "💰 *GESTIÓN PERSONAL*\n\n¿Qué quieres hacer?", keyboard)
    return PERSONAL_MENU


async def menu_ingresos(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("💵 SUELDO", callback_data="pi_SUELDO")],
        [InlineKeyboardButton("🛠️ CACHUELOS", callback_data="pi_CACHUELOS")],
        [InlineKeyboardButton("🎁 OTROS", callback_data="pi_OTROS")],
        [InlineKeyboardButton("❌ CANCELAR", callback_data="cat_personal")],
    ]
    await _send_menu(update, context, "💰 *INGRESOS*\n\n¿De dónde viene el dinero?", keyboard)
    return PERSONAL_MENU


async def menu_gastos(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("🏠 FIJOS", callback_data="pg_FIJOS")],
        [InlineKeyboardButton("🚌 DIARIOS", callback_data="pg_DIARIOS")],
        [InlineKeyboardButton("🍿 GUSTITOS", callback_data="pg_GUSTITOS")],
        [InlineKeyboardButton("❌ CANCELAR", callback_data="cat_personal")],
    ]
    await _send_menu(update, context, "💸 *GASTOS*\n\n¿Qué tipo de gasto es?", keyboard)
    return PERSONAL_MENU


async def seleccionar_categoria(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    partes = data.split("_", 1)
    tipo = "ingreso" if partes[0] == "pi" else "gasto"
    categoria = partes[1]
    context.user_data["tipo"] = tipo
    context.user_data["categoria"] = categoria
    emoji = "💰" if tipo == "ingreso" else "💸"
    texto = (
        f"{emoji} *{categoria}*\n\n"
        f"¿Cuánto {'recibiste' if tipo == 'ingreso' else 'gastaste'}?\n\n"
        f"Escribe solo el monto (ej: `25.50`):"
    )
    await _send_menu(update, context, texto, [[InlineKeyboardButton("❌ CANCELAR", callback_data="cat_personal")]])
    return ESPERANDO_MONTO


async def recibir_monto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        monto = float(update.message.text.replace(",", ".").replace("S/", "").strip())
        context.user_data["monto"] = monto
        await update.message.reply_text("📝 ¿Alguna nota? (opcional)\n\nEscribe la nota o envía /skip para saltar:")
        return ESPERANDO_NOTA
    except ValueError:
        await update.message.reply_text("❌ Monto inválido. Escribe solo números, ej: `25.50`", parse_mode="Markdown")
        return ESPERANDO_MONTO


async def recibir_nota(update: Update, context: ContextTypes.DEFAULT_TYPE):
    nota = update.message.text if update.message.text != "/skip" else ""
    await _guardar_y_confirmar(update, context, nota)
    return ConversationHandler.END


async def skip_nota(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await _guardar_y_confirmar(update, context, "")
    return ConversationHandler.END


async def _guardar_y_confirmar(update, context, nota):
    uid = update.effective_user.id
    tipo = context.user_data["tipo"]
    categoria = context.user_data["categoria"]
    monto = context.user_data["monto"]
    guardar_personal(uid, tipo, categoria, monto, nota)
    emoji = "💰" if tipo == "ingreso" else "💸"
    texto = (
        f"✅ *¡Registrado!*\n\n"
        f"{emoji} Tipo: {tipo.capitalize()}\n"
        f"📂 Categoría: {categoria}\n"
        f"💵 Monto: S/ {monto:.2f}\n"
        f"📝 Nota: {nota if nota else 'Sin nota'}"
    )
    keyboard = [[InlineKeyboardButton("⬅️ Volver al menú", callback_data="cat_personal")]]
    await update.message.reply_text(texto, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))


async def menu_chanchito(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    registros = obtener_personal(uid)
    total_ingresos = sum(r[4] for r in registros if r[2] == "ingreso")
    total_gastos = sum(r[4] for r in registros if r[2] == "gasto")
    saldo = total_ingresos - total_gastos
    emoji_saldo = "🟢" if saldo >= 0 else "🔴"
    texto = (
        f"🐷 *MI CHANCHITO (Este mes)*\n\n"
        f"💰 Total ingresos: S/ {total_ingresos:.2f}\n"
        f"💸 Total gastos: S/ {total_gastos:.2f}\n"
        f"{'─' * 25}\n"
        f"{emoji_saldo} *Saldo: S/ {saldo:.2f}*"
    )
    keyboard = [[InlineKeyboardButton("⬅️ Volver", callback_data="cat_personal")]]
    await _send_menu(update, context, texto, keyboard)
    return PERSONAL_MENU


async def menu_reportes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("🕒 HOY", callback_data="pr_1"),
         InlineKeyboardButton("📅 SEMANA", callback_data="pr_7")],
        [InlineKeyboardButton("🗓️ MES", callback_data="pr_30")],
        [InlineKeyboardButton("🔍 PERSONALIZADO", callback_data="pr_custom")],
        [InlineKeyboardButton("📂 DESCARGAR EXCEL", callback_data="pr_excel")],
        [InlineKeyboardButton("⬅️ VOLVER", callback_data="cat_personal")],
    ]
    await _send_menu(update, context, "📊 *REPORTES*\n\n¿Qué período quieres ver?", keyboard)
    return PERSONAL_MENU


async def ver_reporte(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    uid = update.effective_user.id
    dias = int(query.data.split("_")[1])
    etiqueta = {1: "HOY", 7: "ESTA SEMANA", 30: "ESTE MES"}.get(dias, f"ÚLTIMOS {dias} DÍAS")
    registros = obtener_personal(uid, dias)
    ingresos = [r for r in registros if r[2] == "ingreso"]
    gastos = [r for r in registros if r[2] == "gasto"]
    total_i = sum(r[4] for r in ingresos)
    total_g = sum(r[4] for r in gastos)
    texto = f"📊 *REPORTE - {etiqueta}*\n\n"
    texto += f"💰 *INGRESOS:* S/ {total_i:.2f}\n"
    for r in ingresos[-5:]:
        texto += f"  ▸ {r[3]}: S/ {r[4]:.2f} ({r[6][:10]})\n"
    texto += f"\n💸 *GASTOS:* S/ {total_g:.2f}\n"
    for r in gastos[-5:]:
        texto += f"  ▸ {r[3]}: S/ {r[4]:.2f} ({r[6][:10]})\n"
    saldo = total_i - total_g
    emoji = "🟢" if saldo >= 0 else "🔴"
    texto += f"\n{'─' * 25}\n{emoji} *Saldo: S/ {saldo:.2f}*"
    keyboard = [[InlineKeyboardButton("⬅️ Volver", callback_data="p_reportes")]]
    await _send_menu(update, context, texto, keyboard)
    return PERSONAL_MENU


async def pedir_dias_custom(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await _send_menu(update, context, "🔍 ¿Cuántos días atrás quieres ver?\n\nEscribe un número (ej: `15`):", [[InlineKeyboardButton("❌ CANCELAR", callback_data="cat_personal")]])
    return ESPERANDO_DIAS_CUSTOM


async def recibir_dias_custom(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        dias = int(update.message.text.strip())
        uid = update.effective_user.id
        registros = obtener_personal(uid, dias)
        ingresos = [r for r in registros if r[2] == "ingreso"]
        gastos = [r for r in registros if r[2] == "gasto"]
        total_i = sum(r[4] for r in ingresos)
        total_g = sum(r[4] for r in gastos)
        saldo = total_i - total_g
        emoji = "🟢" if saldo >= 0 else "🔴"
        texto = (
            f"📊 *REPORTE - ÚLTIMOS {dias} DÍAS*\n\n"
            f"💰 Ingresos: S/ {total_i:.2f}\n"
            f"💸 Gastos: S/ {total_g:.2f}\n"
            f"{'─' * 25}\n"
            f"{emoji} *Saldo: S/ {saldo:.2f}*"
        )
        keyboard = [[InlineKeyboardButton("⬅️ Volver", callback_data="cat_personal")]]
        await update.message.reply_text(texto, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))
        return ConversationHandler.END
    except ValueError:
        await update.message.reply_text("❌ Escribe solo un número entero, ej: `15`", parse_mode="Markdown")
        return ESPERANDO_DIAS_CUSTOM


async def descargar_excel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("Generando Excel... ⏳")
    uid = update.effective_user.id
    registros = obtener_personal(uid)
    path = generar_excel_personal(uid, registros)
    await context.bot.send_document(
        chat_id=uid,
        document=open(path, "rb"),
        filename="reporte_personal.xlsx",
        caption="📂 *Tu reporte personal en Excel* ✅",
        parse_mode="Markdown"
    )
    return PERSONAL_MENU


def get_conversation_handler():
    return ConversationHandler(
        entry_points=[CallbackQueryHandler(menu_personal, pattern="^cat_personal$")],
        states={
            PERSONAL_MENU: [
                CallbackQueryHandler(menu_ingresos, pattern="^p_ingresos$"),
                CallbackQueryHandler(menu_gastos, pattern="^p_gastos$"),
                CallbackQueryHandler(menu_chanchito, pattern="^p_chanchito$"),
                CallbackQueryHandler(menu_reportes, pattern="^p_reportes$"),
                CallbackQueryHandler(ver_reporte, pattern="^pr_(1|7|30)$"),
                CallbackQueryHandler(pedir_dias_custom, pattern="^pr_custom$"),
                CallbackQueryHandler(descargar_excel, pattern="^pr_excel$"),
                CallbackQueryHandler(seleccionar_categoria, pattern="^p[ig]_.+$"),
            ],
            ESPERANDO_MONTO: [MessageHandler(filters.TEXT & ~filters.COMMAND, recibir_monto)],
            ESPERANDO_NOTA: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, recibir_nota),
                MessageHandler(filters.COMMAND, skip_nota),
            ],
            ESPERANDO_DIAS_CUSTOM: [MessageHandler(filters.TEXT & ~filters.COMMAND, recibir_dias_custom)],
        },
        fallbacks=[CallbackQueryHandler(menu_personal, pattern="^cat_personal$")],
        per_message=False,
    )