"""Run Presidio with a Spanish configuration and write predictions in benchmark format.

pip install presidio-analyzer==2.2.366 \
  https://github.com/explosion/spacy-models/releases/download/es_core_news_md-3.8.0/es_core_news_md-3.8.0-py3-none-any.whl
python engines/run_presidio.py data/es-v0.1.jsonl preds/presidio.jsonl

Configuration (documented in the README): spaCy es_core_news_md NER for PERSON/LOCATION; Spain recognizers
ES_NIF and ES_NIE; the generic IBAN, email, credit-card, date and phone recognizers re-registered for "es"
with Spanish context words; phone region set to ES (Presidio's default regions do not include Spain).
All scores are kept (threshold 0); the scorer can apply --min-score.
"""
import json
import sys
import time

from presidio_analyzer import AnalyzerEngine, RecognizerRegistry
from presidio_analyzer.nlp_engine import NlpEngineProvider
from presidio_analyzer.predefined_recognizers import (CreditCardRecognizer, DateRecognizer, EmailRecognizer,
                                                      EsNieRecognizer, EsNifRecognizer, IbanRecognizer,
                                                      PhoneRecognizer, SpacyRecognizer)

MAP = {"PERSON": "PERSON", "LOCATION": "ADDRESS", "ES_NIF": "DNI", "ES_NIE": "NIE", "IBAN_CODE": "IBAN",
       "PHONE_NUMBER": "PHONE", "EMAIL_ADDRESS": "EMAIL", "CREDIT_CARD": "CREDIT_CARD", "DATE_TIME": "DATE_OF_BIRTH"}


def build():
    nlp = NlpEngineProvider(nlp_configuration={
        "nlp_engine_name": "spacy", "models": [{"lang_code": "es", "model_name": "es_core_news_md"}],
        "ner_model_configuration": {"model_to_presidio_entity_mapping": {"PER": "PERSON", "LOC": "LOCATION", "ORG": "ORGANIZATION", "MISC": "MISC"},
                                    "low_confidence_score_multiplier": 0.4, "low_score_entity_names": ["ORGANIZATION"]},
    }).create_engine()
    reg = RecognizerRegistry(supported_languages=["es"])
    for r in [
        SpacyRecognizer(supported_language="es", supported_entities=["PERSON", "LOCATION"]),
        EsNifRecognizer(), EsNieRecognizer(),
        IbanRecognizer(supported_language="es", context=["iban", "cuenta", "bancaria", "transferencia", "domiciliación", "ingresar"]),
        EmailRecognizer(supported_language="es", context=["email", "correo", "mail", "e-mail"]),
        CreditCardRecognizer(supported_language="es", context=["tarjeta", "crédito", "débito", "visa", "mastercard"]),
        DateRecognizer(supported_language="es", context=["nacimiento", "nacido", "nacida", "fecha"]),
        PhoneRecognizer(supported_language="es", supported_regions=("ES",), context=["teléfono", "telefono", "móvil", "movil", "tel", "llamar", "número", "fijo"]),
    ]:
        reg.add_recognizer(r)
    return AnalyzerEngine(nlp_engine=nlp, registry=reg, supported_languages=["es"])


def main(src, dst):
    eng = build()
    t0, n = time.time(), 0
    with open(src, encoding="utf-8") as fi, open(dst, "w", encoding="utf-8") as fo:
        for line in fi:
            d = json.loads(line)
            res = eng.analyze(text=d["text"], language="es", score_threshold=0.0)
            spans = [{"start": r.start, "end": r.end, "type": MAP.get(r.entity_type, r.entity_type), "score": round(r.score, 4),
                      "engine_label": r.entity_type} for r in res]
            fo.write(json.dumps({"id": d["id"], "spans": spans}, ensure_ascii=False) + "\n")
            n += 1
    print(f"{n} docs in {time.time() - t0:.1f}s", file=sys.stderr)


if __name__ == "__main__":
    main(*sys.argv[1:3])
