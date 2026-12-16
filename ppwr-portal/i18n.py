"""Testi bilingue (IT/FR) del portale.

Due lingue indipendenti convivono nell'app:

- "lingua interfaccia" (``ui_lang``): scelta dall'utente nel browser (selettore
  IT/FR), governa la pagina web, i messaggi JS e i testi di errore.
- "lingua scheda" (``doc_lang``): rilevata automaticamente dal contenuto della
  Scheda Tecnica Madiwor caricata (`parse_scheda.detect_lang`), governa la
  lingua della Scheda Tecnica PPWR generata in PDF.

Le due lingue non coincidono necessariamente: un operatore con interfaccia in
italiano può caricare una scheda in francese e ricevere un PDF in francese.
"""

SUPPORTED_LANGS = ("it", "fr")
DEFAULT_LANG = "it"


def normalize_lang(value):
    value = (value or "").strip().lower()[:2]
    return value if value in SUPPORTED_LANGS else DEFAULT_LANG


# ---------------------------------------------------------------------------
# Interfaccia web: pagina di upload, testi generati via JS, etichette usate
# nel blocco di errore mostrato all'utente.
# ---------------------------------------------------------------------------
UI = {
    "it": {
        "html_lang": "it",
        "meta_description": "Generatore self-service di Schede Tecniche PPWR UltraPixel.",
        "page_title": "Portale PPWR · UltraPixel",
        "brand_aria": "UltraPixel, torna all'inizio",
        "product_name": "Portale PPWR",
        "eyebrow": "Scheda tecnica automatica",
        "heading": "Genera la Scheda Tecnica PPWR",
        "lead": "Carica il PDF “Scheda Tecnica” prodotto da Madiwor. Il sistema leggerà lo "
                "SKU, cercherà il materiale e preparerà il PDF PPWR nella lingua della scheda caricata.",
        "error_title": "Documento non generato",
        "detected_material_label": "ID Materiale rilevato",
        "missing_fields_label": "Campi mancanti",
        "error_code_label": "Codice",
        "drop_title": "Trascina qui la Scheda Tecnica",
        "drop_subtitle": "oppure seleziona un file dal computer",
        "drop_hint": "PDF fino a 10 MB",
        "submit_label": "Genera PDF PPWR",
        "submit_loading": "Elaborazione in corso…",
        "step1": "Lettura",
        "step1_rest": "dei dati Madiwor",
        "step2": "Verifica",
        "step2_rest": "del materiale censito",
        "step3": "Download",
        "step3_rest": "della scheda PPWR",
        "process_notes_aria": "Come funziona",
        "privacy_note": "Il file viene usato soltanto per questa elaborazione e non viene archiviato "
                         "dall’applicazione.",
        "footer_brand": "UltraPixel SRL",
        "lang_switch_label": "Lingua interfaccia",
        "lang_name_it": "Italiano",
        "lang_name_fr": "Français",
        "js_status_success_title": "Scheda pronta",
        "js_status_success_message": "Il PDF PPWR è stato generato e scaricato.",
        "js_status_connection_title": "Connessione interrotta",
        "js_status_connection_message": "Non è stato possibile completare la richiesta. Riprova.",
        "js_default_download_name": "Scheda_Tecnica_PPWR.pdf",
    },
    "fr": {
        "html_lang": "fr",
        "meta_description": "Générateur en libre-service de Fiches Techniques PPWR UltraPixel.",
        "page_title": "Portail PPWR · UltraPixel",
        "brand_aria": "UltraPixel, retour à l'accueil",
        "product_name": "Portail PPWR",
        "eyebrow": "Fiche technique automatique",
        "heading": "Générez la Fiche Technique PPWR",
        "lead": "Téléversez le PDF « Fiche Technique » produit par Madiwor. Le système lira "
                "le SKU, recherchera le matériau et préparera le PDF PPWR dans la langue de la fiche "
                "téléversée.",
        "error_title": "Document non généré",
        "detected_material_label": "ID Matériau détecté",
        "missing_fields_label": "Champs manquants",
        "error_code_label": "Code",
        "drop_title": "Déposez ici la Fiche Technique",
        "drop_subtitle": "ou sélectionnez un fichier sur l'ordinateur",
        "drop_hint": "PDF jusqu'à 10 Mo",
        "submit_label": "Générer le PDF PPWR",
        "submit_loading": "Traitement en cours…",
        "step1": "Lecture",
        "step1_rest": "des données Madiwor",
        "step2": "Vérification",
        "step2_rest": "du matériau répertorié",
        "step3": "Téléchargement",
        "step3_rest": "de la fiche PPWR",
        "process_notes_aria": "Comment ça marche",
        "privacy_note": "Le fichier n'est utilisé que pour ce traitement et n'est pas archivé par "
                         "l'application.",
        "footer_brand": "UltraPixel SRL",
        "lang_switch_label": "Langue de l'interface",
        "lang_name_it": "Italiano",
        "lang_name_fr": "Français",
        "js_status_success_title": "Fiche prête",
        "js_status_success_message": "Le PDF PPWR a été généré et téléchargé.",
        "js_status_connection_title": "Connexion interrompue",
        "js_status_connection_message": "Impossible de terminer la requête. Réessayez.",
        "js_default_download_name": "Fiche_Technique_PPWR.pdf",
    },
}


