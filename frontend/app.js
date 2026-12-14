// Frontend propio del simulador (vanilla JS, sin framework). Consume la API de FastAPI
// (api.py) servida desde el mismo origen, así que fetch() no tiene problemas de CORS.

const API = "";

// Clave de API: debe coincidir con SIMULADOR_API_KEY en el servidor (api.py). El valor de
// desarrollo es "clave-dev-simulador" si no se configuró ninguna variable de entorno.
const API_KEY = "clave-dev-simulador";

const ESTADOS_CITA_LEGIBLE = {
  programada: "Programada",
  atendida: "Atendida",
  no_asistio: "No asistió",
};
const ESTADOS_FORMULA_LEGIBLE = {
  generada: "Pendiente de reclamo",
  dispensada_total: "Dispensada (total)",
  dispensada_parcial: "Dispensada (parcial)",
  vencida: "Vencida",
};
const ESTADOS_ACTA_LEGIBLE = {
  total: "Entrega total",
  parcial: "Entrega parcial",
};

let documentoActual = "";
let ultimoHistorial = null; // cache del historial simple del documento actual

// ---------------------------------------------------------------------------
// Utilidades
// ---------------------------------------------------------------------------

function codigo(prefijo, numero) {
  return `${prefijo}-${String(numero).padStart(6, "0")}`;
}

async function api(path, opciones = {}) {
  const respuesta = await fetch(API + path, {
    headers: { "Content-Type": "application/json", "X-API-Key": API_KEY },
    cache: "no-store", // nunca servir una respuesta vieja desde el caché HTTP del navegador
    ...opciones,
  });
  if (respuesta.status === 404) return null;
  if (!respuesta.ok) throw new Error(`Error ${respuesta.status} en ${path}`);
  return respuesta.json();
}

function mostrarMensaje(contenedorId, texto, tipo = "info") {
  const el = document.getElementById(contenedorId);
  el.innerHTML = `<div class="mensaje mensaje-${tipo}">${texto}</div>`;
}

// ---------------------------------------------------------------------------
// Encabezado: reloj simulado + cantidad de pacientes
// ---------------------------------------------------------------------------

async function actualizarEncabezado() {
  const reloj = await api("/simulador/reloj");
  document.getElementById("metrica-reloj").textContent = reloj.fecha_actual;
  const pacientes = await api("/simulador/pacientes");
  document.getElementById("metrica-pacientes").textContent = pacientes.documentos.length;
}

// ---------------------------------------------------------------------------
// Formatea para mostrar las 4 listas que el backend YA manda aplanadas y con
// códigos (/historial/simple). Aquí solo se humanizan etiquetas para la tabla
// (estados legibles, fechas más recientes primero) — el aplanado y las
// referencias cruzadas entre citas/diagnósticos/fórmulas/actas ya los calculó
// el servidor (api.py), no hay que recalcularlos aquí.
// ---------------------------------------------------------------------------

function porFechaDesc(a, b) {
  return (a.Fecha + (a.Hora || "")).localeCompare(b.Fecha + (b.Hora || "")) * -1;
}

function formatearCitas(citas) {
  return citas.map((c) => ({
    Código: c.codigo,
    Fecha: c.fecha,
    Hora: c.hora,
    IPS: c.ips_nombre,
    Médico: c.medico_nombre,
    Especialidad: c.especialidad,
    Estado: ESTADOS_CITA_LEGIBLE[c.estado] ?? c.estado,
  })).sort(porFechaDesc);
}

function formatearDiagnosticos(diagnosticos) {
  return diagnosticos.map((d) => ({
    Código: d.codigo,
    Fecha: d.fecha,
    "CIE-10": d.cie10,
    Descripción: d.descripcion,
    Tipo: d.tipo.charAt(0).toUpperCase() + d.tipo.slice(1),
    "Relacionado con antecedente": d.relacionado_con_antecedente ? "Sí" : "No",
    "Cita asociada": d.cita_codigo,
  })).sort(porFechaDesc);
}

