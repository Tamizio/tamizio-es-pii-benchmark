"""HELD-OUT TEST SPLIT: templates and surface formats used only for data/es-test-*.jsonl.

Do not read this file when tuning a detector (the Tamizio CLI thread has agreed not to). It is written
separately from templates_es.py: different domains, wording and writing styles, so test recall measures
generalisation, not fit to the dev set.
"""
import random
import unicodedata

EXTRA_SHARE = 0.4  # share of labelled values written in a test-only format

MONTHS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def _w(rng, items):
    v, w = zip(*items)
    return rng.choices(v, weights=w, k=1)[0]


def dni(rng, v):
    n, l = v[:8], v[8]
    f = _w(rng, [("spaced_groups", 3), ("dots_noletter_sep", 3), ("slash", 2), ("dots_space", 2)])
    return "t_" + f, {"spaced_groups": f"{n[:2]} {n[2:5]} {n[5:]} {l}", "dots_noletter_sep": f"{n[:2]}.{n[2:5]}.{n[5:]}{l}",
                      "slash": f"{n}/{l}", "dots_space": f"{n[:2]}.{n[2:5]}.{n[5:]} {l}"}[f]


def nie(rng, v):
    p, n, l = v[0], v[1:8], v[8]
    f = _w(rng, [("dots", 3), ("lower_hyphens", 2), ("prefix_space", 3), ("slash", 2)])
    return "t_" + f, {"dots": f"{p}.{n}.{l}", "lower_hyphens": f"{p}-{n}-{l}".lower(), "prefix_space": f"{p} {n}{l}",
                      "slash": f"{p}{n}/{l}"}[f]


def iban(rng, v):
    g = [v[i:i + 4] for i in range(0, len(v), 4)]
    f = _w(rng, [("lower_groups4", 3), ("dots4", 2), ("country_space_rest", 3), ("groups4_double_space", 2)])
    return "t_" + f, {"lower_groups4": " ".join(g).lower(), "dots4": ".".join(g), "country_space_rest": f"{v[:4]} {v[4:]}",
                      "groups4_double_space": "  ".join(g)}[f]


def phone(rng, kind, n):
    f = _w(rng, [("+34_dashes", 3), ("3_6", 3), ("area_parens", 2 if kind == "landline" else 0), ("+34_dots", 2), ("2-3-2-2", 2)])
    return f"{kind}_t_{f}", {"+34_dashes": f"+34-{n[:3]}-{n[3:6]}-{n[6:]}", "3_6": f"{n[:3]} {n[3:]}",
                             "area_parens": f"({n[:2]}) {n[2:5]} {n[5:7]} {n[7:]}", "+34_dots": f"+34.{n[:3]}.{n[3:6]}.{n[6:]}",
                             "2-3-2-2": f"{n[:2]} {n[2:5]} {n[5:7]} {n[7:]}"}[f]


def address(rng, city):
    name, cp_prefix, _ = city
    st = _w(rng, [("C/", 4), ("Avda.", 3), ("Av.", 2), ("Pl.", 2), ("Pg.", 1), ("Urbanización", 1), ("Polígono", 1), ("Calle", 3)])
    street = rng.choice(["Doctor Esquerdo", "Marqués de Urquijo", "Juan de Austria", "Torrent de l'Olla", "Fray Luis de León",
                         "Virgen del Pilar", "Arturo Soria", "Hermanos Machado", "Ramón y Cajal", "Diputació", "Los Almendros",
                         "Severo Ochoa", "Comte d'Urgell", "Concha Espina", "Simón Bolívar", "Princesa", "Sagasta"])
    num = rng.randint(1, 250)
    cp = cp_prefix + f"{rng.randint(1, 999):03d}"
    f = _w(rng, [("nospace_compact", 2), ("num_floor_dots", 3), ("province_paren", 2), ("postal_first", 2), ("km", 1)])
    return "t_" + f, {
        "nospace_compact": f"{st}{street} {num} {rng.randint(1, 8)}º{rng.choice('ABCD')}",
        "num_floor_dots": f"{st} {street}, núm. {num}, {rng.randint(1, 8)}.º {rng.randint(1, 4)}.ª, {cp} {name}",
        "province_paren": f"{st} {street} {num}, {cp} {name} ({name})",
        "postal_first": f"{cp} {name}, {st} {street} {num}",
        "km": f"Ctra. de {name} km {rng.randint(1, 40)},{rng.randint(0, 9)}, {cp} {name}",
    }[f]


def nss(rng, v):
    f = _w(rng, [("2_10", 3), ("dots", 2), ("4_4_4", 2)])
    return "t_" + f, {"2_10": f"{v[:2]} {v[2:]}", "dots": f"{v[:2]}.{v[2:10]}.{v[10:]}", "4_4_4": f"{v[:4]} {v[4:8]} {v[8:]}"}[f]


