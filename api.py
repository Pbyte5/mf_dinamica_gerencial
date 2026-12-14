# -*- coding: utf-8 -*-
"""
API del simulador (FastAPI).

Expone por HTTP los mismos datos y acciones que ya tiene el simulador, para que otra app
(la app central, cuando exista) los consuma sin importar este código en Python — y para que
el frontend propio en frontend/ (HTML + CSS + JS, sin framework) funcione contra esta misma API.

Hoy corre en local (http://localhost:8000), pero esa es justamente la idea: quien lo consuma
siempre apunta a una URL, sin importar si el simulador está en la misma máquina o desplegado
en la nube más adelante — solo cambiaría la URL, no la forma de consumirlo.

Autenticación: todos los endpoints bajo /simulador/* piden una clave simple en el header
`X-API-Key` (ver verificar_api_key() más abajo). Es deliberadamente simple —una sola clave
fija, no un sistema de usuarios— porque el simulador no maneja datos reales de pacientes;
el objetivo es solo imitar el patrón real (toda integración de salud en Colombia exige
autenticación por token) para que el equipo practique conectándose así desde la app central.

Para correrlo:
    pip install fastapi uvicorn
    uvicorn api:app --reload --port 8000

Luego abre http://localhost:8000/ para el frontend, o http://localhost:8000/docs para la
documentación interactiva de la API.
"""

import os
import random

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from simulador import base_datos as db
from simulador import generador
from simulador import fhir

# Clave de API: en desarrollo usa el valor por defecto; en un despliegue real, define la
# variable de entorno SIMULADOR_API_KEY con un valor propio (nunca dejes el default puesto).
API_KEY = os.environ.get("SIMULADOR_API_KEY", "clave-dev-simulador")


def verificar_api_key(x_api_key: str = Header(None)):
    """Dependencia de FastAPI: exige el header 'X-API-Key' en cada petición a /simulador/*.
    Si no coincide, corta la petición con 401 antes de llegar al endpoint."""
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Falta o es inválido el header X-API-Key.")


app = FastAPI(
    title="Simulador - Historial de atención",
    description="Herramienta de apoyo: expone datos simulados de cita→diagnóstico→fórmula→acta.",
)

router = APIRouter(dependencies=[Depends(verificar_api_key)])


@app.on_event("startup")
def al_iniciar():
    """Crea las tablas de la base de datos si todavía no existen."""
    db.init_db()


# ---------------------------------------------------------------------------
# Lectura: reloj, lista de pacientes, historial (FHIR y simple).
# ---------------------------------------------------------------------------

@router.get("/simulador/reloj")
def reloj_actual():
    """Fecha actual del reloj simulado."""
    return {"fecha_actual": db.get_fecha_actual()}


@router.get("/simulador/pacientes")
def listar_pacientes():
    """Documentos de todos los pacientes que ya tienen datos generados."""
    return {"documentos": db.listar_documentos()}


@router.get("/simulador/pacientes/{documento}/historial")
def historial_fhir(documento: str):
    """Historial completo del paciente, en formato HL7 FHIR (Bundle)."""
    bundle = fhir.historial_a_bundle(documento)
    if bundle is None:
        raise HTTPException(status_code=404, detail="Paciente no encontrado.")
    return bundle


def _aplanar_historial(historial):
    """Convierte el historial anidado (cita -> diagnóstico -> fórmula -> acta) en 4 listas
    independientes y planas, cada una con su código legible y el código de a qué registro
    del nivel anterior pertenece. Así quien consuma la API no tiene que recorrer la
    estructura anidada para sacar, por ejemplo, solo las fórmulas de un paciente."""
    citas, diagnosticos, formulas, actas = [], [], [], []

    for cita in historial:
        codigo_cita = db.codigo("CITA", cita["numero"])
        cita_plano = {k: v for k, v in cita.items() if k != "diagnostico"}
        cita_plano["codigo"] = codigo_cita
        citas.append(cita_plano)

        diag = cita.get("diagnostico")
        if not diag:
            continue
        codigo_diag = db.codigo("DIAG", diag["numero"])
        diag_plano = {k: v for k, v in diag.items() if k != "formula"}
        diag_plano["codigo"] = codigo_diag
        diag_plano["cita_codigo"] = codigo_cita
        diagnosticos.append(diag_plano)

        formula = diag.get("formula")
        if not formula:
            continue
        codigo_formula = db.codigo("FORM", formula["numero"])
        formula_plano = {k: v for k, v in formula.items() if k != "acta_entrega"}
        formula_plano["codigo"] = codigo_formula
        formula_plano["diagnostico_codigo"] = codigo_diag
        formulas.append(formula_plano)

        acta = formula.get("acta_entrega")
        if not acta:
            continue
        acta_plano = dict(acta)
        acta_plano["codigo"] = db.codigo("ACTA", acta["numero"])
        acta_plano["formula_codigo"] = codigo_formula
        actas.append(acta_plano)

    return citas, diagnosticos, formulas, actas


@router.get("/simulador/pacientes/{documento}/historial/simple")
def historial_simple(documento: str):
    """Historial en el formato simple propio del simulador (sin FHIR). Expone TODO:
    el historial anidado original (cita -> diagnóstico -> fórmula -> acta) y, además,
    las 4 categorías ya separadas y planas (citas, diagnosticos, formulas, actas), listas
    para que la app que lo consuma no tenga que recorrer la estructura anidada."""
    paciente = db.get_paciente(documento)
    if paciente is None:
        raise HTTPException(status_code=404, detail="Paciente no encontrado.")
    historial = db.get_historial_completo(documento)
    citas, diagnosticos, formulas, actas = _aplanar_historial(historial)
    return {
        "paciente": paciente,
        "historial": historial,
        "citas": citas,
        "diagnosticos": diagnosticos,
        "formulas": formulas,
        "actas": actas,
    }


