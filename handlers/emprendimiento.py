from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ConversationHandler, CallbackQueryHandler, MessageHandler,
    filters, ContextTypes
)
from database import (
    guardar_venta, guardar_compra_negocio, guardar_deuda_cliente,
    obtener_deudas_clientes, marcar_deuda_cobrada,
    obtener_ventas, obtener_compras_negocio
)
from excel_generator import generar_excel_emprendimiento

(EMP_MENU, EMP_VENTA_PRODUCTO, EMP_VENTA_PRECIO, EMP_VENTA_PAGO,
 EMP_COMPRA_MONTO, EMP_COMPRA_NOTA, EMP_DEUDA_CLIENTE) = range(7)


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


async def menu_emprendimiento(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("📦 REGISTRAR VENTA", callback_data="e_venta"),
         InlineKeyboardButton("🛒 COMPRAS/INVERSIÓN", callback_data="e_compra")],
        [InlineKeyboardButton("👥 CLIENTES/DEUDAS", callback_data="e_clientes"),
         InlineKeyboardButton("📊 REPORTES EXCEL", callback_data="e_reportes")],
        [InlineKeyboardButton("⬅️ VOLVER AL INICIO", callback_data="menu_inicio")],
    ]
    await _send_menu(update, context, "💼 *MI EMPRENDIMIENTO*\n\n¿Qué quieres registrar?", keyboard)
    return EMP_MENU


