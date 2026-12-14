# -*- coding: utf-8 -*-
"""
Catálogos base para el simulador de datos (cita -> diagnóstico -> fórmula -> acta de entrega).

IMPORTANTE SOBRE LOS DATOS:
- Los códigos CIE-10 son reales y de dominio público (estándar internacional de clasificación
  de enfermedades, usado también en los RIPS colombianos).
- Los nombres de medicamentos (principio activo) son genéricos y de dominio público.
- Los "códigos CUM" de este archivo son FICTICIOS (con el formato típico del registro CUM de
  INVIMA, pero inventados para esta simulación). Si quieren usar códigos CUM reales, deben
  consultarlos directamente en el visor público de INVIMA antes de la sustentación.
- Los nombres de EPS, IPS, droguerías y médicos son completamente ficticios, para no usar
  marcas reales en un proyecto académico.
"""

# ---------------------------------------------------------------------------
# 1. DIAGNÓSTICOS (CIE-10 reales, catálogo corto de uso común)
# ---------------------------------------------------------------------------

DIAGNOSTICOS = [
    # --- Crónicos / recurrentes (el paciente los puede arrastrar entre citas) ---
    # "especialidades": qué médicos pueden diagnosticar esto. Medicina General ve de todo;
    # los especialistas solo ven lo propio de su área (así el diagnóstico queda coherente
    # con quién lo atendió).
    {"cie10": "I10",   "descripcion": "Hipertensión esencial (primaria)", "tipo": "cronico",
     "especialidades": ["Medicina General", "Medicina Interna"]},
    {"cie10": "E11",   "descripcion": "Diabetes mellitus tipo 2", "tipo": "cronico",
     "especialidades": ["Medicina General", "Medicina Interna", "Endocrinología"]},
    {"cie10": "J45",   "descripcion": "Asma", "tipo": "cronico",
     "especialidades": ["Medicina General", "Neumología"]},
    {"cie10": "E78.5", "descripcion": "Hiperlipidemia no especificada", "tipo": "cronico",
     "especialidades": ["Medicina General", "Medicina Interna"]},
    {"cie10": "M54.5", "descripcion": "Lumbago no especificado", "tipo": "cronico",
     "especialidades": ["Medicina General"]},
    {"cie10": "F41.1", "descripcion": "Trastorno de ansiedad generalizada", "tipo": "cronico",
     "especialidades": ["Medicina General"]},
    {"cie10": "K21",   "descripcion": "Enfermedad por reflujo gastroesofágico", "tipo": "cronico",
     "especialidades": ["Medicina General", "Medicina Interna"]},

    # --- Agudos / independientes (consulta puntual, no requieren antecedente) ---
    {"cie10": "J00",   "descripcion": "Rinofaringitis aguda (resfriado común)", "tipo": "agudo",
     "especialidades": ["Medicina General", "Pediatría"]},
    {"cie10": "J06.9", "descripcion": "Infección aguda de las vías respiratorias superiores", "tipo": "agudo",
     "especialidades": ["Medicina General", "Pediatría", "Neumología"]},
    {"cie10": "A09",   "descripcion": "Diarrea y gastroenteritis de presunto origen infeccioso", "tipo": "agudo",
     "especialidades": ["Medicina General", "Pediatría"]},
    {"cie10": "N39.0", "descripcion": "Infección de vías urinarias, sitio no especificado", "tipo": "agudo",
     "especialidades": ["Medicina General", "Medicina Interna"]},
    {"cie10": "S93.4", "descripcion": "Esguince de tobillo", "tipo": "agudo",
     "especialidades": ["Medicina General"]},
    {"cie10": "H10.9", "descripcion": "Conjuntivitis no especificada", "tipo": "agudo",
     "especialidades": ["Medicina General", "Pediatría"]},
    {"cie10": "L23.9", "descripcion": "Dermatitis alérgica de contacto, causa no especificada", "tipo": "agudo",
     "especialidades": ["Medicina General", "Pediatría"]},
    {"cie10": "R51",   "descripcion": "Cefalea", "tipo": "agudo",
     "especialidades": ["Medicina General"]},
    {"cie10": "J02.9", "descripcion": "Faringitis aguda no especificada", "tipo": "agudo",
     "especialidades": ["Medicina General", "Pediatría"]},
]

