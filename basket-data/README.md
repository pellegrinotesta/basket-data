# Basket Data

App mobile di analisi per la **Serie A2 di basket** (stagione 2026-27), con Avellino come squadra predefinita.

- **Squadra**: classifica, rating offensivo e difensivo, ritmo, four factors, profilo di tiro, parziali per quarto, scarto partita per partita.
- **Giocatori**: statistiche e metriche avanzate (TS%, USG%, AST%, rimbalzi %, recuperi %, stoppate %), andamento partita per partita.
- **Partite**: parziali, andamento dello scarto, confronto di squadra e tabellino con +/-.
- **Quintetti**: net rating delle combinazioni più usate e impatto in campo dei singoli.
- **Scouting**: confronto tra due giocatori della lega con radar a percentili.
- **Schemi**: lavagna tattica su mezzo campo FIBA. Si disegnano i giochi fase per fase (tagli, palleggi, blocchi, passaggi) e si riguardano animati.

L'app è una pagina statica: `app/index.html` più i file JSON in `app/data/`. Non servono build, framework o server.

## Installarla sul telefono

L'app è una **PWA (Progressive Web App)**: una volta pubblicata su GitHub Pages si installa come un'app, senza passare dagli store.

- **Android (Chrome)**: apri il link, menu ⋮ → *Installa app* (o *Aggiungi a schermata Home*).
- **iPhone (Safari)**: apri il link, tasto Condividi → *Aggiungi alla schermata Home*.

Si apre a schermo intero con la sua icona e funziona anche **offline**: la pagina resta in cache e i dati di ogni squadra già aperta restano disponibili. Quando c'è rete, i dati vengono sempre presi aggiornati.

## Struttura

```
app/
  index.html            l'app (HTML, CSS e JavaScript in un solo file)
  manifest.webmanifest  nome, colori e icone per l'installazione
  sw.js                 service worker: cache dell'app e funzionamento offline
  icons/                icone dell'app
  data/league.json      squadre e giocatori di tutta la lega
  data/teams/*.json     partite, quintetti e rosa di ogni squadra
scripts/
  fetch_a2.py           scarica pagine squadra, tabellini e play-by-play
  parse_a2.py           estrae tabellini e play-by-play in un unico JSON
  lineups.py            ricostruisce chi è in campo dal play-by-play
  build_a2.py           calcola statistiche e genera i JSON dell'app
.github/workflows/
  update-data.yml       aggiorna i dati ogni lunedì e li committa
  pages.yml             pubblica l'app su GitHub Pages
```

## Provarla in locale

```bash
cd app
python3 -m http.server 8000
# apri http://localhost:8000
```

Serve un server locale, anche minimo, perché la pagina carica i JSON con `fetch`: aprendo il file con doppio clic il browser li blocca.

Quando modifichi `index.html`, aumenta `VERSION` in `app/sw.js` (per esempio da `v1` a `v2`): così chi ha l'app installata riceve subito la nuova versione invece di quella in cache. I dati non ne hanno bisogno, perché vengono sempre chiesti prima alla rete.

## Aggiornare i dati

Gli script usano solo la libreria standard di Python (3.10 o successivo).

```bash
python3 scripts/fetch_a2.py raw
python3 scripts/parse_a2.py raw/games raw/teams raw/games.json
python3 scripts/build_a2.py raw/games.json raw/teams app/data scripts
```

La cartella `raw/` contiene le pagine scaricate e non va su GitHub. Le partite già scaricate vengono saltate, quindi gli aggiornamenti successivi sono veloci.

Su GitHub il workflow **Aggiorna dati** fa la stessa cosa ogni lunedì mattina e committa i JSON nuovi. Si può lanciare anche a mano dalla scheda *Actions*.

## Pubblicare su GitHub Pages

1. In *Settings → Pages*, come sorgente scegli **GitHub Actions**.
2. A ogni push su `main`, e dopo ogni aggiornamento dei dati, il workflow **Pubblica app** mette online la cartella `app/`.

## Come sono calcolati i numeri

- **Possessi**: tiri tentati − rimbalzi offensivi + palle perse + 0,44 × tiri liberi tentati. Rating e ritmo sono stime basate su questa formula.
- **Quintetti, minuti in campo e +/-**: il play-by-play della Lega registra solo chi entra a ogni cambio, non chi esce. `lineups.py` deduce l'uscita, scegliendo il giocatore che non compare più fino al suo rientro. Lo scarto tipico rispetto ai minuti ufficiali è di circa mezzo minuto a partita: sono stime, non dati ufficiali.
- **Statistiche individuali e di squadra**: sono prese direttamente dai tabellini ufficiali.

## Schemi: dove vengono salvati

Nella versione pubblicata su claude.ai gli schemi sono salvati nel database condiviso dell'artifact. Nella versione su GitHub Pages non c'è un database: gli schemi vengono salvati nel `localStorage` del browser, quindi restano su quel dispositivo e non sono condivisi. Per condividerli tra più persone serve un backend, per esempio Spring Boot con PostgreSQL oppure un servizio come Supabase o Firebase.

## Fonte dei dati

Statistiche, tabellini e play-by-play: [Lega Nazionale Pallacanestro](https://www.legapallacanestro.com). Il sito consente la riproduzione dei contenuti citando la fonte. Il progetto non è affiliato alla Lega né alle società.
