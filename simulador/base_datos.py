# -*- coding: utf-8 -*-
"""
Capa de persistencia del simulador. Usa SQLite (un solo archivo: simulador.db) para que
los datos generados sobrevivan entre ejecuciones y se puedan compartir con el equipo.
"""

import sqlite3
import json
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "simulador.db")


def codigo(prefijo, numero):
    """Formatea el número de serie de un registro como código legible (ej. 'CITA-000045')."""
    return f"{prefijo}-{numero:06d}"


def get_conn():
    """Abre una conexión nueva a la base de datos SQLite."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Crea las tablas si no existen y arranca el reloj simulado."""
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS reloj_simulado (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            fecha_actual TEXT NOT NULL
        )
    """)
    cur.execute(
        "INSERT OR IGNORE INTO reloj_simulado (id, fecha_actual) VALUES (1, ?)",
        (datetime.now().strftime("%Y-%m-%d"),),
    )

    cur.execute("""
        CREATE TABLE IF NOT EXISTS pacientes (
            documento TEXT PRIMARY KEY,
            eps_id TEXT NOT NULL,
            nombre TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS citas (
            numero INTEGER PRIMARY KEY AUTOINCREMENT,  -- serie legible: CITA-000001, CITA-000002...
            id TEXT UNIQUE NOT NULL,                   -- id interno (UUID), usado en relaciones y FHIR
            documento TEXT NOT NULL REFERENCES pacientes(documento),
            fecha TEXT NOT NULL,
            hora TEXT NOT NULL,
            ips_id TEXT NOT NULL,
            ips_nombre TEXT NOT NULL,
            medico_id TEXT NOT NULL,
            medico_nombre TEXT NOT NULL,
            especialidad TEXT NOT NULL,
            motivo TEXT,
            estado TEXT NOT NULL DEFAULT 'programada'  -- programada | atendida | no_asistio
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS diagnosticos (
            numero INTEGER PRIMARY KEY AUTOINCREMENT,  -- serie legible: DIAG-000001, DIAG-000002...
            id TEXT UNIQUE NOT NULL,
            cita_id TEXT NOT NULL REFERENCES citas(id),
            cie10 TEXT NOT NULL,
            descripcion TEXT NOT NULL,
            tipo TEXT NOT NULL,                 -- cronico | agudo
            relacionado_con_antecedente INTEGER NOT NULL DEFAULT 0,
            antecedente_id TEXT,
            fecha TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS formulas (
            numero INTEGER PRIMARY KEY AUTOINCREMENT,  -- serie legible: FORM-000001, FORM-000002...
            id TEXT UNIQUE NOT NULL,
            diagnostico_id TEXT NOT NULL REFERENCES diagnosticos(id),
            medicamentos_json TEXT NOT NULL,   -- lista de medicamentos formulados (JSON)
            fecha TEXT NOT NULL,
            fecha_vencimiento TEXT NOT NULL,    -- si no se reclama antes de esta fecha, vence
            fecha_objetivo_reclamo TEXT,        -- NULL = el paciente no la reclamará por su cuenta
            estado TEXT NOT NULL DEFAULT 'generada'  -- generada | dispensada_total | dispensada_parcial | vencida
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS actas (
            numero INTEGER PRIMARY KEY AUTOINCREMENT,  -- serie legible: ACTA-000001, ACTA-000002...
            id TEXT UNIQUE NOT NULL,
            formula_id TEXT NOT NULL REFERENCES formulas(id),
            drogueria_id TEXT NOT NULL,
            drogueria_nombre TEXT NOT NULL,
            fecha TEXT NOT NULL,
            medicamentos_entregados_json TEXT NOT NULL,
            estado TEXT NOT NULL  -- total | parcial
        )
    """)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Reloj simulado
# ---------------------------------------------------------------------------

def get_fecha_actual():
    """Devuelve la fecha actual del reloj simulado."""
    conn = get_conn()
    row = conn.execute("SELECT fecha_actual FROM reloj_simulado WHERE id = 1").fetchone()
    conn.close()
    return row["fecha_actual"]


def avanzar_reloj(dias):
    """Mueve el reloj simulado hacia adelante la cantidad de días indicada."""
    conn = get_conn()
    actual = datetime.strptime(get_fecha_actual(), "%Y-%m-%d")
    from datetime import timedelta
    nueva = actual + timedelta(days=dias)
    conn.execute(
        "UPDATE reloj_simulado SET fecha_actual = ? WHERE id = 1",
        (nueva.strftime("%Y-%m-%d"),),
    )
    conn.commit()
    conn.close()
    return nueva.strftime("%Y-%m-%d")


# ---------------------------------------------------------------------------
# Helpers de escritura
# ---------------------------------------------------------------------------

def upsert_paciente(documento, eps_id, nombre=None):
    """Crea el paciente si no existe. Si ya existe, no hace nada (evita duplicados)."""
    conn = get_conn()
    conn.execute(
        "INSERT INTO pacientes (documento, eps_id, nombre) VALUES (?, ?, ?) "
        "ON CONFLICT(documento) DO NOTHING",
        (documento, eps_id, nombre),
    )
    conn.commit()
    conn.close()


def insert_cita(cita):
    """Guarda una cita nueva."""
    conn = get_conn()
    conn.execute(
        "INSERT INTO citas (id, documento, fecha, hora, ips_id, ips_nombre, medico_id, "
        "medico_nombre, especialidad, motivo, estado) VALUES "
        "(:id, :documento, :fecha, :hora, :ips_id, :ips_nombre, :medico_id, :medico_nombre, "
        ":especialidad, :motivo, :estado)",
        cita,
    )
    conn.commit()
    conn.close()


def actualizar_estado_cita(cita_id, estado):
    """Cambia el estado de una cita (programada | atendida | no_asistio)."""
    conn = get_conn()
    conn.execute("UPDATE citas SET estado = ? WHERE id = ?", (estado, cita_id))
    conn.commit()
    conn.close()


def insert_diagnostico(diag):
    """Guarda un diagnóstico nuevo."""
    conn = get_conn()
    conn.execute(
        "INSERT INTO diagnosticos (id, cita_id, cie10, descripcion, tipo, "
        "relacionado_con_antecedente, antecedente_id, fecha) VALUES "
        "(:id, :cita_id, :cie10, :descripcion, :tipo, :relacionado_con_antecedente, "
        ":antecedente_id, :fecha)",
        diag,
    )
    conn.commit()
    conn.close()


def insert_formula(formula):
    """Guarda una fórmula médica nueva."""
    conn = get_conn()
    conn.execute(
        "INSERT INTO formulas (id, diagnostico_id, medicamentos_json, fecha, "
        "fecha_vencimiento, fecha_objetivo_reclamo, estado) VALUES "
        "(:id, :diagnostico_id, :medicamentos_json, :fecha, :fecha_vencimiento, "
        ":fecha_objetivo_reclamo, :estado)",
        formula,
    )
    conn.commit()
    conn.close()


def get_formula_by_id(formula_id):
    """Busca una fórmula por su id."""
    conn = get_conn()
    row = conn.execute("SELECT * FROM formulas WHERE id = ?", (formula_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_cita_by_id(cita_id):
    """Busca una cita por su id. La usa la API para confirmar asistencia desde el frontend,
    que solo conoce el id de la cita, no su registro completo."""
    conn = get_conn()
    row = conn.execute("SELECT * FROM citas WHERE id = ?", (cita_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def actualizar_estado_formula(formula_id, estado):
    """Cambia el estado de una fórmula (generada | dispensada_total | dispensada_parcial | vencida)."""
    conn = get_conn()
    conn.execute("UPDATE formulas SET estado = ? WHERE id = ?", (estado, formula_id))
    conn.commit()
    conn.close()


def insert_acta(acta):
    """Guarda un acta de entrega de medicamentos."""
    conn = get_conn()
    conn.execute(
        "INSERT INTO actas (id, formula_id, drogueria_id, drogueria_nombre, fecha, "
        "medicamentos_entregados_json, estado) VALUES "
        "(:id, :formula_id, :drogueria_id, :drogueria_nombre, :fecha, "
        ":medicamentos_entregados_json, :estado)",
        acta,
    )
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Helpers de lectura
# ---------------------------------------------------------------------------

def get_paciente(documento):
    """Busca un paciente por su número de documento."""
    conn = get_conn()
    row = conn.execute("SELECT * FROM pacientes WHERE documento = ?", (documento,)).fetchone()
    conn.close()
    return dict(row) if row else None


def listar_documentos():
    """Devuelve los documentos de todos los pacientes generados."""
    conn = get_conn()
    rows = conn.execute("SELECT documento FROM pacientes ORDER BY documento").fetchall()
    conn.close()
    return [r["documento"] for r in rows]


def get_citas_programadas_vencidas(documento, fecha_actual):
    """Citas en estado 'programada' cuya fecha ya llegó según el reloj simulado."""
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM citas WHERE documento = ? AND estado = 'programada' AND fecha <= ?",
        (documento, fecha_actual),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_citas_programadas(documento):
    """TODAS las citas en estado 'programada' de un paciente, sin importar su fecha. Se usa
    para dejar confirmar manualmente la asistencia de una cita ya agendada (en vez de
    esperar a que el reloj simulado la resuelva al azar cuando llegue su fecha)."""
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM citas WHERE documento = ? AND estado = 'programada' ORDER BY fecha",
        (documento,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_diagnosticos_sin_formula(documento):
    conn = get_conn()
    rows = conn.execute(
        """
        SELECT d.* FROM diagnosticos d
        JOIN citas c ON c.id = d.cita_id
        WHERE c.documento = ? AND d.id NOT IN (SELECT diagnostico_id FROM formulas)
        """,
        (documento,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_formulas_listas_para_acta(documento, fecha_actual):
    """Fórmulas pendientes cuya fecha objetivo de reclamo ya llegó según el reloj simulado,
    y que todavía no han vencido. Las que tienen fecha_objetivo_reclamo = NULL representan
    'el paciente no la reclama por su cuenta' y jamás aparecen aquí (solo se podrán
    reclamar manualmente, o vencerán)."""
    conn = get_conn()
    rows = conn.execute(
        """
        SELECT f.* FROM formulas f
        JOIN diagnosticos d ON d.id = f.diagnostico_id
        JOIN citas c ON c.id = d.cita_id
        WHERE c.documento = ? AND f.estado = 'generada'
          AND f.fecha_objetivo_reclamo IS NOT NULL
          AND f.fecha_objetivo_reclamo <= ?
          AND f.fecha_vencimiento >= ?
        """,
        (documento, fecha_actual, fecha_actual),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_formulas_vencidas_pendientes(documento, fecha_actual):
    """Fórmulas aún en estado 'generada' cuya fecha de vencimiento ya pasó: hay que
    marcarlas como 'vencida'."""
    conn = get_conn()
    rows = conn.execute(
        """
        SELECT f.* FROM formulas f
        JOIN diagnosticos d ON d.id = f.diagnostico_id
        JOIN citas c ON c.id = d.cita_id
        WHERE c.documento = ? AND f.estado = 'generada' AND f.fecha_vencimiento < ?
        """,
        (documento, fecha_actual),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_formulas_reclamables(documento):
    """Fórmulas todavía en estado 'generada' (ni dispensadas ni vencidas) de un paciente,
    para ofrecerlas en el reclamo manual desde la interfaz."""
    conn = get_conn()
    rows = conn.execute(
        """
        SELECT f.* FROM formulas f
        JOIN diagnosticos d ON d.id = f.diagnostico_id
        JOIN citas c ON c.id = d.cita_id
        WHERE c.documento = ? AND f.estado = 'generada'
        ORDER BY f.fecha
        """,
        (documento,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_diagnosticos_cronicos_previos(documento):
    """Diagnósticos crónicos ya existentes para este paciente (para simular antecedentes)."""
    conn = get_conn()
    rows = conn.execute(
        """
        SELECT d.* FROM diagnosticos d
        JOIN citas c ON c.id = d.cita_id
        WHERE c.documento = ? AND d.tipo = 'cronico'
        ORDER BY d.fecha DESC
        """,
        (documento,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_ultima_fecha_cita(documento):
    conn = get_conn()
    row = conn.execute(
        "SELECT MAX(fecha) as ultima FROM citas WHERE documento = ?", (documento,)
    ).fetchone()
    conn.close()
    return row["ultima"] if row and row["ultima"] else None


def get_historial_completo(documento):
    """Devuelve el historial anidado (cita -> diagnóstico -> fórmula -> acta) para visualizar
    o para que la app central lo consuma vía un endpoint más adelante."""
    conn = get_conn()
    citas = conn.execute(
        "SELECT * FROM citas WHERE documento = ? ORDER BY fecha, hora", (documento,)
    ).fetchall()

    historial = []
    for cita in citas:
        cita_dict = dict(cita)
        diag = conn.execute(
            "SELECT * FROM diagnosticos WHERE cita_id = ?", (cita["id"],)
        ).fetchone()
        if diag:
            diag_dict = dict(diag)
            formula = conn.execute(
                "SELECT * FROM formulas WHERE diagnostico_id = ?", (diag["id"],)
            ).fetchone()
            if formula:
                formula_dict = dict(formula)
                formula_dict["medicamentos"] = json.loads(formula_dict.pop("medicamentos_json"))
                acta = conn.execute(
                    "SELECT * FROM actas WHERE formula_id = ?", (formula["id"],)
                ).fetchone()
                if acta:
                    acta_dict = dict(acta)
                    acta_dict["medicamentos_entregados"] = json.loads(
                        acta_dict.pop("medicamentos_entregados_json")
                    )
                    formula_dict["acta_entrega"] = acta_dict
                diag_dict["formula"] = formula_dict
            cita_dict["diagnostico"] = diag_dict
        historial.append(cita_dict)

    conn.close()
    return historial


def borrar_datos_paciente(documento):
    """Elimina TODOS los datos generados para un documento puntual (no afecta a otros)."""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        DELETE FROM actas WHERE formula_id IN (
            SELECT f.id FROM formulas f
            JOIN diagnosticos d ON d.id = f.diagnostico_id
            JOIN citas c ON c.id = d.cita_id
            WHERE c.documento = ?
        )
        """,
        (documento,),
    )
    cur.execute(
        """
        DELETE FROM formulas WHERE diagnostico_id IN (
            SELECT d.id FROM diagnosticos d
            JOIN citas c ON c.id = d.cita_id
            WHERE c.documento = ?
        )
        """,
        (documento,),
    )
    cur.execute(
        """
        DELETE FROM diagnosticos WHERE cita_id IN (
            SELECT id FROM citas WHERE documento = ?
        )
        """,
        (documento,),
    )
    cur.execute("DELETE FROM citas WHERE documento = ?", (documento,))
    cur.execute("DELETE FROM pacientes WHERE documento = ?", (documento,))
    conn.commit()
    conn.close()
