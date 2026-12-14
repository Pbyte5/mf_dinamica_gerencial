# Manual de uso del simulador

Guía para cualquier persona del equipo que necesite **generar datos de prueba** o
**conectar su parte del proyecto** (app central, backend, frontend) con el simulador.

> Si eres nuevo en el proyecto, lee primero el [`README.md`](README.md) (qué es el simulador)
> y el [`CLAUDE.md`](CLAUDE.md) (contexto completo del proyecto académico). Este manual es solo
> la parte práctica: instalar, correr, usar.
>
> El simulador es 100% multiplataforma: el código no usa nada específico de un sistema
> operativo, así que todo este manual funciona igual en **Windows, macOS y Linux**. Donde un
> comando cambia según el sistema (activar un entorno virtual, iniciar Docker), lo indico.

---

## 1. Instalar

Tienes dos caminos — elige el que prefieras, no hace falta hacer los dos:

**Opción A: con Python instalado en tu máquina** (necesitas Python 3.9+)

Primero, entra a la carpeta del proyecto:
```bash
cd Simualdor
```

(Recomendado, en cualquier sistema) crea un entorno virtual para no mezclar dependencias con
otros proyectos:

- **Windows (PowerShell o CMD):**
  ```powershell
  python -m venv venv
  venv\Scripts\activate
  ```
- **macOS / Linux:**
  ```bash
  python3 -m venv venv
  source venv/bin/activate
  ```

Y luego, igual en los tres sistemas:
```bash
pip install -r requirements.txt
```
Esto instala `fastapi` y `uvicorn` (la API, que también sirve la interfaz web).

> En Windows, si `python` no se reconoce como comando, prueba con `py` en su lugar
> (ej. `py -m venv venv`). Es común cuando Python se instaló desde el instalador oficial
> sin marcar la opción "Add python.exe to PATH".

**Opción B: con Docker** (necesitas tener [Docker](https://www.docker.com/) instalado —
en Windows y macOS eso es **Docker Desktop**; nada más, ni Python ni dependencias a mano)
```bash
cd Simualdor
docker compose build
```

---

## 2. Correr el simulador

Un solo servicio: la API HTTP, que además sirve la interfaz web (HTML + CSS + JS puro, sin
frameworks) en la misma URL.

### Opción A: con Python

```bash
uvicorn api:app --reload --port 8000
```
Abre `http://localhost:8000/` para la interfaz. Documentación interactiva de la API en
`http://localhost:8000/docs`.

### Opción B: con Docker

```bash
docker compose up
```

Levanta lo mismo en `http://localhost:8000/`, sin necesidad de tener Python instalado (el
`docker-compose.yml` monta la carpeta del proyecto como volumen, compartiendo código y base
de datos con tu máquina). Para detenerlo: `Ctrl+C`, o `docker compose down` desde otra terminal.

Si cambiaste código y quieres que se reconstruya la imagen:
```bash
docker compose up --build
```

---

## 3. Usar la interfaz web

Arriba de las pestañas hay un solo campo de cédula, compartido por todas: lo escribes una
vez y las pestañas Citas, Diagnósticos, Fórmulas y Actas ya trabajan sobre ese mismo
paciente, sin repetirlo en cada una.

Tiene 5 pestañas, **una por entidad**: cada una junta todo lo de esa entidad (generar o
gestionar + consultar + filtrar) en un solo lugar.

### Citas
Para gestionar y revisar citas, todo en el mismo sitio (con la cédula ya escrita arriba),
en este orden:
1. **Generar una cita (opción principal, una por una)**: click en "Generar cita nueva" (crea
   una para hoy), o si ya tiene citas "programada" pendientes, elígela del selector y click
   en "Usar esta cita". Luego click en "Sí, asistió" (genera diagnóstico y fórmula) o
   "No asistió" (solo marca la cita como no atendida). Esta es la forma recomendada de usar
   el simulador — control total, caso por caso.
2. **Población rápida (opcional)**: un solo botón, "Generar citas al azar (de 5 en 5)" —
   avanza el reloj 5 veces seguidas y el simulador resuelve todo solo (citas atendidas o no,
   diagnósticos, fórmulas, actas, vencimientos). Útil para poblar rápido, no para el uso
   normal.
3. **Historial**: tabla de citas (código, fecha, hora, IPS, médico, especialidad, estado),
   con filtros por Estado y Especialidad, y al final las vistas en JSON (simple y HL7 FHIR)
   de todo el historial del paciente.

### Diagnósticos
Solo consulta y filtro — se generan automáticamente al atender una cita (pestaña Citas).
Verás código, CIE-10, descripción, tipo y si está relacionado con un antecedente. Filtro por
Tipo (Crónico/Agudo).

### Fórmulas
Consulta, y reclamar, todo junto, en este orden:
1. Tabla con código, medicamentos, estado (Pendiente de reclamo / Dispensada total /
   Dispensada parcial / Vencida) y fecha de vencimiento, con filtro por Estado.
2. **Fórmulas pendientes de reclamo (opción principal)**: cada fórmula pendiente tiene su
   propia tarjeta, con sus datos, su campo de fecha y su botón "Reclamar" al lado — click ahí
   mismo para reclamarla, sin pasar por un selector aparte.
3. **Población rápida (opcional)**: un solo botón, "Reclamar medicamentos al azar (de 5 en
   5)" — reclama hasta 5 fórmulas pendientes al azar en la fecha actual del reloj simulado.