async def iniciar_venta(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await _send_menu(update, context, "📦 *NUEVA VENTA*\n\n¿Cuál es el nombre del producto?",
                     [[InlineKeyboardButton("❌ CANCELAR", callback_data="cat_emprendimiento")]])
    return EMP_VENTA_PRODUCTO


async def recibir_producto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["venta_producto"] = update.message.text
    await update.message.reply_text("💵 ¿Cuál es el precio? (ej: `35.00`)", parse_mode="Markdown")
    return EMP_VENTA_PRECIO


async def recibir_precio_venta(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        precio = float(update.message.text.replace(",", ".").replace("S/", "").strip())
        context.user_data["venta_precio"] = precio
        keyboard = [
            [InlineKeyboardButton("💵 EFECTIVO", callback_data="ev_EFECTIVO"),
             InlineKeyboardButton("📱 YAPE", callback_data="ev_YAPE")],
            [InlineKeyboardButton("💠 PLIN", callback_data="ev_PLIN"),
             InlineKeyboardButton("💳 TARJETA", callback_data="ev_TARJETA")],
            [InlineKeyboardButton("⏳ POR COBRAR", callback_data="ev_PORCOBRAR")],
            [InlineKeyboardButton("❌ CANCELAR", callback_data="cat_emprendimiento")],
        ]
        await update.message.reply_text("💳 ¿Cómo pagó el cliente?", reply_markup=InlineKeyboardMarkup(keyboard))
        return EMP_VENTA_PAGO
    except ValueError:
        await update.message.reply_text("❌ Precio inválido. Ej: `35.00`", parse_mode="Markdown")
        return EMP_VENTA_PRECIO


async def recibir_metodo_pago(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    metodo = query.data.split("_", 1)[1]
    uid = update.effective_user.id
    producto = context.user_data["venta_producto"]
    precio = context.user_data["venta_precio"]
    if metodo == "PORCOBRAR":
        context.user_data["venta_metodo"] = "POR COBRAR"
        await query.edit_message_text("👤 ¿Cuál es el nombre del cliente?")
        return EMP_DEUDA_CLIENTE
    guardar_venta(uid, producto, precio, metodo)
    keyboard = [[InlineKeyboardButton("⬅️ Volver", callback_data="cat_emprendimiento")]]
    await query.edit_message_text(
        f"✅ *¡Venta registrada!*\n\n📦 Producto: {producto}\n💵 Precio: S/ {precio:.2f}\n💳 Método: {metodo}",
        parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return ConversationHandler.END


async def recibir_cliente_deuda(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cliente = update.message.text
    uid = update.effective_user.id
    producto = context.user_data.get("venta_producto", "Producto")
    precio = context.user_data.get("venta_precio", 0)
    guardar_venta(uid, producto, precio, "POR COBRAR", cliente)
    guardar_deuda_cliente(uid, cliente, precio, producto)
    keyboard = [[InlineKeyboardButton("⬅️ Volver", callback_data="cat_emprendimiento")]]
    await update.message.reply_text(
        f"✅ *¡Venta y deuda registradas!*\n\n📦 {producto}\n💵 S/ {precio:.2f}\n👤 {cliente}\n⏳ POR COBRAR",
        parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return ConversationHandler.END


async def menu_compra(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("📦 MERCADERÍA", callback_data="ec_MERCADERIA"),
         InlineKeyboardButton("🛠️ HERRAMIENTAS", callback_data="ec_HERRAMIENTAS")],
        [InlineKeyboardButton("📢 PUBLICIDAD", callback_data="ec_PUBLICIDAD"),
         InlineKeyboardButton("🚚 PASAJES/FLETE", callback_data="ec_PASAJES")],
        [InlineKeyboardButton("⬅️ VOLVER", callback_data="cat_emprendimiento")],
    ]
    await _send_menu(update, context, "🛒 *COMPRAS / INVERSIÓN*\n\n¿En qué gastó el negocio?", keyboard)
    return EMP_MENU


async def seleccionar_categoria_compra(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    categoria = query.data.split("_", 1)[1]
    context.user_data["compra_categoria"] = categoria
    await _send_menu(update, context, f"🛒 *{categoria}*\n\n¿Cuánto gastaste? (ej: `150.00`)",
                     [[InlineKeyboardButton("❌ CANCELAR", callback_data="cat_emprendimiento")]])
    return EMP_COMPRA_MONTO


async def recibir_monto_compra(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        monto = float(update.message.text.replace(",", ".").replace("S/", "").strip())
        context.user_data["compra_monto"] = monto
        await update.message.reply_text("📝 ¿Alguna nota? (opcional, envía /skip para saltar):")
        return EMP_COMPRA_NOTA
    except ValueError:
        await update.message.reply_text("❌ Monto inválido. Ej: `150.00`", parse_mode="Markdown")
        return EMP_COMPRA_MONTO


async def recibir_nota_compra(update: Update, context: ContextTypes.DEFAULT_TYPE):
    nota = "" if update.message.text == "/skip" else update.message.text
    uid = update.effective_user.id
    guardar_compra_negocio(uid, context.user_data["compra_categoria"], context.user_data["compra_monto"], nota)
    keyboard = [[InlineKeyboardButton("⬅️ Volver", callback_data="cat_emprendimiento")]]
    await update.message.reply_text(
        f"✅ *¡Compra registrada!*\n\n📂 {context.user_data['compra_categoria']}\n💵 S/ {context.user_data['compra_monto']:.2f}",
        parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return ConversationHandler.END


async def menu_clientes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("📋 LISTA DE MOROSOS", callback_data="ed_lista")],
        [InlineKeyboardButton("✅ MARCAR COBRADO", callback_data="ed_cobrar")],
        [InlineKeyboardButton("⬅️ VOLVER", callback_data="cat_emprendimiento")],
    ]
    await _send_menu(update, context, "👥 *CLIENTES & DEUDAS*\n\n¿Qué quieres hacer?", keyboard)
    return EMP_MENU


async def lista_morosos(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    deudas = obtener_deudas_clientes(uid)
    if not deudas:
        texto = "✅ *¡No hay deudas pendientes!* Todo cobrado."
    else:
        total = sum(d[3] for d in deudas)
        texto = "📋 *LISTA DE MOROSOS:*\n\n"
        for d in deudas:
            texto += f"👤 {d[2]}: S/ {d[3]:.2f} ({d[4]})\n"
        texto += f"\n💰 *Total por cobrar: S/ {total:.2f}*"
    keyboard = [[InlineKeyboardButton("⬅️ Volver", callback_data="e_clientes")]]
    await _send_menu(update, context, texto, keyboard)
    return EMP_MENU


async def menu_marcar_cobrado(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    deudas = obtener_deudas_clientes(uid)
    if not deudas:
        await _send_menu(update, context, "✅ No hay deudas pendientes.",
                         [[InlineKeyboardButton("⬅️ Volver", callback_data="e_clientes")]])
        return EMP_MENU
    keyboard = []
    for d in deudas:
        keyboard.append([InlineKeyboardButton(f"✅ {d[2]} - S/ {d[3]:.2f}", callback_data=f"cobrar_{d[0]}")])
    keyboard.append([InlineKeyboardButton("⬅️ Volver", callback_data="e_clientes")])
    await _send_menu(update, context, "✅ *¿A quién marcas como cobrado?*", keyboard)
    return EMP_MENU


async def confirmar_cobro(update: Update, context: ContextTypes.DEFAULT_TYPE):
    deuda_id = int(update.callback_query.data.split("_")[1])
    marcar_deuda_cobrada(deuda_id)
    await update.callback_query.answer("✅ ¡Marcado como cobrado!")
    await menu_clientes(update, context)
    return EMP_MENU


async def menu_reportes_emp(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("☀️ HOY", callback_data="er_1"),
         InlineKeyboardButton("📅 2 DÍAS", callback_data="er_2")],
        [InlineKeyboardButton("🗓️ ESTA SEMANA", callback_data="er_7")],
        [InlineKeyboardButton("📂 DESCARGAR EXCEL", callback_data="er_excel")],
        [InlineKeyboardButton("⬅️ VOLVER", callback_data="cat_emprendimiento")],
    ]
    await _send_menu(update, context, "📊 *REPORTES DEL NEGOCIO*\n\n¿Qué período?", keyboard)
    return EMP_MENU


async def ver_reporte_emp(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    uid = update.effective_user.id
    dias = int(query.data.split("_")[1])
    etiqueta = {1: "HOY", 2: "ÚLTIMOS 2 DÍAS", 7: "ESTA SEMANA"}.get(dias, f"ÚLTIMOS {dias} DÍAS")
    ventas = obtener_ventas(uid, dias)
    compras = obtener_compras_negocio(uid, dias)
    total_ventas = sum(v[3] for v in ventas)
    total_compras = sum(c[3] for c in compras)
    ganancia = total_ventas - total_compras
    texto = f"📊 *REPORTE NEGOCIO - {etiqueta}*\n\n"
    texto += f"📦 Ventas: S/ {total_ventas:.2f} ({len(ventas)} transacciones)\n"
    texto += f"🛒 Compras/Gastos: S/ {total_compras:.2f}\n"
    emoji = "🟢" if ganancia >= 0 else "🔴"
    texto += f"\n{'─' * 25}\n{emoji} *Ganancia: S/ {ganancia:.2f}*"
    keyboard = [[InlineKeyboardButton("⬅️ Volver", callback_data="e_reportes")]]
    await _send_menu(update, context, texto, keyboard)
    return EMP_MENU


async def descargar_excel_emp(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("Generando Excel... ⏳")
    uid = update.effective_user.id
    try:
        ventas = obtener_ventas(uid)
        compras = obtener_compras_negocio(uid)
        deudas = obtener_deudas_clientes(uid)
        path = generar_excel_emprendimiento(uid, ventas, compras, deudas)
        await context.bot.send_document(
            chat_id=uid,
            document=open(path, "rb"),
            filename="reporte_negocio.xlsx",
            caption="📂 *Reporte del negocio* ✅",
            parse_mode="Markdown"
        )
    except Exception as e:
        await context.bot.send_message(
            chat_id=uid,
            text=f"❌ Error al generar Excel: {str(e)}"
        )
    return EMP_MENU


def get_conversation_handler():
    return ConversationHandler(
        entry_points=[CallbackQueryHandler(menu_emprendimiento, pattern="^cat_emprendimiento$")],
        states={
            EMP_MENU: [
                CallbackQueryHandler(iniciar_venta, pattern="^e_venta$"),
                CallbackQueryHandler(menu_compra, pattern="^e_compra$"),
                CallbackQueryHandler(menu_clientes, pattern="^e_clientes$"),
                CallbackQueryHandler(menu_reportes_emp, pattern="^e_reportes$"),
                CallbackQueryHandler(seleccionar_categoria_compra, pattern="^ec_.+$"),
                CallbackQueryHandler(lista_morosos, pattern="^ed_lista$"),
                CallbackQueryHandler(menu_marcar_cobrado, pattern="^ed_cobrar$"),
                CallbackQueryHandler(confirmar_cobro, pattern="^cobrar_\\d+$"),
                CallbackQueryHandler(ver_reporte_emp, pattern="^er_(1|2|7)$"),
                CallbackQueryHandler(descargar_excel_emp, pattern="^er_excel$"),
            ],
            EMP_VENTA_PRODUCTO: [MessageHandler(filters.TEXT & ~filters.COMMAND, recibir_producto)],
            EMP_VENTA_PRECIO: [MessageHandler(filters.TEXT & ~filters.COMMAND, recibir_precio_venta)],
            EMP_VENTA_PAGO: [CallbackQueryHandler(recibir_metodo_pago, pattern="^ev_")],
            EMP_COMPRA_MONTO: [MessageHandler(filters.TEXT & ~filters.COMMAND, recibir_monto_compra)],
            EMP_COMPRA_NOTA: [MessageHandler(filters.TEXT & ~filters.COMMAND, recibir_nota_compra)],
            EMP_DEUDA_CLIENTE: [MessageHandler(filters.TEXT & ~filters.COMMAND, recibir_cliente_deuda)],
        },
        fallbacks=[CallbackQueryHandler(menu_emprendimiento, pattern="^cat_emprendimiento$")],
        per_message=False,
    )

