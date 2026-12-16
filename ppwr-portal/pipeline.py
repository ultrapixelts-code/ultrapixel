import csv
import os
import re
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import avery_data
import i18n
from errors import MaterialDataError, MaterialNotFoundError
from parse_scheda import parse_scheda
from generate_template import build_pdf

MATERIALI_CSV = Path(__file__).with_name("materiali_stub.csv")
VERNICE_RATE_GMQ = 2.8  # g/mq, CONFERMATO su 2 datasheet indipendenti

# Stampa a caldo: la massa di foil trasferita dipende dalla copertura grafica e dal
# fornitore del foil. Nessun valore stimato o inventato viene stampato nella scheda:
# finche' non esiste un dato validato la riga resta "n.d." (regola: non inventare).
# Le finiture vengono lette a testo libero dalla Scheda Tecnica Madiwor: possono
# restare in italiano anche su una scheda altrimenti francese (e viceversa), quindi
# le parole chiave di riconoscimento coprono entrambe le lingue.
HOT_FOIL_FINISHES = [
    "stampa a caldo", "hotfoil", "foil",
    "dorure a chaud", "dorure à chaud", "estampage a chaud", "estampage à chaud",
]

# Finiture per cui non calcoliamo un peso, ma richiamiamo l'attestazione del fornitore
# (fonte: Tecnofoil, dichiarazione PPWR 19/06/2026 - lo strato trasferito ha spessore
# micrometrico e non altera la classificazione merceologica dell'imballaggio finale)
ATTESTATION_FINISHES = ["braille"]
VARNISH_KEYWORDS = ["vernice", "vernis"]
# Stima tipica adesivo acrilico permanente per etichette (15-25 g/m2), usata solo se il
# fornitore non pubblica la grammatura; sempre dichiarata come stima nella scheda.
ADESIVO_STIMA_GMQ = 20.0
# Stima foil (richiesta di Gabriele 16/12/2026): copertura ipotizzata 20% dell'area etichetta,
# strati trasferiti (distacco, lacca, metallo, adesivo) ~2 g/m2; supporto PET escluso perche' si stacca.
FOIL_COPERTURA = 0.20
FOIL_TRASFERITO_GMQ = 2.0
MISSING_PREFIXES = ("n.d.", "nd", "n/a")
REQUIRED_MATERIAL_COLUMNS = {
    "id_materiale",
    "materiale_nome",
    "tipo_normalizzato",
    "grammatura_frontale_gmq",
    "pct_riciclato_frontale",
    "grammatura_adesivo_gmq",
    "pct_riciclato_adesivo",
    "adesivo_tipo",
    "is_example",
    "fonte",
}

FEDRIGONI_COMPLIANCE_SOURCE = (
    "Fedrigoni Self-Adhesives - General Product Compliance Datasheet (07/2026)"
)
FEDRIGONI_RECYCLABILITY_SOURCE = (
    "Fedrigoni Self-Adhesives - Recyclability & Material Identification (23/12/2025)"
)


def fedrigoni_compliance(mat, lang="it"):
    """Dichiarazioni generali applicabili ai prodotti Fedrigoni Self-Adhesives UE.

    Non sostituiscono una certificazione di riciclabilita del packaging finito.
    Per le gamme greaseproof la dichiarazione generale segnala una possibile
    eccezione PFAS, quindi il dato resta da verificare sul prodotto specifico.

    ``lang`` seleziona la lingua del testo restituito (quella della Scheda
    Tecnica PPWR generata); non modifica la logica di determinazione, basata
    sui dati del materiale (fonte, tipo, nome), che restano in italiano nella
    Tabella Materiali.
    """
    source = str(mat.get("fonte") or "")
    L = i18n.DOC[i18n.normalize_lang(lang)]
    if not source.lower().startswith("fedrigoni"):
        return None

    material_type = str(mat.get("tipo_normalizzato") or "").upper()
    identification_map = {
        "PAP": L["fedrigoni_identification_pap"],
        "PP": "PP 5",
        "PE": "LDPE 4",
        "PET": "PET 1",
        "PVC": "PVC 3",
    }
    identification = L["fedrigoni_identification_unknown"]
    for prefix, label in identification_map.items():
        if material_type.startswith(prefix):
            identification = label
            break

    name = str(mat.get("materiale_nome") or "").lower()
    if "greaseproof" in name:
        pfas = L["fedrigoni_pfas_greaseproof"]
        pfas_missing = True
    else:
        pfas = L["fedrigoni_pfas_ok"]
        pfas_missing = False

    return {
        "identificazione": identification,
        "riciclabilita": L["fedrigoni_riciclabilita"],
        "liner": L["fedrigoni_liner"],
        "pfas": pfas,
        "metalli_pesanti": L["fedrigoni_metalli"],
        "pops": L["fedrigoni_pops"],
        "fonti": f"{FEDRIGONI_COMPLIANCE_SOURCE}; {FEDRIGONI_RECYCLABILITY_SOURCE}",
        "_pfas_missing": pfas_missing,
    }