function formatearFormulas(formulas) {
  return formulas.map((f) => ({
    Código: f.codigo,
    Fecha: f.fecha,
    Medicamentos: f.medicamentos.map((m) => m.nombre).join(", "),
    Estado: ESTADOS_FORMULA_LEGIBLE[f.estado] ?? f.estado,
    Vence: f.fecha_vencimiento,
    "Diagnóstico asociado": f.diagnostico_codigo,
  })).sort(porFechaDesc);
}

function formatearActas(actas) {
  return actas.map((a) => ({
    Código: a.codigo,
    Fecha: a.fecha,
    Droguería: a.drogueria_nombre,
    "Tipo de entrega": ESTADOS_ACTA_LEGIBLE[a.estado] ?? a.estado,
    "Medicamentos entregados": a.medicamentos_entregados.map((m) => m.nombre).join(", "),
    "Fórmula asociada": a.formula_codigo,
  })).sort(porFechaDesc);
}

// ---------------------------------------------------------------------------
// Tabla + filtros genéricos (multiselect tipo "chips")
// ---------------------------------------------------------------------------

function renderFiltros(contenedorId, filas, columnas, onCambiar) {
  const contenedor = document.getElementById(contenedorId);
  contenedor.innerHTML = "";
  const estado = {};

  for (const columna of columnas) {
    const valores = [...new Set(filas.map((f) => f[columna]))].sort();
    estado[columna] = new Set(valores);

    const grupo = document.createElement("div");
    grupo.className = "filtro-grupo";
    grupo.innerHTML = `<span>Filtrar por ${columna}</span>`;
    const opciones = document.createElement("div");
    opciones.className = "filtro-opciones";

    for (const valor of valores) {
      const chip = document.createElement("span");
      chip.className = "chip activo";
      chip.textContent = valor;
      chip.onclick = () => {
        if (estado[columna].has(valor)) {
          estado[columna].delete(valor);
          chip.classList.remove("activo");
        } else {
          estado[columna].add(valor);
          chip.classList.add("activo");
        }
        onCambiar(estado);
      };
      opciones.appendChild(chip);
    }
    grupo.appendChild(opciones);
    contenedor.appendChild(grupo);
  }
  return estado;
}

function filtrarFilas(filas, estadoFiltros) {
  return filas.filter((fila) =>
    Object.entries(estadoFiltros).every(([columna, valoresPermitidos]) => valoresPermitidos.has(fila[columna]))
  );
}

function renderTabla(contenedorId, filas) {
  const contenedor = document.getElementById(contenedorId);
  if (!filas.length) {
    contenedor.innerHTML = '<p class="vacio">Sin registros para mostrar.</p>';
    return;
  }
  const columnas = Object.keys(filas[0]);
  const encabezado = columnas.map((c) => `<th>${c}</th>`).join("");
  const filasHtml = filas
    .map((f) => `<tr>${columnas.map((c) => `<td>${f[c] ?? ""}</td>`).join("")}</tr>`)
    .join("");
  contenedor.innerHTML = `<table><thead><tr>${encabezado}</tr></thead><tbody>${filasHtml}</tbody></table>`;
}

function montarSeccionTabla(tipo, filas, columnasFiltro) {
  let filtroEstado = renderFiltros(`filtros-${tipo}`, filas, columnasFiltro, (nuevoFiltro) => {
    renderTabla(`tabla-${tipo}`, filtrarFilas(filas, nuevoFiltro));
  });
  renderTabla(`tabla-${tipo}`, filtrarFilas(filas, filtroEstado));
}

// ---------------------------------------------------------------------------
// Carga del historial del documento actual (usado por varias pestañas)
// ---------------------------------------------------------------------------

async function cargarHistorial() {
  if (!documentoActual) {
    ultimoHistorial = null;
    return null;
  }
  // Guarda la respuesta completa: historial anidado + las 4 listas ya planas
  // (citas, diagnosticos, formulas, actas) que calculó el servidor.
  ultimoHistorial = await api(`/simulador/pacientes/${documentoActual}/historial/simple`);
  return ultimoHistorial;
}

// ---------------------------------------------------------------------------
// PESTAÑA: CITAS
// ---------------------------------------------------------------------------

