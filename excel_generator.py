import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from datetime import datetime
import os

OUTPUT_DIR = "excel_reports"
os.makedirs(OUTPUT_DIR, exist_ok=True)


def _estilo_encabezado(ws, fila, columnas, color="1F4E79"):
    fill = PatternFill("solid", fgColor=color)
    font = Font(bold=True, color="FFFFFF", size=11)
    border = Border(bottom=Side(style="medium", color="000000"))
    for col in range(1, columnas + 1):
        cell = ws.cell(row=fila, column=col)
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border


def _estilo_fila(ws, fila, columnas, par=True):
    fill = PatternFill("solid", fgColor="D6E4F0" if par else "FFFFFF")
    for col in range(1, columnas + 1):
        cell = ws.cell(row=fila, column=col)
        cell.fill = fill
        cell.alignment = Alignment(horizontal="center")


def _autofit(ws):
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.value:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = min(max_len + 4, 40)


def _titulo_hoja(ws, titulo, columnas):
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=columnas)
    cell = ws.cell(row=1, column=1, value=titulo)
    cell.font = Font(bold=True, size=14, color="FFFFFF")
    cell.fill = PatternFill("solid", fgColor="0D3B66")
    cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 30
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=columnas)
    fecha_cell = ws.cell(row=2, column=1, value=f"Generado: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
    fecha_cell.font = Font(italic=True, size=10, color="555555")
    fecha_cell.alignment = Alignment(horizontal="right")


def generar_excel_personal(user_id, registros):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Movimientos"
    cols = 5
    _titulo_hoja(ws, "GESTION PERSONAL - MOVIMIENTOS", cols)
    headers = ["Fecha", "Tipo", "Categoria", "Monto (S/)", "Nota"]
    for i, h in enumerate(headers, 1):
        ws.cell(row=3, column=i, value=h)
    _estilo_encabezado(ws, 3, cols)
    ingresos_total = 0
    gastos_total = 0
    for idx, r in enumerate(registros, 1):
        fila = idx + 3
        ws.cell(fila, 1, r[6][:10] if len(r) > 6 and r[6] else "")
        ws.cell(fila, 2, "Ingreso" if r[2] == "ingreso" else "Gasto")
        ws.cell(fila, 3, r[3])
        ws.cell(fila, 4, r[4])
        ws.cell(fila, 5, r[5] or "")
        _estilo_fila(ws, fila, cols, idx % 2 == 0)
        if r[2] == "ingreso":
            ingresos_total += r[4]
        else:
            gastos_total += r[4]
    fila_total = len(registros) + 4
    ws.cell(fila_total, 3, "TOTAL INGRESOS:").font = Font(bold=True)
    ws.cell(fila_total, 4, ingresos_total).font = Font(bold=True, color="1A7A1A")
    ws.cell(fila_total + 1, 3, "TOTAL GASTOS:").font = Font(bold=True)
    ws.cell(fila_total + 1, 4, gastos_total).font = Font(bold=True, color="CC0000")
    saldo = ingresos_total - gastos_total
    ws.cell(fila_total + 2, 3, "SALDO:").font = Font(bold=True)
    ws.cell(fila_total + 2, 4, saldo).font = Font(bold=True, color="1A7A1A" if saldo >= 0 else "CC0000")
    _autofit(ws)
    path = f"{OUTPUT_DIR}/personal_{user_id}.xlsx"
    wb.save(path)
    return path


def generar_excel_emprendimiento(user_id, ventas, compras, deudas):
    wb = openpyxl.Workbook()
    ws1 = wb.active
    ws1.title = "Ventas"
    cols = 5
    _titulo_hoja(ws1, "VENTAS DEL NEGOCIO", cols)
    for i, h in enumerate(["Fecha", "Producto", "Precio (S/)", "Metodo de Pago", "Cliente"], 1):
        ws1.cell(3, i, h)
    _estilo_encabezado(ws1, 3, cols, "1A7A1A")
    for idx, v in enumerate(ventas, 1):
        fila = idx + 3
        ws1.cell(fila, 1, v[6][:10] if len(v) > 6 and v[6] else "")
        ws1.cell(fila, 2, v[2])
        ws1.cell(fila, 3, v[3])
        ws1.cell(fila, 4, v[4])
        ws1.cell(fila, 5, v[5] or "-")
        _estilo_fila(ws1, fila, cols, idx % 2 == 0)
    total_ventas = sum(v[3] for v in ventas)
    ws1.cell(len(ventas) + 4, 2, "TOTAL VENTAS:").font = Font(bold=True)
    ws1.cell(len(ventas) + 4, 3, total_ventas).font = Font(bold=True, color="1A7A1A")

    ws2 = wb.create_sheet("Compras y Gastos")
    _titulo_hoja(ws2, "COMPRAS Y GASTOS DEL NEGOCIO", 4)
    for i, h in enumerate(["Fecha", "Categoria", "Monto (S/)", "Nota"], 1):
        ws2.cell(3, i, h)
    _estilo_encabezado(ws2, 3, 4, "CC0000")
    for idx, c in enumerate(compras, 1):
        fila = idx + 3
        ws2.cell(fila, 1, c[5][:10] if len(c) > 5 and c[5] else "")
        ws2.cell(fila, 2, c[2])
        ws2.cell(fila, 3, c[3])
        ws2.cell(fila, 4, c[4] or "")
        _estilo_fila(ws2, fila, 4, idx % 2 == 0)
    total_compras = sum(c[3] for c in compras)
    ws2.cell(len(compras) + 4, 2, "TOTAL GASTOS:").font = Font(bold=True)
    ws2.cell(len(compras) + 4, 3, total_compras).font = Font(bold=True, color="CC0000")

    ws3 = wb.create_sheet("Clientes Morosos")
    _titulo_hoja(ws3, "CLIENTES CON DEUDA", 5)
    for i, h in enumerate(["Fecha", "Cliente", "Producto", "Monto (S/)", "Estado"], 1):
        ws3.cell(3, i, h)
    _estilo_encabezado(ws3, 3, 5, "7B2FBE")
    for idx, d in enumerate(deudas, 1):
        fila = idx + 3
        ws3.cell(fila, 1, d[6][:10] if len(d) > 6 and d[6] else "")
        ws3.cell(fila, 2, d[2])
        ws3.cell(fila, 3, d[4])
        ws3.cell(fila, 4, d[3])
        ws3.cell(fila, 5, "Cobrado" if d[5] == "cobrado" else "Pendiente")
        _estilo_fila(ws3, fila, 5, idx % 2 == 0)

    ws4 = wb.create_sheet("Resumen General")
    _titulo_hoja(ws4, "RESUMEN GENERAL DEL NEGOCIO", 2)
    ganancia = total_ventas - total_compras
    data = [
        ("Total Ventas", total_ventas),
        ("Total Gastos", total_compras),
        ("GANANCIA NETA", ganancia),
        ("N de Ventas", len(ventas)),
    ]
    for i, (label, val) in enumerate(data, 4):
        ws4.cell(i, 1, label).font = Font(bold=True)
        ws4.cell(i, 2, val).font = Font(bold=True, color="1A7A1A" if ganancia >= 0 else "CC0000")

    for w in [ws1, ws2, ws3, ws4]:
        _autofit(w)
    path = f"{OUTPUT_DIR}/emprendimiento_{user_id}.xlsx"
    wb.save(path)
    return path


def generar_excel_prestamos(user_id, prestamos):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Prestamos"
    cols = 6
    _titulo_hoja(ws, "PRESTAMOS Y DEUDAS", cols)
    for i, h in enumerate(["Fecha", "Operacion", "Persona", "Monto (S/)", "Nota", "Estado"], 1):
        ws.cell(3, i, h)
    _estilo_encabezado(ws, 3, cols, "0D3B66")
    for idx, p in enumerate(prestamos, 1):
        fila = idx + 3
        ws.cell(fila, 1, p[7][:10] if len(p) > 7 and p[7] else "")
        ws.cell(fila, 2, "Prestamo a otro" if p[2] == "preste" else "Prestamo de otro")
        ws.cell(fila, 3, p[3])
        ws.cell(fila, 4, p[4])
        ws.cell(fila, 5, p[5] or "")
        ws.cell(fila, 6, "Pagado" if p[6] == "pagado" else "Pendiente")
        _estilo_fila(ws, fila, cols, idx % 2 == 0)
    pendientes_cobrar = sum(p[4] for p in prestamos if p[2] == "preste" and p[6] == "pendiente")
    pendientes_pagar = sum(p[4] for p in prestamos if p[2] == "prestaron" and p[6] == "pendiente")
    balance = pendientes_cobrar - pendientes_pagar
    fila_res = len(prestamos) + 5
    ws.cell(fila_res, 2, "Por cobrar:").font = Font(bold=True)
    ws.cell(fila_res, 3, f"S/ {pendientes_cobrar:.2f}").font = Font(bold=True, color="E69B00")
    ws.cell(fila_res + 1, 2, "Por pagar:").font = Font(bold=True)
    ws.cell(fila_res + 1, 3, f"S/ {pendientes_pagar:.2f}").font = Font(bold=True, color="CC0000")
    ws.cell(fila_res + 2, 2, "Balance:").font = Font(bold=True)
    ws.cell(fila_res + 2, 3, f"S/ {abs(balance):.2f}").font = Font(bold=True, color="1A7A1A" if balance >= 0 else "CC0000")
    _autofit(ws)
    path = f"{OUTPUT_DIR}/prestamos_{user_id}.xlsx"
    wb.save(path)
    return path
