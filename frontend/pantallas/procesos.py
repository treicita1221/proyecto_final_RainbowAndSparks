"""
Pantallas de procesos y consultas:
    - Distribución de fondos (salida en pantalla por tipo de beneficiario)
    - Beneficiarios rechazados (por qué no aplican)
    - Reporte de liquidación (Solicitado / Otorgado / Aplicado / Sin usar)
"""
from datetime import date
from tkinter import messagebox, ttk

from frontend import api_cliente as api
from frontend.componentes import MarcoScroll, Tabla, dinero

NOMBRES = {"junta": "Juntas", "institucion": "Instituciones", "hogar": "Hogares"}
ANIO_DEFECTO = str(date.today().year + 1)


def barra_anio(padre, botones):
    barra = ttk.Frame(padre)
    barra.pack(fill="x", pady=6)
    ttk.Label(barra, text="Año del presupuesto:").pack(side="left")
    anio = ttk.Entry(barra, width=8)
    anio.insert(0, ANIO_DEFECTO)
    anio.pack(side="left", padx=4)
    for texto, cmd in botones:
        ttk.Button(barra, text=texto, command=cmd).pack(side="left", padx=2)
    return anio


class PantallaDistribucion(ttk.Frame):
    def __init__(self, padre):
        super().__init__(padre, padding=8)
        ttk.Label(self, text="Proceso de distribución de fondos municipales",
                  font=("Segoe UI", 13, "bold")).pack(anchor="w")
        self.anio = barra_anio(self, [("Ejecutar distribución", self.ejecutar),
                                      ("Ver última guardada", self.ver)])
        self.lbl_total = ttk.Label(self, text="", font=("Segoe UI", 10, "bold"))
        self.lbl_total.pack(anchor="w")
        ttk.Label(self, text="Doble clic sobre un beneficiario para ver cómo se calculó su monto.",
                  foreground="#555").pack(anchor="w")

        marco = MarcoScroll(self)
        marco.pack(fill="both", expand=True, pady=4)
        self.tablas, self.resumenes = {}, {}
        for tipo, nombre in NOMBRES.items():
            caja = ttk.LabelFrame(marco.interior, text=f" Tipo de beneficiario: {nombre} ", padding=6)
            caja.pack(fill="x", padx=4, pady=6)
            t = Tabla(caja, [("nombre", "Beneficiario", 380, False),
                             ("solicitado", "Monto solicitado", 170, True),
                             ("otorgado", "Monto otorgado", 170, True)], alto=6)
            t.pack(fill="x")
            t.al_doble_clic(self.ver_detalle)
            r = ttk.Label(caja, text="", foreground="#1f4e79")
            r.pack(anchor="w", pady=(4, 0))
            self.tablas[tipo], self.resumenes[tipo] = t, r

    def ejecutar(self):
        anio = self.anio.get().strip()
        if not messagebox.askyesno("Distribución", f"¿Ejecutar la distribución del año {anio}?\n"
                                                   "Si ya existía, se reemplaza."):
            return
        try:
            datos = api.post(f"/distribucion/{anio}")
        except api.ErrorAPI as e:
            messagebox.showwarning("No se pudo distribuir", str(e))
            return
        self.mostrar(datos)
        if datos.get("rechazados"):
            messagebox.showinfo("Distribución lista",
                                f"Listo. {len(datos['rechazados'])} beneficiario(s) no participaron. "
                                "Vea la pestaña 'Rechazados'.")

    def ver(self):
        try:
            self.mostrar(api.get(f"/distribucion/{self.anio.get().strip()}"))
        except api.ErrorAPI as e:
            messagebox.showerror("Error", str(e))

    def mostrar(self, datos):
        self.lbl_total.config(text=f"Fondo Ley Caldera {datos.get('anio')}: ¢{dinero(datos.get('monto_total', 0))}"
                                   f"     Procesado: {datos.get('fecha_proceso', '-')}")
        resumen = datos.get("resumen", {})
        for tipo, tabla in self.tablas.items():
            filas = [f for f in datos.get("distribucion", []) if f["tipo"] == tipo]
            total = {"nombre": "TOTAL",
                     "solicitado": sum(f["solicitado"] for f in filas),
                     "otorgado": sum(f["otorgado"] for f in filas)}
            tabla.cargar(filas, total if filas else None)
            r = resumen.get(tipo, {})
            texto = (f"Bolsa del tipo: ¢{dinero(r.get('bolsa', 0))}   |   Participantes: {r.get('participantes', 0)}"
                     f"   |   Sin asignar: ¢{dinero(r.get('sin_asignar', 0))}")
            if tipo == "junta" and r:
                texto += f"   |   Promedio por estudiante: ¢{dinero(r.get('promedio_por_estudiante', 0))}"
            if tipo == "hogar" and r:
                texto += f"   |   Por persona atendida: ¢{dinero(r.get('factor_por_persona', 0))}"
            self.resumenes[tipo].config(text=texto)

    def ver_detalle(self, fila):
        if not fila:
            return
        lineas = [f"{fila['codigo']} - {fila['nombre']}", ""]
        for clave, valor in (fila.get("detalle") or {}).items():
            if isinstance(valor, float) and ("porc" in clave):
                valor = f"{valor * 100:g}%"
            elif isinstance(valor, (int, float)) and ("monto" in clave or "promedio" in clave):
                valor = "¢" + dinero(valor)
            lineas.append(f"{clave.replace('_', ' ').capitalize()}: {valor}")
        lineas += ["", f"Calculado: ¢{dinero(fila['calculado'])}",
                   f"Solicitado: ¢{dinero(fila['solicitado'])}",
                   f"Otorgado: ¢{dinero(fila['otorgado'])}",
                   f"Depósito: {fila.get('banco', '')} {fila.get('cuenta_corriente', '')}"]
        messagebox.showinfo("Detalle del cálculo", "\n".join(lineas))


