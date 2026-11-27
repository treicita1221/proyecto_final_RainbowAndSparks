"""
Pantallas de Registro de Juntas, Instituciones y Hogares.
Las tres usan la misma clase, solo cambian los campos.
"""
from tkinter import messagebox, ttk

from frontend import api_cliente as api
from frontend.componentes import Formulario, MarcoScroll, Tabla

DISTRITOS = ["Puntarenas", "Pitahaya", "Chomes", "Lepanto", "Paquera", "Manzanillo",
             "Guacimal", "Barranca", "Isla del Coco", "Cóbano", "Chacarita", "Chira",
             "Acapulco", "El Roble", "Arancibia"]
BANCOS = ["Banco Nacional", "Banco de Costa Rica", "Banco Popular", "BAC Credomatic",
          "Davivienda", "Scotiabank", "Promerica", "Lafise", "BCT", "Coopenae"]


def persona(prefijo, titulo):
    return [
        (None, titulo, "titulo"),
        (f"{prefijo}.nombre", "Nombre completo", "texto"),
        (f"{prefijo}.cedula", "Cédula", "texto"),
        (f"{prefijo}.telefono", "Teléfono", "texto"),
        (f"{prefijo}.correo", "Correo", "texto"),
    ]


COMUNES = [
    (None, "Datos generales", "titulo"),
    ("codigo", "Código (vacío = automático)", "texto"),
    ("nombre", "Nombre", "texto"),
    ("cedula_juridica", "Cédula jurídica", "texto"),
    ("personeria_vence", "Vence personería (AAAA-MM-DD)", "texto"),
    ("distrito", "Distrito", "combo", DISTRITOS),
    ("ubicacion", "Ubicación (dirección)", "texto"),
    ("telefonos", "Teléfonos (separe con coma)", "lista"),
    ("correos", "Correos (separe con coma)", "lista"),
    (None, "Depósito bancario", "titulo"),
    ("banco", "Banco", "combo", BANCOS),
    ("cuenta_corriente", "Cuenta corriente / IBAN", "texto"),
]

CAMPOS = {
    "junta": COMUNES + persona("director", "Director(a) de la escuela") + [
        (None, "Matrícula", "titulo"),
        ("anio_matricula", "Año de la matrícula", "texto"),
        ("alumnos_matriculados", "Alumnos matriculados", "texto"),
    ],
    "institucion": COMUNES + [
        (None, "Datos de la institución", "titulo"),
        ("funciones", "Funciones que realiza", "multilinea"),
        ("porcentaje", "% por ley (ej: 2 o 1.5)", "texto"),
    ] + persona("presidente", "Presidente (consejo directivo)")
      + persona("tesorero", "Tesorero (consejo directivo)"),
    "hogar": COMUNES + [
        (None, "Datos del hogar", "titulo"),
        ("poblacion", "Atiende a", "combo", ["ancianos", "infantes", "ambos"]),
        ("tipo_atencion", "Tipo de atención", "combo", ["temporal", "permanente", "ambas"]),
        ("puntos", "Puntos (1 a 5)", "combo", ["1", "2", "3", "4", "5"]),
        ("horario", "Horario de atención", "texto"),
        ("poblacion_anual", "Población anual atendida", "texto"),
    ] + persona("presidente", "Presidente (junta directiva)")
      + persona("tesorero", "Tesorero (junta directiva)"),
}

COLUMNAS_EXTRA = {
    "junta": [("alumnos_matriculados", "Alumnos", 70, False),
              ("director_nombre", "Director", 160, False)],
    "institucion": [("porcentaje_txt", "% ley", 60, False),
                    ("presidente_nombre", "Presidente", 160, False)],
    "hogar": [("puntos", "Puntos", 55, False), ("tipo_atencion", "Atención", 85, False),
              ("poblacion_anual", "Atendidos", 75, False)],
}


