"""Accende Jarvis (pensato per Windows, funziona anche su Mac e Linux): server, bot Telegram, controllo della posta
e orecchio col microfono, più la grafica di MARK III a tutto schermo. Con --hud accende invece l'HUD (pannello, globo, finestre, note), con Jarvis già acceso.

Uso:  avvia.bat            (Windows: doppio clic)        oppure   python avvia.py
      avvia_hud.bat        (Windows: doppio clic)        oppure   python avvia.py --hud
      avvia.py --senza-grafica   (solo la pagina nel browser; per sempre: GRAFICA=no nel .env)
Per spegnere tutto: chiudi la finestra nera, oppure Ctrl+C.

Le parti senza impostazioni nel .env (Telegram, posta) si spengono da sole con un messaggio nel loro registro.
Se una parte si ferma dopo aver funzionato (per esempio il microfono staccato), viene riaccesa da sola.
"""
import os
import signal
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

CARTELLA = Path(__file__).resolve().parent
os.chdir(CARTELLA)
sys.stdout.reconfigure(line_buffering=True)   # i messaggi compaiono subito nella finestra
AMBIENTE = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")   # su Windows le lettere accentate restano giuste
HUD = "--hud" in sys.argv
SENZA_BROWSER = "--senza-browser" in sys.argv
SENZA_GRAFICA = "--senza-grafica" in sys.argv
RIACCENDI_SE_DURATO = 30          # secondi: se una parte si ferma prima, è spenta apposta (manca un'impostazione)

if not HUD:                       # 11/12: .env mancante, .env.txt o senza chiave: lo sistemo qui (chiede la chiave)
    try:
        import configura
        cosa = configura.sistema_file()
        if cosa:
            print(cosa)
        valori = configura.leggi()
        if not (valori.get("GROQ_API_KEY") or valori.get("GEMINI_API_KEY")) and sys.stdin and sys.stdin.isatty():
            configura.guida()
    except Exception as e:
        print("Configurazione guidata non riuscita:", e)

try:
    from impostazioni import PORTA, env
except SystemExit as e:           # .env mancante o senza chiavi: lo spiego e mi fermo
    print(e)
    sys.exit(1)

