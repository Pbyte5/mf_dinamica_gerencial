# Proyecto Integrador — Tracker de atención en salud (nombre pendiente)

> Este archivo resume todo el contexto y las decisiones tomadas hasta ahora, para que
> Claude Code (u otra persona del equipo) pueda continuar el trabajo sin perder el hilo.

## 1. Contexto académico

Proyecto Integrador de Ruta Avanzada (CodeUp Riwi), entrega límite: **10 de enero de 2026**.
Equipo de 6 personas, formación básica/intermedia en Python, IA, frontend, bases de datos,
algo de Snowflake/AWS/Airflow/Kafka/Spark/Docker entre distintos integrantes.

Requisitos obligatorios del enunciado oficial (resumen):
- App web funcional con Frontend + Backend + persistencia + lógica de negocio + IA.
- No puede ser solo CRUD: debe tener lógica de negocio identificable.
- Arquitectura obligatoria: Clean, Hexagonal o Layered.
- Scrum obligatorio, Git obligatorio (ramas + PRs), desplegado en nube pública.
- MVP bien construido > solución extensa e incompleta (esto se evalúa explícitamente así).
- Documento técnico (español e inglés), mockups, pitch comercial (inglés) y pitch técnico (español).
- Evaluación también es **individual**: cada integrante debe poder explicar y defender
  cualquier parte de la solución.

## 2. De dónde partimos (y por qué se recortó)

La idea original ("FarmaVoz IA") era una plataforma completa de historia clínica personal:
app móvil (Flutter) + panel web (React), OCR de recetas y laboratorios, asistente de IA
conversacional, permisos granulares multi-rol, auditoría completa, accesibilidad por voz, etc.

**Diagnóstico:** ese alcance es de nivel "producto con equipo dedicado durante meses", no de
"6 personas en ~4 semanas". Se decidió recortar a un MVP mucho más chico pero completo de
punta a punta.

## 3. Idea actual del MVP (la que se está construyendo)

Un **tracker de 4 etapas encadenadas** para el recorrido de atención de un paciente:

```
Cita médica → Diagnóstico → Fórmula médica → Acta de entrega de medicamentos
```

Puntos clave de diseño ya decididos:

- **El paciente no ingresa estos datos a mano.** Los eventos llegan "automáticamente" desde
  un simulador que hace de EPS/IPS/droguería (ver sección 4). La app central solo los recibe,
  organiza y muestra.
- **No se construye integración real con EPS/IPS reales** (es inviable para un proyecto
  académico: no hay acceso, no hay estándar único, es un problema regulatorio además de
  técnico). Se usa un simulador propio como sustituto honesto, declarado explícitamente como
  tal en la documentación y en la sustentación.
- Cada evento lleva su **entidad de origen** (EPS / IPS / droguería), para demostrar que la
  centralización funciona sin importar qué EPS tenga el paciente ni dónde reclame medicamentos.
- No se descartó, pero quedó como **mejora posterior**: repositorio de documentos sueltos,
  OCR, asistente conversacional, app móvil separada, permisos granulares multi-rol avanzados.

## 4. El simulador (herramienta de APOYO, no es "el producto" que se evalúa)

Ya construido y probado. Vive en el paquete `simulador/` (modularizado), con `api.py` en la
raíz como punto de entrada (sirve la API y la interfaz web juntas):

- `simulador/catalogos.py` — catálogos base: diagnósticos (CIE-10 reales, divididos en
  crónicos/agudos), medicamentos (nombre genérico real + CUM ficticio), EPS, IPS (afiliadas a
  una EPS), droguerías (afiliadas a una EPS, distintas de las IPS), médicos (afiliados a una IPS).
- `simulador/base_datos.py` — persistencia en SQLite (`simulador/simulador.db`), para que los
  datos sobrevivan entre ejecuciones y se puedan compartir con el equipo. Cada cita,
  diagnóstico, fórmula y acta tiene dos identificadores: `id` (UUID interno, usado en
  relaciones y en el FHIR) y `numero` (entero autoincremental, inmune a reutilización aunque
  se borren registros — se muestra en la interfaz como código legible vía `db.codigo(prefijo,
  numero)`, ej. `CITA-000001`, `DIAG-000001`, `FORM-000001`, `ACTA-000001`). **Importante:**
  si ya tienes un `simulador.db` de antes de este cambio, bórralo — el esquema nuevo no es
  compatible con bases de datos viejas (hay que correr `init_db()` de cero).
