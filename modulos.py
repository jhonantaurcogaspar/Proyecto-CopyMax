import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
import sqlite3
import os
import sys
import csv
from datetime import datetime
from textwrap import wrap
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from database import DB_NAME
import win32api

def resource_path(relative_path):
    """ Obtiene la ruta absoluta al recurso, funciona para desarrollo y para PyInstaller """
    try:
        # PyInstaller crea una carpeta temporal y almacena la ruta en _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)

# --- CONSTANTES Y CLASE AUXILIAR PARA GENERAR BOLETA PDF ---
ANCHO_TICKET = 80 * mm
FONT_BOLD = "Helvetica-Bold"
FONT_NORMAL = "Helvetica"
FONT_OBLIQUE = "Helvetica-Oblique"
NOMBRE_PRODUCTO_WRAP = 28  # Caracteres para el nombre del producto antes de saltar línea

class BoletaPDF:
    """
    Clase dedicada a la generación de la boleta de venta en formato PDF.
    Encapsula toda la lógica de dibujo y cálculo de dimensiones de reportlab.
    """
    def __init__(self, carrito, total_actual, descuento):
        self.carrito = carrito
        self.total_actual = total_actual
        self.descuento = descuento
        self.nombre_pdf = "boleta_copymax.pdf"
        
        # Constantes de layout
        self.centro = ANCHO_TICKET / 2
        self.margen_izq = 5 * mm
        self.margen_der = ANCHO_TICKET - self.margen_izq
        
        # Cálculo de altura y posición inicial
        self.altura_pagina = self._calcular_altura_dinamica()
        self.y = self.altura_pagina - 10 * mm
        
        self.canvas = canvas.Canvas(self.nombre_pdf, pagesize=(ANCHO_TICKET, self.altura_pagina))

    def _calcular_altura_dinamica(self):
        """Calcula la altura necesaria para el ticket basado en el contenido."""
        altura_base = 100 * mm
        altura_por_item = 6 * mm
        altura_por_linea_extra = 5 * mm
        altura_descuento = 8 * mm

        extra_lines = sum(len(wrap(item['display_name'], NOMBRE_PRODUCTO_WRAP)) - 1 
                          for item in self.carrito if len(wrap(item['display_name'], NOMBRE_PRODUCTO_WRAP)) > 1)
        
        largo_dinamico = altura_base + (len(self.carrito) * altura_por_item) + (extra_lines * altura_por_linea_extra)
        if self.descuento > 0:
            largo_dinamico += altura_descuento
        return largo_dinamico

    def _move_y(self, amount):
        """Mueve el cursor 'y' hacia arriba en la página."""
        self.y -= amount

    def _draw_header(self):
        """Dibuja el encabezado del ticket (logo, título, fecha)."""
        ruta_logo = resource_path("logo.png")
        if os.path.exists(ruta_logo):
            ancho_logo = 35 * mm
            self.canvas.drawImage(ruta_logo, self.centro - (ancho_logo / 2), self.y - 25 * mm, width=ancho_logo, preserveAspectRatio=True, mask='auto')
            self._move_y(30 * mm)
            
        self.canvas.setFont(FONT_BOLD, 12); self.canvas.drawCentredString(self.centro, self.y, "COPYMAX MALA"); self._move_y(5 * mm)
        self.canvas.setFont(FONT_NORMAL, 7); self.canvas.drawCentredString(self.centro, self.y, "Servicios Digitales e Impresiones"); self._move_y(10 * mm)
        self.canvas.setFont(FONT_BOLD, 10); self.canvas.drawCentredString(self.centro, self.y, "BOLETA DE VENTA"); self._move_y(5 * mm)
        self.canvas.line(self.margen_izq, self.y, self.margen_der, self.y); self._move_y(6 * mm)
        self.canvas.setFont(FONT_NORMAL, 8); self.canvas.drawString(self.margen_izq, self.y, f"Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M')}"); self._move_y(8 * mm)

    def _draw_items_table(self):
        """Dibuja la tabla con los productos, cantidades y precios."""
        self.canvas.setFont(FONT_BOLD, 8)
        self.canvas.drawString(self.margen_izq, self.y, "Cant."); self.canvas.drawString(15 * mm, self.y, "Producto"); self.canvas.drawRightString(60 * mm, self.y, "P.U."); self.canvas.drawRightString(self.margen_der, self.y, "Total")
        self._move_y(4 * mm); self.canvas.line(self.margen_izq, self.y, self.margen_der, self.y); self._move_y(6 * mm)
        
        self.canvas.setFont(FONT_NORMAL, 8)
        for item in self.carrito:
            product_lines = wrap(item['display_name'], NOMBRE_PRODUCTO_WRAP)
            subtotal = item['price'] * item['quantity']
            self.canvas.drawString(self.margen_izq, self.y, str(item['quantity'])); self.canvas.drawString(15 * mm, self.y, product_lines[0])
            self.canvas.drawRightString(60 * mm, self.y, f"{item['price']:.2f}"); self.canvas.drawRightString(self.margen_der, self.y, f"{subtotal:.2f}")
            self._move_y(5 * mm)
            for line in product_lines[1:]:
                self.canvas.drawString(15 * mm, self.y, line); self._move_y(5 * mm)

    def _draw_totals_and_footer(self):
        """Dibuja los totales, descuentos y el pie de página."""
        self._move_y(2 * mm); self.canvas.line(self.margen_izq, self.y, self.margen_der, self.y); self._move_y(4 * mm)
        subtotal_final = sum(item['price'] * item['quantity'] for item in self.carrito)
        if self.descuento > 0:
            self.canvas.setFont(FONT_NORMAL, 9); self.canvas.drawString(30 * mm, self.y, "Subtotal:"); self.canvas.drawRightString(self.margen_der, self.y, f"S/. {subtotal_final:.2f}"); self._move_y(5 * mm)
            self.canvas.setFont(FONT_BOLD, 9); self.canvas.drawString(30 * mm, self.y, "Descuento:"); self.canvas.drawRightString(self.margen_der, self.y, f"- S/. {self.descuento:.2f}"); self._move_y(5 * mm)
        self.canvas.setFont(FONT_BOLD, 11); self.canvas.drawRightString(self.margen_der, self.y, f"TOTAL: S/. {self.total_actual:.2f}")
        self.canvas.setFont(FONT_OBLIQUE, 7); self.canvas.drawCentredString(self.centro, self.y - 10 * mm, "¡Gracias por su preferencia!")

    def generate_and_print(self):
        """Genera el PDF, lo guarda e intenta imprimirlo."""
        self._draw_header()
        self._draw_items_table()
        self._draw_totals_and_footer()
        self.canvas.save()
        try:
            win32api.ShellExecute(0, "print", self.nombre_pdf, None, ".", 0)
        except Exception as e:
            print(f"No se pudo usar win32api para imprimir ({e}), intentando abrir el archivo.")
            os.startfile(self.nombre_pdf)

class ReporteCierrePDF:
    """
    Clase dedicada a la generación del reporte de cierre de caja en PDF.
    """
    def __init__(self, ventas_hoy, total_ingresos, total_costos, total_ganancia):
        self.ventas_hoy = ventas_hoy
        self.total_ingresos = total_ingresos
        self.total_costos = total_costos
        self.total_ganancia = total_ganancia
        self.nombre_pdf = "reporte_cierre_caja.pdf"

        # Constantes de layout
        self.centro = ANCHO_TICKET / 2
        self.margen_izq = 5 * mm
        self.margen_der = ANCHO_TICKET - self.margen_izq
        
        # Cálculo de altura y posición inicial
        self.altura_pagina = self._calcular_altura_dinamica()
        self.y = self.altura_pagina - 10 * mm
        
        self.canvas = canvas.Canvas(self.nombre_pdf, pagesize=(ANCHO_TICKET, self.altura_pagina))

    def _calcular_altura_dinamica(self):
        """Calcula la altura necesaria para el reporte."""
        altura_base = 115 * mm
        altura_por_venta = 6 * mm
        return altura_base + (len(self.ventas_hoy) * altura_por_venta)

    def _move_y(self, amount):
        """Mueve el cursor 'y' hacia arriba en la página."""
        self.y -= amount

    def _draw_header(self):
        """Dibuja el encabezado del reporte."""
        ruta_logo = resource_path("logo.png")
        if os.path.exists(ruta_logo):
            ancho_logo = 35 * mm
            self.canvas.drawImage(ruta_logo, self.centro - (ancho_logo / 2), self.y - 25 * mm, width=ancho_logo, preserveAspectRatio=True, mask='auto')
            self._move_y(30 * mm)

        self.canvas.setFont(FONT_BOLD, 12); self.canvas.drawCentredString(self.centro, self.y, "COPYMAX MALA"); self._move_y(5 * mm)
        self.canvas.setFont(FONT_NORMAL, 7); self.canvas.drawCentredString(self.centro, self.y, "Servicios Digitales e Impresiones"); self._move_y(10 * mm)
        self.canvas.setFont(FONT_BOLD, 10); self.canvas.drawCentredString(self.centro, self.y, "REPORTE DE CIERRE DE CAJA"); self._move_y(5 * mm)
        self.canvas.line(self.margen_izq, self.y, self.margen_der, self.y); self._move_y(6 * mm)
        self.canvas.setFont(FONT_NORMAL, 8); self.canvas.drawString(self.margen_izq, self.y, f"Fecha del Reporte: {datetime.now().strftime('%d/%m/%Y %H:%M')}"); self._move_y(8 * mm)

    def _draw_sales_list(self):
        """Dibuja la lista de ventas del día."""
        self.canvas.setFont(FONT_BOLD, 8); self.canvas.drawString(self.margen_izq, self.y, "Hora"); self.canvas.drawRightString(self.margen_der, self.y, "Monto S/."); self._move_y(4 * mm)
        self.canvas.line(self.margen_izq, self.y, self.margen_der, self.y); self._move_y(6 * mm)
        self.canvas.setFont(FONT_NORMAL, 8)
        for _, total, fecha in reversed(self.ventas_hoy):
            hora = datetime.strptime(fecha, '%Y-%m-%d %H:%M:%S').strftime('%H:%M:%S')
            self.canvas.drawString(self.margen_izq, self.y, hora); self.canvas.drawRightString(self.margen_der, self.y, f"{total:.2f}"); self._move_y(6 * mm)

    def _draw_summary_and_footer(self):
        """Dibuja el resumen de ganancias y el pie de página."""
        self._move_y(4 * mm); self.canvas.line(self.margen_izq, self.y, self.margen_der, self.y); self._move_y(8 * mm)
        margen_texto_resumen = 30 * mm
        self.canvas.setFont(FONT_NORMAL, 9); self.canvas.drawString(margen_texto_resumen, self.y, "Total Ingresos:"); self.canvas.drawRightString(self.margen_der, self.y, f"S/. {self.total_ingresos:.2f}"); self._move_y(5 * mm)
        self.canvas.drawString(margen_texto_resumen, self.y, "Total Costos:"); self.canvas.drawRightString(self.margen_der, self.y, f"S/. {self.total_costos:.2f}"); self._move_y(5 * mm)
        self.canvas.line(margen_texto_resumen, self.y, self.margen_der, self.y); self._move_y(2 * mm)
        self.canvas.setFont(FONT_BOLD, 11); self.canvas.drawString(margen_texto_resumen, self.y, "GANANCIA NETA:"); self.canvas.drawRightString(self.margen_der, self.y, f"S/. {self.total_ganancia:.2f}"); self._move_y(10 * mm)
        self.canvas.setFont(FONT_OBLIQUE, 7); self.canvas.drawCentredString(self.centro, self.y - 5 * mm, "Este es un reporte de caja, no un comprobante fiscal.")

    def generate_and_open(self):
        """Genera el PDF, lo guarda e intenta abrirlo."""
        self._draw_header()
        self._draw_sales_list()
        self._draw_summary_and_footer()
        self.canvas.save()
        try:
            win32api.ShellExecute(0, "open", self.nombre_pdf, None, ".", 0)
        except Exception as e:
            print(f"No se pudo usar win32api para abrir ({e}), intentando con os.startfile.")
            os.startfile(self.nombre_pdf)

