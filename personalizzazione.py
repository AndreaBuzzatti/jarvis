"""MARK II.1 – il TUO assistente: nome, voce, colore, personalità, comandi ed estensioni (tutto facoltativo).

Nel file .env:
  NOME_ASSISTENTE=Friday      come si chiama (risposte, pagina, parola di risveglio). Vuoto = Jarvis
  VOCE=femminile              jarvis (di base), maschile, femminile, inglese, oppure voci Kokoro: im_nicola, if_sara,
                              bm_george... anche mescolate: im_nicola:0.6,bm_george:0.4
  VELOCITA_VOCE=1.1           da 0.7 (calma) a 1.5 (svelta)
  COLORE=oro                  blu, oro, rosso, verde, viola, arancione, rosa, bianco, oppure #rrggbb
Nella cartella personalizza/:
  personalita.txt             com'è il tuo assistente, in parole semplici (tono, tu o lei, risposte brevi...)
  comandi.txt                 frase → risposta / apri sito / lancia programma, senza programmare
  estensioni/*.py             per chi programma: una funzione gestisci(frase) che risponde (o None)
Questo modulo non si ferma mai: se qualcosa non va, Jarvis resta com'è.
"""
import importlib.util
import re
import shlex
import subprocess
import unicodedata
import webbrowser
from pathlib import Path

CARTELLA = Path(__file__).resolve().parent
PERSONALIZZA = CARTELLA / "personalizza"
COLORI = {"blu": "#2ea8ff", "azzurro": "#2ea8ff", "oro": "#e0a030", "giallo": "#ffd23f", "rosso": "#ff3b3b",
          "verde": "#35f2a0", "viola": "#a77bff", "arancione": "#ff8a1f", "rosa": "#ff6fb5", "bianco": "#dfefff"}
VOCI = {"jarvis": [("im_nicola", 0.6), ("bm_george", 0.4)], "maschile": [("im_nicola", 1.0)],
        "femminile": [("if_sara", 1.0)], "inglese": [("bm_george", 1.0)]}


def _env():
    """Il .env letto qui, senza fermare niente (lo usa anche la voce, che parte prima del resto)."""
    valori = {}
    try:
        dati = (CARTELLA / ".env").read_bytes()
        testo = dati.decode("utf-16") if dati[:2] in (b"\xff\xfe", b"\xfe\xff") else dati.decode("utf-8-sig", "replace")
    except OSError:
        return valori
    for riga in testo.splitlines():
        riga = riga.strip()
        if "=" in riga and not riga.startswith("#"):
            k, v = riga.split("=", 1)
            valori[k.strip()] = v.split(" #", 1)[0].split("\t#", 1)[0].strip().strip('"').strip("'")
    return valori


ENV = _env()


def nome():
    """Il nome dell'assistente: NOME_ASSISTENTE, se no Jarvis."""
    n = re.sub(r"[^\w\s'-]", "", ENV.get("NOME_ASSISTENTE", "")).strip()
    return n[:30] or "Jarvis"


def sigla():
    """«F.R.I.D.A.Y.» per i titoli, come J.A.R.V.I.S."""
    lettere = [c for c in nome().upper() if c.isalnum()]
    return ".".join(lettere) + "." if lettere else "J.A.R.V.I.S."


def colore():
    c = ENV.get("COLORE", "").strip().lower()
    if re.fullmatch(r"#?[0-9a-f]{6}", c):
        return "#" + c.lstrip("#")
    return COLORI.get(c, COLORI["blu"])


def rgb_hud():
    """Il colore dell'HUD del Mac (Qt): senza COLORE resta il suo blu di sempre (90, 190, 255)."""
    if not ENV.get("COLORE", "").strip():
        return (90, 190, 255)
    h = colore().lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def miscela():
    """La voce Kokoro: [(voce, peso)]."""
    v = ENV.get("VOCE", "").strip().lower()
    if not v or v in VOCI:
        return VOCI.get(v or "jarvis")
    fuori = []
    for pezzo in v.split(","):
        nome_voce, _, peso = pezzo.strip().partition(":")
        if re.fullmatch(r"[a-z]{2}_[a-z]+", nome_voce):
            try:
                fuori.append((nome_voce, float(peso) if peso else 1.0))
            except ValueError:
                pass
    totale = sum(p for _, p in fuori)
    return [(n, p / totale) for n, p in fuori] if fuori and totale > 0 else VOCI["jarvis"]