def card(rng, v):
    g = [v[i:i + 4] for i in range(0, len(v), 4)]
    f = _w(rng, [("dots4", 1), ("double_space", 1)])
    return "t_" + f, {"dots4": ".".join(g), "double_space": "  ".join(g)}[f]


def dob(rng, d):
    f = _w(rng, [("dots", 3), ("long_no_de", 2), ("month_abbr", 2), ("yy_dashes", 1)])
    return "t_" + f, {"dots": f"{d.day:02d}.{d.month:02d}.{d.year}", "long_no_de": f"{d.day} {MONTHS[d.month - 1]} {d.year}",
                      "month_abbr": f"{d.day}-{MONTHS[d.month - 1][:3]}-{d.year}", "yy_dashes": f"{d.day:02d}-{d.month:02d}-{str(d.year)[2:]}"}[f]


def person(rng, p):
    f = _w(rng, [("caps_first_last", 3), ("lower_full", 2), ("surnames_only_caps", 2), ("first_initial2", 2)])
    return "t_" + f, {"caps_first_last": f"{p.first} {p.last1}".upper(), "lower_full": f"{p.first} {p.last1} {p.last2}".lower(),
                      "surnames_only_caps": f"{p.last1.upper()} {p.last2.upper()}", "first_initial2": f"{p.first} {p.last1} {p.last2[0]}"}[f]


