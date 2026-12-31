# J.A.R.V.I.S. MARK III

> 🆕 **MARK III: la grafica a tutto schermo.**
> - 🌐 **Una finestra nuova, non più solo il browser**: globo, orbite, finestre di vetro che si aprono, si spostano e si
>   lanciano via, colonne luminose, striscia che scorre. Con il mouse o con uno schermo touch.
> - 📱 **Lo stesso stile anche sul telefono**, sul tablet e nel browser, con la casa in 3D e i comandi.
> - ⬆️ **UPGRADE**: la prima volta parte in stile MARK II; tocchi il tasto e si trasforma.
> - 🏠 **Casa tua in 3D**: con Home Assistant le stanze compaiono da sole, oppure scrivi tu la pianta in un file di testo.
> - 💡 **La casa si comanda** (solo se lo permetti): luci subito, gradi solo dopo il tuo «sì» e solo entro i limiti che scegli.
> - ⚡ **Consumi**: watt adesso, kWh e costo di oggi, ora per ora.
> - ⏰ **Promemoria**: «ricordami tra 20 minuti di scolare la pasta». Te lo dice a voce e su Telegram.
> - 🛒 **Lista della spesa**: «crea una lista della spesa», «pane e latte», «il latte l'ho già preso».
> - ✋ **Si ferma a voce**: mentre parla, «Jarvis basta», «Jarvis fermati» o «basta così». E dopo il risveglio ti capisce molto meglio.
> - 🎭 **Modalità**: ragionamento, video, grafica. E, se vuoi, i numeri del tuo canale **YouTube**.
> - 🔒 **Correzione di sicurezza importante**: nelle versioni prima, un sito aperto nello stesso computer poteva mandare
>   ordini a Jarvis di nascosto. Ora vengono respinti. **Se usi MARK I o MARK II, aggiorna.**
>
> **Hai già Jarvis?** Scarica la versione nuova (**Code → Download ZIP**), estraila in una cartella nuova e avviala come
> sempre. **Trova da sola il Jarvis di prima** e ti chiede se copiare impostazioni, appunti e voce. La cartella vecchia non
> viene toccata. Le righe nuove del `.env` (casa, YouTube) sono in fondo a `.env.example`: copia quelle che ti servono.

Un assistente personale **in italiano**, ispirato al maggiordomo digitale dei film: lo chiami con la voce
("Svegliati Jarvis"), gli scrivi dalla grafica a tutto schermo, lo usi dallo smartphone o da Telegram,
e ti tiene d'occhio la posta. Funziona con **servizi gratuiti** e la voce gira **sul tuo computer**.

> 📌 **Prima di tutto: non è un'app per il telefono.**
> Jarvis si installa su un **computer**: un Mac, un PC Windows o un mini PC (anche Linux). Una volta acceso sul
> computer, lo usi **anche dallo smartphone**, dal browser o da Telegram. Scaricare questi file sul telefono non serve:
> lì non funzionano.

