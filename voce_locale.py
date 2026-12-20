"""Voce locale di Jarvis: Kokoro, miscela Nicola 60% + George 40% (variante 3).

12/12: simboli, orari, euro, gradi e sigle detti a parole (prepara) e parole straniere (marche, inglese tecnico)
riconosciute da sole e lette con la pronuncia inglese; il resto in italiano.

Nessuna quota e nessuna rete: il modello gira sul computer.
Restituisce audio PCM a 16 bit, 24 kHz, mono, lo stesso formato della voce Gemini.
"""
import re
import sys
import threading
from pathlib import Path

import numpy as np

CARTELLA = Path(__file__).resolve().parent / "modelli"
MODELLO = str(CARTELLA / "kokoro-v1.0.onnx")
VOCI_FILE = str(CARTELLA / "voices-v1.0.bin")

import personalizzazione as _personale     # MARK II.1: VOCE e VELOCITA_VOCE nel .env
MISCELA = _personale.miscela()            # di base: im_nicola 0.6 + bm_george 0.4 (la voce di Jarvis)
VELOCITA = _personale.velocita()          # 1.0 normale, 1.2 più svelta, 0.9 più calma (di base 1.1)
FREQUENZA = 24000

_kokoro = None
_stile = None
_blocco = threading.Lock()


def _carica():
    global _kokoro, _stile
    if not (Path(MODELLO).exists() and Path(VOCI_FILE).exists()):
        raise RuntimeError("modello Kokoro non scaricato in modelli/ (vedi README): uso la voce di riserva")
    with _blocco:
        if _kokoro is None:
            from kokoro_onnx import Kokoro
            k = Kokoro(MODELLO, VOCI_FILE)
            stile = None
            for voce, peso in MISCELA:
                v = k.get_voice_style(voce) * peso
                stile = v if stile is None else stile + v
            _kokoro, _stile = k, stile
    return _kokoro, _stile


def precarica():
    """Carica il modello in anticipo, così la prima frase non aspetta."""
    try:
        _carica()
    except Exception as e:
        print("Voce locale:", e, flush=True)


# Parole inglesi dette con la pronuncia britannica (stessa voce): il resto della frase resta italiano.
INGLESE = [
    "black friday", "cyber monday", "prime day", "smart home", "smart tv", "action cam", "power bank", "smart watch",
    "smartwatch", "smartphone", "notebook", "laptop", "tablet", "gaming", "gamer", "headset", "earbuds", "wireless",
    "bluetooth", "wi-fi", "wifi", "streaming", "podcast", "creator", "content creator", "influencer", "follower",
    "followers", "feed", "reel", "reels", "story", "stories", "post", "like", "share", "views", "trend", "trending",
    "youtube", "instagram", "tiktok", "facebook", "whatsapp", "telegram", "amazon", "google", "apple", "netflix",
    "spotify", "alexa", "iphone", "ipad", "macbook", "airpods", "playstation", "xbox", "nintendo switch", "home assistant",
    "unboxing", "review", "setup", "upgrade", "update", "download", "upload", "online", "offline", "standby", "cloud",
    "password", "email", "mail", "link", "app", "smart", "gadget", "device", "hub", "router", "speaker", "soundbar",
    "display", "touch", "touchscreen", "screen", "mouse", "keyboard", "webcam", "full hd", "dashboard",
    "weekend", "meeting", "deadline", "team", "brand", "budget", "marketing", "business", "manager", "partner",
    "feedback", "performance", "software", "hardware", "computer", "server", "backup", "reset", "selfie", "live",
    "sir", "good morning", "good evening", "welcome back", "mark",
]
_RE_INGLESE = re.compile(r"(?<![\w'’-])(" + "|".join(sorted(map(re.escape, INGLESE), key=len, reverse=True)) + r")(?![\w'’-])", re.I)