async function refrescarCitasExistentes() {
  const citas = await api(`/simulador/pacientes/${documentoActual}/citas/programadas`);
  const bloque = document.getElementById("bloque-citas-existentes");
  const select = document.getElementById("select-citas-existentes");
  if (!citas || citas.length === 0) {
    bloque.classList.add("oculto");
    return;
  }
  bloque.classList.remove("oculto");
  select.innerHTML = citas
    .map(
      (c, i) =>
        `<option value="${i}">${c.fecha} ${c.hora} · ${c.ips_nombre} · ${c.medico_nombre} (${c.especialidad})</option>`
    )
    .join("");
  select.dataset.citas = JSON.stringify(citas);
}

function mostrarCitaPendiente(cita) {
  document.getElementById("tarjeta-cita-pendiente").classList.remove("oculto");
  document.getElementById("texto-cita-pendiente").innerHTML =
    `<strong>Cita a confirmar</strong> — ${cita.fecha} ${cita.hora} · ${cita.ips_nombre} · ` +
    `${cita.medico_nombre} (${cita.especialidad})`;
  document.getElementById("tarjeta-cita-pendiente").dataset.cita = JSON.stringify(cita);
}

async function cargarTablaCitas() {
  const datos = ultimoHistorial ?? (await cargarHistorial());
  if (!datos) return;
  montarSeccionTabla("citas", formatearCitas(datos.citas), ["Estado", "Especialidad"]);

  document.getElementById("json-simple").textContent = JSON.stringify(datos.historial, null, 2);
  const bundle = await api(`/simulador/pacientes/${documentoActual}/historial`);
  document.getElementById("json-fhir").textContent = JSON.stringify(bundle, null, 2);
}

async function refrescarPestañaCitas() {
  if (!documentoActual) return;
  await refrescarCitasExistentes();
  await cargarTablaCitas();
}

// ---------------------------------------------------------------------------
// PESTAÑA: DIAGNÓSTICOS
// ---------------------------------------------------------------------------

async function refrescarPestañaDiagnosticos() {
  if (!documentoActual) return;
  const datos = ultimoHistorial ?? (await cargarHistorial());
  if (!datos) return;
  montarSeccionTabla("diagnosticos", formatearDiagnosticos(datos.diagnosticos), ["Tipo"]);
}

// ---------------------------------------------------------------------------
// PESTAÑA: FÓRMULAS
// ---------------------------------------------------------------------------

async function refrescarListaFormulasPendientes() {
  const pendientes = await api(`/simulador/pacientes/${documentoActual}/formulas/reclamables`);
  const contenedor = document.getElementById("lista-formulas-pendientes");
  if (!pendientes || pendientes.length === 0) {
    contenedor.innerHTML = '<p class="vacio">No hay fórmulas pendientes de reclamo.</p>';
    return;
  }
  const hoy = (await api("/simulador/reloj")).fecha_actual;
  contenedor.innerHTML = pendientes
    .map((f) => {
      const medicamentos = JSON.parse(f.medicamentos_json).map((m) => m.nombre).join(", ");
      return `
        <div class="fila-pendiente" data-id="${f.id}">
          <div class="info">
            <strong>${codigo("FORM", f.numero)} · ${medicamentos}</strong>
            <span>Formulada el ${f.fecha} · vence ${f.fecha_vencimiento}</span>
          </div>
          <div class="acciones">
            <input type="date" class="fecha-reclamo" value="${hoy}" />
            <button class="btn btn-primario btn-reclamar">Reclamar</button>
          </div>
        </div>`;
    })
    .join("");

  contenedor.querySelectorAll(".fila-pendiente").forEach((fila) => {
    fila.querySelector(".btn-reclamar").onclick = async () => {
      const formulaId = fila.dataset.id;
      const fecha = fila.querySelector(".fecha-reclamo").value;
      const resultado = await api(`/simulador/formulas/${formulaId}/reclamar`, {
        method: "POST",
        body: JSON.stringify({ documento: documentoActual, fecha }),
      });
      mostrarMensaje("mensaje-reclamo-azar", resultado.mensaje, resultado.ok ? "exito" : "error");
      ultimoHistorial = null; // los datos cambiaron: invalida el caché antes de refrescar
      await refrescarPestañaFormulas();
    };
  });
}

