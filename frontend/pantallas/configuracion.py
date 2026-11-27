"""
Pantallas de Parámetros del sistema y Registro del beneficio Ley Caldera por año.
"""
from datetime import date
from tkinter import messagebox, ttk
import tkinter as tk

from frontend import api_cliente as api
from frontend.componentes import Formulario, Tabla, dinero

ANIO_DEFECTO = str(date.today().year + 1)

CAMPOS_PARAMETROS = [
    (None, "Reparto del fondo Ley Caldera (%)", "titulo"),
    ("porc_juntas", "Juntas (escuelas) %", "texto"),
    ("porc_instituciones", "Instituciones %", "texto"),
    ("porc_hogares", "Hogares %", "texto"),
    (None, "Hogares: bolsas (% del monto de hogares)", "titulo"),
    ("porc_bolsa_puntos", "Bolsa por puntos %", "texto"),
    ("porc_bolsa_disponibilidad", "Bolsa por disponibilidad %", "texto"),
    (None, "Hogares: % según puntos obtenidos (1% a 3%)", "titulo"),
    ("tabla_puntos.1", "1 punto %", "texto"),
    ("tabla_puntos.2", "2 puntos %", "texto"),
    ("tabla_puntos.3", "3 puntos %", "texto"),
    ("tabla_puntos.4", "4 puntos %", "texto"),
    ("tabla_puntos.5", "5 puntos %", "texto"),
    (None, "Hogares: % según disponibilidad (1% a 3%)", "titulo"),
    ("tabla_disponibilidad.temporal", "Temporal %", "texto"),
    ("tabla_disponibilidad.permanente", "Permanente %", "texto"),
    ("tabla_disponibilidad.ambas", "Ambas %", "texto"),
    (None, "Fechas límite (AAAA-MM-DD)", "titulo"),
    ("plan_fecha_inicio", "Planes de inversión: desde", "texto"),
    ("plan_fecha_fin", "Planes de inversión: hasta", "texto"),
    ("liq_fecha_inicio", "Informes de liquidación: desde", "texto"),
    ("liq_fecha_fin", "Informes de liquidación: hasta", "texto"),
]

CLAVES_PORCENTAJE = [c[0] for c in CAMPOS_PARAMETROS
                     if c[0] and (c[0].startswith("porc") or c[0].startswith("tabla"))]


def _leer_ruta(datos, clave):
    for p in clave.split("."):
        datos = datos.get(p) if isinstance(datos, dict) else None
    return datos


def _poner_ruta(datos, clave, valor):
    partes = clave.split(".")
    for p in partes[:-1]:
        datos = datos.setdefault(p, {})
    datos[partes[-1]] = valor


class PantallaParametros(ttk.Frame):
    def __init__(self, padre):
        super().__init__(padre, padding=8)
        ttk.Label(self, text="Parámetros del sistema", font=("Segoe UI", 13, "bold")).pack(anchor="w")
        ttk.Label(self, text="Los planes del año X se entregan durante el año X-1. "
                             "Los porcentajes se escriben como 15 = 15%.",
                  foreground="#555").pack(anchor="w")

        barra = ttk.Frame(self)
        barra.pack(fill="x", pady=6)
        ttk.Label(barra, text="Año del presupuesto:").pack(side="left")
        self.anio = ttk.Entry(barra, width=8)
        self.anio.insert(0, ANIO_DEFECTO)
        self.anio.pack(side="left", padx=4)
        ttk.Button(barra, text="Cargar", command=self.cargar).pack(side="left", padx=2)
        ttk.Button(barra, text="Guardar", command=self.guardar).pack(side="left", padx=2)

        self.form = Formulario(self, CAMPOS_PARAMETROS)
        self.form.pack(anchor="w", pady=4)
        self.tope = tk.BooleanVar(value=True)
        ttk.Checkbutton(self, text="No otorgar más de lo solicitado en el plan de inversión",
                        variable=self.tope).pack(anchor="w", pady=4)
        self.cargar()

    def cargar(self):
        try:
            p = api.get(f"/parametros/{self.anio.get().strip()}")
        except api.ErrorAPI as e:
            messagebox.showerror("Error", str(e))
            return
        vista = dict(p)
        for clave in CLAVES_PORCENTAJE:
            v = _leer_ruta(p, clave)
            if v is not None:
                _poner_ruta(vista, clave, f"{float(v) * 100:g}")
        self.form.cargar(vista)
        self.tope.set(bool(p.get("tope_monto_solicitado", True)))

    def guardar(self):
        datos = self.form.obtener()
        try:
            for clave in CLAVES_PORCENTAJE:
                _poner_ruta(datos, clave, float(_leer_ruta(datos, clave)) / 100)
        except (TypeError, ValueError):
            messagebox.showwarning("Revise", "Todos los porcentajes deben ser números.")
            return
        datos["tope_monto_solicitado"] = self.tope.get()
        try:
            api.put(f"/parametros/{self.anio.get().strip()}", datos)
        except api.ErrorAPI as e:
            messagebox.showwarning("No se pudo guardar", str(e))
            return
        messagebox.showinfo("Listo", "Parámetros guardados.")


class PantallaBeneficio(ttk.Frame):
    def __init__(self, padre):
        super().__init__(padre, padding=8)
        ttk.Label(self, text="Registro del beneficio Ley Caldera por año",
                  font=("Segoe UI", 13, "bold")).pack(anchor="w")
        ttk.Label(self, text="Monto que INCOP entrega a la Municipalidad de Puntarenas para repartir.",
                  foreground="#555").pack(anchor="w")

        self.form = Formulario(self, [
            ("anio", "Año del presupuesto", "texto"),
            ("monto", "Monto total (colones)", "texto"),
            ("fecha_registro", "Fecha de registro (AAAA-MM-DD)", "texto"),
            ("observacion", "Observación", "texto"),
        ])
        self.form.pack(anchor="w", pady=6)
        self.form.poner("anio", ANIO_DEFECTO)
        self.form.poner("fecha_registro", date.today().isoformat())

        botones = ttk.Frame(self)
        botones.pack(anchor="w")
        ttk.Button(botones, text="Guardar", command=self.guardar).pack(side="left", padx=2)
        ttk.Button(botones, text="Eliminar seleccionado", command=self.eliminar).pack(side="left", padx=2)

        self.tabla = Tabla(self, [("anio", "Año", 70, False), ("monto", "Monto", 160, True),
                                  ("fecha_registro", "Registrado", 100, False),
                                  ("fecha_proceso", "Distribuido el", 130, False),
                                  ("observacion", "Observación", 300, False)], alto=12)
        self.tabla.pack(fill="both", expand=True, pady=8)
        self.tabla.al_seleccionar(lambda f: f and self.form.cargar(f))
        self.refrescar()

    def refrescar(self):
        try:
            self.tabla.cargar(api.get("/beneficios"))
        except api.ErrorAPI as e:
            messagebox.showerror("Error", str(e))

    def guardar(self):
        try:
            api.post("/beneficios", self.form.obtener())
        except api.ErrorAPI as e:
            messagebox.showwarning("No se pudo guardar", str(e))
            return
        messagebox.showinfo("Listo", "Beneficio guardado.")
        self.refrescar()

    def eliminar(self):
        f = self.tabla.seleccionado()
        if not f:
            messagebox.showinfo("Eliminar", "Seleccione un año de la tabla.")
            return
        if messagebox.askyesno("Eliminar", f"¿Eliminar el beneficio del año {f['anio']} "
                                           f"({dinero(f['monto'])})?"):
            api.delete(f"/beneficios/{f['anio']}")
            self.refrescar()