> ▶️ **Come si avvia: un solo file.**
> - **Windows**: doppio clic su **`AVVIA_JARVIS.bat`**.
> - **Mac**: doppio clic su **`Avvia Jarvis.command`** (la prima volta il Mac lo blocca: [come sbloccarlo](#-mac-e--linux)).
> - **Linux**: nel Terminale `./installa.sh`, poi `./avvia.sh`.
>
> La prima volta installa tutto e ti chiede la chiave del cervello. Non aprire i file `.py`: si aprirebbero come testo
> (per esempio nel Blocco note). Dettagli in [Come avviarlo](#come-avviarlo-passo-per-passo).

> 📥 **Scaricalo da qui, non farlo ricostruire da zero a un'AI**: ogni volta ti darebbe istruzioni diverse
> ([perché](#scaricalo-non-farlo-ricostruire-a-unai)). Il codice è **aperto e modificabile a piacere**: puoi aggiungere
> funzioni con Claude Code o un'altra AI, una alla volta ([come](#è-tuo-modificalo-come-vuoi)).

> 🧩 Le versioni di prima (**MARK I** e **MARK II**) restano scaricabili tra le release.

> 🇬🇧 *Italian-language personal assistant (voice wake word, web HUD, Telegram, Gmail digest) built on free services:
> Groq/Gemini for the brain, local Kokoro TTS and Vosk wake word. Runs on macOS, Windows and Linux. See "Come avviarlo"
> below: commands are the same in any language. Provided as is, without warranty or support.*

<p align="center"><img src="immagini/mark3-mark3.jpg" alt="La grafica di MARK III: globo, casa in 3D, finestre e colonne" width="900"></p>

> 💙 **Ti piace Jarvis?** Lo sviluppo va avanti sul mio canale: supportami iscrivendoti e guarda i video per idee e
> ispirazione per il tuo Jarvis → [YouTube](https://www.youtube.com/@andreabuzzatti) ·
> [Instagram](https://www.instagram.com/andreabuzzatti) · [TikTok](https://www.tiktok.com/@andreabuzzatti)

---

## Cosa sa fare

| | |
|---|---|
| 🎙️ **Voce** | Dì *"Svegliati Jarvis"* e parla. Ascolto della parola di risveglio offline (Vosk), voce naturale locale (Kokoro). Con *"Svegliati Jarvis, sono a casa"* ti dà il bentornato con il meteo. |
| 🌐 **Grafica a tutto schermo** (MARK III) | Globo, casa in 3D, finestre di vetro, consumi, agenda, meteo. [Come si usa](#la-grafica-di-mark-iii). |
| 🏠 **Casa** (MARK III) | *"Accendi la luce in cucina"*, *"ho freddo in camera"*, *"quanto stiamo consumando?"*, con Home Assistant. [Come si collega](#comandare-la-casa). |
| ⏰ **Promemoria** (MARK III) | *"Ricordami alle 18 di stendere"*, *"tra un'ora e mezza"*, *"domani alle 8 e 15"*. |
| 🛒 **Spesa** (MARK III) | *"Crea una lista della spesa"*, *"aggiungi pane e latte alla spesa"*, *"cosa devo comprare?"*, *"cancella la lista della spesa"*. |
| 🖥️ **Pannello web** | Il pannello MARK II: globo dorato, rete dei tuoi appunti, stato di Jarvis, ora, meteo, agenda, avvisi e casa 3D (con Home Assistant). Si apre nel browser, anche come "app" su tablet. |
| 📱 **Jarvis sul telefono** (MARK II) | Pagina per lo smartphone con il globo e i riquadri: avvisi, meteo, agenda, casa (Home Assistant), appunti e servizi, solo quelli che hai. [Come si usa](#jarvis-sul-telefono-mark-ii). |
| 🎨 **Personalizzazione** (MARK II.1) | Nome, voce, colore e personalità del tuo assistente, i tuoi comandi senza programmare ed estensioni per chi programma. [Come si fa](#personalizza-il-tuo-assistente-mark-ii1). |
| 🧠 **Cervello gratuito** | Risposte veloci con **Groq** ([vedi sotto](#il-cervello-groq-con-la-q)), Gemini di riserva. *"Jarvis ragiona"* attiva la modalità di ragionamento approfondito. Ricerca sul web facoltativa (Tavily). |
| 📝 **Appunti** | *"Appunta: …"* salva una nota; *"Cosa ho scritto su …?"* la ritrova per significato, non solo per parole. |
| ✉️ **Posta** | *"Ci sono email importanti?"* riassume la casella Gmail. Ogni mezz'ora Jarvis ti avvisa su Telegram solo delle email che contano (proposte, scadenze, persone che aspettano una risposta). Sola lettura: non tocca mai le tue email. |
| 📱 **Telegram** | Scrivi o manda un vocale a Jarvis da ovunque: ai vocali risponde con un vocale. *"Mandamelo su Telegram"* ti invia l'ultima risposta da copiare. |
| 💠 **HUD sulla scrivania** | Sulla scrivania del Mac (e, in prova, di Windows): pannello blu trasparente (ora, meteo, batteria, servizi, posta), un globo indipendente che cambia colore quando Jarvis ascolta, pensa o parla, finestre a vetro (posta importante, rete degli appunti, conversazione) che si dissolvono quando lavori in un'altra app, e la finestra delle note da copiare. |

---


## La grafica di MARK III

Si apre da sola quando accendi Jarvis. I dati compaiono solo se ci sono: senza casa collegata vedi una casa d'esempio.

| Cosa fai | Cosa succede |
|---|---|
| Scrivi e premi **Invio** | Parli con Jarvis dalla tastiera, senza cliccare da nessuna parte |
| Tocchi il **globo** o **ASCOLTA** | Jarvis ascolta dal microfono |
| Tocchi una **finestra** | Si apre. La sposti trascinandola, la ingrandisci con due dita o **Ctrl + rotella**, la chiudi con la ✕ o lanciandola verso il bordo |
| Le **frecce** accanto alla finestra | La legge ad alta voce, pagina prima, pagina dopo |
| Tieni premuta mezzo secondo una **stanza** e vai su o giù | Cambi i gradi (se hai permesso i comandi) |
| Trascini il punto **CASA** sul tetto | Tutte le stanze insieme, con conferma |
| Doppio tocco sulla **casa** | Si apre nelle stanze (anche sul telefono e nel browser) |
| **F11**, **F2**, **Esc** | Schermo intero, solo il globo, indietro |

<p align="center"><img src="immagini/mark3-casa.jpg" alt="La finestra CASA con temperature, luci e mappa del calore" width="900"></p>

- **La pianta di casa tua**: copia `personalizza/pianta_esempio.txt` in `personalizza/pianta.txt` e scrivi una riga per stanza.
- **YouTube**: `YOUTUBE_CANALE` e una `YOUTUBE_API_KEY` gratuita nel `.env`. Instagram e TikTok non danno questi numeri con una semplice chiave.
- **Preferisci il browser?** `GRAFICA=no` nel `.env`, oppure avvia con `--senza-grafica`. Vedi la stessa grafica in versione web.
- Serve un computer con uno schermo. Su un Raspberry molto vecchio può andare a scatti: lì meglio il browser.

<p align="center"><img src="immagini/mark3-telefono.jpg" alt="MARK III sul telefono: la pagina e la finestra CASA" width="620"></p>

**Sul telefono e sul tablet** apri lo stesso indirizzo di prima ([come](#jarvis-sul-telefono-mark-ii)): i riquadri si toccano e si aprono. La pagina di
MARK II c'è ancora: `/?mark2=1`, o `/telefono?mark2=1`.

### Comandare la casa

1. In **Home Assistant** assegna luci, termostati, sensori e prese alle **aree** (le stanze).
2. Nel `.env`: `HA_URL` e `HA_TOKEN` (il tuo profilo → Sicurezza → «Token di accesso a lunga durata»).
3. Solo se vuoi che Jarvis comandi: `HA_COMANDI=si`. Senza, guarda e basta.

Le regole sono fisse e **non le decide l'intelligenza artificiale**: solo luci e termostati, gradi sempre tra `GRADI_MINIMI` e
`GRADI_MASSIMI` e solo dopo il tuo «sì». Serrature, cancelli e allarmi non li tocca. Dopo ogni comando rilegge la casa e ti dice
com'è andata davvero. Dagli altri dispositivi del Wi-Fi si può guardare ma non comandare: per farlo dal telefono usa Tailscale o Telegram.
**Non è un sistema di sicurezza**: per caldaia e allarmi tieni i comandi originali.

## Jarvis sul telefono (MARK II)

1. Nel file `.env`: `JARVIS_HOST=0.0.0.0` (così il telefono di casa può raggiungere Jarvis; **mai** aprirlo a internet).
2. Sul telefono, collegato allo **stesso Wi-Fi**, apri `http://indirizzo-del-computer:8765` (l'indirizzo lo trovi nelle
   impostazioni di rete del computer, per esempio `192.168.1.20`). Si apre la pagina del telefono; con **Condividi →
   Aggiungi alla schermata Home** diventa un'app.
3. Riquadri facoltativi, nel `.env`:
   - `LAT` e `LON` → **meteo**;
   - `CALENDARIO_ICAL` → **agenda**: Google Calendar → Impostazioni → il tuo calendario → «Indirizzo segreto in formato
     iCal» (più calendari separati da virgole);
   - `HA_URL` e `HA_TOKEN` → **casa**: Home Assistant → il tuo profilo → Sicurezza → «Token di accesso a lunga durata».
4. Ordine e scelta dei riquadri: `personalizza/telefono.txt`.

**Perché sul telefono si scrive e non si parla?** I browser del telefono danno il microfono solo alle pagine protette
(https), e l'indirizzo di casa non lo è. Si detta benissimo con il **microfono della tastiera** del telefono.


## Personalizza il tuo assistente (MARK II.1)

Tutto facoltativo: senza toccare niente resta Jarvis com'è.

**Nel file `.env`**
| Riga | Cosa fa | Esempi |
|---|---|---|
| `NOME_ASSISTENTE=` | Come si chiama: risposte, titolo di pannello, telefono e HUD («F.R.I.D.A.Y.»), parola di risveglio | `Friday`, `Alfred`, `Venerdì` |
| `VOCE=` | La voce (Kokoro, sul tuo computer) | `jarvis` (di base), `maschile`, `femminile`, `inglese`, oppure voci Kokoro come `im_nicola`, `if_sara`, `bm_george`, anche mescolate: `im_nicola:0.6,bm_george:0.4` |
| `VELOCITA_VOCE=` | Più calma o più svelta | da `0.7` a `1.5` (di base `1.1`) |
| `COLORE=` | Il colore di pannello, telefono e HUD della scrivania | `oro`, `rosso`, `verde`, `viola`, `arancione`, `rosa`, `bianco`, oppure `#ff00aa` |

**Nella cartella `personalizza/`** (istruzioni ed esempi dentro i file)
- `personalita.txt`: com'è il tuo assistente, in parole tue: «Dammi del tu e chiamami per nome», «Sei allegro e
  scherzoso», «Rispondi in massimo due frasi»...
- `comandi.txt`: i tuoi comandi **senza programmare**, uno per riga: `buonanotte → Sogni d'oro`,
  `apri youtube → apri youtube.com`, `avvia la calcolatrice → lancia open -a Calculator`.
- `estensioni/`: per chi programma, un file `.py` con una funzione `gestisci(frase)` che risponde (o `None`): viene
  caricato da solo, senza toccare `server.py`. C'è un esempio spento (`_esempio_moneta.py`: togli il `_` per accenderlo).

Dopo una modifica riavvia Jarvis. **Il nome a voce**: «Jarvis» sveglia sempre; il nome nuovo funziona bene se è una
parola che l'orecchio offline conosce (nomi e parole comuni). Con nomi molto rari, a voce usa «Jarvis».

## Come appare

*Immagini di esempio con dati di prova (utente "Mario", meteo di Milano).*

### Il pannello MARK II
Al centro il **globo dorato** (si trascina col dito e, lanciato, continua a girare); a sinistra la rete del **cervello**
(i tuoi appunti: tocca un neurone per leggerlo) e lo stato di Jarvis; a destra ora e riquadri (meteo, agenda, casa,
avvisi: solo quelli che hai, nell'ordine di `personalizza/telefono.txt`). Con Home Assistant c'è anche la **casa 3D**:
una stanza per ogni area, colorata dalla temperatura (blu freddo, oro, arancione caldo), che gira e si trascina. La prima volta parte l'animazione **UPGRADE** (MARK I → MARK II), poi la rivedi con
`/?upgrade=1`; il pannello si apre con `/?mark2=1`. Quello ancora prima c'è ancora: `http://localhost:8765/?classico=1`.

<p align="center"><img src="immagini/mark2-pannello.jpg" alt="Il pannello MARK II: globo dorato, cervello, ora, meteo, agenda, casa e avvisi" width="900"></p>

### Jarvis sul telefono (MARK II)
A sinistra Jarvis com'è, a destra lo stesso personalizzato: `NOME_ASSISTENTE=Friday` e `COLORE=oro`.
I riquadri compaiono solo se hai quello che serve (qui: meteo, agenda e Home Assistant).

<p align="center"><img src="immagini/mark2-telefono.jpg" alt="Jarvis MARK II sul telefono: a sinistra blu, a destra personalizzato come Friday in oro" width="760"></p>

### HUD sulla scrivania
Direttamente sulla scrivania, sopra le altre app: il pannello blu a sinistra, il **globo** al centro, le **finestre a
vetro** a destra (posta importante, rete degli appunti, conversazione) e la **nota** con il testo appena inviato su
Telegram, pronta da copiare.

<img src="immagini/hud-mac.jpg" alt="HUD di Jarvis sul Mac con globo e finestre di vetro" width="900">

Il **globo** cambia colore con quello che fa Jarvis: blu a riposo, oro mentre ascolta, arancio e più grande mentre parla.

<img src="immagini/globo.jpg" alt="Il globo di Jarvis a riposo, in ascolto e mentre parla" width="900">

### Su tablet
Lo stesso pannello, a tutto schermo: aggiungilo alla schermata Home e diventa un'app.

<img src="immagini/mark2-tablet.jpg" alt="Il pannello MARK II su tablet" width="800">

### Su smartphone
La pagina pensata per il telefono: globo in alto, riquadri sotto, si scrive o si detta con la tastiera.

<img src="immagini/mark2-smartphone.jpg" alt="Jarvis MARK II su smartphone" width="300">

### Il pannello classico (MARK I)
La pagina di prima c'è ancora, per chi la preferisce: `http://localhost:8765/?classico=1`.

<img src="immagini/mac.jpg" alt="Il pannello classico di Jarvis nel browser" width="700">

---

## Supporta il progetto 💙

Jarvis è nato e cresce sul mio canale. Se il progetto ti è utile, **supportami iscrivendoti al canale YouTube** e vai
a guardare i miei video: ci trovi molti altri contenuti che possono darti spunti e ispirazione per modificare e far
crescere il tuo Jarvis.

- ▶️ **YouTube**: [youtube.com/@andreabuzzatti](https://www.youtube.com/@andreabuzzatti)
- 📸 **Instagram**: [instagram.com/andreabuzzatti](https://www.instagram.com/andreabuzzatti)
- 🎵 **TikTok**: [tiktok.com/@andreabuzzatti](https://www.tiktok.com/@andreabuzzatti)

---

## Scaricalo, non farlo ricostruire a un'AI

Il modo più semplice e sicuro è **scaricare questo progetto** così com'è (pulsante verde **Code** → **Download ZIP**,
oppure `git clone`). Se chiedi a un'AI di "rifarti Jarvis da zero", ogni volta ti darà istruzioni e codice diversi,
spesso incompleti: perdi tempo e difficilmente ottieni lo stesso risultato. Parti da qui e, se vuoi, fai modificare
all'AI questo progetto ([vedi sotto](#è-tuo-modificalo-come-vuoi)).

## Il cervello: Groq (con la q)

Jarvis pensa con **Groq**, scritto con la **q**: è un servizio che fa girare modelli di intelligenza artificiale molto
velocemente e ha una **chiave gratuita**. Non c'entra niente con *Grok*, l'AI di Elon Musk.

- Non usa **Ollama** e non serve installare un modello di AI sul computer: il cervello lavora su Groq, su internet.
- **Gemini** di Google (anche lui con chiave gratuita) fa da riserva quando Groq non risponde.
- Sul tuo computer girano solo la **voce** (Kokoro) e l'**ascolto** di "Svegliati Jarvis" (Vosk).

È un **sistema misto** per una ragione precisa: io lo faccio girare su un **mini PC economico con processore i3, senza
scheda video**, che non ce la farebbe a far pensare un modello di AI in locale. Così la voce e l'ascolto restano in
casa, mentre il cervello lavora online con piani gratuiti.

### Quanto costa

- **Groq**: piano gratuito, **senza carta di credito**. Ha dei limiti di richieste **al minuto** e **al giorno** (le
  cifre esatte sono sul sito di Groq e cambiano nel tempo): per l'uso di una persona bastano. Quando Groq si ferma,
  subentra **Gemini** come riserva, anche lui con chiave gratuita.
- **Voce, ascolto, pagina web, Telegram**: gratuiti.
- **Claude Code** (se vuoi usarlo per modificare Jarvis) richiede un **abbonamento** a pagamento. Non serve per usare
  Jarvis: tutto il resto è gratuito.

### Perché è veloce anche su un computer economico

La velocità non viene dal computer ma da come è fatto:
- il cervello è **Groq**, che risponde in una frazione di secondo;
- **Gemini** si usa **solo come riserva**, quando Groq non risponde, non insieme a lui;
- la voce **parla a pezzi**: comincia con la prima frase senza aspettare di aver preparato tutta la risposta.

---

## Come avviarlo, passo per passo

### Cosa serve

- Un computer acceso quando vuoi usare Jarvis: **Mac**, **PC Windows 10/11**, oppure un mini PC o un Raspberry Pi 5
  con Linux.
- **Python dalla 3.10 alla 3.13** (consigliato il 3.12; **con il 3.9 non funziona**). Su Windows lo installa da solo
  `AVVIA_JARVIS.bat`; sul Mac `installa.sh` ti dice come averlo se manca.
- Un **microfono** e un **altoparlante** se vuoi parlargli (un vivavoce USB è l'ideale: [vedi i consigli](#microfono-consigli-contro-eco-e-rumori)).
- Almeno una chiave gratuita del cervello: **Groq** o **Gemini** ([vedi sotto](#le-chiavi-tutte-gratuite)).

> ⚠️ **Nota sulla versione Windows**
> Jarvis è nato e lo uso su **Mac** (e su un mini PC Linux). La versione per Windows l'ho preparata **per cortesia**,
> perché in tanti me l'avete chiesta: l'ho fatta **adattare da Claude Code** e **non l'ho testata su un PC Windows vero**: è passata solo una prova
> automatica, senza microfono, casse e schermo. Può darsi che qualcosa non funzioni: la parte più delicata sono
> **voce e microfono**. Se qualcosa non va, puoi chiedere a un'AI di adattartelo al tuo PC.
> È fornita **senza alcuna responsabilità** da parte mia, come il resto del progetto ([vedi "Così com'è"](#così-comè)).

### 🪟 Windows: il modo facile (doppio clic)

Non serve il Terminale.

1. Scarica Jarvis: in alto in questa pagina premi il pulsante verde **Code** → **Download ZIP**.
2. Apri lo ZIP ed **estrai la cartella** dove vuoi, per esempio in Documenti (tasto destro → *Estrai tutto*).
   Non lanciarlo da dentro lo ZIP.
3. Nella cartella fai **doppio clic su `AVVIA_JARVIS.bat`**. La prima volta installa Python se manca, i pacchetti di
   Jarvis, la voce e l'orecchio (circa 400 MB, qualche minuto), poi **ti chiede la chiave del cervello nella finestra**:
   incollala (tasto destro del mouse) e premi Invio. Jarvis la prova e la salva da solo nel file `.env`: niente Blocco
   note, niente file da rinominare.
4. Jarvis si accende e si apre il browser. Per spegnerlo chiudi la finestra nera. **Le volte dopo: di nuovo doppio
   clic su `AVVIA_JARVIS.bat`**, si accende e basta.
5. Facoltativo: con Jarvis acceso, **doppio clic su `avvia_hud.bat`** per il globo e le finestre sulla scrivania.

(`installa.bat` e `avvia.bat` ci sono ancora e funzionano come prima, per chi li usava già.)

Da sapere:
- Se Windows mostra *"Windows ha protetto il PC"*, premi **Ulteriori informazioni** → **Esegui comunque**: succede con
  tutti i file `.bat` scaricati da internet.
- `installa.bat` prova a installare anche **ffmpeg** (serve per i vocali di risposta su Telegram): se non ci riesce,
  Jarvis funziona lo stesso.
- Sui portatili Windows con processore **ARM** (Snapdragon) l'ascolto di "Svegliati Jarvis" non è disponibile:
  il resto funziona. Con processori **Intel** o **AMD** funziona tutto.

### 🪟 Windows: a mano, con i comandi

Il progetto è nato su **Mac** e gira anche su **Linux**: per questo molti comandi che trovi in giro (e più sotto, nella
parte Mac) usano `.venv/bin/...`. **Su Windows quei comandi non funzionano**: la cartella si chiama `.venv\Scripts\` e
le barre vanno al contrario. Ecco gli equivalenti, da incollare uno alla volta nel **Prompt dei comandi** (tasto
Windows → scrivi `cmd` → Invio):

```bat
cd %USERPROFILE%\Documents\jarvis
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python scarica_modelli.py
.venv\Scripts\python configura.py
.venv\Scripts\python avvia.py
```

- La prima riga va adattata se hai messo la cartella altrove (se l'hai scaricata come ZIP potrebbe chiamarsi
  `jarvis-main`).
- `configura.py` crea il file `.env` e ti chiede la chiave del cervello (la prova subito); poi lancia l'ultima riga.
- Per l'HUD sulla scrivania: `.venv\Scripts\pip install -r requirements-hud.txt` e poi, con Jarvis acceso,
  `.venv\Scripts\python avvia.py --hud`.

In alternativa puoi **chiedere a un'AI** (Claude, ChatGPT…) di adattarti un comando a Windows: incollale il comando
che non funziona e scrivile che sei su Windows.

### 🍎 Mac e 🐧 Linux

**Sul Mac, il modo facile:** scarica lo ZIP (**Code → Download ZIP**), aprilo e fai **doppio clic su
`Avvia Jarvis.command`**. La prima volta il Mac dice che non può verificare chi l'ha fatto: premi **Fine**, poi
Impostazioni di Sistema → **Privacy e sicurezza**, scendi fino a «Avvia Jarvis.command è stato bloccato» e premi **Apri comunque**
(sui Mac meno recenti: tasto destro sul file → **Apri**). Installa tutto, ti chiede la chiave e accende Jarvis; le volte dopo lo accende e basta.

**Con il Terminale** (Mac e Linux; sul Mac: Cmd+Spazio → scrivi `Terminale` → Invio), un comando alla volta:

```bash
git clone https://github.com/AndreaBuzzatti/jarvis.git
cd jarvis
./installa.sh
./avvia.sh
```

- `./installa.sh` controlla Python (dalla 3.10 alla 3.13: se hai il 3.9 ti dice come avere il 3.12), installa i
  pacchetti, scarica la voce e l'orecchio (circa 400 MB, una volta sola) e ti chiede la chiave del cervello. Se un
  passaggio non riesce **si ferma e ti dice cosa fare**.
- `./avvia.sh` accende Jarvis e apre la grafica (la pagina nel browser è **http://localhost:8765**), ma solo se si è acceso davvero; se no ti
  dice dove guardare. Per spegnerlo: Ctrl+C nel Terminale. Le volte dopo: `cd jarvis` e poi `./avvia.sh`.
- Per i vocali di Telegram serve `ffmpeg`: `brew install ffmpeg` sul Mac, `sudo apt install ffmpeg` su Linux.
  Su Linux, per il microfono, serve anche `sudo apt install libportaudio2`.

### Le chiavi (tutte gratuite)

Si scrivono nel file `.env`, che resta solo sul tuo computer.

| Chiave | Dove si prende | Serve per |
|---|---|---|
| `GROQ_API_KEY` | [console.groq.com/keys](https://console.groq.com/keys) | il cervello veloce, i vocali di Telegram |
| `GEMINI_API_KEY` | [aistudio.google.com/apikey](https://aistudio.google.com/apikey) | cervello di riserva, appunti per significato, voce di riserva |
| `TAVILY_API_KEY` | [app.tavily.com](https://app.tavily.com) | ricerca sul web (facoltativa) |

Basta una delle prime due; con entrambe Jarvis è più affidabile.

### 🔐 Le tue chiavi sono solo tue

- Ognuno usa **le proprie chiavi**, create con il proprio account: nel progetto non ce n'è nessuna.
- Le chiavi vanno **solo** nel file `.env` sul tuo computer. È un file privato: **non condividerlo mai con nessuno**,
  non incollarlo in una chat (nemmeno con un'AI), non mandarlo per email e non caricarlo su GitHub
  (questo progetto lo esclude già da solo).
- Attento anche agli screenshot e ai video: non inquadrare mai il file `.env` aperto.
- Se una chiave finisce per sbaglio in mano ad altri, **cancellala** dal sito dove l'hai creata e creane una nuova.

### Telegram (facoltativo)

1. In Telegram scrivi a **@BotFather** → `/newbot` → scegli un nome. Ti dà il **token**: mettilo in `TELEGRAM_BOT_TOKEN`.
2. Scrivi un messaggio qualsiasi al tuo nuovo bot.
3. Per la **chat ID**, il modo più facile: in Telegram scrivi a **@userinfobot**, che ti risponde con il tuo numero
   (`Id`). Quel numero va in `TELEGRAM_CHAT_ID`.
   In alternativa apri nel browser `https://api.telegram.org/bot<IL-TUO-TOKEN>/getUpdates` e cerca
   `"chat":{"id":123456789`.

Telegram è **del tutto facoltativo**: senza, Jarvis funziona lo stesso con la voce e la pagina web. All'accensione
vedrai *"Telegram: non configurato (facoltativo)"*: è normale, non è un errore.

Jarvis risponde **solo** a quella chat.

### Posta Gmail (facoltativa)

1. Sul tuo account Google attiva la **verifica in due passaggi**.
2. Vai su [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords) e crea una
   **password per le app** (16 lettere).
3. Mettila in `GMAIL_PASSWORD_APP` e il tuo indirizzo in `GMAIL_INDIRIZZO`. In `EMAIL_ESCLUDI` puoi elencare i mittenti
   da ignorare (banche, negozi…).

### L'HUD sulla scrivania (facoltativo)

Sul Mac (comandi per Mac e Linux), con Jarvis già acceso (`./avvia.sh`), in un'altra finestra del Terminale:

```bash
cd jarvis
.venv/bin/pip install -r requirements-hud.txt
./avvia_hud.sh
```

Su Windows: doppio clic su `avvia_hud.bat`.

Le finestre si trascinano e ricordano la posizione. Il tasto **FINESTRE** sotto il globo passa da *auto* (si
dissolvono quando lavori in un'altra app) a *sempre* a *nascoste*. Se Jarvis gira su un altro computer di casa, scrivi
il suo indirizzo in un file `server_jarvis.txt` (per esempio `http://192.168.1.50:8765`).

### Dallo smartphone

Jarvis resta acceso sul computer; il telefono serve solo per aprire la sua pagina.

Nel `.env` metti `JARVIS_HOST=0.0.0.0` e riavvia. Dallo smartphone, sulla stessa rete Wi‑Fi, apri
`http://<indirizzo-del-computer>:8765` e aggiungi la pagina alla schermata Home: diventa un'app.
La chat e la voce di Jarvis funzionano subito; per parlargli **dal microfono dello smartphone** il browser vuole una
connessione sicura (HTTPS), quindi da fuori casa usa Telegram.

> ⚠️ Non aprire mai Jarvis direttamente a internet (port forwarding): legge la tua posta e i tuoi appunti.
> Per usarlo da fuori casa c'è Telegram, oppure una rete privata come Tailscale.

---

## Microfono: consigli contro eco e rumori

Quasi tutti i problemi di voce dipendono dal microfono, non da Jarvis. Prima di tutto:

1. **Dai il permesso al microfono.**
   - Mac: *Impostazioni di Sistema → Privacy e sicurezza → Microfono* e attiva il **Terminale** (o l'app da cui
     lanci Jarvis).
   - Windows: *Impostazioni → Privacy e sicurezza → Microfono* e attiva **Consenti alle app desktop di accedere al
     microfono**.
2. **Scegli il dispositivo giusto.** Jarvis usa il microfono e l'altoparlante **predefiniti** del computer. Se non ti
   sente (o non lo senti), usa **`PROVA_AUDIO`**: su Windows doppio clic su `PROVA_AUDIO.bat`, su Mac e Linux
   `.venv/bin/python prova_audio.py`. Ti mostra l'elenco dei dispositivi con un numero, registra 3 secondi e te li fa
   riascoltare. Poi scrivi il numero giusto nel file `.env`, per esempio `MICROFONO=3` e `ALTOPARLANTE=5` (va bene
   anche una parte del nome, come `MICROFONO=USB`), e riavvia Jarvis. Se il microfono è bloccato o manda solo silenzio,
   Jarvis ora lo dice anche nella finestra di avvio.
3. **Un solo microfono per dispositivo.** Se il computer ha più microfoni (quello interno, la webcam, le cuffie…),
   scegline uno e scollega o disattiva gli altri. E non far ascoltare due dispositivi nella stessa stanza: risponderebbero
   in due o si sentirebbero a vicenda.
4. **Preferisci un vivavoce con cancellazione dell'eco**, per esempio un **Anker PowerConf**: microfono e altoparlante
   nello stesso apparecchio, che toglie da solo la voce di Jarvis da quello che sente. È la soluzione che funziona meglio.
5. **Spegni il microfono mentre Jarvis parla** se usi casse e microfono separati (o le casse sono molto alte): altrimenti
   il microfono riascolta la voce di Jarvis e può confondersi. In alternativa usa le cuffie.

**Jarvis risponde sempre la stessa cosa** (per esempio il meteo) **o risponde da solo?** Quasi sempre è l'eco: il
microfono riascolta la voce di Jarvis e la scambia per una tua domanda. Usa le cuffie o un vivavoce con cancellazione
dell'eco. Nel file `server.log` ogni domanda ricevuta è scritta dopo "Domanda:": lì vedi cosa ha sentito davvero.

Per controllare cosa sente Jarvis, prova l'ascolto senza risposte: `python ascolta_sveglia.py --prova` (su Windows
`.venv\Scripts\python ascolta_sveglia.py --prova`) stampa sullo schermo quello che capisce.

---

## Come si parla con Jarvis

- **"Svegliati Jarvis"** / **"Jarvis, sei sveglio?"** → si mette in ascolto. Poi parla normalmente.
- **"Svegliati Jarvis, sono a casa"** → bentornato con il meteo.
- **"Grazie Jarvis"**, **"basta così"**, **"torna in standby"** → torna ad aspettare.
- **"Jarvis ragiona"** → ragionamento approfondito; **"rapido"** per tornare normale.
- **"Appunta: …"**, **"Cosa ho scritto su …?"**
- **"Ricordami tra 20 minuti di …"**, **"Ricordami domani alle 9 di …"**, **"Quali promemoria ho?"**
- **"Accendi la luce in studio"**, **"Metti il soggiorno a 21 gradi"** (poi **"sì"**), **"Che temperatura c'è in casa?"**, **"Quanto stiamo consumando?"**
- **"Dobbiamo fare un video"**, **"Facciamo una grafica"**, **"Torna normale"**
- **"Ci sono email importanti?"**, **"Riassumimi la posta"**
- **"Mandamelo su Telegram"**, **"Scrivimi su Telegram una lista della spesa"**
- **"Cerca le notizie su …"** (con Tavily)

## È tuo: modificalo come vuoi

Il codice è **aperto**: puoi leggerlo, cambiarlo e aggiungere quello che ti serve. Non serve essere programmatori:
puoi farti aiutare da **Claude Code** o da un'altra AI. Qualche consiglio:

- apri la cartella di Jarvis con l'AI e chiedi **una funzione alla volta** (per esempio "aggiungi il comando *che ore
  sono a Tokyo*"), poi provala prima di chiedere la successiva;
- prima di modifiche grandi tieni una **copia della cartella** funzionante, così puoi sempre tornare indietro;
- non dare mai all'AI il contenuto del file `.env` ([vedi sopra](#-le-tue-chiavi-sono-solo-tue)).

## Avvio automatico (Linux)

Nella cartella `servizi/` ci sono i servizi systemd. Copiali e attivali per il tuo utente:

```bash
mkdir -p ~/.config/systemd/user
cp servizi/*.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now jarvis-server jarvis-telegram jarvis-posta jarvis-sveglia
sudo loginctl enable-linger $USER     # così partono anche senza fare login
```

I servizi si aspettano il progetto in `~/jarvis`: se è altrove, modifica le righe `WorkingDirectory` ed `ExecStart`.

## Come è fatto

| File | Cosa fa |
|---|---|
| `server.py` | il cuore: cervello, posta, Telegram, voce e la pagina web (porta 8765) |
| `ascolta_sveglia.py` | l'orecchio: ascolta il microfono offline e parla con l'altoparlante |
| `telegram_bot.py` | il bot Telegram (testo e vocali) |
| `controlla_posta.py` | il controllo periodico della posta con avviso su Telegram |
| `cervello.py` | gli appunti: ricerca per significato e rete disegnata nella pagina |
| `voce_locale.py` | la voce Kokoro (miscela di due voci, una italiana) |
| `interfaccia/` | la grafica di MARK III (`jarvis_mark3.py`), le finestre, la casa 3D, lo sfondo |
| `mark3.py`, `casa.py` | promemoria, modalità, YouTube, dati delle finestre · la casa: lettura, comandi, consumi |
| `accesso.py` | chi può dare ordini a Jarvis |
| `prove/` | prove automatiche con una casa finta: `python prove/prova_mark3.py`, `python prove/prova_grafica.py` |
| `web/mark3.html`, `web/mark3.js` | MARK III per telefono, tablet e browser |
| `web/mark2.html` | il pannello MARK II (globo `globo.js`, cervello `nucleo.js`, casa 3D `casa3d.js`, suono dell'upgrade `suoni.js`) |
| `web/telefono.html`, `telefono.py` | la pagina del telefono e i suoi riquadri |
| `personalizzazione.py`, `web/personale.js`, `personalizza/` | nome, voce, colore, personalità, comandi ed estensioni |
| `importa.py` | porta impostazioni, appunti e voce dal Jarvis di prima |
| `web/index.html` | il pannello classico (MARK I) |
| `jarvis_hud.py`, `jarvis_nucleo.py`, `jarvis_finestre.py`, `jarvis_note.py` | l'HUD per Mac e Windows: pannello, globo, finestre a vetro, note |
| `impostazioni.py` | legge il file `.env` |
| `piattaforma.py` | le differenze tra Mac, Windows e Linux (audio, voce di riserva, batteria, app in primo piano) |
| `AVVIA_JARVIS.bat` / `Avvia Jarvis.command` | **il file da aprire** (Windows / Mac): installa la prima volta, poi accende |
| `installa.bat`, `installa.sh` | installazione su Windows / Mac e Linux (controllano la versione di Python) |
| `avvia.py`, `avvia.bat`, `avvia.sh`, `avvia_hud.bat` | accensione (controlla le chiavi e dice se qualcosa non va) |
| `configura.py` | configurazione guidata: crea il `.env`, chiede la chiave del cervello e la prova |
| `chiavi.py` | prova le chiavi di Groq e Gemini |
| `prova_audio.py`, `PROVA_AUDIO.bat` | prova di microfono e altoparlanti, con l'elenco dei dispositivi |
| `scarica_modelli.py` | scarica la voce Kokoro e il modello Vosk (su ogni sistema) |

## Privacy

- La voce e l'ascolto della parola di risveglio girano sul tuo computer.
- Jarvis risponde solo alle sue pagine: gli ordini che arrivano di nascosto da altri siti vengono respinti.
- Il testo delle domande va al servizio del cervello che configuri (Groq e/o Gemini) secondo le loro condizioni.
- Le email e gli appunti vengono mandati al cervello solo quando li chiedi, e mai a Groq insieme alla cronologia.
- Chiavi, appunti e copie della voce restano nella cartella del progetto e sono esclusi da Git (`.gitignore`).

## Così com'è

Jarvis MARK III è fornito **così com'è**, gratuitamente, **senza garanzie e senza assistenza**: lo condivido come punto di
partenza, ma non posso aiutare a installarlo o a risolvere i problemi di ciascuno. Se trovi un errore puoi segnalarlo
nella scheda *Issues* di questa pagina (senza mai incollare le tue chiavi), senza garanzia di risposta.
Usandolo, ti assumi la responsabilità di come lo usi e dei servizi che colleghi.

## Ringraziamenti

[Kokoro](https://github.com/thewh1teagle/kokoro-onnx) (voce) · [Vosk](https://alphacephei.com/vosk/) (ascolto) ·
[Groq](https://groq.com) e [Gemini](https://ai.google.dev) (cervello) · [Tavily](https://tavily.com) (ricerca) ·
[Open-Meteo](https://open-meteo.com) (meteo) · font [Orbitron](https://fonts.google.com/specimen/Orbitron) (OFL) ·
[Qt per Python](https://doc.qt.io/qtforpython/) (grafica, LGPL).

Jarvis è un progetto amatoriale non collegato a Marvel o Disney.

## Licenza

[MIT](LICENSE): usalo, modificalo e condividilo liberamente.

## Offrimi un caffè

Jarvis base è gratis e lo resterà. Se ti è stato utile e ti va di supportare il progetto, puoi [offrirmi un caffè qui](https://ko-fi.com/andreabuzzatti). Non è obbligatorio, e grazie comunque 🙏

---

## Aggiornamenti precedenti

> 🆕 **MARK II – 20 dicembre 2026: Jarvis sul telefono, per tutti, e tutto personalizzabile.**
> - ✨ **Pannello nuovo**: globo dorato, cervello, riquadri e animazione **UPGRADE** la prima volta che lo apri.
> - 🎨 **Il TUO assistente**: scegli **nome** (es. «Friday»), **voce**, **colore** e **personalità**, e aggiungi i tuoi
>   **comandi senza programmare** ([come](#personalizza-il-tuo-assistente-mark-ii1)).
> - **Una pagina nuova per lo smartphone** (`/telefono`): in alto il globo di Jarvis (tocchi e scrivi, o detti con il
>   microfono della tastiera), sotto dei riquadri che **compaiono solo se hai quello che serve**:
>   **avvisi**, **meteo** (con `LAT` e `LON`), **agenda** di oggi e domani (con l'indirizzo iCal del tuo calendario),
>   **casa** (se hai Home Assistant: stanze con gradi, umidità e CO₂, chi c'è, luci accese, finestre aperte),
>   **appunti** e **servizi**. Senza sensori in casa va benissimo lo stesso: vedi solo i riquadri che ti servono.
> - Dal telefono la pagina si apre **da sola**: basta l'indirizzo di sempre. Il tasto «pannello» riporta a quella completa.
> - **Scegli tu** quali riquadri vedere e in che ordine: file `personalizza/telefono.txt`.
> - **Home Assistant in sola lettura**: Jarvis legge le tue *aree* (niente da configurare stanza per stanza) e non
>   comanda nessun dispositivo.
> - **Voce di riserva corretta**: chi non aveva la voce Kokoro sentiva Jarvis leggere ad alta voce delle istruzioni in
>   inglese («audio profile… language Italian…»). Sparite.

> 🆕 **Aggiornamento dell'11 dicembre 2026: grazie alle vostre segnalazioni!**
> Molti di voi lo hanno provato, soprattutto su Windows, e mi avete scritto cosa non andava. Oggi ho caricato le correzioni:
> - **Windows, voce e risveglio più veloci**: ogni scambio tra l'orecchio e Jarvis perdeva circa 2 secondi (risposte a
>   scatti, "Svegliati Jarvis" lento). Corretto e misurato.
> - **Un solo file da aprire**: su Windows **`AVVIA_JARVIS.bat`**, sul Mac **`Avvia Jarvis.command`**. La prima volta
>   installa tutto e ti chiede la chiave, poi accende Jarvis.
> - **Niente più file `.env` da creare o rinominare a mano**: Jarvis lo prepara da solo (sistema anche il `.env.txt` del
>   Blocco note), ti chiede la chiave nella finestra e la prova subito.
> - **Chiave sbagliata?** Ora Jarvis lo dice chiaramente, all'accensione e nelle risposte.
> - **La finestra non si chiude più di colpo** quando c'è un errore: resta aperta con il messaggio.
> - **Microfono e altoparlanti**: si possono scegliere, e c'è **`PROVA_AUDIO`** per provarli
>   ([vedi sotto](#microfono-consigli-contro-eco-e-rumori)).
> - **Mac e Linux**: nuovo `installa.sh`, che controlla la versione di Python (3.10–3.13) e si ferma con un messaggio
>   chiaro se qualcosa non va, invece di dire comunque di aprire la pagina.
> - Telegram e posta compaiono come "non configurato (facoltativo)", non più come errori.
> - **Voce più chiara**: orari, euro, gradi, percentuali e sigle detti a parole (non più "km barra H" o
>   "freccia destra"), e le parole inglesi e le marche pronunciate in inglese invece che all'italiana.
>
> Se avevi già scaricato Jarvis: riscaricalo (**Code → Download ZIP**) e copia nella nuova cartella il tuo file `.env`.
