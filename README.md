# Tamizio Spanish PII benchmark (es-v0.1, test v0.2)

Per-type recall of free, local PII detectors on Spanish identifiers: DNI, NIE, IBAN, NSS, Spanish phone
numbers and street addresses, plus names, emails, cards and dates of birth. Every record is synthetic.

## Results on test v0.2 (sealed, 12 Dec 2026): the number to quote

Test v0.1 below is no longer clean for the Tamizio CLI: we chose GLiNER's threshold (0.3) and wrote the CLI's
address-joining step while looking at test v0.1 results. So we built a new test split and scored it once:

1. **Froze the CLI first.** Commit `d53d679`, default engines rules + Presidio + GLiNER (threshold 0.3), recorded
   before any v0.2 data existed. The run script refused to start unless the CLI was at that commit with a clean tree
   and the data matched its sha256.
2. **Built test v0.2 apart from the CLI work** (`tamizio_bench/gen_v02.py`, seed 544175199): 2,000 documents, 7,703
   spans, 43 new templates across 25 domains (pharmacy, traffic fines, car rental, immigration, funeral, WhatsApp
   exports, e-mail headers, logs, JSON, call transcripts, tables…), new cities and streets, names from Spain,
   Catalonia/Basque Country/Galicia, Latin America, Romania, the Maghreb and other EU countries, and 16% of values in
   formats used in neither earlier split. Nobody working on the CLI saw it.
3. **Scored it once** on an RTX 2060, with every engine. Nothing was changed after seeing the result.

| Engine (all free, all local) | Test v0.2 recall | Precision |
|---|---|---|
| **Tamizio CLI default (rules + Presidio + GLiNER, GPU)** | **97.4 (97.0–97.7)** | 79.1 (78.3–79.9) |
| Tamizio CLI without a GPU (rules + Presidio) | 82.7 (81.8–83.5) | 90.9 (90.2–91.5) |
| GLiNER-PII alone (threshold 0.3) | 89.2 (88.5–89.9) | 87.5 |
| Presidio alone, Spanish config | 69.6 (68.5–70.6) | 80.3 |

Tamizio CLI default, per type: names 97.3, phones 100, DNI 96.2, addresses 86.5, dates of birth 99.8, email 100,
IBAN 99.8, NIE 100, NSS 100, cards 100. About 1 in 5 of its detections is not a labelled value (precision 79.1%).
Per type for the engines alone: `results/table-test-v0.2.md`; CLI output: `results/v0.2/`.

**Two GLiNER address numbers, both correct.** Inside the CLI, GLiNER alone masks 75.1% of addresses; run plainly
(`engines/run_gliner.py`) it masks 54.1%. Same model, labels and threshold. The difference is one CLI step that joins
address pieces the model splits apart ("Av. X," + "núm. 5," + "1.º 3.ª") and adds a trailing floor or door. Applying
that step to the plain GLiNER predictions and scoring them with this repo's scorer gives exactly 75.1% (column
"GLiNER-PII + Tamizio address join"); every other type moves by 0.3 points or less. 54.1% is the model; 75.1% is the
model plus that step. Presidio also scores differently inside the CLI, because the CLI switches off Presidio's date,
place and e-mail recognizers and covers those types with its own rules.

Test v0.2 is now spent: any further tuning of the CLI needs a new split.

## Results on test v0.1 (2 Dec 2026)

Held-out test split v0.1, "covered" recall = the value would be fully masked. 95% Wilson CI.

| Engine (all free, all local) | Test recall | Dev recall | Precision (test) |
|---|---|---|---|
| GLiNER-PII (NVIDIA, threshold 0.3) | **85.0 (84.2–85.9)** | 91.3 (90.6–92.0) | 90.4 |
| OpenAI Privacy Filter | 75.0 (74.0–76.0) | 85.4 (84.5–86.2) | 90.3 |
| Presidio, Spanish config | 62.8 (61.7–63.9) | 75.1 (74.0–76.1) | 83.0 |

Per type: `results/table-test.md` (headline) and `results/table.md` (dev). Findings:

- **No engine masks Spanish street addresses reliably.** Best: GLiNER 58.0% (54.3–61.7). Presidio 1.8%: it has no
  street-address recognizer and its spaCy model tags only the city. Written as "Av. X, núm. 5, 1.º 3.ª, 33406 Oviedo",
  addresses are 0% for all three: GLiNER drops the floor, OPF drops "núm. 5".
- **Engines fail on different types.** GLiNER is best on names (88.2) and addresses; OPF on email (99.6), NSS (96.5),
  DNI (85.1) and NIE (81.3). Neither alone covers what the other catches.
- **Presidio misses Spanish social-security numbers (4.3%)** and catches only 47% of DNI and 51% of NIE on test: it misses most values written with dots, spaces or slashes.
- **Writing style matters.** Recall drops 6–12 points from dev to test, where 40% of values use unseen formats
  (e.g. GLiNER on "Valentín Martínez C": 13.5%; OPF on lower-case IBAN: 27.5%; OPF on chat text: 52%).
- Raising GLiNER's threshold to 0.5 buys 0.5 points of precision for 5.4 points of recall. Keep 0.3.

"Covered" = every letter and digit of the value lies inside a detection of any type, i.e. redaction would
fully mask it. 95% Wilson interval in brackets; a document-level bootstrap interval is in `results/*.json`.

## Data

Three splits, same format. Report **test v0.2**; the dev split may be used to tune a detector.

