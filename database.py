import sqlite3

DB_NAME = "copymax_data.db"

def conectar():
    """Establece conexión con la base de datos."""
    return sqlite3.connect(DB_NAME)

def iniciar_db():
    """
    Crea todas las tablas necesarias y aplica migraciones si es necesario.
    Este es el único lugar donde se debe definir el esquema de la BD.
    """
    with conectar() as conn:
        cursor = conn.cursor()

        # --- Tabla de Productos ---
        # Se usa nombre TEXT UNIQUE para evitar productos duplicados.
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS productos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                codigo TEXT,
                nombre TEXT UNIQUE,
                precio REAL,
                precio_caja REAL DEFAULT 0.0,
                costo REAL DEFAULT 0.0,
                stock INTEGER DEFAULT 0
            )
        """)
        
        # --- Migraciones para la tabla de productos (para BDs antiguas) ---
        try:
            cursor.execute("SELECT codigo FROM productos LIMIT 1")
        except sqlite3.OperationalError:
            cursor.execute("ALTER TABLE productos ADD COLUMN codigo TEXT")
        
        # Crear un índice único para el código de barras que permite valores NULL
        cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_producto_codigo ON productos (codigo) WHERE codigo IS NOT NULL")

        try:
            cursor.execute("SELECT precio_caja FROM productos LIMIT 1")
        except sqlite3.OperationalError:
            cursor.execute("ALTER TABLE productos ADD COLUMN precio_caja REAL DEFAULT 0.0")
        
        try:
            cursor.execute("SELECT costo FROM productos LIMIT 1")
        except sqlite3.OperationalError:
            cursor.execute("ALTER TABLE productos ADD COLUMN costo REAL DEFAULT 0.0")

        # --- Tabla de Ventas ---
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ventas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha TEXT,
                total REAL
            )
        """)

        # --- Tabla de Detalles de Venta ---
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ventas_detalle (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                venta_id INTEGER,
                producto_nombre TEXT,
                cantidad INTEGER,
                precio_unitario REAL,
                costo_unitario REAL,
                FOREIGN KEY (venta_id) REFERENCES ventas (id)
            )
        """)

        # --- Tabla del Taller ---
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS taller_servicios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cliente TEXT NOT NULL,
                contacto TEXT,
                equipo TEXT,
                marca_modelo TEXT,
                problema TEXT,
                fecha_ingreso TEXT,
                estado TEXT DEFAULT 'Pendiente',
                costo_final REAL DEFAULT 0.0,
                notas TEXT
            )
        """)

        # --- Índices para optimizar búsquedas ---
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_ventas_fecha ON ventas (fecha)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_taller_cliente ON taller_servicios (cliente)")
        conn.commit()