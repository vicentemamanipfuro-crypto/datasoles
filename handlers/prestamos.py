
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ConversationHandler, CallbackQueryHandler, MessageHandler,
    filters, ContextTypes
)
from database import guardar_prestamo, obtener_prestamos, marcar_prestamo_pagado
from excel_generator import generar_excel_prestamos

(PREST_MENU, PREST_PERSONA, PREST_MONTO, PREST_NOTA) = range(4)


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


async def menu_prestamos(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("💸 PRESTÉ PLATA", callback_data="pr_preste"),
         InlineKeyboardButton("📥 ME PRESTARON", callback_data="pr_prestaron")],
        [InlineKeyboardButton("📋 LISTA DE DEUDAS", callback_data="pr_lista")],
        [InlineKeyboardButton("✅ REGISTRAR PAGO", callback_data="pr_pago")],
        [InlineKeyboardButton("📂 DESCARGAR EXCEL", callback_data="pr_excel")],
        [InlineKeyboardButton("⬅️ VOLVER AL INICIO", callback_data="menu_inicio")],
    ]
    await _send_menu(update, context, "🤝 *PRÉSTAMOS & DEUDAS*\n\n¿Qué quieres registrar?", keyboard)
    return PREST_MENU


async def iniciar_prestamo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    tipo = "preste" if query.data == "pr_preste" else "prestaron"
    context.user_data["prestamo_tipo"] = tipo
    texto = "💸 ¿A quién le prestaste?" if tipo == "preste" else "📥 ¿Quién te prestó?"
    try:
        await query.edit_message_text(texto)
    except Exception:
        await query.delete_message()
        await context.bot.send_message(chat_id=update.effective_chat.id, text=texto)
    return PREST_PERSONA



async def recibir_persona(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["prestamo_persona"] = update.message.text
    await update.message.reply_text("cuanto? (ej: `50.00`)", parse_mode="Markdown")
    return PREST_MONTO


async def recibir_monto_prestamo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        monto = float(update.message.text.replace(",", ".").replace("S/", "").strip())
        context.user_data["prestamo_monto"] = monto
        await update.message.reply_text("📝 ¿Alguna nota? (ej: 'Para su pasaje') o envía /skip:")
        return PREST_NOTA
    except ValueError:
        await update.message.reply_text("❌ Monto inválido. Ej: `50.00`", parse_mode="Markdown")
        return PREST_MONTO


async def recibir_nota_prestamo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    nota = "" if update.message.text == "/skip" else update.message.text
    uid = update.effective_user.id
    tipo = context.user_data["prestamo_tipo"]
    persona = context.user_data["prestamo_persona"]
    monto = context.user_data["prestamo_monto"]
    guardar_prestamo(uid, tipo, persona, monto, nota)
    if tipo == "preste":
        texto = f"✅ *Registrado: Prestaste S/ {monto:.2f} a {persona}*"
    else:
        texto = f"✅ *Registrado: {persona} te prestó S/ {monto:.2f}*"
    if nota:
        texto += f"\n📝 Nota: {nota}"
    keyboard = [[InlineKeyboardButton("⬅️ Volver", callback_data="cat_prestamos")]]
    await update.message.reply_text(texto, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))
    return ConversationHandler.END


