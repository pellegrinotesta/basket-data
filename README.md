# Timeout · gestione squadra (Avellino)

App mobile non ufficiale di analisi dedicata ad **Avellino** in **Serie A2** di basket (stagione 2026-27).

- **Home**: record e posizione, prossima partita con il report pre-partita, la stagione partita per partita, leader, four factors, tiro, quarto per quarto, classifica.
- **Roster**: schede dei giocatori con numero, ruolo, altezza, annata, statistiche, andamento e metriche avanzate.
- **Partite**: calendario completo. Ogni partita giocata ha parziali, andamento, tabellino e un report post-partita: parziali decisivi con il quintetto in campo, possessi dopo i timeout, finale punto a punto; lo staff aggiunge note e link al video.
- **Rotazioni**: quintetto base, quintetti più usati, impatto in campo, rendimento dopo i timeout e nei finali punto a punto (ultimi 5 minuti con scarto entro 5).
- **Avversari**: confronto con qualsiasi squadra, giocatori chiave, accoppiamenti e **report pre-partita** stampabile, con punti di forza, debolezze e note automatiche sui giocatori.
- **Staff** (riservata, con login): lavagna degli **schemi** e degli **esercizi** con link video; **allenamenti** con esercizi, presenze e fatica percepita; **giocatori** con disponibilità, presenze e carico di lavoro; **panchina live** con cronometro, minuti in campo, riposo, falli personali e di squadra, timeout.

L'app è una pagina statica: `docs/index.html` più i file JSON in `docs/data/`. Non servono build, framework o server.

## App Android (APK)