# ---------------------------------------------------------------------------
# 2. MEDICAMENTOS (nombre genérico real; código CUM FICTICIO con formato similar al real)
#    Cada medicamento indica para qué tipo de diagnóstico suele formularse, para que el
#    simulador arme fórmulas coherentes con el diagnóstico asociado.
# ---------------------------------------------------------------------------

MEDICAMENTOS = [
    {"cum_ficticio": "20045612-1", "nombre": "Acetaminofén", "concentracion": "500 mg",
     "forma": "Tableta", "via": "Oral", "indicado_para": ["J00", "J06.9", "R51", "J02.9"]},
    {"cum_ficticio": "20011233-2", "nombre": "Ibuprofeno", "concentracion": "400 mg",
     "forma": "Tableta", "via": "Oral", "indicado_para": ["S93.4", "M54.5", "R51"]},
    {"cum_ficticio": "20078845-1", "nombre": "Amoxicilina", "concentracion": "500 mg",
     "forma": "Cápsula", "via": "Oral", "indicado_para": ["J06.9", "J02.9", "N39.0"]},
    {"cum_ficticio": "20033421-3", "nombre": "Losartán", "concentracion": "50 mg",
     "forma": "Tableta", "via": "Oral", "indicado_para": ["I10"]},
    {"cum_ficticio": "20019987-1", "nombre": "Metformina", "concentracion": "850 mg",
     "forma": "Tableta", "via": "Oral", "indicado_para": ["E11"]},
    {"cum_ficticio": "20056712-2", "nombre": "Salbutamol", "concentracion": "100 mcg/dosis",
     "forma": "Inhalador", "via": "Inhalada", "indicado_para": ["J45"]},
    {"cum_ficticio": "20062233-1", "nombre": "Atorvastatina", "concentracion": "20 mg",
     "forma": "Tableta", "via": "Oral", "indicado_para": ["E78.5"]},
    {"cum_ficticio": "20071199-2", "nombre": "Omeprazol", "concentracion": "20 mg",
     "forma": "Cápsula", "via": "Oral", "indicado_para": ["K21"]},
    {"cum_ficticio": "20044556-1", "nombre": "Loratadina", "concentracion": "10 mg",
     "forma": "Tableta", "via": "Oral", "indicado_para": ["L23.9", "H10.9"]},
    {"cum_ficticio": "20038821-2", "nombre": "Sertralina", "concentracion": "50 mg",
     "forma": "Tableta", "via": "Oral", "indicado_para": ["F41.1"]},
    {"cum_ficticio": "20029943-1", "nombre": "Suero oral (sales de rehidratación)", "concentracion": "N/A",
     "forma": "Sobre", "via": "Oral", "indicado_para": ["A09"]},
    {"cum_ficticio": "20081122-3", "nombre": "Ciprofloxacino", "concentracion": "500 mg",
     "forma": "Tableta", "via": "Oral", "indicado_para": ["N39.0"]},
    {"cum_ficticio": "20052234-1", "nombre": "Dexametasona oftálmica", "concentracion": "0.1%",
     "forma": "Gotas", "via": "Oftálmica", "indicado_para": ["H10.9"]},
    {"cum_ficticio": "20066789-2", "nombre": "Diclofenaco", "concentracion": "50 mg",
     "forma": "Tableta", "via": "Oral", "indicado_para": ["M54.5", "S93.4"]},
    {"cum_ficticio": "20013355-1", "nombre": "Hidroclorotiazida", "concentracion": "25 mg",
     "forma": "Tableta", "via": "Oral", "indicado_para": ["I10"]},
]

# ---------------------------------------------------------------------------
# 3. EPS (ficticias)
# ---------------------------------------------------------------------------

EPS = [
    {"id": "eps-01", "nombre": "EPS Bienestar Total"},
    {"id": "eps-02", "nombre": "EPS Vida Plena"},
    {"id": "eps-03", "nombre": "EPS Horizonte Salud"},
    {"id": "eps-04", "nombre": "EPS Nueva Esperanza"},
]

# ---------------------------------------------------------------------------
# 4. IPS (afiliadas a una EPS específica, por eps_id)
# ---------------------------------------------------------------------------