def avery_compliance(mat, lang="it"):
    """Dichiarazioni dalla lettera Avery Dennison (art. 16) per i materiali Fasson."""
    source = str(mat.get("fonte") or "").lower()
    if "fasson" not in source and "avery" not in source:
        return None
    L = i18n.DOC[i18n.normalize_lang(lang)]
    codes = set(re.findall(r"[A-Z]{2}\d{3}", str(mat.get("id_materiale") or "").upper()))
    codes |= set(re.findall(r"PDS ([A-Z]{2}\d{3})", str(mat.get("fonte") or "")))
    in_annex = bool(codes & avery_data.PFAS_ANNEX_CODES)
    return {
        "identificazione": L["avery_identificazione"],
        "riciclabilita": L["avery_riciclabilita"],
        "liner": L["avery_liner"],
        "pfas": L["avery_pfas_annex"] if in_annex else L["avery_pfas_ok"],
        "metalli_pesanti": L["avery_metalli"],
        "pops": L["avery_pops"],
        "fonti": avery_data.SOURCE,
        "_pfas_missing": in_annex,
    }


def missing_compliance(lang="it"):
    """Blocco 'dichiarazioni fornitore' quando non c'e' una dichiarazione acquisita.

    Meglio una riga esplicita 'n.d.' che il silenzio: il cliente non deve poter
    leggere l'assenza del blocco come conformita' implicita (art. 5 PPWR).
    """
    L = i18n.DOC[i18n.normalize_lang(lang)]
    nd = L["conf_not_acquired"]
    return {
        "identificazione": nd,
        "riciclabilita": L["fedrigoni_riciclabilita"],
        "liner": nd,
        "pfas": nd,
        "metalli_pesanti": nd,
        "pops": nd,
        "fonti": "—",
        "_pfas_missing": True,
    }


@dataclass(frozen=True)
class PercentageValue:
    value: float
    qualifier: str = ""


def is_missing(value):
    raw = str(value or "").strip().lower()
    return not raw or raw in {"-", "—"} or raw.startswith(MISSING_PREFIXES)


def load_materiali(path, ui_lang="it"):
    lookup = {}
    try:
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            missing_columns = REQUIRED_MATERIAL_COLUMNS - set(reader.fieldnames or [])
            if missing_columns:
                raise MaterialDataError(
                    i18n.err(ui_lang, "material_columns_missing"),
                    missing_columns=sorted(missing_columns),
                )

            for line_number, row in enumerate(reader, start=2):
                material_id = (row.get("id_materiale") or "").strip()
                if not material_id:
                    raise MaterialDataError(
                        i18n.err(ui_lang, "material_row_missing_id", line_number=line_number),
                        line_number=line_number,
                    )
                if material_id in lookup:
                    raise MaterialDataError(
                        i18n.err(ui_lang, "material_duplicate_id", material_id=material_id),
                        material_id=material_id,
                        line_number=line_number,
                    )
                lookup[material_id] = row
    except MaterialDataError:
        raise
    except (OSError, UnicodeError, csv.Error) as exc:
        raise MaterialDataError(i18n.err(ui_lang, "material_table_unreadable")) from exc
    return lookup