FACOLTATIVE = {"Telegram": ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"), "Posta": ("GMAIL_INDIRIZZO", "GMAIL_PASSWORD_APP")}



def c_e_la_grafica():
    """La grafica di MARK III si può aprire: installata, non spenta nel .env, e c'è uno schermo."""
    if SENZA_GRAFICA or SENZA_BROWSER or env.get("GRAFICA", "").strip().lower() in ("no", "0", "off"):
        return False
    if sys.platform.startswith("linux") and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        return False
    import importlib.util
    if importlib.util.find_spec("PySide6") is None:
        print("Grafica di MARK III non installata: apro la pagina nel browser. Per averla: pip install -r requirements-mark3.txt (vedi README).")
        return False
    return True


GRAFICA = False
if HUD:
    PARTI = [("HUD", "jarvis_hud.py", "hud.log"), ("Globo", "jarvis_nucleo.py", "hud.log"),
             ("Note", "jarvis_note.py", "hud.log"), ("Finestre", "jarvis_finestre.py", "hud.log")]
else:
    PARTI = [("Server", "server.py", "server.log")]
    for nome, script, registro in (("Telegram", "telegram_bot.py", "telegram.log"), ("Posta", "controlla_posta.py", "posta.log")):
        if all(env.get(v) for v in FACOLTATIVE[nome]):
            PARTI.append((nome, script, registro))
        else:                                     # 11/12: non è un errore, è facoltativo
            print(f"{nome}: non configurato (facoltativo, vedi README).")
    if (CARTELLA / "modelli" / "vosk-it").exists():
        PARTI.append(("Orecchio", "ascolta_sveglia.py", "ascolto.log"))
    else:
        print("Modello Vosk non trovato: niente \"Svegliati Jarvis\" (esegui scarica_modelli.py per averlo).")
    GRAFICA = c_e_la_grafica()
    if GRAFICA:
        PARTI.append(("Grafica", os.path.join("interfaccia", "jarvis_mark3.py"), "grafica.log"))


def server_acceso():
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{PORTA}/interazione", timeout=2).read()   # 127.0.0.1: veloce anche su Windows
        return True
    except Exception:
        return False


def accendi(script, registro):
    file_registro = open(CARTELLA / registro, "a", encoding="utf-8", buffering=1)
    return subprocess.Popen([sys.executable, script], stdout=file_registro, stderr=subprocess.STDOUT, env=AMBIENTE,
                            cwd=CARTELLA), time.time()


ACCESO = CARTELLA / ".acceso"                       # il numero di processo di chi lo ha acceso: riaprire il file = riavviare


def spegni_l_altro():
    if sys.platform == "win32" or not ACCESO.exists():
        return False
    try:
        pid = int(ACCESO.read_text())
        chi = subprocess.run(["ps", "-o", "command=", "-p", str(pid)], capture_output=True, text=True).stdout
        if "avvia.py" not in chi or pid == os.getpid():
            return False
        os.kill(pid, signal.SIGTERM)
    except (OSError, ValueError):
        return False
    for _ in range(40):
        if not server_acceso():
            time.sleep(1)
            return True
        time.sleep(.5)
    return False


def main():
    if not HUD:                                 # 11/12: provo subito le chiavi, così un errore si vede qui e non dopo
        import chiavi
        print("Provo le chiavi del cervello...")
        for riga in chiavi.spiegazione(chiavi.controlla(env)):
            print(riga)
    if HUD and not server_acceso():
        print(f"Jarvis non risponde su http://localhost:{PORTA}: prima accendilo (avvia.bat), poi l'HUD.")
        sys.exit(1)
    if not HUD and server_acceso():
        if not spegni_l_altro():
            print(f"Jarvis è già acceso su http://localhost:{PORTA}. Per riavviarlo chiudi prima l'altra finestra nera.")
            sys.exit(1)
        print("Jarvis era già acceso: l'ho spento e lo riaccendo.")
    if not HUD:
        ACCESO.write_text(str(os.getpid()))
    def basta(*_):
        raise KeyboardInterrupt
    for nome in ("SIGTERM", "SIGHUP"):          # fermato dal sistema: spengo anche le altre parti
        if hasattr(signal, nome):
            signal.signal(getattr(signal, nome), basta)
    processi = {}
    letto = {r: ((CARTELLA / r).stat().st_size if (CARTELLA / r).exists() else 0) for _, _, r in PARTI}   # solo righe nuove
    for nome, script, registro in PARTI:
        processi[nome] = accendi(script, registro)
        if nome == "Server":                    # gli altri parlano col server: aspetto che sia pronto
            for _ in range(60):
                if server_acceso() or processi[nome][0].poll() is not None:
                    break
                time.sleep(0.5)
    if HUD:
        print("HUD di Jarvis acceso (registro: hud.log). Per spegnerlo chiudi questa finestra o premi Ctrl+C.")
    else:
        indirizzo = f"http://localhost:{PORTA}"
        if server_acceso():
            print(f"Jarvis acceso: {indirizzo}")
            if GRAFICA:
                print("Si apre la grafica di MARK III (F11 = schermo intero). Sul telefono e nel browser resta la pagina qui sopra.")
            elif not SENZA_BROWSER:
                webbrowser.open(indirizzo)
        else:
            print("Il server di Jarvis non è partito: guarda gli ultimi messaggi in server.log.")
        print("Registri: server.log, telegram.log, posta.log, ascolto.log")
        print("Per spegnere Jarvis chiudi questa finestra o premi Ctrl+C.")
    spenti = set()
    try:
        while True:
            time.sleep(2)
            for _, _, registro in PARTI:
                f = CARTELLA / registro
                try:
                    dimensione = f.stat().st_size      # 11/12: gli AVVISI dei registri (microfono muto...) anche qui
                    if dimensione > letto.get(registro, 0):
                        with f.open(encoding="utf-8", errors="replace") as testo:
                            testo.seek(letto.get(registro, 0))
                            for riga in testo.read().splitlines():
                                if "AVVISO" in riga:
                                    print(riga.split("] ", 1)[-1])
                        letto[registro] = dimensione
                except OSError:
                    pass
            for nome, script, registro in PARTI:
                proc, partito = processi[nome]
                if nome in spenti or proc.poll() is None:
                    continue
                if nome == "Grafica" and proc.poll() == 0:      # l'hai chiusa tu: Jarvis resta acceso
                    spenti.add(nome)
                    print("Grafica chiusa: Jarvis resta acceso. Per spegnerlo chiudi questa finestra; per riaprirla spegni e riaccendi.")
                elif time.time() - partito < RIACCENDI_SE_DURATO:
                    spenti.add(nome)
                    print(f"{nome}: spento (guarda {registro} per il motivo).")
                else:
                    print(time.strftime("%H:%M:%S"), f"{nome} si è fermato: lo riaccendo.")
                    processi[nome] = accendi(script, registro)
    except KeyboardInterrupt:
        pass
    finally:
        for proc, _ in processi.values():
            if proc.poll() is None:
                proc.terminate()
        print("\nJarvis spento.")


if __name__ == "__main__":
    main()
