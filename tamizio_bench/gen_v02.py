"""SEALED held-out test split v0.2 for the Tamizio Spanish PII benchmark.

Written 12 Dec 2026, AFTER the Tamizio CLI config was frozen at commit d53d679 (origin/main).
Anyone who tunes the Tamizio CLI must not open this file or the data it writes. The CLI side scores the data
only through `tamizio bench`, once, with the frozen commit.

Independent of the dev split (templates_es.py) and of the v0.1 test split (heldout.py):
  - new domains and templates (none shared with dev or test-v0.1);
  - a new surface-format distribution per type, including formats used in neither earlier split;
  - new cities, street names, e-mail domains; names from several locales (Spain, Catalan/Basque/Galician,
    Latin America, Romania, Maghreb, other EU), because NIE holders and Latin American names are common in
    real Spanish data;
  - a new random seed (drawn from os.urandom, recorded in the sealed manifest).
Only the identifier generators/validators (tamizio_bench.ids: checksum maths) and the span format are shared.

python tamizio_bench/gen_v02.py --bench-repo . --n 2000 --seed 544175199 --out data/es-test-v0.2.jsonl
(reproduces data/es-test-v0.2.jsonl byte for byte; sha256 in data/manifest-test-v0.2.json). Published after its single scoring run.
"""
import argparse
import collections
import hashlib
import json
import random
import re
import string
import sys
import unicodedata
from datetime import date, timedelta
from pathlib import Path

VERSION = "0.2.0"
REF_DATE = date(2026, 12, 12)
MONTHS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
MONTHS_ABBR = ["ENE", "FEB", "MAR", "ABR", "MAY", "JUN", "JUL", "AGO", "SEP", "OCT", "NOV", "DIC"]
SLOT_RE = re.compile(r"\{\{|\}\}|\{([A-Za-z0-9_.]+)\}")
ids = None  # tamizio_bench.ids, imported in main()


def W(rng, items):
    v, w = zip(*items)
    return rng.choices(v, weights=w, k=1)[0]


