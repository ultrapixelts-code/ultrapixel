import pdfplumber
import re
from pathlib import Path

from errors import InvalidPDFError, PDFNotRecognizedError
from i18n import err as i18n_err


REQUIRED_FIELDS = (
    "id_prodotto",
    "descrizione",
    "cliente",
    "materiale",
    "id_materiale",
    "larghezza_A",
    "altezza_B",
)

# Il template Madiwor stampa etichette di campo fisse (non i dati inseriti
# dall'operatore, che possono restare in qualunque lingua). La versione italiana
# è quella osservata su tutte le schede reali finora. La versione francese è
# stata verificata su una scheda Madiwor reale (117227_Spec.pdf, 09/07/2026) e
# usa un vocabolario diverso da una traduzione letterale dell'italiano: "UGS:"
# per l'ID prodotto (non "ID Produit:"), "MATIÈRE:" per il materiale (non
# "MATÉRIAU:"), "Identifiant:" per l'ID materiale (non "ID Matériau:"),
# "Étiquettes par Rouleaux:"/"Longueur par Rouleaux:" (senza "Unité"),
# "Nombre de couleurs:" invece di "Couleurs:". Le varianti "letterali" restano
# come fallback nel caso una diversa configurazione Madiwor le usi davvero, ma
# quelle confermate sul documento reale vengono provate per prime. Ogni campo
# prova quindi i pattern italiani e francesi, nell'ordine.
FIELD_PATTERNS = {
    "id_prodotto": (
        r"ID Prodotto:\s*(\d+)",
        r"UGS\s*:\s*(\d+)",
        r"ID Produit:\s*(\d+)",
        r"N°\s*Produit:\s*(\d+)",
    ),
    "materiale": (r"MATERIALE:\s*(.+)", r"MATI[ÈE]RE\s*:\s*(.+)", r"MAT[ÉE]RIAU\s*:\s*(.+)"),
    "id_materiale": (
        r"ID Materiale:\s*(.+)",
        r"Identifiant\s*:\s*(.+)",
        r"ID Mat[ée]riau\s*:\s*(.+)",
    ),
    "colori": (
        r"Colori:\s*(\d+)",
        r"(?:Nombre de )?[Cc]ouleurs\s*:\s*(\d+)",
    ),
    "etichette_rotolo": (
        r"Etichette per Unit\S* in Rotolo:\s*(\d+)",
        r"[ÉE]tiquettes par (?:[Uu]nit[ée] en )?[Rr]ouleaux?\s*:\s*(\d+)",
    ),
    "lunghezza_rotolo": (
        r"Lunghezza per Unit\S* in Rotolo:\s*([\d.,]+)\s*m",
        r"[Ll]ongueur par (?:[Uu]nit[ée] en )?[Rr]ouleaux?\s*:\s*([\d.,]+)\s*m",
    ),
}

CLIENTE_PREFIXES = (r"^CLIENTE\s*", r"^CLIENT\s*")
DESCRIZIONE_PREFIXES = (
    r"^ID Prodotto:\s*\d+\s*",
    r"^UGS\s*:\s*\d+\s*",
    r"^ID Produit:\s*\d+\s*",
    r"^N°\s*Produit:\s*\d+\s*",
)
COLORI_ANCHOR_RE = re.compile(r"^(colori|couleurs):$", re.IGNORECASE)

# Parole che identificano la lingua della scheda: etichette fisse del
# template Madiwor e i nomi di finitura più comuni. Usate solo per stimare
# la lingua "principale" del documento (vince la lingua con più occorrenze;
# a parità, o in assenza di indizi francesi, resta l'italiano di default —
# cioè il comportamento storico del portale non cambia per le schede già
# in uso).
IT_LANG_MARKERS = (
    "SCHEDA TECNICA", "CLIENTE", "MATERIALE:", "ID MATERIALE", "ID PRODOTTO",
    "COLORI:", "ETICHETTE PER", "LUNGHEZZA PER", "PROCESSI DI FINITURA",
    "CON STAMPA", "VERNICE", "STAMPA A CALDO",
)
FR_LANG_MARKERS = (
    "FICHE TECHNIQUE", "CLIENT", "MATIÈRE:", "MATIERE:", "MATÉRIAU", "MATERIAU",
    "IDENTIFIANT:", "UGS:", "ID MATÉRIAU", "ID MATERIAU", "ID PRODUIT",
    "COULEURS:", "ÉTIQUETTES PAR", "ETIQUETTES PAR", "LONGUEUR PAR",
    "PROCESSUS DE FINITION", "IMPRIMÉES", "IMPRIMEES", "AVEC IMPRESSION",
    "VERNIS", "DORURE",
)


def find(text, pattern, default=None):
    m = re.search(pattern, text or "")
    return m.group(1).strip() if m else default


def find_any(text, patterns, default=None):
    for pattern in patterns:
        value = find(text, pattern)
        if value is not None:
            return value
    return default


def strip_any_prefix(text, prefixes):
    for prefix in prefixes:
        stripped = re.sub(prefix, "", text)
        if stripped != text:
            return stripped
    return text


