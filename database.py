import sqlite3
from datetime import datetime
import config


def get_conn():
    return sqlite3.connect(config.DB_NAME)


def init_db():
    conn = get_conn()
    c = conn.cursor()

    # Tabla: Ingresos y Gastos personales
    c.execute("""
        CREATE TABLE IF NOT EXISTS personal (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            tipo TEXT,         -- 'ingreso' o 'gasto'
            categoria TEXT,    -- SUELDO, CACHUELOS, FIJOS, DIARIOS, GUSTITOS, OTROS
            monto REAL,
            nota TEXT,
            fecha TEXT
        )
    """)

    # Tabla: Ventas del emprendimiento
    c.execute("""
        CREATE TABLE IF NOT EXISTS ventas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            producto TEXT,
            precio REAL,
            metodo_pago TEXT,  -- EFECTIVO, YAPE, PLIN, TARJETA, POR COBRAR
            cliente TEXT,
            fecha TEXT
        )
    """)

    # Tabla: Compras/inversiones del negocio
    c.execute("""
        CREATE TABLE IF NOT EXISTS compras_negocio (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            categoria TEXT,    -- MERCADERÍA, HERRAMIENTAS, PUBLICIDAD, PASAJES
            monto REAL,
            nota TEXT,
            fecha TEXT
        )
    """)

    # Tabla: Deudas de clientes del negocio
    c.execute("""
        CREATE TABLE IF NOT EXISTS deudas_clientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            cliente TEXT,
            monto REAL,
            producto TEXT,
            estado TEXT,       -- 'pendiente' o 'cobrado'
            fecha TEXT
        )
    """)

    # Tabla: Préstamos personales
    c.execute("""
        CREATE TABLE IF NOT EXISTS prestamos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            tipo TEXT,         -- 'preste' (salió de ti) o 'prestaron' (te dieron)
            persona TEXT,
            monto REAL,
            nota TEXT,
            estado TEXT,       -- 'pendiente' o 'pagado'
            fecha TEXT
        )
    """)

    # Tabla: Tareas
    c.execute("""
        CREATE TABLE IF NOT EXISTS tareas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            descripcion TEXT,
            estado TEXT,       -- 'pendiente' o 'terminada'
            fecha TEXT
        )
    """)

    # Tabla: Recordatorios
    c.execute("""
        CREATE TABLE IF NOT EXISTS recordatorios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            descripcion TEXT,
            fecha_recordatorio TEXT,
            estado TEXT        -- 'pendiente' o 'enviado'
        )
    """)

    # Tabla: Notas
    c.execute("""
        CREATE TABLE IF NOT EXISTS notas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            titulo TEXT,
            contenido TEXT,
            fecha TEXT
        )
    """)

    conn.commit()
    conn.close()
    print("✅ Base de datos inicializada.")


# ─── HELPERS GENERALES ───────────────────────────────────────────────

def ahora():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def hoy():
    return datetime.now().strftime("%d/%m/%Y")


# ─── PERSONAL ────────────────────────────────────────────────────────

def guardar_personal(user_id, tipo, categoria, monto, nota):
    conn = get_conn()
    conn.execute(
        "INSERT INTO personal (user_id, tipo, categoria, monto, nota, fecha) VALUES (?,?,?,?,?,?)",
        (user_id, tipo, categoria, monto, nota, ahora())
    )
    conn.commit()
    conn.close()

def obtener_personal(user_id, dias=None):
    conn = get_conn()
    if dias:
        rows = conn.execute(
            "SELECT * FROM personal WHERE user_id=? AND fecha >= datetime('now', ?)",
            (user_id, f"-{dias} days")
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM personal WHERE user_id=? AND fecha >= datetime('now', 'start of month')",
            (user_id,)
        ).fetchall()
    conn.close()
    return rows


# ─── EMPRENDIMIENTO ──────────────────────────────────────────────────

def guardar_venta(user_id, producto, precio, metodo, cliente=""):
    conn = get_conn()
    conn.execute(
        "INSERT INTO ventas (user_id, producto, precio, metodo_pago, cliente, fecha) VALUES (?,?,?,?,?,?)",
        (user_id, producto, precio, metodo, cliente, ahora())
    )
    conn.commit()
    conn.close()

def guardar_compra_negocio(user_id, categoria, monto, nota):
    conn = get_conn()
    conn.execute(
        "INSERT INTO compras_negocio (user_id, categoria, monto, nota, fecha) VALUES (?,?,?,?,?)",
        (user_id, categoria, monto, nota, ahora())
    )
    conn.commit()
    conn.close()

