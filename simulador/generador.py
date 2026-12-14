# -*- coding: utf-8 -*-
"""
Lógica de generación/avance del simulador.

Cada "avance" representa el paso del tiempo (entre 1 y 7 días simulados). En cada avance:
  1. El reloj simulado se mueve hacia adelante.
  2. Se atienden las citas cuya fecha YA LLEGÓ según el reloj (no todas las pendientes).
  3. Al atender una cita se genera su diagnóstico y, en la misma consulta, su fórmula
     (esto sí es inmediato en la realidad: el médico formula en el momento).
  4. El acta de entrega es la etapa que de verdad toma un tiempo aparte: al generar la
     fórmula, el simulador decide de una vez cuándo el paciente la reclamará, entre 4
     posibilidades: el mismo día, a los días, a las semanas, o nunca (por su cuenta). El
     acta solo se genera en el avance donde el reloj simulado alcanza esa fecha objetivo
     (o nunca se genera, si fue marcada como "no reclama").

Esto evita que todo el encadenado (cita -> diagnóstico -> fórmula -> acta) aparezca de
golpe en el mismo avance, como pasaría en la vida real.
"""

import json
import random
import uuid
from datetime import datetime, timedelta

from simulador import catalogos
from simulador import base_datos as db


PROB_ATENDER_CITA = 0.85          # probabilidad de que una cita vencida sí se atienda (vs. no_asistio)
PROB_NUEVA_CITA_RELACIONADA_CRONICO = 0.65
PROB_INAUGURAR_CRONICO = 0.2
PROB_ENTREGA_TOTAL = 0.8          # las entregas totales deben ser claramente más comunes que las parciales
PROB_NUNCA_RECLAMA = 0.15          # el paciente no la reclama por su cuenta (puede vencerse)

VIGENCIA_FORMULA_DIAS_MIN = 20     # vigencia realista de una fórmula médica en Colombia
VIGENCIA_FORMULA_DIAS_MAX = 30

# Distribución de "cuánto tarda en reclamar", si sí la va a reclamar:
#   mismo día (0), a los días (1-10), a las semanas (11-30)
OPCIONES_DEMORA_RECLAMO = [
    (0, 0, 0.25),   # mismo día de la consulta
    (1, 10, 0.4),   # a los días
    (11, 30, 0.35),  # a las semanas
]


def _nuevo_id():
    """Genera un id único para cualquier registro nuevo."""
    return str(uuid.uuid4())


def _fecha(s):
    """Convierte una fecha en texto (YYYY-MM-DD) a objeto datetime."""
    return datetime.strptime(s, "%Y-%m-%d")


def _asegurar_paciente(documento):
    """Busca el paciente; si no existe, lo crea con una EPS aleatoria."""
    paciente = db.get_paciente(documento)
    if paciente is None:
        eps = random.choice(catalogos.EPS)
        db.upsert_paciente(documento, eps["id"])
        paciente = db.get_paciente(documento)
    return paciente


def _elegir_diagnostico(documento, especialidad):
    """Decide el diagnóstico de la cita: retoma un crónico previo, inaugura uno nuevo,
    o asigna uno agudo independiente (ver probabilidades arriba).

    Siempre dentro de lo que la especialidad del médico que atiende puede diagnosticar
    (Medicina General ve de todo; un especialista solo lo propio de su área), para que
    el diagnóstico sea coherente con quién atendió la cita."""
    compatibles = catalogos.diagnosticos_compatibles_con_especialidad(especialidad)
    cronicos_previos = db.get_diagnosticos_cronicos_previos(documento)
    cronicos_compatibles_cie10 = {d["cie10"] for d in compatibles if d["tipo"] == "cronico"}
    cronicos_previos_compatibles = [
        c for c in cronicos_previos if c["cie10"] in cronicos_compatibles_cie10
    ]

    if cronicos_previos_compatibles and random.random() < PROB_NUEVA_CITA_RELACIONADA_CRONICO:
        base = random.choice(cronicos_previos_compatibles)
        return {
            "cie10": base["cie10"],
            "descripcion": base["descripcion"],
            "tipo": "cronico",
            "relacionado_con_antecedente": True,
            "antecedente_id": base["id"],
        }

    cronicos_nuevos_posibles = [d for d in compatibles if d["tipo"] == "cronico"]
    if not cronicos_previos and cronicos_nuevos_posibles and random.random() < PROB_INAUGURAR_CRONICO:
        nuevo = random.choice(cronicos_nuevos_posibles)
        return {
            "cie10": nuevo["cie10"],
            "descripcion": nuevo["descripcion"],
            "tipo": "cronico",
            "relacionado_con_antecedente": False,
            "antecedente_id": None,
        }

    agudos_posibles = [d for d in compatibles if d["tipo"] == "agudo"]
    if agudos_posibles:
        agudo = random.choice(agudos_posibles)
        return {
            "cie10": agudo["cie10"],
            "descripcion": agudo["descripcion"],
            "tipo": "agudo",
            "relacionado_con_antecedente": False,
            "antecedente_id": None,
        }

    # Esta especialidad no maneja NINGÚN agudo propio en el catálogo (ej. Endocrinología):
    # en vez de inventarle un motivo de consulta ajeno a su área, se queda haciendo
    # seguimiento de su propio crónico (retomando uno previo si existe, o inaugurándolo).
    base = random.choice(cronicos_previos_compatibles or cronicos_nuevos_posibles)
    return {
        "cie10": base["cie10"],
        "descripcion": base["descripcion"],
        "tipo": "cronico",
        "relacionado_con_antecedente": base in cronicos_previos_compatibles,
        "antecedente_id": base["id"] if base in cronicos_previos_compatibles else None,
    }


