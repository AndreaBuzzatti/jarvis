"""I suoni dell'UPGRADE e del DOWNGRADE (come quello del pannello web, generato da programma: nessun file scaricato).

Mezzo secondo di silenzio (certi altoparlanti da fermi si addormentano e perderebbero l'inizio), poi una carica che sale per
3 secondi, il colpo metallico (a 3,4 s dall'inizio del file, cioè quando sullo schermo scatta II → III) e un
ronzio che sfuma. Il file si crea una volta sola in interfaccia/upgrade.wav.
DOWNGRADE (interfaccia/downgrade.wav): mezzo secondo di silenzio, uno sgancio, uno sfiato che scende e un tonfo.
"""
import shutil, subprocess, sys, wave
from pathlib import Path

import numpy as np

FILE = Path(__file__).resolve().parent / "upgrade.wav"
FILE_GIU = Path(__file__).resolve().parent / "downgrade.wav"
FREQ = 44100
COLPO = 3.4


def crea():
    t = np.arange(int(FREQ * 4.9)) / FREQ
    s = np.zeros_like(t)
    # la carica: da 90 a 760 Hz, sempre più forte e più vibrata
    a, durata = 0.4, COLPO - 0.4
    x = np.clip((t - a) / durata, 0, 1)
    k = 760 / 90
    fase = 2 * np.pi * 90 * durata / np.log(k) * (k ** x - 1)
    inviluppo = np.where((t >= a) & (t < COLPO), x ** 2, 0)
    vibrato = 1 + 0.35 * np.sin(2 * np.pi * (3 + 14 * x) * t)
    s += inviluppo * vibrato * (np.sin(fase) + 0.35 * np.sin(2 * fase) + 0.2 * np.sin(1.5 * fase)) * 0.5
    # il colpo metallico: parziali non armoniche che si spengono + un soffio di rumore
    dopo = np.clip(t - COLPO, 0, None)
    attivo = t >= COLPO
    for f, amp, smorza in ((196, 1.0, 4), (293.7, .7, 5), (466.2, .55, 6), (622.3, .4, 7), (932.3, .3, 9), (1397, .2, 12)):
        s += np.where(attivo, amp * np.sin(2 * np.pi * f * dopo) * np.exp(-dopo * smorza), 0) * 0.45
    rumore = np.random.default_rng(3).standard_normal(len(t))
    s += np.where(attivo, rumore * np.exp(-dopo * 35), 0) * 0.35
    # il ronzio che resta e sfuma
    s += np.where(attivo, (np.sin(2 * np.pi * 55 * t) + 0.5 * np.sin(2 * np.pi * 110 * t)) * np.exp(-dopo * 1.4), 0) * 0.18
    s = s / max(np.abs(s).max(), 1e-6) * 0.8
    with wave.open(str(FILE), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(FREQ)
        w.writeframes((s * 32767).astype("<i2").tobytes())


def _scrivi(file, s):
    s = s / max(np.abs(s).max(), 1e-6) * 0.8
    with wave.open(str(file), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(FREQ)
        w.writeframes((s * 32767).astype("<i2").tobytes())


def crea_giu():
    t = np.arange(int(FREQ * 2.7)) / FREQ
    s = np.zeros_like(t)
    rng = np.random.default_rng(5)
    # lo sgancio: un clic metallico a 0,5 s
    d = np.clip(t - 0.5, 0, None)
    for f, amp in ((1800, .5), (2700, .35), (4100, .2)):
        s += np.where(t >= 0.5, amp * np.sin(2 * np.pi * f * d) * np.exp(-d * 60), 0)
    # lo sfiato: rumore che scende da acuto a grave e si spegne (0,55 → 2,1 s)
    rumore = rng.standard_normal(len(t))
    x = np.clip((t - 0.55) / 1.55, 0, 1)
    acuto = rumore - np.concatenate(([0], rumore[:-1]))                  # rumore chiaro
    scuro = np.convolve(rumore, np.ones(24) / 24, mode="same") * 3       # rumore cupo
    s += np.where((t >= 0.55) & (t < 2.1), ((1 - x) * acuto * .25 + x * scuro * .5) * np.sin(np.pi * x) ** .6, 0) * 0.6
    # il tono che scende (le luci che si spengono)
    fase = 2 * np.pi * np.cumsum(np.where(t >= 0.5, 420 * (1 - x) + 70, 0)) / FREQ
    s += np.where((t >= 0.5) & (t < 2.1), np.sin(fase) * (1 - x) * .3, 0)
    # il tonfo finale a 2,1 s
    d = np.clip(t - 2.1, 0, None)
    f = 90 * np.exp(-d * 3.5)
    s += np.where(t >= 2.1, np.sin(2 * np.pi * np.cumsum(f) / FREQ) * np.exp(-d * 9), 0) * .9
    _scrivi(FILE_GIU, s)


def _suona(file, crea_file):
    try:
        if not file.exists():
            crea_file()
        if sys.platform == "win32":
            import winsound
            winsound.PlaySound(str(file), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
            return
        if sys.platform == "darwin":
            comando = ["/usr/bin/afplay", str(file)]
        elif shutil.which("ffplay"):
            comando = ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", str(file)]
        else:
            comando = ["aplay", "-q", str(file)]
        subprocess.Popen(comando, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e:
        print("Interfaccia: suono non riuscito -", e, flush=True)


def suona():
    _suona(FILE, crea)


def giu():
    _suona(FILE_GIU, crea_giu)
