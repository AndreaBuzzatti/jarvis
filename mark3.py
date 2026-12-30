"""MARK III – quello che la grafica nuova mostra e capisce in più: promemoria, modalità, YouTube e i dati delle finestre.

Ogni finestra compare solo se c'è di che riempirla. Il server la chiama così:
  gestisci(frase)   la risposta a promemoria e modalità, o None
  finestre(...)     tutto quello che la grafica disegna (GET /finestre)
  avvia(parla)      i lavori in sottofondo: promemoria scaduti e consumi
"""
import json
import re
import threading
import time
import unicodedata
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

import casa
import personalizzazione as personale
import telefono
from impostazioni import CARTELLA, env, titolo

FILE_PROMEMORIA = CARTELLA / "promemoria.json"
FILE_YOUTUBE = CARTELLA / "youtube_oggi.json"
FILE_MODO = CARTELLA / "modalita.txt"
FILE_PIANTA = CARTELLA / "personalizza" / "pianta.txt"
_lucchetto = threading.RLock()


def _leggi(file, base):
    try:
        return json.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return base


def _scrivi(file, dati):
    nuovo = file.with_name(file.name + ".nuovo")
    nuovo.write_text(json.dumps(dati, ensure_ascii=False), encoding="utf-8")
    nuovo.replace(file)


# ---------------------------------------------------------------------------------------- promemoria ---
NUMERI = {"un": 1, "uno": 1, "una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10,
          "quindici": 15, "venti": 20, "trenta": 30, "quaranta": 40, "quarantacinque": 45, "cinquanta": 50}
UNITA = {"second": 1, "minut": 60, "or": 3600, "giorn": 86400}
SETTIMANA = ["lunedi", "martedi", "mercoledi", "giovedi", "venerdi", "sabato", "domenica"]
TRA = re.compile(r"\btra (mezz ?ora|un quarto d ora|(\w+) (second|minut|or|giorn)[oiae])\b(?: e (mezza|mezzo))?")
ALLE = re.compile(r"\b(?:alle|all|per le) (?:ore )?(\d{1,2})(?:[ :.](\d{2})| e (mezza|un quarto|(?:\d{1,2}|\w+)))?\b(?: (di )?(domani|stasera|sera|pomeriggio|mattina))?")