La stessa app è impacchettata come app Android con [Capacitor](https://capacitorjs.com): il progetto è in `android/`, la configurazione in `capacitor.config.json` e l'app web che contiene è la cartella `docs/`.

- A ogni modifica di `docs/` o `android/` su `main` o `develop`, il workflow **App Android** costruisce l'APK.
- L'APK si scarica dalle **Releases** del repository (`apk-main` o `apk-develop`), anche direttamente dal telefono, oppure tra i file dell'esecuzione nella scheda *Actions*.
- Per installarlo: apri il file sul telefono e consenti l'installazione da origini sconosciute quando Android lo chiede.
- L'app scarica i dati aggiornati dal sito su GitHub Pages; senza rete usa quelli inclusi nell'APK.
- È un APK di prova (firmato con la chiave di debug). Per pubblicarlo sul Play Store serve una build firmata con una chiave propria.

In locale, con Android Studio installato: `npm install`, poi `npm run apk` (l'APK finisce in `android/app/build/outputs/apk/debug/`).

## Installarla sul telefono come web app

L'app è una **PWA (Progressive Web App)**: una volta pubblicata su GitHub Pages si installa come un'app, senza passare dagli store.

- **Android (Chrome)**: apri il link, menu ⋮ → *Installa app* (o *Aggiungi a schermata Home*).
- **iPhone (Safari)**: apri il link, tasto Condividi → *Aggiungi alla schermata Home*.

Si apre a schermo intero con la sua icona e funziona anche **offline**: la pagina resta in cache e i dati di ogni squadra già aperta restano disponibili. Quando c'è rete, i dati vengono sempre presi aggiornati.

## Struttura

```
docs/
  index.html            l'app (HTML, CSS e JavaScript in un solo file)
  manifest.webmanifest  nome, colori e icone per l'installazione
  sw.js                 service worker: cache dell'app e funzionamento offline
  config.js             indirizzo e chiave pubblica di Supabase per gli schemi
supabase/
  schema.sql            tabelle, regole di accesso ed esempi per gli schemi
  icons/                icone dell'app
  data/league.json      squadre e giocatori di tutta la lega
  data/teams/*.json     partite, quintetti e rosa di ogni squadra
scripts/
  fetch_a2.py           scarica pagine squadra, tabellini e play-by-play
  parse_a2.py           estrae tabellini e play-by-play in un unico JSON
  lineups.py            ricostruisce chi è in campo dal play-by-play
  moments.py            possessi dopo i timeout, finali punto a punto, parziali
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

## Come sono calcolati i numeri

- **Possessi**: tiri tentati − rimbalzi offensivi + palle perse + 0,44 × tiri liberi tentati. Rating e ritmo sono stime basate su questa formula.
- **Quintetti, minuti in campo e +/-**: il play-by-play della Lega registra solo chi entra a ogni cambio, non chi esce. `lineups.py` deduce l'uscita, scegliendo il giocatore che non compare più fino al suo rientro. Lo scarto tipico rispetto ai minuti ufficiali è di circa mezzo minuto a partita: sono stime, non dati ufficiali.
- **Statistiche individuali e di squadra**: sono prese direttamente dai tabellini ufficiali.

## Area staff condivisa (Supabase)

Schemi, allenamenti, disponibilità, panchina live e note delle partite si salvano su **Supabase** (database PostgreSQL online, piano gratuito). Possono vederli e modificarli solo le persone il cui indirizzo email è nella tabella `staff`; si entra con un codice ricevuto via email, senza password. Le modifiche compaiono in tempo reale sugli altri dispositivi.

Finché `docs/config.js` è vuoto (o manca), i dati dello staff restano salvati solo nel browser di ogni dispositivo.

Se avevi già eseguito una versione precedente di `supabase/schema.sql`, eseguilo di nuovo per intero: aggiunge la tabella `staff_docs` e la colonna `video` senza toccare i dati esistenti.

### Configurazione (una volta sola, circa 10 minuti)

1. **Crea il progetto.** Su [supabase.com](https://supabase.com) → *New project*. Regione: una europea (per esempio Frankfurt). Annota la password del database in un posto sicuro (all'app non serve).
2. **Crea tabelle e regole.** *SQL Editor* → *New query* → incolla tutto `supabase/schema.sql`. **Prima di eseguirlo** sostituisci `tua-email@esempio.it` in fondo con la tua email (e aggiungi quelle dello staff). Poi *Run*.
3. **Indirizzi del sito.** *Authentication* → *URL Configuration*:
   - *Site URL*: `https://pellegrinotesta.github.io/basket-data/`
   - *Redirect URLs*: aggiungi lo stesso indirizzo.
4. **Codice nella mail.** *Authentication* → *Emails* (o *Email Templates*) → *Magic Link*: sostituisci il testo con
   ```html
   <h2>Accesso ad Avellino Basket Data</h2>
   <p>Il tuo codice di accesso: <strong>{{ .Token }}</strong></p>
   <p>Oppure apri questo link dallo stesso browser: <a href="{{ .ConfirmationURL }}">entra</a></p>
   ```
   Fai lo stesso nel modello *Confirm signup* (è quello che ricevono le persone al primo accesso). Il codice serve soprattutto sull'iPhone con l'app installata, che non riceve i link aperti da Safari.
5. **Collega il sito.** *Project Settings* → *API* (o *Data API*): copia *Project URL* e la chiave **anon / publishable** in `docs/config.js`, poi carica il file su GitHub. Non usare mai la chiave *service_role / secret*: quella aggira tutte le regole.

La chiave anon è pubblica per natura (sta nel sito, chiunque la può leggere): i dati sono protetti dalle regole RLS create da `schema.sql`, che lasciano passare solo lo staff.

### Gestire lo staff

Da *SQL Editor*:

```sql
insert into public.staff (email, nome) values ('allenatore@esempio.it', 'Nome');  -- aggiunge
delete from public.staff where email = 'allenatore@esempio.it';                  -- toglie
```

oppure da *Table Editor* → `staff`. Chi viene tolto non vede più gli schemi dal successivo caricamento della pagina.

### Limiti del piano gratuito da sapere

- Un progetto gratuito **viene messo in pausa dopo una settimana senza nessun accesso**: si riattiva dalla dashboard con un clic, i dati restano. Durante la stagione, con l'app usata, non succede.
- Le email di accesso del servizio integrato sono poche all'ora (pensate per i test): per uno staff piccolo bastano; se servono di più, in *Authentication → SMTP* si può collegare un servizio di posta.
- Se due persone modificano **lo stesso** schema nello stesso momento, vale l'ultimo salvataggio.

## Fonte dei dati

Statistiche, tabellini e play-by-play: [Lega Nazionale Pallacanestro](https://www.legapallacanestro.com). Il sito consente la riproduzione dei contenuti citando la fonte. Il progetto non è affiliato alla Lega né alle società.

## Note sui dati dello staff

- **Disponibilità**: solo stato (disponibile, in dubbio, fuori) e una nota operativa breve. Diagnosi e dettagli medici non vanno scritti nell'app.
- **Carico**: unità arbitrarie = fatica percepita (RPE 1-10) × minuti per gli allenamenti, minuti giocati × 7 per le partite. Il confronto con la media delle ultime 4 settimane compare dopo 3 settimane di allenamenti registrati.
- **Panchina live**: il cronometro è quello della panchina, va avviato e fermato insieme a quello ufficiale. Con il database collegato, tutti i dispositivi dello staff vedono lo stesso stato; se due persone modificano nello stesso istante vale l'ultima modifica.

### Video degli avversari
Nell'area Staff, sezione **Video**: carica uno spezzone dal telefono o dal computer, oppure incolla un link YouTube. Puoi guardarlo a 0,25× o 0,5×, andare avanti e indietro di un fotogramma, segnare ogni azione (tipo e descrizione) e ripeterla in loop. Da un'azione segnata crei uno schema sulla lavagna: il video resta in un riquadro accanto mentre ridisegni i movimenti. Il report pre-partita mostra gli schemi osservati per quell'avversaria.

I file video restano sul dispositivo (IndexedDB) e non vengono caricati online: allo staff arrivano solo titolo, avversaria e azioni segnate. Su un altro dispositivo basta ricaricare lo stesso file. Se usi Supabase, riesegui `supabase/schema.sql` per abilitare la raccolta `clips` e le colonne `opp` e `src` degli schemi.

### Scheda partita
Oltre a punteggio, andamento, momenti chiave e tabellino, ogni partita mostra:
- **I quattro fattori** (tiro, palle perse, rimbalzi offensivi, liberi) confrontati con l'avversaria, con la media di Avellino e con quanto l'avversaria concede di solito.
- **Da dove arrivano i punti**: contropiede, da palle perse, secondi tiri, lunetta, da 2 e da 3, per entrambe le squadre. È una stima ricostruita dalla cronaca (`scripts/detail.py`).
- **Quintetti della partita**: minuti, punti fatti e subiti e saldo di ogni quintetto usato.

### Pagina iniziale e logo
All'apertura l'app mostra una pagina iniziale con bilancio, classifica, ultime 5, prossima partita con conto alla rovescia e ultimo risultato; si salta con **Entra** e non ricompare fino alla prossima apertura dell'app.

Il logo dell'app è la T di **Timeout** (`docs/icons/timeout.svg`); le icone si rigenerano con lo script delle icone. Lo stemma ufficiale della squadra non è incluso: se avete il permesso di usarlo, salvatelo come `docs/icons/logo.svg` (o `logo.png`, quadrato, almeno 256×256) e compare nella pagina iniziale accanto al bilancio.

### Registrazione e gestione dello staff
- Chi apre l'area staff può registrarsi con nome, email e password. Dopo la registrazione lascia una richiesta di accesso.
- Gli amministratori (colonna `admin` della tabella `staff`) vedono **Gestisci lo staff** e da lì abilitano o rifiutano le richieste e rimuovono le persone.
- Il primo amministratore si imposta una volta dal SQL Editor: `update public.staff set admin = true where lower(email) = 'tua-email';`
- In Supabase, *Authentication → Sign In / Providers → Email*: con **Confirm email** spento la registrazione non richiede email; acceso, serve un server SMTP configurato.

### Panchina collegata a un flusso dati
Nell'area staff, sezione **Panchina**, si sceglie la fonte dei dati:
- **A mano**: come prima, cronometro, cambi, falli e timeout inseriti dallo staff.
- **Flusso ufficiale**: la panchina si compila da sola leggendo un flusso di statistiche in diretta, ogni 4 secondi. Cronometro, punteggio, quintetto in campo, minuti, falli personali e di squadra, timeout. Con **Continua a mano da qui** si riprende a mano dallo stato attuale.
- **Prova con una partita vera**: riproduce Pistoia–Avellino del 16/12/2026 (cronaca LNP riscritta nel formato del flusso, `docs/data/feed-demo.json`, creata con `scripts/make_feed_demo.py`) a velocità ×12.

La scelta vale per tutto lo staff. I giocatori si abbinano al roster per numero di maglia, poi per cognome.

**Formati accettati**
- *FIBA LiveStats* (`data.json` con `tm` e `pbp`): squadre in `tm`, azioni in `pbp` con `actionType` `substitution` (in/out), `foul`, `timeout`, punteggio in `s1`/`s2`. Il formato va verificato sul flusso reale quando si ottiene la licenza.
- *Formato Timeout*, per un eventuale ponte verso altri fornitori:
```json
{"period":2,"clock":"04:31","score":{"us":34,"them":30},"starters":["5","7","11","12","18"],
 "events":[{"period":1,"clock":"09:12","team":"us","type":"sub_in","num":"33"},
           {"period":1,"clock":"09:12","team":"us","type":"sub_out","num":"18"},
           {"period":1,"clock":"08:40","team":"them","type":"foul"},
           {"period":1,"clock":"07:55","team":"us","type":"timeout","score":{"us":6,"them":9}}]}
```
`clock` è il tempo che resta nel periodo.

**Con la licenza**: il flusso di solito richiede credenziali e non accetta richieste dal browser. Si usa allora **Passa da Supabase** e la funzione `supabase/functions/live-feed`, che tiene le credenziali nei segreti del progetto (`LIVE_FEED_URL` con `{game}`, `LIVE_FEED_AUTH`) e risponde solo allo staff. Nell'app basta inserire l'ID della partita.

### Piano partita
Area staff → **Piano partita**: per ogni partita (le prossime 4 e le ultime 2) chiavi in difesa e in attacco, accoppiamenti difensivi sui giocatori avversari con più minuti, una consegna per ogni giocatore disponibile, schemi da usare, note libere. Gli **spunti dal report** (punti di forza e debolezze dell'avversaria, note sui suoi giocatori) si aggiungono alle chiavi con un tocco. **Versione da spogliatoio e stampa** mostra il riepilogo in grande. Si salva da solo nella raccolta `notes` (id `plan-AAAAMMGG`), condivisa con lo staff.

### Mercato (Moneyball)
Area staff → **Mercato**: parte dai punti in cui Avellino è sotto la media di Serie A2, in nove aree d'attacco e difesa (tiro, tiro da 3, palle perse, rimbalzi offensivi, liberi, difesa sul tiro, palle perse forzate, rimbalzi difensivi, falli), pesate come i quattro fattori e tanto più quanto la squadra è indietro. Ogni giocatore di A2 riceve un punteggio da 0 a 100: quanto rende in quelle aree rispetto a chi ha il suo stesso ruolo (play e guardie, ali piccole, lunghi), ridimensionato sotto i 400 minuti. Vincoli: ruolo, passaporto, età massima. Per ogni proposta: perché (con la posizione nel ruolo) e il confronto con il giocatore di Avellino meno adatto dello stesso ruolo. Non considera stipendi né contratti.

### Schemi consigliati
Nel **Piano partita** l'app indica le 4 famiglie di gioco che sfruttano di più i punti deboli della difesa avversaria (tiro concesso da 2 e da 3, falli, rimbalzi difensivi, palle perse forzate, contropiede concesso, ritmo), i giocatori da attaccare (il difensore meno solido, il lungo che commette più falli) e, sotto ogni famiglia, i vostri schemi di quel tipo. Con **Crea lo schema per questa partita** il sistema disegna lo schema completo sulla lavagna (posizioni, blocchi, tagli, palleggi e passaggi per fasi, animabile), assegna i ruoli ai giocatori disponibili (play, tiratori, lunghi) e scrive nelle note il perché e chi attaccare; lo aggiunge al piano e si può modificare come qualsiasi schema. Ogni schema ha un campo **Famiglia** nella lavagna; con Supabase serve la colonna `kind` (ultima riga di `supabase/schema.sql`).