def _categoria_o_404(documento, indice):
    """Helper para los 4 endpoints de categoría individual de abajo: valida que el paciente
    exista y devuelve solo una de las 4 listas aplanadas (0=citas, 1=diagnosticos, etc)."""
    if db.get_paciente(documento) is None:
        raise HTTPException(status_code=404, detail="Paciente no encontrado.")
    return _aplanar_historial(db.get_historial_completo(documento))[indice]


@router.get("/simulador/pacientes/{documento}/citas")
def citas_paciente(documento: str):
    """Solo las citas del paciente, planas (sin diagnóstico/fórmula/acta anidados)."""
    return _categoria_o_404(documento, 0)


@router.get("/simulador/pacientes/{documento}/diagnosticos")
def diagnosticos_paciente(documento: str):
    """Solo los diagnósticos del paciente, planos, cada uno con el código de su cita."""
    return _categoria_o_404(documento, 1)


@router.get("/simulador/pacientes/{documento}/formulas")
def formulas_paciente(documento: str):
    """Solo las fórmulas del paciente, planas, cada una con el código de su diagnóstico."""
    return _categoria_o_404(documento, 2)


@router.get("/simulador/pacientes/{documento}/actas")
def actas_paciente(documento: str):
    """Solo las actas de entrega del paciente, planas, cada una con el código de su fórmula."""
    return _categoria_o_404(documento, 3)


# ---------------------------------------------------------------------------
# Acciones sobre Citas.
# ---------------------------------------------------------------------------

class ConfirmarCitaBody(BaseModel):
    documento: str
    asistio: bool


@router.post("/simulador/pacientes/{documento}/avanzar")
def avanzar(documento: str, veces: int = 1):
    """Avanza el reloj simulado la cantidad de veces indicada (1 por defecto), resolviendo
    lo que corresponda cada vez. Lo usa tanto el avance individual como la población rápida."""
    eventos = []
    for _ in range(max(1, veces)):
        eventos.extend(generador.avanzar(documento))
    return {"eventos": eventos}


@router.post("/simulador/pacientes/{documento}/citas")
def generar_cita(documento: str):
    """Crea una cita nueva para HOY, lista para confirmar asistencia."""
    return generador.generar_cita_manual(documento)


@router.get("/simulador/pacientes/{documento}/citas/programadas")
def citas_programadas(documento: str):
    """Todas las citas en estado 'programada' de un paciente, sin importar su fecha."""
    return db.get_citas_programadas(documento)


@router.post("/simulador/citas/{cita_id}/confirmar")
def confirmar_cita(cita_id: str, body: ConfirmarCitaBody):
    """Confirma si el paciente asistió o no a una cita puntual (identificada por su id)."""
    cita = db.get_cita_by_id(cita_id)
    if cita is None:
        raise HTTPException(status_code=404, detail="Cita no encontrada.")
    resultado = generador.confirmar_asistencia_manual(cita, body.documento, body.asistio)
    if resultado is None:
        return {"asistio": False}
    diagnostico, formula = resultado
    return {"asistio": True, "diagnostico": diagnostico, "formula": formula}


# ---------------------------------------------------------------------------
# Acciones sobre Fórmulas (reclamos).
# ---------------------------------------------------------------------------

class ReclamarFormulaBody(BaseModel):
    documento: str
    fecha: str


@router.get("/simulador/pacientes/{documento}/formulas/reclamables")
def formulas_reclamables(documento: str):
    """Fórmulas todavía pendientes de reclamo de un paciente."""
    return db.get_formulas_reclamables(documento)


@router.post("/simulador/formulas/{formula_id}/reclamar")
def reclamar_formula(formula_id: str, body: ReclamarFormulaBody):
    """Reclama una fórmula puntual en la fecha indicada."""
    ok, mensaje = generador.reclamar_formula_manual(body.documento, formula_id, body.fecha)
    return {"ok": ok, "mensaje": mensaje}


@router.post("/simulador/pacientes/{documento}/formulas/reclamar_azar")
def reclamar_formulas_azar(documento: str, cantidad: int = 5):
    """Población rápida: reclama hasta `cantidad` fórmulas pendientes al azar, en la fecha
    actual del reloj simulado."""
    pendientes = db.get_formulas_reclamables(documento)
    muestra = random.sample(pendientes, k=min(cantidad, len(pendientes)))
    fecha_actual = db.get_fecha_actual()
    for f in muestra:
        generador.reclamar_formula_manual(documento, f["id"], fecha_actual)
    return {"reclamadas": len(muestra), "fecha": fecha_actual}


# ---------------------------------------------------------------------------
# Mantenimiento.
# ---------------------------------------------------------------------------

@router.delete("/simulador/pacientes/{documento}")
def borrar_paciente(documento: str):
    """Borra todos los datos de un documento puntual. No afecta a los demás pacientes."""
    db.borrar_datos_paciente(documento)
    return {"ok": True}


app.include_router(router)

# ---------------------------------------------------------------------------
# Frontend propio (HTML + CSS + JS, sin framework), servido desde esta misma API para
# que las llamadas fetch() no tengan problemas de CORS (mismo origen). No pide API key
# (son archivos estáticos públicos); la que sí se exige es para los datos, arriba.
# Se monta AL FINAL para no taparle el camino a las rutas de arriba.
# ---------------------------------------------------------------------------
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "frontend")
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
