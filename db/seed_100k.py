import json
import os
import random
import sys
import unicodedata
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
import psycopg

DSN = (
    f"host={os.getenv('POSTGRES_HOST', 'db')} "
    f"port={os.getenv('POSTGRES_PORT', '5432')} "
    f"dbname={os.getenv('POSTGRES_DB', 'clinica_web')} "
    f"user={os.getenv('POSTGRES_USER', 'clinica_admin')} "
    f"password={os.getenv('POSTGRES_PASSWORD')}"
)

N_TRANSACCIONAL = 100_000  # >= 100,000 filas en cada una de las 6 tablas transaccionales
N_PACIENTES = 5_000        # Catálogo fijo (no inflar a 100k)
N_LOTES = 1_500            # Catálogo fijo

# --- Catálogos curados realistas (contexto clínico Bolivia / Latinoamérica) ---

NOMBRES_M = [
    "Carlos", "José", "Luis", "Miguel", "Diego", "Andrés", "Fernando", "Jorge",
    "Rodrigo", "Alejandro", "Javier", "Mateo", "Sebastián", "Daniel", "Pablo",
    "Sergio", "Mauricio", "Raúl", "Gustavo", "Óscar", "Héctor", "Víctor",
    "Marco", "Ernesto", "Ramiro", "Álvaro", "Nicolás", "Iván", "Gabriel", "Eduardo",
]
NOMBRES_F = [
    "María", "Valeria", "Lucía", "Sofía", "Camila", "Andrea", "Natalia", "Daniela",
    "Paula", "Gabriela", "Fernanda", "Carolina", "Mariana", "Paola", "Claudia",
    "Verónica", "Patricia", "Silvia", "Adriana", "Mónica", "Alejandra", "Carla",
    "Beatriz", "Ximena", "Lorena", "Cecilia", "Fabiola", "Roxana", "Jimena", "Elena",
]
NOMBRES = NOMBRES_M + NOMBRES_F

APELLIDOS = [
    "Mamani", "Quispe", "Flores", "Rojas", "Mendoza", "Vargas", "Torrez", "Gutiérrez",
    "Salazar", "Chávez", "Morales", "Paredes", "Sánchez", "Romero", "Castillo",
    "Herrera", "Aguilar", "Ortega", "Ríos", "Delgado", "Fernández", "Guzmán",
    "Peña", "Cabrera", "Ramos", "Navarro", "Medina", "Cárdenas", "Arias", "Córdova",
    "Alarcón", "Espinoza", "Pacheco", "Miranda", "Suárez", "Zeballos", "Montaño",
    "Camacho", "Tapia", "Lozano", "Arce", "Soliz", "Velasco", "Bautista", "Vega",
]

CALLES_ZONAS = [
    ("Av. Arce", "Sopocachi"),
    ("C. 21 de Calacoto", "Calacoto"),
    ("Av. Busch", "Miraflores"),
    ("Av. Saavedra", "Miraflores"),
    ("Av. Hernando Siles", "Obrajes"),
    ("Av. 6 de Agosto", "San Jorge"),
    ("C. Comercio", "Centro"),
    ("Av. Montes", "Centro"),
    ("Av. Ballivián", "Calacoto"),
    ("Av. Costanera", "Achumani"),
    ("Av. América", "Cala Cala"),
    ("Av. Heroínas", "Centro"),
    ("Av. Blanco Galindo", "Quillacollo"),
    ("Av. Banzer", "Equipetrol"),
    ("Av. Cristo Redentor", "Norte"),
    ("C. Sucre", "San Pedro"),
    ("Av. Buenos Aires", "Tembladerani"),
    ("Av. Tejada Sorzano", "Villa Fátima"),
]

ALERGIAS = [
    "Ninguna", "Ninguna", "Ninguna", "Ninguna",
    "Penicilina", "Sulfamidas", "AINEs (Ibuprofeno)", "Ácido acetilsalicílico",
    "Yodo / medios de contraste", "Látex", "Cefalosporinas", "Polen estacional",
]

ESPECIALIDADES_MEDICAS = [
    "Medicina General", "Medicina Interna", "Pediatría", "Cardiología",
    "Ginecología y Obstetricia", "Traumatología", "Neurología",
    "Dermatología", "Neumología", "Endocrinología",
]

MOTIVOS_AUSENCIA = [
    "Congreso Nacional de Medicina Interna",
    "Capacitación en Bioseguridad y Calidad Clínica",
    "Vacación anual programada",
    "Jornada de Actualización Farmacológica",
    "Licencia personal con aviso reglamentario",
    "Seminario de Epidemiología Hospitalaria",
]

