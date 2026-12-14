# -*- coding: utf-8 -*-
"""
Traductor a formato HL7 FHIR (simplificado).

No cambia nada de la base de datos ni de la lógica de negocio: solo toma el historial
que ya existe (cita -> diagnóstico -> fórmula -> acta) y lo reempaqueta en la misma forma
en que un sistema de salud real (ej. Dinámica Gerencial) expondría esos datos, usando
"recursos" FHIR (Patient, Encounter, Condition, MedicationRequest, MedicationDispense)
agrupados en un "Bundle".

No es el estándar FHIR completo (eso exigiría muchos más campos y validaciones) — es solo
la misma forma de organizar el JSON, para practicar cómo la app central consumiría datos
de un sistema real.
"""

import uuid
from datetime import datetime

from simulador import base_datos as db

# ---------------------------------------------------------------------------
# Mapas de estados internos -> estados que usa FHIR para cada recurso
# ---------------------------------------------------------------------------

ESTADO_CITA_A_ENCOUNTER = {
    "programada": "planned",
    "atendida": "finished",
    "no_asistio": "cancelled",
}

ESTADO_FORMULA_A_MEDICATION_REQUEST = {
    "generada": "active",
    "dispensada_total": "completed",
    "dispensada_parcial": "completed",
    "vencida": "stopped",
}

ESTADO_ACTA_A_MEDICATION_DISPENSE = {
    "total": "completed",
    "parcial": "in-progress",
}


def _referencia(tipo, id_):
    """Crea una referencia FHIR a otro recurso, ej. {"reference": "Patient/123"}."""
    return {"reference": f"{tipo}/{id_}"}


def paciente_a_fhir(paciente):
    """Convierte un paciente del simulador al recurso FHIR 'Patient'."""
    return {
        "resourceType": "Patient",
        "id": paciente["documento"],
        "identifier": [{"system": "documento", "value": paciente["documento"]}],
        "managingOrganization": {"display": paciente["eps_id"]},
    }


def cita_a_fhir(cita):
    """Convierte una cita del simulador al recurso FHIR 'Encounter' (encuentro clínico)."""
    return {
        "resourceType": "Encounter",
        "id": cita["id"],
        "status": ESTADO_CITA_A_ENCOUNTER.get(cita["estado"], "unknown"),
        "subject": _referencia("Patient", cita["documento"]),
        "period": {"start": f"{cita['fecha']}T{cita['hora']}:00"},
        "serviceProvider": {"display": cita["ips_nombre"]},
        "participant": [{
            "individual": {"display": cita["medico_nombre"]},
            "type": [{"text": cita["especialidad"]}],
        }],
        "reasonCode": [{"text": cita["motivo"]}] if cita.get("motivo") else [],
    }


def diagnostico_a_fhir(diagnostico, documento):
    """Convierte un diagnóstico del simulador al recurso FHIR 'Condition'.

    'clinicalStatus' en FHIR significa si la condición sigue activa o ya se resolvió —
    NO si es crónica o aguda (ese es un error común). Lo crónico/agudo va en 'category'."""
    return {
        "resourceType": "Condition",
        "id": diagnostico["id"],
        "subject": _referencia("Patient", documento),
        "encounter": _referencia("Encounter", diagnostico["cita_id"]),
        "code": {
            "coding": [{
                "system": "http://hl7.org/fhir/sid/icd-10",
                "code": diagnostico["cie10"],
                "display": diagnostico["descripcion"],
            }]
        },
        "category": [{"text": diagnostico["tipo"]}],  # cronico | agudo
        "clinicalStatus": {
            "coding": [{
                "system": "http://terminology.hl7.org/CodeSystem/condition-clinical",
                "code": "active",
            }]
        },
        "recordedDate": diagnostico["fecha"],
    }


def formula_a_fhir(formula, documento):
    """Convierte una fórmula médica en una lista de 'MedicationRequest' (uno por cada
    medicamento formulado, igual que lo hace FHIR: cada medicamento es un recurso aparte)."""
    estado = ESTADO_FORMULA_A_MEDICATION_REQUEST.get(formula["estado"], "unknown")
    recursos = []
    for i, med in enumerate(formula["medicamentos"]):
        recursos.append({
            "resourceType": "MedicationRequest",
            "id": f"{formula['id']}-{i}",
            "status": estado,
            "intent": "order",
            "subject": _referencia("Patient", documento),
            "reasonReference": [_referencia("Condition", formula["diagnostico_id"])],
            "medicationCodeableConcept": {
                "coding": [{"system": "CUM", "code": med["cum"], "display": med["nombre"]}],
                "text": f"{med['nombre']} {med['concentracion']}",
            },
            "dosageInstruction": [{
                "text": f"{med['dosis']}, {med['frecuencia']}, por {med['duracion']}",
                "route": {"text": med["via"]},
            }],
            "dispenseRequest": {"quantity": {"value": med["cantidad"]}},
            "authoredOn": formula["fecha"],
        })
    return recursos


def acta_a_fhir(acta, formula_id, documento):
    """Convierte un acta de entrega en una lista de 'MedicationDispense' (uno por cada
    medicamento entregado, cada uno ligado a su MedicationRequest original)."""
    estado = ESTADO_ACTA_A_MEDICATION_DISPENSE.get(acta["estado"], "unknown")
    recursos = []
    for i, med in enumerate(acta["medicamentos_entregados"]):
        recursos.append({
            "resourceType": "MedicationDispense",
            "id": f"{acta['id']}-{i}",
            "status": estado,
            "subject": _referencia("Patient", documento),
            "medicationCodeableConcept": {
                "coding": [{"system": "CUM", "code": med["cum"], "display": med["nombre"]}],
                "text": f"{med['nombre']} {med['concentracion']}",
            },
            "performer": [{"actor": {"display": acta["drogueria_nombre"]}}],
            "quantity": {"value": med["cantidad_entregada"]},
            "whenHandedOver": acta["fecha"],
            "authorizingPrescription": [_referencia("MedicationRequest", f"{formula_id}-{i}")],
        })
    return recursos


def historial_a_bundle(documento):
    """Junta todo el historial de un paciente en un 'Bundle' FHIR: la forma estándar en
    que un sistema de salud agrupa varios recursos relacionados en una sola respuesta."""
    paciente = db.get_paciente(documento)
    if paciente is None:
        return None

    recursos = [paciente_a_fhir(paciente)]

    for cita in db.get_historial_completo(documento):
        recursos.append(cita_a_fhir(cita))

        diagnostico = cita.get("diagnostico")
        if not diagnostico:
            continue
        recursos.append(diagnostico_a_fhir(diagnostico, documento))

        formula = diagnostico.get("formula")
        if not formula:
            continue
        recursos.extend(formula_a_fhir(formula, documento))

        acta = formula.get("acta_entrega")
        if acta:
            recursos.extend(acta_a_fhir(acta, formula["id"], documento))

    return {
        "resourceType": "Bundle",
        "id": str(uuid.uuid4()),
        "type": "collection",
        "timestamp": datetime.now().isoformat(),
        "total": len(recursos),
        "entry": [
            {"fullUrl": f"urn:uuid:{r['id']}", "resource": r}
            for r in recursos
        ],
    }