IPS = [
    {"id": "ips-01", "nombre": "IPS Los Andes - Sede Norte", "eps_id": "eps-01"},
    {"id": "ips-02", "nombre": "IPS Los Andes - Sede Centro", "eps_id": "eps-01"},
    {"id": "ips-03", "nombre": "IPS San Rafael", "eps_id": "eps-02"},
    {"id": "ips-04", "nombre": "IPS Vida Plena - Unidad Ambulatoria", "eps_id": "eps-02"},
    {"id": "ips-05", "nombre": "IPS Horizonte - Clínica Central", "eps_id": "eps-03"},
    {"id": "ips-06", "nombre": "IPS Nueva Esperanza - Sede Sur", "eps_id": "eps-04"},
]

# ---------------------------------------------------------------------------
# 5. DROGUERÍAS / DISPENSADORES (afiliadas a una EPS, distintas de las IPS)
# ---------------------------------------------------------------------------

DROGUERIAS = [
    {"id": "drg-01", "nombre": "Droguería Central Bienestar", "eps_id": "eps-01"},
    {"id": "drg-02", "nombre": "Droguería Punto Salud Norte", "eps_id": "eps-01"},
    {"id": "drg-03", "nombre": "Droguería Vida Plena Express", "eps_id": "eps-02"},
    {"id": "drg-04", "nombre": "Droguería Horizonte Farma", "eps_id": "eps-03"},
    {"id": "drg-05", "nombre": "Droguería Nueva Esperanza", "eps_id": "eps-04"},
]

# ---------------------------------------------------------------------------
# 6. MÉDICOS (afiliados a una IPS específica, por ips_id)
# ---------------------------------------------------------------------------

MEDICOS = [
    {"id": "med-01", "nombre": "Dra. María López", "especialidad": "Medicina General", "ips_id": "ips-01"},
    {"id": "med-02", "nombre": "Dr. Carlos Ramírez", "especialidad": "Medicina Interna", "ips_id": "ips-01"},
    {"id": "med-03", "nombre": "Dra. Ana Beltrán", "especialidad": "Pediatría", "ips_id": "ips-02"},
    {"id": "med-04", "nombre": "Dr. Juan Pablo Rojas", "especialidad": "Medicina General", "ips_id": "ips-02"},
    {"id": "med-05", "nombre": "Dra. Laura Gómez", "especialidad": "Medicina General", "ips_id": "ips-03"},
    {"id": "med-06", "nombre": "Dr. Andrés Torres", "especialidad": "Endocrinología", "ips_id": "ips-03"},
    {"id": "med-07", "nombre": "Dra. Paula Méndez", "especialidad": "Medicina General", "ips_id": "ips-04"},
    {"id": "med-08", "nombre": "Dr. Felipe Castaño", "especialidad": "Medicina General", "ips_id": "ips-05"},
    {"id": "med-09", "nombre": "Dra. Camila Rivas", "especialidad": "Neumología", "ips_id": "ips-05"},
    {"id": "med-10", "nombre": "Dr. Oscar Herrera", "especialidad": "Medicina General", "ips_id": "ips-06"},
]

# ---------------------------------------------------------------------------
# Helpers de consulta rápida (útiles al programar el generador)
# ---------------------------------------------------------------------------

def ips_por_eps(eps_id: str):
    """Devuelve las IPS afiliadas a una EPS."""
    return [i for i in IPS if i["eps_id"] == eps_id]


def droguerias_por_eps(eps_id: str):
    """Devuelve las droguerías afiliadas a una EPS."""
    return [d for d in DROGUERIAS if d["eps_id"] == eps_id]


def medicos_por_ips(ips_id: str):
    """Devuelve los médicos que trabajan en una IPS."""
    return [m for m in MEDICOS if m["ips_id"] == ips_id]


def medicamentos_para_diagnostico(cie10: str):
    """Devuelve los medicamentos recomendados para un diagnóstico (por código CIE-10)."""
    return [m for m in MEDICAMENTOS if cie10 in m["indicado_para"]]


def diagnosticos_cronicos():
    """Devuelve solo los diagnósticos de tipo crónico."""
    return [d for d in DIAGNOSTICOS if d["tipo"] == "cronico"]


def diagnosticos_agudos():
    """Devuelve solo los diagnósticos de tipo agudo."""
    return [d for d in DIAGNOSTICOS if d["tipo"] == "agudo"]


def diagnosticos_compatibles_con_especialidad(especialidad: str):
    """Devuelve los diagnósticos que un médico de esa especialidad puede formular,
    para que el diagnóstico sea coherente con quién atiende la cita."""
    return [d for d in DIAGNOSTICOS if especialidad in d["especialidades"]]
