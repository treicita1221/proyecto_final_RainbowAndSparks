"""
Pantallas de carga de Excel:
    - Planes de inversión
    - Informes de liquidación
"""
from datetime import date
from tkinter import filedialog, messagebox, ttk

from frontend import api_cliente as api
from frontend.componentes import Tabla

CONFIG = {
    "planes": {
        "titulo": "Carga de planes de inversión (Excel)",
        "ayuda": "El Excel debe tener el formato del profe: 'Código Asignado', 'Periodo' "
                 "y la tabla que empieza con 'Detalle'.",
        "columnas": [("codigo", "Código", 70, False), ("nombre_registrado", "Beneficiario", 220, False),
                     ("tipo", "Tipo", 80, False), ("periodo", "Periodo", 90, False),
                     ("anio", "Año ppto.", 70, False), ("fecha_entrega", "Entregado", 90, False),
                     ("total", "Total solicitado", 130, True), ("archivo", "Archivo", 200, False)],
        "detalle": [("detalle", "Detalle", 280, False), ("proveedor", "Proveedor", 180, False),
                    ("proforma", "Proforma", 90, False), ("cantidad", "Cantidad", 70, True),
                    ("precio_unitario", "Precio unitario", 120, True),
                    ("subtotal", "Subtotal", 120, True)],
    },
    "liquidaciones": {
        "titulo": "Carga de informes de liquidación (Excel)",
        "ayuda": "El Excel debe tener 'Código Asignado', 'Periodo', 'Monto asignado' "
                 "y la tabla que empieza con 'Detalle'.",
        "columnas": [("codigo", "Código", 70, False), ("nombre_registrado", "Beneficiario", 220, False),
                     ("tipo", "Tipo", 80, False), ("periodo", "Periodo", 90, False),
                     ("anio", "Año fondos", 75, False), ("fecha_entrega", "Entregado", 90, False),
                     ("monto_asignado", "Asignado", 120, True),
                     ("total_aplicado", "Aplicado", 120, True), ("sobrante", "Sobrante", 110, True)],
        "detalle": [("detalle", "Detalle", 280, False), ("proveedor", "Proveedor", 180, False),
                    ("factura", "Factura", 90, False), ("requerido", "Requerido", 120, True),
                    ("asignado", "Asignado", 120, True), ("faltante", "Faltante", 120, True)],
    },
}


class PantallaCargaExcel(ttk.Frame):
    def __init__(self, padre, tipo):
        super().__init__(padre, padding=8)
        self.tipo = tipo
        self.archivo = None
        cfg = CONFIG[tipo]

        ttk.Label(self, text=cfg["titulo"], font=("Segoe UI", 13, "bold")).pack(anchor="w")
        ttk.Label(self, text=cfg["ayuda"], foreground="#555").pack(anchor="w")

        carga = ttk.LabelFrame(self, text=" 1. Cargar un Excel ", padding=8)
        carga.pack(fill="x", pady=6)
        ttk.Button(carga, text="Seleccionar Excel...", command=self.elegir).grid(row=0, column=0, padx=2)
        self.lbl_archivo = ttk.Label(carga, text="(ningún archivo seleccionado)", foreground="#777")
        self.lbl_archivo.grid(row=0, column=1, columnspan=3, sticky="w", padx=6)
        ttk.Label(carga, text="Fecha en que lo entregó (AAAA-MM-DD):").grid(row=1, column=0, sticky="w", pady=4)
        self.fecha = ttk.Entry(carga, width=12)
        self.fecha.insert(0, date.today().isoformat())
        self.fecha.grid(row=1, column=1, sticky="w")
        ttk.Button(carga, text="Cargar a la base de datos", command=self.subir).grid(row=1, column=2, padx=8)

        lista = ttk.LabelFrame(self, text=" 2. Documentos cargados ", padding=8)
        lista.pack(fill="both", expand=True)
        barra = ttk.Frame(lista)
        barra.pack(fill="x")
        ttk.Label(barra, text="Año:").pack(side="left")
        self.anio = ttk.Entry(barra, width=8)
        self.anio.pack(side="left", padx=4)
        ttk.Button(barra, text="Filtrar", command=self.refrescar).pack(side="left")
        ttk.Button(barra, text="Ver todos",
                   command=lambda: (self.anio.delete(0, "end"), self.refrescar())).pack(side="left", padx=2)
        ttk.Button(barra, text="Eliminar seleccionado", command=self.eliminar).pack(side="left", padx=12)

        self.tabla = Tabla(lista, cfg["columnas"], alto=8)
        self.tabla.pack(fill="both", expand=True, pady=4)
        self.tabla.al_seleccionar(self.mostrar_detalle)

        self.lbl_desc = ttk.Label(lista, text="", wraplength=1000, foreground="#333")
        self.lbl_desc.pack(anchor="w")
        self.detalle = Tabla(lista, cfg["detalle"], alto=6)
        self.detalle.pack(fill="both", expand=True, pady=4)
        self.refrescar()

    def elegir(self):
        ruta = filedialog.askopenfilename(title="Seleccione el Excel",
                                          filetypes=[("Excel", "*.xlsx *.xlsm")])
        if ruta:
            self.archivo = ruta
            self.lbl_archivo.config(text=ruta, foreground="#000")

    def subir(self):
        if not self.archivo:
            messagebox.showinfo("Excel", "Primero presione 'Seleccionar Excel...'.")
            return
        try:
            doc = api.subir_excel(f"/{self.tipo}", self.archivo, self.fecha.get().strip())
        except api.ErrorAPI as e:
            messagebox.showwarning("No se pudo cargar", str(e))
            return
        messagebox.showinfo("Listo", f"Se cargó {doc['codigo']} - {doc.get('nombre_registrado', '')} "
                                     f"(año {doc['anio']}).")
        self.refrescar()

    def refrescar(self):
        filtro = {}
        if self.anio.get().strip():
            filtro["anio"] = self.anio.get().strip()
        try:
            self.tabla.cargar(api.get(f"/{self.tipo}", **filtro))
        except api.ErrorAPI as e:
            messagebox.showerror("Error", str(e))
        self.detalle.cargar([])
        self.lbl_desc.config(text="")

    def mostrar_detalle(self, fila):
        if not fila:
            return
        self.lbl_desc.config(text="Descripción: " + fila.get("descripcion", ""))
        self.detalle.cargar(fila.get("detalles", []))

    def eliminar(self):
        f = self.tabla.seleccionado()
        if not f:
            messagebox.showinfo("Eliminar", "Seleccione un documento de la tabla.")
            return
        if messagebox.askyesno("Eliminar", f"¿Eliminar el documento de {f['codigo']} año {f['anio']}?"):
            api.delete(f"/{self.tipo}/{f['codigo']}/{f['anio']}")
            self.refrescar()