class PantallaBeneficiarios(ttk.Frame):
    def __init__(self, padre, tipo, titulo):
        super().__init__(padre, padding=8)
        self.tipo = tipo
        self.codigo_actual = None

        ttk.Label(self, text=titulo, font=("Segoe UI", 13, "bold")).pack(anchor="w")
        cuerpo = ttk.Frame(self)
        cuerpo.pack(fill="both", expand=True, pady=6)

        # Lado izquierdo: formulario con scroll
        izquierda = ttk.Frame(cuerpo)
        izquierda.pack(side="left", fill="y")
        marco = MarcoScroll(izquierda, ancho=440)
        marco.pack(fill="both", expand=True)
        self.form = Formulario(marco.interior, CAMPOS[tipo])
        self.form.pack(fill="x", padx=4)

        botones = ttk.Frame(izquierda)
        botones.pack(fill="x", pady=6)
        ttk.Button(botones, text="Nuevo", command=self.nuevo).pack(side="left", padx=2)
        ttk.Button(botones, text="Guardar", command=self.guardar).pack(side="left", padx=2)
        ttk.Button(botones, text="Eliminar", command=self.eliminar).pack(side="left", padx=2)
        ttk.Button(botones, text="Refrescar", command=self.refrescar).pack(side="left", padx=2)

        # Lado derecho: tabla
        columnas = [("codigo", "Código", 75, False), ("nombre", "Nombre", 230, False),
                    ("distrito", "Distrito", 95, False),
                    ("personeria_vence", "Vence personería", 105, False),
                    ("banco", "Banco", 120, False)] + COLUMNAS_EXTRA[tipo]
        self.tabla = Tabla(cuerpo, columnas, alto=22)
        self.tabla.pack(side="left", fill="both", expand=True, padx=(10, 0))
        self.tabla.al_seleccionar(self.seleccionar)

        self.refrescar()

    # ---------------------------------------------------------------
    def refrescar(self):
        try:
            datos = api.get("/beneficiarios", tipo=self.tipo)
        except api.ErrorAPI as e:
            messagebox.showerror("Error", str(e))
            return
        for d in datos:
            d["director_nombre"] = (d.get("director") or {}).get("nombre", "")
            d["presidente_nombre"] = (d.get("presidente") or {}).get("nombre", "")
            if "porcentaje" in d:
                d["porcentaje_txt"] = f"{float(d['porcentaje']) * 100:g}%"
        self.tabla.cargar(datos)

    def seleccionar(self, fila):
        if not fila:
            return
        fila = dict(fila)
        if self.tipo == "institucion" and fila.get("porcentaje") not in (None, ""):
            fila["porcentaje"] = f"{float(fila['porcentaje']) * 100:g}"
        self.form.cargar(fila)
        self.codigo_actual = fila["codigo"]

    def nuevo(self):
        self.form.limpiar()
        self.codigo_actual = None

    def guardar(self):
        datos = self.form.obtener()
        datos["tipo"] = self.tipo
        if self.tipo == "institucion":
            try:
                datos["porcentaje"] = float(datos.get("porcentaje") or 0) / 100
            except ValueError:
                messagebox.showwarning("Revise", "El porcentaje debe ser un número (ej: 2 o 1.5).")
                return
        try:
            if self.codigo_actual:
                api.put(f"/beneficiarios/{self.codigo_actual}", datos)
                messagebox.showinfo("Listo", "Cambios guardados.")
            else:
                nuevo = api.post("/beneficiarios", datos)
                self.codigo_actual = nuevo["codigo"]
                self.form.poner("codigo", nuevo["codigo"])
                messagebox.showinfo("Listo", f"Registrado con el código {nuevo['codigo']}.")
        except api.ErrorAPI as e:
            messagebox.showwarning("No se pudo guardar", str(e))
            return
        self.refrescar()

    def eliminar(self):
        if not self.codigo_actual:
            messagebox.showinfo("Eliminar", "Primero seleccione uno de la tabla.")
            return
        if not messagebox.askyesno("Eliminar", f"¿Seguro que desea eliminar {self.codigo_actual}?"):
            return
        try:
            api.delete(f"/beneficiarios/{self.codigo_actual}")
        except api.ErrorAPI as e:
            messagebox.showerror("Error", str(e))
            return
        self.nuevo()
        self.refrescar()
