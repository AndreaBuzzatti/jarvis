"""I dati della grafica, presi dal server di Jarvis (server.py).

Un filo in sottofondo chiede: ogni mezzo secondo /interazione (riposo, ascolto, elabora, parla), ogni 10 secondi /finestre
(subito quando Jarvis finisce di parlare). La grafica legge questi campi a ogni fotogramma; `versione` cresce quando cambia
qualcosa da ridisegnare.
"""
import json
import threading
import time
import urllib.request


class Dati:
    def __init__(self, server):
        self.server = server
        self.finestre, self.config = {}, {}
        self.interazione, self.ok, self.versione = "riposo", False, 0
        self._presto = threading.Event()
        threading.Thread(target=self._giro, daemon=True).start()

    def _get(self, percorso, attesa=4):
        with urllib.request.urlopen(self.server + percorso, timeout=attesa) as r:
            return json.load(r)

    def post(self, percorso, dati, poi=None, attesa=90):
        """Manda un comando senza bloccare la grafica; `poi` riceve la risposta, o {} se non è arrivata."""
        def manda():
            try:
                r = urllib.request.Request(self.server + percorso, json.dumps(dati).encode(), {"Content-Type": "application/json"})
                with urllib.request.urlopen(r, timeout=attesa) as x:
                    risposta = json.load(x)
            except Exception as e:
                print("Grafica: comando", percorso, "non riuscito -", type(e).__name__, flush=True)
                risposta = {}
            if poi:
                poi(risposta)
            self.rileggi()
        threading.Thread(target=manda, daemon=True).start()

    def rileggi(self):
        self._presto.set()

    def _giro(self):
        prima, letto = "riposo", 0.0
        while True:
            try:
                self.interazione = self._get("/interazione").get("stato", "riposo")
                self.ok = True
                if not self.config:
                    self.config = self._get("/config")
                    self.versione += 1
            except Exception:
                self.ok = False
            if self.ok:
                if time.time() - letto > 10 or self._presto.is_set() or (self.interazione != prima and self.interazione in ("parla", "riposo")):
                    self._presto.clear()
                    letto = time.time()
                    try:
                        f = self._get("/finestre", 30)
                        if f != self.finestre:
                            self.finestre = f
                            self.versione += 1
                    except Exception as e:
                        print("Grafica: finestre non lette -", type(e).__name__, flush=True)
                prima = self.interazione
            self._presto.wait(0.5)
