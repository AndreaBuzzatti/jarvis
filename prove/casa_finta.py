"""Una casa finta che parla come Home Assistant: per provare MARK III senza toccare niente di vero.

  python prove/casa_finta.py      poi nel .env:  HA_URL=http://127.0.0.1:8799   HA_TOKEN=finto   HA_COMANDI=si
"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def _g(nome, valore):
    return [str(valore), {"friendly_name": nome, "device_class": "temperature", "unit_of_measurement": "°C"}]


def _w(nome, valore, unita="W"):
    return [str(valore), {"friendly_name": nome, "device_class": "power", "unit_of_measurement": unita}]


STATI = {
    "light.sala": ["off", {"friendly_name": "Lampada sala"}], "light.cucina": ["on", {"friendly_name": "Luce cucina"}],
    "light.studio": ["off", {"friendly_name": "Lampada studio"}], "light.camera": ["off", {"friendly_name": "Abat-jour"}],
    "climate.sala": ["heat", {"friendly_name": "Termo sala", "temperature": 21, "current_temperature": 19.4, "hvac_action": "heating"}],
    "climate.camera": ["heat", {"friendly_name": "Termo camera", "temperature": 18, "current_temperature": 18.4, "hvac_action": "idle"}],
    "sensor.termo_sala_richiesti": _g("Termo sala Temperatura", 16.0),
    "climate.split": ["fan_only", {"friendly_name": "Split camera", "temperature": 27, "current_temperature": 30}],
    "sensor.t_sala": _g("T sala", 19.4), "sensor.t_cucina": _g("T cucina", 20.1), "sensor.t_bagno": _g("T bagno", 21.5),
    "sensor.t_studio": _g("T studio", 19.8), "sensor.t_camera": _g("T camera", 18.4),
    "sensor.co2": ["1260", {"friendly_name": "Aria studio", "device_class": "carbon_dioxide", "unit_of_measurement": "ppm"}],
    "sensor.lav": _w("Lavatrice", 412), "sensor.tv": _w("TV e console", 74), "sensor.frigo": _w("Frigorifero", 0.062, "kW"),
    "lock.porta": ["locked", {"friendly_name": "Porta"}], "person.uno": ["home", {"friendly_name": "Marta"}],
}
AREE = [("Soggiorno", ["light.sala", "climate.sala", "sensor.t_sala", "sensor.termo_sala_richiesti", "sensor.tv", "lock.porta"]),
        ("Cucina", ["light.cucina", "sensor.t_cucina", "sensor.frigo"]), ("Bagno", ["sensor.t_bagno", "sensor.lav"]),
        ("Camera", ["light.camera", "climate.split", "climate.camera", "sensor.t_camera"]), ("Studio", ["light.studio", "sensor.t_studio", "sensor.co2"])]
COMANDI = []


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, dati, codice=200):
        b = json.dumps(dati).encode()
        self.send_response(codice)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        self._json([{"entity_id": k, "state": v[0], "attributes": v[1]} for k, v in STATI.items()])

    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/api/template":
            entita = "entita" if "entita" in d["template"] else "cose"
            return self._json([{"nome": a, entita: b, "interni": [["climate.sala", "sensor.termo_sala_richiesti"]]} for a, b in AREE])
        COMANDI.append((self.path, d))
        for e in d.get("entity_id", []):
            if e.split(".")[0] not in ("light", "climate"):
                return self._json({"errore": "dispositivo vietato"}, 400)
            if "turn_" in self.path:
                STATI[e][0] = "on" if self.path.endswith("on") else "off"
            else:
                STATI[e][1]["temperature"] = d["temperature"]
        self._json([])


def accendi(porta=8799):
    return ThreadingHTTPServer(("127.0.0.1", porta), H)


if __name__ == "__main__":
    print("Casa finta su http://127.0.0.1:8799 (Ctrl+C per spegnerla)")
    accendi().serve_forever()
