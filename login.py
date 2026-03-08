import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
import os
import sys
import json

def resource_path(relative_path):
    """ Obtiene la ruta absoluta al recurso, funciona para desarrollo y para PyInstaller """
    try:
        # PyInstaller crea una carpeta temporal y almacena la ruta en _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)
    
class LoginVentana:
    def __init__(self, root, callback_exito):
        self.root = root
        self.callback_exito = callback_exito
        
        # --- CONFIGURACIÓN DE ESTILO (TIPO TAILWIND/SCSS) ---
        self.theme = {
            "primary": "#6366F1",    # Indigo 500
            "secondary": "#4F46E5",  # Indigo 600
            "bg_main": "#F3F4F6",    # Gray 100
            "card_bg": "#FFFFFF",
            "text_main": "#111827",  # Gray 900
            "text_muted": "#6B7280", # Gray 500
            "input_border": "#D1D5DB",
            "radius": 12
        }

        self.root.title("COPYMAX | Acceso")
        self.root.geometry("450x650")
        self.root.configure(bg=self.theme["bg_main"])
        self.crear_ui()

    def crear_ui(self):
        # Contenedor Central (Sombra simulada con un frame externo)
        self.shadow = tk.Frame(self.root, bg="#E5E7EB", padx=1, pady=1)
        self.shadow.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.82, relheight=0.82)
        
        # Card Principal
        self.card = tk.Frame(self.shadow, bg=self.theme["card_bg"], padx=40, pady=30)
        self.card.pack(fill="both", expand=True)

        # --- SECCIÓN DEL LOGO (copy.jpg) ---
        try:
            # Usamos la función resource_path para encontrar la imagen de forma segura
            ruta_logo = resource_path("copy.png")
            img = Image.open(ruta_logo)
            img = img.resize((160, 160), Image.Resampling.LANCZOS)
            self.logo_img = ImageTk.PhotoImage(img)
            tk.Label(self.card, image=self.logo_img, bg="white").pack(pady=(0, 15))
        except Exception as e:
            tk.Label(self.card, text="COPYMAX", font=("Inter", 24, "bold"),
                     fg=self.theme["primary"], bg="white").pack(pady=20)

        # Encabezado
        tk.Label(self.card, text="¡Bienvenido de nuevo!", font=("Inter", 16, "bold"), 
                 fg=self.theme["text_main"], bg="white").pack()
        tk.Label(self.card, text="Ingresa tus credenciales", font=("Inter", 9), 
                 fg=self.theme["text_muted"], bg="white").pack(pady=(0, 25))

        # --- INPUTS ESTILO MODERN ---
        # Usuario
        self.crear_label("USUARIO")
        self.ent_user = self.crear_input()
        self.ent_user.insert(0, "admin")

        # Contraseña
        self.crear_label("CONTRASEÑA")
        self.ent_pass = self.crear_input(show="*")

        # --- BOTÓN CON ESTILO HOVER ---
        self.btn_login = tk.Button(
            self.card, text="Iniciar Sesión", bg=self.theme["primary"], fg="white",
            font=("Inter", 11, "bold"), relief="flat", cursor="hand2",
            activebackground=self.theme["secondary"], activeforeground="white",
            command=self.validar
        )
        self.btn_login.pack(fill="x", ipady=12, pady=(20, 10))
        
        # Eventos Hover
        self.btn_login.bind("<Enter>", lambda e: self.btn_login.config(bg=self.theme["secondary"]))
        self.btn_login.bind("<Leave>", lambda e: self.btn_login.config(bg=self.theme["primary"]))

    def crear_label(self, texto):
        tk.Label(self.card, text=texto, font=("Inter", 8, "bold"), 
                 fg=self.theme["text_muted"], bg="white").pack(anchor="w")

    def crear_input(self, show=None):
        entry = tk.Entry(self.card, font=("Inter", 11), bd=0, show=show,
                         highlightthickness=1, highlightbackground=self.theme["input_border"],
                         highlightcolor=self.theme["primary"])
        entry.pack(fill="x", pady=(5, 15), ipady=8)
        return entry

    def validar(self):
        try:
            with open("config.json", "r") as f:
                config = json.load(f)
            password = config.get("password", "1234")
        except (FileNotFoundError, json.JSONDecodeError):
            password = "1234"

        if self.ent_user.get() == "admin" and self.ent_pass.get() == password:
            self.callback_exito()
        else:
            messagebox.showerror("Error de Acceso", "Credenciales incorrectas. Intenta de nuevo.")