- `data/es-test-v0.2.jsonl` (sealed test, 12 Dec 2026): 2,000 documents, 7,703 spans, seed 544175199, generator
  `tamizio_bench/gen_v02.py`, sha256 in `data/manifest-test-v0.2.json`. Scored once, then published.

- `data/es-test-v0.1.jsonl` (held-out test): 2,000 documents, 7,210 spans, seed 20261210, 42 templates and
  test-only surface formats (40% of values) in `tamizio_bench/heldout.py`, none shared with dev. Don't tune on it.
- `data/es-v0.1.jsonl` (dev): 2,000 documents, 6,292 labelled spans, 10 domains (customer support, HR, banking and
  insurance, health, rentals, legal and administration, form/CRM dumps, chat messages, e-commerce,
  education). 70 hand-written templates.
- One JSON record per line: `{"id", "lang", "domain", "noisy", "text", "spans": [{"start", "end", "type", "value", "format"}]}`.
  Offsets are Python string indices, end exclusive.
- `format` records how each value is written (`12.345.678-Z`, `+34 612 345 678`, address without postcode, …),
  so recall can be read per writing style.
- 9% of documents are lower-cased with accents removed (chat and support), as in real chat logs.
- Unlabelled hard negatives: order numbers (incl. 8-digit), invoice and file references, company tax IDs
  (CIF), company names, amounts, non-birth dates, cities on their own.

Dev split, spans per type:

| Type | Spans | Surface formats |
|---|---:|---|
| PERSON | 2,223 | full name with 1 or 2 surnames, CAPS, "Surname Surname, Name", initial + surname, first name only |
| PHONE | 927 | mobile and landline; spaced 3-3-3 and 3-2-2-2, compact, dots, dashes, +34, 0034, (+34) |
| DNI | 623 | `12345678Z`, `12345678-Z`, `12345678 Z`, `12.345.678-Z`, lower-case letter |
| ADDRESS | 647 | full with postcode, without postcode, street only, two lines |
| EMAIL | 545 | derived from the person's name; generic Faker addresses |
| IBAN | 417 | groups of 4, compact, dashes, grouped as bank/branch/check/account |
| NIE | 304 | `X1234567L`, `X-1234567-L`, `X1234567-L`, lower case, spaced |
| DATE_OF_BIRTH | 235 | `15/03/1987`, `15-03-1987`, `15 de marzo de 1987`, ISO, `15/3/87` |
| NSS | 160 | `281234567840`, `28/12345678/40`, spaced, dashes |
| CREDIT_CARD | 211 | groups of 4, compact, dashes (Luhn-valid) |

## Method

- Names: Faker `es_ES` 40.63.0. Identifiers: generated by `tamizio_bench/ids.py` with valid check characters
  (DNI/NIE mod-23 letter, IBAN mod-97, CCC check digits, NSS mod-97, Luhn); every value is re-validated after
  generation.
- Deterministic: `python -m tamizio_bench.generate --n 2000 --seed 20261202` (dev) and
  `--split test --n 2000 --seed 20261210 --out data/es-test-v0.1.jsonl` (test) reproduce the files byte for byte
  (sha256 in `data/manifest*.json`; verified on a second machine, Python 3.12 + Faker 40.63.0).
- Scoring: `python -m tamizio_bench.score --gold data/es-v0.1.jsonl --pred name=preds/x.jsonl`.
  Three recall criteria per gold span: covered (headline), overlap (any character), typed (overlap with a
  detection of the same type). Precision is type-agnostic: a detection that touches no labelled span is a
  false positive, so flagged cities and non-birth dates lower it.
- Engines and configuration: see `engines/`. GLiNER-PII `nvidia/gliner-PII` rev bd23e8ef, threshold 0.3
  (the card's evaluation threshold). OpenAI Privacy Filter `openai/privacy-filter` rev 7ffa9a04, decoded with the
  reference constrained Viterbi ("default" operating point), fp32. Both run on an RTX 2060 12GB: GLiNER 93 s,
  OPF ~580 s per 2,000 documents. Presidio: spaCy `es_core_news_md`, ES_NIF and ES_NIE
  recognizers, IBAN/email/card/date/phone recognizers registered for Spanish with Spanish context words,
  phone region ES (Presidio's default phone regions do not include Spain). All engines run locally.
- Engine labels are mapped to benchmark types (`engines/*.py`). The headline metric ignores the label, so a DNI
  tagged as an account number still counts as masked.

## Limits

- Synthetic text from templates is cleaner and more regular than real data; recall here is an upper-bound
  hint, not a guarantee for a given dataset. A real DPIA pack also needs recall on the customer's own labelled sample.
- Wilson intervals treat spans as independent; spans in one document are correlated, so the bootstrap interval
  is the more honest one where they differ.
- Address boundaries are a judgement call: a detector that masks only the city does not count as covered.

## Prior work

- MEDDOCAN, clinical de-identification in Spanish (IberLEF 2019): https://temu.bsc.es/meddocan
- Presidio and OpenAI Privacy Filter on Spanish synthetic customer-support text: https://arxiv.org/pdf/2608.02616
- REDACT, 25 languages incl. Spanish: https://arxiv.org/html/2606.19881

What this adds: per-type and per-format recall on Spanish identifiers (DNI/NIE, IBAN, NSS, phones, addresses)
across three free local engines.

## Licence

Data and results: CC BY 4.0 (`LICENSE-DATA`). Code: Apache-2.0 (`LICENSE`).
