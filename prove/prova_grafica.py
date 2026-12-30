"""Prova la grafica di MARK III senza schermo, con una casa finta:  python prove/prova_grafica.py  [cartella dove salvare le immagini]"""
import json
import os
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QUI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(QUI / "interfaccia"))
import jarvis_mark3 as J      # noqa: E402
import suono                  # noqa: E402
from PySide6.QtCore import QPointF, Qt      # noqa: E402
from PySide6.QtTest import QTest            # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

suono.suona = suono.giu = lambda: None
J.FILE_MARK = Path(tempfile.mkdtemp()) / "mark.txt"
FOTO = Path(sys.argv[1]) if len(sys.argv) > 1 else None
S = lambda t, ob=None, **k: dict({"attuale": t, "obiettivo": ob, "scalda": False, "umidita": 48, "co2": None, "luci": 1, "accese": 0}, **k)      # noqa: E731
CASA = {"stanze": {"Soggiorno": S(19.4, 21, scalda=True), "Cucina": S(20.1, accese=1), "Bagno": S(21.5, luci=0), "Camera": S(18.4, 18), "Studio": S(19.8, co2=1260)},
        "minima": 15, "massima": 25, "comandi": True, "errore": "", "aggiornato": "10:00"}
DATI = {"casa": CASA, "meteo": {"gradi": 7, "cielo": "Coperto", "min": 4, "max": 9, "pioggia": 40, "umidita": 80, "vento": 6, "domani": {"min": 3, "max": 8, "pioggia": 10}},
        "energia": {"watt": 548, "prese": [{"nome": "Lavatrice", "watt": 412}, {"nome": "TV", "watt": 136}], "kwh": 3.2, "euro": .96,
                    "ore": [{"ora": f"{i:02d}", "wh": 100 + 70 * (i % 5)} for i in range(12)]},
        "agenda": {"oggi": [{"ora": "15:00", "titolo": "Dentista", "luogo": ""}], "domani": []}, "avvisi": [{"tipo": "casa", "testo": "Studio: aria pesante."}],
        "youtube": None, "posta": [], "promemoria": [{"quando": "alle 18:00", "cosa": "stendere"}], "appunti": None, "conversazione": [], "pianta": [],
        "servizi": [{"nome": "Cervello", "ok": True}], "modalita": {"modo": "assistente", "nome": "ASSISTENTE", "colore": "#2ea8ff", "tutti": [
            {"id": "assistente", "nome": "ASSISTENTE", "colore": "#2ea8ff", "frase": "x"}, {"id": "video", "nome": "VIDEO", "colore": "#ff5b5b", "frase": "y"}]}}
ARRIVATI, CONFIG = [], {"assistente": "Friday", "sigla": "F.R.I.D.A.Y.", "colore": "#e0a030"}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, d):
        b = json.dumps(d).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        self._json({"/interazione": {"stato": "riposo"}, "/config": CONFIG}.get(self.path, DATI))

    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        ARRIVATI.append((self.path, d))
        if self.path == "/casa":
            for n, g in d["stanze"].items():
                CASA["stanze"][n]["obiettivo"] = g
            return self._json({"testo": "Fatto.", "casa": CASA})
        self._json({"reply": "Eccomi."} if self.path == "/chat" else {})


server = ThreadingHTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=server.serve_forever, daemon=True).start()
app = QApplication([])
J.carica_caratteri()
w = J.Interfaccia(J.Dati(f"http://127.0.0.1:{server.server_address[1]}"))
fatte = 0


def ok(cosa, nome):
    global fatte
    if not cosa:
        sys.exit("NON VA: " + nome)
    fatte += 1


def gira(secondi, finche=None):
    """Fa vivere la grafica per tot secondi, o finché succede la cosa attesa (al massimo 20)."""
    t = time.time()
    while time.time() - t < (20 if finche else secondi):
        app.processEvents()
        if finche and finche():
            return True
        time.sleep(.004)
    return not finche


def foto(nome):
    if FOTO:
        FOTO.mkdir(parents=True, exist_ok=True)
        w.grab().save(str(FOTO / f"{nome}.png"))


def tocca(p, a=None, tieni=.05):
    w._punto(-1, p, "Pressed")
    gira(tieni)
    if a is not None:
        for i in range(1, 9):
            w._punto(-1, p + (a - p) * (i / 8), "Updated")
            gira(.03)
    w._punto(-1, a if a is not None else p, "Released")