def _crear_nueva_cita(documento, eps_id, fecha_actual):
    """Agenda una cita nueva a futuro (1-20 días desde hoy) en una IPS de la EPS del paciente."""
    ips = random.choice(catalogos.ips_por_eps(eps_id))
    medico = random.choice(catalogos.medicos_por_ips(ips["id"]))

    # La cita nueva se agenda HACIA ADELANTE en el tiempo simulado (como pasaría en la
    # realidad: uno agenda una cita para dentro de unos días/semanas, no para "ya mismo").
    nueva_fecha = _fecha(fecha_actual) + timedelta(days=random.randint(1, 20))

    cita = {
        "id": _nuevo_id(),
        "documento": documento,
        "fecha": nueva_fecha.strftime("%Y-%m-%d"),
        "hora": f"{random.randint(7, 16):02d}:{random.choice(['00', '20', '40'])}",
        "ips_id": ips["id"],
        "ips_nombre": ips["nombre"],
        "medico_id": medico["id"],
        "medico_nombre": medico["nombre"],
        "especialidad": medico["especialidad"],
        "motivo": "Consulta programada",
        "estado": "programada",
    }
    db.insert_cita(cita)
    return cita


def _generar_diagnostico_y_formula(cita, documento):
    """Dada una cita que YA se atendió, genera su diagnóstico y su fórmula (mismo día,
    misma consulta: eso sí es realista). Lo que NO ocurre aquí es el acta de entrega.

    La usan tanto el avance automático como la confirmación manual de asistencia."""
    diag_info = _elegir_diagnostico(documento, cita["especialidad"])
    diagnostico = {
        "id": _nuevo_id(),
        "cita_id": cita["id"],
        "cie10": diag_info["cie10"],
        "descripcion": diag_info["descripcion"],
        "tipo": diag_info["tipo"],
        "relacionado_con_antecedente": int(diag_info["relacionado_con_antecedente"]),
        "antecedente_id": diag_info["antecedente_id"],
        "fecha": cita["fecha"],
    }
    db.insert_diagnostico(diagnostico)

    opciones = catalogos.medicamentos_para_diagnostico(diagnostico["cie10"]) or catalogos.MEDICAMENTOS
    elegidos = random.sample(opciones, random.randint(1, min(2, len(opciones))))
    medicamentos = [{
        "cum": med["cum_ficticio"],
        "nombre": med["nombre"],
        "concentracion": med["concentracion"],
        "forma": med["forma"],
        "via": med["via"],
        "dosis": "1 unidad",
        "frecuencia": random.choice(["Cada 8 horas", "Cada 12 horas", "Cada 24 horas"]),
        "duracion": f"{random.choice([5, 7, 10, 30])} días",
        "cantidad": random.choice([10, 21, 30, 60]),
    } for med in elegidos]

    # Aquí se decide, DESDE YA, cuándo (o si) el paciente reclamará -> pero el acta en sí
    # solo se generará más adelante, cuando el reloj simulado llegue a esa fecha.
    if random.random() < PROB_NUNCA_RECLAMA:
        fecha_objetivo = None
    else:
        r = random.random()
        acumulado = 0
        rango_elegido = OPCIONES_DEMORA_RECLAMO[-1]
        for rango in OPCIONES_DEMORA_RECLAMO:
            acumulado += rango[2]
            if r <= acumulado:
                rango_elegido = rango
                break
        dias_demora = random.randint(rango_elegido[0], rango_elegido[1])
        fecha_objetivo = (_fecha(diagnostico["fecha"]) + timedelta(days=dias_demora)).strftime("%Y-%m-%d")

    dias_vigencia = random.randint(VIGENCIA_FORMULA_DIAS_MIN, VIGENCIA_FORMULA_DIAS_MAX)
    fecha_vencimiento = (_fecha(diagnostico["fecha"]) + timedelta(days=dias_vigencia)).strftime("%Y-%m-%d")

    formula = {
        "id": _nuevo_id(),
        "diagnostico_id": diagnostico["id"],
        "medicamentos_json": json.dumps(medicamentos, ensure_ascii=False),
        "fecha": diagnostico["fecha"],
        "fecha_vencimiento": fecha_vencimiento,
        "fecha_objetivo_reclamo": fecha_objetivo,
        "estado": "generada",
    }
    db.insert_formula(formula)
    return diagnostico, formula