# (nombre_medicamento, es_controlado, es_venta_libre, precio_min, precio_max, indicacion_tipica)
CATALOGO_MEDICAMENTOS = [
    # Controlados (RN-01: vigencia 90 días)
    ("Clonazepam 0.5 mg (caja x30)", True, False, 45, 75, "1 comprimido por la noche según indicación"),
    ("Alprazolam 0.5 mg (caja x30)", True, False, 50, 85, "1 comprimido cada 12 horas por 15 días"),
    ("Diazepam 10 mg (caja x20)", True, False, 35, 60, "1 comprimido en crisis de ansiedad"),
    ("Tramadol 50 mg (cápsulas x20)", True, False, 40, 70, "1 cápsula cada 8 horas si hay dolor intenso"),
    ("Zolpidem 10 mg (caja x14)", True, False, 65, 110, "1 comprimido 30 min antes de dormir"),
    ("Lorazepam 1 mg (caja x30)", True, False, 48, 80, "1 comprimido nocturno con control médico"),
    ("Codeína + Paracetamol 30/500 mg", True, False, 55, 90, "1 comprimido cada 8 horas por 5 días"),
    # Receta regular
    ("Amoxicilina 500 mg (cápsulas x21)", False, False, 25, 45, "1 cápsula cada 8 horas por 7 días"),
    ("Azitromicina 500 mg (tabletas x3)", False, False, 35, 60, "1 tableta al día por 3 días"),
    ("Ciprofloxacino 500 mg (caja x10)", False, False, 30, 55, "1 tableta cada 12 horas por 5 días"),
    ("Losartán 50 mg (caja x30)", False, False, 40, 70, "1 comprimido cada mañana"),
    ("Enalapril 10 mg (caja x30)", False, False, 28, 50, "1 comprimido cada 12 horas"),
    ("Metformina 850 mg (caja x30)", False, False, 32, 58, "1 tableta con almuerzo y cena"),
    ("Atorvastatina 20 mg (caja x30)", False, False, 55, 95, "1 comprimido por la noche"),
    ("Omeprazol 20 mg (cápsulas x28)", False, False, 22, 42, "1 cápsula en ayunas por 14 días"),
    ("Salbutamol 100 mcg (inhalador)", False, False, 60, 95, "2 inhalaciones cada 6 horas en disnea"),
    ("Levotiroxina 50 mcg (caja x50)", False, False, 45, 75, "1 tableta 30 min antes del desayuno"),
    ("Cefalexina 500 mg (cápsulas x21)", False, False, 38, 65, "1 cápsula cada 8 horas por 7 días"),
    ("Prednisona 20 mg (tabletas x20)", False, False, 25, 48, "1 tableta diaria tras desayuno por 5 días"),
    ("Diclofenaco Sódico 50 mg (x20)", False, False, 18, 35, "1 comprimido cada 8 horas después de comidas"),
    ("Fluconazol 150 mg (cápsula x2)", False, False, 30, 52, "1 cápsula dosis única semanal"),
    ("Hidroclorotiazida 25 mg (x30)", False, False, 24, 42, "1 comprimido en la mañana"),
    # Venta libre / básicos
    ("Paracetamol 500 mg (tabletas x20)", False, True, 12, 22, "1 tableta cada 6-8 horas si fiebre o dolor"),
    ("Ibuprofeno 400 mg (tabletas x20)", False, True, 15, 28, "1 tableta cada 8 horas después de comer"),
    ("Sales de Rehidratación Oral (sobres x6)", False, True, 14, 24, "Disolver 1 sobre en 1 litro de agua"),
    ("Loratadina 10 mg (tabletas x10)", False, True, 18, 32, "1 tableta cada 24 horas"),
    ("Vitamina C 1 g (efervescente x10)", False, True, 22, 38, "1 tableta disuelta en agua al día"),
    ("Ácido Fólico 5 mg (tabletas x30)", False, True, 15, 26, "1 tableta diaria"),
    ("Suero Fisiológico 0.9% (500 ml)", False, True, 16, 28, "Uso según indicación de enfermería"),
    ("Complejo B (grageas x30)", False, True, 25, 45, "1 gragea diaria después del desayuno"),
]