def ui_text(lang, key):
    lang = normalize_lang(lang)
    return UI[lang].get(key, UI[DEFAULT_LANG].get(key, key))


# ---------------------------------------------------------------------------
# Messaggi di errore mostrati all'utente (governati dalla lingua interfaccia).
# ---------------------------------------------------------------------------
ERR = {
    "invalid_pdf_default": {
        "it": "Il file caricato non è un PDF valido o leggibile.",
        "fr": "Le fichier envoyé n'est pas un PDF valide ou lisible.",
    },
    "invalid_pdf_missing_file": {
        "it": "Il PDF indicato non esiste o non è accessibile.",
        "fr": "Le PDF indiqué n'existe pas ou n'est pas accessible.",
    },
    "invalid_pdf_no_pages": {
        "it": "Il PDF non contiene pagine leggibili.",
        "fr": "Le PDF ne contient aucune page lisible.",
    },
    "pdf_not_recognized": {
        "it": "Il PDF non sembra una Scheda Tecnica Madiwor riconosciuta: campi obbligatori "
              "mancanti: {missing}.",
        "fr": "Le PDF ne semble pas être une Fiche Technique Madiwor reconnue : champs "
              "obligatoires manquants : {missing}.",
    },
    "material_not_found": {
        "it": "Il materiale con ID '{material_id}' non è presente nella Tabella Materiali.",
        "fr": "Le matériau avec l'ID « {material_id} » n'est pas présent dans le "
              "Tableau des Matériaux.",
    },
    "material_columns_missing": {
        "it": "La Tabella Materiali non contiene tutte le colonne richieste.",
        "fr": "Le Tableau des Matériaux ne contient pas toutes les colonnes requises.",
    },
    "material_row_missing_id": {
        "it": "La riga {line_number} della Tabella Materiali non contiene un ID Materiale.",
        "fr": "La ligne {line_number} du Tableau des Matériaux ne contient pas d'ID Matériau.",
    },
    "material_duplicate_id": {
        "it": "L'ID Materiale '{material_id}' è duplicato nella Tabella Materiali.",
        "fr": "L'ID Matériau « {material_id} » est dupliqué dans le Tableau des "
              "Matériaux.",
    },
    "material_table_unreadable": {
        "it": "La Tabella Materiali non è leggibile o non è un CSV valido.",
        "fr": "Le Tableau des Matériaux n'est pas lisible ou n'est pas un CSV valide.",
    },
    "material_field_missing": {
        "it": "Il campo '{field_name}' è mancante nella Tabella Materiali.",
        "fr": "Le champ « {field_name} » est manquant dans le Tableau des Matériaux.",
    },
    "material_field_invalid_number": {
        "it": "Il campo '{field_name}' non contiene un numero valido.",
        "fr": "Le champ « {field_name} » ne contient pas un nombre valide.",
    },
    "material_field_negative": {
        "it": "Il campo '{field_name}' non può essere negativo.",
        "fr": "Le champ « {field_name} » ne peut pas être négatif.",
    },
    "material_field_invalid_pct": {
        "it": "Il campo '{field_name}' non contiene una percentuale valida.",
        "fr": "Le champ « {field_name} » ne contient pas un pourcentage valide.",
    },
    "material_field_pct_out_of_range": {
        "it": "Il campo '{field_name}' deve essere compreso tra 0 e 100.",
        "fr": "Le champ « {field_name} » doit être compris entre 0 et 100.",
    },
    "material_is_example_invalid": {
        "it": "Il campo 'is_example' del materiale '{material_id}' deve essere true oppure false.",
        "fr": "Le champ « is_example » du matériau « {material_id} » doit "
              "être true ou false.",
    },
    "material_zero_weight": {
        "it": "Non è possibile calcolare la percentuale riciclata: peso materiale nullo.",
        "fr": "Impossible de calculer le pourcentage recyclé : poids du matériau nul.",
    },
    "missing_file": {
        "it": "Seleziona una Scheda Tecnica Madiwor in formato PDF.",
        "fr": "Sélectionnez une Fiche Technique Madiwor au format PDF.",
    },
    "invalid_extension": {
        "it": "Il file deve avere estensione .pdf.",
        "fr": "Le fichier doit avoir l'extension .pdf.",
    },
    "file_too_large": {
        "it": "Il PDF supera il limite massimo di {max_mb:g} MB.",
        "fr": "Le PDF dépasse la taille maximale de {max_mb:g} Mo.",
    },
    "internal_error": {
        "it": "Si è verificato un errore interno. Il PDF non è stato generato.",
        "fr": "Une erreur interne s'est produite. Le PDF n'a pas été généré.",
    },
}