def velocita():
    try:
        return min(1.5, max(0.7, float(ENV.get("VELOCITA_VOCE", "1.1").replace(",", "."))))
    except ValueError:
        return 1.1


def firma_voce():
    """Cambia quando cambia la voce: così le frasi già pronte in cache_voce non restano con la voce vecchia."""
    return ",".join(f"{n}:{p:.2f}" for n, p in miscela()) + f"@{velocita():.2f}"


def personalita():
    """personalizza/personalita.txt senza le righe di commento (#), al massimo 1500 caratteri."""
    try:
        righe = (PERSONALIZZA / "personalita.txt").read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return ""
    return "\n".join(r for r in righe if not r.lstrip().startswith("#")).strip()[:1500]


# ------------------------------------------------------------------------------------------ comandi ---
def _norm(t):
    t = unicodedata.normalize("NFKD", t.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def _senza_nome(t):
    n = _norm(nome())
    t = _norm(t)
    for prima in (n, "jarvis", "ehi " + n, "hey " + n, "ciao " + n):
        if t.startswith(prima + " "):
            return t[len(prima) + 1:]
    return t


def comandi():
    """Le righe di personalizza/comandi.txt: [(frase normalizzata, azione)]."""
    try:
        righe = (PERSONALIZZA / "comandi.txt").read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return []
    fuori = []
    for r in righe:
        if r.lstrip().startswith("#"):
            continue
        m = re.match(r"\s*(.+?)\s*(?:→|->|=>)\s*(.+?)\s*$", r)
        if m and _norm(m.group(1)):
            fuori.append((_norm(m.group(1)), m.group(2)))
    return fuori


def _esegui(azione):
    """apri <sito> / lancia <programma> / altrimenti è la risposta da dire."""
    m = re.match(r"(?i)apri\s+(\S+)$", azione)
    if m:
        sito = m.group(1) if re.match(r"https?://", m.group(1)) else "https://" + m.group(1)
        webbrowser.open(sito)
        return "Fatto, ho aperto " + re.sub(r"^https?://(www\.)?", "", sito).split("/")[0] + "."
    m = re.match(r"(?i)lancia\s+(.+)$", azione)
    if m:
        try:
            subprocess.Popen(shlex.split(m.group(1)))
            return "Fatto."
        except Exception as e:
            print("Comando personale non riuscito:", str(e)[:100], flush=True)
            return "Non sono riuscito ad avviarlo: controlli il comando in personalizza/comandi.txt."
    return azione


def comando_personale(messaggio):
    """Se la frase è uno dei TUOI comandi, la risposta; se no None. Frase uguale, o che comincia così."""
    detta = _senza_nome(messaggio)
    for frase, azione in comandi():
        if detta == frase or (len(frase.split()) >= 2 and detta.startswith(frase + " ")):
            print("Comando personale:", frase, flush=True)
            return _esegui(azione)
    return None


# ---------------------------------------------------------------------------------------- estensioni ---
_estensioni = None


def estensioni():
    global _estensioni
    if _estensioni is None:
        _estensioni = []
        for f in sorted((PERSONALIZZA / "estensioni").glob("[!_]*.py")):      # "_esempio.py" = spenta
            try:
                spec = importlib.util.spec_from_file_location("estensione_" + f.stem, f)
                modulo = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(modulo)
                if callable(getattr(modulo, "gestisci", None)):
                    _estensioni.append((f.stem, modulo.gestisci))
                    print("Estensione caricata:", f.name, flush=True)
            except Exception as e:
                print("Estensione", f.name, "non caricata:", str(e)[:150], flush=True)
    return _estensioni


def gestisci(messaggio):
    """Prima i comandi personali, poi le estensioni. None = ci pensa il cervello come sempre."""
    risposta = comando_personale(messaggio)
    if risposta is not None:
        return risposta
    for nome_est, funzione in estensioni():
        try:
            r = funzione(messaggio)
            if r:
                return str(r)
        except Exception as e:
            print("Estensione", nome_est, "in errore:", str(e)[:150], flush=True)
    return None