class PantallaRechazados(ttk.Frame):
    def __init__(self, padre):
        super().__init__(padre, padding=8)
        ttk.Label(self, text="Beneficiarios que NO aplican para la distribución",
                  font=("Segoe UI", 13, "bold")).pack(anchor="w")
        self.anio = barra_anio(self, [("Consultar", self.consultar)])
        self.tabla = Tabla(self, [("codigo", "Código", 75, False), ("nombre", "Nombre", 250, False),
                                  ("tipo_txt", "Tipo", 100, False),
                                  ("motivos", "Motivo del rechazo", 750, False)], alto=22)
        self.tabla.pack(fill="both", expand=True)
        self.tabla.al_doble_clic(lambda f: f and messagebox.showinfo(
            f["nombre"], "\n\n".join(f["motivos"])))

    def consultar(self):
        try:
            filas = api.get(f"/rechazados/{self.anio.get().strip()}")
        except api.ErrorAPI as e:
            messagebox.showerror("Error", str(e))
            return
        for f in filas:
            f["tipo_txt"] = NOMBRES.get(f["tipo"], f["tipo"])
        self.tabla.cargar(filas)
        if not filas:
            messagebox.showinfo("Rechazados", "Todos los beneficiarios cumplen. ¡Nadie fue rechazado!")


class PantallaReporteLiquidacion(ttk.Frame):
    def __init__(self, padre):
        super().__init__(padre, padding=8)
        ttk.Label(self, text="Reporte de liquidación de fondos",
                  font=("Segoe UI", 13, "bold")).pack(anchor="w")
        self.anio = barra_anio(self, [("Consultar", self.consultar)])
        marco = MarcoScroll(self)
        marco.pack(fill="both", expand=True)
        self.tablas = {}
        for tipo, nombre in NOMBRES.items():
            caja = ttk.LabelFrame(marco.interior, text=f" Tipo de beneficiario: {nombre} ", padding=6)
            caja.pack(fill="x", padx=4, pady=6)
            t = Tabla(caja, [("nombre", "Beneficiario", 300, False),
                             ("solicitado", "Solicitado", 140, True),
                             ("otorgado", "Otorgado", 140, True),
                             ("aplicado", "Aplicado", 140, True),
                             ("sin_usar", "Sin usar", 140, True),
                             ("liq_txt", "¿Liquidó?", 80, False)], alto=6)
            t.pack(fill="x")
            self.tablas[tipo] = t

    def consultar(self):
        try:
            filas = api.get(f"/reporte-liquidacion/{self.anio.get().strip()}")
        except api.ErrorAPI as e:
            messagebox.showerror("Error", str(e))
            return
        if not filas:
            messagebox.showinfo("Reporte", "No hay distribución guardada para ese año. "
                                           "Ejecute primero la distribución.")
        for f in filas:
            f["liq_txt"] = "Sí" if f["presento_liquidacion"] else "No"
        for tipo, tabla in self.tablas.items():
            grupo = [f for f in filas if f["tipo"] == tipo]
            total = {"nombre": "TOTAL"}
            for c in ("solicitado", "otorgado", "aplicado", "sin_usar"):
                total[c] = sum(f[c] for f in grupo)
            tabla.cargar(grupo, total if grupo else None)