def ascii_(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def slug(s):
    return re.sub(r"[^a-z]", "", ascii_(s.lower()))


# ---------------------------------------------------------------- places
CITIES = [  # (city, postcode prefix, landline prefix, province)
    ("Albacete", "02", "967", "Albacete"), ("Logroño", "26", "941", "La Rioja"), ("Huesca", "22", "974", "Huesca"),
    ("Toledo", "45", "925", "Toledo"), ("Lleida", "25", "973", "Lleida"), ("Reus", "43", "977", "Tarragona"),
    ("Sabadell", "08", "93", "Barcelona"), ("Terrassa", "08", "93", "Barcelona"), ("Elche", "03", "966", "Alicante"),
    ("Jerez de la Frontera", "11", "956", "Cádiz"), ("Marbella", "29", "952", "Málaga"), ("Burgos", "09", "947", "Burgos"),
    ("León", "24", "987", "León"), ("Lugo", "27", "982", "Lugo"), ("Ourense", "32", "988", "Ourense"),
    ("Badajoz", "06", "924", "Badajoz"), ("Castellón de la Plana", "12", "964", "Castellón"), ("Huelva", "21", "959", "Huelva"),
    ("Almería", "04", "950", "Almería"), ("Jaén", "23", "953", "Jaén"), ("Santa Cruz de Tenerife", "38", "922", "Santa Cruz de Tenerife"),
    ("Donostia-San Sebastián", "20", "943", "Gipuzkoa"), ("Sant Cugat del Vallès", "08", "93", "Barcelona"),
    ("Alcalá de Henares", "28", "91", "Madrid"), ("Móstoles", "28", "91", "Madrid"), ("Fuenlabrada", "28", "91", "Madrid"),
    ("Cartagena", "30", "968", "Murcia"), ("Ponferrada", "24", "987", "León"), ("Segovia", "40", "921", "Segovia"),
    ("Ciudad Real", "13", "926", "Ciudad Real"), ("Torrevieja", "03", "965", "Alicante"), ("Mataró", "08", "93", "Barcelona"),
    ("Dos Hermanas", "41", "955", "Sevilla"), ("Getxo", "48", "944", "Bizkaia"), ("Ferrol", "15", "981", "A Coruña"),
    ("Ibiza", "07", "971", "Illes Balears"), ("Arrecife", "35", "928", "Las Palmas"), ("Soria", "42", "975", "Soria"),
]
STREET_TYPES = [("Calle", 26), ("C/", 14), ("c/", 4), ("Cl.", 3), ("Avenida", 8), ("Avda.", 5), ("Av.", 3), ("Plaza", 4),
                ("Paseo", 3), ("Carrer", 4), ("Rambla", 2), ("Glorieta", 1), ("Camino", 2), ("Ronda", 2), ("Urbanización", 2),
                ("Partida", 1), ("Kalea", 1), ("Rúa", 1), ("Travessera", 1)]
STREET_NAMES = [
    "Pintor Sorolla", "Juan Ramón Jiménez", "Clara Campoamor", "Antonio Machado", "Santa Teresa", "Obispo Hurtado",
    "Maestro Rodrigo", "Emilia Pardo Bazán", "del Arenal", "de los Olmos", "de la Fuente", "Doctor Marañón",
    "Virgen de la Cabeza", "Martínez de la Rosa", "Hermanos Pinzón", "de Ramiro de Maeztu", "dels Tarongers", "del Comerç",
    "de Sant Pere", "Torres Quevedo", "Blas Infante", "de la Albufera", "Mariana Pineda", "del Pintor Rosales",
    "de Joaquín Costa", "de los Almendros", "Txurruka", "Rosalía de Castro", "de Menéndez Pelayo", "Cardenal Cisneros",
    "de la Ermita", "Velázquez Moreno", "de Vicente Aleixandre", "de las Acacias", "del Molino", "Alfonso X el Sabio",
    "Concepción Arenal", "de Gaudí", "de Santiago Ramón y Cajal", "Nueva del Carmen", "de la Diputación", "Los Pinos",
]


def gen_address(rng, city):
    name, cp_prefix, _, prov = city
    st = W(rng, STREET_TYPES)
    street = rng.choice(STREET_NAMES)
    if st in ("Carrer", "Kalea", "Rúa", "Travessera", "C/", "c/") and rng.random() < 0.5:
        street = re.sub(r"^(de la |de las |de los |dels |del |de )", "", street)
    if st == "Kalea":
        line1 = f"{street} {st}"
    else:
        line1 = f"{st} {street}"
    num = W(rng, [(str(rng.randint(1, 220)), 60), (f"n.º {rng.randint(1, 120)}", 8), (f"nº{rng.randint(1, 120)}", 5),
                  (f"num. {rng.randint(1, 120)}", 4), (f"{rng.randint(1, 90)}{rng.choice('ABC')}", 5), ("S/N", 3),
                  (f"{rng.randint(1, 60)}-{rng.randint(62, 98)}", 3)])
    sep = rng.choice([" ", ", ", ", "])
    line1 += sep + num
    floor = W(rng, [("", 30), (f"{rng.randint(1, 9)}º {rng.choice(['izq.', 'dcha.', 'izda', 'dcha', 'centro'])}", 14),
                    (f"{rng.randint(1, 9)}º{rng.choice('ABCDEFG')}", 12), (f"{rng.randint(1, 7)}.º {rng.choice('ABCD')}", 6),
                    (f"bajo {rng.choice('ABCD')}", 5), (f"entlo. {rng.randint(1, 4)}ª", 3), (f"{rng.randint(1, 8)}º {rng.randint(1, 4)}ª", 10),
                    (f"portal {rng.randint(1, 4)}, {rng.randint(1, 9)}º {rng.choice('ABCD')}", 5), (f"pta. {rng.randint(1, 30)}", 4),
                    (f"casa {rng.randint(1, 40)}", 2)])
    if floor:
        line1 += ", " + floor
    cp = cp_prefix + f"{rng.randint(1, 999):03d}"
    f = W(rng, [("full", 36), ("no_postcode", 16), ("street_only", 22), ("multiline", 8), ("s_province", 7),
                ("s_cp_label", 5), ("s_country", 4), ("s_city_dash", 2)])
    return f, {"full": f"{line1}, {cp} {name}", "no_postcode": f"{line1}, {name}", "street_only": line1,
               "multiline": f"{line1}\n{cp} {name}", "s_province": f"{line1}, {cp} {name} ({prov})",
               "s_cp_label": f"{line1}, C.P. {cp}, {name}", "s_country": f"{line1}, {cp} {name}, España",
               "s_city_dash": f"{line1} - {name}"}[f]


# ---------------------------------------------------------------- people
CAT_BASQ_GAL_M = ["Jordi", "Oriol", "Pau", "Arnau", "Joan", "Xavier", "Iker", "Aitor", "Xabier", "Unai", "Gorka", "Xosé", "Brais", "Iago", "Martí"]
CAT_BASQ_GAL_F = ["Montserrat", "Núria", "Mireia", "Laia", "Meritxell", "Ainhoa", "Itziar", "Uxue", "Nerea", "Amaia", "Uxía", "Antía", "Iria", "Roser", "Neus"]
CAT_BASQ_GAL_L = ["Puig", "Ferrer", "Vidal", "Soler", "Casals", "Roig", "Riera", "Pujol", "Sabaté", "Bosch", "Etxeberria", "Agirre",
                  "Goikoetxea", "Urrutia", "Arrieta", "Zubizarreta", "Otero", "Castro", "Varela", "Rial", "Pazos", "Seoane", "Cuíñas", "Mosquera"]
ORIGINS = [("es_ES", 56), ("regional", 10), ("es_MX", 5), ("es_AR", 4), ("es_CO", 6), ("ro_RO", 5), ("fr_DZ", 5),
           ("it_IT", 2), ("pt_PT", 2), ("fr_FR", 2), ("en_GB", 2), ("de_DE", 1)]
TWO_SURNAMES = {"es_ES", "regional", "es_MX", "es_CO"}


class Persona:
    def __init__(self, fakers, rng):
        self.origin = W(rng, ORIGINS)
        self.gender = rng.choice("MF")
        if self.origin == "regional":
            self.first = rng.choice(CAT_BASQ_GAL_M if self.gender == "M" else CAT_BASQ_GAL_F)
            self.last1 = rng.choice(CAT_BASQ_GAL_L)
            self.last2 = rng.choice(CAT_BASQ_GAL_L + [fakers["es_ES"].last_name() for _ in range(3)])
        else:
            fk = fakers[self.origin]
            self.first = fk.first_name_male() if self.gender == "M" else fk.first_name_female()
            self.last1 = fk.last_name()
            self.last2 = fk.last_name() if self.origin in TWO_SURNAMES else None

    def surnames(self):
        return f"{self.last1} {self.last2}" if self.last2 else self.last1

    def full(self, rng):
        opts = [("first_surnames", 52), ("first_last1", 18), ("caps", 6), ("surnames_comma_first", 6), ("initial_surname", 4),
                ("s_lower", 4), ("s_caps_surnames_comma_first", 5), ("s_title_caps_surnames", 3)]
        if self.last2:
            opts.append(("s_hyphen_surnames", 2))
        f = W(rng, opts)
        s = {"first_surnames": f"{self.first} {self.surnames()}", "first_last1": f"{self.first} {self.last1}",
             "caps": f"{self.first} {self.surnames()}".upper(), "surnames_comma_first": f"{self.surnames()}, {self.first}",
             "initial_surname": f"{self.first[0]}. {self.last1}", "s_lower": f"{self.first} {self.last1}".lower(),
             "s_caps_surnames_comma_first": f"{self.surnames().upper()}, {self.first}",
             "s_title_caps_surnames": f"{self.first} {self.surnames().upper()}",
             "s_hyphen_surnames": f"{self.first} {self.last1}-{self.last2}"}[f]
        return f"{f}@{self.origin}", s

    def email(self, rng):
        fi, l1 = slug(self.first.split()[0]), slug(self.last1)
        l2 = slug(self.last2) if self.last2 else slug(self.last1)[::-1][:3]
        user = W(rng, [(f"{fi}.{l1}", 26), (f"{fi}{l1}", 12), (f"{fi[0]}.{l1}", 8), (f"{fi}{l1}{rng.randint(1, 99)}", 10),
                       (f"{l1}.{fi}", 6), (f"{fi}_{l1}{rng.randint(80, 2008)}", 6), (f"{fi}{l1[:4]}{l2[:3]}", 6),
                       (f"{fi}-{l1}", 4), (f"{fi}{rng.randint(1, 999)}", 8)])
        dom = W(rng, [("gmail.com", 42), ("hotmail.com", 12), ("outlook.es", 7), ("yahoo.com", 4), ("icloud.com", 5),
                      ("live.com", 3), ("msn.com", 1), ("gmx.es", 1), ("proton.me", 2), ("movistar.es", 2), ("orange.es", 1),
                      ("xtec.cat", 1), ("euskaltel.net", 1), ("correo.ugr.es", 1), ("asesoria-ribera.es", 2), ("autoescuelasol.com", 1),
                      ("farmaciaprado.es", 1), ("talleresvelez.com", 1)])
        f = W(rng, [("derived", 90), ("s_capitalised", 5), ("s_spaced_at", 2), ("s_mailto_angle", 3)])
        addr = f"{user}@{dom}"
        if f == "s_capitalised":
            addr = f"{user.capitalize()}@{dom}"
        elif f == "s_spaced_at":
            addr = f"{user} @ {dom}"
        return f, addr


# ---------------------------------------------------------------- identifiers and their surface forms
def fmt_dni(rng, v):
    n, l = v[:8], v[8]
    f = W(rng, [("compact", 44), ("hyphen", 15), ("space", 8), ("dots", 9), ("lower_letter", 4), ("s_spaced_hyphen", 4),
                ("s_lower_hyphen", 4), ("s_es_prefix", 4), ("s_dots_hyphen_lower", 3), ("s_groups_hyphen", 3), ("s_leading_zero_short", 2)])
    if f == "s_leading_zero_short" and n[0] != "0":
        f = "compact"
    return f, {"compact": v, "hyphen": f"{n}-{l}", "space": f"{n} {l}", "dots": f"{n[:2]}.{n[2:5]}.{n[5:]}-{l}",
               "lower_letter": n + l.lower(), "s_spaced_hyphen": f"{n} - {l}", "s_lower_hyphen": f"{n}-{l.lower()}",
               "s_es_prefix": f"ES{v}", "s_dots_hyphen_lower": f"{n[:2]}.{n[2:5]}.{n[5:]}-{l.lower()}",
               "s_groups_hyphen": f"{n[:2]} {n[2:5]} {n[5:]}-{l}", "s_leading_zero_short": f"{n.lstrip('0')}{l}"}[f]


def fmt_nie(rng, v):
    p, n, l = v[0], v[1:8], v[8]
    f = W(rng, [("compact", 46), ("hyphens", 14), ("hyphen_end", 10), ("lower", 4), ("spaces", 6), ("s_hyphen_start", 8),
                ("s_space_hyphen", 5), ("s_dot_hyphen", 3), ("s_es_prefix", 2), ("s_lower_hyphen_end", 2)])
    return f, {"compact": v, "hyphens": f"{p}-{n}-{l}", "hyphen_end": f"{p}{n}-{l}", "lower": v.lower(),
               "spaces": f"{p} {n} {l}", "s_hyphen_start": f"{p}-{n}{l}", "s_space_hyphen": f"{p} {n}-{l}",
               "s_dot_hyphen": f"{p}.{n}-{l}", "s_es_prefix": f"ES{v}", "s_lower_hyphen_end": f"{p}{n}-{l}".lower()}[f]


def fmt_iban(rng, v):
    g = [v[i:i + 4] for i in range(0, len(v), 4)]
    f = W(rng, [("groups4", 46), ("compact", 24), ("dashes4", 6), ("ccc_style", 6), ("s_ccc_dashes", 5), ("s_country_split", 5),
                ("s_slash4", 2), ("s_lower_compact", 3), ("s_groups4_trailing_lower", 3)])
    return f, {"groups4": " ".join(g), "compact": v, "dashes4": "-".join(g),
               "ccc_style": f"{v[:4]} {v[4:8]} {v[8:12]} {v[12:14]} {v[14:]}",
               "s_ccc_dashes": f"{v[:4]}-{v[4:8]}-{v[8:12]}-{v[12:14]}-{v[14:]}",
               "s_country_split": f"{v[:2]} {v[2:4]} {' '.join(g[1:])}", "s_slash4": "/".join(g),
               "s_lower_compact": v.lower(), "s_groups4_trailing_lower": " ".join(g).lower()}[f]


def fmt_nss(rng, v):
    f = W(rng, [("compact", 34), ("slashes", 30), ("spaces", 10), ("dashes", 10), ("s_mixed", 6), ("s_2_4_4_2", 5), ("s_2slash10", 5)])
    return f, {"compact": v, "slashes": f"{v[:2]}/{v[2:10]}/{v[10:]}", "spaces": f"{v[:2]} {v[2:10]} {v[10:]}",
               "dashes": f"{v[:2]}-{v[2:10]}-{v[10:]}", "s_mixed": f"{v[:2]}-{v[2:10]}/{v[10:]}",
               "s_2_4_4_2": f"{v[:2]} {v[2:6]} {v[6:10]} {v[10:]}", "s_2slash10": f"{v[:2]}/{v[2:]}"}[f]


def gen_amex(rng):
    body = rng.choice(["34", "37"]) + "".join(rng.choice(string.digits) for _ in range(12))
    for d in string.digits:
        if ids.valid_card(body + d):
            return body + d
    raise AssertionError


def card_value(rng):
    if rng.random() < 0.06:
        v = gen_amex(rng)
        f = W(rng, [("s_amex_4_6_5", 70), ("s_amex_compact", 30)])
        return f, {"s_amex_4_6_5": f"{v[:4]} {v[4:10]} {v[10:]}", "s_amex_compact": v}[f]
    v = ids.gen_card(rng)
    g = [v[i:i + 4] for i in range(0, 16, 4)]
    f = W(rng, [("groups4", 55), ("compact", 28), ("dashes4", 8), ("s_spaced_pairs_last", 4), ("s_dots4", 3), ("s_slash4", 2)])
    return f, {"groups4": " ".join(g), "compact": v, "dashes4": "-".join(g),
               "s_spaced_pairs_last": f"{g[0]} {g[1]} {g[2]} {g[3][:2]} {g[3][2:]}", "s_dots4": ".".join(g), "s_slash4": "/".join(g)}[f]


def gen_phone(rng, city):
    kind = W(rng, [("mobile", 72), ("landline", 28)])
    if kind == "mobile":
        n = rng.choice("6666667") + "".join(rng.choice(string.digits) for _ in range(8))
        if n[0] == "7":
            n = "7" + rng.choice("1234") + n[2:]
    else:
        pre = city[2]
        n = pre + "".join(rng.choice(string.digits) for _ in range(9 - len(pre)))
    return kind, n


def fmt_phone(rng, kind, n):
    a, b, c = n[:3], n[3:6], n[6:]
    f = W(rng, [("3-3-3", 22), ("compact", 22), ("3-2-2-2", 11), ("+34_spaced", 11), ("+34_compact", 5), ("dots", 4),
                ("dashes", 4), ("s_+34_3-2-2-2", 6), ("s_paren0034", 2), ("s_dashes_3-2-2-2", 4), ("s_slashes", 2),
                ("s_+34_nospace_after_code_dash", 2), ("s_landline_paren_area", 5 if kind == "landline" else 0)])
    area = 2 if n[:2] in ("91", "93") else 3
    return f"{kind}_{f}", {"3-3-3": f"{a} {b} {c}", "compact": n, "3-2-2-2": f"{a} {n[3:5]} {n[5:7]} {n[7:]}",
                           "+34_spaced": f"+34 {a} {b} {c}", "+34_compact": "+34" + n, "dots": f"{a}.{b}.{c}", "dashes": f"{a}-{b}-{c}",
                           "s_+34_3-2-2-2": f"+34 {a} {n[3:5]} {n[5:7]} {n[7:]}", "s_paren0034": f"(0034) {a} {b} {c}",
                           "s_dashes_3-2-2-2": f"{a}-{n[3:5]}-{n[5:7]}-{n[7:]}", "s_slashes": f"{a}/{b}/{c}",
                           "s_+34_nospace_after_code_dash": f"+34-{n}",
                           "s_landline_paren_area": f"({n[:area]}) {n[area:]}"}[f]


def fmt_dob(rng, d):
    f = W(rng, [("dd/mm/yyyy", 34), ("long", 18), ("iso", 7), ("d/m/yy", 6), ("dd-mm-yyyy", 8), ("s_nopad", 9),
                ("s_long_del", 5), ("s_abbr_caps", 4), ("s_long_capital_month", 4), ("s_dd/mm/yy", 5)])
    return f, {"dd/mm/yyyy": f"{d.day:02d}/{d.month:02d}/{d.year}", "long": f"{d.day} de {MONTHS[d.month - 1]} de {d.year}",
               "iso": d.isoformat(), "d/m/yy": f"{d.day}/{d.month}/{str(d.year)[2:]}", "dd-mm-yyyy": f"{d.day:02d}-{d.month:02d}-{d.year}",
               "s_nopad": f"{d.day}/{d.month}/{d.year}", "s_long_del": f"{d.day} de {MONTHS[d.month - 1]} del {d.year}",
               "s_abbr_caps": f"{d.day:02d}/{MONTHS_ABBR[d.month - 1]}/{d.year}",
               "s_long_capital_month": f"{d.day} de {MONTHS[d.month - 1].capitalize()} de {d.year}",
               "s_dd/mm/yy": f"{d.day:02d}/{d.month:02d}/{str(d.year)[2:]}"}[f]


# ---------------------------------------------------------------- templates (all new)
# Labelled slots: PERSON PERSON.first PERSON2 PERSON2.first AGENT EMAIL EMAIL2 DNI NIE ID IBAN PHONE PHONE2 ADDRESS NSS CARD DOB
# Unlabelled: ORDER INVOICE CIF COMPANY DATE AMOUNT CITY REF TIME AGE PLATE COLEGIADO PRODUCT
TEMPLATES = [
    ("farmacia", "Receta electrónica dispensada a {PERSON}, tarjeta sanitaria asociada al DNI {DNI}. Medicamento: ibuprofeno 600 mg, 40 comprimidos. Aportación: {AMOUNT}."),
    ("farmacia", "Hola, soy {PERSON.first} de la farmacia. Ya ha llegado el encargo a nombre de {PERSON}, puede pasar a recogerlo. Si tiene dudas, estamos en el {PHONE}."),
    ("farmacia", "Pedido online {ORDER}: entrega en {ADDRESS}. Cliente {PERSON}, {EMAIL}. Producto {PRODUCT}."),
    ("autoescuela", "Matrícula curso permiso B\nAlumno/a: {PERSON}\nDNI/NIE: {ID}\nFecha de nacimiento: {DOB}\nDomicilio: {ADDRESS}\nMóvil: {PHONE}\nForma de pago: domiciliación {IBAN}"),
    ("autoescuela", "{PERSON.first}, tu examen práctico es el {DATE} a las {TIME} en el centro de exámenes de {CITY}. Trae el {ID} original. Profesor: {AGENT}."),
    ("trafico", "Notificación de denuncia. Vehículo matrícula {PLATE}. Titular: {PERSON}, NIF {DNI}, domicilio {ADDRESS}. Importe de la sanción: {AMOUNT}."),
    ("trafico", "Identificación del conductor: el titular del vehículo {PLATE} declara que conducía {PERSON2}, con permiso de conducir vinculado al documento {ID}, residente en {ADDRESS}."),
    ("alquiler_coches", "Contrato de alquiler {REF}. Conductor principal: {PERSON} ({ID}), nacido el {DOB}. Garantía: tarjeta {CARD}. Recogida en el aeropuerto de {CITY}."),
    ("alquiler_coches", "Buenas, he devuelto el coche {PLATE} con el depósito lleno pero me habéis cargado {AMOUNT} en la tarjeta {CARD}. Mi nombre es {PERSON}. Gracias."),
    ("mudanzas", "Presupuesto de mudanza para {PERSON}: origen {ADDRESS}, destino {CITY}. Fecha prevista {DATE}. Contacto: {PHONE} / {EMAIL}."),
    ("asesoria", "Para la declaración de la renta necesito: tu DNI ({DNI}), el de {PERSON2} si hacéis conjunta, la referencia catastral y el IBAN para la devolución ({IBAN}). Un saludo, {AGENT}."),
    ("asesoria", "Cliente: {PERSON}\nNIF: {DNI}\nCónyuge: {PERSON2}, NIF {DNI}\nHijos: 2\nDomicilio fiscal: {ADDRESS}\nTeléfono: {PHONE}"),
    ("asesoria", "Factura {INVOICE} de {COMPANY} ({CIF}) por servicios de gestoría a {PERSON}, NIF {DNI}. Base imponible {AMOUNT}."),
    ("extranjeria", "Solicitud de renovación de autorización de residencia. Interesado: {PERSON}, NIE {NIE}, nacido el {DOB}, con domicilio en {ADDRESS}. Afiliación a la Seguridad Social: {NSS}."),
    ("extranjeria", "Hola abogada, le escribo de parte de {PERSON2}. Mi nombre es {PERSON}, mi NIE es el {NIE} y me caduca la tarjeta el {DATE}. Mi teléfono {PHONE}."),
    ("deportes", "Licencia federativa temporada 2026/27. Deportista: {PERSON}, {ID}, fecha de nacimiento {DOB}. Club: {COMPANY}. Tutor legal: {PERSON2}, teléfono {PHONE}."),
    ("deportes", "Convocatoria para el partido del sábado contra el {CITY}: quedamos a las {TIME}. Si alguien no puede, que avise a {AGENT} al {PHONE}."),
    ("funeraria", "Contratación de servicio funerario. Fallecido: {PERSON2}. Solicitante: {PERSON}, {ID}, parentesco: hijo/a. Domicilio: {ADDRESS}. Teléfono: {PHONE}. Pago: {IBAN}."),
    ("citas", "Cita confirmada: {PERSON.first}, mañana a las {TIME} con {AGENT} (corte y color). Para anular, responde a este SMS o llama al {PHONE}."),
    ("citas", "Clínica dental: paciente {PERSON}, nacida el {DOB}, móvil {PHONE}, correo {EMAIL}. Presupuesto de ortodoncia {AMOUNT}, financiado con cargo a {IBAN}."),
    ("biblioteca", "Carné de biblioteca nº {REF} – {PERSON}, {ADDRESS}. Préstamos vencidos: 2. Aviso enviado a {EMAIL}."),
    ("guarderia", "Ficha de inscripción. Niño/a: {PERSON}, nacido el {DOB}. Madre/padre: {PERSON2}, {ID}, {PHONE}. Personas autorizadas a recoger: {AGENT}. Cuota a {IBAN}."),
    ("taller", "Orden de reparación {REF}. Vehículo {PLATE}. Cliente: {PERSON}, tel. {PHONE}. Presupuesto aceptado: {AMOUNT}. Avisar cuando esté listo."),
    ("reformas", "Hola {PERSON.first}! soy {AGENT} el de la reforma del baño. el lunes empezamos en {ADDRESS}, la señal de {AMOUNT} me la puedes pasar al {IBAN}"),
    ("academia", "Matrícula curso de inglés B2: {PERSON}, {EMAIL}, {PHONE}. Pago trimestral con tarjeta {CARD}."),
    ("energia", "Solicitud de bono social: titular {PERSON}, NIF {DNI}, unidad familiar: {PERSON2} ({DNI}). CUPS asociado al suministro de {ADDRESS}."),
    ("seguridad_social", "Solicitud de prestación por nacimiento. Progenitor/a: {PERSON}, NAF {NSS}, {ID}. Fecha del parto: {DATE}. Cuenta de abono: {IBAN}."),
    ("seguridad_social", "Duplicado de documento de afiliación para {PERSON}. Número de la Seguridad Social: {NSS}. Fecha de nacimiento: {DOB}."),
    ("whatsapp", "[{DATE}, {TIME}] {PERSON}: os paso el número de la casa rural {PHONE}\n[{DATE}, {TIME}] {PERSON2}: genial, reservo yo con mi tarjeta"),
    ("whatsapp", "[{DATE}, {TIME}] {PERSON.first}: alguien tiene el dni de {PERSON2.first}? lo piden para el hotel\n[{DATE}, {TIME}] {AGENT}: {DNI}"),
    ("sms", "Tu pedido {ORDER} se entregará hoy entre {TIME} y {TIME}. Repartidor: {AGENT}, {PHONE}."),
    ("email", "De: {PERSON} <{EMAIL}>\nPara: registro@ayto-ejemplo.es\nAsunto: certificado de empadronamiento\n\nBuenos días, necesito el certificado para {PERSON2}, que vive conmigo en {ADDRESS}. Gracias."),
    ("email", "From: {EMAIL}\nSubject: RE: alta en el portal\n\nHola {AGENT}, mi usuario debería ser {EMAIL}, no el antiguo {EMAIL2}. Un saludo, {PERSON.first}"),
    ("registro", "user_id=48213 name=\"{PERSON}\" email={EMAIL} phone={PHONE} action=checkout status=ok"),
    ("registro", "{{\"cliente\": \"{PERSON}\", \"documento\": \"{ID}\", \"telefono\": \"{PHONE}\", \"iban\": \"{IBAN}\"}}"),
    ("formulario", "nombre_completo: {PERSON}\nfecha_nacimiento: {DOB}\ndireccion: {ADDRESS}\ntelefono: {PHONE}\ncorreo: {EMAIL}\nacepta_privacidad: sí"),
    ("transcripcion", "agente buenas tardes le atiende {AGENT} en qué puedo ayudarle cliente hola sí mire llamo por la factura soy {PERSON} agente me puede dar el dni cliente sí el {DNI} agente gracias"),
    ("transcripcion", "cliente quería cambiar el número de cuenta agente dígame el iban cliente {IBAN} agente perfecto señor {PERSON.first} queda cambiado para el próximo recibo"),
    ("tabla", "| Nombre | DNI | Teléfono |\n|---|---|---|\n| {PERSON} | {DNI} | {PHONE} |\n| {PERSON2} | {DNI} | {PHONE2} |"),
    ("tabla", "{PERSON};{NIE};{DOB};{ADDRESS};{NSS}"),
    ("negativos", "Inspección técnica del vehículo {PLATE} realizada en {CITY} el {DATE}. Resultado: favorable. Taller: {COMPANY}, CIF {CIF}."),
    ("negativos", "Colegiado nº {COLEGIADO} del Colegio de Abogados de {CITY}. Expediente {REF}, vista señalada el {DATE} a las {TIME}."),
    ("negativos", "Pedido {ORDER}: 3 x {PRODUCT}, total {AMOUNT}. Factura {INVOICE} emitida por {COMPANY}, CIF {CIF}, con sede en {CITY}."),
]

LABELLED = {"PERSON", "PERSON.first", "PERSON2", "PERSON2.first", "AGENT", "EMAIL", "EMAIL2", "DNI", "NIE", "ID", "IBAN",
            "PHONE", "PHONE2", "ADDRESS", "NSS", "CARD", "DOB"}
TYPE_OF = {"PERSON": "PERSON", "PERSON2": "PERSON", "PERSON.first": "PERSON", "PERSON2.first": "PERSON", "AGENT": "PERSON",
           "EMAIL": "EMAIL", "EMAIL2": "EMAIL", "DNI": "DNI", "NIE": "NIE", "ID": "DNI", "IBAN": "IBAN", "PHONE": "PHONE",
           "PHONE2": "PHONE", "ADDRESS": "ADDRESS", "NSS": "NSS", "CARD": "CREDIT_CARD", "DOB": "DATE_OF_BIRTH"}
NOISY_SHARE = {"whatsapp": 0.5, "reformas": 0.5, "transcripcion": 1.0, "sms": 0.2}


def plate(rng):
    return f"{rng.randint(0, 9999):04d} {''.join(rng.choice('BCDFGHJKLMNPRSTVWXYZ') for _ in range(3))}"


def dob(rng):
    start = REF_DATE.replace(year=REF_DATE.year - 92)
    return start + timedelta(days=rng.randint(0, (REF_DATE.replace(year=REF_DATE.year - 1) - start).days))


def render(slot, rng, fakers, p1, p2, agent, city):
    if slot in ("PERSON", "PERSON2"):
        f, s = (p1 if slot == "PERSON" else p2).full(rng)
        return s, "PERSON", f
    if slot in ("PERSON.first", "PERSON2.first"):
        p = p1 if slot == "PERSON.first" else p2
        return p.first, "PERSON", f"first_only@{p.origin}"
    if slot == "AGENT":
        if rng.random() < 0.3:
            return f"{agent.first} {agent.last1}", "PERSON", f"agent_first_last@{agent.origin}"
        return agent.first, "PERSON", f"first_only@{agent.origin}"
    if slot in ("EMAIL", "EMAIL2"):
        f, s = (p1 if slot == "EMAIL" else p2).email(rng)
        return s, "EMAIL", f
    if slot == "ID":
        slot = "DNI" if rng.random() < 0.65 else "NIE"
    if slot == "DNI":
        f, s = fmt_dni(rng, ids.gen_dni(rng))
        return s, "DNI", f
    if slot == "NIE":
        f, s = fmt_nie(rng, ids.gen_nie(rng))
        return s, "NIE", f
    if slot == "IBAN":
        f, s = fmt_iban(rng, ids.gen_iban(rng))
        return s, "IBAN", f
    if slot in ("PHONE", "PHONE2"):
        kind, n = gen_phone(rng, city)
        f, s = fmt_phone(rng, kind, n)
        return s, "PHONE", f
    if slot == "ADDRESS":
        f, s = gen_address(rng, city)
        return s, "ADDRESS", f
    if slot == "NSS":
        f, s = fmt_nss(rng, ids.gen_nss(rng))
        return s, "NSS", f
    if slot == "CARD":
        f, s = card_value(rng)
        return s, "CREDIT_CARD", f
    if slot == "DOB":
        f, s = fmt_dob(rng, dob(rng))
        return s, "DATE_OF_BIRTH", f
    # unlabelled
    if slot == "ORDER":
        return rng.choice([f"{rng.randint(100_000_000, 999_999_999)}", f"WEB-{rng.randint(10000, 99999)}", f"P{rng.randint(1000000, 9999999)}"]), None, None
    if slot == "INVOICE":
        return rng.choice([f"2026-{rng.randint(1, 9999):04d}", f"FV{rng.randint(100000, 999999)}", f"S/{rng.randint(1, 9999)}"]), None, None
    if slot == "CIF":
        return ids.gen_company_cif(rng), None, None
    if slot == "COMPANY":
        return rng.choice(["Club Deportivo", "Asesoría", "Talleres", "Gestoría", "Transportes", "Inmobiliaria", "Reformas"]) + " " + \
            fakers["es_ES"].last_name() + rng.choice([" S.L.", " S.L.U.", ", S.A.", " C.B."]), None, None
    if slot == "DATE":
        d = REF_DATE + timedelta(days=rng.randint(-200, 200))
        return rng.choice([f"{d.day:02d}/{d.month:02d}/{d.year}", f"{d.day} de {MONTHS[d.month - 1]}", f"{d.day}/{d.month}/{str(d.year)[2:]}"]), None, None
    if slot == "AMOUNT":
        return rng.choice([f"{rng.randint(5, 4000)},{rng.randint(0, 99):02d} €", f"{rng.randint(5, 900)} €", f"€{rng.randint(5, 900)}", f"{rng.randint(20, 900)} eur"]), None, None
    if slot == "CITY":
        return rng.choice(CITIES)[0], None, None
    if slot == "REF":
        return rng.choice([f"{rng.choice(string.ascii_uppercase)}{rng.choice(string.ascii_uppercase)}-{rng.randint(10000, 99999)}",
                           f"{rng.randint(2025, 2026)}/{rng.randint(1, 99999):05d}", f"R{rng.randint(100000, 999999)}"]), None, None
    if slot == "TIME":
        return f"{rng.randint(7, 22)}:{rng.choice(['00', '10', '20', '30', '40', '50'])}", None, None
    if slot == "AGE":
        return str(rng.randint(1, 99)), None, None
    if slot == "PLATE":
        return plate(rng), None, None
    if slot == "COLEGIADO":
        return str(rng.randint(1000, 99999)), None, None
    if slot == "PRODUCT":
        return rng.choice(["crema hidratante 50 ml", "termómetro digital", "pack de mascarillas FFP2", "protector solar SPF 50",
                           "jarabe para la tos", "vitamina D 1000 UI"]), None, None
    raise KeyError(slot)


def build_doc(i, domain, tmpl, rng, fakers):
    p1, p2, agent = Persona(fakers, rng), Persona(fakers, rng), Persona(fakers, rng)
    city = rng.choice(CITIES)
    noisy = rng.random() < NOISY_SHARE.get(domain, 0.0)
    segs, pos = [], 0
    for m in SLOT_RE.finditer(tmpl):
        segs.append((tmpl[pos:m.start()], None, None))
        pos = m.end()
        if m.group(0) in ("{{", "}}"):
            segs.append((m.group(0)[0], None, None))
            continue
        s, typ, fmt = render(m.group(1), rng, fakers, p1, p2, agent, city)
        segs.append((s, typ, fmt))
    segs.append((tmpl[pos:], None, None))
    text, spans = "", []
    for s, typ, fmt in segs:
        if noisy:
            s = ascii_(s.lower())
        if typ:
            spans.append({"start": len(text), "end": len(text) + len(s), "type": typ, "value": s, "format": fmt})
        text += s
    return {"id": f"es-s{i:04d}", "lang": "es", "domain": domain, "noisy": noisy, "text": text, "spans": spans}


def validate(doc):
    assert not re.search(r"\{[A-Za-z0-9_.]+\}", doc["text"]), doc["id"]
    for sp in doc["spans"]:
        assert doc["text"][sp["start"]:sp["end"]] == sp["value"], (doc["id"], sp)
        v = sp["value"]
        if sp["type"] in ("DNI", "NIE"):
            core = v[2:] if v.upper().startswith("ES") else v
            assert ids.valid_dni(core) or ids.valid_dni(core.rjust(9, "0")), v
        elif sp["type"] == "IBAN":
            assert ids.valid_iban(v), v
        elif sp["type"] == "NSS":
            assert ids.valid_nss(v), v
        elif sp["type"] == "CREDIT_CARD":
            assert ids.valid_card(v), v


def _is_new(fmt):
    f = fmt.split("@")[0]
    return f.startswith("s_") or "_s_" in f


def template_weights(templates):
    freq, per = collections.Counter(), []
    for _, t in templates:
        s = {TYPE_OF[m.group(1)] for m in SLOT_RE.finditer(t) if m.group(1) in LABELLED}
        per.append(s)
        freq.update(s)
    return [0.3 + sum(1 / freq[x] for x in s) for s in per]


def main():
    global ids
    ap = argparse.ArgumentParser()
    ap.add_argument("--bench-repo", required=True)
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    sys.path.insert(0, a.bench_repo)
    from tamizio_bench import ids as _ids
    ids = _ids
    from faker import Faker
    rng = random.Random(a.seed)
    fakers = {}
    for k, (loc, _) in enumerate(ORIGINS):
        if loc != "regional":
            fakers[loc] = Faker(loc)
            fakers[loc].seed_instance(a.seed + k)
    weights = template_weights(TEMPLATES)
    docs = []
    for i in range(1, a.n + 1):
        domain, tmpl = rng.choices(TEMPLATES, weights=weights, k=1)[0]
        d = build_doc(i, domain, tmpl, rng, fakers)
        validate(d)
        docs.append(d)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as fh:
        for d in docs:
            fh.write(json.dumps(d, ensure_ascii=False) + "\n")
    counts = collections.Counter(sp["type"] for d in docs for sp in d["spans"])
    man = {"name": "tamizio-es-pii", "version": VERSION, "split": "test-sealed", "lang": "es", "file": out.name,
           "generator": "gen_v02.py (sealed; Faker multi-locale names + checksum-valid identifiers from tamizio_bench.ids)",
           "faker_version": __import__("faker").VERSION, "seed": a.seed, "n_docs": len(docs), "n_spans": sum(counts.values()),
           "spans_per_type": dict(sorted(counts.items())),
           "domains": dict(sorted(collections.Counter(d["domain"] for d in docs).items())),
           "noisy_docs": sum(d["noisy"] for d in docs), "n_templates": len(TEMPLATES),
           "sealed_format_share": round(sum(_is_new(sp["format"]) for d in docs for sp in d["spans"]) / sum(counts.values()), 3),
           "sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
           "offsets": "Python str indices (Unicode code points), end exclusive",
           "frozen_cli_commit": "d53d679", "license": "CC BY 4.0 (synthetic data; no real person)"}
    (out.parent / "manifest-test-v0.2.json").write_text(json.dumps(man, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(man, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
