# Portale PPWR UltraPixel — step 2

Web app Python che avvolge la pipeline approvata nello step 1:

1. caricamento della Scheda Tecnica Madiwor in PDF;
2. parsing e ricerca dell'ID nella Tabella Materiali;
3. generazione della Scheda Tecnica PPWR;
4. download immediato del risultato.

## Avvio locale

Richiede Python 3.11 o successivo.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Aprire `http://127.0.0.1:5000` nel browser.

Su Windows, il comando di attivazione è:

```powershell
.venv\Scripts\activate
```

## Test

```bash
python -m unittest discover -s tests -v
```

## Errori gestiti

- nessun file selezionato;
- estensione diversa da PDF;
- PDF corrotto o non leggibile;
- PDF valido ma non riconosciuto come Scheda Tecnica Madiwor;
- ID Materiale non censito;
- Tabella Materiali illeggibile o incoerente;
- file superiore a 10 MB;
- errore interno, senza esporre traceback al cliente.

Per gli errori non viene mai generato un PDF parziale. I file caricati e i risultati intermedi vivono in una cartella temporanea per la sola durata della richiesta.

## Tabella materiali e lavorazioni

La Tabella Materiali contiene 69 ID. Per la stampa a caldo il calcolo applicato è `area × 1,2 g/m² × copertura 10%` per ogni finitura hot-foil rilevata.

## Aggiornamento Fedrigoni 24/08/2026

Per le otto righe reali Fedrigoni/Fedrigoni Manter, il PDF riporta ora le dichiarazioni generali ufficiali su:

- identificazione del materiale principale ai sensi della Decisione 97/129/CE;
- riciclabilita del sistema autoadesivo e del packaging finito;
- gestione del release liner;
- PFAS, metalli pesanti e POPs.

Le fonti sono incluse in `docs/fedrigoni`. Le dichiarazioni generali non modificano grammature o percentuali riciclate delle singole schede prodotto e non trasformano l'etichetta in una certificazione di riciclabilita. Per `WNE0634 MODI WHITE GREASEPROOF` il dato PFAS resta esplicitamente da verificare sul prodotto specifico, in coerenza con l'eccezione greaseproof indicata da Fedrigoni.

## Bilingue italiano/francese (25/08/2026)

Il portale riconosce e genera schede sia in italiano sia in francese, senza toccare
database, formule di calcolo o comportamento italiano esistente:

- **Interfaccia web**: selettore IT/FR in alto a destra (`?lang=it|fr`, ricordato via
  cookie `ppwr_lang`). Governa i testi della pagina, i messaggi JS e i messaggi di
  errore mostrati all'utente — non ha alcun effetto sul contenuto del PDF generato.
- **Riconoscimento del documento caricato** (`parse_scheda.detect_lang`): le etichette
  fisse del template Madiwor (`ID Prodotto`/`ID Produit`, `CLIENTE`/`CLIENT`,
  `MATERIALE:`/`MATÉRIAU:`, `Colori:`/`Couleurs:`, `PROCESSI DI FINITURA`/`PROCESSUS DE
  FINITION`, ecc.) vengono cercate in entrambe le lingue; vince la lingua con più
  occorrenze. In caso di parità (o schede senza indizi francesi) resta l'italiano, cioè
  il comportamento storico non cambia per le schede già in uso.
- **Campi e finiture misti**: una scheda può avere struttura in una lingua e testo
  libero (nome cliente, descrizione, nomi di finitura) nell'altra. Il riconoscimento
  delle finiture per il calcolo pesi (vernice/vernis, stampa a caldo/dorure à chaud,
  braille/attestation) cerca le parole chiave in entrambe le lingue indipendentemente
  dalla lingua rilevata del documento.
- **PDF generato**: sempre nella lingua principale rilevata della scheda caricata
  (`data["lang"]`), non nella lingua dell'interfaccia. Un operatore con interfaccia in
  italiano che carica una scheda francese riceve un PDF in francese, e viceversa. Tutte
  le etichette, la tabella pesi, le dichiarazioni Fedrigoni e il disclaimer sono
  tradotti (`i18n.py`); i dati provenienti dalla Tabella Materiali (nomi materiale,
  tipo, fonte) restano quelli censiti, senza traduzione.
- **Testi centralizzati** in `i18n.py` (`UI` per l'interfaccia/errori, `DOC` per il PDF).
  Per aggiungere una lingua futura: aggiungere le chiavi mancanti a `i18n.UI`/`i18n.DOC`,
  i pattern di riconoscimento campo/lingua in `parse_scheda.py` e le parole chiave di
  finitura in `pipeline.py`.
- **Test**: `tests/make_bilingual_fixtures.py` genera fixture PDF sintetiche (francese
  puro, francese con finitura italiana, italiano con finiture francesi) usate da
  `tests/test_parser.py`, `tests/test_pipeline.py` e `tests/test_web.py` per coprire il
  rilevamento lingua, il calcolo su finiture miste e il download via web in entrambe le
  lingue.

## Confine di questo step

Questo pacchetto è pronto per la prova locale. Hosting, configurazione di produzione e DNS `ppwr.ultrapixel.it` saranno trattati nello step successivo, dopo l'approvazione dell'interfaccia.