### Actas y reclamos
Solo consulta y filtro — se generan automáticamente al reclamar una fórmula (pestaña
Fórmulas). Código, droguería, tipo de entrega y qué se entregó. Filtro por Tipo de entrega.

### Limpiar
Borra todos los datos de un documento puntual (no afecta a los demás pacientes).

---

Cada registro tiene un código único y legible (`CITA-000001`, `DIAG-000001`, `FORM-000001`,
`ACTA-000001`) que nunca se repite, ni siquiera si se borran datos de otros pacientes — útil
para referirte a un registro puntual sin tener que copiar el UUID interno. Los filtros son
multiselect: por defecto muestran todas las categorías, desmarca las que no necesites.

---

## 4. Conectar tu app al simulador (API HTTP)

Con `api.py` corriendo (`http://localhost:8000`), cualquier otra app —tu backend, un script,
un notebook— puede pedir datos con una simple petición HTTP. No hace falta tocar Python del
simulador ni importar nada: solo hacer una petición HTTP con el header correcto.

### Autenticación (obligatoria en todos los endpoints de datos)

Cada petición necesita el header `X-API-Key`, si no, la API responde `401`:

```bash
curl -H "X-API-Key: clave-dev-simulador" http://localhost:8000/simulador/reloj
```

- Clave de desarrollo: `clave-dev-simulador` (ya está puesta en `frontend/app.js`).
- Para usar otra clave: define `SIMULADOR_API_KEY` como variable de entorno antes de correr
  `uvicorn`, y actualiza `frontend/app.js` para que coincida.
- El frontend (los archivos `.html`/`.css`/`.js` en sí) no pide esta clave, solo los
  endpoints que devuelven datos.

### Endpoints de lectura

| Endpoint | Qué devuelve | Para qué |
|---|---|---|
| `GET /simulador/pacientes/{documento}/historial` | Historial completo en formato **FHIR** (Bundle) | **El principal.** Úsalo para sincronizar un paciente en tu app |
| `GET /simulador/pacientes/{documento}/historial/simple` | TODO: el historial anidado (`historial`) **más** las 4 categorías ya separadas y planas (`citas`, `diagnosticos`, `formulas`, `actas`), cada una con su código y el código de su padre | Si quieres todo de una vez, en el formato que te sea más cómodo |
| `GET /simulador/pacientes/{documento}/citas` | Solo las citas, planas | Cuando no necesitas lo demás |
| `GET /simulador/pacientes/{documento}/diagnosticos` | Solo los diagnósticos, planos (con el código de su cita) | Cuando no necesitas lo demás |
| `GET /simulador/pacientes/{documento}/formulas` | Solo las fórmulas, planas (con el código de su diagnóstico) | Cuando no necesitas lo demás |
| `GET /simulador/pacientes/{documento}/actas` | Solo las actas, planas (con el código de su fórmula) | Cuando no necesitas lo demás |
| `GET /simulador/pacientes` | Lista de documentos de pacientes ya generados | Saber qué pacientes existen, para recorrerlos |
| `GET /simulador/reloj` | Fecha actual del reloj simulado | Saber hasta qué fecha es válido lo que consultas |