async def lista_deudas(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    prestamos = obtener_prestamos(uid)
    por_cobrar = [p for p in prestamos if p[2] == "preste"]
    por_pagar = [p for p in prestamos if p[2] == "prestaron"]
    total_cobrar = sum(p[4] for p in por_cobrar)
    total_pagar = sum(p[4] for p in por_pagar)
    balance = total_cobrar - total_pagar
    texto = "🤝 *CUENTAS PENDIENTES:*\n\n"
    texto += "🟡 *POR COBRAR (Tú prestaste):*\n"
    if por_cobrar:
        for p in por_cobrar:
            texto += f"  ▸ {p[3]}: S/ {p[4]:.2f}\n"
        texto += f"  Total: S/ {total_cobrar:.2f}\n"
    else:
        texto += "  Ninguna 🎉\n"
    texto += "\n🔴 *POR PAGAR (Te prestaron):*\n"
    if por_pagar:
        for p in por_pagar:
            texto += f"  ▸ {p[3]}: S/ {p[4]:.2f}\n"
        texto += f"  Total: S/ {total_pagar:.2f}\n"
    else:
        texto += "  Ninguna 🎉\n"
    emoji = "🟢" if balance >= 0 else "🔴"
    texto += f"\n{'─' * 25}\n{emoji} *Balance: S/ {abs(balance):.2f} {'a favor' if balance >= 0 else 'debes'}*"
    keyboard = [[InlineKeyboardButton("⬅️ Volver", callback_data="cat_prestamos")]]
    await _send_menu(update, context, texto, keyboard)
    return PREST_MENU


async def menu_registrar_pago(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    prestamos = obtener_prestamos(uid)
    if not prestamos:
        await _send_menu(update, context, "✅ No hay préstamos pendientes.",
                         [[InlineKeyboardButton("⬅️ Volver", callback_data="cat_prestamos")]])
        return PREST_MENU
    keyboard = []
    for p in prestamos:
        tipo_emoji = "💸" if p[2] == "preste" else "📥"
        keyboard.append([InlineKeyboardButton(f"{tipo_emoji} {p[3]} - S/ {p[4]:.2f}", callback_data=f"pagado_{p[0]}")])
    keyboard.append([InlineKeyboardButton("⬅️ Volver", callback_data="cat_prestamos")])
    await _send_menu(update, context, "✅ *¿Qué préstamo fue pagado?*", keyboard)
    return PREST_MENU


async def confirmar_pago_prestamo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    prestamo_id = int(update.callback_query.data.split("_")[1])
    marcar_prestamo_pagado(prestamo_id)
    await update.callback_query.answer("✅ ¡Marcado como pagado!")
    await lista_deudas(update, context)
    return PREST_MENU


async def descargar_excel_prestamos(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("Generando Excel... ⏳")
    uid = update.effective_user.id
    from database import get_conn
    conn = get_conn()
    todos = conn.execute("SELECT * FROM prestamos WHERE user_id=?", (uid,)).fetchall()
    conn.close()
    path = generar_excel_prestamos(uid, todos)
    await context.bot.send_document(
        chat_id=uid, document=open(path, "rb"),
        filename="reporte_prestamos.xlsx",
        caption="📂 *Reporte de préstamos* ✅", parse_mode="Markdown"
    )
    return PREST_MENU


def get_conversation_handler():
    return ConversationHandler(
        entry_points=[CallbackQueryHandler(menu_prestamos, pattern="^cat_prestamos$")],
        states={
            PREST_MENU: [
                CallbackQueryHandler(iniciar_prestamo, pattern="^pr_(preste|prestaron)$"),
                CallbackQueryHandler(lista_deudas, pattern="^pr_lista$"),
                CallbackQueryHandler(menu_registrar_pago, pattern="^pr_pago$"),
                CallbackQueryHandler(confirmar_pago_prestamo, pattern="^pagado_\\d+$"),
                CallbackQueryHandler(descargar_excel_prestamos, pattern="^pr_excel$"),
            ],
            PREST_PERSONA: [MessageHandler(filters.TEXT & ~filters.COMMAND, recibir_persona)],
            PREST_MONTO: [MessageHandler(filters.TEXT & ~filters.COMMAND, recibir_monto_prestamo)],
            PREST_NOTA: [MessageHandler(filters.TEXT & ~filters.COMMAND, recibir_nota_prestamo)],
        },
        fallbacks=[CallbackQueryHandler(menu_prestamos, pattern="^cat_prestamos$")],
        per_message=False,
    )