async function refrescarPestañaFormulas() {
  if (!documentoActual) return;
  const datos = ultimoHistorial ?? (await cargarHistorial());
  if (datos) {
    montarSeccionTabla("formulas", formatearFormulas(datos.formulas), ["Estado"]);
  }
  await refrescarListaFormulasPendientes();
}

// ---------------------------------------------------------------------------
// PESTAÑA: ACTAS
// ---------------------------------------------------------------------------

async function refrescarPestañaActas() {
  if (!documentoActual) return;
  const datos = ultimoHistorial ?? (await cargarHistorial());
  if (!datos) return;
  montarSeccionTabla("actas", formatearActas(datos.actas), ["Tipo de entrega"]);
}

document.getElementById("btn-recargar-actas").onclick = async () => {
  const boton = document.getElementById("btn-recargar-actas");
  boton.classList.add("girando");
  ultimoHistorial = null; // fuerza traer datos frescos, sin importar el caché
  await refrescarPestañaActas();
  setTimeout(() => boton.classList.remove("girando"), 500);
};

// ---------------------------------------------------------------------------
// PESTAÑA: LIMPIAR
// ---------------------------------------------------------------------------

async function refrescarPestañaLimpiar() {
  const pacientes = await api("/simulador/pacientes");
  const select = document.getElementById("select-documento-borrar");
  if (!pacientes || pacientes.documentos.length === 0) {
    select.innerHTML = "";
    document.getElementById("btn-borrar").disabled = true;
    return;
  }
  select.innerHTML = pacientes.documentos.map((d) => `<option value="${d}">${d}</option>`).join("");
  actualizarTextoConfirmarBorrar();
}

function actualizarTextoConfirmarBorrar() {
  const doc = document.getElementById("select-documento-borrar").value;
  document.getElementById("texto-confirmar-borrar").textContent =
    `Confirmo que quiero borrar TODOS los datos del documento ${doc}`;
}

// ---------------------------------------------------------------------------
// Pestañas: cambio de panel visible + recarga de datos de la pestaña activa
// ---------------------------------------------------------------------------

const REFRESCOS_POR_PESTAÑA = {
  citas: refrescarPestañaCitas,
  diagnosticos: refrescarPestañaDiagnosticos,
  formulas: refrescarPestañaFormulas,
  actas: refrescarPestañaActas,
  limpiar: refrescarPestañaLimpiar,
};

function activarTab(nombre) {
  document.querySelectorAll(".tab-btn").forEach((b) => b.classList.toggle("activa", b.dataset.tab === nombre));
  document.querySelectorAll(".tab-panel").forEach((p) => p.classList.toggle("activa", p.id === `panel-${nombre}`));
  REFRESCOS_POR_PESTAÑA[nombre]?.();
}

document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.onclick = () => activarTab(btn.dataset.tab);
});

// ---------------------------------------------------------------------------
// Campo de cédula global
// ---------------------------------------------------------------------------

async function actualizarEstadoPaciente() {
  const estadoEl = document.getElementById("estado-paciente");
  if (!documentoActual) {
    estadoEl.textContent = "";
    return;
  }
  const paciente = await api(`/simulador/pacientes/${documentoActual}/historial/simple`);
  estadoEl.textContent = paciente
    ? `EPS asignada: ${paciente.paciente.eps_id}`
    : "Este documento todavía no tiene datos generados — créalos desde la pestaña Citas.";
}

async function onDocumentoCambiado() {
  const valor = document.getElementById("input-documento").value.trim();
  documentoActual = valor;
  ultimoHistorial = null;

  await actualizarEstadoPaciente();
  if (!valor) return;

  const tabActiva = document.querySelector(".tab-btn.activa").dataset.tab;
  REFRESCOS_POR_PESTAÑA[tabActiva]?.();
}

document.getElementById("input-documento").addEventListener("keydown", (e) => {
  if (e.key === "Enter") onDocumentoCambiado();
});
document.getElementById("input-documento").addEventListener("blur", onDocumentoCambiado);

// ---------------------------------------------------------------------------
// Acciones: Citas
// ---------------------------------------------------------------------------

document.getElementById("btn-generar-cita").onclick = async () => {
  if (!documentoActual) return;
  const cita = await api(`/simulador/pacientes/${documentoActual}/citas`, { method: "POST" });
  mostrarCitaPendiente(cita);
};