def _ascii(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def email(rng, p):
    fi, l1 = _ascii(p.first.split()[0].lower()), _ascii(p.last1.lower()).replace(" ", "")
    f = _w(rng, [("work_domain", 3), ("caps", 1), ("plus_tag", 1)])
    dom = rng.choice(["ayto-ejemplo.es", "clinica-sur.es", "grupoalfa.com", "uni-ejemplo.edu", "transportes-norte.es"])
    return "t_" + f, {"work_domain": f"{fi}.{l1}@{dom}", "caps": f"{fi.capitalize()}.{l1.capitalize()}@gmail.com",
                      "plus_tag": f"{fi}{l1}+compras@gmail.com"}[f]


TEST_TEMPLATES = [
    ("telecom", "Portabilidad solicitada por {PERSON} ({ID}) del número {PHONE} a nuestra compañía. Instalación de fibra en {ADDRESS}. Cargo mensual en {IBAN}."),
    ("telecom", "Llamada entrante. El titular, Sr. {PERSON}, informa de que la línea {PHONE} no tiene cobertura desde ayer. Se abre avería {TICKET}."),
    ("telecom", "Contrato de permanencia firmado por {PERSON}. Correo para la factura electrónica: {EMAIL}. Línea fija asociada: {PHONE2}."),
    ("suministros", "Cambio de titularidad del suministro eléctrico. Titular saliente: {PERSON2}. Titular entrante: {PERSON}, {ID}. Punto de suministro en {ADDRESS}. Domiciliar en {IBAN}."),
    ("suministros", "Aviso de corte por impago en {ADDRESS}. Deuda pendiente: {AMOUNT}. Si ya ha pagado, envíe el justificante a atencion@suministros-ejemplo.es indicando su DNI ({DNI})."),
    ("viajes", "Localizador {REF}. Pasajero 1: {PERSON}, documento {ID}, fecha de nacimiento {DOB}. Pasajero 2: {PERSON2}. Teléfono de contacto en destino: {PHONE}."),
    ("viajes", "Check-in hotel: huésped {PERSON}, nacionalidad española, D.N.I. {DNI}, expedido en {CITY}. Garantía con tarjeta {CARD}."),
    ("viajes", "perdí el vuelo de vuelta, me llamo {PERSON} y mi reserva es la {REF}. estoy localizable en el {PHONE} o en {EMAIL}"),
    ("seguros", "Declaración amistosa de accidente. Conductor A: {PERSON}, carnet asociado al DNI {DNI}, domicilio {ADDRESS}. Conductor B: {PERSON2}, NIE {NIE}, tel. {PHONE}."),
    ("seguros", "Póliza de vida. Tomador: {PERSON}. Beneficiaria: {PERSON2}, nacida el {DOB}. Prima anual: {AMOUNT}, cargo en la cuenta {IBAN}."),
    ("seguros", "El perito visitará la vivienda de {PERSON.first} en {ADDRESS} el {DATE}. Si no le viene bien, llame a {AGENT} al {PHONE}."),
    ("plataformas", "Alta como repartidor autónomo: {PERSON}, NIE {NIE}, afiliado a la Seguridad Social con el número {NSS}. Pagos semanales a {IBAN}."),
    ("plataformas", "Valoración del conductor {AGENT}: 2 estrellas. Comentario de {PERSON.first}: me dejó en {ADDRESS} en vez de en mi casa."),
    ("notaria", "Ante mí, Notario de {CITY}, comparecen don {PERSON}, con D.N.I. {DNI}, y doña {PERSON2}, con N.I.E. {NIE}, vecinos de {CITY}, con domicilio en {ADDRESS}."),
    ("notaria", "Testamento abierto de {PERSON}, nacido el {DOB}, con documento nacional de identidad {DNI}. Instituye heredera universal a {PERSON2}."),
    ("policia", "Denuncia {REF}. Denunciante: {PERSON}, documento {ID}, teléfono {PHONE}. Manifiesta que le han sustraído la cartera con la tarjeta {CARD} en la estación de {CITY}."),
    ("policia", "Diligencia de identificación de {PERSON}, de nacionalidad marroquí, con NIE {NIE}, domiciliado en {ADDRESS}."),
    ("empleo", "Currículum\n{PERSON}\n{ADDRESS}\n{PHONE} · {EMAIL}\nNacimiento: {DOB}\nExperiencia: 5 años como administrativo en {COMPANY}."),
    ("empleo", "Hola {PERSON.first}, gracias por tu candidatura. ¿Podrías confirmarnos tu disponibilidad para una entrevista el {DATE} a las {TIME}? Un saludo, {AGENT}, Selección."),
    ("empleo", "Para la nómina de diciembre: {PERSON}, NAF {NSS}, cuenta {IBAN}. Retención IRPF 15%."),
    ("gimnasio", "Inscripción: {PERSON} | móvil {PHONE} | {EMAIL} | cuota mensual {AMOUNT} domiciliada en {IBAN}"),
    ("veterinaria", "Ficha del paciente: Toby, mestizo, 6 años. Propietaria: {PERSON}, teléfono {PHONE}, dirección {ADDRESS}. Vacuna antirrábica al día."),
    ("comunidad", "Acta de la junta de propietarios de {ADDRESS}. Asisten {PERSON} (1º A), {PERSON2} (3º C) y el administrador, {AGENT}. Se aprueba la derrama de {AMOUNT}."),
    ("comunidad", "Vecinos: el del 2ºB, {PERSON.first}, ha dejado su número por si hay alguna fuga mientras está fuera: {PHONE}"),
    ("ong", "Socio nuevo: {PERSON}, NIF {DNI}, cuota trimestral de {AMOUNT} con cargo a {IBAN}. Desea certificado de donaciones para la renta en {EMAIL}."),
    ("chat", "jajaja vale, mándame tu número que el mío es {PHONE}"),
    ("chat", "tia el iban de la cuenta del viaje es {IBAN} pasadme 80 cada una"),
    ("chat", "le he dado tu correo a {PERSON2}, es {EMAIL} verdad?"),
    ("chat", "la fiesta es en casa de {PERSON.first}, {ADDRESS}, a partir de las {TIME}"),
    ("chat", "me ha llegado una carta a nombre de {PERSON} al buzon, sabes quien es?"),
    ("sanidad", "Hoja de urgencias. {PERSON}, {AGE} años, NSS {NSS}. Acompañante: {PERSON2} ({PHONE}). Diagnóstico: esguince de tobillo grado II."),
    ("sanidad", "Resultado de analítica disponible para {PERSON} (fecha de nacimiento {DOB}). Para consultarlo identifíquese con su {ID} en la web del servicio de salud."),
    ("educacion", "Lista de admitidos – {PERSON} ({DNI}), {PERSON2} ({NIE}). Reclamaciones hasta el {DATE}."),
    ("educacion", "Querida familia de {PERSON.first}: la excursión cuesta {AMOUNT}; ingresadlo en {IBAN} indicando el nombre del alumno. Dudas: {AGENT}, {PHONE}."),
    ("administracion", "Solicitud de ayuda al alquiler. Solicitante: {PERSON}, {ID}, nacido el {DOB}, vivienda en {ADDRESS}. Cuenta para el abono: {IBAN}. Teléfono: {PHONE}. Correo: {EMAIL}."),
    ("administracion", "Requerimiento: el contribuyente {PERSON}, NIF {DNI}, deberá aportar en diez días la documentación del expediente {REF}."),
    ("ecommerce", "Hola, el pedido {ORDER} venía a nombre de {PERSON} pero lo he recibido yo, {PERSON2}, en {ADDRESS}. Llamadme al {PHONE}."),
    ("ecommerce", "Pago rechazado con la tarjeta {CARD}. Titular: {PERSON}. Inténtelo con otro medio de pago."),
    ("csv", "{PERSON},{DNI},{DOB},{PHONE},{EMAIL}"),
    ("csv", "{PERSON}\t{NIE}\t{NSS}\t{IBAN}"),
    ("negativos", "Pedido {ORDER} preparado en el almacén de {CITY}. Importe: {AMOUNT}. Factura {INVOICE} emitida por {COMPANY} ({CIF})."),
    ("negativos", "Expediente {REF}: audiencia aplazada al {DATE}, {TIME}, sala 3 de los juzgados de {CITY}."),
]

EXTRA = {"DNI": dni, "NIE": nie, "IBAN": iban, "NSS": nss, "CARD": card}
