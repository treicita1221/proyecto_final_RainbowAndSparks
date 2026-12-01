import tkinter as tk
from tkinter import ttk


def dinero(valor):
    try:
        return f"{float(valor):,.2f}"
    except (TypeError, ValueError):
        return ""


class MarcoScroll(ttk.Frame):

    def __init__(self, padre, ancho=None, **kw):
        super().__init__(padre, **kw)
        self.canvas = tk.Canvas(self, highlightthickness=0, width=ancho or 400)
        barra = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.interior = ttk.Frame(self.canvas)
        self.interior.bind("<Configure>",
                           lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self._ventana = self.canvas.create_window((0, 0), window=self.interior, anchor="nw")
        self.canvas.bind("<Configure>",
                         lambda e: self.canvas.itemconfigure(self._ventana, width=e.width))
        self.canvas.configure(yscrollcommand=barra.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        barra.pack(side="right", fill="y")
        self.interior.bind("<Enter>", lambda e: self.canvas.bind_all("<MouseWheel>", self._rueda))
        self.interior.bind("<Leave>", lambda e: self.canvas.unbind_all("<MouseWheel>"))

    def _rueda(self, evento):
        self.canvas.yview_scroll(int(-1 * (evento.delta / 120)), "units")


class Formulario(ttk.Frame):

    def __init__(self, padre, campos, **kw):
        super().__init__(padre, **kw)
        self.campos = campos
        self.widgets = {}
        self.etiquetas = {}
        fila = 0
        for campo in campos:
            clave, etiqueta, tipo = campo[0], campo[1], campo[2]
            opciones = campo[3] if len(campo) > 3 else []
            if tipo == "titulo":
                ttk.Label(self, text=etiqueta, font=("Segoe UI", 10, "bold"),
                          foreground="#1f4e79").grid(row=fila, column=0, columnspan=2,
                                                     sticky="w", pady=(10, 2))
                fila += 1
                continue
            ttk.Label(self, text=etiqueta).grid(row=fila, column=0, sticky="w", padx=(0, 8), pady=2)
            if tipo == "combo":
                w = ttk.Combobox(self, values=opciones, width=38)
            elif tipo == "opcion":
                w = ttk.Combobox(self, values=opciones, width=38, state="readonly")
            elif tipo == "multilinea":
                w = tk.Text(self, width=40, height=3, font=("Segoe UI", 9))
            else:
                w = ttk.Entry(self, width=41)
            w.grid(row=fila, column=1, sticky="we", pady=2)
            self.widgets[clave] = (w, tipo)
            self.etiquetas[clave] = etiqueta
            fila += 1
        self.columnconfigure(1, weight=1)

    def _leer(self, w, tipo):
        if tipo == "multilinea":
            return w.get("1.0", "end").strip()
        return w.get().strip()

    def _escribir(self, w, tipo, valor):
        if isinstance(valor, list):
            valor = ", ".join(str(v) for v in valor)
        valor = "" if valor is None else str(valor)
        if tipo == "multilinea":
            w.delete("1.0", "end")
            w.insert("1.0", valor)
            return
        estado = str(w.cget("state"))
        w.configure(state="normal")
        w.delete(0, "end")
        w.insert(0, valor)
        w.configure(state=estado)

    def obtener(self):
        datos = {}
        for clave, (w, tipo) in self.widgets.items():
            valor = self._leer(w, tipo)
            partes = clave.split(".")
            destino = datos
            for p in partes[:-1]:
                destino = destino.setdefault(p, {})
            destino[partes[-1]] = valor
        return datos

    def cargar(self, datos):
        self.limpiar()
        for clave, (w, tipo) in self.widgets.items():
            valor = datos
            for p in clave.split("."):
                valor = valor.get(p) if isinstance(valor, dict) else None
            self._escribir(w, tipo, valor)

    def limpiar(self):
        for w, tipo in self.widgets.values():
            self._escribir(w, tipo, "")

    def poner(self, clave, valor):
        w, tipo = self.widgets[clave]
        self._escribir(w, tipo, valor)

    def bloquear(self, clave, bloqueado=True):
        w, tipo = self.widgets[clave]
        if tipo == "multilinea":
            w.configure(state="disabled" if bloqueado else "normal")
        else:
            w.configure(state="readonly" if bloqueado else "normal")

    def enfocar(self, clave):
        w, _ = self.widgets[clave]
        w.focus_set()


class Tabla(ttk.Frame):

    def __init__(self, padre, columnas, alto=10, **kw):
        super().__init__(padre, **kw)
        self.columnas = columnas
        self.filas = []
        claves = [c[0] for c in columnas]
        self.arbol = ttk.Treeview(self, columns=claves, show="headings", height=alto)
        for clave, titulo, ancho, es_dinero in columnas:
            self.arbol.heading(clave, text=titulo)
            self.arbol.column(clave, width=ancho, anchor="e" if es_dinero else "w")
        barra_y = ttk.Scrollbar(self, orient="vertical", command=self.arbol.yview)
        barra_x = ttk.Scrollbar(self, orient="horizontal", command=self.arbol.xview)
        self.arbol.configure(yscrollcommand=barra_y.set, xscrollcommand=barra_x.set)
        self.arbol.grid(row=0, column=0, sticky="nsew")
        barra_y.grid(row=0, column=1, sticky="ns")
        barra_x.grid(row=1, column=0, sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.arbol.tag_configure("total", font=("Segoe UI", 9, "bold"), background="#e8eef7")
        self.arbol.tag_configure("par", background="#f5f8fc")

    def cargar(self, filas, fila_total=None):
        self.arbol.delete(*self.arbol.get_children())
        self.filas = list(filas)
        for i, f in enumerate(self.filas):
            self.arbol.insert("", "end", iid=str(i), values=self._valores(f),
                              tags=("par",) if i % 2 else ())
        if fila_total:
            self.arbol.insert("", "end", iid="total", values=self._valores(fila_total), tags=("total",))

    def _valores(self, f):
        valores = []
        for clave, _, _, es_dinero in self.columnas:
            v = f.get(clave, "")
            if isinstance(v, list):
                v = " | ".join(str(x) for x in v)
            valores.append(dinero(v) if es_dinero and v != "" else v)
        return valores

    def seleccionado(self):
        sel = self.arbol.selection()
        if not sel or sel[0] == "total":
            return None
        return self.filas[int(sel[0])]

    def seleccionar_clave(self, clave, valor):
        for i, f in enumerate(self.filas):
            if f.get(clave) == valor:
                self.arbol.selection_set(str(i))
                self.arbol.see(str(i))
                return True
        return False

    def al_seleccionar(self, funcion):
        self.arbol.bind("<<TreeviewSelect>>", lambda e: funcion(self.seleccionado()))

    def al_doble_clic(self, funcion):
        self.arbol.bind("<Double-1>", lambda e: funcion(self.seleccionado()))