def parse_number(value, field_name, *, allow_missing=False, ui_lang="it"):
    if is_missing(value):
        if allow_missing:
            return None
        raise MaterialDataError(
            i18n.err(ui_lang, "material_field_missing", field_name=field_name),
            field=field_name,
        )
    try:
        number = float(str(value).strip().replace(",", "."))
    except ValueError as exc:
        raise MaterialDataError(
            i18n.err(ui_lang, "material_field_invalid_number", field_name=field_name),
            field=field_name,
            value=str(value),
        ) from exc
    if number < 0:
        raise MaterialDataError(
            i18n.err(ui_lang, "material_field_negative", field_name=field_name),
            field=field_name,
            value=str(value),
        )
    return number


def parse_pct(value, field_name="percentuale", ui_lang="it"):
    """Restituisce None per n.d.; conserva eventuali qualificatori >, >=, <, <=."""
    if is_missing(value):
        return None

    raw = str(value).strip()
    match = re.search(r"\d+(?:[.,]\d+)?", raw)
    if not match:
        raise MaterialDataError(
            i18n.err(ui_lang, "material_field_invalid_pct", field_name=field_name),
            field=field_name,
            value=raw,
        )

    number = float(match.group().replace(",", "."))
    if not 0 <= number <= 100:
        raise MaterialDataError(
            i18n.err(ui_lang, "material_field_pct_out_of_range", field_name=field_name),
            field=field_name,
            value=raw,
        )

    compact = raw.replace(" ", "")
    if compact.startswith((">=", "≥")):
        qualifier = ">="
    elif compact.startswith(">"):
        qualifier = ">"
    elif compact.startswith(("<=", "≤")):
        qualifier = "<="
    elif compact.startswith("<"):
        qualifier = "<"
    else:
        qualifier = ""
    return PercentageValue(number, qualifier)


def parse_example_flag(value, material_id, ui_lang="it"):
    normalized = str(value or "").strip().lower()
    if normalized not in {"true", "false"}:
        raise MaterialDataError(
            i18n.err(ui_lang, "material_is_example_invalid", material_id=material_id),
            material_id=material_id,
            value=str(value),
        )
    return normalized == "true"


def format_optional_number(value, field_name, ui_lang="it"):
    number = parse_number(value, field_name, allow_missing=True, ui_lang=ui_lang)
    if number is None:
        return "n.d."
    return f"{number:g}"


def clean_provisional_label(value):
    """Rimuove dal testo mostrato il vecchio marcatore '(esempio)'."""
    return re.sub(r"\s*\(esempio\)\s*", " ", str(value or "")).strip()


def percentage_label(
    pct_front, pct_ades, peso_frontale, peso_adesivo, *,
    ades_missing, is_example, lang="it", ui_lang="it",
):
    L = i18n.DOC[i18n.normalize_lang(lang)]

    if pct_front is None:
        return L["pct_frontale_missing"], True

    if ades_missing:
        qualifier = pct_front.qualifier
        symbol = "≥" if qualifier == ">=" else qualifier
        label = f"{symbol}{pct_front.value:.1f}%"
        suffix = "" if is_example else L["pct_adesivo_excluded_suffix"]
        return label + suffix, not is_example

    if pct_ades is None:
        return L["pct_adesivo_missing"], True

    total_weight = peso_frontale + peso_adesivo
    if total_weight <= 0:
        raise MaterialDataError(i18n.err(ui_lang, "material_zero_weight"))

    weighted = (
        peso_frontale * pct_front.value + peso_adesivo * pct_ades.value
    ) / total_weight
    qualifiers = {pct_front.qualifier, pct_ades.qualifier} - {""}
    if qualifiers.issubset({">", ">="}):
        symbol = ">" if ">" in qualifiers else ("≥" if qualifiers else "")
    elif qualifiers.issubset({"<", "<="}):
        symbol = "<" if "<" in qualifiers else ("≤" if qualifiers else "")
    else:
        return L["pct_incompatible"], True

    note = L["pct_note_supplier_limit"] if symbol else L["pct_note_calc"]
    return f"{symbol}{weighted:.1f}%{note}", False