# (motivo_consulta, diagnostico_cie10, observacion)
CASOS_CLINICOS = [
    ("Dolor de garganta y fiebre de 2 días", "J02.9 - Faringitis aguda", "Hidratación oral y control en 4 días"),
    ("Control de presión arterial mensual", "I10 - Hipertensión esencial primaria", "Presión estable, mantener esquema antihipertensivo"),
    ("Cefalea pulsátil y fotofobia", "G43.9 - Migraña no especificada", "Reposo en ambiente oscuro y analgesia"),
    ("Tos productiva y congestión nasal", "J20.9 - Bronquitis aguda", "Evitar cambios bruscos de temperatura"),
    ("Ardor epigástrico postprandial", "K29.7 - Gastritis no especificada", "Dieta blanda sin irritantes y gastroprotección"),
    ("Control metabólico de diabetes tipo 2", "E11.9 - Diabetes mellitus tipo 2", "Solicitar glucemia en ayunas y HbA1c"),
    ("Dolor lumbar tras esfuerzo físico", "M54.5 - Lumbago no especificado", "Reposo relativo, calor local y analgésico"),
    ("Disuria y polaquiuria desde ayer", "N39.0 - Infección de vías urinarias", "Solicitar examen general de orina y antibiótico"),
    ("Cuadro diarreico agudo y náuseas", "A09 - Gastroenteritis de origen infeccioso", "Sales de rehidratación oral y dieta astringente"),
    ("Control pediátrico de crecimiento", "Z00.1 - Control de salud de rutina", "Desarrollo acorde a la edad, vacunas al día"),
    ("Erupción cutánea pruriginosa en brazos", "L23.9 - Dermatitis alérgica de contacto", "Antihistamínico oral y evitar alergeno"),
    ("Insomnio de conciliación y ansiedad leve", "F41.1 - Trastorno de ansiedad generalizada", "Higiene del sueño y seguimiento programado"),
    ("Dolor articular en rodilla derecha", "M25.5 - Dolor en articulación", "Antiinflamatorio oral y valoración traumatológica"),
    ("Mareos matutinos y fatiga persistente", "D50.9 - Anemia por deficiencia de hierro", "Solicitar hemograma completo y ferritina"),
    ("Control post-operatorio de herida", "Z48.0 - Atención de apósitos y suturas", "Herida limpia sin signos de infección"),
]

PRUEBAS_LAB_RUTINA = [
    ("Hemograma completo", "Hemoglobina 14.2 g/dL, leucocitos 6,800/mm³, plaquetas 245,000/mm³"),
    ("Glucemia en ayunas", "Glucosa sérica: 92 mg/dL (rango de referencia: 70-100 mg/dL)"),
    ("Perfil lipídico", "Colesterol total 184 mg/dL, HDL 52 mg/dL, LDL 108 mg/dL, triglicéridos 120 mg/dL"),
    ("Examen general de orina (EGO)", "Aspecto límpido, pH 6.0, proteínas negativo, leucocitos 1-2/campo"),
    ("Perfil hepático (TGO/TGP)", "AST 24 U/L, ALT 26 U/L, bilirrubina total 0.8 mg/dL"),
    ("Creatinina y urea sérica", "Creatinina 0.9 mg/dL, urea 28 mg/dL (función renal conservada)"),
    ("TSH y T4 libre", "TSH 2.1 uUI/mL, T4 libre 1.2 ng/dL (eutiroideo)"),
    ("Hemoglobina glicosilada (HbA1c)", "HbA1c: 5.8% (control glucémico adecuado)"),
]

PRUEBAS_LAB_SENSIBLES = [
    ("VIH 1/2 (ELISA 4ta generación)", "No reactivo — confirmado por médico encargado"),
    ("VDRL (Tamizaje Sífilis)", "No reactivo — validado con revisión clínica"),
    ("Hepatitis B (HBsAg)", "Negativo — resultado confirmado por médico"),
    ("Hepatitis C (Anti-VHC)", "No reactivo — resultado validado"),
]

PROCEDIMIENTOS_CON_ORDEN = [
    ("Administración de antibiótico intramuscular", "Aplicación en cuadrante superior externo sin reacciones adversas"),
    ("Canalización de vía venosa periférica", "Acceso venoso permeable en miembro superior izquierdo"),
    ("Nebulización con broncodilatador", "Sesión de 15 min completada, mejora saturación de O2"),
    ("Curación avanzada de herida quirúrgica", "Asepsia con solución fisiológica y vendaje estéril"),
    ("Administración de analgésico endovenoso", "Infusión lenta según orden médica firmada, paciente estable"),
    ("Toma de muestra sanguínea venosa", "Muestra rotulada y derivada a laboratorio clínico"),
]

OBSERVACIONES_TRIAJE = [
    "Paciente consciente y orientado, sin signos de alarma",
    "Refiere dolor moderado, derivado a consulta externa prioritaria",
    "Pico febril al ingreso, se informa a médico de turno",
    "Signos vitales estables, en sala de espera",
]