- `simulador/generador.py` — lógica de generación/avance:
  - Hay un **reloj simulado** que avanza 1-7 días cada vez que se genera/avanza.
  - Cita → diagnóstico → fórmula ocurren el mismo día (misma consulta, es realista).
  - El **acta de entrega NO es inmediata**: al crear la fórmula se decide de una vez, entre 4
    opciones, cuándo (o si) el paciente la reclamará: **mismo día** (25%), **a los días**
    1-10 (40%), **a las semanas** 11-30 (35%), o **nunca** por su cuenta (15%, probabilidad
    aparte) — pero el acta solo se genera cuando el reloj simulado alcanza esa fecha.
  - Toda fórmula tiene **fecha de vencimiento** (20-30 días). Si nadie la reclama a tiempo,
    se marca automáticamente como `vencida`.
  - Hay un **reclamo manual** (`generador.reclamar_formula_manual`) para forzar, desde la
    interfaz, el reclamo de una fórmula pendiente en una fecha puntual — respeta la regla de
    que no se puede reclamar una fórmula ya vencida.
  - Lógica de "antecedentes": si el paciente ya tiene un diagnóstico crónico, hay probabilidad
    de que un nuevo diagnóstico lo retome (simulando que el médico sí revisó la historia), o
    que aparezca un diagnóstico agudo independiente (simulando que no era relevante revisarla).
  - **Coherencia diagnóstico-especialidad**: cada diagnóstico en `catalogos.DIAGNOSTICOS` lista
    qué especialidades lo pueden formular (`"especialidades"`). Medicina General ve de todo;
    un especialista (Endocrinología, Neumología, Pediatría, Medicina Interna) solo diagnostica
    lo propio de su área — nunca le va a salir, por ejemplo, un esguince de tobillo a un
    endocrinólogo. Si la especialidad no tiene ningún agudo propio en el catálogo, la cita se
    resuelve como seguimiento de su crónico (retomando uno previo o inaugurándolo), en vez de
    inventarle un motivo de consulta ajeno a su área.
- `simulador/fhir.py` — **adaptador a formato HL7 FHIR (simplificado)**: traduce el historial
  interno a la misma forma en que un sistema de salud real (ej. Dinámica Gerencial, o la
  plataforma nacional IHCE) expondría esos datos — recursos `Patient`, `Encounter`,
  `Condition`, `MedicationRequest`, `MedicationDispense`, agrupados en un `Bundle` (con `id`,
  `timestamp` y `entry[].fullUrl`). No es el estándar FHIR completo — decisión consciente de
  alcance, no un olvido. Específicamente, **no se implementó** (y no hace falta para lo que
  se evalúa):
  - `Practitioner` / `Organization` / `Coverage` como recursos propios — hoy médico, IPS,
    droguería y EPS son texto plano (`display`) dentro de otros recursos, no referencias a
    recursos reales. Convertirlos exigiría deduplicar entidades repetidas entre citas.
  - Catálogos de códigos externos de HL7 (`v3-ActCode` para `Encounter.class`, etc.).
  - Datos demográficos del paciente (`name`, `gender`, `birthDate`) — el simulador nunca los
    guardó por diseño (solo documento + EPS); agregarlos es cambiar el modelo de datos, no
    el formato FHIR.
  - Validación de conformidad contra los perfiles oficiales de IHCE (necesita el validador
    oficial de Minsalud/HL7, herramienta externa).

  Sí se corrigieron los errores/huecos que eran gratis de arreglar: `Condition.clinicalStatus`
  usaba por error el tipo crónico/agudo (ahora eso va en `category`, y `clinicalStatus` usa el
  código estándar `active`), y `subject` (referencia al paciente) faltaba en `Condition` y
  `MedicationDispense`.
- `api.py` — **API HTTP (FastAPI)**, punto de entrada único del proyecto. Expone el simulador
  por red, para que la app central pueda consultarlo sin importar este código en Python.
  Corre en local por ahora (`uvicorn api:app --port 8000`); el día que se despliegue, solo
  cambia la URL, no el contrato. Endpoint de lectura principal:
  `GET /simulador/pacientes/{documento}/historial` (Bundle FHIR). `/historial/simple` expone
  **todo**: el historial anidado original más las 4 categorías ya separadas y planas (`citas`,
  `diagnosticos`, `formulas`, `actas`, cada una con su código y el código de su padre) —
  también hay un endpoint `GET` individual por cada una de esas 4 categorías, por si solo se
  necesita una sin traer el resto. Además `/simulador/pacientes`, `/simulador/reloj`, y
  endpoints de **escritura** (avanzar, generar cita, confirmar asistencia, reclamar fórmula,
  reclamar al azar, borrar paciente), que son los que usa la interfaz web. Todos los
  endpoints bajo `/simulador/*` exigen el header `X-API-Key` (clave fija de desarrollo:
  `clave-dev-simulador`, configurable vía la variable de entorno `SIMULADOR_API_KEY`) —
  sin él, responden 401. El frontend estático montado en `/` NO pide esta clave (solo los
  endpoints de datos la piden). Al final del archivo monta `frontend/` como archivos
  estáticos, sirviéndolo en `/`.