def run(scheda_path, output_path, materiali_path=None, ui_lang="it"):
    scheda = parse_scheda(scheda_path, ui_lang=ui_lang)
    doc_lang = scheda.get("lang", "it")
    L = i18n.DOC[doc_lang]

    materiali = load_materiali(materiali_path or MATERIALI_CSV, ui_lang=ui_lang)
    mat = materiali.get(scheda["id_materiale"])
    if mat is None:
        raise MaterialNotFoundError(scheda["id_materiale"], ui_lang=ui_lang)

    larghezza_mm = parse_number(scheda["larghezza_A"], "larghezza_A", ui_lang=ui_lang)
    altezza_mm = parse_number(scheda["altezza_B"], "altezza_B", ui_lang=ui_lang)
    area_mq = (larghezza_mm * altezza_mm) / 1_000_000

    pesi = []
    used_estimate = False
    is_example = parse_example_flag(mat["is_example"], scheda["id_materiale"], ui_lang=ui_lang)
    gram_front = parse_number(mat["grammatura_frontale_gmq"], "grammatura_frontale_gmq", ui_lang=ui_lang)
    gram_ades = parse_number(
        mat["grammatura_adesivo_gmq"], "grammatura_adesivo_gmq", allow_missing=True, ui_lang=ui_lang
    )
    ades_missing = gram_ades is None
    pct_front = parse_pct(mat["pct_riciclato_frontale"], "pct_riciclato_frontale", ui_lang=ui_lang)
    pct_ades = parse_pct(mat["pct_riciclato_adesivo"], "pct_riciclato_adesivo", ui_lang=ui_lang)

    validated = not is_example
    peso_frontale = area_mq * gram_front if validated else 0.0
    peso_adesivo = area_mq * gram_ades if (validated and gram_ades is not None) else 0.0
    if not validated:
        # Riga della Tabella Materiali con valori di esempio/non validati: nessun
        # numero di esempio finisce in un documento destinato al cliente.
        pesi.append((L["comp_materiale_frontale"], "n.d.", L["metodo_unvalidated"]))
        pesi.append((L["comp_adesivo"], "n.d.", L["metodo_unvalidated"]))
        pct_riciclato, pct_is_missing = L["pct_unvalidated"], True
        materiale_tipo = adesivo = "n.d."
    else:
        pesi.append((L["comp_materiale_frontale"], f"{peso_frontale:.4f}", L["metodo_materiale_frontale"]))
        if ades_missing:
            # Stima dichiarata (richiesta esplicita di Gabriele, 16/12/2026): valore
            # tipico di settore, mai presentato come dato del fornitore.
            peso_ades_stima = area_mq * ADESIVO_STIMA_GMQ
            used_estimate = True
            pesi.append((L["comp_adesivo"], f"{peso_ades_stima:.4f}",
                         L["metodo_adesivo_stimato"].format(rate=ADESIVO_STIMA_GMQ)))
        else:
            pesi.append((
                L["comp_adesivo"],
                f"{peso_adesivo:.4f}",
                L["metodo_adesivo"] + L["metodo_adesivo_liner_note"],
            ))
        pct_riciclato, pct_is_missing = percentage_label(
            pct_front,
            pct_ades,
            peso_frontale,
            peso_adesivo,
            ades_missing=ades_missing,
            is_example=False,
            lang=doc_lang,
            ui_lang=ui_lang,
        )
        materiale_tipo = clean_provisional_label(mat["tipo_normalizzato"]) or "n.d."
        adesivo = clean_provisional_label(mat["adesivo_tipo"]) or "n.d."
    tipo_is_missing = is_missing(materiale_tipo)
    adesivo_is_missing = is_missing(adesivo)
    conformita = (fedrigoni_compliance(mat, lang=doc_lang) or avery_compliance(mat, lang=doc_lang)
                  or missing_compliance(doc_lang))

    hot_foil_notes = []
    attestation_notes = []
    other_finiture_nd = []
    has_vernice = False

    for fin in scheda["finiture"]:
        fin_low = fin.lower()
        if any(k in fin_low for k in VARNISH_KEYWORDS):
            has_vernice = True
        elif any(k in fin_low for k in HOT_FOIL_FINISHES):
            hot_foil_notes.append(fin)
        elif any(k in fin_low for k in ATTESTATION_FINISHES):
            attestation_notes.append(fin)
        elif fin.strip():
            other_finiture_nd.append(fin)

    if has_vernice:
        peso_vernice = area_mq * VERNICE_RATE_GMQ
        pesi.append((
            L["comp_vernice"],
            f"{peso_vernice:.4f}",
            L["metodo_vernice"].format(rate=VERNICE_RATE_GMQ),
        ))

    for fin in hot_foil_notes:
        peso_foil = area_mq * FOIL_COPERTURA * FOIL_TRASFERITO_GMQ
        used_estimate = True
        pesi.append((fin, f"{peso_foil:.4f}", L["metodo_foil_stimato"].format(
            cop=int(FOIL_COPERTURA * 100), rate=FOIL_TRASFERITO_GMQ)))

    for fin in attestation_notes:
        pesi.append((fin, L["value_attestation"], L["metodo_attestation"]))

    for fin in other_finiture_nd:
        pesi.append((fin, "n.d.", L["metodo_other_nd"]))

    numeric_weights = []
    for _, v, _ in pesi:
        try:
            numeric_weights.append(float(v))
        except ValueError:
            pass
    peso_totale = sum(numeric_weights)
    has_missing = any(v == "n.d." for _, v, _ in pesi)
    total_notes = []
    if has_missing:
        total_notes.append(L["total_note_partial"])
    if used_estimate:
        total_notes.append(L["total_note_estimate"])
    total_suffix = f" ({'; '.join(total_notes)})" if total_notes else ""
    peso_totale_str = f"{peso_totale:.4f} g{total_suffix}" if validated else "n.d."

    data = {
        "descrizione": scheda["descrizione"],
        "id_prodotto": scheda["id_prodotto"],
        "cliente": scheda["cliente"],
        "data": datetime.now().strftime("%d/%m/%Y"),
        "estimate_id": "-",
        "larghezza": f"{larghezza_mm:.0f}",
        "altezza": f"{altezza_mm:.0f}",
        "gap": format_optional_number(scheda.get("gap_C"), "gap_C", ui_lang=ui_lang),
        "etichette_rotolo": scheda.get("etichette_rotolo") or "n.d.",
        "materiale_nome": scheda["materiale"],
        "materiale_tipo": materiale_tipo,
        "pct_riciclato": pct_riciclato,
        "adesivo": adesivo,
        "finiture": scheda["finiture"] if scheda["finiture"] else ["—"],
        "pesi": pesi,
        "peso_totale": peso_totale_str,
        "conformita": conformita,
        "lang": doc_lang,
        "_ph_tipo": tipo_is_missing,
        "_ph_pct": pct_is_missing,
        "_ph_adesivo": adesivo_is_missing,
        "_has_example": False,
        "_unvalidated": not validated,
        "_has_missing": has_missing or pct_is_missing or tipo_is_missing or adesivo_is_missing
                        or bool(conformita and conformita["_pfas_missing"]) or not validated,
        "_has_placeholder": has_missing or pct_is_missing or tipo_is_missing or adesivo_is_missing,
    }

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            prefix=f".{output.stem}-",
            suffix=".pdf",
            dir=output.parent,
            delete=False,
        ) as temp_file:
            temp_path = Path(temp_file.name)
        build_pdf(str(temp_path), data)
        os.replace(temp_path, output)
        os.chmod(output, 0o644)
    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink()
    return data


if __name__ == "__main__":
    jobs = [
        ("tests/fixtures/103978_Spec.pdf", "output/pdf/PPWR_103978.pdf"),
        ("tests/fixtures/110622_Spec.pdf", "output/pdf/PPWR_110622.pdf"),
    ]
    for src, out in jobs:
        d = run(src, out)
        print(f"{src} -> {out}")
        print(f"  peso totale: {d['peso_totale']}")
        print(f"  % riciclato: {d['pct_riciclato']}")
