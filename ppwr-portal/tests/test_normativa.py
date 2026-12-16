"""Test di coerenza con il Reg. (UE) 2025/40 (PPWR): nessun dato inventato nelle
schede, dichiarazioni fornitore esplicite, nota di responsabilita' sempre presente.

Non usano PDF reali di clienti: la Scheda Tecnica Madiwor e' simulata.
"""
import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pdfplumber

import i18n
from pipeline import REQUIRED_MATERIAL_COLUMNS, load_materiali, run

ROOT = Path(__file__).parents[1]
MATERIALS = ROOT / "materiali_stub.csv"


def parsed(material_id="MAT1", lang="it", finiture=None):
    return {
        "id_prodotto": "TEST-1", "descrizione": "Etichetta di prova", "cliente": "Cliente test",
        "materiale": "Materiale test", "id_materiale": material_id,
        "larghezza_A": "100", "altezza_B": "100", "gap_C": "3", "colori": "4",
        "etichette_rotolo": "1000", "lunghezza_rotolo": "100.00",
        "finiture": finiture or [], "lang": lang,
    }


def row(**kw):
    r = {
        "id_materiale": "MAT1", "materiale_nome": "Materiale test", "tipo_normalizzato": "PAP 100%",
        "grammatura_frontale_gmq": "100", "pct_riciclato_frontale": "0",
        "grammatura_adesivo_gmq": "20", "pct_riciclato_adesivo": "0",
        "adesivo_tipo": "Acrilico", "is_example": "false", "fonte": "test",
    }
    r.update(kw)
    return r


def generate(tmp, material, scheda):
    table = Path(tmp) / "m.csv"
    with open(table, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=sorted(REQUIRED_MATERIAL_COLUMNS))
        w.writeheader()
        w.writerow(material)
    out = Path(tmp) / "out.pdf"
    with patch("pipeline.parse_scheda", return_value=scheda):
        data = run("ignored.pdf", out, table)
    with pdfplumber.open(out) as pdf:
        text = "\n".join(p.extract_text() or "" for p in pdf.pages)
    return data, " ".join(text.split())


class NormativaTests(unittest.TestCase):
    def test_catalog_counts(self):
        mats = load_materiali(MATERIALS)
        self.assertEqual(len(mats), 70)
        self.assertEqual(sum(m["is_example"] == "true" for m in mats.values()), 24)
        self.assertEqual(sum(m["is_example"] == "false" for m in mats.values()), 46)

    def test_example_material_prints_no_invented_numbers(self):
        with tempfile.TemporaryDirectory() as tmp:
            data, text = generate(tmp, row(is_example="true", tipo_normalizzato="PAP 100% (esempio)"), parsed())
        self.assertTrue(data["_unvalidated"])
        self.assertEqual(data["peso_totale"], "n.d.")
        self.assertEqual(dict((c, v) for c, v, _ in data["pesi"])["Materiale frontale"], "n.d.")
        self.assertNotIn("1.0000", text)   # 100x100 mm x 100 g/m2 = 1.0000 g (valore d'esempio)
        self.assertNotIn("esempio", text.lower())
        self.assertIn("non ancora validati", text)

    def test_hot_foil_is_a_declared_estimate(self):
        with tempfile.TemporaryDirectory() as tmp:
            data, text = generate(tmp, row(), parsed(finiture=["Stampa a caldo Gold"]))
        rows = {c: (v, m) for c, v, m in data["pesi"]}
        v, m = rows["Stampa a caldo Gold"]
        self.assertEqual(v, "0.0040")        # 100x100 mm x 20% x 2 g/m2
        self.assertIn("STIMA UltraPixel", m)
        self.assertIn("stime UltraPixel", data["peso_totale"])

    def test_responsibility_note_is_always_present(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, text = generate(tmp, row(), parsed())
        for needle in ("art. 39", "artt. 16 e 38", "unico responsabile", "non è un certificato di terza parte"):
            self.assertIn(needle, text)

    def test_supplier_declarations_missing_are_explicit_not_silent(self):
        with tempfile.TemporaryDirectory() as tmp:
            data, text = generate(tmp, row(), parsed())
        self.assertIn("dichiarazione del fornitore non ancora acquisita", text)
        self.assertTrue(data["conformita"]["_pfas_missing"])

    def test_fedrigoni_declarations_cite_article_scope_and_limits(self):
        mat = row(fonte="Fedrigoni - scheda tecnica TEST (01/01/2026)")
        with tempfile.TemporaryDirectory() as tmp:
            _, text = generate(tmp, mat, parsed())
        low = text.lower()
        self.assertIn("art. 5(5)", low)
        self.assertIn("contatto con alimenti", low)
        self.assertIn("12/08/2026", text)
        self.assertIn("50 ppm", text)
        self.assertIn("100 mg/kg", text)
        self.assertIn("art. 5(4)", low)
        self.assertIn("intero sistema", text)

    def test_fasson_sheet_uses_avery_letter_and_real_weights(self):
        mats = load_materiali(MATERIALS)
        for code, front in (("AU266", "115"), ("AA335", "95")):
            self.assertEqual(mats[code]["is_example"], "false")
            self.assertEqual(mats[code]["grammatura_frontale_gmq"], front)
        with tempfile.TemporaryDirectory() as tmp:
            data, text = generate(tmp, dict(mats["AU266"]), parsed("AU266"))
        rows = {c: v for c, v, _ in data["pesi"]}
        self.assertEqual(rows["Materiale frontale"], "1.1500")   # 100x100 mm x 115 g/m2
        self.assertEqual(rows["Adesivo"], "0.2000")              # stima dichiarata 20 g/m2 (non pubblicata)
        self.assertIn("STIMA UltraPixel", " ".join(m for _, _, m in data["pesi"]))
        self.assertFalse(data["_unvalidated"])
        self.assertIn("Avery Dennison", text)
        self.assertIn("art. 5(4)", text.lower())

    def test_avery_pfas_annex_code_is_flagged(self):
        from pipeline import avery_compliance
        flagged = avery_compliance(row(id_materiale="AF188", fonte="Madiwor · FASSON ·"))
        clean = avery_compliance(row(id_materiale="AU266", fonte="Avery Dennison PDS AU266"))
        self.assertTrue(flagged["_pfas_missing"])
        self.assertFalse(clean["_pfas_missing"])

    def test_french_sheet_has_responsibility_note(self):
        mat = row(fonte="Fedrigoni - scheda tecnica TEST (01/01/2026)")
        with tempfile.TemporaryDirectory() as tmp:
            _, text = generate(tmp, mat, parsed(lang="fr"))
        self.assertIn("seul responsable", text)
        self.assertIn("art. 39", text)
        self.assertIn("contact avec les aliments", text)

    def test_i18n_keys_are_identical_in_both_languages(self):
        self.assertEqual(set(i18n.DOC["it"]), set(i18n.DOC["fr"]))


if __name__ == "__main__":
    unittest.main()