def _slug(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    return sin_tildes.lower().replace(" ", "")


def _signos_por_prioridad(rng: random.Random, prioridad: str) -> str:
    if prioridad == "VERDE":
        pa = f"{rng.randint(110, 125)}/{rng.randint(70, 82)}"
        fc = rng.randint(64, 84)
        temp = round(rng.uniform(36.2, 36.9), 1)
        spo2 = rng.randint(96, 99)
    elif prioridad == "AMARILLO":
        pa = f"{rng.randint(128, 145)}/{rng.randint(82, 92)}"
        fc = rng.randint(85, 102)
        temp = round(rng.uniform(37.2, 38.2), 1)
        spo2 = rng.randint(94, 97)
    elif prioridad == "NARANJA":
        pa = f"{rng.randint(145, 168)}/{rng.randint(92, 105)}"
        fc = rng.randint(102, 118)
        temp = round(rng.uniform(38.3, 39.4), 1)
        spo2 = rng.randint(90, 94)
    else:  # ROJO
        pa = f"{rng.randint(170, 195)}/{rng.randint(105, 120)}"
        fc = rng.randint(118, 136)
        temp = round(rng.uniform(39.2, 40.2), 1)
        spo2 = rng.randint(85, 90)
    return json.dumps({"pa": pa, "fc": fc, "temp": temp, "spo2": spo2})


def main() -> None:
    rng = random.Random(42)  # Semilla fija -> 100% reproducible
    ahora = datetime(2026, 12, 14, 10, 0, tzinfo=timezone.utc)
    hoy = ahora.date()
    reset = "--reset" in sys.argv

    # Pre-generamos un pool de 60 combinaciones realistas de signos vitales por prioridad (rápido para 100k COPY)
    pool_signos = {
        prio: [_signos_por_prioridad(rng, prio) for _ in range(30)]
        for prio in ("VERDE", "AMARILLO", "NARANJA", "ROJO")
    }

    with psycopg.connect(DSN) as conn:
        with conn.cursor() as cur:
            if reset:
                cur.execute(
                    """
                    TRUNCATE TABLE
                        operaciones.dispensaciones,
                        operaciones.muestras_lab,
                        operaciones.procedimientos_enfermeria,
                        operaciones.lotes_farmacia,
                        clinica.auditoria_eventos,
                        clinica.recetas_ordenes,
                        clinica.citas_consultas,
                        clinica.ausencias_personal,
                        clinica.personal,
                        clinica.pacientes
                    CASCADE;
                    DELETE FROM clinica.usuarios WHERE auth0_sub LIKE 'seed|%';
                    """
                )

            # 1. Asegurar los 6 roles base
            roles_base = [
                ("ADMIN", "Administrador general del sistema"),
                ("MEDICO", "Médico de consulta externa y seguimiento"),
                ("ENFERMERIA", "Personal de enfermería y triaje"),
                ("LABORATORIO", "Personal de laboratorio clínico"),
                ("FARMACIA", "Personal de farmacia e inventario"),
                ("PACIENTE", "Paciente con acceso al portal personal"),
            ]
            for nombre, desc in roles_base:
                cur.execute(
                    """
                    INSERT INTO clinica.roles (id, nombre, descripcion, creado_en)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (nombre) DO NOTHING;
                    """,
                    (uuid.uuid4(), nombre, desc, ahora),
                )
            cur.execute("SELECT nombre, id FROM clinica.roles;")
            rol_map = dict(cur.fetchall())

            # 2. Catálogo fijo: usuarios (120) y personal (65) con nombres reales
            usuarios_rows = []
            personal_rows = []
            medicos_ids, enfermeros_ids, farmacia_ids = [], [], []

            distribucion_staff = (
                [("MEDICO", ESPECIALIDADES_MEDICAS[i % len(ESPECIALIDADES_MEDICAS)], "Consulta Externa") for i in range(30)]
                + [("ENFERMERIA", "Enfermería Clínica", "Triaje y Procedimientos")] * 15
                + [("LABORATORIO", "Bioquímica Clínica", "Laboratorio Clínico")] * 10
                + [("FARMACIA", "Química Farmacéutica", "Farmacia Central")] * 10
            )
            for idx, (rol_nom, esp, area) in enumerate(distribucion_staff, start=1):
                uid = uuid.uuid4()
                pid = uuid.uuid4()
                es_mujer = idx % 2 == 0
                nom = rng.choice(NOMBRES_F if es_mujer else NOMBRES_M)
                ap1 = rng.choice(APELLIDOS)
                ap2 = rng.choice(APELLIDOS)
                if rol_nom == "MEDICO":
                    prefijo = "Dra." if es_mujer else "Dr."
                    nombre_completo = f"{prefijo} {nom} {ap1} {ap2}"
                elif rol_nom == "ENFERMERIA":
                    nombre_completo = f"Lic. {nom} {ap1} {ap2}"
                else:
                    nombre_completo = f"{nom} {ap1} {ap2}"

                email = f"{_slug(nom)}.{_slug(ap1)}.{idx}@clinica-ordonez.bo"
                usuarios_rows.append((
                    uid, f"seed|{rol_nom.lower()}_{idx}", email,
                    nombre_completo, True, ahora, ahora, rol_map[rol_nom],
                ))
                personal_rows.append((
                    pid, f"MAT-{10000 + idx}", esp, area, f"7{rng.randint(10, 99)}{idx:05d}",
                    True, ahora, ahora, uid,
                ))
                if rol_nom == "MEDICO":
                    medicos_ids.append(pid)
                elif rol_nom == "ENFERMERIA":
                    enfermeros_ids.append(pid)
                elif rol_nom == "FARMACIA":
                    farmacia_ids.append(pid)

            # 55 usuarios con rol PACIENTE (cuentas activas del portal)
            pacientes_con_cuenta = []  # (uid, nom, ap1, ap2)
            for idx in range(1, 56):
                uid = uuid.uuid4()
                nom = rng.choice(NOMBRES)
                ap1 = rng.choice(APELLIDOS)
                ap2 = rng.choice(APELLIDOS)
                nombre_completo = f"{nom} {ap1} {ap2}"
                email = f"{_slug(nom)}.{_slug(ap1)}{idx}@correo.bo"
                usuarios_rows.append((
                    uid, f"seed|paciente_{idx}", email,
                    nombre_completo, True, ahora, ahora, rol_map["PACIENTE"],
                ))
                pacientes_con_cuenta.append((uid, nom, f"{ap1} {ap2}"))

            with cur.copy(
                """
                COPY clinica.usuarios (
                    id, auth0_sub, email, nombre_completo, activo, creado_en, actualizado_en, rol_id
                ) FROM STDIN
                """
            ) as copy:
                for row in usuarios_rows:
                    copy.write_row(row)

            with cur.copy(
                """
                COPY clinica.personal (
                    id, matricula_profesional, especialidad, area, telefono, activo, creado_en, actualizado_en, usuario_id
                ) FROM STDIN
                """
            ) as copy:
                for row in personal_rows:
                    copy.write_row(row)

            all_usuarios_ids = [r[0] for r in usuarios_rows]
            all_personal_ids = [r[0] for r in personal_rows]

            # 3. Catálogo fijo: pacientes (5,000) con nombres, direcciones y alergias reales
            pacientes_ids = [uuid.uuid4() for _ in range(N_PACIENTES)]
            grupos = ["O+", "O+", "O+", "A+", "A+", "B+", "O-", "A-", "B-", "AB+", "AB-"]
            with cur.copy(
                """
                COPY clinica.pacientes (
                    id, documento_identidad, nombres, apellidos, fecha_nacimiento, telefono,
                    direccion, grupo_sanguineo, alergias, activo, creado_en, actualizado_en, usuario_id
                ) FROM STDIN
                """
            ) as copy:
                for i, pid in enumerate(pacientes_ids):
                    if i < len(pacientes_con_cuenta):
                        uid_link, nombres, apellidos = pacientes_con_cuenta[i]
                    else:
                        uid_link = None
                        nom1 = rng.choice(NOMBRES)
                        nom2 = rng.choice(NOMBRES) if i % 3 == 0 else ""
                        nombres = f"{nom1} {nom2}".strip()
                        apellidos = f"{rng.choice(APELLIDOS)} {rng.choice(APELLIDOS)}"

                    calle, zona = CALLES_ZONAS[i % len(CALLES_ZONAS)]
                    num_casa = rng.randint(100, 2950)
                    copy.write_row((
                        pid,
                        f"{4000000 + i * 13}",
                        nombres,
                        apellidos,
                        date(1955 + (i % 55), (i % 12) + 1, (i % 28) + 1),
                        f"7{rng.randint(1000000, 9999999)}",
                        f"{calle} #{num_casa}, {zona}",
                        grupos[i % len(grupos)],
                        ALERGIAS[i % len(ALERGIAS)],
                        True,
                        ahora,
                        ahora,
                        uid_link,
                    ))

            # 4. Catálogo fijo: ausencias_personal (300, respetando aviso 7-14 días RN-08)
            with cur.copy(
                """
                COPY clinica.ausencias_personal (
                    id, fecha_inicio, fecha_fin, motivo, estado, solicitado_en, actualizado_en, personal_id, suplente_id
                ) FROM STDIN
                """
            ) as copy:
                for i in range(300):
                    p1, p2 = rng.sample(all_personal_ids, 2)
                    sol = ahora - timedelta(days=rng.randint(15, 180))
                    ini = sol.date() + timedelta(days=rng.randint(7, 14))
                    copy.write_row((
                        uuid.uuid4(),
                        ini,
                        ini + timedelta(days=rng.randint(1, 5)),
                        MOTIVOS_AUSENCIA[i % len(MOTIVOS_AUSENCIA)],
                        "APROBADA" if i % 3 else "PENDIENTE",
                        sol,
                        sol,
                        p1,
                        p2 if i % 3 else None,
                    ))

            # 5. Catálogo fijo: lotes_farmacia (1,500) con medicamentos reales y vencimientos RN-07
            lotes_info = []  # (id, precio_unitario, es_controlado, estado)
            with cur.copy(
                """
                COPY operaciones.lotes_farmacia (
                    id, codigo_lote, medicamento_nombre, es_controlado, es_venta_libre,
                    stock_actual, precio_unitario, fecha_vencimiento, estado, creado_en, actualizado_en
                ) FROM STDIN
                """
            ) as copy:
                for i in range(N_LOTES):
                    lid = uuid.uuid4()
                    med_nom, ctrl, libre, p_min, p_max, _ = CATALOGO_MEDICAMENTOS[i % len(CATALOGO_MEDICAMENTOS)]
                    precio = Decimal(str(rng.randint(p_min, p_max))) + Decimal(rng.choice(["0.00", "0.50"]))
                    if i % 10 == 0:
                        venc = hoy - timedelta(days=rng.randint(5, 60))
                        est = "VENCIDO"
                    elif i % 5 == 0:
                        venc = hoy + timedelta(days=rng.randint(10, 85))
                        est = "PROXIMO_VENCER"
                    else:
                        venc = hoy + timedelta(days=rng.randint(120, 720))
                        est = "VIGENTE"
                    lotes_info.append((lid, precio, ctrl, est))
                    copy.write_row((
                        lid,
                        f"LOT-2026-{10000 + i}",
                        med_nom,
                        ctrl,
                        libre,
                        rng.randint(40, 1500),
                        precio,
                        venc,
                        est,
                        ahora,
                        ahora,
                    ))
            lotes_vigentes = [x for x in lotes_info if x[3] == "VIGENTE"]

            # 6. TRANSACCIONAL 1/6: clinica.citas_consultas (100,000 filas)
            citas_meta = []  # (id, paciente_id, medico_id, fecha_atencion)
            n_casos = len(CASOS_CLINICOS)
            with cur.copy(
                """
                COPY clinica.citas_consultas (
                    id, tipo, estado, fecha_hora_programada, fecha_hora_atencion,
                    motivo_consulta, diagnostico, observaciones, creado_en, actualizado_en,
                    consulta_origen_id, paciente_id, medico_id
                ) FROM STDIN
                """
            ) as copy:
                for i in range(N_TRANSACCIONAL):
                    cid = uuid.uuid4()
                    es_reconsulta = i > 500 and (i % 6 == 0)
                    if es_reconsulta:
                        origen_id, pac_id, med_id, origen_aten = citas_meta[i - rng.randint(1, 300)]
                        prog = origen_aten + timedelta(days=rng.randint(3, 5))  # RN-02: 3..5 días
                        tipo = "RECONSULTA"
                    else:
                        origen_id = None
                        pac_id = rng.choice(pacientes_ids)
                        med_id = rng.choice(medicos_ids)
                        prog = ahora - timedelta(days=rng.randint(1, 360), hours=rng.randint(1, 9))
                        tipo = "EMERGENCIA" if i % 12 == 0 else "NORMAL"

                    motivo, diag, obs = CASOS_CLINICOS[i % n_casos]
                    if es_reconsulta:
                        motivo = f"Control de seguimiento: {motivo.lower()}"

                    # Estados alineados al modelo CitaConsulta.Estado
                    if i % 20 == 0 and not es_reconsulta:
                        estado_cita = "NO_ASISTIO"
                        aten = None
                        diag_final = ""
                        obs_final = "Paciente no se presentó en horario programado"
                    elif i % 25 == 0 and not es_reconsulta:
                        estado_cita = "PROGRAMADA"
                        prog = ahora + timedelta(days=rng.randint(1, 15), hours=rng.randint(0, 6))
                        aten = None
                        diag_final = ""
                        obs_final = "Cita agendada pendiente de atención"
                    else:
                        estado_cita = "COMPLETADA"
                        aten = prog + timedelta(minutes=rng.randint(10, 30))
                        diag_final = diag
                        obs_final = obs

                    citas_meta.append((cid, pac_id, med_id, aten or prog))
                    copy.write_row((
                        cid,
                        tipo,
                        estado_cita,
                        prog,
                        aten,
                        motivo,
                        diag_final,
                        obs_final,
                        prog - timedelta(days=1),
                        aten or prog,
                        origen_id,
                        pac_id,
                        med_id,
                    ))

            # 7. TRANSACCIONAL 2/6: clinica.recetas_ordenes (100,000 filas)
            ordenes_receta, ordenes_lab, ordenes_enf = [], [], []
            tipos_orden = ["RECETA", "LABORATORIO", "ENFERMERIA"]
            n_meds = len(CATALOGO_MEDICAMENTOS)
            n_lab_rut = len(PRUEBAS_LAB_RUTINA)
            n_lab_sen = len(PRUEBAS_LAB_SENSIBLES)
            n_proc_ord = len(PROCEDIMIENTOS_CON_ORDEN)

            with cur.copy(
                """
                COPY clinica.recetas_ordenes (
                    id, tipo, es_controlado, firmada, estado, descripcion, indicaciones,
                    fecha_emision, fecha_vencimiento, actualizado_en, consulta_id, medico_id, paciente_id
                ) FROM STDIN
                """
            ) as copy:
                for i in range(N_TRANSACCIONAL):
                    oid = uuid.uuid4()
                    cid, pac_id, med_id, aten = citas_meta[i]
                    t_ord = tipos_orden[i % 3]
                    f_ven = aten.date() + timedelta(days=90)
                    est = "COMPLETADA" if i % 3 else "PARCIAL"

                    if t_ord == "RECETA":
                        med_nom, ctrl, _, _, _, indic = CATALOGO_MEDICAMENTOS[i % n_meds]
                        desc = f"Prescripción: {med_nom}"
                        ordenes_receta.append((oid, pac_id))
                    elif t_ord == "LABORATORIO":
                        ctrl = False
                        if i % 8 == 0:
                            prueba_nom, _ = PRUEBAS_LAB_SENSIBLES[i % n_lab_sen]
                            desc = f"Estudio serológico: {prueba_nom}"
                            indic = "Requiere confirmación médica previa a entrega (RN-10)"
                        else:
                            prueba_nom, _ = PRUEBAS_LAB_RUTINA[i % n_lab_rut]
                            desc = f"Análisis clínico: {prueba_nom}"
                            indic = "Presentarse en ayunas antes de las 12:00 (RN-03)"
                        ordenes_lab.append((oid, pac_id))
                    else:
                        ctrl = False
                        proc_nom, _ = PROCEDIMIENTOS_CON_ORDEN[i % n_proc_ord]
                        desc = f"Indicación de enfermería: {proc_nom}"
                        indic = "Ejecutar bajo protocolo de bioseguridad y registrar en hoja de enfermería"
                        ordenes_enf.append((oid, pac_id))

                    copy.write_row((
                        oid,
                        t_ord,
                        ctrl,
                        True,
                        est,
                        desc,
                        indic,
                        aten,
                        f_ven,
                        aten,
                        cid,
                        med_id,
                        pac_id,
                    ))

            # 8. TRANSACCIONAL 3/6: clinica.auditoria_eventos (100,000 filas)
            acciones_auditoria = [
                ("CitaConsulta", "CREAR", "Registro de nueva consulta médica", '{"canal":"portal_medico"}'),
                ("CitaConsulta", "COMPLETAR", "Cierre de atención con diagnóstico CIE-10", '{"modulo":"consultas"}'),
                ("RecetaOrden", "EMITIR", "Emisión y firma de orden clínica", '{"firmada":true}'),
                ("RecetaOrden", "ACTUALIZAR_ESTADO", "Sincronización de estado tras dispensación", '{"origen":"farmacia"}'),
                ("CitaConsulta", "REPROGRAMAR", "Reprogramación por inasistencia del paciente", '{"regla":"RN-06"}'),
            ]
            n_aud = len(acciones_auditoria)
            with cur.copy(
                """
                COPY clinica.auditoria_eventos (
                    id, entidad, entidad_id, accion, motivo, detalle_json, creado_en, usuario_id
                ) FROM STDIN
                """
            ) as copy:
                for i in range(N_TRANSACCIONAL):
                    cid = citas_meta[i][0]
                    ent, acc, mot, det = acciones_auditoria[i % n_aud]
                    copy.write_row((
                        uuid.uuid4(),
                        ent,
                        cid,
                        acc,
                        mot,
                        det,
                        ahora - timedelta(minutes=i % 50000),
                        rng.choice(all_usuarios_ids),
                    ))

            # 9. TRANSACCIONAL 4/6: operaciones.dispensaciones (100,000 filas, RN-11 y RN-12)
            ajuste = Decimal("0.15")
            factor = Decimal("1.00") - ajuste
            obs_disp = [
                "Dispensación completa con verificación de receta",
                "Entrega verificada en ventanilla de farmacia",
                "Entrega parcial por stock disponible en lote vigente (RN-12)",
                "Dispensación con ajuste uniforme del 15% (RN-11)",
            ]
            with cur.copy(
                """
                COPY operaciones.dispensaciones (
                    id, orden_id, paciente_id, lote_id, cantidad, precio_base,
                    porcentaje_ajuste, precio_final, estado, dispensado_por_id, observaciones, dispensado_en
                ) FROM STDIN
                """
            ) as copy:
                for i in range(N_TRANSACCIONAL):
                    oid, pac_id = ordenes_receta[i % len(ordenes_receta)]
                    lid, p_unit, _, _ = lotes_vigentes[i % len(lotes_vigentes)]
                    cant = (i % 4) + 1
                    p_base = (p_unit * cant).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                    p_final = (p_base * factor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                    es_parcial = (i % 4 == 0)
                    copy.write_row((
                        uuid.uuid4(),
                        oid,
                        pac_id,
                        lid,
                        cant,
                        p_base,
                        ajuste,
                        p_final,
                        "PARCIAL" if es_parcial else "COMPLETA",
                        rng.choice(farmacia_ids),
                        obs_disp[2] if es_parcial else obs_disp[i % 4],
                        ahora - timedelta(minutes=i % 40000),
                    ))

            # 10. TRANSACCIONAL 5/6: operaciones.muestras_lab (100,000 filas, RN-03 y RN-10)
            with cur.copy(
                """
                COPY operaciones.muestras_lab (
                    id, orden_id, paciente_id, tipo_muestra, es_emergencia, es_prueba_sensible,
                    condiciones_cumplidas, estado, resultado, confirmado_por_medico_id, recibida_en, actualizado_en
                ) FROM STDIN
                """
            ) as copy:
                for i in range(N_TRANSACCIONAL):
                    oid, pac_id = ordenes_lab[i % len(ordenes_lab)]
                    emerg = (i % 15 == 0)
                    sensible = (i % 8 == 0)
                    validada = (i % 5 != 0)
                    # RN-03: rutina antes de las 12:00; emergencia en cualquier hora
                    hora = rng.randint(13, 22) if emerg else rng.randint(7, 11)
                    recibida = (ahora - timedelta(days=rng.randint(1, 300))).replace(
                        hour=hora, minute=rng.randint(0, 59)
                    )
                    if sensible:
                        t_muestra, res_texto = PRUEBAS_LAB_SENSIBLES[i % n_lab_sen]
                    else:
                        t_muestra, res_texto = PRUEBAS_LAB_RUTINA[i % n_lab_rut]

                    conf_med = rng.choice(medicos_ids) if (sensible and validada) else None
                    copy.write_row((
                        uuid.uuid4(),
                        oid,
                        pac_id,
                        t_muestra,
                        emerg,
                        sensible,
                        True,
                        "VALIDADA" if validada else "PEND_CONFIRMACION",
                        res_texto if validada else "En espera de confirmación médica",
                        conf_med,
                        recibida,
                        recibida,
                    ))

            # 11. TRANSACCIONAL 6/6: operaciones.procedimientos_enfermeria (100,000 filas, RN-09)
            prioridades = ["VERDE", "VERDE", "AMARILLO", "AMARILLO", "NARANJA", "ROJO"]
            with cur.copy(
                """
                COPY operaciones.procedimientos_enfermeria (
                    id, orden_id, paciente_id, enfermero_id, tipo_procedimiento, prioridad_triaje,
                    signos_vitales_json, observaciones, estado, realizado_en, actualizado_en
                ) FROM STDIN
                """
            ) as copy:
                for i in range(N_TRANSACCIONAL):
                    prio = prioridades[i % len(prioridades)]
                    signos_json = pool_signos[prio][i % 30]
                    if i % 3 == 0:
                        oid, pac_id = None, rng.choice(pacientes_ids)
                        t_proc = "Triaje y toma de signos vitales"
                        obs_enf = OBSERVACIONES_TRIAJE[i % len(OBSERVACIONES_TRIAJE)]
                    else:
                        oid, pac_id = ordenes_enf[i % len(ordenes_enf)]
                        t_proc, obs_enf = PROCEDIMIENTOS_CON_ORDEN[i % n_proc_ord]
                    ts = ahora - timedelta(minutes=i % 45000)
                    copy.write_row((
                        uuid.uuid4(),
                        oid,
                        pac_id,
                        rng.choice(enfermeros_ids),
                        t_proc,
                        prio,
                        signos_json,
                        obs_enf,
                        "REGISTRADO",
                        ts,
                        ts,
                    ))

        conn.commit()
    print("Seed realista completado: >= 100,000 registros en las 6 tablas transaccionales.")


if __name__ == "__main__":
    main()
