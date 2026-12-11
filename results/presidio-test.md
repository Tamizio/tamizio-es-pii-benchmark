Recall (covered = value fully masked), 95% Wilson CI. Gold: `es-test-v0.1.jsonl`.

| Type | n | presidio |
|---|---:|---|
| ADDRESS | 665 | 1.8 (1.0–3.1) |
| CREDIT_CARD | 190 | 51.1 (44.0–58.1) |
| DATE_OF_BIRTH | 395 | 66.3 (61.5–70.8) |
| DNI | 730 | 47.1 (43.5–50.7) |
| EMAIL | 450 | 100.0 (99.2–100.0) |
| IBAN | 594 | 69.5 (65.7–73.1) |
| NIE | 475 | 50.7 (46.3–55.2) |
| NSS | 254 | 4.3 (2.4–7.6) |
| PERSON | 2536 | 70.1 (68.3–71.9) |
| PHONE | 921 | 99.9 (99.4–100.0) |
| **ALL** | 7210 | 62.8 (61.7–63.9) |
| Precision (type-agnostic) | | 83.0 |

Lenient (any overlap) / typed recall, ALL types: presidio 74.5 / 67.4