### Endpoints de escritura (acciones)

También puedes generar y modificar datos directamente por API, sin abrir ninguna interfaz
(son los mismos que usa el frontend propio):

| Endpoint | Qué hace |
|---|---|
| `POST /simulador/pacientes/{documento}/avanzar?veces=N` | Avanza el reloj simulado N veces |
| `POST /simulador/pacientes/{documento}/citas` | Crea una cita nueva para hoy |
| `GET /simulador/pacientes/{documento}/citas/programadas` | Lista las citas pendientes de confirmar |
| `POST /simulador/citas/{cita_id}/confirmar` | Body: `{"documento": "...", "asistio": true}` |
| `GET /simulador/pacientes/{documento}/formulas/reclamables` | Lista las fórmulas pendientes de reclamo |
| `POST /simulador/formulas/{formula_id}/reclamar` | Body: `{"documento": "...", "fecha": "YYYY-MM-DD"}` |
| `POST /simulador/pacientes/{documento}/formulas/reclamar_azar` | Reclama hasta 5 fórmulas pendientes al azar |
| `DELETE /simulador/pacientes/{documento}` | Borra todos los datos de ese documento |

### Ejemplo de uso: la propia interfaz web consume estos endpoints

`frontend/app.js` está construido exactamente así — es un ejemplo real y funcional de cómo
integrarse con el simulador desde JavaScript puro, sin librerías.

### Ejemplo con `curl` (para probar rápido desde la terminal)

```bash
curl -H "X-API-Key: clave-dev-simulador" http://localhost:8000/simulador/pacientes/123456789/historial
```

### Ejemplo en Python (para tu backend)

```python
import os
import requests

SIMULADOR_URL = os.environ.get("SIMULADOR_URL", "http://localhost:8000")
SIMULADOR_API_KEY = os.environ.get("SIMULADOR_API_KEY", "clave-dev-simulador")

respuesta = requests.get(
    f"{SIMULADOR_URL}/simulador/pacientes/123456789/historial",
    headers={"X-API-Key": SIMULADOR_API_KEY},
)
bundle = respuesta.json()

if respuesta.status_code == 404:
    print("Este paciente todavía no tiene datos generados en el simulador.")
elif respuesta.status_code == 401:
    print("La clave de API (X-API-Key) falta o es incorrecta.")
```

### Ejemplo en JavaScript (para un frontend o un Node backend)

```javascript
const res = await fetch("http://localhost:8000/simulador/pacientes/123456789/historial", {
  headers: { "X-API-Key": "clave-dev-simulador" },
});
const bundle = await res.json();
```

### Si el paciente no existe

El endpoint responde **404** (no un bundle vacío). Primero genera datos para ese documento
desde la interfaz web (pestaña Citas), o consulta `/simulador/pacientes` para ver qué
documentos ya tienen datos.

---

## 5. Entendiendo el formato FHIR que devuelve el simulador

El endpoint principal no devuelve el historial "a tu manera": lo devuelve organizado como lo
haría un sistema de salud real (ej. Dinámica Gerencial, o la plataforma nacional IHCE), usando
el estándar **HL7 FHIR** (simplificado para el alcance del proyecto).

Cada "cosa" del historial es un **recurso** con una forma fija:

| Dato | Recurso FHIR |
|---|---|
| Paciente | `Patient` |
| Cita | `Encounter` |
| Diagnóstico | `Condition` |
| Fórmula (cada medicamento) | `MedicationRequest` |
| Acta de entrega (cada medicamento entregado) | `MedicationDispense` |

Todos los recursos de un paciente vienen juntos dentro de un **`Bundle`**, y se conectan entre
sí por `id` (no vienen anidados). Por ejemplo, un `Encounter` no trae el paciente completo
adentro, trae una referencia: `"subject": {"reference": "Patient/123456789"}`.

```json
{
  "resourceType": "Bundle",
  "type": "collection",
  "total": 7,
  "entry": [
    { "resource": { "resourceType": "Patient", "id": "123456789", "...": "..." } },
    { "resource": { "resourceType": "Encounter", "id": "abc-123", "subject": {"reference": "Patient/123456789"}, "...": "..." } }
  ]
}
```

**Para consumirlo en tu app:** recorre `bundle["entry"]`, y por cada elemento mira
`resource["resourceType"]` para saber qué tipo de dato es y cómo procesarlo.

---

## 6. Para cuando se despliegue (no local)

Hoy el simulador corre en tu máquina (`localhost`). Cuando el equipo despliegue en la nube,
lo único que cambia es la URL base (`http://localhost:8000` → algo como
`https://simulador.miapp.com`) — los endpoints y el formato FHIR se mantienen igual.

**Recomendación:** en tu app central, no escribas `http://localhost:8000` directo en el
código. Ponlo en una variable de entorno o archivo de configuración (ej. `SIMULADOR_URL`),
para que cambiar de local a producción sea solo cambiar un valor, no el código.

---

## 7. Problemas comunes

**"No se puede conectar" / `Connection refused`**
→ Falta levantar `api.py`. Corre `uvicorn api:app --reload --port 8000` en una terminal y
déjala abierta.

**El endpoint devuelve 404**
→ Ese documento todavía no tiene datos. Genera algo primero desde la interfaz (pestaña
Citas) con ese mismo número de documento.

**El endpoint devuelve 401 Unauthorized**
→ Falta el header `X-API-Key`, o el valor no coincide con el que espera el servidor. Revisa
que estés mandando `X-API-Key: clave-dev-simulador` (o la clave que hayas configurado en
`SIMULADOR_API_KEY`).

**Cambié algo en `frontend/` (HTML/CSS/JS) y no se ve el cambio**
→ El navegador puede tener `app.js` o `style.css` en caché. Recarga forzando el refresco
(`Ctrl+Shift+R` o `Cmd+Shift+R`), no hace falta reiniciar `uvicorn` (son archivos estáticos,
se leen del disco en cada petición).

**Cambié algo en `api.py` o en `simulador/` y no se aplica**
→ Si corriste `uvicorn` sin `--reload`, para el proceso (`Ctrl+C`) y vuelve a correr
`uvicorn api:app --reload --port 8000`. Con `--reload`, los cambios en archivos `.py` se
aplican solos.

**Quiero empezar de cero**
→ Borra el archivo `simulador/simulador.db` y vuelve a correr `uvicorn`: las tablas se
recrean solas, vacías.

**Dos personas del equipo generando el mismo documento al mismo tiempo**
→ No hay problema de datos corruptos (SQLite maneja los accesos), pero sí pueden pisarse el
avance del reloj simulado o los datos de un mismo paciente. Para trabajar en paralelo sin
cruzarse, usen documentos distintos por persona.

**Con Docker, cambié código y no se refleja**
→ Si cambiaste `requirements.txt` o el `Dockerfile`, reconstruye la imagen:
`docker compose up --build`. Los cambios en `.py`, `.html`, `.css` o `.js` sí se recargan
solos gracias al volumen montado (y a `--reload` en el comando de `uvicorn`).

**`docker compose up` falla con "Cannot connect to the Docker daemon"**
→ Docker no está corriendo. Abre Docker Desktop (o inicia el servicio `docker` si estás en
Linux: `sudo systemctl start docker`) y vuelve a intentar.
