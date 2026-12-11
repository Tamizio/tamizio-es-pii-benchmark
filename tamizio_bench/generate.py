"""Generate the synthetic Spanish PII benchmark.

python -m tamizio_bench.generate --n 1000 --seed 20261202 --out data/es-v0.1.jsonl

Every value is synthetic. Names come from Faker es_ES; identifiers are generated here with valid check
characters (validated again at the end). Each span records its surface `format` so recall can be broken
down by how the value is written.
"""
import argparse
import collections
import hashlib
import json
import random
import re
import unicodedata
from datetime import date, timedelta
from pathlib import Path

from faker import Faker
from faker.providers.date_time import change_year

from . import heldout, ids
from .templates_es import TEMPLATES

VERSION = "0.1.0"
LABELLED = {
    "PERSON": "PERSON", "PERSON.first": "PERSON", "PERSON2": "PERSON", "PERSON2.first": "PERSON", "AGENT": "PERSON",
    "EMAIL": "EMAIL", "EMAIL2": "EMAIL", "DNI": "DNI", "NIE": "NIE", "ID": None,  # ID resolves to DNI or NIE
    "IBAN": "IBAN", "PHONE": "PHONE", "PHONE2": "PHONE", "ADDRESS": "ADDRESS", "NSS": "NSS", "CARD": "CREDIT_CARD",
    "DOB": "DATE_OF_BIRTH",
}
SLOT_RE = re.compile(r"\{\{|\}\}|\{([A-Za-z0-9_.]+)\}")

CITIES = [  # (city, postcode prefix, landline prefix)
    ("Madrid", "28", "91"), ("Barcelona", "08", "93"), ("Valencia", "46", "96"), ("Sevilla", "41", "954"),
    ("Zaragoza", "50", "976"), ("Málaga", "29", "952"), ("Bilbao", "48", "94"), ("Alicante", "03", "965"),
    ("Murcia", "30", "968"), ("Valladolid", "47", "983"), ("Palma", "07", "971"), ("Las Palmas de Gran Canaria", "35", "928"),
    ("Granada", "18", "958"), ("A Coruña", "15", "981"), ("Vigo", "36", "986"), ("Gijón", "33", "985"),
    ("Girona", "17", "972"), ("Tarragona", "43", "977"), ("Córdoba", "14", "957"), ("Salamanca", "37", "923"),
    ("Santander", "39", "942"), ("Pamplona", "31", "948"), ("Badalona", "08", "93"), ("Getafe", "28", "91"),
    ("L'Hospitalet de Llobregat", "08", "93"), ("Vitoria-Gasteiz", "01", "945"), ("Oviedo", "33", "985"), ("Cáceres", "10", "927"),
]
STREET_TYPES = [("Calle", 30), ("C/", 18), ("Avenida", 8), ("Avda.", 6), ("Plaza", 5), ("Pza.", 2), ("Paseo", 4),
                ("Pº", 1), ("Camino", 2), ("Ronda", 2), ("Travesía", 2), ("Carrer", 4), ("Rúa", 1), ("Carretera", 1)]
STREET_NAMES = [
    "Mayor", "Real", "de la Constitución", "del Carmen", "Gran Vía", "de Alcalá", "de Atocha", "San Francisco",
    "de la Paz", "del Sol", "de Cervantes", "Nueva", "de la Iglesia", "del Mar", "de Goya", "de Velázquez",
    "de Blasco Ibáñez", "de Colón", "de Sant Joan", "de Pi i Margall", "de Aragó", "del Rosario", "de las Flores",
    "de Andalucía", "de Castilla", "de los Reyes Católicos", "de Federico García Lorca", "de Rosalía de Castro",
    "de la Libertad", "de Extremadura", "Doctor Fleming", "de Alfonso XII", "de Isabel la Católica", "del Pilar",
    "de Santa María", "de Valencia", "de Lepanto", "de la Estación", "del Puerto", "de Miguel Hernández",
]
EMAIL_DOMAINS = [("gmail.com", 40), ("hotmail.com", 15), ("yahoo.es", 6), ("outlook.es", 8), ("outlook.com", 5),
                 ("hotmail.es", 6), ("telefonica.net", 2), ("icloud.com", 4), ("protonmail.com", 1)]
MONTHS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
NOISY_SHARE = {"mensajeria": 0.6, "soporte": 0.2, "chat": 0.6, "telecom": 0.15}
# Faker resolves "today" from the system clock; pin it so the files reproduce on any day.
REF_DATE = date(2026, 12, 2)
SPLIT = "dev"  # set by main(); "test" switches to heldout templates and adds test-only formats


