# Portale PPWR self-service — Handoff tecnico per sviluppo

Documento di passaggio da sessione di prototipazione (Claude chat) a sviluppo reale (Claude Code).
Tutto quello descritto qui è stato **testato e validato** su dati reali durante la prototipazione — non sono ipotesi, sono scelte già verificate. I file di codice allegati sono funzionanti così come sono; vanno irrobustiti (gestione errori, UI, deploy), non riscritti da zero.

## 1. Obiettivo

Portale dove un cliente UltraPixel carica il PDF "Scheda Tecnica" (già generato oggi da Madiwor per ogni SKU) e riceve in automatico un PDF "Scheda Tecnica PPWR" con dati di composizione materiale, peso, e riciclabilità.

## 2. Perché questa architettura (non un'integrazione Madiwor diretta)

- Madiwor **non offre API né webhook** (confermato via email dal loro supporto, Erika, agosto 2026). Hanno proposto di costruire loro stessi questa funzione nel loro portale B2B, ma tempi/costi non noti — non bloccante, è un'opzione futura parallela, non l'architettura principale.
- Il PDF "Scheda Tecnica" che Madiwor già genera per ogni SKU (visibile in Madiwor tramite l'icona documento nella lista SKU) è di fatto un **export già esistente**, gratuito e senza dipendenze da terzi.
- Questo elimina il problema "migliaia di SKU da caricare a mano": il sistema lavora **su richiesta**, un PDF alla volta. L'unica cosa che va pre-popolata è la Tabella Materiali (~20-50 righe), non gli SKU.

## 3. Pipeline (già funzionante, vedi file allegati)

```
PDF Scheda Tecnica (upload cliente)
    -> parse_scheda.py       [estrae ID prodotto, cliente, materiale, ID Materiale, dimensioni, finiture]
    -> lookup in materiali_stub.csv su ID Materiale
    -> pipeline.py            [calcola pesi, % riciclato, gestisce dati mancanti]
    -> generate_template.py   [genera il PDF finale "Scheda Tecnica PPWR"]
```

### 3.1 Parser (`parse_scheda.py`)

Il PDF Madiwor ha un **layout a due colonne** (es. CLIENTE a sinistra / ID Prodotto a destra nell'header; CON STAMPA / PROCESSI DI FINITURA affiancati più in basso). L'estrazione testo lineare di pdfplumber mescola le colonne riga per riga — **non usare `extract_text()` semplice**, serve `page.crop((x0, top, x1, bottom))` per isolare colonne per posizione, poi `extract_text()` sul crop.

Coordinate verificate su documenti reali (possono variare leggermente da revisione a revisione del template Madiwor — validare su un campione più ampio prima di irrigidire i numeri):
- Header (Cliente/ID Prodotto): banda verticale ~65-115pt, colonna sinistra x<290, destra x>=290
- Blocco finiture: due colonne ancorate alla parola "Colori:", banda ~90pt di altezza, colonna destra x 200-440

Campi estratti: `id_prodotto`, `descrizione`, `cliente`, `materiale`, `id_materiale`, `larghezza_A`, `altezza_B`, `gap_C`, `colori`, `etichette_rotolo`, `lunghezza_rotolo`, `finiture` (lista).

**Prima di produzione**: testare il parser su un campione più ampio (10-20 SKU reali, clienti/materiali diversi) per verificare che le coordinate reggano con descrizioni più lunghe, più righe di finiture, ecc. Sui 2 SKU testati finora funziona perfettamente, ma 2 non è un campione statisticamente solido.

### 3.2 Formule di peso (confermate su dati reali multipli)

```
Peso materiale frontale (g) = Area etichetta (m²) × Grammatura frontale (g/m²)
Peso adesivo (g)             = Area etichetta (m²) × Grammatura adesivo (g/m²)
Peso vernice (g)              = Area etichetta (m²) × 2.8 g/m²   [COSTANTE CONFERMATA, 2 fonti indipendenti]
```

**Il liner/protezione NON va mai incluso**: si stacca in fase di applicazione e non fa parte dell'imballaggio finale (confermato sia dalla struttura a strati Roll Cover sia dalla dichiarazione Tecnofoil).

**Hotfoil / stampa a caldo** (rev. 16/12/2026): nessuna stima. La massa di foil trasferita dipende da copertura grafica e fornitore e non è un dato validato: la riga resta "n.d." e il totale diventa "parziale". La vecchia stima di collaudo (area × 1,2 g/m² × 10%) è stata rimossa perché finiva nel PDF come se fosse un dato reale.

**Materiali con valori di esempio** (`is_example=true`, 54 righe su 70): grammature, tipo, % riciclato e adesivo non vengono stampati. Pesi e totale = "n.d." e una nota avvisa che serve la scheda tecnica del fornitore. Solo la vernice (costante 2,8 g/m²) viene calcolata.

**Screen braille**: resta trattato come **attestazione fornitore** — es. Tecnofoil dichiara che lo strato trasferito ha "spessore micrometrico che non altera la classificazione merceologica dell'imballaggio finale".

**% Riciclato totale** = media pesata sui componenti (frontale + adesivo, mai liner):
```
% riciclato = (peso_frontale × %riciclato_frontale + peso_adesivo × %riciclato_adesivo) / (peso_frontale + peso_adesivo)
```

### 3.3 Tabella Materiali — schema e dati raccolti finora

CSV allegato (`materiali_stub.csv`), 70 righe: 54 con valori di esempio (non stampati nelle schede) e 16 validati (Roll Cover, 9 Fedrigoni, Fasson AU266, AA335, BY186, AG628, AI540, AE630 da scheda tecnica Avery Dennison). Le schermate mostrano 61 righe su 62 dichiarate: 60 ID univoci leggibili, perché `4-RL1C-08624` compare con due costruzioni diverse. La riga non visibile non è stata inventata.

Colonne: `id_materiale, materiale_nome, tipo_normalizzato, grammatura_frontale_gmq, pct_riciclato_frontale, grammatura_adesivo_gmq, pct_riciclato_adesivo, adesivo_tipo, is_example, fonte`

**Gap noti nei dati reali già raccolti:**
- Grammatura adesivo **mancante per tutti gli 8 materiali Fedrigoni** (le loro schede danno solo dati prestazionali — Tack, Peel — non il peso). Per le 9 righe validate resta "n.d." esplicito; i numeri inventati compaiono soltanto nelle righe `is_example=true` e sono segnalati come demo.
- I codici materiale usati qui (es. `FLM0368`, `176001`) sono **codici del fornitore**, non necessariamente lo stesso valore del campo "ID Materiale" nelle Schede Tecniche Madiwor (es. `AU266`, `ITANCIW/001-AL205 0031`). **Da riconciliare** con la lista che Gabri porta da Madiwor — potrebbe servire una colonna aggiuntiva "codice fornitore" per fare da ponte.

### 3.4 Template output (`generate_template.py`)

PDF generato con reportlab, layout a sezioni (dimensioni, materiale PPWR, finiture, tabella pesi con colonna "metodo" trasparente su come ogni numero è stato calcolato). Campi senza dato reale mostrati in arancione con nota esplicita "valore di esempio" — mai un numero silenziosamente inventato.

**Nota legale inclusa in ogni PDF** (da mantenere sempre, rev. 16/12/2026), allineata al Reg. (UE) 2025/40 e alla Comunicazione C/2026/3084: la scheda è informazione del fornitore ai sensi dell'art. 16 per consentire al fabbricante dell'imballaggio finale la valutazione (art. 38); non è la dichiarazione UE di conformità (art. 39), non è un certificato di terza parte, non attesta la riciclabilità dell'imballaggio finale (art. 6). Il fabbricante (di norma chi ordina l'imballaggio e ne decide il progetto) è l'unico responsabile della conformità.

**Blocco dichiarazioni fornitore**: per i materiali Fedrigoni riporta PFAS (art. 5(5): solo imballaggi a contatto con alimenti, dal 12/08/2026; 25 ppb singolo, 250 ppb somma, 50 ppm totali), metalli pesanti (art. 5(4): somma Pb+Cd+Hg+CrVI ≤ 100 mg/kg) e riciclabilità (art. 6(1) dal 12/08/2026; criteri art. 6(2) dal 01/01/2030 o 24 mesi dopo l'atto delegato). Per gli altri materiali ogni riga dice "n.d. — dichiarazione del fornitore non ancora acquisita": l'assenza di dato non va mai letta come conformità.

## 4. Deploy

- Dominio esistente `ultrapixel.it` è su Keliweb (hosting + email). **Non serve toccarlo.**
- Raccomandato: hosting separato per l'app (Python-friendly), con `ppwr.ultrapixel.it` puntato via CNAME. Standard, basso rischio, non tocca il sito esistente.
- Stack Python già scritto e testato (pdfplumber + reportlab) può restare tale quale; va solo avvolto in un piccolo web framework (Flask/FastAPI) con upload file + download PDF.

## 5. Cosa manca prima del lancio pubblico

1. Tabella Materiali completa con tutti i materiali usati realmente (Gabri sta raccogliendo le schede fornitore)
2. Riconciliazione codici fornitore ↔ ID Materiale Madiwor
3. Grammatura adesivo per i materiali Fedrigoni (richiedere al fornitore)
4. Test parser su campione più ampio di SKU reali (10-20, clienti/materiali vari)
5. UI di upload/download, gestione errori (PDF non riconosciuto, materiale non censito, ecc.)
6. Deploy + DNS

## 6. File allegati

- `parse_scheda.py` — parser PDF Scheda Tecnica Madiwor
- `generate_template.py` — generatore PDF Scheda Tecnica PPWR
- `pipeline.py` — orchestrazione: parse → lookup → calcolo → generazione
- `materiali_stub.csv` — Tabella Materiali (69 righe, 9 reali + 60 esempio)
