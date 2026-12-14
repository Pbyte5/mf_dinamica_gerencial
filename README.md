# Simulador de atención en salud

Herramienta de apoyo para el Proyecto Integrador de Ruta Avanzada (CodeUp Riwi). Genera datos
de prueba realistas que simulan el recorrido de atención de un paciente, para que el equipo
pueda construir y probar la app central sin depender de acceso a sistemas reales de salud.

> **Importante:** este simulador NO es el producto que se evalúa. Es solo una fuente de datos
> de prueba. El producto evaluado es la app central (backend + frontend + IA), que todavía está
> pendiente de construir. Ver [`CLAUDE.md`](CLAUDE.md) para el contexto completo del proyecto.

> **¿Vas a conectar tu parte del proyecto al simulador (consultarlo por API) o solo
> necesitas generar datos de prueba?** Ve directo al [`MANUAL.md`](MANUAL.md) — es la guía
> práctica paso a paso para todo el equipo.

## ¿Qué simula?

El recorrido de atención de un paciente, en 4 etapas encadenadas:

```
Cita médica → Diagnóstico → Fórmula médica → Acta de entrega de medicamentos
```

- La **cita, el diagnóstico y la fórmula** ocurren el mismo día (misma consulta médica).
- El **acta de entrega** no es inmediata: al generar la fórmula se decide de una vez, entre 4
  opciones, cuándo (o si) el paciente la reclamará: **el mismo día**, **a los días** (1-10),
  **a las semanas** (11-30), o **nunca** por su cuenta.
- Toda fórmula tiene **fecha de vencimiento** (20-30 días). Si no se reclama a tiempo, se marca
  automáticamente como `vencida`.
- Hay un **reloj simulado** que avanza entre 1 y 7 días cada vez que se genera/avanza, para que
  las etapas se vayan resolviendo de forma escalonada en el tiempo (no todas de golpe).
- Cada evento queda asociado a una **EPS, IPS o droguería** (ficticias), para demostrar que la
  app central puede centralizar información sin importar de dónde venga cada dato.

No hay integración con EPS/IPS/droguerías reales: los catálogos y entidades son completamente
ficticios (los códigos CIE-10 son reales y de dominio público; los nombres de medicamentos
también; el resto —EPS, IPS, droguerías, médicos, códigos CUM— es inventado para la simulación).

## Estructura del proyecto

```
Simualdor/
├── api.py                    # API HTTP (FastAPI) — sirve los datos Y la interfaz web
├── frontend/                 # Interfaz web: HTML + CSS + JS puro, sin frameworks
│   ├── index.html
│   ├── style.css
│   └── app.js
├── requirements.txt          # Dependencias del proyecto
├── Dockerfile                # Imagen para correr el simulador
├── docker-compose.yml        # Levanta la API (con la interfaz) con un solo comando
├── CLAUDE.md                 # Contexto completo del proyecto académico
├── README.md                 # Este archivo
└── simulador/                # Paquete con la lógica del simulador
    ├── __init__.py
    ├── catalogos.py          # Catálogos base: diagnósticos, medicamentos, EPS, IPS, etc.
    ├── base_datos.py         # Persistencia en SQLite (simulador/simulador.db)
    ├── generador.py          # Lógica de generación y avance en el tiempo
    └── fhir.py               # Traduce el historial a formato HL7 FHIR (simplificado)
```

La interfaz web vive en `frontend/` (HTML + CSS + JS puro, sin frameworks), servida
directamente por `api.py` en `http://localhost:8000/` — no hace falta instalar nada aparte
de las dependencias de Python. Consume los mismos endpoints que usaría la futura app central,
así que también sirve como ejemplo de cómo integrarse con el simulador desde cualquier cliente.

## Requisitos

- Python 3.9 o superior, **o** Docker (ver más abajo) — no hace falta instalar ambos.
- Funciona igual en **Windows, macOS y Linux**: el código no depende de nada específico de
  un sistema operativo.

## Instalación (sin Docker)

```bash
pip install -r requirements.txt
```

