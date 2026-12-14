# El simulador, explicado simple para el equipo

> Este documento es la versión corta y en palabras simples. Para el detalle técnico completo
> está [`CLAUDE.md`](CLAUDE.md), y para el paso a paso de instalación/uso está
> [`MANUAL.md`](MANUAL.md). Este archivo es para que cualquiera del equipo entienda, en 10
> minutos, qué es esto y cómo conectarse.

---

## 1. ¿Qué es esto?

Un **generador de datos de prueba falsos pero realistas**, para que el equipo tenga con qué
construir y probar la app real (la que sí se evalúa) sin depender de datos de pacientes reales
ni de acceso a una EPS/IPS de verdad (algo que, de todas formas, no podríamos conseguir para
un proyecto académico).

**No es el producto final.** Es una herramienta de apoyo. El producto que se evalúa es la
**app central**, que todavía hay que construir.

## 2. ¿Para qué sirve?

El proyecto completo necesita mostrar la historia de atención de un paciente: cuándo tuvo una
cita, qué le diagnosticaron, qué le formularon, y si ya reclamó los medicamentos. Pero el
paciente no escribe esa información a mano — en la vida real, esos datos **ya existen** en
sistemas de las EPS/IPS/droguerías, y la app central solo los **recibe, organiza y muestra**.

El simulador hace el papel de esas EPS/IPS/droguerías: genera esa información como si ya
existiera en algún sistema de salud real, para que la app central la consuma.

## 3. ¿Cómo está construido?

```
Simualdor/
├── api.py          ← el servidor: expone los datos por internet (HTTP) y sirve la página web
├── frontend/        ← la interfaz web (lo que ves en el navegador)
└── simulador/        ← el motor: genera los datos y los guarda
```

- **`simulador/`** (el motor): decide qué pasa — crea citas, decide diagnósticos, arma
  fórmulas, simula cuándo se reclama un medicamento — y lo guarda en un archivo de base de
  datos (SQLite, un archivo simple, no necesita instalar nada aparte).
- **`api.py`** (el servidor): es la puerta de entrada. Cualquier programa (incluida la futura
  app central) le puede preguntar "dame el historial del paciente X" y responde en formato
  JSON. También sirve la página web.
- **`frontend/`** (la interfaz): una página web simple (HTML, CSS y JavaScript, sin librerías
  complicadas) para que una persona genere y revise datos a mano, con botones, sin escribir
  código.

## 4. ¿Qué datos tiene?

Cuatro "cosas" encadenadas, en este orden:

```
Cita médica → Diagnóstico → Fórmula médica → Acta de entrega de medicamentos
```

- **Cita**: cuándo, con qué médico, en qué IPS.
- **Diagnóstico**: qué le encontraron (siempre coherente con la especialidad del médico —
  un endocrinólogo no te va a diagnosticar un esguince).
- **Fórmula**: qué medicamentos le mandaron.
- **Acta de entrega**: si fue a reclamar los medicamentos a la droguería, cuándo, y si le
  dieron todo o solo una parte.

Cada una de estas 4 cosas tiene un **código fácil de leer** (como `CITA-000001`,
`FORM-000045`) para que sea fácil hablar de un registro puntual sin tener que copiar códigos
larguísimos internos.

## 5. ¿Por qué se construyó así?

- **El paciente no mete datos a mano** → porque así funciona en la vida real, y además la app
  central tiene que aprender a *recibir* datos de otro sistema, no a pedírselos al usuario.
- **Hay un reloj simulado que avanza solo** → para que las 4 etapas no aparezcan todas de
  golpe el mismo día, como pasaría en la vida real (uno no reclama la fórmula el mismo día
  siempre, a veces se demora semanas, o nunca la reclama).
- **No se conecta con una EPS/IPS real** → es ilegal/imposible conseguir acceso a eso para un
  proyecto académico. El simulador es un sustituto honesto, declarado como tal.

## 6. ¿Dónde vive y cómo se corre?

Corre en tu propia máquina (o en un contenedor Docker). Un solo comando:

```bash
uvicorn api:app --reload --port 8000
```

Y se abre en el navegador en `http://localhost:8000/`. Ver [`MANUAL.md`](MANUAL.md) para el
paso a paso completo (incluyendo Windows).

## 7. Los endpoints (las "direcciones" para pedir datos)

Todo esto se pide por HTTP, con el header **`X-API-Key: clave-dev-simulador`** en cada
petición (sin eso, la respuesta es un error 401 — ver sección 9).

| Pides esto... | ...y te da |
|---|---|
| `GET /simulador/pacientes/{documento}/historial` | Todo el historial del paciente, en formato HL7 FHIR (el estándar de salud, ver sección 10) |
| `GET /simulador/pacientes/{documento}/historial/simple` | Lo mismo, pero en un formato más simple, con las citas/diagnósticos/fórmulas/actas ya separadas |
| `GET /simulador/pacientes/{documento}/citas` | Solo las citas |
| `GET /simulador/pacientes/{documento}/diagnosticos` | Solo los diagnósticos |
| `GET /simulador/pacientes/{documento}/formulas` | Solo las fórmulas |
| `GET /simulador/pacientes/{documento}/actas` | Solo las actas de entrega |
| `GET /simulador/pacientes` | La lista de todos los pacientes que ya tienen datos |
| `GET /simulador/reloj` | La fecha de "hoy" según el reloj simulado |