# Le parole straniere che non sono nella lista (marche nuove, nomi di app...) Kokoro le leggeva all'italiana
# ("Shelly" → "scegli"). Ora: lettere o gruppi che in italiano non esistono
# (k w y, sh th ee oo ea ck ph...) o MaiuscoleInMezzo → pronuncia inglese. Le parole tutte maiuscole lunghe si leggono
# come parole (NETGEAR → netgear), le sigle corte si fanno lettera per lettera all'italiana.
PRONUNCE = {                 # come si dicono davvero (scritte come le leggerebbe un inglese)
    "zigbee": "zigbee", "switchbot": "switch bot", "tailscale": "tail scale", "aliexpress": "ali express",
}
PRONUNCE_IT = {              # marche che suonano meglio scritte all'italiana (provate con Whisper)
    "shelly": "Scelli", "sonoff": "Sònof", "tado": "Tàdo", "netatmo": "Netàtmo",
}
_RE_IT = re.compile(r"(?<![\w'’])(" + "|".join(PRONUNCE_IT) + r")(?![\w'’])", re.I)
_STRANIERA = re.compile(r"[kwyKWY]|sh|th|ee|oo|ea|ck|ph|ou|aw|ow|ay|ey|oy|tch|ght", re.I)
_SIGLE = {"tv": "tivù", "usb": "u esse bi", "led": "led", "pc": "pi ci", "hd": "acca di", "ai": "a i", "ia": "i a",
          "ok": "ok", "gps": "gi pi esse", "sms": "esse emme esse", "sim": "sim", "dm": "di emme", "ip": "i pi",
          "nas": "nas", "ups": "ups", "4k": "quattro k", "hdmi": "acca di emme i", "sos": "esse o esse"}
_PAROLA = re.compile(r"(?<![\w'’])([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ0-9]*)(?![\w'’])")
_INGLESI_SCRITTE = {w.lower() for w in INGLESE}


def _e_straniera(parola):
    p = parola.lower()
    if p in _INGLESI_SCRITTE or p in PRONUNCE:
        return True
    if re.search(r"[a-zà-ÿ][A-Z]", parola):          # MaiuscoleInMezzo: SwitchBot, PlayStation
        return True
    return bool(_STRANIERA.search(p)) and not re.search(r"[àèéìòù]", p)


def _segna_straniere(testo):
    """[(pezzo, lingua)]: le parole straniere (lista INGLESE, marche, gruppi di lettere non italiani) in en-gb, il resto
    in italiano. Le parole di fila della stessa lingua stanno insieme (la frase scorre meglio)."""
    pezzi, ultimo = [], 0
    trovate = [(m.start(), m.end(), m.group(0)) for m in _RE_INGLESE.finditer(testo)]
    occupato = lambda a, b: any(x < b and a < y for x, y, _ in trovate)
    for m in _PAROLA.finditer(testo):
        if not occupato(m.start(), m.end()) and _e_straniera(m.group(1)):
            trovate.append((m.start(), m.end(), m.group(1)))
    for a, b, parola in sorted(trovate):
        detta = PRONUNCE.get(parola.lower(), parola.lower() if parola.isupper() and len(parola) > 4 else parola)
        if pezzi and pezzi[-1][1] == "en-gb" and not testo[ultimo:a].strip(" "):
            pezzi[-1] = (pezzi[-1][0] + " " + detta, "en-gb")      # parole straniere di fila: insieme
        else:
            if a > ultimo:
                pezzi.append((testo[ultimo:a], "it"))
            pezzi.append((detta, "en-gb"))
        ultimo = b
    if ultimo < len(testo):
        pezzi.append((testo[ultimo:], "it"))
    return pezzi


def _fonemi_misti(k, testo):
    """Fonemi italiani per la frase, britannici per le parole straniere."""
    return " ".join(f.strip() for f in (k.tokenizer.phonemize(t, lingua) for t, lingua in _segna_straniere(testo) if t.strip())
                    if f.strip())


# Simboli e numeri come si dicono (prima "km/h" era "km barra H", la freccia "freccia destra", "10:30" "dieci:trenta")
_MESI = None


