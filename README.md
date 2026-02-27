# 🤖 Bot de Gestión Personal - Telegram

Bot completo para gestionar finanzas personales, emprendimiento, préstamos y agenda.

## 📁 Estructura del Proyecto
```
bot/
├── main.py              # Archivo principal, arranca el bot
├── config.py            # Tu TOKEN va aquí
├── database.py          # Base de datos SQLite
├── excel_generator.py   # Genera los reportes Excel
├── requirements.txt     # Dependencias
├── handlers/
│   ├── personal.py      # Categoría A: Ingresos/Gastos
│   ├── emprendimiento.py # Categoría B: Ventas/Compras
│   ├── prestamos.py     # Categoría C: Préstamos
│   └── agenda.py        # Categoría D: Tareas/Recordatorios
└── excel_reports/       # (se crea automático) Aquí van los .xlsx
```

## ⚙️ Instalación paso a paso

### 1. Instala Python (si no lo tienes)
Descarga Python 3.11+ desde https://www.python.org/

### 2. Instala las dependencias
Abre una terminal/CMD en la carpeta del bot y ejecuta:
```bash
pip install -r requirements.txt
```

### 3. Configura tu TOKEN
Abre `config.py` y reemplaza `AQUI_VA_TU_TOKEN` con tu token real de @BotFather:
```python
TOKEN = "1234567890:AAExxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
```

O también puedes usar una variable de entorno (más seguro):
```bash
# En Windows:
set TELEGRAM_TOKEN=tu_token_aqui

# En Linux/Mac:
export TELEGRAM_TOKEN=tu_token_aqui
```

### 4. Ejecuta el bot
```bash
python main.py
```

¡Listo! Busca tu bot en Telegram y escribe `/start`

## 🚀 Funcionalidades

### 💰 Gestión Personal (Cat. A)
- Registrar ingresos: Sueldo, Cachuelos, Otros
- Registrar gastos: Fijos, Diarios, Gustitos
- Ver tu "chanchito" (balance del mes)
- Reportes de hoy, semana, mes o rango personalizado
- Descargar Excel con todos los movimientos

### 💼 Emprendimiento (Cat. B)
- Registrar ventas con método de pago (Efectivo, Yape, Plin, Tarjeta, Por cobrar)
- Registrar compras/inversiones del negocio
- Gestionar clientes morosos
- Reportes de ventas y ganancias
- Excel completo con hojas separadas

### 🤝 Préstamos (Cat. C)
- Registrar plata que prestas a otros
- Registrar plata que te prestan a ti
- Lista de deudas pendientes con balance
- Marcar préstamos como pagados
- Excel con historial completo

### 📅 Agenda (Cat. D)
- Nueva tarea rápida
- Recordatorios automáticos (bot te avisa a la hora exacta ⏰)
- Blog de notas con título y contenido
- Ver tareas pendientes y marcarlas como hechas
- Resumen diario de agenda

## ❓ Problemas comunes

**Error: "Token inválido"** → Verifica que el token en config.py sea correcto

**Error al instalar** → Prueba con `pip3 install -r requirements.txt`

**El bot no responde** → Asegúrate de que main.py esté corriendo en la terminal
