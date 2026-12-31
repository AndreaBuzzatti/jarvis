"""Passa da Jarvis di prima a questo, senza rifare niente (20/12).

Lo lanciano da soli installa.bat e installa.sh, PRIMA di scaricare voce e orecchio: se sul computer c'è già un Jarvis
(per esempio il Base scaricato a novembre), lo trova, chiede «lo copio?» e porta qui:
  - il file .env (chiavi, nome, città, Telegram, posta...);
  - gli appunti (cartella cervello) e le voci conosciute (voci.json);
  - la voce e l'orecchio già scaricati (cartella modelli, circa 400 MB: così non si riscaricano);
  - le altre piccole scelte (posizione delle finestre, voce accesa o spenta, posta già vista).
La cartella vecchia NON viene toccata: quando il nuovo funziona, la puoi cancellare tu.
A mano:   python importa.py                      (cerca da solo)
          python importa.py "cartella del vecchio Jarvis"   (per esempio trascinandola nella finestra)
"""
import os
import shutil
import sys
from pathlib import Path

QUI = Path(__file__).resolve().parent
SEGNO = "jarvis_nucleo.py"                       # c'è in ogni Jarvis Base e MARK II
FILE = [".env", "voci.json", "posta_viste.json", "posta_importanti.json", "sveglia_voce.txt", "server_jarvis.txt",
        "layout_finestre.json", "energia.json", "promemoria.json", "spesa.json", "modalita.txt", "mark.txt"]
CARTELLE = ["cervello", "modelli", "personalizza"]
SALTA = {".git", ".venv", "node_modules", "Library", "AppData", "__pycache__", "Applications", "Pictures", "Music",
         "Movies", "Immagini", "Musica", "Video"}


def e_jarvis(cartella):
    return (cartella / SEGNO).is_file() and (cartella / ".env").is_file() and cartella.resolve() != QUI


def cerca():
    """I Jarvis di prima sul computer (Desktop, Download, Documenti, OneDrive...), dal più usato di recente."""
    casa = Path.home()
    partenze = [casa / n for n in ("Desktop", "Scrivania", "Downloads", "Download", "Documents", "Documenti")]
    partenze += [p for p in casa.glob("OneDrive*/*") if p.is_dir()] + [casa]
    trovati = set()
    for partenza in partenze:
        if not partenza.is_dir():
            continue
        livello0 = len(partenza.parts)
        for radice, cartelle, _ in os.walk(partenza):
            r = Path(radice)
            cartelle[:] = [c for c in cartelle if not c.startswith(".") and c not in SALTA]
            if len(r.parts) - livello0 >= (1 if partenza == casa else 3):
                cartelle[:] = []                 # non scendo troppo: basta qualche livello
            try:
                if e_jarvis(r):
                    trovati.add(r.resolve())
                    cartelle[:] = []
            except OSError:
                pass
    return sorted(trovati, key=lambda c: (c / ".env").stat().st_mtime, reverse=True)


def copia(da):
    fatti = []
    for nome in FILE:
        f = da / nome
        if f.is_file() and (nome != ".env" or not (QUI / ".env").exists() or _env_vuoto()):
            shutil.copy2(f, QUI / nome)
            fatti.append(nome)
    for nome in CARTELLE:
        sorgente = da / nome
        if not sorgente.is_dir():
            continue
        for f in sorgente.rglob("*"):
            if f.is_file() and "__pycache__" not in f.parts:
                dest = QUI / nome / f.relative_to(sorgente)
                if dest.exists() and nome == "personalizza":
                    continue                     # i file nuovi di MARK II restano (es. personalizza/telefono.txt)
                if dest.exists() and dest.stat().st_size == f.stat().st_size and nome == "modelli":
                    continue
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, dest)
        fatti.append(nome + "/")
    return fatti


def _env_vuoto():
    """Il .env di qui è solo la copia di .env.example (nessuna chiave): si può sostituire con quello vecchio."""
    try:
        testo = (QUI / ".env").read_text(encoding="utf-8-sig", errors="ignore")
    except OSError:
        return True
    for riga in testo.splitlines():
        if riga.strip().startswith(("GROQ_API_KEY=", "GEMINI_API_KEY=")):
            valore = riga.split("=", 1)[1].split("#", 1)[0].strip()
            if valore:
                return False
    return True


def main():
    argomenti = [a for a in sys.argv[1:] if not a.startswith("--")]
    si = "--si" in sys.argv
    if (QUI / ".env").exists() and not _env_vuoto():
        return                                   # questo Jarvis è già configurato: niente da importare
    if argomenti:
        da = Path(argomenti[0].strip().strip('"').strip("'")).expanduser()
        if not e_jarvis(da):
            sys.exit(f"In {da} non trovo un Jarvis (servono {SEGNO} e il file .env).")
    else:
        trovati = cerca()
        if not trovati:
            return                               # primo Jarvis su questo computer: si continua come sempre
        da = trovati[0]
        print()
        print(f"  Ho trovato il tuo Jarvis di prima in:  {da}")
        if not si:
            if not (sys.stdin and sys.stdin.isatty()):
                return
            risposta = input("  Copio qui impostazioni, appunti, voce e modelli già scaricati? [S/n] ").strip().lower()
            if risposta[:1] == "n":
                print("  Va bene: parto da zero.")
                return
    fatti = copia(da)
    print("  Copiati:", ", ".join(fatti) if fatti else "niente")
    print("  La cartella vecchia non l'ho toccata: quando il nuovo Jarvis funziona, puoi cancellarla tu.")
    print()


if __name__ == "__main__":
    main()