También hay endpoints para **generar** datos (crear una cita, confirmar si el paciente
asistió, reclamar una fórmula, borrar un paciente) — el detalle completo está en
[`MANUAL.md`](MANUAL.md#4-conectar-tu-app-al-simulador-api-http).

## 8. ¿Cómo se conecta la app central (o cualquier otra app) a esto?

Tres cosas: una **URL**, una **clave**, y pedir con `GET` o `POST` como cualquier petición web.

```python
import requests

respuesta = requests.get(
    "http://localhost:8000/simulador/pacientes/123456789/historial",
    headers={"X-API-Key": "clave-dev-simulador"},
)
datos = respuesta.json()
```

```javascript
const respuesta = await fetch("http://localhost:8000/simulador/pacientes/123456789/historial", {
  headers: { "X-API-Key": "clave-dev-simulador" },
});
const datos = await respuesta.json();
```

Eso es todo. No hay que instalar nada del simulador ni importar su código — solo hacer una
petición HTTP normal, desde cualquier lenguaje.

## 9. ¿Qué es esa "clave" (`X-API-Key`)?

Es como una contraseña fija que hay que mandar en cada petición, para que no cualquiera pueda
leer o modificar los datos. El simulador la revisa antes de hacer nada: si no coincide,
responde "401 - no autorizado" y no hace nada más.

- La clave de desarrollo es: `clave-dev-simulador`.
- Se puede cambiar definiendo `SIMULADOR_API_KEY` antes de correr el servidor.
- **Nunca se escribe directo en el código** — se guarda como variable de entorno, para que
  cambiarla sea editar configuración, no tocar código.

## 10. ¿Qué es eso del formato "HL7 FHIR" y por qué importa?

En Colombia, los sistemas de salud reales (como Dinámica Gerencial, usado en más de 300
clínicas) están **obligados por ley** a intercambiar información usando un formato llamado
**HL7 FHIR**. No es un formato libre — tiene una forma fija que hay que respetar.

### La idea central de FHIR, en una frase

**Cada "cosa" es su propio paquete con nombre, y los paquetes se conectan por referencia, no
metiendo uno dentro del otro.**

En vez de un JSON gigante todo anidado:
```json
{ "paciente": { "citas": [ { "diagnostico": { "formula": { ... } } } ] } }
```

FHIR arma **paquetes separados** (llamados "recursos"), cada uno con una etiqueta que dice
qué es, y se conectan apuntándose entre sí por su `id`:

```json
{
  "resourceType": "Bundle",
  "entry": [
    { "resource": { "resourceType": "Patient", "id": "123" } },
    { "resource": { "resourceType": "Encounter", "id": "abc",
        "subject": { "reference": "Patient/123" } } }
  ]
}
```

Aquí, el `Encounter` (la cita) no trae el paciente completo metido adentro — solo dice "soy de
`Patient/123`". Si necesitas los datos del paciente, los buscas por separado. Es como una base
de datos relacional, pero en JSON: tablas separadas que se conectan por un id, no todo
mezclado en un solo documento gigante.

### La tabla de equivalencias que usa este simulador

| Lo que tú conoces | Su nombre en FHIR |
|---|---|
| Paciente | `Patient` |
| Cita | `Encounter` |
| Diagnóstico | `Condition` |
| Fórmula (cada medicamento) | `MedicationRequest` |
| Acta de entrega (cada medicamento entregado) | `MedicationDispense` |

Y todos esos "paquetes" relacionados a un mismo paciente se agrupan en un **`Bundle`**
(piensa en esto como "la caja que contiene todos los paquetes de una consulta").

### ¿Por qué el simulador hace esto si es más complicado que un JSON simple?

Porque así es como la app central tendrá que aprender a leer datos **si algún día se conecta
a un sistema de salud real** — practicar con esto ahora, en un entorno controlado, es gratis;
aprenderlo en producción con datos reales, no.

**Importante:** el simulador no implementa el estándar FHIR al 100% (eso le faltarían varios
campos y recursos que no son necesarios para lo que el proyecto evalúa). Lo que sí tiene es
la *forma* correcta — suficiente para practicar cómo se consume, que es el objetivo.

---

## En resumen

| Pregunta | Respuesta corta |
|---|---|
| ¿Qué es? | Un generador de datos de prueba de salud, falsos pero realistas |
| ¿Para qué? | Para que la app central tenga con qué trabajar sin tocar datos reales |
| ¿Qué tiene? | Citas → Diagnósticos → Fórmulas → Actas de entrega, encadenados |
| ¿Cómo se usa? | Por una página web (`http://localhost:8000/`) o por API (HTTP + JSON) |
| ¿Cómo me conecto? | `GET`/`POST` con el header `X-API-Key: clave-dev-simulador` |
| ¿En qué formato habla? | JSON, en dos sabores: simple, y HL7 FHIR (el estándar real de salud) |
