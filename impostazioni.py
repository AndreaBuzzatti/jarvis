"""Impostazioni di Jarvis: legge il file .env (vedi .env.example) e dà valori di partenza sensati.

Ogni programma di Jarvis fa:  from impostazioni import env, nome_utente
"""
import sys
from pathlib import Path

if not ((3, 10) <= sys.version_info[:2] <= (3, 13)):   # 11/12: con il 3.9 kokoro-onnx non si installa (issue #1)
    raise SystemExit(f"Jarvis vuole Python dalla 3.10 alla 3.13 (consigliato il 3.12): questo è il {sys.version.split()[0]}. "
                     "Installa Python 3.12 (vedi README), poi rifai l'installazione (installa.bat su Windows, ./installa.sh su Mac e Linux).")

CARTELLA = Path(__file__).resolve().parent
FILE_ENV = CARTELLA / ".env"


def _doppio_clic():
    """Su Windows: il programma è partito con un doppio clic (la finestra è solo sua e si chiuderebbe di colpo)."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        return ctypes.windll.kernel32.GetConsoleProcessList((ctypes.c_uint * 4)(), 4) <= 1
    except Exception:
        return False


def _ferma(messaggio):
    """11/12: "quando mi chiede la chiave si chiude tutto": con il doppio clic la finestra resta aperta col messaggio."""
    if _doppio_clic():
        print(messaggio, flush=True)
        input("\nPremi Invio per chiudere...")
    raise SystemExit(messaggio)


def _leggi_env():
    valori = {}
    if not FILE_ENV.exists():
        try:                                       # .env.txt del Blocco note, o nessun file: lo sistemo da solo
            import configura
            configura.sistema_file()
        except Exception:
            pass
    if not FILE_ENV.exists():
        _ferma("Manca il file .env: fai doppio clic su AVVIA_JARVIS.bat (Windows) o lancia ./installa.sh (Mac e Linux).")
    dati = FILE_ENV.read_bytes()
    testo = dati.decode("utf-16") if dati[:2] in (b"\xff\xfe", b"\xfe\xff") else dati.decode("utf-8-sig", errors="replace")
    for riga in testo.splitlines():
        riga = riga.strip()
        if "=" in riga and not riga.startswith("#"):
            chiave, valore = riga.split("=", 1)
            valore = valore.split(" #", 1)[0].split("\t#", 1)[0]      # commenti in fondo alla riga
            valore = valore.strip().strip('"').strip("'")
            if chiave.strip() in ("GROQ_API_KEY", "GEMINI_API_KEY"):   # 29/12 (issue #2): caratteri invisibili copiati
                import chiavi
                valore = chiavi.pulisci(valore)
                if not valore and valori.get(chiave.strip()):
                    continue                                          # riga doppia vuota: tengo la chiave già letta
            valori[chiave.strip()] = valore
    return valori


env = _leggi_env()

if not (env.get("GROQ_API_KEY") or env.get("GEMINI_API_KEY")):
    _ferma("Nel file .env serve almeno una chiave del cervello: GROQ_API_KEY o GEMINI_API_KEY (gratuite, vedi README).\n"
           "Il modo più facile: AVVIA_JARVIS.bat (Windows) o python configura.py (Mac e Linux) te la chiede e la prova.")


def nome_utente():
    """Come Jarvis chiama chi lo usa (NOME nel .env)."""
    return env.get("NOME", "").strip()


def titolo():
    """Come Jarvis si rivolge all'utente: di base "signore" (TITOLO nel .env, per esempio "signora")."""
    return env.get("TITOLO", "signore").strip() or "signore"


PORTA = int(env.get("JARVIS_PORTA", "8765"))
HOST = env.get("JARVIS_HOST", "127.0.0.1")   # 127.0.0.1 = solo questo computer; 0.0.0.0 = anche la rete di casa