def guardar_deuda_cliente(user_id, cliente, monto, producto):
    conn = get_conn()
    conn.execute(
        "INSERT INTO deudas_clientes (user_id, cliente, monto, producto, estado, fecha) VALUES (?,?,?,?,?,?)",
        (user_id, cliente, monto, producto, "pendiente", ahora())
    )
    conn.commit()
    conn.close()

def obtener_deudas_clientes(user_id):
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM deudas_clientes WHERE user_id=? AND estado='pendiente'", (user_id,)
    ).fetchall()
    conn.close()
    return rows

def marcar_deuda_cobrada(deuda_id):
    conn = get_conn()
    conn.execute("UPDATE deudas_clientes SET estado='cobrado' WHERE id=?", (deuda_id,))
    conn.commit()
    conn.close()

def obtener_ventas(user_id, dias=None):
    conn = get_conn()
    if dias:
        rows = conn.execute(
            "SELECT * FROM ventas WHERE user_id=? AND fecha >= datetime('now', ?)",
            (user_id, f"-{dias} days")
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM ventas WHERE user_id=?", (user_id,)).fetchall()
    conn.close()
    return rows

def obtener_compras_negocio(user_id, dias=None):
    conn = get_conn()
    if dias:
        rows = conn.execute(
            "SELECT * FROM compras_negocio WHERE user_id=? AND fecha >= datetime('now', ?)",
            (user_id, f"-{dias} days")
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM compras_negocio WHERE user_id=?", (user_id,)).fetchall()
    conn.close()
    return rows


# ─── PRÉSTAMOS ────────────────────────────────────────────────────────

def guardar_prestamo(user_id, tipo, persona, monto, nota):
    conn = get_conn()
    conn.execute(
        "INSERT INTO prestamos (user_id, tipo, persona, monto, nota, estado, fecha) VALUES (?,?,?,?,?,?,?)",
        (user_id, tipo, persona, monto, nota, "pendiente", ahora())
    )
    conn.commit()
    conn.close()

def obtener_prestamos(user_id):
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM prestamos WHERE user_id=? AND estado='pendiente'", (user_id,)
    ).fetchall()
    conn.close()
    return rows

def marcar_prestamo_pagado(prestamo_id):
    conn = get_conn()
    conn.execute("UPDATE prestamos SET estado='pagado' WHERE id=?", (prestamo_id,))
    conn.commit()
    conn.close()


# ─── AGENDA ──────────────────────────────────────────────────────────

def guardar_tarea(user_id, descripcion):
    conn = get_conn()
    conn.execute(
        "INSERT INTO tareas (user_id, descripcion, estado, fecha) VALUES (?,?,?,?)",
        (user_id, descripcion, "pendiente", ahora())
    )
    conn.commit()
    conn.close()

def obtener_tareas(user_id):
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM tareas WHERE user_id=? AND estado='pendiente'", (user_id,)
    ).fetchall()
    conn.close()
    return rows

def marcar_tarea_hecha(tarea_id):
    conn = get_conn()
    conn.execute("UPDATE tareas SET estado='terminada' WHERE id=?", (tarea_id,))
    conn.commit()
    conn.close()

def guardar_recordatorio(user_id, descripcion, fecha_recordatorio):
    conn = get_conn()
    conn.execute(
        "INSERT INTO recordatorios (user_id, descripcion, fecha_recordatorio, estado) VALUES (?,?,?,?)",
        (user_id, descripcion, fecha_recordatorio, "pendiente")
    )
    conn.commit()
    conn.close()

def obtener_recordatorios_pendientes():
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM recordatorios WHERE estado='pendiente' AND fecha_recordatorio <= datetime('now')"
    ).fetchall()
    conn.close()
    return rows

def marcar_recordatorio_enviado(rec_id):
    conn = get_conn()
    conn.execute("UPDATE recordatorios SET estado='enviado' WHERE id=?", (rec_id,))
    conn.commit()
    conn.close()

def guardar_nota(user_id, titulo, contenido):
    conn = get_conn()
    conn.execute(
        "INSERT INTO notas (user_id, titulo, contenido, fecha) VALUES (?,?,?,?)",
        (user_id, titulo, contenido, ahora())
    )
    conn.commit()
    conn.close()

def obtener_notas(user_id):
    conn = get_conn()
    rows = conn.execute("SELECT * FROM notas WHERE user_id=?", (user_id,)).fetchall()
    conn.close()
    return rows