def _quando(f, adesso):
    """(istante, frase senza la parte dell'ora) oppure (None, frase)."""
    m = TRA.search(f)
    if m:
        if m.group(1).startswith("mezz"):
            secondi = 1800
        elif m.group(1).startswith("un quarto"):
            secondi = 900
        else:
            n = int(m.group(2)) if m.group(2).isdigit() else NUMERI.get(m.group(2))
            if not n:
                return None, f
            secondi = n * UNITA[m.group(3)] + (UNITA[m.group(3)] // 2 if m.group(4) else 0)
        return adesso + secondi, f[:m.start()] + " " + f[m.end():]
    m = ALLE.search(f)
    if m:
        ora, minuti = int(m.group(1)), 0
        if m.group(2):
            minuti = int(m.group(2))
        elif m.group(3):
            minuti = {"mezza": 30, "un quarto": 15}.get(m.group(3)) or (int(m.group(3)) if m.group(3).isdigit() else NUMERI.get(m.group(3), 0))
        if ora > 23 or minuti > 59:
            return None, f
        if (m.group(5) in ("stasera", "sera", "pomeriggio") or re.search(r"\b(stasera|stanotte|di sera|di pomeriggio|domani sera)\b", f)) and ora < 12:
            ora += 12
        t = list(time.localtime(adesso))
        t[3:6], t[8] = [ora, minuti, 0], -1
        quando = time.mktime(tuple(t))
        giorno = next((i for i, g in enumerate(SETTIMANA) if re.search(rf"\b{g}\b", f)), None)
        avanti = 0
        if re.search(r"\bdopodomani\b", f):
            avanti = 2
        elif giorno is not None:
            avanti = (giorno - t[6]) % 7 or (7 if quando <= adesso else 0)
        elif re.search(r"\bdomani\b", f) or quando <= adesso:
            avanti = 1
        if avanti:
            t[2] += avanti
            quando = time.mktime(tuple(t))
        return quando, re.sub(r"\b(dopodomani|domani|stasera|stanotte|prossim[oa]|" + "|".join(SETTIMANA) + r")\b", " ", f[:m.start()] + " " + f[m.end():])
    return None, f


def _come_detto(pulita, originale):
    """«chiamare l idraulico» → «chiamare l'idraulico»: riprende apostrofi, accenti e maiuscole dalla frase vera."""
    piatta = "".join(unicodedata.normalize("NFKD", c)[0] for c in originale).lower()
    m = re.search(r"\b" + r"[^a-z0-9]+".join(map(re.escape, pulita.split())) + r"\b", piatta)
    return originale[m.start():m.end()] if m else pulita


def promemoria(messaggio, adesso=None):
    adesso = adesso or time.time()
    f = personale._senza_nome(messaggio)
    if re.search(r"\b(che|quali|leggimi i|i miei) (miei )?promemoria\b", f):
        lista = sorted(_leggi(FILE_PROMEMORIA, []), key=lambda p: p["t"])
        if not lista:
            return f"Nessun promemoria, {titolo()}."
        return "I promemoria: " + "; ".join(f"{_a_voce(p['t'], adesso)}, {p['cosa']}" for p in lista[:6]) + "."
    if re.search(r"\b(cancella|togli|elimina) (tutti )?i promemoria\b", f):
        with _lucchetto:
            _scrivi(FILE_PROMEMORIA, [])
        return "Promemoria cancellati."
    if not re.search(r"\b(ricordami|ricordamelo|avvisami|avvertimi)\b", f):
        return None
    quando, resto = _quando(f, adesso)
    if quando is None:
        if re.match(r"(ricordami (di|che|alle|tra|domani)|avvisami (alle|tra|quando))\b", f):       # se no il cervello direbbe «certo» senza farlo
            return f"Quando, {titolo()}? Per esempio: tra venti minuti, oppure domani alle 9."
        return None
    cosa = re.sub(r"\b(ricordami|ricordamelo|avvisami|avvertimi)\b", " ", resto)
    cosa = re.sub(r"^\s*(di|che|del|della|dell|per)\b", " ", " ".join(cosa.split())).strip()
    cosa = _come_detto(cosa, messaggio) if cosa else "il promemoria che mi ha chiesto"
    with _lucchetto:
        _scrivi(FILE_PROMEMORIA, _leggi(FILE_PROMEMORIA, []) + [{"t": quando, "cosa": cosa[:160]}])
    return f"Va bene, {titolo()}. {_a_voce(quando, adesso).capitalize()} glielo ricordo."


def _a_voce(t, adesso):
    ora, giorno = time.strftime("alle %H:%M", time.localtime(t)), time.localtime(t)[:3]
    if giorno == time.localtime(adesso)[:3]:
        return ora
    if giorno == time.localtime(adesso + 86400)[:3]:
        return "domani " + ora
    return time.strftime("il %d/%m ", time.localtime(t)) + ora


def scaduti(adesso=None):
    """Toglie dalla lista quelli arrivati e li restituisce."""
    adesso = adesso or time.time()
    with _lucchetto:
        lista = _leggi(FILE_PROMEMORIA, [])
        arrivati = [p for p in lista if p["t"] <= adesso]
        if arrivati:
            _scrivi(FILE_PROMEMORIA, [p for p in lista if p["t"] > adesso])
    return arrivati


# ----------------------------------------------------------------------------------------- modalità ---
MODI = {
    "assistente": ("ASSISTENTE", "#2ea8ff", "di' «torna normale»", ""),
    "ragionamento": ("RAGIONAMENTO", "#ffb35c", "di' «ragioniamo»", ""),        # ha già le sue istruzioni nel server
    "video": ("VIDEO", "#ff5b5b", "di' «dobbiamo fare un video»",
              "Ora sei in modalità video: aiuti con idee, titoli, scalette, copertine e descrizioni. Parti da cosa interessa a chi guarda, "
              "proponi poche strade chiare e chiedi una cosa alla volta."),
    "grafica": ("GRAFICA", "#b48cff", "di' «facciamo una grafica»",
                "Ora sei in modalità grafica: aiuti con copertine, loghi e immagini. Descrivi composizione, colori e testi di al massimo "
                "quattro parole, e scrivi richieste pronte da dare a un programma che genera immagini. Non dire di averle create tu."),
}
_modo = {"nome": "assistente", "n": 0}
try:
    if FILE_MODO.read_text(encoding="utf-8").strip() in ("video", "grafica"):       # resta dopo un riavvio
        _modo["nome"] = FILE_MODO.read_text(encoding="utf-8").strip()
except OSError:
    pass


def imposta_modo(nome):
    if nome in MODI and nome != _modo["nome"]:
        _modo.update(nome=nome, n=_modo["n"] + 1)
        FILE_MODO.write_text(nome, encoding="utf-8")


def istruzioni():
    testo = MODI[_modo["nome"]][3]
    return "\n\n" + testo if testo else ""


def modo(ragionando=False):
    nome = "ragionamento" if ragionando else _modo["nome"]
    return {"modo": nome, "nome": MODI[nome][0], "colore": MODI[nome][1],
            "tutti": [{"id": k, "nome": v[0], "colore": v[1], "frase": v[2]} for k, v in MODI.items()]}


def modalita(messaggio):
    f = personale._senza_nome(messaggio)
    if re.fullmatch(r"(dobbiamo |facciamo |voglio )?(fare )?un video|modalita video", f):
        imposta_modo("video")
        return f"Modalità video, {titolo()}. Di cosa parliamo?"
    if re.fullmatch(r"(dobbiamo |facciamo |voglio )?(fare )?una (grafica|copertina)|modalita grafica", f):
        imposta_modo("grafica")
        return f"Modalità grafica, {titolo()}. Mi dica che cosa ha in mente."
    if _modo["nome"] != "assistente" and re.fullmatch(r"torna (alla )?(normale|normalita)|modalita (normale|assistente)|torna assistente", f):
        imposta_modo("assistente")
        return f"Torno in modalità normale, {titolo()}."
    return None


def gestisci(messaggio, puo_comandare=True):
    for funzione in (lambda m: casa.gestisci(m, puo_comandare), promemoria, modalita):
        try:
            risposta = funzione(messaggio)
        except Exception as e:
            print("MARK III, comando non riuscito:", type(e).__name__, str(e)[:100], flush=True)
            return "Home Assistant non risponde: controlli che sia acceso." if collegamento(e) else None
        if risposta:
            return risposta
    return None


def collegamento(errore):
    return casa.collegata() and isinstance(errore, OSError)


# ------------------------------------------------------------------------------------------ YouTube ---
def _youtube():
    base, chiave, canale = "https://www.googleapis.com/youtube/v3/", env["YOUTUBE_API_KEY"], env["YOUTUBE_CANALE"].strip()

    def chiedi(cosa, **p):
        return json.loads(telefono._get(base + cosa + "?" + urllib.parse.urlencode(dict(p, key=chiave)), timeout=10))
    chi = {"id": canale} if re.fullmatch(r"UC[\w-]{22}", canale) else {"forHandle": "@" + canale.rstrip("/").split("/")[-1].lstrip("@")}
    c = chiedi("channels", part="statistics,contentDetails", **chi)["items"][0]
    iscritti = int(c["statistics"].get("subscriberCount", 0))
    voci = chiedi("playlistItems", part="contentDetails", maxResults=12, playlistId=c["contentDetails"]["relatedPlaylists"]["uploads"])["items"]
    video = chiedi("videos", part="snippet,statistics", id=",".join(v["contentDetails"]["videoId"] for v in voci))["items"] if voci else []
    oggi, prima = time.strftime("%Y-%m-%d"), _leggi(FILE_YOUTUBE, {})
    if prima.get("giorno") != oggi:
        prima = {"giorno": oggi, "iscritti": iscritti}
        _scrivi(FILE_YOUTUBE, prima)
    video.sort(key=lambda v: v["snippet"]["publishedAt"], reverse=True)
    return {"iscritti": iscritti, "crescita": iscritti - prima["iscritti"],
            "recenti": [{"titolo": v["snippet"]["title"][:120], "pubblicato": v["snippet"]["publishedAt"][:10],
                         "visualizzazioni": int(v["statistics"].get("viewCount", 0)), "mi_piace": int(v["statistics"].get("likeCount", 0))} for v in video]}


def youtube():
    return telefono._in_cache("youtube", 900, _youtube) if env.get("YOUTUBE_API_KEY") and env.get("YOUTUBE_CANALE") else None


# ------------------------------------------------------------------------------------------- pianta ---
def pianta():
    """personalizza/pianta.txt: «Soggiorno: 0, 330, 400, 350» = da sinistra, dall'alto, larghezza, profondità (cm)."""
    try:
        righe = FILE_PIANTA.read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return []
    fuori = []
    for r in righe:
        m = re.match(r"\s*([^#:]+?)\s*:\s*(\d+)\s*[,;]\s*(\d+)\s*[,;]\s*(\d+)\s*[,;]\s*(\d+)", r)
        if m and 50 <= int(m.group(4)) <= 5000 and 50 <= int(m.group(5)) <= 5000 and len(fuori) < 16:
            x, y, w, h = (int(m.group(i)) for i in range(2, 6))
            fuori.append({"nome": m.group(1), "x0": x, "y0": y, "x1": x + w, "y1": y + h})
    return fuori


# ------------------------------------------------------------------------------------ tutto insieme ---
def finestre(conversazione, posta, servizi, ragionando=False):
    with ThreadPoolExecutor(5) as ex:                       # il più lento decide
        f = {"meteo": ex.submit(telefono.meteo, env), "agenda": ex.submit(telefono.agenda, env), "casa": ex.submit(casa.per_schermo),
             "energia": ex.submit(casa.energia), "youtube": ex.submit(youtube), "avvisi": ex.submit(telefono.casa, env)}
        r = {}
        for k, x in f.items():
            try:
                r[k] = x.result()
            except Exception as e:
                print("Finestre,", k, "non disponibile:", type(e).__name__, flush=True)
                r[k] = None
    r["avvisi"] = telefono.avvisi([], servizi, r["avvisi"])
    adesso = time.time()
    r["promemoria"] = [{"quando": _a_voce(p["t"], adesso), "cosa": p["cosa"]} for p in sorted(_leggi(FILE_PROMEMORIA, []), key=lambda p: p["t"])]
    r["appunti"] = telefono.appunti()
    r.update(conversazione=conversazione, posta=posta, modalita=modo(ragionando), pianta=pianta(), servizi=servizi,
             ragionamento="profondo" if ragionando else "rapido")
    return r


def avvia(annuncia):
    """annuncia(testo): lo dice a voce e lo manda su Telegram."""
    def giro():
        while True:
            try:
                for p in scaduti():
                    annuncia(f"{titolo().capitalize()}, le ricordo: {p['cosa']}.")
            except Exception as e:
                print("Promemoria:", type(e).__name__, flush=True)
            time.sleep(3)
    threading.Thread(target=giro, daemon=True).start()
    if casa.collegata():
        threading.Thread(target=casa.ciclo, daemon=True).start()