def _extra(rng):
    return SPLIT == "test" and rng.random() < heldout.EXTRA_SHARE  # share of docs lower-cased with accents stripped


def wchoice(rng, items):
    """items: list of (value, weight)."""
    vals, ws = zip(*items)
    return rng.choices(vals, weights=ws, k=1)[0]


def strip_accents(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").replace("¿", "").replace("¡", "")


def slug(s):
    return re.sub(r"[^a-z]", "", strip_accents(s.lower()))


# ---------------- surface formats ----------------
def fmt_dni(rng, v):
    f = wchoice(rng, [("compact", 45), ("hyphen", 20), ("space", 10), ("dots", 15), ("lower_letter", 10)])
    n, l = v[:8], v[8]
    return f, {"compact": v, "hyphen": f"{n}-{l}", "space": f"{n} {l}", "dots": f"{n[:2]}.{n[2:5]}.{n[5:]}-{l}",
               "lower_letter": n + l.lower()}[f]


def fmt_nie(rng, v):
    f = wchoice(rng, [("compact", 50), ("hyphens", 15), ("hyphen_end", 15), ("lower", 10), ("spaces", 10)])
    p, n, l = v[0], v[1:8], v[8]
    return f, {"compact": v, "hyphens": f"{p}-{n}-{l}", "hyphen_end": f"{p}{n}-{l}", "lower": v.lower(),
               "spaces": f"{p} {n} {l}"}[f]


def fmt_iban(rng, v):
    f = wchoice(rng, [("groups4", 50), ("compact", 30), ("dashes4", 10), ("ccc_style", 10)])
    g = [v[i:i + 4] for i in range(0, len(v), 4)]
    return f, {"groups4": " ".join(g), "compact": v, "dashes4": "-".join(g),
               "ccc_style": f"{v[:4]} {v[4:8]} {v[8:12]} {v[12:14]} {v[14:]}"}[f]


def gen_phone(rng, city_prefix):
    kind = wchoice(rng, [("mobile", 75), ("landline", 25)])
    if kind == "mobile":
        n = rng.choice("67") + "".join(rng.choice("0123456789") for _ in range(8))
        if n[0] == "7":
            n = "7" + rng.choice("1234") + n[2:]
    else:
        n = city_prefix + "".join(rng.choice("0123456789") for _ in range(9 - len(city_prefix)))
    return kind, n


def fmt_phone(rng, kind, n):
    if kind == "landline" and rng.random() < 0.5:
        p = 2 if n[:2] in ("91", "93", "94", "96") else 3
        local = n[p:]
        return "landline_grouped", f"{n[:p]} {local[:3]} {local[3:5]} {local[5:]}" if p == 2 else f"{n[:3]} {n[3:5]} {n[5:7]} {n[7:]}"
    f = wchoice(rng, [("3-3-3", 25), ("3-2-2-2", 15), ("compact", 20), ("dots", 8), ("dashes", 7),
                      ("+34_spaced", 12), ("+34_compact", 6), ("0034", 3), ("(+34)", 4)])
    a, b, c = n[:3], n[3:6], n[6:]
    return f"{kind}_{f}", {
        "3-3-3": f"{a} {b} {c}", "3-2-2-2": f"{a} {n[3:5]} {n[5:7]} {n[7:]}", "compact": n,
        "dots": f"{a}.{b}.{c}", "dashes": f"{a}-{b}-{c}", "+34_spaced": f"+34 {a} {b} {c}", "+34_compact": "+34" + n,
        "0034": f"0034 {a} {n[3:5]} {n[5:7]} {n[7:]}", "(+34)": f"(+34) {a}-{b}-{c}"}[f]


def gen_address(rng, city):
    name, cp_prefix, _ = city
    st = wchoice(rng, STREET_TYPES)
    street = rng.choice(STREET_NAMES)
    if st in ("C/", "Carrer", "Rúa"):
        street = re.sub(r"^(de la |de las |de los |del |de )", "", street) if rng.random() < 0.6 else street
    num = rng.choice([str(rng.randint(1, 180))] * 4 + [f"nº {rng.randint(1, 99)}", f"{rng.randint(1, 60)} bis", "s/n"])
    floor = wchoice(rng, [("", 30), (f"{rng.randint(1, 9)}º {rng.choice('ABCDEF')}", 25), (f"{rng.randint(1, 8)}º {rng.randint(1, 4)}ª", 15),
                          ("bajo", 6), (f"piso {rng.randint(1, 9)}, puerta {rng.randint(1, 6)}", 8), (f"esc. {rng.choice('AB')}, {rng.randint(1, 7)}º{rng.choice('ABCD')}", 6),
                          ("ático", 3), (f"{rng.randint(1, 6)}-{rng.randint(1, 4)}", 7)])
    cp = cp_prefix + f"{rng.randint(1, 999):03d}"
    line1 = f"{st} {street} {num}" if rng.random() < 0.5 else f"{st} {street}, {num}"
    if floor:
        line1 += f", {floor}"
    f = wchoice(rng, [("full", 45), ("no_postcode", 20), ("street_only", 25), ("multiline", 10)])
    return f, {"full": f"{line1}, {cp} {name}", "no_postcode": f"{line1}, {name}", "street_only": line1,
               "multiline": f"{line1}\n{cp} {name}"}[f]


def fmt_nss(rng, v):
    f = wchoice(rng, [("compact", 40), ("slashes", 35), ("spaces", 15), ("dashes", 10)])
    return f, {"compact": v, "slashes": f"{v[:2]}/{v[2:10]}/{v[10:]}", "spaces": f"{v[:2]} {v[2:10]} {v[10:]}",
               "dashes": f"{v[:2]}-{v[2:10]}-{v[10:]}"}[f]


def fmt_card(rng, v):
    f = wchoice(rng, [("groups4", 60), ("compact", 30), ("dashes4", 10)])
    g = [v[i:i + 4] for i in range(0, len(v), 4)]
    return f, {"groups4": " ".join(g), "compact": v, "dashes4": "-".join(g)}[f]


def fmt_date(rng, d, kinds=None):
    f = wchoice(rng, kinds or [("dd/mm/yyyy", 40), ("dd-mm-yyyy", 10), ("long", 30), ("iso", 10), ("d/m/yy", 10)])
    return f, {"dd/mm/yyyy": f"{d.day:02d}/{d.month:02d}/{d.year}", "dd-mm-yyyy": f"{d.day:02d}-{d.month:02d}-{d.year}",
               "long": f"{d.day} de {MONTHS[d.month - 1]} de {d.year}", "iso": d.isoformat(),
               "d/m/yy": f"{d.day}/{d.month}/{str(d.year)[2:]}"}[f]


class Persona:
    def __init__(self, fk, rng):
        self.gender = rng.choice("MF")
        self.first = fk.first_name_male() if self.gender == "M" else fk.first_name_female()
        self.last1, self.last2 = fk.last_name(), fk.last_name()

    def full(self, rng):
        f = wchoice(rng, [("first_last_last", 55), ("first_last", 25), ("caps", 8), ("last_last_comma_first", 6), ("initial_last", 6)])
        return f, {"first_last_last": f"{self.first} {self.last1} {self.last2}", "first_last": f"{self.first} {self.last1}",
                   "caps": f"{self.first} {self.last1} {self.last2}".upper(),
                   "last_last_comma_first": f"{self.last1} {self.last2}, {self.first}",
                   "initial_last": f"{self.first[0]}. {self.last1}"}[f]

    def email(self, rng):
        fi, l1, l2 = slug(self.first.split()[0]), slug(self.last1), slug(self.last2)
        user = wchoice(rng, [(f"{fi}.{l1}", 30), (f"{fi[0]}{l1}", 15), (f"{fi}{l1}{rng.randint(1, 99)}", 15),
                             (f"{fi}.{l1}.{l2}", 8), (f"{fi}_{l1}", 7), (f"{l1}{fi[0]}", 5), (f"{fi}{rng.randint(70, 2005)}", 10),
                             (f"{fi[0]}.{l1}{l2[:3]}", 10)])
        return "derived", f"{user}@{wchoice(rng, EMAIL_DOMAINS)}"


def build_doc(i, domain, tmpl, rng, fk):
    p1, p2, agent = Persona(fk, rng), Persona(fk, rng), Persona(fk, rng)
    city = rng.choice(CITIES)
    noisy = rng.random() < NOISY_SHARE.get(domain, 0.0)
    cache = {}
    segs = []  # (text, type or None, format, slot)
    pos = 0
    for m in SLOT_RE.finditer(tmpl):
        segs.append((tmpl[pos:m.start()], None, None, None))
        pos = m.end()
        tok = m.group(0)
        if tok in ("{{", "}}"):
            segs.append((tok[0], None, None, None))
            continue
        slot = m.group(1)
        segs.append((*render_slot(slot, rng, fk, p1, p2, agent, city, cache), slot))
    segs.append((tmpl[pos:], None, None, None))
    text, spans = "", []
    for s, typ, fmt, slot in segs:
        if noisy:
            s = strip_accents(s.lower())
        if typ:
            spans.append({"start": len(text), "end": len(text) + len(s), "type": typ, "value": s, "format": fmt})
        text += s
    return {"id": f"es-{'t' if SPLIT == 'test' else ''}{i:04d}", "lang": "es", "domain": domain, "noisy": noisy, "text": text, "spans": spans}


def date_of_birth(fk, minimum_age, maximum_age):
    """Faker's date_of_birth with "today" fixed to REF_DATE (same random draws)."""
    start, end = change_year(REF_DATE, -(maximum_age + 1)), change_year(REF_DATE, -minimum_age)
    dob = fk.date_time_ad(start_datetime=start, end_datetime=end).date()
    return dob if dob != start else dob + timedelta(days=1)


def render_slot(slot, rng, fk, p1, p2, agent, city, cache):
    """Returns (surface, type or None, format)."""
    if slot in ("PERSON", "PERSON2"):
        p = p1 if slot == "PERSON" else p2
        f, s = heldout.person(rng, p) if _extra(rng) else p.full(rng)
        return s, "PERSON", f
    if slot in ("PERSON.first", "PERSON2.first"):
        return (p1 if slot == "PERSON.first" else p2).first, "PERSON", "first_only"
    if slot == "AGENT":
        return agent.first, "PERSON", "first_only"
    if slot in ("EMAIL", "EMAIL2"):
        if rng.random() < 0.15:
            return fk.free_email(), "EMAIL", "faker"
        p = p1 if slot == "EMAIL" else p2
        f, s = heldout.email(rng, p) if _extra(rng) else p.email(rng)
        return s, "EMAIL", f
    if slot == "ID":
        slot = "DNI" if rng.random() < 0.7 else "NIE"
    if slot == "DNI":
        v = ids.gen_dni(rng)
        f, s = heldout.EXTRA["DNI"](rng, v) if _extra(rng) else fmt_dni(rng, v)
        return s, "DNI", f
    if slot == "NIE":
        v = ids.gen_nie(rng)
        f, s = heldout.EXTRA["NIE"](rng, v) if _extra(rng) else fmt_nie(rng, v)
        return s, "NIE", f
    if slot == "IBAN":
        v = ids.gen_iban(rng)
        f, s = heldout.EXTRA["IBAN"](rng, v) if _extra(rng) else fmt_iban(rng, v)
        return s, "IBAN", f
    if slot in ("PHONE", "PHONE2"):
        kind, n = gen_phone(rng, city[2])
        f, s = heldout.phone(rng, kind, n) if _extra(rng) else fmt_phone(rng, kind, n)
        return s, "PHONE", f
    if slot == "ADDRESS":
        f, s = heldout.address(rng, city) if _extra(rng) else gen_address(rng, city)
        return s, "ADDRESS", f
    if slot == "NSS":
        v = ids.gen_nss(rng)
        f, s = heldout.EXTRA["NSS"](rng, v) if _extra(rng) else fmt_nss(rng, v)
        return s, "NSS", f
    if slot == "CARD":
        v = ids.gen_card(rng)
        f, s = heldout.EXTRA["CARD"](rng, v) if _extra(rng) else fmt_card(rng, v)
        return s, "CREDIT_CARD", f
    if slot == "DOB":
        d = date_of_birth(fk, 1, 90)
        f, s = heldout.dob(rng, d) if _extra(rng) else fmt_date(rng, d)
        return s, "DATE_OF_BIRTH", f
    # ---- unlabelled filler / hard negatives ----
    if slot == "ORDER":
        return rng.choice([f"{rng.randint(10_000_000, 99_999_999)}", f"PED-{rng.randint(100000, 999999)}", f"#{rng.randint(100000, 9999999)}"]), None, None
    if slot == "INVOICE":
        return rng.choice([f"FAC-2026-{rng.randint(1, 99999):05d}", f"F26/{rng.randint(1, 999999):06d}", f"A-{rng.randint(1000, 99999)}"]), None, None
    if slot == "CIF":
        return ids.gen_company_cif(rng), None, None
    if slot == "COMPANY":
        return rng.choice(["Construcciones", "Distribuciones", "Talleres", "Logística", "Servicios", "Consultoría"]) + " " + fk.last_name() + rng.choice([" S.L.", " S.A.", " SL"]), None, None
    if slot == "DATE":
        return fmt_date(rng, fk.date_between_dates(REF_DATE + timedelta(days=-365.24), REF_DATE + timedelta(days=365.24)), [("dd/mm/yyyy", 50), ("long", 40), ("d/m/yy", 10)])[1], None, None
    if slot == "AMOUNT":
        return rng.choice([f"{rng.randint(10, 3000)},{rng.randint(0, 99):02d} €", f"{rng.randint(10, 999)} euros", f"{rng.randint(1, 9)}.{rng.randint(0, 999):03d},00 €"]), None, None
    if slot == "CITY":
        return city[0], None, None
    if slot == "TICKET":
        return rng.choice([f"#{rng.randint(10000, 99999)}", f"INC{rng.randint(0, 9999999):07d}", f"T-{rng.randint(1000, 9999)}"]), None, None
    if slot == "REF":
        return rng.choice([f"EXP-2026-{rng.randint(1, 999999):06d}", f"2026/{rng.randint(1, 999999):06d}", f"{rng.randint(1000, 9999)}-{rng.choice('ABCDEFGH')}{rng.choice('ABCDEFGH')}"]), None, None
    if slot == "TIME":
        return f"{rng.randint(8, 21)}:{rng.choice(['00', '15', '30', '45'])}", None, None
    if slot == "AGE":
        return str(rng.randint(18, 95)), None, None
    if slot == "LAST4":
        return f"{rng.randint(0, 9999):04d}", None, None
    raise KeyError(slot)


def template_weights(templates):
    """Up-weight templates that carry rare types so every type gets a usable sample size."""
    freq = collections.Counter()
    slots_per = []
    for _, t in templates:
        s = [LABELLED.get(m.group(1)) or ("DNI" if m.group(1) == "ID" else None) for m in SLOT_RE.finditer(t) if m.group(1) and m.group(1) in LABELLED]
        slots_per.append(s)
        freq.update(set(s))
    return [0.3 + sum(1 / freq[x] for x in set(s)) for s in slots_per]


def validate(doc):
    assert not re.search(r"\{[A-Za-z0-9_.]+\}", doc["text"]), ("unfilled slot", doc["id"])
    for sp in doc["spans"]:
        assert doc["text"][sp["start"]:sp["end"]] == sp["value"], (doc["id"], sp)
        v = sp["value"]
        if sp["type"] in ("DNI", "NIE"):
            assert ids.valid_dni(v), v
        elif sp["type"] == "IBAN":
            assert ids.valid_iban(v), v
        elif sp["type"] == "NSS":
            assert ids.valid_nss(v), v
        elif sp["type"] == "CREDIT_CARD":
            assert ids.valid_card(v), v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=20261202)
    ap.add_argument("--out", default="data/es-v0.1.jsonl")
    ap.add_argument("--split", choices=["dev", "test"], default="dev")
    a = ap.parse_args()
    global SPLIT
    SPLIT = a.split
    templates = TEMPLATES if a.split == "dev" else heldout.TEST_TEMPLATES
    rng = random.Random(a.seed)
    fk = Faker("es_ES")
    fk.seed_instance(a.seed)
    weights = template_weights(templates)
    docs = []
    for i in range(1, a.n + 1):
        domain, tmpl = rng.choices(templates, weights=weights, k=1)[0]
        d = build_doc(i, domain, tmpl, rng, fk)
        validate(d)
        docs.append(d)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as fh:
        for d in docs:
            fh.write(json.dumps(d, ensure_ascii=False) + "\n")
    counts = collections.Counter(sp["type"] for d in docs for sp in d["spans"])
    manifest = {
        "name": "tamizio-es-pii", "version": VERSION, "split": a.split, "lang": "es", "file": out.name,
        "generator": "tamizio_bench.generate (Faker es_ES names + checksum-valid generated identifiers)",
        "faker_version": __import__("faker").VERSION, "seed": a.seed, "n_docs": len(docs),
        "n_spans": sum(counts.values()), "spans_per_type": dict(sorted(counts.items())),
        "domains": dict(sorted(collections.Counter(d["domain"] for d in docs).items())),
        "noisy_docs": sum(d["noisy"] for d in docs), "n_templates": len(templates),
        "sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
        "offsets": "Python str indices (Unicode code points), end exclusive",
        "license": "CC BY 4.0 (synthetic data; no real person)",
    }
    (out.parent / ("manifest.json" if a.split == "dev" else f"manifest-{a.split}.json")).write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
