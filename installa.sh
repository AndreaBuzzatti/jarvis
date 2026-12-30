#!/bin/bash
# Installazione di Jarvis su Mac e Linux (11/12): come installa.bat su Windows.
# Cerca Python dalla 3.10 alla 3.13, crea l'ambiente .venv, installa i pacchetti, scarica voce e orecchio (~400 MB)
# e prepara il file .env. Se un passaggio fallisce si FERMA e spiega cosa fare (non dice di aprire Jarvis).
# Uso:  ./installa.sh        (poi per accendere:  ./avvia.sh  oppure doppio clic su "Avvia Jarvis.command" sul Mac)
cd "$(dirname "$0")" || exit 1
ferma() { echo; echo "[!] $1"; echo "    Niente è stato rotto: correggi e rilancia ./installa.sh"; exit 1; }

echo
echo " =================================================="
echo "     J.A.R.V.I.S. MARK III  -  installazione"
echo " =================================================="
echo

# ---- 1. Python dalla 3.10 alla 3.13 ------------------------------------------------------------------
PY=""
for cand in python3.12 python3.13 python3.11 python3.10 /opt/homebrew/bin/python3.12 /usr/local/bin/python3.12 python3; do
  if command -v "$cand" >/dev/null 2>&1 && "$cand" -c 'import sys; sys.exit(0 if (3,10) <= sys.version_info[:2] <= (3,13) else 1)' 2>/dev/null; then
    PY=$(command -v "$cand"); break
  fi
done
if [ -z "$PY" ]; then
  echo "[!] Serve Python dalla 3.10 alla 3.13 (consigliato il 3.12). Quello che hai: $(python3 --version 2>&1)"
  if [ "$(uname)" = "Darwin" ]; then
    echo "    Sul Mac: scaricalo da https://www.python.org/downloads/macos/ (Python 3.12), oppure con Homebrew: brew install python@3.12"
  else
    echo "    Su Linux: sudo apt install python3.12 python3.12-venv   (o la versione 3.10-3.13 della tua distribuzione)"
  fi
  ferma "Python non adatto."
fi
echo "[1/4] Python trovato: $PY ($("$PY" --version 2>&1))"

# ---- 2. ambiente .venv e pacchetti -------------------------------------------------------------------
if [ -x .venv/bin/python ] && ! .venv/bin/python -c 'import sys; sys.exit(0 if (3,10) <= sys.version_info[:2] <= (3,13) else 1)'; then
  echo "      L'ambiente .venv c'era ma con un Python vecchio: lo rifaccio."
  rm -rf .venv
fi
if [ ! -x .venv/bin/python ]; then
  echo "[2/4] Creo l'ambiente di Jarvis nella cartella .venv ..."
  "$PY" -m venv .venv || ferma "Non riesco a creare l'ambiente .venv (su Linux: sudo apt install python3-venv)."
fi
echo "[2/4] Installo i pacchetti di Jarvis: qualche minuto..."
.venv/bin/python -m pip install --upgrade pip --disable-pip-version-check -q || ferma "pip non si aggiorna: controlla la connessione."
REQ="-r requirements.txt"
[ "$(uname)" = "Darwin" ] && REQ="$REQ -r requirements-hud.txt"
.venv/bin/python -m pip install $REQ --disable-pip-version-check || ferma "Installazione dei pacchetti NON riuscita (vedi gli errori qui sopra)."

# ---- MARK III: la grafica a tutto schermo (facoltativa: se non va, resta la pagina nel browser)
.venv/bin/python -m pip install -r requirements-mark3.txt --disable-pip-version-check -q || echo "      Grafica di MARK III non installata su questo sistema: Jarvis userà la pagina nel browser."

# ---- MARK II: c'era già un Jarvis? Porto qui .env, appunti, voce e modelli (niente da riscaricare)
.venv/bin/python importa.py || true

# ---- 3. modelli: voce Kokoro e orecchio Vosk ---------------------------------------------------------
echo "[3/4] Scarico la voce e l'orecchio di Jarvis, circa 400 MB, una volta sola..."
.venv/bin/python scarica_modelli.py || ferma "Scaricamento dei modelli non riuscito: rilancia, riprende da dove si era fermato."

# ---- 4. impostazioni ---------------------------------------------------------------------------------
echo "[4/4] Impostazioni (file .env)"
[ -f .env ] || cp .env.example .env
if [ -z "$CI" ] && [ -t 0 ]; then
  .venv/bin/python configura.py || echo "      Ricordati di mettere una chiave GROQ_API_KEY nel file .env (o rilancia: .venv/bin/python configura.py)."
fi
command -v ffmpeg >/dev/null 2>&1 || echo "      Facoltativo: per i vocali di Telegram installa ffmpeg (Mac: brew install ffmpeg, Linux: sudo apt install ffmpeg)."

echo
echo " Installazione completata!"
echo " Per accendere Jarvis:  ./avvia.sh   (sul Mac anche doppio clic su \"Avvia Jarvis.command\")"
echo