def err(lang, key, **kwargs):
    lang = normalize_lang(lang)
    templates = ERR.get(key, {})
    template = templates.get(lang) or templates.get(DEFAULT_LANG) or key
    return template.format(**kwargs) if kwargs else template


# ---------------------------------------------------------------------------
# Contenuto della Scheda Tecnica PPWR generata (governato dalla lingua della
# scheda caricata, rilevata automaticamente da parse_scheda.detect_lang).
# "n.d." resta invariato nelle due lingue: abbreviazione comune e leggibile
# anche in un documento francese, evita di introdurre ambiguità nel confronto
# con i dati sorgente della Tabella Materiali (che restano in italiano).
# ---------------------------------------------------------------------------
DOC = {
    "it": {
        "download_prefix": "Scheda_Tecnica_PPWR",
        "title": "SCHEDA TECNICA PPWR",
        "meta_id_prodotto": "ID Prodotto",
        "meta_cliente": "Cliente",
        "meta_data": "Data generazione",
        "meta_estimate": "Estimate ID",
        "section_dimensioni": "DIMENSIONI ED ETICHETTA",
        "label_larghezza": "Larghezza (mm)",
        "label_altezza": "Altezza (mm)",
        "label_gap": "Gap (mm)",
        "label_etichette_rotolo": "Etichette/rotolo",
        "section_materiale": "MATERIALE (PPWR)",
        "label_materiale": "Materiale",
        "label_tipo": "Tipo (normalizzato)",
        "label_pct_riciclato": "% Riciclato",
        "label_adesivo": "Adesivo",
        "section_conformita": "DICHIARAZIONI FORNITORE E IDENTIFICAZIONE",
        "conf_identificazione": "Identificazione",
        "conf_pfas": "PFAS",
        "conf_metalli": "Metalli pesanti",
        "conf_pops": "POPs",
        "conf_riciclabilita": "Riciclabilità",
        "conf_liner": "Release liner",
        "conf_fonti": "Fonti:",
        "section_finiture": "PROCESSI DI FINITURA",
        "section_pesi": "PESI CALCOLATI (g/etichetta)",
        "col_componente": "Componente",
        "col_peso": "Peso (g)",
        "row_totale": "TOTALE",
        "note_missing": "<i>I valori “n.d.” o “parziale” indicano dati mancanti: non sono "
                         "stati sostituiti con zero. Le voci «STIMA UltraPixel» sono stime non fornite dal fornitore.</i>",
        "disclaimer_title": "Data di scadenza",
        "disclaimer_body": (
            "La durata di conservazione delle etichette è di un anno dalla data "
            "di spedizione. Conservare in luogo fresco e asciutto, evitando condizioni estreme di caldo, "
            "freddo e umidità. Condizioni di conservazione: 15-25 °C; 40-50% UR. Prima della "
            "lavorazione, le etichette devono essere condizionate nell'ambiente operativo per almeno 24 ore."
        ),
        "page_label": "Pagina",
        "legal_title": "Natura del documento e responsabilità (Reg. UE 2025/40)",
        "legal_body": (
            "Scheda informativa sul componente etichetta, redatta da UltraPixel sulla base dei dati e delle "
            "dichiarazioni dei fornitori indicati, per consentire al fabbricante dell'imballaggio finale di "
            "valutare la conformità (artt. 16 e 38). Non è la dichiarazione di conformità UE (art. 39), non è "
            "un certificato di terza parte e non attesta la riciclabilità dell'imballaggio finale (art. 6), che "
            "va valutata sull'intero imballaggio. Il fabbricante, di norma chi ordina l'imballaggio e ne "
            "decide il progetto, è l'unico responsabile della conformità. Il release liner è escluso dai pesi. "
            "I valori «n.d.» indicano dati non disponibili: non sono stati sostituiti con zero. Le voci «STIMA UltraPixel» sono stime e non dati del fornitore."
        ),
        "note_unvalidated": (
            "<i>Il materiale è presente nella Tabella Materiali ma con valori tecnici non ancora validati "
            "(grammature, tipo, % riciclato, adesivo): non sono riportati. Acquisire la scheda tecnica del "
            "fornitore prima di usare questa scheda.</i>"
        ),
        "metodo_unvalidated": "Valore non validato: scheda tecnica del fornitore da acquisire",
        "pct_unvalidated": "n.d. — dati del materiale non ancora validati",
        "metodo_hot_foil_nd": "Massa di foil trasferita non dichiarata dal fornitore: non stimata",
        "conf_not_acquired": "n.d. — dichiarazione del fornitore non ancora acquisita",
        "avery_pfas_ok": (
            "Non aggiunti intenzionalmente; secondo Avery Dennison non si prevede il superamento dei limiti "
            "dell'art. 5(5) (solo contatto con alimenti, dal 12/08/2026: 25 ppb singolo PFAS, 250 ppb somma, "
            "50 ppm totali). Le soglie valgono per l'imballaggio finito: la verifica spetta al fabbricante"
        ),
        "avery_pfas_annex": (
            "Da verificare: il codice compare negli elenchi PFAS della lettera Avery Dennison (23/09/2026); "
            "limiti dell'art. 5(5) non garantiti, non indicato per il contatto con alimenti"
        ),
        "avery_metalli": (
            "Nessun metallo pesante aggiunto intenzionalmente; nessun motivo di ritenere superato il limite "
            "di 100 mg/kg (somma Pb, Cd, Hg, Cr(VI), art. 5(4)) — Avery Dennison"
        ),
        "avery_pops": "Materie prime verificate rispetto a REACH e Reg. UE 2019/1021 (POP) — Avery Dennison",
        "avery_identificazione": "Frontale carta (PAP) con adesivo permanente",
        "avery_riciclabilita": (
            "Art. 6(1) dal 12/08/2026. Secondo Avery Dennison la valutazione sui criteri di progettazione per il "
            "riciclo (art. 6(2)) non è richiesta prima delle misure di esecuzione (non prima del 2030 circa); "
            "la riciclabilità va valutata dal fabbricante sull'intero imballaggio"
        ),
        "avery_liner": "Si rimuove all'applicazione dell'etichetta; escluso dai pesi",
        "avery_nessun_riciclato": "Nessun contenuto riciclato dichiarato: per Avery Dennison i materiali sono da considerare vergini",
        "comp_materiale_frontale": "Materiale frontale",
        "metodo_materiale_frontale": "Area × grammatura frontale",
        "comp_adesivo": "Adesivo",
        "metodo_foil_stimato": "STIMA UltraPixel: area × {cop}% di copertura ipotizzata × {rate:g} g/m² di strati trasferiti (supporto PET escluso, si stacca); massa non dichiarata dal fornitore",
        "metodo_adesivo_stimato": "STIMA UltraPixel: {rate:g} g/m² (valore tipico per adesivi acrilici permanenti, 15-25 g/m²); grammatura non dichiarata dal fornitore",
        "total_note_estimate": "include stime UltraPixel (adesivo, foil), non dati del fornitore",
        "metodo_adesivo_missing": "Grammatura non pubblicata dal fornitore (dato da richiedere)",
        "metodo_adesivo": "Area × grammatura adesivo",
        "metodo_adesivo_liner_note": " — liner escluso (non parte dell'imballaggio)",
        "comp_vernice": "Vernice",
        "metodo_vernice": "Area × {rate} g/mq (confermato)",
        "metodo_hot_foil": "Area × {rate} g/mq × copertura {coverage}",
        "value_attestation": "attestazione",
        "metodo_attestation": "Non pesato: spessore micrometrico, non altera classificazione (vedi "
                               "dichiarazione conformità fornitore)",
        "metodo_other_nd": "Tasso non ancora confermato — richiede dato dedicato",
        "total_note_partial": "parziale — mancano componenti",
        "pct_frontale_missing": "n.d. — percentuale riciclata del frontale non dichiarata",
        "pct_adesivo_excluded_suffix": " (dato parziale — adesivo escluso: grammatura n.d.)",
        "pct_adesivo_missing": "n.d. — percentuale riciclata dell'adesivo non dichiarata",
        "pct_incompatible": "n.d. — dichiarazioni percentuali con limiti incompatibili",
        "pct_note_supplier_limit": " (limite calcolato dalle dichiarazioni del fornitore)",
        "pct_note_calc": " (calcolo, vedi dettaglio componenti)",
        "fedrigoni_identification_unknown": "n.d. - materiale principale non riconosciuto",
        "fedrigoni_identification_pap": "C/PAP 81 (oppure PAP 22 solo se il contributo dell'adesivo e "
                                         "trascurabile)",
        "fedrigoni_pfas_greaseproof": (
            "Da verificare sul prodotto specifico: Fedrigoni segnala una limitata eccezione "
            "per alcune carte premium greaseproof"
        ),
        "fedrigoni_pfas_ok": (
            "Non intenzionalmente aggiunti; il fornitore dichiara conformità alle soglie PPWR. "
            "Art. 5(5), solo imballaggi a contatto con alimenti dal 12/08/2026: 25 ppb singolo PFAS, "
            "250 ppb somma, 50 ppm PFAS totali"
        ),
        "fedrigoni_riciclabilita": (
            "Non riciclabile come materiale autoadesivo a sé stante; la riciclabilità deve "
            "essere valutata sull'intero sistema di imballaggio (art. 6(1) PPWR dal 12/08/2026; "
            "criteri di progettazione per il riciclo, art. 6(2), dal 01/01/2030 o 24 mesi dopo "
            "l'atto delegato, Comunicazione C/2026/3084)"
        ),
        "fedrigoni_liner": (
            "Escluso dall'imballaggio; non riciclabile nei flussi standard carta/plastica "
            "secondo le attuali conoscenze del fornitore"
        ),
        "fedrigoni_metalli": "Cd, Cr(VI), Pb e Hg non intenzionalmente aggiunti oltre i limiti applicabili "
                         "(art. 5(4): somma ≤ 100 mg/kg)",
        "fedrigoni_pops": "Non intenzionalmente aggiunti (Allegato I Reg. UE 2019/1021)",
    },
    "fr": {
        "download_prefix": "Fiche_Technique_PPWR",
        "title": "FICHE TECHNIQUE PPWR",
        "meta_id_prodotto": "ID Produit",
        "meta_cliente": "Client",
        "meta_data": "Date de génération",
        "meta_estimate": "Estimate ID",
        "section_dimensioni": "DIMENSIONS ET ÉTIQUETTE",
        "label_larghezza": "Largeur (mm)",
        "label_altezza": "Hauteur (mm)",
        "label_gap": "Espacement (mm)",
        "label_etichette_rotolo": "Étiquettes/rouleau",
        "section_materiale": "MATÉRIAU (PPWR)",
        "label_materiale": "Matériau",
        "label_tipo": "Type (normalisé)",
        "label_pct_riciclato": "% Recyclé",
        "label_adesivo": "Adhésif",
        "section_conformita": "DÉCLARATIONS DU FOURNISSEUR ET IDENTIFICATION",
        "conf_identificazione": "Identification",
        "conf_pfas": "PFAS",
        "conf_metalli": "Métaux lourds",
        "conf_pops": "POP",
        "conf_riciclabilita": "Recyclabilité",
        "conf_liner": "Film de protection (liner)",
        "conf_fonti": "Sources :",
        "section_finiture": "PROCESSUS DE FINITION",
        "section_pesi": "POIDS CALCULÉS (g/étiquette)",
        "col_componente": "Composant",
        "col_peso": "Poids (g)",
        "row_totale": "TOTAL",
        "note_missing": "<i>Les valeurs « n.d. » ou « partiel » indiquent des "
                         "données manquantes : elles n'ont pas été remplacées par "
                         "zéro. Les lignes « ESTIMATION UltraPixel » sont des estimations non fournies par le fournisseur.</i>",
        "disclaimer_title": "Date de péremption",
        "disclaimer_body": (
            "La durée de conservation des étiquettes est d'un an à compter de la date "
            "d'expédition. Conserver dans un endroit frais et sec, en évitant les conditions "
            "extrêmes de chaleur, de froid et d'humidité. Conditions de conservation : 15-25 °C ; "
            "40-50 % HR. Avant transformation, les étiquettes doivent être conditionnées dans "
            "l'environnement de travail pendant au moins 24 heures."
        ),
        "page_label": "Page",
        "legal_title": "Nature du document et responsabilité (Règl. UE 2025/40)",
        "legal_body": (
            "Fiche d'information sur le composant étiquette, établie par UltraPixel à partir des données et des "
            "déclarations des fournisseurs indiqués, afin de permettre au fabricant de l'emballage final "
            "d'évaluer la conformité (art. 16 et 38). Elle n'est pas la déclaration de conformité UE (art. 39), "
            "n'est pas un certificat de tierce partie et n'atteste pas la recyclabilité de l'emballage final "
            "(art. 6), qui doit être évaluée sur l'ensemble de l'emballage. Le fabricant, en principe celui qui "
            "commande l'emballage et en décide la conception, est seul responsable de la conformité. Le film de "
            "protection (liner) est exclu des poids. Les valeurs « n.d. » indiquent des données non disponibles : "
            "elles n'ont pas été remplacées par zéro. Les lignes « ESTIMATION UltraPixel » sont des estimations et non des données du fournisseur."
        ),
        "note_unvalidated": (
            "<i>Le matériau figure dans le Tableau des Matériaux mais avec des valeurs techniques non encore "
            "validées (grammages, type, % recyclé, adhésif) : elles ne sont pas reportées. Obtenir la fiche "
            "technique du fournisseur avant d'utiliser cette fiche.</i>"
        ),
        "metodo_unvalidated": "Valeur non validée : fiche technique du fournisseur à obtenir",
        "pct_unvalidated": "n.d. — données du matériau non encore validées",
        "metodo_hot_foil_nd": "Masse de foil transférée non déclarée par le fournisseur : non estimée",
        "conf_not_acquired": "n.d. — déclaration du fournisseur non encore obtenue",
        "avery_pfas_ok": (
            "Non ajoutés intentionnellement ; selon Avery Dennison, les limites de l'art. 5(5) ne devraient pas "
            "être dépassées (uniquement contact alimentaire, à partir du 12/08/2026 : 25 ppb par PFAS, 250 ppb "
            "somme, 50 ppm totaux). Les seuils s'appliquent à l'emballage fini : la vérification incombe au fabricant"
        ),
        "avery_pfas_annex": (
            "À vérifier : le code figure dans les listes PFAS de la lettre Avery Dennison (23/09/2026) ; limites "
            "de l'art. 5(5) non garanties, non recommandé pour le contact alimentaire"
        ),
        "avery_metalli": (
            "Aucun métal lourd ajouté intentionnellement ; aucune raison de penser que la limite de 100 mg/kg "
            "(somme Pb, Cd, Hg, Cr(VI), art. 5(4)) est dépassée — Avery Dennison"
        ),
        "avery_pops": "Matières premières contrôlées au regard de REACH et du Règl. UE 2019/1021 (POP) — Avery Dennison",
        "avery_identificazione": "Frontal papier (PAP) avec adhésif permanent",
        "avery_riciclabilita": (
            "Art. 6(1) à partir du 12/08/2026. Selon Avery Dennison, l'évaluation des critères de conception pour "
            "le recyclage (art. 6(2)) n'est pas exigée avant les mesures d'exécution (pas avant 2030 environ) ; "
            "la recyclabilité doit être évaluée par le fabricant sur l'ensemble de l'emballage"
        ),
        "avery_liner": "Retiré à l'application de l'étiquette ; exclu des poids",
        "avery_nessun_riciclato": "Aucun contenu recyclé déclaré : pour Avery Dennison, les matériaux sont à considérer comme vierges",
        "comp_materiale_frontale": "Matériau frontal",
        "metodo_materiale_frontale": "Surface × grammage frontal",
        "comp_adesivo": "Adhésif",
        "metodo_foil_stimato": "ESTIMATION UltraPixel : surface × {cop} % de couverture supposée × {rate:g} g/m² de couches transférées (support PET exclu, retiré) ; masse non déclarée par le fournisseur",
        "metodo_adesivo_stimato": "ESTIMATION UltraPixel : {rate:g} g/m² (valeur typique pour adhésifs acryliques permanents, 15-25 g/m²) ; grammage non déclaré par le fournisseur",
        "total_note_estimate": "inclut des estimations UltraPixel (adhésif, foil), non des données du fournisseur",
        "metodo_adesivo_missing": "Grammage non publié par le fournisseur (donnée à demander)",
        "metodo_adesivo": "Surface × grammage adhésif",
        "metodo_adesivo_liner_note": " — film de protection exclu (ne fait pas partie de l'emballage)",
        "comp_vernice": "Vernis",
        "metodo_vernice": "Surface × {rate} g/m² (confirmé)",
        "metodo_hot_foil": "Surface × {rate} g/m² × couverture {coverage}",
        "value_attestation": "attestation",
        "metodo_attestation": "Non pesé : épaisseur micrométrique, ne modifie pas la "
                               "classification (voir déclaration de conformité du fournisseur)",
        "metodo_other_nd": "Taux non encore confirmé — nécessite une donnée dédiée",
        "total_note_partial": "partiel — composants manquants",
        "pct_frontale_missing": "n.d. — pourcentage recyclé du frontal non déclaré",
        "pct_adesivo_excluded_suffix": " (donnée partielle — adhésif exclu : grammage n.d.)",
        "pct_adesivo_missing": "n.d. — pourcentage recyclé de l'adhésif non déclaré",
        "pct_incompatible": "n.d. — déclarations de pourcentage avec limites incompatibles",
        "pct_note_supplier_limit": " (limite calculée à partir des déclarations du fournisseur)",
        "pct_note_calc": " (calcul, voir détail des composants)",
        "fedrigoni_identification_unknown": "n.d. - matériau principal non reconnu",
        "fedrigoni_identification_pap": "C/PAP 81 (ou PAP 22 uniquement si la contribution de l'adhésif "
                                         "est négligeable)",
        "fedrigoni_pfas_greaseproof": (
            "À vérifier sur le produit spécifique : Fedrigoni signale une exception "
            "limitée pour certains papiers premium greaseproof"
        ),
        "fedrigoni_pfas_ok": (
            "Non intentionnellement ajoutés ; sur la base des éléments disponibles, le "
            "fournisseur déclare la conformité aux seuils PPWR. Art. 5(5), uniquement emballages en "
            "contact avec les aliments à partir du 12/08/2026 : 25 ppb par PFAS, 250 ppb somme, "
            "50 ppm PFAS totaux"
        ),
        "fedrigoni_riciclabilita": (
            "Non recyclable en tant que matériau autocollant à part entière ; la "
            "recyclabilité doit être évaluée sur l'ensemble du système d'emballage (art. 6(1) PPWR à "
            "partir du 12/08/2026 ; critères de conception pour le recyclage, art. 6(2), à partir du "
            "01/01/2030 ou 24 mois après l'acte délégué, Communication C/2026/3084)"
        ),
        "fedrigoni_liner": (
            "Exclu de l'emballage ; non recyclable dans les filières standard papier/plastique "
            "selon les connaissances actuelles du fournisseur"
        ),
        "fedrigoni_metalli": "Cd, Cr(VI), Pb et Hg non intentionnellement ajoutés au-delà des "
                             "limites applicables (art. 5(4) : somme ≤ 100 mg/kg)",
        "fedrigoni_pops": "Non intentionnellement ajoutés (Annexe I Règlement UE 2019/1021)",
    },
}


def doc_text(lang, key):
    lang = normalize_lang(lang)
    return DOC[lang].get(key, DOC[DEFAULT_LANG].get(key, key))