class ProformaPDF:
    """
    Clase dedicada a la generación de la proforma/cotización en PDF.
    """
    def __init__(self, items, total, cliente_nombre):
        self.items = items
        self.total = total
        self.cliente_nombre = cliente_nombre
        self.nombre_pdf = "proforma_copymax.pdf"

        # Constantes de layout
        self.centro = ANCHO_TICKET / 2
        self.margen_izq = 5 * mm
        self.margen_der = ANCHO_TICKET - self.margen_izq
        
        # Cálculo de altura y posición inicial
        self.altura_pagina = self._calcular_altura_dinamica()
        self.y = self.altura_pagina - 10 * mm
        
        self.canvas = canvas.Canvas(self.nombre_pdf, pagesize=(ANCHO_TICKET, self.altura_pagina))

    def _calcular_altura_dinamica(self):
        """Calcula la altura necesaria para la proforma."""
        altura_base = 100 * mm
        altura_por_item = 8 * mm
        altura_cliente = 8 * mm
        largo = altura_base + (len(self.items) * altura_por_item)
        if self.cliente_nombre:
            largo += altura_cliente
        return largo

    def _move_y(self, amount):
        """Mueve el cursor 'y' hacia arriba en la página."""
        self.y -= amount

    def _draw_header(self):
        """Dibuja el encabezado de la proforma."""
        ruta_logo = resource_path("logo.png")
        if os.path.exists(ruta_logo):
            ancho_logo = 35 * mm
            self.canvas.drawImage(ruta_logo, self.centro - (ancho_logo / 2), self.y - 25 * mm, width=ancho_logo, preserveAspectRatio=True, mask='auto')
            self._move_y(30 * mm)
        self.canvas.setFont(FONT_BOLD, 12); self.canvas.drawCentredString(self.centro, self.y, "COPYMAX MALA"); self._move_y(5 * mm)
        self.canvas.setFont(FONT_NORMAL, 7); self.canvas.drawCentredString(self.centro, self.y, "Servicios Digitales e Impresiones"); self._move_y(10 * mm)
        self.canvas.setFont(FONT_BOLD, 10); self.canvas.drawCentredString(self.centro, self.y, "PROFORMA / COTIZACIÓN"); self._move_y(5 * mm)
        self.canvas.line(self.margen_izq, self.y, self.margen_der, self.y); self._move_y(6 * mm)
        self.canvas.setFont(FONT_NORMAL, 8); self.canvas.drawString(self.margen_izq, self.y, f"Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M')}"); self._move_y(6 * mm)
        if self.cliente_nombre:
            self.canvas.setFont(FONT_BOLD, 8); self.canvas.drawString(self.margen_izq, self.y, "Cliente:"); self.canvas.setFont(FONT_NORMAL, 8); self.canvas.drawString(20 * mm, self.y, self.cliente_nombre); self._move_y(6 * mm)
        self._move_y(2 * mm)

    def _draw_items_table(self):
        """Dibuja la tabla de items cotizados."""
        self.canvas.setFont(FONT_BOLD, 8); self.canvas.drawString(self.margen_izq, self.y, "Producto"); self.canvas.drawRightString(self.margen_der, self.y, "Total S/."); self._move_y(4 * mm); self.canvas.line(self.margen_izq, self.y, self.margen_der, self.y); self._move_y(6 * mm)
        self.canvas.setFont(FONT_NORMAL, 8)
        for n, p in self.items: self.canvas.drawString(self.margen_izq, self.y, n[:25]); self.canvas.drawRightString(self.margen_der, self.y, f"{p:.2f}"); self._move_y(6 * mm)

    def _draw_footer(self):
        """Dibuja el total y el pie de página."""
        self._move_y(4 * mm); self.canvas.line(self.margen_izq, self.y, self.margen_der, self.y); self._move_y(8 * mm); self.canvas.setFont(FONT_BOLD, 11); self.canvas.drawRightString(self.margen_der, self.y, f"TOTAL: S/. {self.total:.2f}"); self.canvas.setFont(FONT_OBLIQUE, 7); self.canvas.drawCentredString(self.centro, self.y-10*mm, "Precios válidos por 7 días. No es un comprobante de pago.")

    def generate_and_print(self):
        """Genera el PDF, lo guarda e intenta imprimirlo."""
        self._draw_header(); self._draw_items_table(); self._draw_footer(); self.canvas.save()
        try: win32api.ShellExecute(0, "print", self.nombre_pdf, None, ".", 0)
        except Exception as e: print(f"No se pudo usar win32api para imprimir ({e}), intentando con os.startfile."); os.startfile(self.nombre_pdf)