def _atender_cita_automatico(cita, documento):
    """Usado por el avance automático del reloj: decide con probabilidad si el
    paciente asiste o no, y si asiste, genera su diagnóstico y fórmula."""
    if random.random() >= PROB_ATENDER_CITA:
        db.actualizar_estado_cita(cita["id"], "no_asistio")
        return None

    db.actualizar_estado_cita(cita["id"], "atendida")
    return _generar_diagnostico_y_formula(cita, documento)


def generar_cita_manual(documento):
    """Crea una cita nueva para HOY (según el reloj simulado), lista para que la
    interfaz pregunte manualmente si el paciente asistió o no."""
    paciente = _asegurar_paciente(documento)
    fecha_actual = db.get_fecha_actual()
    ips = random.choice(catalogos.ips_por_eps(paciente["eps_id"]))
    medico = random.choice(catalogos.medicos_por_ips(ips["id"]))

    cita = {
        "id": _nuevo_id(),
        "documento": documento,
        "fecha": fecha_actual,
        "hora": f"{random.randint(7, 16):02d}:{random.choice(['00', '20', '40'])}",
        "ips_id": ips["id"],
        "ips_nombre": ips["nombre"],
        "medico_id": medico["id"],
        "medico_nombre": medico["nombre"],
        "especialidad": medico["especialidad"],
        "motivo": "Consulta programada",
        "estado": "programada",
    }
    db.insert_cita(cita)
    return cita


def confirmar_asistencia_manual(cita, documento, asistio):
    """Registra, desde la interfaz, si el paciente asistió o no a una cita manual.

    - Si asistió: genera su diagnóstico y fórmula (igual que en el avance automático).
    - Si no asistió: solo marca la cita como 'no_asistio', sin generar nada más.

    Devuelve (diagnostico, formula) si asistió, o None si no asistió.
    """
    if not asistio:
        db.actualizar_estado_cita(cita["id"], "no_asistio")
        return None

    db.actualizar_estado_cita(cita["id"], "atendida")
    return _generar_diagnostico_y_formula(cita, documento)