- `frontend/` — **interfaz web (HTML + CSS + JS puro, sin frameworks)**. 5 pestañas, una por
  entidad (cada una agrupa generar/gestionar + consultar + filtrar esa entidad en un solo
  lugar, en vez de repartirlo entre pestañas separadas):
  - **Citas**: avance automático del reloj, crear/confirmar citas a mano (con botones
    Sí/No asistió), historial filtrable por estado y especialidad, y las vistas JSON
    (simple y HL7 FHIR) del historial completo del paciente.
  - **Diagnósticos**: historial filtrable por tipo (se generan junto con la cita, no se
    crean en esta pestaña).
  - **Fórmulas**: historial filtrable por estado + el bloque para reclamar una pendiente
    (cada fórmula pendiente en su propia tarjeta, con botón de reclamo pegado al lado).
  - **Actas y reclamos**: historial filtrable por tipo de entrega (se generan al reclamar
    una fórmula, no se crean en esta pestaña).
  - **Limpiar**: borra solo los datos de un documento puntual.

  Consume `api.py` por `fetch()` desde el mismo origen (sin problemas de CORS). Se abre solo
  corriendo `uvicorn api:app` y entrando a `http://localhost:8000/` — no depende de Streamlit
  ni de ninguna otra librería de interfaz (se usó y se descartó deliberadamente, para quedar
  con un único frontend sin frameworks).
- `Dockerfile` / `docker-compose.yml` — alternativa a correr con Python instalado: levanta
  `api.py` (API + interfaz web) en un contenedor, con el código y la base de datos
  compartidos vía volumen montado, con `docker compose up`. Útil para quien no quiera
  instalar Python/dependencias localmente, o para desplegar más adelante. Ver
  [`MANUAL.md`](MANUAL.md).

**Importante:** el tiempo de desarrollo del equipo debe ir principalmente a la app central
(sección 5), no a seguir sofisticando el simulador. El simulador ya cumple su función.

## 5. Lo que falta por construir: la app central (esto SÍ es lo que se evalúa)

Pendiente de diseñar/construir:

- **Modelo de datos** de la app central (tablas: pacientes, citas, diagnósticos, fórmulas,
  actas, entidades/instituciones, permisos de acceso).
- **Contrato de API de ingesta**: YA EXISTE del lado del simulador (`api.py`,
  `GET /simulador/pacientes/{documento}/historial`, devuelve Bundle FHIR). Falta construir el
  lado de la app central: que "extraiga" (pull) ese historial y lo procese con lógica de
  **upsert por ID externo** (los `id` de cada recurso FHIR ya sirven como ese id externo, para
  no duplicar ni perder datos al re-sincronizar).
- **Arquitectura obligatoria**: elegir entre Clean / Hexagonal / Layered y justificarla.
- **Backend**: lógica de negocio, endpoints, validaciones, permisos.
- **Frontend**: una sola app web (se recomendó NO duplicar esfuerzo en app móvil + web
  separadas), con línea de tiempo del paciente como vista principal.
- **Componente de IA** (obligatorio usarlo en el proceso; opcional como feature del producto):
  la recomendación fue elegir UNO bien hecho en vez de varios a medias — el más defendible es
  OCR + estructuración de una fórmula médica con confirmación humana antes de guardarla.
- **Stack sugerido** (por lo que el equipo ya conoce): Python (FastAPI o Django) + PostgreSQL +
  Docker + una sola app web en frontend. AWS si alguien del equipo ya lo maneja bien.

## 6. Decisiones de alcance que NO se deben revertir sin pensarlo dos veces

- Una sola app web, no móvil + web por separado.
- No se integra con EPS/IPS/droguerías reales bajo ninguna circunstancia.
- El simulador es apoyo, no el producto evaluado — no invertir de más ahí.
- Kafka/Spark/Airflow/Snowflake: solo si queda tiempo y se puede justificar con un caso de uso
  real (ej. Kafka como transporte simulador→app central); nunca meterlos "porque sí".
- Prioridad: un MVP chico y completo de punta a punta > muchas funcionalidades a medias (el
  enunciado académico lo pide explícitamente así).

## 7. Próximo paso sugerido

Diseñar el modelo de datos completo de la app central + el contrato de la API de ingesta,
y luego empezar el backend (arquitectura, entidades, upsert por ID externo).