def detect_lang(full_text):
    """Stima la lingua principale della scheda contando le etichette riconosciute.

    Non richiede che il documento sia scritto in una sola lingua: un documento
    con campi o finiture misti viene comunque assegnato alla lingua con più
    occorrenze. In caso di parità (inclusa l'assenza di indizi francesi) resta
    l'italiano, che è la lingua storica delle schede Madiwor già in uso.
    """
    text_up = (full_text or "").upper()
    it_score = sum(1 for marker in IT_LANG_MARKERS if marker in text_up)
    fr_score = sum(1 for marker in FR_LANG_MARKERS if marker in text_up)
    return "fr" if fr_score > it_score else "it"


def parse_scheda(path, ui_lang="it"):
    pdf_path = Path(path)
    if not pdf_path.is_file():
        raise InvalidPDFError(i18n_err(ui_lang, "invalid_pdf_missing_file"))

    try:
        pdf = pdfplumber.open(pdf_path)
    except Exception as exc:
        raise InvalidPDFError(i18n_err(ui_lang, "invalid_pdf_default")) from exc

    try:
        if not pdf.pages:
            raise InvalidPDFError(i18n_err(ui_lang, "invalid_pdf_no_pages"))

        page = pdf.pages[0]
        full_text = page.extract_text() or ""

        # Header area (Cliente / ID Prodotto + Descrizione) is two-column: split by x position.
        header = page.crop((0, 65, page.width, 115))
        left = header.crop((0, 65, 290, 115)).extract_text() or ""
        right = header.crop((290, 65, page.width, 115)).extract_text() or ""

        # Finiture live in a two-column block (CON STAMPA | PROCESSI DI FINITURA,
        # o l'equivalente francese IMPRIMÉES | PROCESSUS DE FINITION). Locate it
        # via the "Colori:"/"couleurs:" anchor word (case varies: "Nombre de
        # couleurs:" prints the word lowercase mid-sentence on real French
        # schede) and crop only the right column.
        colori_word = next(
            (w for w in page.extract_words() if COLORI_ANCHOR_RE.match(w["text"])), None
        )
        finiture = []
        if colori_word:
            top = colori_word["top"] - 3
            bottom = top + 90  # generous band covering the finishing list
            fin_col = page.crop((200, top, 440, bottom)).extract_text() or ""
            finiture = []
            for line in fin_col.split("\n"):
                line = line.strip()
                if not line:
                    continue
                # Madiwor stampa nella stessa fascia grafica anche il numero
                # dell'orientamento bobina (es. "2 - Wound Out - Right", o sulle
                # schede francesi "5 - Enroulé vers l'intérieur - Gauche"). A
                # seconda della lunghezza del testo può restare nel crop il solo
                # numero, oppure — se l'etichetta è più lunga, come in francese —
                # un frammento tipo "5 - Enro" tagliato a metà parola. Non è mai
                # una lavorazione reale: le finiture Madiwor non iniziano mai con
                # un numero seguito da spazio/trattino, quindi il filtro è sicuro.
                if re.match(r"^\d+(\s|-|$)", line):
                    continue
                finiture.append(line)
    except (InvalidPDFError, PDFNotRecognizedError):
        raise
    except Exception as exc:
        raise InvalidPDFError(i18n_err(ui_lang, "invalid_pdf_default")) from exc
    finally:
        pdf.close()

    data = {}
    data["id_prodotto"] = find_any(right, FIELD_PATTERNS["id_prodotto"])
    data["descrizione"] = strip_any_prefix(
        right.replace("\n", " "), DESCRIZIONE_PREFIXES
    ).strip() or None
    data["cliente"] = strip_any_prefix(left.replace("\n", " "), CLIENTE_PREFIXES).strip() or None

    data["materiale"] = find_any(full_text, FIELD_PATTERNS["materiale"])
    data["id_materiale"] = find_any(full_text, FIELD_PATTERNS["id_materiale"])
    data["larghezza_A"] = find(full_text, r"A:\s*(\d+)\s*mm")
    data["altezza_B"] = find(full_text, r"B:\s*(\d+)\s*mm")
    data["gap_C"] = find(full_text, r"C:\s*(\d+)\s*mm")
    data["colori"] = find_any(full_text, FIELD_PATTERNS["colori"])
    data["etichette_rotolo"] = find_any(full_text, FIELD_PATTERNS["etichette_rotolo"])
    data["lunghezza_rotolo"] = find_any(full_text, FIELD_PATTERNS["lunghezza_rotolo"])
    data["finiture"] = finiture
    data["lang"] = detect_lang(full_text)

    missing = [field for field in REQUIRED_FIELDS if not data.get(field)]
    if missing:
        raise PDFNotRecognizedError(
            i18n_err(ui_lang, "pdf_not_recognized", missing=", ".join(missing)),
            missing_fields=missing,
        )

    return data


if __name__ == "__main__":
    for f in ["tests/fixtures/103978_Spec.pdf", "tests/fixtures/110622_Spec.pdf"]:
        print("=" * 60)
        print(f)
        for k, v in parse_scheda(f).items():
            print(f"  {k:20s}: {v}")