w.resize(1920, 1080)
w.show()
ok(w.mark == 2 and gira(0, lambda: w.dati.finestre and w.config_vista), "parte in MARK II e legge i dati")
ok(w.nome == "Friday" and w.sigla.startswith("F.R") and J.BLU.name() == "#e0a030", "nome e colore scelti")
gira(4)
presenti = {f.id for f in w.finestre.values() if f.presente}
ok(presenti == set(J.FINESTRE) - {"youtube", "posta"}, "solo le finestre con dei dati: " + str(presenti))
ok(all(f.casa.bottom() < 850 for f in w.finestre.values() if f.presente), "le colonne ci stanno")
foto("mark2")
w.pulsante("upgrade")
ok(gira(0, lambda: w.mark == 3 and not w.upgrade) and J.FILE_MARK.read_text() == "3", "UPGRADE")
foto("mark3")
for fid in sorted(presenti):
    f = w.finestre[fid]
    tocca(f.rect.center())
    ok(f.aperta and gira(0, lambda: f.pm_aperta is not None and not f.anim), "si apre " + fid)
    ok(isinstance(J.voce_finestra(fid, w._dati_disegno()), str), "si legge " + fid)
    foto("finestra_" + fid)
    if fid == "casa":
        zona = next(z for z, cosa in f.zone if cosa == ("temperatura", "Camera", .5))
        k = f.rect.width() / f.dim_aperta[0]
        tocca(f.rect.topLeft() + zona.center() * k)
        ok(gira(0, lambda: CASA["stanze"]["Camera"]["obiettivo"] == 18.5), "+ mezzo grado")
    w.chiudi(f, None)
    ok(gira(0, lambda: not f.aperta and not f.anim), "si chiude " + fid)
QTest.keyClicks(w, "ciao")
ok(w.scrivo == "ciao", "scrivere")
QTest.keyClick(w, Qt.Key.Key_Return)
ok(gira(0, lambda: w.sotto[0] == "Eccomi.") and ("/chat", {"message": "ciao"}) in ARRIVATI, "domanda e risposta")
s = w.casa3d.stanze["Soggiorno"]
q = w.casa3d._punto((s["cx"], s["cy"], 60), w.casa3d._posa(s))
stanza = w.casa3d.stanza_sotto(q)
ok(stanza in w.casa3d.stanze, "la stanza sotto il dito")
n = len(ARRIVATI)
tocca(q, q + QPointF(0, -200))
gira(2)
ok(not any(a[0] == "/casa" for a in ARRIVATI[n:]), "un trascinamento veloce gira la casa, non cambia i gradi")
w.casa3d.giro = -0.5
c = w.casa3d.punto_casa()
tocca(c, c + QPointF(0, -80))
ok(w.conferma and not any(a[0] == "/casa" for a in ARRIVATI[n:]), "tutta la casa chiede conferma")
foto("conferma")
tocca(w._rect_conferma()[2].center())
ok(gira(0, lambda: CASA["stanze"]["Soggiorno"]["obiettivo"] == 22), "confermata")
w.casa3d.esplodi(True)
gira(1.5)
foto("casa_aperta")
w.casa3d.esplodi(False)
w.solo_globo()
gira(1)
foto("solo_globo")
w.solo_globo()
CASA["comandi"] = False
for nomi in ([], ["Stanza unica"], [f"Stanza {i}" for i in range(11)]):       # nessuna casa, monolocale, villa
    DATI["casa"] = dict(CASA, stanze={x: S(20) for x in nomi}) if nomi else None
    w.dati.rileggi()
    ok(gira(0, lambda: len(w.casa3d.stanze) == (len(nomi) or 5)), f"casa con {len(nomi)} stanze")
    gira(.6)
    foto(f"casa_{len(nomi)}")
DATI["pianta"] = [{"nome": "A", "x0": 100, "y0": 0, "x1": 1600, "y1": 300}, {"nome": "B", "x0": 100, "y0": 300, "x1": 500, "y1": 900}]
w.dati.rileggi()
ok(gira(0, lambda: list(w.casa3d.stanze) == ["A", "B"]) and max(w.casa3d.largo, w.casa3d.profondo) <= 921, "pianta scritta a mano")
w.pulsante("upgrade")
gira(1.5)
ok(w.mark == 2, "DOWNGRADE")
print(f"Grafica: {fatte} prove passate, {w.fps} fotogrammi al secondo")
sys.stdout.flush()
os._exit(0)
