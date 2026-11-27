# Proyecto Final Programación II — Ley Caldera #8461

Sistema para la Municipalidad de Puntarenas que controla el reparto de los fondos de la Ley Caldera
entre **Juntas (escuelas)**, **Instituciones** y **Hogares**.

- **Base de datos:** MongoDB (`ley_caldera`) → ver `DISENO_BASE_DE_DATOS.md`
- **API REST (HTTP 1.1):** Flask + flask_cors → carpeta `backend/`
- **Interfaz gráfica:** Tkinter → carpeta `frontend/`
- **Excel (solo lectura):** openpyxl → `backend/servicios/excel.py`

## Cómo ejecutarlo
```
pip install -r requirements.txt
python datos_prueba/cargar_datos_prueba.py   (solo la primera vez, opcional)
python run_api.py                            (dejar abierta esta ventana)
python run_app.py                            (en otra terminal)
```

## Estructura
```
LeyCaldera/
├── run_api.py                 ← 1) enciende la API
├── run_app.py                 ← 2) abre la ventana
├── requirements.txt
├── DISENO_BASE_DE_DATOS.md
├── backend/
│   ├── config.py              ← dirección de MongoDB
│   ├── db.py                  ← conexión y colecciones
│   ├── app.py                 ← Flask + CORS
│   ├── rutas/                 ← endpoints /api/...
│   └── servicios/
│       ├── excel.py           ← lee planes e informes de liquidación
│       ├── parametros.py      ← porcentajes y fechas por defecto
│       └── distribucion.py    ← cálculo del reparto (30 pts)
├── frontend/
│   ├── app.py                 ← ventana principal con pestañas
│   ├── api_cliente.py         ← llamadas HTTP a la API
│   ├── componentes.py         ← formulario y tabla reutilizables
│   └── pantallas/             ← cada pestaña
└── datos_prueba/
    ├── cargar_datos_prueba.py
    ├── del_profe/             ← Excels originales del profesor
    └── excels/                ← Excels de ejemplo para probar la carga
```

## Endpoints de la API
| Método | Ruta | Para qué |
|---|---|---|
| GET | /api/estado | Ver si la API y MongoDB funcionan |
| GET/POST | /api/beneficiarios | Listar (`?tipo=junta`) / crear |
| GET/PUT/DELETE | /api/beneficiarios/<codigo> | Ver / modificar / borrar |
| GET/PUT | /api/parametros/<anio> | Parámetros del año |
| GET/POST | /api/beneficios | Monto Ley Caldera por año |
| POST/GET | /api/planes | Subir Excel de plan / listar |
| POST/GET | /api/liquidaciones | Subir Excel de liquidación / listar |
| POST/GET | /api/distribucion/<anio> | Ejecutar / ver distribución |
| GET | /api/rechazados/<anio> | Quién no aplica y por qué |
| GET | /api/reporte-liquidacion/<anio> | Solicitado / Otorgado / Aplicado / Sin usar |

## Reglas de la distribución
- **Juntas 50%:** promedio por estudiante = bolsa ÷ total de alumnos; cada junta = promedio × sus alumnos.
- **Instituciones 35%:** cada una recibe su % fijo de la bolsa (Parque Marino 10%, etc.); lo que sobra se divide en partes iguales.
- **Hogares 15%:** % por puntos (1–3%) + % por disponibilidad (1–3%) + monto por persona atendida + parte igual del sobrante.
  Da exactamente lo mismo que el Excel `Distribucion_Hogares_con_Colores.xlsx` del profe.
- Solo participan quienes entregaron el plan a tiempo, tienen personería vigente, cuenta bancaria y
  (si recibieron dinero el año anterior) entregaron a tiempo el informe de liquidación.
- Nadie recibe más de lo que pidió; el exceso se reparte entre los demás del mismo tipo.