def _generar_acta(formula, eps_id, fecha_actual):
    """Crea el acta de entrega (total o parcial) en una droguería de la EPS del paciente."""
    drogueria = random.choice(catalogos.droguerias_por_eps(eps_id))
    es_total = random.random() < PROB_ENTREGA_TOTAL
    estado_formula = "dispensada_total" if es_total else "dispensada_parcial"
    estado_acta = "total" if es_total else "parcial"

    medicamentos = json.loads(formula["medicamentos_json"])
    entregados = []
    for med in medicamentos:
        cantidad_formulada = med["cantidad"]
        cantidad_entregada = cantidad_formulada if es_total else max(1, cantidad_formulada // 2)
        entregados.append({**med, "cantidad_entregada": cantidad_entregada})

    acta = {
        "id": _nuevo_id(),
        "formula_id": formula["id"],
        "drogueria_id": drogueria["id"],
        "drogueria_nombre": drogueria["nombre"],
        "fecha": fecha_actual,  # se entrega EN la fecha simulada actual, no en la de la fórmula
        "medicamentos_entregados_json": json.dumps(entregados, ensure_ascii=False),
        "estado": estado_acta,
    }
    db.insert_acta(acta)
    db.actualizar_estado_formula(formula["id"], estado_formula)
    return acta


def avanzar(documento):
    """Punto de entrada principal: hace avanzar el reloj simulado y progresa, para este
    documento, solo lo que corresponde a la fecha alcanzada. Se puede llamar muchas veces
    seguidas (ej. 25 veces): cada vez el tiempo avanza un poco más y las cosas se resuelven
    de forma escalonada, no todas de una vez."""

    fecha_actual = db.avanzar_reloj(random.randint(1, 7))

    paciente = _asegurar_paciente(documento)
    eps_id = paciente["eps_id"]

    eventos_generados = []

    # 1) Atender SOLO las citas cuya fecha ya llegó según el reloj simulado
    for cita in db.get_citas_programadas_vencidas(documento, fecha_actual):
        resultado = _atender_cita_automatico(cita, documento)
        if resultado is None:
            eventos_generados.append(f"Cita {cita['fecha']} marcada como NO ASISTIÓ")
        else:
            diag, formula = resultado
            demora = (
                "nunca se reclamará" if formula["fecha_objetivo_reclamo"] is None
                else f"se reclamará aprox. el {formula['fecha_objetivo_reclamo']}"
            )
            eventos_generados.append(
                f"Cita {cita['fecha']} atendida -> diagnóstico {diag['cie10']} -> "
                f"fórmula generada ({demora})"
            )

    # 2) Generar actas SOLO para fórmulas cuya fecha objetivo de reclamo ya llegó
    for formula in db.get_formulas_listas_para_acta(documento, fecha_actual):
        _generar_acta(formula, eps_id, fecha_actual)
        eventos_generados.append(f"Fórmula del {formula['fecha']} -> acta de entrega generada ({fecha_actual})")

    # 3) Marcar como VENCIDAS las fórmulas que ya pasaron su fecha de vencimiento
    #    sin haber sido reclamadas (ni automática ni manualmente)
    for formula in db.get_formulas_vencidas_pendientes(documento, fecha_actual):
        db.actualizar_estado_formula(formula["id"], "vencida")
        eventos_generados.append(
            f"Fórmula del {formula['fecha']} -> VENCIDA (no se reclamó antes del {formula['fecha_vencimiento']})"
        )

    # 4) Probabilidad de agendar una cita nueva hacia el futuro
    if random.random() < 0.4 or not eventos_generados:
        nueva = _crear_nueva_cita(documento, eps_id, fecha_actual)
        eventos_generados.append(f"Nueva cita agendada para el {nueva['fecha']} en {nueva['ips_nombre']}")

    if not eventos_generados:
        eventos_generados.append(f"[{fecha_actual}] Sin cambios en este avance.")

    return eventos_generados


def reclamar_formula_manual(documento, formula_id, fecha_reclamo):
    """Fuerza el reclamo de una fórmula pendiente puntual, en la fecha indicada por el
    usuario desde la interfaz (no depende del reloj simulado ni de probabilidades).

    Reglas de negocio respetadas:
      - Si la fórmula ya no está en estado 'generada' (ya fue dispensada o ya venció),
        no se puede reclamar: se informa el motivo.
      - Si la fecha de reclamo indicada es POSTERIOR a la fecha de vencimiento de la
        fórmula, no se genera el acta: la fórmula se marca (o se confirma) como vencida,
        porque en la vida real una droguería no puede dispensar una fórmula vencida.

    Devuelve (ok: bool, mensaje: str).
    """
    formula = db.get_formula_by_id(formula_id)
    if formula is None:
        return False, "La fórmula indicada no existe."

    if formula["estado"] != "generada":
        return False, f"Esta fórmula ya no está pendiente (estado actual: {formula['estado']})."

    if fecha_reclamo > formula["fecha_vencimiento"]:
        db.actualizar_estado_formula(formula["id"], "vencida")
        return False, (
            f"La fecha indicada ({fecha_reclamo}) es posterior al vencimiento de la fórmula "
            f"({formula['fecha_vencimiento']}). Se marcó como VENCIDA, no se puede reclamar."
        )

    paciente = db.get_paciente(documento)
    acta = _generar_acta(formula, paciente["eps_id"], fecha_reclamo)
    return True, f"Fórmula reclamada correctamente el {fecha_reclamo} en {acta['drogueria_nombre']}."
