"""Le orecchie buone: la voce registrata dal microfono diventa testo con Whisper su Groq (gratuito). "" se non si può."""
import json
import urllib.request
import uuid

import personalizzazione as personale
from impostazioni import env

INVENTATE = ("sottotitoli", "amara.org", "grazie per la visione", "iscriviti al canale", "qtss")   # Whisper le inventa col solo rumore


def trascrivi(wav):
    if not env.get("GROQ_API_KEY") or len(wav) < 800:
        return ""
    lim = uuid.uuid4().hex
    campi = {"model": "whisper-large-v3-turbo", "language": "it", "response_format": "json", "temperature": "0",
             "prompt": f"{personale.nome()}, accendi la luce. Che impegni ho domani?"}
    corpo = b"".join(f'--{lim}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in campi.items())
    corpo += (f'--{lim}\r\nContent-Disposition: form-data; name="file"; filename="voce.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode()
              + wav + f"\r\n--{lim}--\r\n".encode())
    try:
        r = urllib.request.Request("https://api.groq.com/openai/v1/audio/transcriptions", corpo, {
            "Authorization": "Bearer " + env["GROQ_API_KEY"], "User-Agent": "jarvis", "Content-Type": "multipart/form-data; boundary=" + lim})
        with urllib.request.urlopen(r, timeout=10) as x:
            testo = json.load(x).get("text", "").strip()
        return "" if any(p in testo.lower() for p in INVENTATE) else testo
    except Exception as e:
        print("Orecchie:", type(e).__name__, flush=True)
        return ""
