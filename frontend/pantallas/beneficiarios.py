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
    ("cedula_juridica", "Cédula jurídica (3-101-123456)", "texto"),
    ("personeria_vence", "Vence personería (AAAA-MM-DD)", "texto"),
    ("distrito", "Distrito", "opcion", DISTRITOS),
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
        ("poblacion", "Atiende a", "opcion", ["ancianos", "infantes", "ambos"]),
        ("tipo_atencion", "Tipo de atención", "opcion", ["temporal", "permanente", "ambas"]),
        ("puntos", "Puntos (1 a 5)", "opcion", ["1", "2", "3", "4", "5"]),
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

MODO_NUEVO = {"junta": "Nueva junta", "institucion": "Nueva institución", "hogar": "Nuevo hogar"}


class PantallaBeneficiarios(ttk.Frame):
    def __init__(self, padre, tipo, titulo):
        super().__init__(padre, padding=8)
        self.tipo = tipo
        self.codigo_actual = None
        self.nombre_actual = ""

        arriba = ttk.Frame(self)
        arriba.pack(fill="x")
        ttk.Label(arriba, text=titulo, font=("Segoe UI", 13, "bold")).pack(side="left")
        self.modo = ttk.Label(arriba, text="", font=("Segoe UI", 10, "bold"))
        self.modo.pack(side="right")

        cuerpo = ttk.Frame(self)
        cuerpo.pack(fill="both", expand=True, pady=6)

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

        derecha = ttk.Frame(cuerpo)
        derecha.pack(side="left", fill="both", expand=True, padx=(10, 0))

        barra = ttk.Frame(derecha)
        barra.pack(fill="x", pady=(0, 4))
        ttk.Label(barra, text="Buscar (código, nombre o cédula):").pack(side="left")
        self.buscar = ttk.Entry(barra, width=26)
        self.buscar.pack(side="left", padx=4)
        self.buscar.bind("<Return>", lambda e: self.refrescar())
        ttk.Button(barra, text="Buscar", command=self.refrescar).pack(side="left", padx=2)
        ttk.Button(barra, text="Ver todos", command=self.ver_todos).pack(side="left", padx=2)

        columnas = [("codigo", "Código", 75, False), ("nombre", "Nombre", 215, False),
                    ("cedula_juridica", "Cédula jurídica", 100, False),
                    ("distrito", "Distrito", 95, False),
                    ("personeria_vence", "Vence personería", 105, False),
                    ("banco", "Banco", 115, False)] + COLUMNAS_EXTRA[tipo]
        self.tabla = Tabla(derecha, columnas, alto=22)
        self.tabla.pack(fill="both", expand=True)
        self.tabla.al_seleccionar(self.seleccionar)
        self.total = ttk.Label(derecha, text="", font=("Segoe UI", 9, "bold"))
        self.total.pack(anchor="w", pady=(4, 0))

        self.nuevo()
        self.refrescar()

    def refrescar(self):
        texto = self.buscar.get().strip()
        try:
            datos = api.get("/beneficiarios", tipo=self.tipo, buscar=texto or None)
        except api.ErrorAPI as e:
            messagebox.showerror("Error", str(e))
            return
        for d in datos:
            d["director_nombre"] = (d.get("director") or {}).get("nombre", "")
            d["presidente_nombre"] = (d.get("presidente") or {}).get("nombre", "")
            if d.get("porcentaje") not in (None, ""):
                d["porcentaje_txt"] = f"{float(d['porcentaje']) * 100:g}%"
        self.tabla.cargar(datos)
        if texto:
            self.total.config(text=f"{len(datos)} encontrado(s) con '{texto}'")
        else:
            self.total.config(text=f"Total registrados: {len(datos)}")

    def ver_todos(self):
        self.buscar.delete(0, "end")
        self.refrescar()

    def seleccionar(self, fila):
        if not fila:
            return
        fila = dict(fila)
        if self.tipo == "institucion" and fila.get("porcentaje") not in (None, ""):
            fila["porcentaje"] = f"{float(fila['porcentaje']) * 100:g}"
        self.form.cargar(fila)
        self.form.bloquear("codigo")
        self.codigo_actual = fila["codigo"]
        self.nombre_actual = fila.get("nombre", "")
        self.modo.config(text=f"Editando {self.codigo_actual}", foreground="#b45f06")

    def nuevo(self):
        self.form.bloquear("codigo", False)
        self.form.limpiar()
        self.codigo_actual = None
        self.nombre_actual = ""
        self.modo.config(text=MODO_NUEVO[self.tipo], foreground="#38761d")
        seleccion = self.tabla.arbol.selection()
        if seleccion:
            self.tabla.arbol.selection_remove(*seleccion)
        self.form.enfocar("nombre")

    def guardar(self):
        datos = self.form.obtener()
        datos["tipo"] = self.tipo
        if self.tipo == "institucion":
            try:
                datos["porcentaje"] = float((datos.get("porcentaje") or "0").replace(",", ".")) / 100
            except ValueError:
                messagebox.showwarning("Revise", "El porcentaje debe ser un número (ej: 2 o 1.5).")
                return
        try:
            if self.codigo_actual:
                api.put(f"/beneficiarios/{self.codigo_actual}", datos)
                messagebox.showinfo("Listo", f"Cambios guardados en {self.codigo_actual}.")
            else:
                nuevo = api.post("/beneficiarios", datos)
                self.codigo_actual = nuevo["codigo"]
                messagebox.showinfo("Listo", f"Registrado con el código {nuevo['codigo']}.")
        except api.ErrorAPI as e:
            messagebox.showwarning("No se pudo guardar", str(e))
            return
        codigo = self.codigo_actual
        self.buscar.delete(0, "end")
        self.refrescar()
        if not self.tabla.seleccionar_clave("codigo", codigo):
            self.nuevo()

    def eliminar(self):
        if not self.codigo_actual:
            messagebox.showinfo("Eliminar", "Primero seleccione uno de la tabla.")
            return
        if not messagebox.askyesno("Eliminar",
                                   f"¿Seguro que desea eliminar {self.codigo_actual} - {self.nombre_actual}?"):
            return
        try:
            api.delete(f"/beneficiarios/{self.codigo_actual}")
        except api.ErrorAPI as e:
            messagebox.showerror("No se pudo eliminar", str(e))
            return
        messagebox.showinfo("Listo", f"{self.codigo_actual} eliminado.")
        self.nuevo()
        self.refrescar()