document.getElementById("btn-usar-cita").onclick = () => {
  const select = document.getElementById("select-citas-existentes");
  const citas = JSON.parse(select.dataset.citas || "[]");
  const elegida = citas[Number(select.value)];
  if (elegida) mostrarCitaPendiente(elegida);
};

async function confirmarAsistencia(asistio) {
  const tarjeta = document.getElementById("tarjeta-cita-pendiente");
  const cita = JSON.parse(tarjeta.dataset.cita || "{}");
  const resultado = await api(`/simulador/citas/${cita.id}/confirmar`, {
    method: "POST",
    body: JSON.stringify({ documento: documentoActual, asistio }),
  });
  if (resultado.asistio) {
    const cantidad = JSON.parse(resultado.formula.medicamentos_json).length;
    mostrarMensaje(
      "mensaje-cita",
      `Cita atendida. Diagnóstico: ${resultado.diagnostico.cie10} – ${resultado.diagnostico.descripcion}. ` +
        `Fórmula generada con ${cantidad} medicamento(s).`,
      "exito"
    );
  } else {
    mostrarMensaje("mensaje-cita", "Cita marcada como NO ASISTIÓ. No se generó diagnóstico ni fórmula.", "info");
  }
  tarjeta.classList.add("oculto");
  ultimoHistorial = null; // los datos cambiaron: invalida el caché antes de refrescar
  await actualizarEstadoPaciente();
  await actualizarEncabezado();
  await refrescarPestañaCitas();
}

document.getElementById("btn-asistio").onclick = () => confirmarAsistencia(true);
document.getElementById("btn-no-asistio").onclick = () => confirmarAsistencia(false);

document.getElementById("btn-avanzar-azar").onclick = async () => {
  if (!documentoActual) return;
  mostrarMensaje("mensaje-avance", "Generando 5 avances...", "info");
  await api(`/simulador/pacientes/${documentoActual}/avanzar?veces=5`, { method: "POST" });
  mostrarMensaje("mensaje-avance", `Se generaron 5 avances al azar para el documento ${documentoActual}.`, "exito");
  ultimoHistorial = null; // los datos cambiaron: invalida el caché antes de refrescar
  await actualizarEstadoPaciente();
  await actualizarEncabezado();
  await refrescarPestañaCitas();
};

// ---------------------------------------------------------------------------
// Acciones: Fórmulas
// ---------------------------------------------------------------------------

document.getElementById("btn-reclamar-azar").onclick = async () => {
  if (!documentoActual) return;
  const resultado = await api(`/simulador/pacientes/${documentoActual}/formulas/reclamar_azar`, { method: "POST" });
  mostrarMensaje(
    "mensaje-reclamo-azar",
    `Se reclamaron ${resultado.reclamadas} fórmula(s) al azar en la fecha ${resultado.fecha}.`,
    "exito"
  );
  ultimoHistorial = null; // los datos cambiaron: invalida el caché antes de refrescar
  await refrescarPestañaFormulas();
};

// ---------------------------------------------------------------------------
// Acciones: Limpiar
// ---------------------------------------------------------------------------

document.getElementById("select-documento-borrar").addEventListener("change", actualizarTextoConfirmarBorrar);

document.getElementById("check-confirmar-borrar").addEventListener("change", (e) => {
  document.getElementById("btn-borrar").disabled = !e.target.checked;
});

document.getElementById("btn-borrar").onclick = async () => {
  const doc = document.getElementById("select-documento-borrar").value;
  await api(`/simulador/pacientes/${doc}`, { method: "DELETE" });
  mostrarMensaje("mensaje-borrar", `Datos del documento ${doc} eliminados correctamente.`, "exito");
  document.getElementById("check-confirmar-borrar").checked = false;
  document.getElementById("btn-borrar").disabled = true;
  if (doc === documentoActual) {
    ultimoHistorial = null; // se borró el documento que estaba en caché
    await actualizarEstadoPaciente();
  }
  await actualizarEncabezado();
  await refrescarPestañaLimpiar();
};

// ---------------------------------------------------------------------------
// Arranque
// ---------------------------------------------------------------------------

actualizarEncabezado();
