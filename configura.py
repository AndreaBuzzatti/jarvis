"""Configurazione guidata di Jarvis (11/12): prepara il file .env senza doverlo creare o rinominare a mano.

- Se manca .env ma c'è .env.txt (il Blocco note di Windows lo salva così) lo rinomina; se non c'è niente lo crea
  da .env.example.
- Se il file è in un formato sbagliato (UTF-16 del Blocco note, RTF di TextEdit) lo sistema o lo spiega.
- Se manca una chiave del cervello che funzioni, la chiede qui nella finestra, la prova e la scrive nel .env.
Lo lanciano da soli installa.bat, installa.sh e avvia.py (quando serve). A mano:  python configura.py
"""
import shutil
import sys
from pathlib import Path

CARTELLA = Path(__file__).resolve().parent
ENV = CARTELLA / ".env"
ESEMPIO = CARTELLA / ".env.example"
NOMI_SBAGLIATI = [".env.txt", "env.txt", ".env.env", "env", ".env .txt", "_env", ".env.example.txt"]


def sistema_file():
    """Fa in modo che .env esista e sia testo normale. Restituisce un messaggio (o "") su cosa ha fatto."""
    messaggi = []
    if not ENV.exists():
        for nome in NOMI_SBAGLIATI:
            f = CARTELLA / nome
            if f.exists() and f.is_file():
                f.rename(ENV)
                messaggi.append(f"Ho trovato il file \"{nome}\" e l'ho rinominato in \".env\" (il Blocco note aggiunge .txt).")
                break
    if not ENV.exists():
        shutil.copyfile(ESEMPIO, ENV)
        messaggi.append("Ho creato il file .env (copia di .env.example).")
    dati = ENV.read_bytes()
    if dati[:2] in (b"\xff\xfe", b"\xfe\xff"):                       # Blocco note "Unicode": lo riscrivo in UTF-8
        ENV.write_text(dati.decode("utf-16"), encoding="utf-8")
        messaggi.append("Il file .env era salvato in formato Unicode: l'ho convertito in testo normale (UTF-8).")
    elif dati.lstrip()[:5] == b"{\\rtf":                               # TextEdit in "testo formattato"
        ENV.rename(CARTELLA / ".env.rovinato.rtf")
        shutil.copyfile(ESEMPIO, ENV)
        messaggi.append("Il file .env era stato salvato come testo FORMATTATO (TextEdit): l'ho messo da parte come "
                        ".env.rovinato.rtf e ne ho creato uno nuovo. Reinserisci le chiavi qui sotto.")
    return "\n".join(messaggi)


def leggi():
    valori = {}
    for riga in ENV.read_text(encoding="utf-8-sig").splitlines():
        riga = riga.strip()
        if "=" in riga and not riga.startswith("#"):
            k, v = riga.split("=", 1)
            valori[k.strip()] = v.split(" #", 1)[0].split("\t#", 1)[0].strip().strip('"').strip("'")
    return valori


def scrivi(chiave, valore):
    """Mette chiave=valore nel .env: sostituisce la riga se c'è (tenendo il commento), se no la aggiunge.
    29/12 (issue #2): le righe doppie si tolgono. Jarvis legge l'ultima: restava quella vecchia e la chiave nuova,
    provata e salvata nella prima, non veniva mai usata."""
    vecchie, righe, fatto = ENV.read_text(encoding="utf-8-sig").splitlines(), [], False
    for riga in vecchie:
        if not riga.strip().startswith("#") and riga.split("=", 1)[0].strip() == chiave and "=" in riga:
            if fatto:
                continue
            commento = ("   #" + riga.split(" #", 1)[1]) if " #" in riga else ""
            riga, fatto = f"{chiave}={valore}{commento}", True
        righe.append(riga)
    if not fatto:
        righe.append(f"{chiave}={valore}")
    ENV.write_text("\n".join(righe) + "\n", encoding="utf-8")


def chiave_funziona(valori):
    import chiavi
    esito = chiavi.controlla(valori)
    return any(s in ("ok", "non raggiungibile") for s in esito.values()), esito


def guida():
    import chiavi
    print(sistema_file() or "File .env trovato.")
    valori = leggi()
    va, esito = chiave_funziona(valori)
    if va:
        print("Chiave del cervello: OK.")
        return True
    if not sys.stdin or not sys.stdin.isatty():
        return False
    print("\nManca una chiave del cervello che funzioni. È gratuita:")
    print("  1. apri https://console.groq.com/keys e accedi (anche con Google)")
    print("  2. premi \"Create API Key\", copia la chiave (comincia con gsk_)")
    print("  3. incollala qui sotto e premi Invio  (con il tasto destro del mouse, o Ctrl+V / Cmd+V)\n")
    for tentativo in range(3):
        chiave = chiavi.pulisci(input("Chiave Groq: "))
        if not chiave:
            print("Nessuna chiave inserita: puoi metterla dopo nel file .env (riga GROQ_API_KEY=).")
            return False
        va, esito = chiave_funziona({"GROQ_API_KEY": chiave})
        if va:
            scrivi("GROQ_API_KEY", chiave)
            print("Chiave provata e salvata nel file .env.")
            break
        print("Questa chiave non funziona (sbagliata o incompleta). Ricopiala tutta e riprova.")
    else:
        return False
    if not valori.get("NOME"):
        nome = input("Come vuoi che Jarvis ti chiami? (Invio per saltare): ").strip()
        if nome:
            scrivi("NOME", nome)
    print("Fatto. Le altre impostazioni (Telegram, posta, meteo) sono facoltative: vedi il README.")
    return True


if __name__ == "__main__":
    ok = guida()
    if sys.platform == "win32" and "--senza-pausa" not in sys.argv:
        input("\nPremi Invio per chiudere...")
    sys.exit(0 if ok else 1)