En Windows, si prefieres usar un entorno virtual (recomendado) o si `python` no se reconoce
como comando, ver la guía paso a paso para Windows en [`MANUAL.md`](MANUAL.md#1-instalar).

## Cómo correrlo

### Opción A: con Python (sin Docker)

```bash
uvicorn api:app --reload --port 8000
```
Abre `http://localhost:8000/` para la interfaz web. Documentación interactiva automática de
la API (para probar los endpoints desde el navegador) en `http://localhost:8000/docs`.

### Opción B: con Docker

Requisito: tener [Docker](https://www.docker.com/) instalado (incluye Docker Compose).

```bash
docker compose up --build
```

Levanta lo mismo (`http://localhost:8000/`), pero sin necesidad de tener Python instalado en
tu máquina — el volumen montado en `docker-compose.yml` comparte el código y la base de datos
con tu carpeta local.

Para detenerlo: `Ctrl+C`, o `docker compose down` desde otra terminal.

### Sobre los datos

Los datos se guardan en `simulador/simulador.db` (SQLite), así que persisten entre
ejecuciones y se pueden compartir con el equipo copiando ese archivo. Esto aplica igual
corriendo con Python o con Docker (el volumen montado es la misma carpeta del proyecto).

## Uso de la interfaz

Arriba de las pestañas hay **un solo campo de cédula**, compartido por todas: lo escribes
una vez y las 4 pestañas (Citas, Diagnósticos, Fórmulas, Actas y reclamos) ya trabajan sobre
ese mismo paciente — no hace falta repetirlo en cada una.

La interfaz tiene 5 pestañas, **una por entidad**: cada una agrupa todo lo relacionado con
esa entidad — generarla/gestionarla, consultarla y filtrarla — en un solo lugar, en vez de
repartirlo entre pestañas separadas.

### Citas
Con la cédula ya escrita arriba, tienes todo lo relacionado con citas junto, en este orden:
1. **Generar una cita (opción principal, una por una)**: "Generar cita nueva" (crea una para
   hoy), o elige una cita que ya estaba programada con "Usar esta cita". En ambos casos
   aparecen los botones **Sí, asistió** / **No asistió** para que decidas tú el resultado —
   esta es la forma recomendada de usar el simulador.
2. **Población rápida (opcional)**: un solo botón, "Generar citas al azar (de 5 en 5)",
   que avanza el reloj 5 veces seguidas y deja que el simulador resuelva todo solo. Útil
   para poblar rápido sin decidir cada caso, no para el uso normal.
3. **Historial de citas**: tabla con código, fecha, hora, IPS, médico, especialidad y estado,
   ordenada de la más reciente a la más antigua, con filtros por **Estado** y **Especialidad**.
   Al final, las dos vistas en JSON de todo el historial del paciente (simple y HL7 FHIR).

### Diagnósticos
Solo consulta y filtro — los diagnósticos se generan automáticamente al atender una cita
(pestaña Citas), no se crean aquí. Tabla con código, CIE-10, descripción, tipo, si está
relacionado con un antecedente previo, y el código de la cita asociada. Filtro por **Tipo**
(Crónico/Agudo).

### Fórmulas
Consulta, filtro, y reclamar, todo junto, en este orden:
1. Tabla con código, medicamentos, estado (`Pendiente de reclamo` / `Dispensada total` /
   `Dispensada parcial` / `Vencida`) y fecha de vencimiento. Filtro por **Estado**.
2. **Fórmulas pendientes de reclamo (opción principal)**: cada fórmula pendiente aparece en
   su propia tarjeta, con sus datos, su fecha de reclamo y su botón **"Reclamar"** pegados
   al lado — no un selector aparte, cada una se reclama directamente desde su fila.
3. **Población rápida (opcional)**: un solo botón, "Reclamar medicamentos al azar (de 5 en
   5)", que reclama hasta 5 fórmulas pendientes al azar en la fecha actual del reloj
   simulado. Útil para poblar rápido, no para el uso normal.

### Actas y reclamos
Solo consulta y filtro — las actas se generan automáticamente al reclamar una fórmula
(pestaña Fórmulas), no se crean aquí. Tabla con código, droguería, tipo de entrega
(total/parcial) y qué se entregó. Filtro por **Tipo de entrega**.

### Limpiar
Borra todos los datos de un documento puntual (pide confirmación). No afecta a los demás
pacientes generados.

---

Cada registro (cita, diagnóstico, fórmula, acta) tiene un **código único y legible** —
`CITA-000001`, `DIAG-000001`, `FORM-000001`, `ACTA-000001` — que no se repite ni se reutiliza
aunque se borren datos de otros pacientes, así que sirve como identificador estable para citar
un registro puntual (ej. en la sustentación o en un reporte de bug). Los filtros de cada tabla
son multiselect: por defecto muestran todas las categorías, desmarca las que no quieras ver.

## Usar el simulador desde código (sin la interfaz)

```python
from simulador import base_datos as db
from simulador import generador

db.init_db()                               # crea las tablas si no existen
eventos = generador.avanzar("123456789")   # avanza el reloj y genera lo que corresponda
print(eventos)

historial = db.get_historial_completo("123456789")  # historial anidado cita→diagnóstico→...
```

## Formato HL7 FHIR (simplificado)

Los sistemas de salud reales en Colombia (ej. Dinámica Gerencial, y la plataforma nacional de
interoperabilidad IHCE del Ministerio de Salud) no intercambian JSON con una estructura libre:
usan el estándar **HL7 FHIR**, donde cada "cosa" (un paciente, una cita, un diagnóstico, un
medicamento) es un **recurso** con nombre y forma fija, y varios recursos relacionados se
agrupan en un **Bundle**.

`simulador/fhir.py` traduce el historial interno a esa misma forma (simplificada, no es el
estándar FHIR completo):

| Dato del simulador | Recurso FHIR equivalente |
|---|---|
| Paciente | `Patient` |
| Cita | `Encounter` |
| Diagnóstico | `Condition` |
| Fórmula (cada medicamento) | `MedicationRequest` |
| Acta de entrega (cada medicamento entregado) | `MedicationDispense` |

```python
from simulador import fhir

bundle = fhir.historial_a_bundle("123456789")  # Bundle con todos los recursos del paciente
```

Esto también se puede ver desde la pestaña **Citas** de la interfaz, en "Ver todo el
historial del paciente en formato HL7 FHIR". La idea es que la app central practique consumiendo datos con
la misma forma en que lo haría de un sistema de salud real, sin tener que implementar el
estándar FHIR completo (fuera de alcance para el tiempo del proyecto).

## Cómo la app central consulta el simulador

Hoy el simulador corre **en local** (en la máquina de quien lo esté usando), pero ya está
expuesto por HTTP igual que lo estaría en un servidor real — eso es justamente lo que permite
que la app central lo consulte sin tener que importar este código en Python.

Mientras `api.py` esté corriendo, cualquier otra app puede pedir el historial de un paciente
así (modelo *pull*: quien necesita el dato, lo pide cuando lo necesita):

```bash
curl -H "X-API-Key: clave-dev-simulador" http://localhost:8000/simulador/pacientes/123456789/historial
```

Y recibe el `Bundle` FHIR como respuesta JSON.

### Autenticación

Todos los endpoints bajo `/simulador/*` exigen el header `X-API-Key` en cada petición. Sin
él (o con un valor incorrecto), la API responde **401 Unauthorized** antes de ejecutar nada.

- **Valor de desarrollo**: `clave-dev-simulador` (ya puesto por defecto en `frontend/app.js`).
- **Para cambiarlo**: define la variable de entorno `SIMULADOR_API_KEY` antes de correr
  `uvicorn` (o en el `docker-compose.yml`), y actualiza `API_KEY` en `frontend/app.js` para
  que siga coincidiendo.
- La clave **nunca va hardcodeada** en el código de quien consuma la API — se lee de una
  variable de entorno, igual que la URL del simulador, para que cambiar de clave sea editar
  configuración, no código.
- El frontend propio (`frontend/index.html`, `.css`, `.js`) **no** pide esta clave — solo la
  piden los endpoints que devuelven datos, no los archivos estáticos de la página.

**Endpoints de lectura** (los que le interesan a la app central para sincronizar):

| Endpoint | Qué datos tiene | Para qué sirve |
|---|---|---|
| `GET /simulador/pacientes/{documento}/historial` | El historial completo del paciente en formato FHIR: `Patient`, y por cada cita su `Encounter`, `Condition` (diagnóstico), `MedicationRequest` (fórmula) y `MedicationDispense` (entrega) | **El principal.** Es el que debe usar la app central para sincronizar un paciente |
| `GET /simulador/pacientes/{documento}/historial/simple` | **Todo lo del paciente**, en formato simple (sin FHIR): el historial anidado original (`historial`) **y además** las 4 categorías ya separadas y planas: `citas`, `diagnosticos`, `formulas`, `actas` — cada una con su código y el código de su padre (ej. cada fórmula trae `diagnostico_codigo`) | El que consume el frontend propio; también útil si prefieres no recorrer la estructura anidada |
| `GET /simulador/pacientes/{documento}/citas` | Solo las citas del paciente, planas | Cuando solo necesitas citas, sin traer todo lo demás |
| `GET /simulador/pacientes/{documento}/diagnosticos` | Solo los diagnósticos, planos, cada uno con el código de su cita | Idem, para diagnósticos |
| `GET /simulador/pacientes/{documento}/formulas` | Solo las fórmulas, planas, cada una con el código de su diagnóstico | Idem, para fórmulas |
| `GET /simulador/pacientes/{documento}/actas` | Solo las actas de entrega, planas, cada una con el código de su fórmula | Idem, para actas |
| `GET /simulador/pacientes` | La lista de documentos de todos los pacientes que ya tienen datos generados | Que la app central sepa qué pacientes existen, para recorrerlos y sincronizarlos uno por uno |
| `GET /simulador/reloj` | La fecha actual del reloj simulado (ej. `"2027-01-21"`) | Dar contexto temporal: hasta qué fecha es válido lo que se está consultando |

**Endpoints de escritura** (acciones sobre el simulador — los usa el frontend propio, y la
app central podría usarlos para poblar datos de prueba por código en vez de abrir la interfaz):

| Endpoint | Qué hace |
|---|---|
| `POST /simulador/pacientes/{documento}/avanzar?veces=N` | Avanza el reloj simulado `N` veces (por defecto 1), resolviendo lo que corresponda |
| `POST /simulador/pacientes/{documento}/citas` | Crea una cita nueva para hoy |
| `GET /simulador/pacientes/{documento}/citas/programadas` | Lista las citas en estado "programada" de un paciente |
| `POST /simulador/citas/{cita_id}/confirmar` | Confirma si el paciente asistió o no (body: `{"documento": "...", "asistio": true}`) |
| `GET /simulador/pacientes/{documento}/formulas/reclamables` | Lista las fórmulas pendientes de reclamo |
| `POST /simulador/formulas/{formula_id}/reclamar` | Reclama una fórmula puntual (body: `{"documento": "...", "fecha": "YYYY-MM-DD"}`) |
| `POST /simulador/pacientes/{documento}/formulas/reclamar_azar` | Reclama hasta 5 fórmulas pendientes al azar |
| `DELETE /simulador/pacientes/{documento}` | Borra todos los datos de ese documento |

**Sobre el despliegue futuro:** mientras todo esté en la misma máquina (desarrollo), la app
central apunta a `http://localhost:8000`. El día que el equipo despliegue en la nube, lo único
que cambia es esa URL (ej. `https://simulador.miapp.com`) — el contrato (los mismos endpoints,
el mismo formato FHIR) se mantiene igual. Por eso conviene que la URL base del simulador sea
una variable de configuración en la app central, no un valor fijo en el código.

## Próximos pasos del proyecto

El simulador ya está terminado. Lo que falta por construir es la app central (modelo de datos,
API de ingesta desde el simulador, backend, frontend y componente de IA). Ver la sección
"Lo que falta por construir" en [`CLAUDE.md`](CLAUDE.md) para el detalle completo.
