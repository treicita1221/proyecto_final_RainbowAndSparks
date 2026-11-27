"""
Ventana principal del sistema (Tkinter). Cada opción es una pestaña.
"""
import tkinter as tk
from tkinter import messagebox, ttk

from frontend import api_cliente as api
from frontend.pantallas.beneficiarios import PantallaBeneficiarios
from frontend.pantallas.configuracion import PantallaBeneficio, PantallaParametros
from frontend.pantallas.documentos import PantallaCargaExcel
from frontend.pantallas.procesos import (PantallaDistribucion, PantallaRechazados,
                                         PantallaReporteLiquidacion)


def main():
    raiz = tk.Tk()
    raiz.title("Municipalidad de Puntarenas - Control de fondos Ley Caldera #8461")
    raiz.geometry("1280x760")
    raiz.minsize(1000, 600)

    estilo = ttk.Style()
    if "clam" in estilo.theme_names():
        estilo.theme_use("clam")
    estilo.configure("Treeview", rowheight=22)
    estilo.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))

    encabezado = tk.Frame(raiz, bg="#1f4e79")
    encabezado.pack(fill="x")
    tk.Label(encabezado, text="  Ley Caldera #8461 - Distribución de fondos", bg="#1f4e79", fg="white",
             font=("Segoe UI", 14, "bold"), pady=8).pack(side="left")
    estado = tk.Label(encabezado, text="", bg="#1f4e79", fg="#cfe2f3", font=("Segoe UI", 9))
    estado.pack(side="right", padx=10)

    pestanas = ttk.Notebook(raiz)
    pestanas.pack(fill="both", expand=True)

    try:
        info = api.get("/estado")
        estado.config(text=f"API: {info['api']}   MongoDB: {info['mongodb']}")
    except api.ErrorAPI as e:
        estado.config(text="API desconectada")
        messagebox.showerror("Sin conexión", str(e))

    pantallas = [
        ("Juntas", lambda: PantallaBeneficiarios(pestanas, "junta", "Registro de Juntas (escuelas)")),
        ("Instituciones", lambda: PantallaBeneficiarios(pestanas, "institucion", "Registro de Instituciones")),
        ("Hogares", lambda: PantallaBeneficiarios(pestanas, "hogar", "Registro de Hogares (ancianos / infantes)")),
        ("Parámetros", lambda: PantallaParametros(pestanas)),
        ("Beneficio por año", lambda: PantallaBeneficio(pestanas)),
        ("Planes de inversión", lambda: PantallaCargaExcel(pestanas, "planes")),
        ("Liquidaciones", lambda: PantallaCargaExcel(pestanas, "liquidaciones")),
        ("Distribución", lambda: PantallaDistribucion(pestanas)),
        ("Rechazados", lambda: PantallaRechazados(pestanas)),
        ("Reporte liquidación", lambda: PantallaReporteLiquidacion(pestanas)),
    ]
    for titulo, crear in pantallas:
        pestanas.add(crear(), text=f"  {titulo}  ")

    raiz.mainloop()


if __name__ == "__main__":
    main()