class ModuloVentas(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#F3F4F6")
        self.carrito = []
        self.total_actual = 0.0
        self.descuento = 0.0
        self.total_dia_acumulado = 0.0
        self.fecha_actual = None
        self.db_path = DB_NAME
        self.crear_ui()
        self.cargar_acumulado_inicial()
        self._iniciar_verificador_diario()

    def crear_ui(self):
        # --- PANEL IZQUIERDO: SELECCIÓN DE PRODUCTOS ---
        panel_izq = tk.Frame(self, bg="white", padx=15, pady=15, highlightthickness=1, highlightbackground="#E5E7EB")
        panel_izq.pack(side="left", fill="y", padx=10, pady=10)

        # NUEVO: Campo para código de barras
        tk.Label(panel_izq, text="📊 ESCANEAR O BUSCAR CÓDIGO", font=("Inter", 9, "bold"), bg="white", fg="#16A34A").pack(anchor="w")
        frame_codigo = tk.Frame(panel_izq, bg="white")
        frame_codigo.pack(fill="x")
        self.ent_codigo_barras = tk.Entry(frame_codigo, font=("Inter", 14, "bold"), width=18)
        self.ent_codigo_barras.pack(side="left", pady=5, ipady=5, fill="x", expand=True)
        self.ent_codigo_barras.bind("<Return>", self.buscar_por_codigo)
        tk.Button(frame_codigo, text="🔍", command=self.buscar_por_codigo, relief="flat", bg="#D1D5DB").pack(side="left", pady=5, padx=(5,0), ipady=5, fill="y")
        self.ent_codigo_barras.focus_set() # Poner el foco aquí al iniciar

        tk.Label(panel_izq, text="🔍 O BUSCAR POR NOMBRE", font=("Inter", 9, "bold"), bg="white", fg="#4F46E5").pack(anchor="w", pady=(10,0))
        self.ent_buscar = tk.Entry(panel_izq, font=("Inter", 12), width=22)
        self.ent_buscar.pack(pady=5, ipady=3)
        self.ent_buscar.bind("<KeyRelease>", self.filtrar_inventario)

        self.lista_busqueda = tk.Listbox(panel_izq, font=("Inter", 10), height=10, bd=0, highlightthickness=1)
        self.lista_busqueda.pack(fill="x", pady=5)
        self.lista_busqueda.bind("<<ListboxSelect>>", self.abrir_plataforma_precios)

        tk.Label(panel_izq, text="⚡ ACCESOS RÁPIDOS", font=("Inter", 9, "bold"), bg="white", fg="#4F46E5").pack(anchor="w", pady=(10, 5))
        servicios = [("Copia B/N", 0.20), ("Copia Color", 1.00), ("Impresión B/N", 0.50), ("Impresión Color", 1.50)]
        for n, p in servicios:
            tk.Button(panel_izq, text=f"{n} - S/. {p:.2f}", command=lambda x=n, y=p: self.agregar_servicio_rapido(x, y),
                      bg="#F9FAFB", relief="groove", font=("Inter", 9)).pack(fill="x", pady=2)

        # --- PANEL CENTRAL: LISTA DE VENTA Y TOTAL ---
        panel_center = tk.Frame(self, bg="#F3F4F6")
        panel_center.pack(side="left", expand=True, fill="both", padx=10, pady=10)

        tk.Label(panel_center, text="🛒 PRODUCTOS EN ESTA VENTA", font=("Inter", 10, "bold"), bg="#F3F4F6").pack(anchor="w")
        self.tabla = ttk.Treeview(panel_center, columns=("Cant", "Desc", "P.Unit", "Total"), show="headings")
        self.tabla.heading("Cant", text="CANT."); self.tabla.column("Cant", width=50, anchor="center")
        self.tabla.heading("Desc", text="DESCRIPCIÓN DEL ARTÍCULO")
        self.tabla.heading("P.Unit", text="P.UNIT S/."); self.tabla.column("P.Unit", width=100, anchor="e")
        self.tabla.heading("Total", text="SUBTOTAL S/."); self.tabla.column("Total", width=100, anchor="e")
        self.tabla.pack(fill="both", expand=True, pady=5)
        self.tabla.tag_configure('bajo_stock', background='#FEF3C7', foreground='#92400E') # Advertencia de stock bajo
        self.tabla.bind("<Double-1>", self.editar_cantidad_carrito)
        tk.Label(panel_center, text="Doble clic en un producto para editar la cantidad", font=("Inter", 8, "italic"), bg="#F3F4F6").pack(anchor="e")

        frame_totales = tk.Frame(panel_center, bg="#F3F4F6")
        frame_totales.pack(fill="x", pady=10)
        
        # --- Botones de acción del carrito ---
        frame_botones_carrito = tk.Frame(frame_totales, bg="#F3F4F6")
        frame_botones_carrito.pack(side="left", anchor="s")
        tk.Button(frame_botones_carrito, text="🗑️ QUITAR", bg="#FCA5A5", fg="#991B1B", font=("Inter", 9, "bold"), relief="flat", padx=15, command=self.quitar_del_carrito).pack(side="left")
        tk.Button(frame_botones_carrito, text="💸 DESCUENTO", bg="#FBBF24", fg="#92400E", font=("Inter", 9, "bold"), relief="flat", padx=15, command=self.aplicar_descuento).pack(side="left", padx=5)

        # --- Montos totales ---
        frame_montos = tk.Frame(frame_totales, bg="#F3F4F6")
        frame_montos.pack(side="right")
        self.lbl_descuento = tk.Label(frame_montos, text="", font=("Inter", 10, "bold"), bg="#F3F4F6", fg="#D97706")
        self.lbl_descuento.pack(anchor="e")
        self.lbl_total = tk.Label(frame_montos, text="TOTAL A COBRAR: S/. 0.00", font=("Inter", 20, "bold"), bg="#F3F4F6", fg="#111827")
        self.lbl_total.pack(anchor="e")

        tk.Button(panel_center, text="️ FINALIZAR VENTA E IMPRIMIR BOLETA", bg="#10B981", fg="white", 
                  font=("Inter(Bold)", 14, "bold"), relief="flat", pady=15, command=self.finalizar_venta).pack(fill="x")

        # --- PANEL DERECHO: RESUMEN DEL DÍA ---
        panel_der = tk.Frame(self, bg="#EEF2FF", padx=15, pady=15, width=220)
        panel_der.pack(side="right", fill="y", padx=10, pady=10)
        panel_der.pack_propagate(False)

        frame_historial = tk.Frame(panel_der, bg="#EEF2FF")
        frame_historial.pack(fill="x", pady=(0, 5))
        tk.Label(frame_historial, text="Ver historial (AAAA-MM-DD):", font=("Inter", 8), bg="#EEF2FF").pack(anchor="w")
        self.e_fecha_historial = tk.Entry(frame_historial, font=("Inter", 10), width=12)
        self.e_fecha_historial.pack(side="left", fill="x", expand=True)
        tk.Button(frame_historial, text="🔍", command=self.cargar_historial_fecha, relief="flat", bg="#C7D2FE").pack(side="left", padx=5)

        self.lbl_caja_titulo = tk.Label(panel_der, text="📊 CAJA HOY", font=("Inter", 10, "bold"), bg="#EEF2FF", fg="#3730A3")
        self.lbl_caja_titulo.pack()
        self.lbl_acumulado = tk.Label(panel_der, text="S/. 0.00", font=("Inter", 22, "bold"), bg="#EEF2FF", fg="#059669")
        self.lbl_acumulado.pack(pady=5)
        self.lista_historial = tk.Listbox(panel_der, font=("Inter", 9), bg="white", bd=0)
        self.lista_historial.pack(fill="both", expand=True, pady=5)

        # --- Botones de reporte ---
        frame_reportes = tk.Frame(panel_der, bg="#EEF2FF")
        frame_reportes.pack(fill="x", side="bottom", pady=(5,0))
        tk.Button(frame_reportes, text="📄 REPORTE PDF", bg="#4F46E5", fg="white", font=("Inter", 9, "bold"), pady=8, relief="flat", command=self.generar_reporte_cierre).pack(fill="x")
        tk.Button(frame_reportes, text="📤 EXPORTAR CSV", bg="#059669", fg="white", font=("Inter", 9, "bold"), pady=8, relief="flat", command=self.exportar_historial_csv).pack(fill="x", pady=(5,0))


    def buscar_por_codigo(self, event=None):
        """Busca un producto por su código de barras y lo agrega al carrito."""
        codigo = self.ent_codigo_barras.get().strip()
        if not codigo:
            return

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        # Busca el producto por código de barras
        producto = cursor.execute("SELECT nombre, precio FROM productos WHERE codigo = ?", (codigo,)).fetchone()
        conn.close()

        if producto:
            nombre, precio = producto
            # Agrega una unidad del producto al carrito (asume venta por unidad)
            self.agregar_al_carrito(display_name=f"{nombre} (Und)", precio=precio, db_name=nombre, quantity=1)
        else:
            messagebox.showwarning("Producto no encontrado", f"No se encontró ningún producto con el código '{codigo}'.", parent=self)

        # Limpia el campo y lo deja listo para el siguiente escaneo
        self.ent_codigo_barras.delete(0, tk.END)
        self.ent_codigo_barras.focus_set()

    def filtrar_inventario(self, event):
        query = self.ent_buscar.get()
        self.lista_busqueda.delete(0, tk.END)
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT nombre, precio, precio_caja FROM productos WHERE nombre LIKE ?", (f'%{query}%',))
        for row in cursor.fetchall(): 
            self.lista_busqueda.insert(tk.END, f"{row[0]} | U: S/. {row[1]} | C: S/. {row[2]}")
        conn.close()

    def abrir_plataforma_precios(self, event):
        seleccion = self.lista_busqueda.curselection()
        if seleccion:
            data = self.lista_busqueda.get(seleccion[0]).split(" | ")
            nombre = data[0]
            p_u = float(data[1].replace("U: S/. ", ""))
            p_c = float(data[2].replace("C: S/. ", ""))

            win = tk.Toplevel()
            win.title("Agregar Producto")
            win.geometry("350x220")
            win.configure(padx=20, pady=20)
            win.transient(self)
            win.grab_set()

            tk.Label(win, text=f"Producto: {nombre}", font=("Inter", 10, "bold")).pack(pady=5)

            frame_qty = tk.Frame(win); frame_qty.pack(pady=10)
            tk.Label(frame_qty, text="Cantidad:", font=("Inter", 10)).pack(side="left", padx=5)
            e_qty = tk.Entry(frame_qty, font=("Inter", 12), width=5, justify="center"); e_qty.pack(side="left")
            e_qty.insert(0, "1")

            tk.Label(win, text="¿Cómo se entrega este producto?", font=("Inter", 9)).pack(pady=5)
            
            def agregar_y_cerrar(display_name, precio, db_name):
                try:
                    cantidad = int(e_qty.get())
                    if cantidad > 0:
                        self.agregar_al_carrito(display_name=display_name, precio=precio, db_name=db_name, quantity=cantidad)
                        win.destroy()
                    else:
                        messagebox.showwarning("Cantidad Inválida", "La cantidad debe ser mayor a cero.", parent=win)
                except ValueError:
                    messagebox.showerror("Error de Entrada", "Por favor, ingrese un número válido para la cantidad.", parent=win)

            tk.Button(win, text=f"POR UNIDAD (S/. {p_u:.2f})", bg="#6366F1", fg="white", font=("Inter", 9, "bold"),
                      command=lambda: agregar_y_cerrar(f"{nombre} (Und)", p_u, nombre)).pack(fill="x", pady=3, ipady=4)
            tk.Button(win, text=f"POR CAJA (S/. {p_c:.2f})", bg="#10B981", fg="white", font=("Inter", 9, "bold"),
                      command=lambda: agregar_y_cerrar(f"{nombre} (Caja)", p_c, nombre)).pack(fill="x", pady=3, ipady=4)

    def agregar_al_carrito(self, display_name, precio, db_name=None, quantity=1):
        stock_disponible = float('inf')

        # --- Verificación de Stock (solo si es un producto del inventario) ---
        if db_name:
            conn = sqlite3.connect(self.db_path)
            stock_tuple = conn.execute("SELECT stock FROM productos WHERE nombre = ?", (db_name,)).fetchone()
            conn.close()
    
            if stock_tuple is None:
                messagebox.showerror("Error de Producto", f"No se pudo encontrar el producto '{db_name}' en la base de datos.", parent=self)
                return
            
            stock_disponible = stock_tuple[0]
            qty_in_cart_for_this_stock = sum(item['quantity'] for item in self.carrito if item.get('db_name') == db_name)
            
            if stock_disponible < qty_in_cart_for_this_stock + quantity:
                messagebox.showerror("Stock Insuficiente", 
                                     f"No hay suficiente stock para '{db_name}'.\n\n"
                                     f"Stock disponible: {stock_disponible}\n"
                                     f"Cantidad ya en carrito: {qty_in_cart_for_this_stock}\n"
                                     f"Intentando agregar: {quantity}",
                                     parent=self)
                return

        # --- Lógica para agregar o actualizar el carrito (agrupa por display_name) ---
        item_existente = next((item for item in self.carrito if item['display_name'] == display_name), None)

        if item_existente:
            item_existente['quantity'] += quantity
        else:
            item = {'display_name': display_name, 'price': precio, 'db_name': db_name, 'quantity': quantity}
            self.carrito.append(item)
        
        self._actualizar_tabla_carrito()
        self.actualizar_total_venta()

        # --- Advertencia de bajo stock (solo si es un producto del inventario) ---
        if db_name:
            qty_in_cart_antes = sum(item['quantity'] for item in self.carrito if item.get('db_name') == db_name) - quantity
            stock_restante_antes = stock_disponible - qty_in_cart_antes

            qty_in_cart_ahora = sum(item['quantity'] for item in self.carrito if item.get('db_name') == db_name)
            stock_restante_ahora = stock_disponible - qty_in_cart_ahora
            
            if stock_restante_antes > 5 and stock_restante_ahora <= 5:
                 messagebox.showwarning("Bajo Stock", f"¡Atención! El stock de '{db_name}' ha bajado a {stock_restante_ahora} unidades.", parent=self)
            elif stock_restante_ahora == 0 and stock_restante_antes > 0:
                 messagebox.showwarning("Stock Agotado", f"¡Atención! Con esta venta se agota el stock de '{db_name}'.", parent=self)

    def quitar_del_carrito(self):
        sel = self.tabla.selection()
        if sel:
            display_name_a_quitar = self.tabla.item(sel[0], 'values')[1]
            item_a_quitar = next((item for item in self.carrito if item['display_name'] == display_name_a_quitar), None)
            if item_a_quitar:
                self.carrito.remove(item_a_quitar)
                self._actualizar_tabla_carrito()
                self.actualizar_total_venta()

    def actualizar_total_venta(self):
        subtotal = sum(item['price'] * item['quantity'] for item in self.carrito)
        self.total_actual = subtotal - self.descuento
        
        if self.descuento > 0:
            self.lbl_descuento.config(text=f"DESCUENTO: S/. {self.descuento:.2f}")
        else:
            self.lbl_descuento.config(text="")
            
        self.lbl_total.config(text=f"TOTAL A COBRAR: S/. {self.total_actual:.2f}")

    def finalizar_venta(self):
        if not self.carrito: return
        ahora = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO ventas (fecha, total) VALUES (?,?)", (ahora, self.total_actual))
        venta_id = cursor.lastrowid

        # Guardar detalles de la venta para cálculo de ganancias
        for item in self.carrito:
            costo_unitario = 0.0
            if item.get('db_name'):
                # Es un producto del inventario, buscar su costo
                costo_tuple = cursor.execute("SELECT costo FROM productos WHERE nombre = ?", (item['db_name'],)).fetchone()
                if costo_tuple:
                    costo_unitario = costo_tuple[0]
            cursor.execute("INSERT INTO ventas_detalle (venta_id, producto_nombre, cantidad, precio_unitario, costo_unitario) VALUES (?, ?, ?, ?, ?)",
                           (venta_id, item['display_name'], item['quantity'], item['price'], costo_unitario))

        conn.commit(); conn.close()
        
        self._descontar_stock()
        
        self.total_dia_acumulado += self.total_actual
        
        # Solo actualizar la vista si se está viendo el día actual
        if self.e_fecha_historial.get() == self.fecha_actual:
            self.lbl_acumulado.config(text=f"S/. {self.total_dia_acumulado:.2f}")
            self.lista_historial.insert(0, f"S/. {self.total_actual:.2f} - {ahora[-8:]}")

        self.imprimir_boleta_completa()
        self.limpiar_venta()

    def agregar_servicio_rapido(self, nombre_servicio, precio_unitario):
        cantidad = simpledialog.askinteger("Cantidad", f"Ingrese la cantidad para '{nombre_servicio}':", parent=self, minvalue=1)
        if cantidad:
            self.agregar_al_carrito(display_name=nombre_servicio, precio=precio_unitario, quantity=cantidad)

    def aplicar_descuento(self):
        subtotal = sum(item['price'] * item['quantity'] for item in self.carrito)
        if subtotal <= 0:
            messagebox.showwarning("Carrito Vacío", "No hay productos en la venta para aplicar un descuento.")
            return

        nuevo_descuento = simpledialog.askfloat(
            "Aplicar Descuento", "Ingrese el monto del descuento (S/.):",
            parent=self, initialvalue=self.descuento, minvalue=0.0
        )
        
        if nuevo_descuento is not None:
            if nuevo_descuento > subtotal:
                messagebox.showwarning("Descuento Inválido", "El descuento no puede ser mayor que el subtotal.", parent=self)
                return
            self.descuento = nuevo_descuento
            self.actualizar_total_venta()

    def editar_cantidad_carrito(self, event):
        if not self.tabla.selection():
            return
        
        selected_item_id = self.tabla.selection()[0]
        display_name_a_editar = self.tabla.item(selected_item_id, 'values')[1]
        item_data = next((item for item in self.carrito if item['display_name'] == display_name_a_editar), None)
        if not item_data: return
        
        nueva_cantidad = simpledialog.askinteger(
            "Editar Cantidad",
            f"Ingrese la nueva cantidad para:\n{item_data['display_name']}",
            parent=self,
            initialvalue=item_data['quantity'],
            minvalue=0
        )
        
        if nueva_cantidad is not None:
            db_name = item_data.get('db_name')
            if db_name:
                conn = sqlite3.connect(self.db_path)
                stock_disponible = conn.execute("SELECT stock FROM productos WHERE nombre = ?", (db_name,)).fetchone()[0]
                conn.close()

                qty_in_cart_others = sum(item['quantity'] for item in self.carrito if item.get('db_name') == db_name and item['display_name'] != item_data['display_name'])
                
                if stock_disponible < qty_in_cart_others + nueva_cantidad:
                    messagebox.showerror("Stock Insuficiente", 
                                         f"No hay suficiente stock para '{db_name}'.\n\n"
                                         f"Stock disponible: {stock_disponible}\n"
                                         f"Cantidad en carrito (otros items): {qty_in_cart_others}\n"
                                         f"Nueva cantidad solicitada: {nueva_cantidad}",
                                         parent=self)
                    return

            if nueva_cantidad == 0:
                if messagebox.askyesno("Confirmar", "¿Desea quitar este producto de la venta?"):
                    self.carrito.remove(item_data)
            else:
                item_data['quantity'] = nueva_cantidad
            
            self._actualizar_tabla_carrito()
            self.actualizar_total_venta()

    def _descontar_stock(self):
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            for item in self.carrito:
                if item.get('db_name'):
                    cursor.execute("UPDATE productos SET stock = stock - ? WHERE nombre = ?", (item['quantity'], item['db_name']))
            conn.commit()
            conn.close()
        except Exception as e:
            messagebox.showerror("Error de Stock", f"No se pudo actualizar el stock: {e}")

    def imprimir_boleta_completa(self):
        """
        Crea una instancia de BoletaPDF, le pasa los datos de la venta actual
        y le ordena generar e imprimir el documento.
        """
        try:
            boleta = BoletaPDF(self.carrito, self.total_actual, self.descuento)
            boleta.generate_and_print()
        except Exception as e:
            messagebox.showerror("Error al Imprimir", f"No se pudo generar o imprimir la boleta.\n\nError: {e}", parent=self)

    def cargar_acumulado_inicial(self):
        self.fecha_actual = datetime.now().strftime('%Y-%m-%d')
        self.e_fecha_historial.delete(0, tk.END)
        self.e_fecha_historial.insert(0, self.fecha_actual)
        self.cargar_historial_fecha(es_inicial=True)

    def cargar_historial_fecha(self, es_inicial=False):
        fecha_str = self.e_fecha_historial.get()
        try:
            fecha_obj = datetime.strptime(fecha_str, '%Y-%m-%d')
            
            conn = sqlite3.connect(self.db_path)
            res = conn.execute("SELECT total, fecha FROM ventas WHERE fecha LIKE ?", (f'{fecha_str}%',)).fetchall()
            conn.close()
            
            self.lista_historial.delete(0, tk.END)
            suma = sum(m[0] for m in res)
            
            for monto, fecha in res:
                self.lista_historial.insert(0, f"S/. {monto:.2f} - {fecha[-8:]}")
            
            if fecha_str == self.fecha_actual:
                self.lbl_caja_titulo.config(text="📊 CAJA HOY")
                if es_inicial:
                    self.total_dia_acumulado = suma
            else:
                self.lbl_caja_titulo.config(text=f"📊 CAJA {fecha_obj.strftime('%d/%m/%Y')}")

            self.lbl_acumulado.config(text=f"S/. {suma:.2f}")

        except ValueError:
            messagebox.showerror("Formato de Fecha Inválido", "Use el formato AAAA-MM-DD.", parent=self)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo cargar el historial: {e}", parent=self)

    def generar_reporte_cierre(self):
        hoy = self.fecha_actual if self.fecha_actual else datetime.now().strftime('%Y-%m-%d')
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        # Obtener ventas del día
        ventas_hoy = cursor.execute("SELECT id, total, fecha FROM ventas WHERE fecha LIKE ?", (f'{hoy}%',)).fetchall()
        if not ventas_hoy:
            conn.close()
            messagebox.showinfo("Reporte de Cierre", "No se han registrado ventas en la fecha seleccionada.", parent=self)
            return

        # Calcular costos y ganancias
        total_ingresos = sum(v[1] for v in ventas_hoy)
        total_costos = 0
        venta_ids = tuple(v[0] for v in ventas_hoy)
        placeholders = ','.join('?' for _ in venta_ids)
        query_detalles = f"SELECT cantidad, costo_unitario FROM ventas_detalle WHERE venta_id IN ({placeholders})"
        for cant, costo_u in cursor.execute(query_detalles, venta_ids):
            total_costos += cant * costo_u
        conn.close()
        total_ganancia = total_ingresos - total_costos
        try:
            reporte = ReporteCierrePDF(ventas_hoy, total_ingresos, total_costos, total_ganancia)
            reporte.generate_and_open()
        except Exception as e:
            messagebox.showerror("Error al Generar Reporte", f"No se pudo generar el PDF del reporte.\n\nError: {e}", parent=self)

    def exportar_historial_csv(self):
        """Exporta el historial detallado de ventas de un día a un archivo CSV."""
        fecha_str = self.e_fecha_historial.get()
        try:
            # Validar formato de fecha
            datetime.strptime(fecha_str, '%Y-%m-%d')
        except ValueError:
            messagebox.showerror("Formato de Fecha Inválido", "Use el formato AAAA-MM-DD para exportar.", parent=self)
            return

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        # Query para obtener todos los detalles de las ventas del día
        query = """
            SELECT
                v.id, v.fecha, vd.producto_nombre, vd.cantidad,
                vd.precio_unitario, (vd.cantidad * vd.precio_unitario) as subtotal
            FROM ventas v
            JOIN ventas_detalle vd ON v.id = vd.venta_id
            WHERE v.fecha LIKE ?
            ORDER BY v.id, vd.id
        """
        cursor.execute(query, (f'{fecha_str}%',))
        ventas_detalladas = cursor.fetchall()
        conn.close()

        if not ventas_detalladas:
            messagebox.showinfo("Sin Datos", f"No hay ventas registradas en la fecha {fecha_str} para exportar.", parent=self)
            return

        filepath = filedialog.asksaveasfilename(
            defaultextension=".csv", filetypes=[("Archivos CSV", "*.csv")],
            title=f"Exportar ventas de {fecha_str}", initialfile=f"Reporte_Ventas_{fecha_str}.csv"
        )
        if not filepath: return

        try:
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(["ID Venta", "Fecha y Hora", "Producto", "Cantidad", "Precio Unitario", "Subtotal"])
                writer.writerows(ventas_detalladas)
            messagebox.showinfo("Éxito", f"El historial de ventas ha sido exportado correctamente a:\n{filepath}", parent=self)
        except Exception as e:
            messagebox.showerror("Error al Exportar", f"No se pudo guardar el archivo CSV.\n\nError: {e}", parent=self)

    def _actualizar_tabla_carrito(self):
        self.tabla.delete(*self.tabla.get_children())

        # 1. Calcular el uso de stock total por producto en el carrito
        stock_usage = {}
        db_names_in_cart = set()
        for item in self.carrito:
            db_name = item.get('db_name')
            if db_name:
                stock_usage[db_name] = stock_usage.get(db_name, 0) + item['quantity']
                db_names_in_cart.add(db_name)

        # 2. Obtener el stock actual de la BD para todos los productos necesarios
        current_stock = {}
        if db_names_in_cart:
            conn = sqlite3.connect(self.db_path)
            placeholders = ','.join('?' for _ in db_names_in_cart)
            query = f"SELECT nombre, stock FROM productos WHERE nombre IN ({placeholders})"
            for name, stock in conn.execute(query, list(db_names_in_cart)):
                current_stock[name] = stock
            conn.close()

        # 3. Redibujar la tabla con las etiquetas correctas
        for item in self.carrito:
            tag = ''
            db_name = item.get('db_name')
            if db_name:
                stock_disponible = current_stock.get(db_name, 0)
                stock_restante = stock_disponible - stock_usage.get(db_name, 0)
                if stock_restante <= 5:
                    tag = 'bajo_stock'
            
            subtotal = item['price'] * item['quantity']
            self.tabla.insert("", "end", values=(item['quantity'], item['display_name'], f"{item['price']:.2f}", f"{subtotal:.2f}"), tags=(tag,))

    def limpiar_venta(self):
        self.carrito = []
        self.descuento = 0.0
        self._actualizar_tabla_carrito()
        self.actualizar_total_venta()

    def _verificar_cambio_de_dia(self):
        """Verifica si el día ha cambiado y reinicia el acumulado si es necesario."""
        hoy_str = datetime.now().strftime('%Y-%m-%d')
        if self.fecha_actual is not None and self.fecha_actual != hoy_str:
            fecha_que_se_estaba_viendo = self.fecha_actual
            self.fecha_actual = hoy_str
            self.total_dia_acumulado = 0.0

            # Si el usuario estaba viendo el día que acaba de terminar, actualiza la vista al nuevo día.
            if self.e_fecha_historial.get() == fecha_que_se_estaba_viendo:
                self.e_fecha_historial.delete(0, tk.END)
                self.e_fecha_historial.insert(0, hoy_str)
                self.cargar_historial_fecha()

    def _iniciar_verificador_diario(self):
        """Inicia un ciclo para verificar el cambio de día cada minuto."""
        self._verificar_cambio_de_dia()
        self.after(60000, self._iniciar_verificador_diario) # 60000 ms = 1 minuto

# --- MÓDULO PROFORMA ---
class ModuloProforma(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#F3F4F6")
        self.proforma_items = []
        self.total_proforma = 0.0
        self.db_path = DB_NAME
        self.crear_ui()

    def crear_ui(self):
        # --- PANEL IZQUIERDO: SELECCIÓN DE PRODUCTOS ---
        panel_izq = tk.Frame(self, bg="white", padx=15, pady=15, highlightthickness=1, highlightbackground="#E5E7EB")
        panel_izq.pack(side="left", fill="y", padx=10, pady=10)

        tk.Label(panel_izq, text="🔍 BUSCAR PRODUCTO PARA COTIZAR", font=("Inter", 9, "bold"), bg="white", fg="#4F46E5").pack(anchor="w")
        self.ent_buscar = tk.Entry(panel_izq, font=("Inter", 12), width=22)
        self.ent_buscar.pack(pady=5, ipady=3)
        self.ent_buscar.bind("<KeyRelease>", self.filtrar_inventario)

        self.lista_busqueda = tk.Listbox(panel_izq, font=("Inter", 10), height=15, bd=0, highlightthickness=1)
        self.lista_busqueda.pack(fill="x", pady=5)
        self.lista_busqueda.bind("<<ListboxSelect>>", self.abrir_plataforma_precios)

        # --- PANEL CENTRAL: LISTA DE PROFORMA Y TOTAL ---
        panel_center = tk.Frame(self, bg="#F3F4F6")
        panel_center.pack(side="left", expand=True, fill="both", padx=10, pady=10)

        frame_cliente = tk.Frame(panel_center, bg="#F3F4F6")
        frame_cliente.pack(fill="x", pady=(0, 5))
        tk.Label(frame_cliente, text="👤 NOMBRE DEL CLIENTE (OPCIONAL):", font=("Inter", 9, "bold"), bg="#F3F4F6").pack(side="left")
        self.e_cliente = tk.Entry(frame_cliente, font=("Inter", 11))
        self.e_cliente.pack(side="left", fill="x", expand=True, padx=10)

        tk.Label(panel_center, text="📋 ITEMS EN LA COTIZACIÓN", font=("Inter", 10, "bold"), bg="#F3F4F6").pack(anchor="w")
        self.tabla = ttk.Treeview(panel_center, columns=("Desc", "Precio"), show="headings")
        self.tabla.heading("Desc", text="DESCRIPCIÓN DEL ARTÍCULO")
        self.tabla.heading("Precio", text="SUBTOTAL S/.")
        self.tabla.column("Precio", width=120, anchor="center")
        self.tabla.pack(fill="both", expand=True, pady=5)

        frame_totales = tk.Frame(panel_center, bg="#F3F4F6")
        frame_totales.pack(fill="x", pady=10)
        
        tk.Button(frame_totales, text="🗑️ QUITAR", bg="#FCA5A5", fg="#991B1B", font=("Inter", 9, "bold"), relief="flat", padx=15, command=self.quitar_de_proforma).pack(side="left")
        
        self.lbl_total = tk.Label(frame_totales, text="TOTAL COTIZADO: S/. 0.00", font=("Inter", 20, "bold"), bg="#F3F4F6", fg="#111827")
        self.lbl_total.pack(side="right")

        tk.Button(panel_center, text="📄 GENERAR PDF DE PROFORMA", bg="#0EA5E9", fg="white", 
                  font=("Inter(Bold)", 14, "bold"), relief="flat", pady=15, command=self.generar_pdf_proforma).pack(fill="x")

    def filtrar_inventario(self, event):
        query = self.ent_buscar.get()
        self.lista_busqueda.delete(0, tk.END)
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT nombre, precio, precio_caja FROM productos WHERE nombre LIKE ?", (f'%{query}%',))
        for row in cursor.fetchall(): 
            self.lista_busqueda.insert(tk.END, f"{row[0]} | U: S/. {row[1]} | C: S/. {row[2]}")
        conn.close()

    def abrir_plataforma_precios(self, event):
        seleccion = self.lista_busqueda.curselection()
        if seleccion:
            data = self.lista_busqueda.get(seleccion[0]).split(" | ")
            nombre = data[0]
            p_u = float(data[1].replace("U: S/. ", ""))
            p_c = float(data[2].replace("C: S/. ", ""))

            win = tk.Toplevel()
            win.title("Selección de Precio")
            win.geometry("320x180")
            win.configure(padx=15, pady=15)
            tk.Label(win, text=f"Producto: {nombre}", font=("Inter", 10, "bold")).pack(pady=5)
            tk.Label(win, text="¿Cómo se cotiza este producto?", font=("Inter", 9)).pack(pady=5)
            
            tk.Button(win, text=f"POR UNIDAD (S/. {p_u:.2f})", bg="#6366F1", fg="white", font=("Inter", 9, "bold"),
                      command=lambda: [self.agregar_a_proforma(f"{nombre} (Und)", p_u), win.destroy()]).pack(fill="x", pady=3)
            tk.Button(win, text=f"POR CAJA (S/. {p_c:.2f})", bg="#10B981", fg="white", font=("Inter", 9, "bold"),
                      command=lambda: [self.agregar_a_proforma(f"{nombre} (Caja)", p_c), win.destroy()]).pack(fill="x", pady=3)

    def agregar_a_proforma(self, nombre, precio):
        self.proforma_items.append([nombre, precio])
        self.tabla.insert("", "end", values=(nombre, f"S/. {precio:.2f}"))
        self.actualizar_total()

    def quitar_de_proforma(self):
        sel = self.tabla.selection()
        if sel:
            idx = self.tabla.index(sel[0]); self.proforma_items.pop(idx); self.tabla.delete(sel[0]); self.actualizar_total()

    def actualizar_total(self):
        self.total_proforma = sum(item[1] for item in self.proforma_items)
        self.lbl_total.config(text=f"TOTAL COTIZADO: S/. {self.total_proforma:.2f}")

    def generar_pdf_proforma(self):
        if not self.proforma_items:
            messagebox.showwarning("Proforma Vacía", "No hay productos en la cotización para generar un PDF.", parent=self)
            return

        nombre_cliente = self.e_cliente.get()
        
        try:
            proforma_pdf = ProformaPDF(self.proforma_items, self.total_proforma, nombre_cliente)
            proforma_pdf.generate_and_print()
            self.limpiar_proforma()
        except Exception as e:
            messagebox.showerror("Error al Generar Proforma", f"No se pudo generar el PDF de la proforma.\n\nError: {e}", parent=self)

    def limpiar_proforma(self):
        self.proforma_items = []; self.tabla.delete(*self.tabla.get_children()); self.actualizar_total()
        self.e_cliente.delete(0, tk.END)

# --- MÓDULO INVENTARIO ---
class ModuloInventario(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#F3F4F6")
        self.db_path = DB_NAME
        self.crear_ui()

    def crear_ui(self):
        frame = tk.LabelFrame(self, text=" 📦 GESTIÓN DE PRODUCTOS Y ALMACÉN ", bg="white", padx=20, pady=20, font=("Inter", 10, "bold"))
        frame.pack(fill="x", padx=20, pady=10)

        tk.Label(frame, text="CÓDIGO BARRAS:", bg="white").grid(row=0, column=0, sticky="w")
        self.e_cod = tk.Entry(frame, font=("Inter", 11), width=20); self.e_cod.grid(row=1, column=0, padx=5)

        tk.Label(frame, text="PRODUCTO:", bg="white").grid(row=0, column=1, sticky="w")
        self.e_nom = tk.Entry(frame, font=("Inter", 11), width=20); self.e_nom.grid(row=1, column=1, padx=5)

        tk.Label(frame, text="P. UNIDAD:", bg="white").grid(row=0, column=2, sticky="w")
        self.e_pre = tk.Entry(frame, font=("Inter", 11), width=10); self.e_pre.grid(row=1, column=2, padx=5)

        tk.Label(frame, text="P. CAJA:", bg="white").grid(row=0, column=3, sticky="w")
        self.e_pre_caja = tk.Entry(frame, font=("Inter", 11), width=10); self.e_pre_caja.grid(row=1, column=3, padx=5)

        tk.Label(frame, text="COSTO:", bg="white").grid(row=0, column=4, sticky="w")
        self.e_costo = tk.Entry(frame, font=("Inter", 11), width=10); self.e_costo.grid(row=1, column=4, padx=5)

        tk.Label(frame, text="STOCK:", bg="white").grid(row=0, column=5, sticky="w")
        self.e_stock = tk.Entry(frame, font=("Inter", 11), width=8); self.e_stock.grid(row=1, column=5, padx=5)
        
        tk.Button(frame, text="✅ GUARDAR", bg="#6366F1", fg="white", font=("Inter", 9, "bold"), command=self.guardar, padx=15).grid(row=1, column=6, padx=5)

        self.tabla = ttk.Treeview(self, columns=("ID", "Codigo", "N", "PU", "PC", "Costo", "S"), show="headings")
        self.tabla.heading("ID", text="ID"); self.tabla.column("ID", width=40)
        self.tabla.heading("Codigo", text="CÓDIGO"); self.tabla.column("Codigo", width=120)
        self.tabla.heading("N", text="PRODUCTO"); self.tabla.column("N", width=250)
        self.tabla.heading("PU", text="PRECIO UNIT"); self.tabla.column("PU", width=100)
        self.tabla.heading("PC", text="PRECIO CAJA"); self.tabla.column("PC", width=100)
        self.tabla.heading("Costo", text="COSTO"); self.tabla.column("Costo", width=80, anchor="e")
        self.tabla.heading("S", text="STOCK"); self.tabla.column("S", width=80, anchor="center")
        self.tabla.pack(fill="both", expand=True, padx=20, pady=10)
        self.tabla.bind("<Double-1>", self.abrir_ventana_edicion)

        self.tabla.tag_configure('bajo', background='#FEE2E2', foreground='#991B1B')
        tk.Label(self, text="Doble clic en un producto para editarlo", font=("Inter", 8, "italic"), bg="#F3F4F6").pack(pady=(0, 5))

        frame_botones_inv = tk.Frame(self, bg="#F3F4F6")
        frame_botones_inv.pack(pady=5)
        tk.Button(frame_botones_inv, text="🗑️ ELIMINAR SELECCIONADO", bg="#EF4444", fg="white", font=("Inter", 9, "bold"), pady=8, command=self.eliminar).pack(side="left", padx=5)
        tk.Button(frame_botones_inv, text="📤 EXPORTAR A EXCEL", bg="#10B981", fg="white", font=("Inter", 9, "bold"), pady=8, command=self.exportar_a_excel).pack(side="left", padx=5)
        tk.Button(frame_botones_inv, text="� IMPORTAR DESDE EXCEL", bg="#3B82F6", fg="white", font=("Inter", 9, "bold"), pady=8, command=self.importar_desde_excel).pack(side="left", padx=5)
        self.actualizar()

    def guardar(self):
        try:
            codigo = self.e_cod.get().strip() or None # Guardar como NULL si está vacío
            conn = sqlite3.connect(self.db_path)
            conn.execute("INSERT INTO productos (codigo, nombre, precio, precio_caja, costo, stock) VALUES (?,?,?,?,?,?)", 
                         (codigo, self.e_nom.get(), float(self.e_pre.get()), float(self.e_pre_caja.get()), float(self.e_costo.get()), int(self.e_stock.get())))
            conn.commit(); conn.close(); self.actualizar()
            self.e_cod.delete(0, tk.END); self.e_nom.delete(0, tk.END); self.e_pre.delete(0, tk.END); self.e_pre_caja.delete(0, tk.END); self.e_costo.delete(0, tk.END); self.e_stock.delete(0, tk.END)
        except sqlite3.IntegrityError:
            messagebox.showerror("Error de Duplicado", "El código de barras o el nombre del producto ya existe en el inventario.")
        except: messagebox.showerror("Error", "Llena los datos correctamente (precios y stock deben ser números).")

    def eliminar(self):
        sel = self.tabla.selection()
        if sel:
            id_p = self.tabla.item(sel[0])['values'][0]
            if messagebox.askyesno("Confirmar", "¿Eliminar producto del inventario?"):
                conn = sqlite3.connect(self.db_path)
                conn.execute("DELETE FROM productos WHERE id=?", (id_p,))
                conn.commit(); conn.close(); self.actualizar()

    def abrir_ventana_edicion(self, event):
        if not self.tabla.selection():
            return
        
        item_id_str = self.tabla.selection()[0]
        datos_producto = self.tabla.item(item_id_str, 'values')
        
        p_id, p_codigo, p_nombre, p_pu, p_pc, p_costo, p_stock = datos_producto

        win_edit = tk.Toplevel(self)
        win_edit.title("Editar Producto")
        win_edit.geometry("400x320")
        win_edit.configure(padx=20, pady=20, bg="white")
        win_edit.transient(self)
        win_edit.grab_set()

        tk.Label(win_edit, text=f"Editando Producto ID: {p_id}", font=("Inter", 10, "bold"), bg="white").pack(pady=5)

        form_frame = tk.Frame(win_edit, bg="white")
        form_frame.pack(pady=10, fill="x")

        tk.Label(form_frame, text="Código Barras:", bg="white", font=("Inter", 9)).grid(row=0, column=0, sticky="w", pady=4)
        e_cod = tk.Entry(form_frame, font=("Inter", 11), width=30); e_cod.grid(row=0, column=1, pady=4); e_cod.insert(0, p_codigo if p_codigo else "")

        tk.Label(form_frame, text="Nombre:", bg="white", font=("Inter", 9)).grid(row=1, column=0, sticky="w", pady=4)
        e_nom = tk.Entry(form_frame, font=("Inter", 11), width=30); e_nom.grid(row=1, column=1, pady=4); e_nom.insert(0, p_nombre)

        tk.Label(form_frame, text="Precio Unidad (S/.):", bg="white", font=("Inter", 9)).grid(row=2, column=0, sticky="w", pady=4)
        e_pre = tk.Entry(form_frame, font=("Inter", 11), width=30); e_pre.grid(row=2, column=1, pady=4); e_pre.insert(0, p_pu)

        tk.Label(form_frame, text="Precio Caja (S/.):", bg="white", font=("Inter", 9)).grid(row=3, column=0, sticky="w", pady=4)
        e_pre_caja = tk.Entry(form_frame, font=("Inter", 11), width=30); e_pre_caja.grid(row=3, column=1, pady=4); e_pre_caja.insert(0, p_pc)

        tk.Label(form_frame, text="Costo (S/.):", bg="white", font=("Inter", 9)).grid(row=4, column=0, sticky="w", pady=4)
        e_costo = tk.Entry(form_frame, font=("Inter", 11), width=30); e_costo.grid(row=4, column=1, pady=4); e_costo.insert(0, p_costo)

        tk.Label(form_frame, text="Stock:", bg="white", font=("Inter", 9)).grid(row=5, column=0, sticky="w", pady=4)
        e_stock = tk.Entry(form_frame, font=("Inter", 11), width=30); e_stock.grid(row=5, column=1, pady=4); e_stock.insert(0, p_stock)

        tk.Button(win_edit, text="💾 GUARDAR CAMBIOS", bg="#10B981", fg="white", font=("Inter", 10, "bold"),
                  command=lambda: self.guardar_edicion(p_id, e_cod.get(), e_nom.get(), e_pre.get(), e_pre_caja.get(), e_costo.get(), e_stock.get(), win_edit)).pack(pady=15, fill="x", ipady=8)

    def guardar_edicion(self, p_id, codigo, nombre, precio, precio_caja, costo, stock, window):
        try:
            if not nombre.strip():
                messagebox.showerror("Error de Datos", "El nombre del producto no puede estar vacío.", parent=window); return
            
            codigo_final = codigo.strip() or None # Guardar como NULL si está vacío

            conn = sqlite3.connect(self.db_path)
            conn.execute("UPDATE productos SET codigo=?, nombre=?, precio=?, precio_caja=?, costo=?, stock=? WHERE id=?",
                         (codigo_final, nombre, float(precio), float(precio_caja), float(costo), int(stock), p_id))
            conn.commit(); conn.close(); self.actualizar(); window.destroy(); messagebox.showinfo("Éxito", "Producto actualizado correctamente.")
        except sqlite3.IntegrityError:
            messagebox.showerror("Error de Duplicado", "El código de barras o el nombre del producto ya existe en otro item.", parent=window)
        except ValueError:
            messagebox.showerror("Error de Datos", "Por favor, ingrese valores numéricos válidos para precios y stock.", parent=window)
        except Exception as e:
            messagebox.showerror("Error de Base de Datos", f"No se pudo actualizar el producto: {e}", parent=window)

    def exportar_a_excel(self):
        """
        Exporta el inventario a un archivo Excel de forma optimizada,
        ideal para grandes cantidades de datos.
        """
        try:
            import openpyxl
            from openpyxl.utils import get_column_letter
        except ImportError:
            messagebox.showerror("Librería Faltante", "Para exportar a Excel, necesita instalar la librería 'openpyxl'.\n\nEjecute en su terminal: pip install openpyxl", parent=self)
            return

        # 1. Verificar si hay datos ANTES de hacer cualquier otra cosa.
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM productos LIMIT 1")
        if cursor.fetchone() is None:
            conn.close()
            messagebox.showinfo("Inventario Vacío", "No hay productos en el inventario para exportar.", parent=self)
            return
        
        # 2. Pedir la ruta de guardado al usuario.
        filepath = filedialog.asksaveasfilename(
            defaultextension=".xlsx", 
            filetypes=[("Archivos de Excel", "*.xlsx")], 
            title="Guardar inventario como...", 
            initialfile=f"Inventario_CopyMax_{datetime.now().strftime('%Y-%m-%d')}.xlsx"
        )
        if not filepath:
            conn.close() # Cerrar la conexión si el usuario cancela
            return

        try:
            # 3. Usar un Workbook en modo "write-only" para optimizar memoria y velocidad.
            wb = openpyxl.Workbook(write_only=True)
            ws = wb.create_sheet("Inventario CopyMax")

            headers = ["ID", "Nombre del Producto", "Precio por Unidad (S/.)", "Precio por Caja (S/.)", "Costo (S/.)", "Stock Actual"]
            ws.append(headers)

            column_widths = {i: len(h) for i, h in enumerate(headers, 1)}

            # 4. Iterar sobre el cursor para escribir filas y calcular anchos.
            cursor.execute("SELECT id, nombre, precio, precio_caja, costo, stock FROM productos ORDER BY nombre")
            for row in cursor:
                ws.append(row)
                for i, cell_value in enumerate(row, 1):
                    width = len(str(cell_value)); column_widths[i] = max(column_widths.get(i, 0), width)
            conn.close()

            wb.save(filepath)
            
            wb_adjust = openpyxl.load_workbook(filepath)
            ws_adjust = wb_adjust.active
            for i, width in column_widths.items():
                ws_adjust.column_dimensions[get_column_letter(i)].width = width + 2
            wb_adjust.save(filepath)

            messagebox.showinfo("Éxito", f"Inventario exportado correctamente a:\n{filepath}", parent=self)
        except Exception as e:
            if 'conn' in locals() and conn: conn.close()
            messagebox.showerror("Error al Guardar", f"No se pudo guardar el archivo de Excel.\n\nError: {e}", parent=self)

    def importar_desde_excel(self):
        try:
            import openpyxl
        except ImportError:
            messagebox.showerror("Librería Faltante", "Para importar desde Excel, necesita instalar la librería 'openpyxl'.\n\nEjecute en su terminal: pip install openpyxl", parent=self)
            return

        if not messagebox.askyesno("Confirmar Importación", 
                                   "Esto actualizará su inventario basado en el archivo de Excel.\n"
                                   "El archivo debe tener las columnas: 'ID', 'Nombre', 'P. Unidad', 'P. Caja', 'Stock'.\n"
                                   "La primera fila se ignora (cabeceras).\n\n"
                                   "¿Desea continuar?", parent=self):
            return

        filepath = filedialog.askopenfilename(
            title="Seleccionar archivo de Excel para importar",
            filetypes=[("Archivos de Excel", "*.xlsx")]
        )
        if not filepath:
            return

        try:
            wb = openpyxl.load_workbook(filepath)
            ws = wb.active

            productos_a_insertar = []
            productos_a_actualizar = []
            filas_con_error = 0
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Optimización: Cargar todos los nombres de productos existentes en un set para búsquedas rápidas en memoria.
            cursor.execute("SELECT nombre FROM productos")
            nombres_existentes = {row[0] for row in cursor.fetchall()}

            for row_index, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
                try:
                    if len(row) < 5: filas_con_error += 1; continue
                    nombre, precio_u, precio_c, stock = row[1], row[2], row[3], row[4]
                    if not nombre or str(nombre).strip() == "": filas_con_error += 1; continue

                    nombre_limpio = str(nombre).strip()
                    producto_data = (nombre_limpio, float(precio_u), float(precio_c), int(stock))

                    # Optimización: Comprobar existencia usando el set en memoria en lugar de una query a la BD.
                    if nombre_limpio in nombres_existentes:
                        productos_a_actualizar.append(producto_data)
                    else:
                        productos_a_insertar.append(producto_data)
                except (ValueError, TypeError, IndexError):
                    filas_con_error += 1; continue
            
            if productos_a_insertar:
                cursor.executemany("INSERT INTO productos (nombre, precio, precio_caja, stock) VALUES (?, ?, ?, ?)", productos_a_insertar)
            if productos_a_actualizar:
                updates_reordenados = [(p[1], p[2], p[3], p[0]) for p in productos_a_actualizar]
                cursor.executemany("UPDATE productos SET precio=?, precio_caja=?, stock=? WHERE nombre=?", updates_reordenados)
            
            conn.commit(); conn.close()
            messagebox.showinfo("Importación Completa", 
                                f"Proceso finalizado.\n\n"
                                f"Productos nuevos: {len(productos_a_insertar)}\n"
                                f"Productos actualizados: {len(productos_a_actualizar)}\n"
                                f"Filas con errores ignoradas: {filas_con_error}", parent=self)
            self.actualizar()
        except Exception as e:
            messagebox.showerror("Error de Importación", f"Ocurrió un error al procesar el archivo.\n\nError: {e}", parent=self)

    def actualizar(self):
        self.tabla.delete(*self.tabla.get_children())
        conn = sqlite3.connect(self.db_path)
        cursor = conn.execute("SELECT id, codigo, nombre, precio, precio_caja, costo, stock FROM productos ORDER BY nombre")
        for r in cursor:
            tag = 'bajo' if r[6] <= 5 else ''
            self.tabla.insert("", "end", values=r, tags=(tag,))
        conn.close()

class ModuloTaller(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#F3F4F6")
        self.db_path = DB_NAME
        self.crear_ui_taller()
        self.actualizar_tabla_servicios()

    def crear_ui_taller(self):
        # --- Frame para registrar nuevos servicios ---
        frame_form = tk.LabelFrame(self, text=" 📝 REGISTRAR NUEVO SERVICIO TÉCNICO ", bg="white", padx=20, pady=20, font=("Inter", 10, "bold"))
        frame_form.pack(fill="x", padx=20, pady=10)

        tk.Label(frame_form, text="CLIENTE:", bg="white").grid(row=0, column=0, sticky="w", pady=2)
        self.e_cliente = tk.Entry(frame_form, font=("Inter", 11), width=30); self.e_cliente.grid(row=1, column=0, padx=(0, 15))

        tk.Label(frame_form, text="CONTACTO (CEL/EMAIL):", bg="white").grid(row=0, column=1, sticky="w", pady=2)
        self.e_contacto = tk.Entry(frame_form, font=("Inter", 11), width=30); self.e_contacto.grid(row=1, column=1, padx=(0, 15))

        tk.Label(frame_form, text="TIPO DE EQUIPO:", bg="white").grid(row=2, column=0, sticky="w", pady=(10, 2))
        self.combo_equipo = ttk.Combobox(frame_form, values=["Fotocopiadora", "Impresora", "PC", "Laptop"], font=("Inter", 10))
        self.combo_equipo.grid(row=3, column=0, sticky="ew", padx=(0, 15)); self.combo_equipo.set("Seleccionar equipo")

        tk.Label(frame_form, text="MARCA / MODELO:", bg="white").grid(row=2, column=1, sticky="w", pady=(10, 2))
        self.e_marca = tk.Entry(frame_form, font=("Inter", 11), width=30); self.e_marca.grid(row=3, column=1, padx=(0, 15))

        tk.Label(frame_form, text="PROBLEMA REPORTADO / SERVICIO A REALIZAR:", bg="white").grid(row=4, column=0, columnspan=2, sticky="w", pady=(10, 2))
        self.e_problema = tk.Entry(frame_form, font=("Inter", 11)); self.e_problema.grid(row=5, column=0, columnspan=3, sticky="ew", padx=(0, 15))

        tk.Label(frame_form, text="NOTAS INTERNAS (OPCIONAL):", bg="white").grid(row=6, column=0, columnspan=2, sticky="w", pady=(10, 2))
        self.e_notas = tk.Entry(frame_form, font=("Inter", 11)); self.e_notas.grid(row=7, column=0, columnspan=2, sticky="ew", padx=(0, 15))

        tk.Button(frame_form, text="✅ REGISTRAR ORDEN", bg="#6366F1", fg="white", font=("Inter", 9, "bold"), command=self.guardar_servicio, padx=15, pady=5).grid(row=7, column=2, padx=10)

        # --- Frame para búsqueda ---
        frame_busqueda = tk.Frame(self, bg="#F3F4F6")
        frame_busqueda.pack(fill="x", padx=20, pady=(10, 0))
        tk.Label(frame_busqueda, text="🔍 BUSCAR POR CLIENTE O ID:", font=("Inter", 9, "bold"), bg="#F3F4F6").pack(side="left")
        self.e_buscar_taller = tk.Entry(frame_busqueda, font=("Inter", 11))
        self.e_buscar_taller.pack(side="left", fill="x", expand=True, padx=10)
        self.e_buscar_taller.bind("<KeyRelease>", self.actualizar_tabla_servicios)

        frame_lista = tk.Frame(self, bg="#F3F4F6"); frame_lista.pack(fill="both", expand=True, padx=20, pady=10)
        self.tabla_servicios = ttk.Treeview(frame_lista, columns=("ID", "Cliente", "Equipo", "Problema", "Notas", "Fecha", "Estado", "Costo"), show="headings")
        self.tabla_servicios.heading("ID", text="ID"); self.tabla_servicios.column("ID", width=40, anchor="center")
        self.tabla_servicios.heading("Cliente", text="CLIENTE"); self.tabla_servicios.column("Cliente", width=150)
        self.tabla_servicios.heading("Equipo", text="EQUIPO"); self.tabla_servicios.column("Equipo", width=150)
        self.tabla_servicios.heading("Problema", text="PROBLEMA"); self.tabla_servicios.column("Problema", width=200)
        self.tabla_servicios.heading("Notas", text="NOTAS"); self.tabla_servicios.column("Notas", width=200)
        self.tabla_servicios.heading("Fecha", text="FECHA INGRESO"); self.tabla_servicios.column("Fecha", width=120, anchor="center")
        self.tabla_servicios.heading("Estado", text="ESTADO"); self.tabla_servicios.column("Estado", width=100, anchor="center")
        self.tabla_servicios.heading("Costo", text="COSTO S/."); self.tabla_servicios.column("Costo", width=80, anchor="e")
        self.tabla_servicios.pack(fill="both", expand=True)
        self.tabla_servicios.tag_configure('Pendiente', background='#FEF9C3', foreground='#713F12')
        self.tabla_servicios.tag_configure('Reparado', background='#DCFCE7', foreground='#166534')
        self.tabla_servicios.bind("<Double-1>", self.abrir_ventana_edicion_notas)

        tk.Label(frame_lista, text="Doble clic en una orden para editar sus notas", font=("Inter", 8, "italic"), bg="#F3F4F6").pack(pady=(5,0))

        frame_botones = tk.Frame(self, bg="#F3F4F6"); frame_botones.pack(fill="x", padx=20, pady=(0, 10))
        tk.Button(frame_botones, text="✅ MARCAR COMO REPARADO", bg="#10B981", fg="white", font=("Inter", 9, "bold"), pady=8, command=self.marcar_reparado).pack(side="left", padx=5)
        tk.Button(frame_botones, text="❌ MARCAR COMO PENDIENTE", bg="#FBBF24", fg="white", font=("Inter", 9, "bold"), pady=8, command=self.marcar_pendiente).pack(side="left", padx=5)
        tk.Button(frame_botones, text="🗑️ ELIMINAR ORDEN", bg="#EF4444", fg="white", font=("Inter", 9, "bold"), pady=8, command=self.eliminar_servicio).pack(side="right", padx=5)

    def guardar_servicio(self):
        cliente = self.e_cliente.get()
        contacto = self.e_contacto.get()
        equipo = self.combo_equipo.get()
        marca_modelo = self.e_marca.get()
        problema = self.e_problema.get()
        notas = self.e_notas.get()
        fecha_ingreso = datetime.now().strftime('%d/%m/%Y %H:%M')

        if not cliente or not problema or equipo == "Seleccionar equipo":
            messagebox.showerror("Datos incompletos", "Complete Cliente, Equipo y Problema.")
            return
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("INSERT INTO taller_servicios (cliente, contacto, equipo, marca_modelo, problema, fecha_ingreso, estado, notas) VALUES (?,?,?,?,?,?,?,?)", 
                         (cliente, contacto, equipo, marca_modelo, problema, fecha_ingreso, 'Pendiente', notas))
            nuevo_id = cursor.lastrowid
            conn.commit()
            conn.close()
            messagebox.showinfo("Éxito", "Servicio registrado. Generando ticket de ingreso...")
            self.generar_ticket_ingreso(nuevo_id, cliente, equipo, marca_modelo, problema, fecha_ingreso)
            self.limpiar_campos()
            self.actualizar_tabla_servicios()
        except Exception as e: messagebox.showerror("Error", f"No se pudo guardar: {e}")

    def generar_ticket_ingreso(self, orden_id, cliente, equipo, marca_modelo, problema, fecha):
        from textwrap import wrap
        nombre_pdf = "ticket_ingreso_taller.pdf"
        ancho_ticket = 80 * mm
        lineas_problema = wrap(problema, 40)
        largo_dinamico = (120 + (len(lineas_problema) * 5)) * mm
        c = canvas.Canvas(nombre_pdf, pagesize=(ancho_ticket, largo_dinamico))
        centro = ancho_ticket / 2; y = largo_dinamico - 10 * mm

        ruta_logo = resource_path("logo.png")
        if os.path.exists(ruta_logo):
            ancho_logo = 35 * mm; c.drawImage(ruta_logo, centro - (ancho_logo / 2), y - 25 * mm, width=ancho_logo, preserveAspectRatio=True, mask='auto'); y -= 30 * mm

        c.setFont("Helvetica-Bold", 12); c.drawCentredString(centro, y, "COPYMAX MALA"); y -= 5 * mm
        c.setFont("Helvetica", 7); c.drawCentredString(centro, y, "Servicios Digitales e Impresiones"); y -= 10 * mm
        c.setFont("Helvetica-Bold", 10); c.drawCentredString(centro, y, "TICKET DE INGRESO TÉCNICO"); y -= 5 * mm
        c.line(5*mm, y, 75*mm, y); y -= 6 * mm
        c.setFont("Helvetica-Bold", 9); c.drawString(5*mm, y, f"ORDEN DE SERVICIO: #{orden_id:04d}"); y -= 8 * mm
        c.setFont("Helvetica-Bold", 8); c.drawString(5*mm, y, "Fecha:"); c.setFont("Helvetica", 8); c.drawString(25*mm, y, fecha); y -= 6 * mm
        c.setFont("Helvetica-Bold", 8); c.drawString(5*mm, y, "Cliente:"); c.setFont("Helvetica", 8); c.drawString(25*mm, y, cliente[:30]); y -= 6 * mm
        c.setFont("Helvetica-Bold", 8); c.drawString(5*mm, y, "Equipo:"); c.setFont("Helvetica", 8); c.drawString(25*mm, y, f"{equipo} - {marca_modelo}"[:30]); y -= 8 * mm
        c.setFont("Helvetica-Bold", 8); c.drawString(5*mm, y, "Problema Reportado:"); y -= 6 * mm
        c.setFont("Helvetica", 8)
        for linea in lineas_problema: c.drawString(10*mm, y, linea); y -= 5 * mm
        y -= 3*mm
        c.line(5*mm, y, 75*mm, y); y -= 8 * mm
        c.setFont("Helvetica-Oblique", 7); c.drawCentredString(centro, y, "Presentar este ticket para recoger su equipo."); y -= 5 * mm
        c.drawCentredString(centro, y, "Equipos no recogidos en 30 días generarán costo de almacenaje."); c.save()
        try: win32api.ShellExecute(0, "open", nombre_pdf, None, ".", 0)
        except: os.startfile(nombre_pdf)

    def actualizar_tabla_servicios(self, event=None):
        query = self.e_buscar_taller.get().strip()
        self.tabla_servicios.delete(*self.tabla_servicios.get_children())
        conn = sqlite3.connect(self.db_path)

        if not query:
            cursor = conn.execute("SELECT id, cliente, equipo, problema, notas, fecha_ingreso, estado, costo_final FROM taller_servicios ORDER BY id DESC")
        else:
            search_query = f'%{query}%'
            cursor = conn.execute("""
                SELECT id, cliente, equipo, problema, notas, fecha_ingreso, estado, costo_final 
                FROM taller_servicios 
                WHERE cliente LIKE ? OR CAST(id AS TEXT) LIKE ? 
                ORDER BY id DESC
            """, (search_query, search_query))

        for row in cursor:
            formatted_row = list(row)
            formatted_row[7] = f"S/. {row[7]:.2f}" if row[7] > 0 else ""
            self.tabla_servicios.insert("", "end", values=formatted_row, tags=(row[6],))
        conn.close()

    def cambiar_estado_servicio(self, nuevo_estado):
        if not self.tabla_servicios.selection(): messagebox.showwarning("Sin selección", "Seleccione una orden."); return
        item_id = self.tabla_servicios.item(self.tabla_servicios.selection()[0])['values'][0]
        conn = sqlite3.connect(self.db_path)
        if nuevo_estado == 'Pendiente':
            conn.execute("UPDATE taller_servicios SET estado = ?, costo_final = 0.0 WHERE id = ?", (nuevo_estado, item_id))
        else:
            conn.execute("UPDATE taller_servicios SET estado = ? WHERE id = ?", (nuevo_estado, item_id))
        conn.commit()
        conn.close()
        self.actualizar_tabla_servicios()

    def marcar_reparado(self):
        if not self.tabla_servicios.selection():
            messagebox.showwarning("Sin selección", "Seleccione una orden para marcar como reparada.")
            return
        
        costo = simpledialog.askfloat("Costo Final", "Ingrese el costo total de la reparación (S/.):", parent=self, minvalue=0.0)
        
        if costo is not None:
            item_id = self.tabla_servicios.item(self.tabla_servicios.selection()[0])['values'][0]
            try:
                conn = sqlite3.connect(self.db_path)
                conn.execute("UPDATE taller_servicios SET estado = ?, costo_final = ? WHERE id = ?", ('Reparado', costo, item_id))
                conn.commit(); conn.close(); self.actualizar_tabla_servicios()
            except Exception as e:
                messagebox.showerror("Error de Base de Datos", f"No se pudo actualizar la orden: {e}")
    def marcar_pendiente(self): self.cambiar_estado_servicio('Pendiente')

    def eliminar_servicio(self):
        if not self.tabla_servicios.selection(): messagebox.showwarning("Sin selección", "Seleccione una orden."); return
        if messagebox.askyesno("Confirmar", "¿Eliminar esta orden de servicio?"):
            item_id = self.tabla_servicios.item(self.tabla_servicios.selection()[0])['values'][0]
            conn = sqlite3.connect(self.db_path); conn.execute("DELETE FROM taller_servicios WHERE id = ?", (item_id,)); conn.commit(); conn.close(); self.actualizar_tabla_servicios()

    def limpiar_campos(self):
        self.e_cliente.delete(0, tk.END); self.e_contacto.delete(0, tk.END); self.combo_equipo.set("Seleccionar equipo"); self.e_marca.delete(0, tk.END); self.e_problema.delete(0, tk.END); self.e_notas.delete(0, tk.END)

    def abrir_ventana_edicion_notas(self, event):
        if not self.tabla_servicios.selection():
            return
        
        item_id_str = self.tabla_servicios.selection()[0]
        datos_servicio = self.tabla_servicios.item(item_id_str, 'values')
        
        p_id = datos_servicio[0]
        notas_actuales = datos_servicio[4] if datos_servicio[4] else ""

        nuevas_notas = simpledialog.askstring("Editar Notas", "Ingrese las nuevas notas para la orden:",
                                              initialvalue=notas_actuales, parent=self)

        if nuevas_notas is not None:
            self.guardar_notas_editadas(p_id, nuevas_notas)

    def guardar_notas_editadas(self, p_id, notas):
        try:
            conn = sqlite3.connect(self.db_path)
            conn.execute("UPDATE taller_servicios SET notas=? WHERE id=?", (notas, p_id))
            conn.commit(); conn.close(); self.actualizar_tabla_servicios()
        except Exception as e:
            messagebox.showerror("Error de Base de Datos", f"No se pudieron actualizar las notas: {e}", parent=self)

# --- MÓDULO AJUSTES ---
class ModuloAjustes(tk.Frame):
    def __init__(self, parent, app_instance):
        super().__init__(parent, bg="#F3F4F6")
        self.app = app_instance
        self.crear_ui()

    def crear_ui(self):
        # Contenedor principal centrado
        main_frame = tk.Frame(self, bg="#F3F4F6")
        main_frame.pack(expand=True)

        # Card de información
        card = tk.Frame(main_frame, bg="white", padx=50, pady=40,
                        highlightthickness=1, highlightbackground="#E5E7EB")
        card.pack()

        # Título
        tk.Label(card, text="Información del Sistema", font=("Inter", 16, "bold"), bg="white").pack(pady=(0, 25))

        # --- Información ---
        info_frame = tk.Frame(card, bg="white")
        info_frame.pack(pady=10)

        tk.Label(info_frame, text="Versión del Software:", font=("Inter", 10, "bold"), bg="white").grid(row=0, column=0, sticky="w", padx=10, pady=8)
        tk.Label(info_frame, text=self.app.CURRENT_VERSION, font=("Inter", 10), bg="white").grid(row=0, column=1, sticky="w", padx=10, pady=8)

        tk.Label(info_frame, text="Desarrollado por:", font=("Inter", 10, "bold"), bg="white").grid(row=1, column=0, sticky="w", padx=10, pady=8)
        tk.Label(info_frame, text="Jhon Antaurco Gaspar", font=("Inter", 10), bg="white").grid(row=1, column=1, sticky="w", padx=10, pady=8)

        # --- Botón de actualización ---
        tk.Button(
            card,
            text="🔄 VERIFICAR ACTUALIZACIONES",
            command=lambda: self.app.check_for_updates(manual_check=True),
            bg="#2563EB", fg="white", font=("Inter", 10, "bold"),
            relief="flat", pady=10, padx=20
        ).pack(pady=(30, 10))