# Avellino Basket Data

App mobile non ufficiale di analisi dedicata ad **Avellino** in **Serie A2** di basket (stagione 2026-27).

- **Home**: record e posizione, prossima partita, la stagione partita per partita (38 gare), leader, four factors, tiro, quarto per quarto, classifica.
- **Roster**: schede dei giocatori con numero, ruolo, altezza, annata e statistiche; ogni scheda apre andamento, tiro e metriche avanzate.
- **Partite**: calendario completo con risultati, palazzetti e orari; ogni partita giocata ha parziali, andamento dello scarto e tabellino.
- **Rotazioni**: quintetto base, quintetti più usati e impatto in campo dei singoli.
- **Avversari**: scouting della prossima avversaria (o di qualsiasi squadra): confronto statistico, precedenti, forma, giocatori chiave e accoppiamenti con radar a percentili.
- **Schemi**: lavagna tattica su mezzo campo FIBA. Si disegnano i giochi fase per fase (tagli, palleggi, blocchi, passaggi) e si riguardano animati.

L'app è una pagina statica: `docs/index.html` più i file JSON in `docs/data/`. Non servono build, framework o server.

## Installarla sul telefono

L'app è una **PWA (Progressive Web App)**: una volta pubblicata su GitHub Pages si installa come un'app, senza passare dagli store.

- **Android (Chrome)**: apri il link, menu ⋮ → *Installa app* (o *Aggiungi a schermata Home*).
- **iPhone (Safari)**: apri il link, tasto Condividi → *Aggiungi alla schermata Home*.

Si apre a schermo intero con la sua icona e funziona anche **offline**: la pagina resta in cache e i dati di ogni squadra già aperta restano disponibili. Quando c'è rete, i dati vengono sempre presi aggiornati.

## Struttura

```
index.html              rimanda a docs/ (serve solo se Pages pubblica la radice)
docs/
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
  update-data.yml       ogni notte scarica le partite nuove, aggiorna i dati e ripubblica il sito
```

## Provarla in locale

```bash
cd docs
python3 -m http.server 8000
# apri http://localhost:8000
```

Serve un server locale, anche minimo, perché la pagina carica i JSON con `fetch`: aprendo il file con doppio clic il browser li blocca.

Quando modifichi `index.html`, aumenta `VERSION` in `docs/sw.js` (per esempio da `v1` a `v2`): così chi ha l'app installata riceve subito la nuova versione invece di quella in cache. I dati non ne hanno bisogno, perché vengono sempre chiesti prima alla rete.

## Aggiornare i dati

Gli script usano solo la libreria standard di Python (3.10 o successivo).

```bash
python3 scripts/fetch_a2.py raw
python3 scripts/parse_a2.py raw/games raw/teams raw/games.json
python3 scripts/build_a2.py raw/games.json raw/teams docs/data scripts
```

La cartella `raw/` contiene le pagine scaricate e non va su GitHub. Le partite già scaricate vengono saltate, quindi gli aggiornamenti successivi sono veloci.

Su GitHub il workflow **Aggiorna dati** fa la stessa cosa **ogni notte** (00:30 UTC, cioè l'1:30 in Italia d'inverno): se ci sono partite nuove committa i JSON e ripubblica il sito, altrimenti non fa nulla. Così una partita giocata la sera è nell'app la mattina dopo. Si può lanciare anche a mano dalla scheda *Actions* → *Aggiorna dati* → *Run workflow*.

## Pubblicare su GitHub Pages

1. In *Settings → Pages*, alla voce *Source* scegli **Deploy from a branch**.
2. Come branch scegli **main** e come cartella **/docs**, poi *Save*.
3. Dopo un minuto l'app è su `https://TUO-UTENTE.github.io/NOME-REPOSITORY/`.
4. In *Settings → Actions → General*, sotto *Workflow permissions*, scegli **Read and write permissions**: serve al workflow per committare i dati nuovi.

Se per errore hai scelto la cartella `/ (root)`, il file `index.html` nella radice ti porta comunque all'app.

## Come sono calcolati i numeri

- **Possessi**: tiri tentati − rimbalzi offensivi + palle perse + 0,44 × tiri liberi tentati. Rating e ritmo sono stime basate su questa formula.
- **Quintetti, minuti in campo e +/-**: il play-by-play della Lega registra solo chi entra a ogni cambio, non chi esce. `lineups.py` deduce l'uscita, scegliendo il giocatore che non compare più fino al suo rientro. Lo scarto tipico rispetto ai minuti ufficiali è di circa mezzo minuto a partita: sono stime, non dati ufficiali.
- **Statistiche individuali e di squadra**: sono prese direttamente dai tabellini ufficiali.

## Schemi: dove vengono salvati

Nella versione pubblicata su claude.ai gli schemi sono salvati nel database condiviso dell'artifact. Nella versione su GitHub Pages non c'è un database: gli schemi vengono salvati nel `localStorage` del browser, quindi restano su quel dispositivo e non sono condivisi. Per condividerli tra più persone serve un backend, per esempio Spring Boot con PostgreSQL oppure un servizio come Supabase o Firebase.

## Fonte dei dati

Statistiche, tabellini e play-by-play: [Lega Nazionale Pallacanestro](https://www.legapallacanestro.com). Il sito consente la riproduzione dei contenuti citando la fonte. Il progetto non è affiliato alla Lega né alle società.
