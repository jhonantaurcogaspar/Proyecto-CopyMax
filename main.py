import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
import sys
import database
# Importamos los módulos aquí para evitar bloqueos
import modulos 
from login import LoginVentana
import threading
import urllib.request
import webbrowser
import json
import os
import shutil
from datetime import datetime

class AppCopyMax:
    def __init__(self):
        print("Iniciando sistema...") # Esto saldrá en tu terminal
        self.root = tk.Tk()
        database.iniciar_db()
        print("Base de datos lista.")

        self.CURRENT_VERSION = "1.0.7" # Actualiza esto cada vez que compiles una nueva versión
        self.GITHUB_REPO = "jhonantaurcogaspar/Proyecto-CopyMax"
        self.API_URL = f"https://api.github.com/repos/{self.GITHUB_REPO}/releases/latest"

        self.configurar_ventana_login()
        self.lanzar_login()
        print("Ventana de login lanzada.")

        # Inicia la verificación de actualizaciones en segundo plano para no bloquear la UI
        update_thread = threading.Thread(target=self.check_for_updates, daemon=True)
        update_thread.start()

        # Manejar el cierre de la ventana
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        self.root.mainloop()

    def configurar_ventana_login(self):
        self.root.title("COPYMAX | Acceso")
        ancho, alto = 450, 650
        x = (self.root.winfo_screenwidth() // 2) - (ancho // 2)
        y = (self.root.winfo_screenheight() // 2) - (alto // 2)
        self.root.geometry(f"{ancho}x{alto}+{x}+{y}")
        self.root.resizable(False, False)

    def lanzar_login(self):
        self.login = LoginVentana(self.root, self.abrir_dashboard)

    def abrir_dashboard(self):
        for widget in self.root.winfo_children():
            widget.destroy()

        self.root.title("COPYMAX | Sistema de Gestión")
        self.root.resizable(True, True)

        # Intentar cargar la geometría y el estado desde el archivo de configuración
        try:
            with open("config.json", "r") as f:
                config = json.load(f)
                state = config.get("state")
                if state == 'zoomed':
                    self.root.state('zoomed')
                else:
                    geometry = config.get("geometry")
                    if geometry and '+' in geometry and 'x' in geometry:
                        self.root.geometry(geometry)
                    else:
                        self.root.state('zoomed')  # Fallback si la geometría es inválida
        except (FileNotFoundError, json.JSONDecodeError):
            self.root.state('zoomed')  # Fallback si el archivo no existe o está corrupto

        # Header
        header = tk.Frame(self.root, bg="#1F2937", pady=10)
        header.pack(fill="x")
        tk.Label(header, text=f"COPYMAX MALA v{self.CURRENT_VERSION}", fg="white", bg="#1F2937", font=("Arial", 12, "bold")).pack()

        # Pestañas
        tabs = ttk.Notebook(self.root)
        tabs.pack(expand=True, fill="both")

        # Añadimos las pestañas desde el archivo modulos
        tabs.add(modulos.ModuloVentas(tabs), text=" 🛒 VENTAS ")
        tabs.add(modulos.ModuloProforma(tabs), text=" 🧾 PROFORMA ")
        tabs.add(modulos.ModuloTaller(tabs), text=" 🔧 TALLER ")
        tabs.add(modulos.ModuloInventario(tabs), text=" 📦 INVENTARIO ")
        tabs.add(modulos.ModuloAjustes(tabs, self), text=" ⚙️ AJUSTES ")

        # Botón Salir
        bottom_frame = tk.Frame(self.root)
        bottom_frame.pack(fill="x", pady=10, padx=10)

        tk.Button(bottom_frame, text="💾 CREAR COPIA DE SEGURIDAD", command=self.crear_backup_db, 
                  bg="#0EA5E9", fg="white", font=("Inter", 9, "bold"), pady=5).pack(side="left", padx=(0, 5))
        tk.Button(bottom_frame, text="🔄 RESTAURAR COPIA DE SEGURIDAD", command=self.restaurar_backup_db,
                  bg="#F59E0B", fg="white", font=("Inter", 9, "bold"), pady=5).pack(side="left", padx=5)
        tk.Button(bottom_frame, text="🔑 CAMBIAR CONTRASEÑA", command=self.cambiar_contrasena,
                  bg="#8B5CF6", fg="white", font=("Inter", 9, "bold"), pady=5).pack(side="left", padx=5)
        tk.Button(bottom_frame, text="SALIR COMPLETAMENTE", command=self.on_closing, 
                  bg="#EF4444", fg="white", font=("Inter", 9, "bold"), pady=5).pack(side="right")

    def on_closing(self):
        """Guarda la geometría y el estado de la ventana antes de cerrar."""
        # Solo guardar si estamos en la ventana principal (que es redimensionable)
        if self.root.winfo_exists() and self.root.resizable()[0]:
            # No guardar la geometría si la ventana está minimizada
            if self.root.state() != 'iconic':
                config = {
                    "geometry": self.root.geometry(),
                    "state": self.root.state()
                }
                try:
                    with open("config.json", "w") as f:
                        json.dump(config, f, indent=4)
                except Exception as e:
                    print(f"Error al guardar la configuración: {e}")
        self.root.destroy()

    def check_for_updates(self, manual_check=False):
        """Verifica si hay una nueva versión usando la API de GitHub Releases."""
        try:
            # 1. Obtener datos de la última release desde la API de GitHub
            response = urllib.request.urlopen(self.API_URL, timeout=10)
            release_data = json.loads(response.read().decode('utf-8'))

            # 2. Extraer la versión y la URL de descarga del .exe
            latest_version_tag = release_data.get("tag_name", "").lstrip('v') # "v1.0.1" -> "1.0.1"

            if not release_data.get('assets'):
                if manual_check:
                    messagebox.showwarning("Error de Release", "La última release no contiene archivos (assets) para descargar.", parent=self.root)
                return

            # Buscar el instalador (.exe) en los assets de la release
            download_url = None
            for asset in release_data.get('assets', []):
                asset_name = asset.get('name', '').lower()
                if asset_name.startswith('setup_') and asset_name.endswith('.exe'):
                    download_url = asset.get('browser_download_url')
                    break

            if not download_url:
                if manual_check:
                    messagebox.showwarning("Error de Release", "La última release no contiene un archivo de instalación (Setup_...exe).", parent=self.root)
                return

            # 3. Comparar versiones de forma segura
            try:
                current_v = tuple(map(int, self.CURRENT_VERSION.split('.')))
                latest_v = tuple(map(int, latest_version_tag.split('.')))
            except ValueError:
                if manual_check:
                    messagebox.showerror("Error de Versión", f"El formato de la versión remota ('{latest_version_tag}') es inválido.", parent=self.root)
                return

            # 4. Informar al usuario si hay una nueva versión
            if latest_v > current_v:
                if messagebox.askyesno("Nueva Versión Disponible",
                                       f"¡Hay una nueva versión ({latest_version_tag}) disponible para descargar!\n"
                                       f"Usted tiene la versión {self.CURRENT_VERSION}.\n\n"
                                       "¿Desea descargar y actualizar automáticamente ahora?\n\n"
                                       "(La aplicación se cerrará y se reiniciará sola)"):
                    self._perform_update(download_url)
            elif manual_check:
                messagebox.showinfo("Sin Actualizaciones", f"¡Excelente! Ya tiene la última versión ({self.CURRENT_VERSION}).", parent=self.root)

        except Exception as e:
            if manual_check:
                messagebox.showerror("Error de Conexión", f"No se pudo verificar la versión (es posible que no haya conexión a internet).\n\nError: {e}", parent=self.root)
            else:
                # No mostrar error si es una verificación automática en segundo plano
                print(f"No se pudo verificar la versión (esto es normal si no hay internet): {e}")

    def _perform_update(self, download_url):
        """Descarga y ejecuta el instalador de la nueva versión."""
        try:
            # 1. Definir ruta de descarga para el nuevo instalador en la carpeta temporal del sistema
            temp_dir = os.environ.get("TEMP", os.path.dirname(sys.executable))
            new_installer_path = os.path.join(temp_dir, "Setup_CopyMax_new.exe")

            # 2. Informar al usuario y descargar el nuevo instalador
            messagebox.showinfo(
                "Actualización en Progreso",
                "Se está descargando el instalador de la nueva versión.\n\n"
                "La aplicación se cerrará y se iniciará el actualizador. "
                "Por favor, siga las instrucciones que aparezcan en pantalla.",
                parent=self.root
            )
            urllib.request.urlretrieve(download_url, new_installer_path)

            # 3. Ejecutar el instalador y cerrar la aplicación actual.
            # El instalador se encargará de desinstalar la versión vieja y poner la nueva.
            # Usamos /SILENT para que intente hacerlo con la mínima intervención del usuario.
            os.startfile(new_installer_path, arguments='/SILENT')
            self.root.destroy()
        except Exception as e:
            messagebox.showerror("Error de Actualización", f"No se pudo completar la actualización automática.\n\nError: {e}\n\nPuede intentar descargar el instalador manualmente desde GitHub.", parent=self.root)

    def restaurar_backup_db(self):
        """Restaura la base de datos desde un archivo de copia de seguridad y reinicia la app."""
        password = simpledialog.askstring("Autenticación Requerida", 
                                          "Esta es una acción delicada. Por favor, ingrese la contraseña de administrador:", 
                                          show='*', parent=self.root)

        try:
            with open("config.json", "r") as f:
                config = json.load(f)
            correct_password = config.get("password", "1234")
        except (FileNotFoundError, json.JSONDecodeError):
            correct_password = "1234"

        if password != correct_password:
            if password is not None: # Si el usuario no presionó "Cancelar"
                messagebox.showerror("Acceso Denegado", "La contraseña es incorrecta.")
            return

        if not messagebox.askyesno(
            "ADVERTENCIA MUY IMPORTANTE",
            "Esta acción reemplazará TODOS los datos actuales (ventas, inventario, taller) con los datos de la copia de seguridad.\n\n"
            "ESTA ACCIÓN NO SE PUEDE DESHACER.\n\n"
            "¿Está seguro de que desea continuar?",
            icon='warning'
        ):
            return

        if not messagebox.askyesno(
            "CONFIRMACIÓN FINAL",
            "Última oportunidad. ¿Realmente desea sobrescribir la base de datos actual y reiniciar la aplicación?",
            icon='error'
        ):
            return

        try:
            backup_path = filedialog.askopenfilename(
                title="Seleccionar archivo de copia de seguridad para restaurar",
                filetypes=[("Archivos de Base de Datos", "*.db"), ("Todos los archivos", "*.*")]
            )

            if not backup_path:
                return

            current_db_path = "copymax_data.db"
            shutil.copy2(backup_path, current_db_path)
            
            messagebox.showinfo("Restauración Completa", "La base de datos ha sido restaurada.\n\nLa aplicación se reiniciará ahora para aplicar los cambios.")

            # --- Lógica de reinicio robusta para evitar errores de entorno ---
            executable_path = sys.executable
            executable_dir = os.path.dirname(executable_path)
            current_exe_filename = os.path.basename(executable_path)

            # Crear un script .bat para reiniciar de forma segura
            restart_script_content = f'''
@echo off
title Reiniciando CopyMax...
echo.
echo  La aplicacion se esta reiniciando, por favor espere...
echo.
:: Espera 2 segundos para que el programa principal se cierre
ping 127.0.0.1 -n 3 > nul
:: Inicia la aplicacion de nuevo
start "" "{current_exe_filename}"
:: Borra este script
del "%~f0"
'''
            script_path = os.path.join(executable_dir, "restart.bat")
            with open(script_path, "w", encoding="utf-8") as f: f.write(restart_script_content)
            os.startfile(script_path)
            self.root.destroy()
        except Exception as e:
            messagebox.showerror("Error al restaurar", f"Ocurrió un error inesperado:\n{e}")

    def cambiar_contrasena(self):
        """Permite al administrador cambiar su contraseña."""
        try:
            with open("config.json", "r") as f:
                config = json.load(f)
            current_password = config.get("password", "1234")
        except (FileNotFoundError, json.JSONDecodeError):
            config = {}
            current_password = "1234"

        old_pass_input = simpledialog.askstring("Verificación", "Ingrese su contraseña actual:", show='*', parent=self.root)
        if old_pass_input != current_password:
            if old_pass_input is not None:
                messagebox.showerror("Error", "La contraseña actual es incorrecta.")
            return

        new_pass = simpledialog.askstring("Nueva Contraseña", "Ingrese la nueva contraseña:", show='*', parent=self.root)
        if not new_pass or len(new_pass) < 4:
            messagebox.showwarning("Contraseña Débil", "La contraseña no puede estar vacía y debe tener al menos 4 caracteres.")
            return

        confirm_pass = simpledialog.askstring("Confirmar Contraseña", "Confirme la nueva contraseña:", show='*', parent=self.root)
        if new_pass != confirm_pass:
            messagebox.showerror("Error", "Las contraseñas no coinciden.")
            return

        config["password"] = new_pass
        
        try:
            with open("config.json", "w") as f:
                json.dump(config, f, indent=4)
            messagebox.showinfo("Éxito", "La contraseña ha sido cambiada correctamente.")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo guardar la nueva contraseña: {e}")

    def crear_backup_db(self):
        """Crea una copia del archivo de la base de datos en una ubicación seleccionada por el usuario."""
        source_path = "copymax_data.db"
        if not os.path.exists(source_path):
            messagebox.showerror("Error", "No se encontró el archivo de la base de datos 'copymax_data.db'.")
            return

        try:
            backup_filename = f"backup_copymax_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.db"
            destination_path = filedialog.asksaveasfilename(
                title="Guardar copia de seguridad como...",
                initialfile=backup_filename,
                defaultextension=".db",
                filetypes=[("Archivos de Base de Datos", "*.db"), ("Todos los archivos", "*.*")]
            )

            if destination_path:
                shutil.copy2(source_path, destination_path)
                messagebox.showinfo("Éxito", f"Copia de seguridad creada exitosamente en:\n{destination_path}")
        except Exception as e:
            messagebox.showerror("Error al crear copia de seguridad", f"Ocurrió un error inesperado:\n{e}")

if __name__ == "__main__":
    app = AppCopyMax()