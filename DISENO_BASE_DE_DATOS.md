# Diseño de la base de datos (MongoDB) — Ley Caldera #8461

Base de datos: **`ley_caldera`**. MongoDB guarda *documentos* (parecidos a JSON) dentro de *colecciones*.

| Colección | Qué guarda | Llave única |
|---|---|---|
| `beneficiarios` | Juntas, instituciones y hogares (campo `tipo`) | `codigo` |
| `parametros` | Porcentajes y fechas límite de cada año | `anio` |
| `beneficios` | Monto Ley Caldera recibido por año | `anio` |
| `planes` | Planes de inversión leídos del Excel | `codigo` + `anio` |
| `liquidaciones` | Informes de liquidación leídos del Excel | `codigo` + `anio` |
| `distribuciones` | Monto solicitado / otorgado de cada beneficiario por año | `anio` + `codigo` |
| `rechazos` | Quién no participó en la distribución y el motivo | `anio` + `codigo` |

```
beneficiarios (1) ──< planes (muchos, uno por año)
beneficiarios (1) ──< liquidaciones (muchos, uno por año)
beneficiarios (1) ──< distribuciones (muchos, uno por año)
beneficios (1 por año) ──< distribuciones (del mismo año)
parametros (1 por año)
```

## beneficiarios — Junta
```json
{
  "codigo": "Jun-001", "tipo": "junta",
  "nombre": "Escuela Nuestra Señora de Sion",
  "cedula_juridica": "3-008-100201", "personeria_vence": "2029-12-31",
  "distrito": "Puntarenas", "ubicacion": "Centro de Puntarenas",
  "telefonos": ["2661-1101"], "correos": ["junta1@mep.go.cr"],
  "banco": "Banco Nacional", "cuenta_corriente": "CR05015100001000000001",
  "director": {"nombre": "María Fernanda Rojas", "cedula": "6-301-451", "telefono": "8800-1001", "correo": "director1@mep.go.cr"},
  "anio_matricula": 2026, "alumnos_matriculados": 650
}
```

## beneficiarios — Institución
Igual a la junta en los datos comunes, más:
```json
{
  "codigo": "Ins-001", "tipo": "institucion",
  "funciones": "Promoción del arte y la cultura del cantón.",
  "porcentaje": 0.02,
  "presidente": {"nombre": "...", "cedula": "...", "telefono": "...", "correo": "..."},
  "tesorero":   {"nombre": "...", "cedula": "...", "telefono": "...", "correo": "..."}
}
```

## beneficiarios — Hogar
Datos comunes, más:
```json
{
  "codigo": "Hog-002", "tipo": "hogar",
  "poblacion": "infantes", "tipo_atencion": "ambas", "puntos": 5,
  "horario": "Lunes a domingo 24 horas", "poblacion_anual": 335,
  "presidente": {"nombre": "..."}, "tesorero": {"nombre": "..."}
}
```

## parametros
```json
{
  "anio": 2027,
  "porc_juntas": 0.50, "porc_hogares": 0.15, "porc_instituciones": 0.35,
  "porc_bolsa_puntos": 0.15, "porc_bolsa_disponibilidad": 0.15,
  "tabla_puntos": {"1": 0.01, "2": 0.015, "3": 0.02, "4": 0.025, "5": 0.03},
  "tabla_disponibilidad": {"temporal": 0.01, "permanente": 0.02, "ambas": 0.03},
  "plan_fecha_inicio": "2026-01-01", "plan_fecha_fin": "2026-09-30",
  "liq_fecha_inicio": "2026-01-01", "liq_fecha_fin": "2026-12-31",
  "tope_monto_solicitado": true
}
```

## beneficios
```json
{"anio": 2027, "monto": 760000000, "fecha_registro": "2026-11-10", "observacion": "",
 "fecha_proceso": "2026-11-24 08:44", "resumen_distribucion": {"junta": {"bolsa": 380000000, "...": "..."}}}
```

## planes
```json
{
  "codigo": "Ins-001", "anio": 2023, "periodo": "2022 - 2023",
  "nombre": "Casa de la Cultura de Puntarenas", "encargado": "Geanninna Ruiz",
  "descripcion": "Compra de DMX de 16 canales ...",
  "detalles": [{"detalle": "DMX 512 CO-Z 192", "proveedor": "Juan Van Bash", "proforma": "2321099",
                "cantidad": 1, "precio_unitario": 2600000, "subtotal": 2600000}],
  "total": 3196169, "fecha_entrega": "2022-05-10", "archivo": "Plan_Inversion_Casa_Cultura_2022-2023.xlsx",
  "tipo": "institucion"
}
```

## liquidaciones
```json
{
  "codigo": "Ins-001", "anio": 2023, "periodo": "2022 - 2023", "monto_asignado": 1678500,
  "descripcion": "Se logra la compra de materiales ...",
  "detalles": [{"detalle": "DMX 512 ...", "proveedor": "Juan Van Bash", "factura": "2049872",
                "requerido": 2600000, "asignado": 1252500, "faltante": 1347500}],
  "total_aplicado": 1678500, "sobrante": 0, "fecha_entrega": "2023-03-01"
}
```

## distribuciones
```json
{"anio": 2027, "codigo": "Jun-001", "nombre": "Escuela Nuestra Señora de Sion", "tipo": "junta",
 "solicitado": 94999980, "calculado": 82885245.9, "otorgado": 85245901.64,
 "banco": "Banco Nacional", "cuenta_corriente": "CR05...",
 "detalle": {"alumnos": 650, "promedio_por_estudiante": 127516.78}}
```

## rechazos
```json
{"anio": 2027, "codigo": "Hog-003", "nombre": "Albergue Ofir", "tipo": "hogar",
 "motivos": ["Plan de inversión entregado fuera de tiempo (2026-10-20); el plazo era del 2026-01-01 al 2026-09-30."]}
```
