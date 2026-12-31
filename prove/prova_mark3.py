"""Prove di MARK III senza chiavi né casa vera:  python prove/prova_mark3.py

Copia i programmi in una cartella temporanea: i tuoi file (.env, promemoria, consumi) non vengono toccati.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

QUI = Path(__file__).resolve().parent.parent
if "--dentro" not in sys.argv:
    D = Path(tempfile.mkdtemp()) / "jarvis"
    shutil.copytree(QUI, D, ignore=shutil.ignore_patterns(".git", ".env", "modelli", ".venv*", "*.log", "cache_voce", "cervello", "energia.json",
                                                         "promemoria.json", "spesa.json", "youtube_oggi.json", "modalita.txt", "pianta.txt", "__pycache__", "immagini"))
    (D / ".env").write_text("GROQ_API_KEY=finta\nNOME=Marta\nTITOLO=signora\nHA_URL=http://127.0.0.1:8798\nHA_TOKEN=finto\nHA_COMANDI=si\n"
                            "GRADI_MINIMI=16\nGRADI_MASSIMI=24\nCOSTO_KWH=0,30\nJARVIS_PORTA=8791\n", encoding="utf-8")
    esito = subprocess.run([sys.executable, str(D / "prove" / "prova_mark3.py"), "--dentro"], cwd=D, env=dict(os.environ, PYTHONUTF8="1")).returncode
    shutil.rmtree(D.parent, ignore_errors=True)
    sys.exit(esito)

sys.path[:0] = [str(QUI), str(QUI / "prove")]
import accesso, casa, casa_finta, mark3      # noqa: E401, E402
fatte = 0


def ok(cosa, nome):
    global fatte
    if not cosa:
        sys.exit("NON VA: " + nome)
    fatte += 1


finta = casa_finta.accendi(8798)
threading.Thread(target=finta.serve_forever, daemon=True).start()
g = mark3.gestisci
manda = lambda: casa_finta.COMANDI[-1] if casa_finta.COMANDI else None      # noqa: E731

# ---- accesso
base = {"Host": "127.0.0.1:8765"}
ok(not accesso.da_sito_estraneo("POST", base), "programmi di Jarvis")
ok(not accesso.da_sito_estraneo("POST", dict(base, Origin="http://127.0.0.1:8765")), "la sua pagina")
ok(accesso.da_sito_estraneo("POST", dict(base, Origin="https://altro.example")), "sito estraneo")
ok(accesso.da_sito_estraneo("POST", dict(base, Origin="null")), "origine nulla")
ok(accesso.da_sito_estraneo("GET", {"Host": "altro.example"}), "nome non suo")
ok(accesso.da_sito_estraneo("GET", dict(base, **{"Sec-Fetch-Site": "cross-site", "Sec-Fetch-Mode": "no-cors"})), "lettura da un altro sito")
ok(not accesso.da_sito_estraneo("GET", {"Host": "mini.coda-blu.ts.net"}), "Tailscale")
ok(accesso.di_qui("127.0.0.1") and accesso.di_qui("100.101.2.3") and not accesso.di_qui("192.168.1.9") and not accesso.di_qui("100.20.1.1"), "da dove")

# ---- casa
s = casa.stanze(True)
ok(list(s) == ["Soggiorno", "Cucina", "Bagno", "Camera", "Studio"] and s["Soggiorno"]["scalda"] and not s["Camera"]["scalda"], "stanze")
ok(s["Soggiorno"]["attuale"] == 19.4 and s["Camera"]["obiettivo"] == 18, "sensori interni delle valvole e condizionatori non contano")
ok(s["Studio"]["co2"] == 1260 and s["Cucina"]["prese"][0]["watt"] == 62, "aria e chilowatt")
ok("lock" not in json.dumps(s), "le serrature non si vedono nemmeno")
ok("accese" in g("Jarvis, accendi la luce in studio") and manda()[1]["entity_id"] == ["light.studio"], "luce accesa")
ok("spente" in g("spegni tutte le luci") and all(x[0] == "off" for k, x in casa_finta.STATI.items() if k.startswith("light")), "tutte le luci")
g("spegni tutte le luci tranne quella in studio"); ok("light.studio" not in manda()[1]["entity_id"] and len(manda()[1]["entity_id"]) == 3, "tutte tranne una")
ok("quale stanza" in g("accendi la luce"), "chiede la stanza")
n = len(casa_finta.COMANDI)
ok("Confermo?" in g("metti il soggiorno a 22 gradi") and len(casa_finta.COMANDI) == n, "propone senza toccare")
ok("22 gradi" in g("sì") and manda()[1]["temperature"] == 22, "col sì lo fa")
g("metti la camera a 19 gradi"); g("sì"); ok(manda()[1]["entity_id"] == ["climate.camera"], "il condizionatore non si tocca"); g("metti la camera a 18 gradi"); g("sì")
casa_finta.STATI["light.studio"][0] = casa_finta.STATI["light.cucina"][0] = "off"
g("accendi la luce in studio e in cucina"); ok(manda()[1]["entity_id"] == ["light.studio", "light.cucina"], "due stanze insieme")
g("spegni le luci in cucina e metti il soggiorno a 20"); ok(manda()[1]["entity_id"] == ["light.cucina"], "un comando alla volta")
g("spegni le luci in studio")
ok("23 gradi" in g("alza il soggiorno di un grado") and "Non tocco" in g("no") and "Una stanza" in g("metti soggiorno e camera a 20"), "di un grado")
ok("Confermo?" in g("ho freddo in camera") and "Non tocco" in g("no"), "col no niente")
g("metti il soggiorno a 20 gradi"); g("che temperatura c'è in casa?"); n = len(casa_finta.COMANDI)
ok(g("sì") is None and len(casa_finta.COMANDI) == n, "una proposta vecchia non vale più")
ok("Resto tra 16 e 24" in g("metti il soggiorno a 30 gradi"), "limiti a voce")
ok("24 gradi" in casa.imposta({"Soggiorno": 90}) and manda()[1]["temperature"] == 24, "limiti col dito")
ok("Non trovo" in casa.imposta({"Cucina": 20, "../x": 20}), "stanze senza termostato")
ok("Da questo dispositivo" in g("accendi la luce in studio", False), "dal Wi-Fi non comanda")
ok("Soggiorno 19,4" in g("che temperatura c'è in casa?") and g("che temperatura c'è fuori?") is None, "gradi")
ok("548 watt" in g("quanto stiamo consumando?") and "Lavatrice" in g("quanto consuma la casa adesso?") and "412" in g("quanto consuma la lavatrice?"), "consumi")
ok(all(g(x) is None for x in ("chi ha inventato la luce elettrica?", "raccontami una storia", "accendi la TV", "quanto consuma una lampadina?", "ho freddo", "metti il volume a 20", "non accendere la luce in studio", "come si mette una mail", "sì", "no")), "non ruba le frasi")
t = time.mktime((2026, 12, 30, 10, 0, 0, 0, 0, -1))
casa.segna_energia(1000, t)
for i in range(1, 61):
    casa.segna_energia(1000, t + i * 60)
e = casa.energia(t + 3600)
ok(abs(e["kwh"] - 1) < .02 and e["euro"] == .3 and len(e["ore"]) == 12, "chilowattora")
casa.segna_energia(1000, t + 9 * 3600)
ok(casa.energia(t + 9 * 3600)["kwh"] < 1.1, "a computer spento non inventa")

casa_finta.STATI["climate.sala"][0] = "off"
casa.stanze(True)
ok("termostato acceso" in g("metti il soggiorno a 21 gradi"), "termostato spento")
casa_finta.STATI["climate.sala"][0] = "heat"
casa.stanze(True)

x = casa.senza_stanza([{"nome": "Bagno", "cose": ["sensor.lav"]}], [{"entity_id": "sensor.lav", "state": "5", "attributes": {"device_class": "power", "unit_of_measurement": "W"}},
    {"entity_id": "sensor.forno", "state": "1.2", "attributes": {"device_class": "power", "unit_of_measurement": "kW", "friendly_name": "Forno Potenza"}},
    {"entity_id": "sensor.pila", "state": "80", "attributes": {"device_class": "battery", "unit_of_measurement": "%"}}])
ok(x == [{"nome": "Forno", "watt": 1200}], "prese senza stanza")

# ---- promemoria
dove = lambda f, ora=(10, 0): (mark3.promemoria(f, time.mktime((2026, 12, 30, *ora, 0, 0, 0, -1))) or "")       # noqa: E731
ok("Alle 10:20" in dove("ricordami tra 20 minuti di scolare la pasta"), "tra venti minuti")
ok("Alle 11:30" in dove("Jarvis, ricordami tra un'ora e mezza di chiamare"), "un'ora e mezza")
ok("Alle 18:30" in dove("ricordami di stendere alle 18:30") and "Domani alle 09:00" in dove("ricordami alle 9 il dentista"), "a un'ora")
ok("Domani alle 08:15" in dove("ricordami domani alle 8 e 15 di portare i documenti"), "domani")
ok("Oggi" not in dove("ricordami stasera alle 9 la pasta") and "Alle 21:00" in dove("ricordami stasera alle 9 la pasta"), "stasera")
ok("04/01" in dove("ricordami lunedì alle 10 il medico") and "Alle 11:00" in dove("ricordami mercoledì alle 11 la spesa"), "giorno della settimana")
ok("01/01" in dove("ricordami dopodomani alle 8 di correre") and "02/01" in dove("ricordami tra tre giorni di pagare"), "tra qualche giorno")
ok("Quando" in dove("ricordami di comprare il latte") and "Quando" in dove("ricordami alle 25 di uscire"), "senza orario lo chiede")
ok(dove("ricordami chi era Garibaldi") == "", "non ruba")
for f in ("un promemoria lunedì alle quattordici per fare la spesa", "mettimi un promemoria per lunedì alle 14 di fare la spesa", "lunedì mettimi in agenda alle 14 la spesa, avvisami tu"):
    ok("04/01 alle 14:00" in dove(f), f)
ok("Domani alle 21:35" in dove("ricordami domani alle ventuno e trentacinque di chiamare Anna"), "ore a parole")
# ---- la spesa, e quello che traduce il cervello
S = lambda f: mark3.gestisci(f) or ""                                                                                    # noqa: E731
S("svuota la spesa")
ok("Che cosa ci metto" in S("Jarvis, possiamo creare una lista della spesa?"), "crea la lista")
ok("Nella lista: 2" in S("puoi aggiungere pane e latte alla lista della spesa?") and S("cosa devo comprare?") == "Da comprare: pane, latte.", "spesa")
ok("Lista vuota" in S("Ok Jarvis puoi cancellare la lista della spesa?") and "vuota" in S("lista della spesa"), "cancellare non è leggere")
ok(S("abbiamo creato una lista della spesa") == "" and S("lunedì devo fare la spesa") == "", "il resto lo decide il cervello")
ok("Nella lista: 3" in mark3.fai("FAI: aggiungi pane, latte e uova alla lista della spesa"), "salva quello che ha detto il cervello")
ok("Non ho capito" in mark3.fai("FAI: accendi la luce in soggiorno"), "col FAI la casa non si tocca")
S("svuota la spesa")

cose = [p["cosa"] for p in json.loads(mark3.FILE_PROMEMORIA.read_text(encoding="utf-8"))]
ok(cose[0] == "scolare la pasta" and cose[2] == "stendere" and "portare i documenti" in cose, "cosa ricordare: " + repr(cose))
ok(mark3._come_detto("chiamare l idraulico perche perde", "Jarvis ricordami domani di chiamare l'idraulico perché perde!") == "chiamare l'idraulico perché perde", "apostrofi e accenti")
ok(len(mark3.scaduti(time.mktime((2026, 12, 30, 10, 21, 0, 0, 0, -1)))) == 1 and len(mark3._leggi(mark3.FILE_PROMEMORIA, [])) == 14, "scaduti una volta sola")

# ---- modalità e pianta
ok("video" in g("dobbiamo fare un video") and "modalità video" in mark3.istruzioni() and mark3.modo()["modo"] == "video", "modalità video")
ok("normale" in g("torna normale") and mark3.istruzioni() == "", "torna normale")
(QUI / "personalizza").mkdir(exist_ok=True)
mark3.FILE_PIANTA.write_text("# prova\nSoggiorno: 0, 0, 400, 300\nCamera da letto: 400; 0; 300; 300\nrotta: 1, 2\n", encoding="utf-8")
ok([p["nome"] for p in mark3.pianta()] == ["Soggiorno", "Camera da letto"], "pianta")

# ---- il server vero
server = subprocess.Popen([sys.executable, "server.py"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")


def chiama(via, d=None, **h):
    r = urllib.request.Request("http://127.0.0.1:8791" + via, None if d is None else json.dumps(d).encode(), {"Content-Type": "application/json", **h})
    try:
        with urllib.request.urlopen(r, timeout=40) as x:
            return x.status, x.read()
    except urllib.error.HTTPError as err:
        return err.code, err.read()


try:
    for _ in range(80):
        try:
            chiama("/interazione")
            break
        except OSError:
            time.sleep(.5)
    f = json.loads(chiama("/finestre")[1])
    ok(f["casa"]["stanze"]["Bagno"]["attuale"] == 21.5 and f["casa"]["comandi"] and f["energia"]["watt"] == 548 and f["youtube"] is None, "finestre")
    ok("sensor." not in json.dumps(f) and "finto" not in json.dumps(f), "niente codici né chiavi")
    ok("Confermo" in json.loads(chiama("/chat", {"message": "metti la camera a 19 gradi"})[1])["reply"], "chat")
    ok(json.loads(chiama("/casa", {"stanze": {"Camera": 17.5}})[1])["casa"]["stanze"]["Camera"]["obiettivo"] == 17.5, "gradi dalla grafica")
    ok(chiama("/casa", {"stanze": {"Camera": 20}}, Origin="https://altro.example")[0] == 403, "sito estraneo respinto")
    ok(chiama("/chat", ["x"])[0] == 400 and b"/mark3.js" in chiama("/")[1] and b"/mark3.js" in chiama("/telefono")[1], "richieste strane, pagina")
    ok(b"globo.js" in chiama("/?mark2=1")[1] and b"MARK II" in chiama("/telefono?mark2=1")[1] and chiama("/mark3.js")[0] == chiama("/font/Orbitron.ttf")[0] == 200, "MARK II c'è ancora")
    chiama("/comando", {"azione": "modalita", "valore": "grafica"})
    ok(json.loads(chiama("/finestre")[1])["modalita"]["modo"] == "grafica", "modalità dai tasti")
finally:
    server.terminate()
uscita = server.communicate(timeout=15)[0]
ok("Traceback" not in uscita, uscita[-1500:])
print("MARK III:", fatte, "prove passate")