def prepara(testo):
    """Il testo come va DETTO: niente simboli, markdown, link; orari, euro, gradi, percentuali e sigle a parole."""
    t = testo or ""
    t = re.sub(r"https?://\S+|www\.\S+", "", t)                          # i link non si leggono
    t = re.sub(r"[*_#`>|]+", " ", t)                                        # markdown
    t = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]", " ", t)        # emoji
    t = re.sub(r"\s*(→|->|⇒|➜|=>)\s*", ", ", t)
    t = re.sub(r"\s*[·•|]\s*", ", ", t)
    t = re.sub(r"\s*[–—]\s*", ", ", t)
    t = re.sub(r"\s*\(([^()]{1,80})\)", r", \1,", t)                        # parentesi: come un inciso
    t = re.sub(r"(?<!\d)-(\d)", r"meno \1", t)                              # -2° → meno 2
    t = re.sub(r"(\d)\s*°\s*C?\b", r"\1 gradi", t)
    t = t.replace("°", " gradi")
    t = re.sub(r"\b(\d{1,2})[:.](\d{2})\b(?!\.\d)(?=\s*(?:$|[^\d€%]))",
               lambda m: m.group(1) + (" e " + m.group(2) if m.group(2) != "00" else "") if int(m.group(1)) < 24 and int(m.group(2)) < 60 else m.group(0), t)
    t = re.sub(r"(\d+),(\d{2})\s*(€|euro)", lambda m: f"{m.group(1)} euro" + (f" e {int(m.group(2))}" if int(m.group(2)) else ""), t)
    t = re.sub(r"€\s*(\d[\d.,]*)", r"\1 euro", t)
    t = re.sub(r"(\d)\s*€", r"\1 euro", t).replace("€", "euro")
    t = re.sub(r"(\d)\s*%", r"\1 per cento", t)
    t = re.sub(r"\bkm/h\b", "chilometri orari", t, flags=re.I)
    t = re.sub(r"(\d)\s*km\b", r"\1 chilometri", t)
    t = re.sub(r"(\d)\s*kg\b", r"\1 chili", t)
    t = re.sub(r"(\d)\s*cm\b", r"\1 centimetri", t)
    t = re.sub(r"(\d)\s*mm\b", r"\1 millimetri", t)
    t = re.sub(r"(\d)\s*m²", r"\1 metri quadri", t)
    t = re.sub(r"(\d)\s*mq\b", r"\1 metri quadri", t)
    t = re.sub(r"\becc\.", "eccetera", t)
    t = re.sub(r"\bes\.\s", "per esempio ", t)
    t = re.sub(r"\bn\.\s*(\d)", r"numero \1", t, flags=re.I)
    t = re.sub(r"(\w)/(\w)", r"\1 o \2", t)
    t = re.sub(r"\b([A-Za-z]{2,4})\b", lambda m: _SIGLE.get(m.group(1).lower(), m.group(1)) if m.group(1).isupper() or m.group(1).lower() in ("4k",) else m.group(1), t)
    t = _RE_IT.sub(lambda m: PRONUNCE_IT[m.group(1).lower()], t)
    t = re.sub(r"\s*;\s*", ", ", t)
    t = re.sub(r"\s*:\s*(?=\D)", ": ", t)
    t = re.sub(r"\s*\n+\s*", ". ", t)
    t = re.sub(r"\s+([,.!?])", r"\1", t)
    t = re.sub(r"([,.!?])(?:\s*[,.])+", r"\1", t)
    return re.sub(r"\s{2,}", " ", t).strip(" ,")


def pcm_locale(testo):
    """Genera l'audio di un testo e lo restituisce come bytes PCM 16 bit."""
    testo = prepara(testo)
    if not testo:
        return b""
    k, stile = _carica()
    with _blocco:
        campioni = None
        if any(lingua == "en-gb" for _, lingua in _segna_straniere(testo)):
            try:
                campioni, _ = k.create(_fonemi_misti(k, testo), voice=stile, speed=VELOCITA, is_phonemes=True)
            except Exception as e:                  # se qualcosa va storto: lettura normale, tutta all'italiana
                print("Voce: pronuncia inglese non riuscita:", str(e)[:100], flush=True)
        if campioni is None:
            campioni, _ = k.create(testo, voice=stile, speed=VELOCITA, lang="it")
    return (np.clip(campioni, -1.0, 1.0) * 32767).astype(np.int16).tobytes()


def pezzi_locali(testo):
    """Genera l'audio frase per frase: la prima parte subito, le altre a seguire."""
    for frase in re.split(r"(?<=[.!?…])\s+", (testo or "").strip()):
        if frase.strip():
            audio = pcm_locale(frase)
            if audio:
                yield audio


if __name__ == "__main__":
    import subprocess
    import wave

    Path("prova_voci").mkdir(exist_ok=True)
    pcm = pcm_locale("Buonasera, signore. Sistemi operativi e voce locale attiva.")
    with wave.open("prova_voci/voce_locale.wav", "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(FREQUENZA)
        w.writeframes(pcm)
    if sys.platform == "darwin":
        subprocess.run(["afplay", "prova_voci/voce_locale.wav"])
    elif sys.platform == "win32":
        import winsound
        winsound.PlaySound("prova_voci/voce_locale.wav", winsound.SND_FILENAME)
    else:
        subprocess.run(["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", "prova_voci/voce_locale.wav"])
