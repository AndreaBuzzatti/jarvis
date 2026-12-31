"""MARK III – la casa: legge Home Assistant e, se lo permetti, accende le luci e regola i termostati.

Nel file .env:
  HA_URL, HA_TOKEN       il collegamento (come in MARK II)
  HA_COMANDI=si          permette i comandi. Vuoto = Jarvis guarda e basta
  GRADI_MINIMI=15  GRADI_MASSIMI=25  COSTO_KWH=0.30
Le stanze sono le AREE di Home Assistant: niente nomi scritti qui dentro. Regole fisse:
- comandano solo le frasi riconosciute qui, mai l'intelligenza artificiale;
- solo luci (light.*) e termostati (climate.*) che stanno in un'area: serrature, cancelli e allarmi non si toccano;
- le luci si accendono subito, i gradi cambiano solo dopo un «sì» e solo tra il minimo e il massimo;
- dopo ogni comando Jarvis rilegge la casa e dice com'è andata davvero.
"""
import json
import re
import threading
import time
import urllib.request

import personalizzazione as personale
from impostazioni import CARTELLA, env, titolo

FILE_ENERGIA = CARTELLA / "energia.json"
SI = {"si", "ok", "va bene", "confermo", "procedi", "certo", "fallo", "si grazie", "si procedi", "si confermo"}
NO = {"no", "annulla", "lascia stare", "no grazie"}
AREE = """[{% for a in areas() %}{"nome": {{ area_name(a) | to_json }}, "cose": {{ area_entities(a) | to_json }}, "interni": [{% for c in area_entities(a) if c[:8] == "climate." %}{{ device_entities(device_id(c)) | to_json }}{{ "," if not loop.last }}{% endfor %}]}{{ "," if not loop.last }}{% endfor %}]"""
RISCALDA = ("heat", "auto", "heat_cool")            # un condizionatore in raffrescamento o ventilazione non è un termostato
_memo = {"t": 0.0, "stanze": {}, "errore": "", "aree": [], "t_aree": 0.0, "sciolte": []}
_proposta = {}
_lucchetto = threading.RLock()


def _num(v):
    try:
        x = float(v)
        return x if x == x else None                # niente NaN
    except (TypeError, ValueError):
        return None


def _da_env(chiave, base):
    x = _num(str(env.get(chiave, "")).replace(",", "."))
    return base if x is None else x


MINIMO, MASSIMO, COSTO = _da_env("GRADI_MINIMI", 15), _da_env("GRADI_MASSIMI", 25), _da_env("COSTO_KWH", 0)
if MASSIMO <= MINIMO:
    MINIMO, MASSIMO = 15.0, 25.0


def collegata():
    return bool(env.get("HA_URL") and env.get("HA_TOKEN"))


def comandi_permessi():
    return collegata() and env.get("HA_COMANDI", "").strip().lower() in ("si", "sì", "yes", "1", "on", "true")


def ha(percorso, dati=None, attesa=8):
    r = urllib.request.Request(env["HA_URL"].rstrip("/") + "/api/" + percorso, None if dati is None else json.dumps(dati).encode(),
                               {"Authorization": "Bearer " + env["HA_TOKEN"], "Content-Type": "application/json", "User-Agent": "jarvis"})
    with urllib.request.urlopen(r, timeout=attesa) as x:
        return json.loads(x.read())


# ------------------------------------------------------------------------------------------- lettura ---
def riassumi(aree, stati):
    """{"Soggiorno": {attuale, obiettivo, scalda, umidita, co2, luci: [...], termostati: [...], prese: [...]}}"""
    per_id, fuori = {s["entity_id"]: s for s in stati}, {}
    for a in aree:
        gradi, dal_termostato, umidita, co2 = [], [], [], []
        s = {"luci": [], "termostati": [], "prese": []}
        interni = {e for g in a.get("interni", []) for e in g}      # i sensori dentro le valvole falserebbero la media
        for eid in a["cose"]:
            st = per_id.get(eid)
            if not st or st.get("state") in ("unavailable", "unknown", None):
                continue
            at, tipo, v = st.get("attributes") or {}, eid.split(".")[0], _num(st["state"])
            nome, classe = at.get("friendly_name") or eid, at.get("device_class")
            if tipo == "light":
                s["luci"].append({"id": eid, "nome": nome, "accesa": st["state"] == "on"})
            elif tipo == "climate":
                attuale, ob, azione = _num(at.get("current_temperature")), _num(at.get("temperature")), at.get("hvac_action")
                acceso = st["state"] in RISCALDA
                if attuale is not None:
                    dal_termostato.append(attuale)
                scalda = azione in ("heating", "preheating") if azione else bool(
                    acceso and st["state"] == "heat" and None not in (attuale, ob) and attuale < ob - .2)
                s["termostati"].append({"id": eid, "nome": nome, "obiettivo": ob if acceso else None, "scalda": scalda})
            elif tipo == "sensor" and v is not None:
                if classe == "temperature" and eid not in interni and -30 < v < 60 and at.get("unit_of_measurement", "°C") == "°C":
                    gradi.append(v)
                elif classe == "humidity" and eid not in interni and 0 <= v <= 100:
                    umidita.append(v)
                elif classe == "carbon_dioxide" and 200 < v < 10000:
                    co2.append(v)
                elif classe == "power":
                    s["prese"].append({"nome": nome, "watt": round(v * (1000 if at.get("unit_of_measurement") == "kW" else 1))})
        gradi = gradi or dal_termostato
        ob = [t["obiettivo"] for t in s["termostati"] if t["obiettivo"] is not None]
        s.update(attuale=round(sum(gradi) / len(gradi), 1) if gradi else None, obiettivo=ob[0] if ob else None,
                 scalda=any(t["scalda"] for t in s["termostati"]), umidita=round(sum(umidita) / len(umidita)) if umidita else None,
                 co2=round(max(co2)) if co2 else None)
        if gradi or umidita or co2 or s["luci"] or s["termostati"] or s["prese"]:
            fuori[a["nome"]] = s
    return fuori



def senza_stanza(aree, stati):
    """Le prese che misurano i consumi ma in Home Assistant non hanno un'area: contano lo stesso."""
    assegnate, fuori = {e for a in aree for e in a["cose"]}, []
    for st in stati:
        at, v = st.get("attributes") or {}, _num(st.get("state"))
        if (st["entity_id"].startswith("sensor.") and at.get("device_class") == "power" and at.get("unit_of_measurement") in ("W", "kW")
                and v is not None and st["entity_id"] not in assegnate):
            fuori.append({"nome": re.sub(r"\s+(potenza|power)$", "", at.get("friendly_name") or st["entity_id"], flags=re.I),
                          "watt": round(v * (1000 if at["unit_of_measurement"] == "kW" else 1))})
    return fuori


def tutte_le_prese():
    return [p for s in stanze().values() for p in s["prese"]] + _memo["sciolte"]


def stanze(fresche=False):
    if not collegata():
        return {}
    with _lucchetto:
        if not fresche and time.time() - _memo["t"] < 10:
            return _memo["stanze"]
        try:
            if time.time() - _memo["t_aree"] > 300 or not _memo["aree"]:      # le aree cambiano di rado
                _memo.update(aree=ha("template", {"template": AREE}), t_aree=time.time())
            stati = ha("states")
            _memo.update(stanze=riassumi(_memo["aree"], stati), sciolte=senza_stanza(_memo["aree"], stati), errore="")
        except Exception as e:
            if not _memo["errore"]:
                print("Home Assistant non risponde:", type(e).__name__, flush=True)
            _memo["errore"] = type(e).__name__
            if fresche:
                raise
        finally:
            _memo["t"] = time.time()
        return _memo["stanze"]


def per_schermo():
    """Quello che serve alla grafica: niente codici dei dispositivi."""
    if not collegata():
        return None
    s = stanze()
    return {"stanze": {n: {"attuale": x["attuale"], "obiettivo": x["obiettivo"], "scalda": x["scalda"], "umidita": x["umidita"],
                           "co2": x["co2"], "luci": len(x["luci"]), "accese": sum(l["accesa"] for l in x["luci"])} for n, x in s.items()},
            "minima": MINIMO, "massima": MASSIMO, "comandi": comandi_permessi(), "errore": _memo["errore"],
            "aggiornato": time.strftime("%H:%M", time.localtime(_memo["t"]))}


# ------------------------------------------------------------------------------------------- comandi ---
def bello(g):
    return f"{g:g}".replace(".", ",")


def luci(accendi, nomi):
    ids = [l["id"] for n in nomi for l in stanze().get(n, {}).get("luci", [])]
    if not ids:
        return "Non trovo luci in quella stanza."
    ha("services/light/turn_" + ("on" if accendi else "off"), {"entity_id": ids})
    time.sleep(1)
    ora = {l["id"]: l for s in stanze(True).values() for l in s["luci"]}
    male = [ora[i]["nome"] if i in ora else i for i in ids if i not in ora or ora[i]["accesa"] != accendi]
    if male:
        return "Ho mandato il comando, ma non vedo il cambio: " + ", ".join(male) + "."
    return f"Luci {'accese' if accendi else 'spente'}, {titolo()}."


def imposta(piano):
    """{"Soggiorno": 20.5}: i gradi, sempre entro i limiti. Restituisce la frase con l'esito vero."""
    s, scelti = stanze(), {}
    for nome, g in piano.items():
        g = _num(g)
        ids = [t["id"] for t in s.get(nome, {}).get("termostati", []) if t["obiettivo"] is not None]
        if ids and g is not None:
            scelti[nome] = (ids, max(MINIMO, min(MASSIMO, round(g * 2) / 2)))
    if not scelti:
        return "Non trovo termostati da regolare."
    for ids, g in scelti.values():
        ha("services/climate/set_temperature", {"entity_id": ids, "temperature": g})
    time.sleep(1)
    ora = {t["id"]: t["obiettivo"] for x in stanze(True).values() for t in x["termostati"]}
    male = [n for n, (ids, g) in scelti.items() if any(ora.get(i) != g for i in ids)]
    if male:
        return "Ho mandato il comando, ma non vedo il cambio in " + ", ".join(male) + ". Meglio controllare."
    return "Fatto: " + ", ".join(f"{n} a {bello(g)} gradi" for n, (_, g) in scelti.items()) + "."


def _quali(frase):
    """Le stanze nominate, nell'ordine in cui sono dette. «Camera da letto» vince su «camera»."""
    posti = [(x.start(), x.end(), n) for n in stanze() for x in re.finditer(r"\b" + re.escape(personale._norm(n)) + r"\b", frase)]
    fuori = [(a, n) for a, b, n in posti if not any(c <= a and b <= d and (c, d) != (a, b) for c, d, _ in posti)]
    return list(dict.fromkeys(n for _, n in sorted(fuori)))


def _proponi(nome, gradi):
    if stanze()[nome]["obiettivo"] is None:
        return f"In {nome} non vedo un termostato acceso."
    if not MINIMO <= gradi <= MASSIMO:
        return f"Resto tra {bello(MINIMO)} e {bello(MASSIMO)} gradi, {titolo()}."
    _proposta.update(piano={nome: gradi}, scade=time.time() + 60)
    return f"Porto {nome} a {bello(gradi)} gradi. Confermo?"


def gestisci(messaggio, puo_comandare=True):
    """Le frasi sulla casa. None = non è per me."""
    if not collegata():
        return None
    f = personale._senza_nome(messaggio)
    with _lucchetto:
        if _proposta and puo_comandare:
            p = dict(_proposta)
            _proposta.clear()                       # qualunque altra frase annulla
            if f in SI and time.time() < p["scade"]:
                return imposta(p["piano"])
            if f in NO:
                return f"Come desidera, {titolo()}. Non tocco niente."
    comando = None
    m = re.match(r"(?:per favore |puoi |mi )*(accend\w*|spegn\w*)\b.*\bluc[ei]\b", f)
    if m:
        comando = ("luci", m.group(1).startswith("accend"))
    g = re.match(r"(?:per favore |puoi )*(?:mett\w*|port\w*|impost\w*|alz\w*|abbass\w*)\b.*?\ba (\d{1,2})(?: e (mezzo)| (5))?(?: gradi)?(?: e (mezzo))?\b", f)
    if g and not comando:
        comando = ("gradi", float(g.group(1)) + (.5 if g.group(2) or g.group(3) or g.group(4) else 0))
    fc = re.search(r"\b(?:ho|fa|sento) (?:un po di |troppo |molto |tanto )?(freddo|caldo)\b", f)
    if fc and not comando:
        comando = ("sento", 1 if fc.group(1) == "freddo" else -1)
    r = re.match(r"(?:per favore |puoi )*(alz|abbass)\w*\b.*\bdi (un|mezzo|due|1|2) grad", f)
    if r and not comando:
        comando = ("sento", {"mezzo": .5, "due": 2, "2": 2}.get(r.group(2), 1) * (1 if r.group(1) == "alz" else -1))
    if comando and re.search(r"\bfuori\b", f):
        comando = None
    if comando:
        nomi = _quali(re.split(r" e (?=(?:mett|port|impost|alz|abbass|accend|spegn|dimm|ricord)\w* )", f)[0])     # un comando alla volta
        nome = nomi[0] if nomi else None
        tutte = bool(re.search(r"\b(tutte|tutta la casa|casa)\b", f))
        if not nome and not (comando[0] == "luci"):
            return None                             # niente stanza: ci pensa il cervello
        if not comandi_permessi():
            return "Vedo la casa ma non ho il permesso di comandarla: nel file .env scriva HA_COMANDI=si e mi riavvii."
        if not puo_comandare:
            return "Da questo dispositivo non posso comandare la casa: serve il computer dove giro, o la rete Tailscale."
        if comando[0] == "luci":
            if not nome and not tutte:
                return "In quale stanza? Oppure mi dica: tutte le luci."
            if re.search(r"\b(tranne|meno|eccetto|escluso|esclusa)\b", f):       # «tutte tranne lo studio»
                if not (nomi and tutte):
                    return "Quali luci lascio come sono?"
                nomi = [n for n in stanze() if n not in nomi]
            return luci(comando[1], nomi or list(stanze()))
        if len(nomi) > 1:
            return f"Una stanza alla volta, {titolo()}: quale?"
        if comando[0] == "gradi":
            return _proponi(nome, comando[1])
        ob = stanze()[nome]["obiettivo"]
        return f"In {nome} non vedo un termostato acceso." if ob is None else _proponi(nome, ob + comando[1])
    if re.search(r"\b(temperatur[ae]|quanti gradi|che gradi)\b", f) and not re.search(r"\b(fuori|domani|oggi|meteo)\b", f):
        nomi = _quali(f)
        if nomi or re.search(r"\b(casa|stanze|dentro)\b", f):
            lette = [(n, s["attuale"]) for n, s in stanze().items() if s["attuale"] is not None and (not nomi or n in nomi)]
            return ", ".join(f"{n} {bello(t)} gradi" for n, t in lette) + "." if lette else "Non vedo termometri."
    if re.search(r"\b(consum\w+|quanta (corrente|energia))\b", f):
        presa = next((p for p in tutte_le_prese() if any(re.search(r"\b" + w + r"\b", f) for w in personale._norm(p["nome"]).split() if len(w) > 4)), None)
        if presa:
            return f"{presa['nome']}: {presa['watt']} watt in questo momento."
        if not re.search(r"\b(casa|sto|stiamo|adesso|ora|oggi)\b", f):
            return None                             # «quanto consuma una lampadina?» è una domanda da cervello
        e = energia()
        if not e:
            return "Non vedo prese che misurano i consumi."
        euro = f", circa {e['euro']:.2f} euro".replace(".", ",") if e.get("euro") else ""
        return (f"In questo momento {e['watt']} watt" + (f"; il più affamato è {e['prese'][0]['nome']} con {e['prese'][0]['watt']}" if e["prese"] else "")
                + f". Oggi {bello(round(e['kwh'], 1))} chilowattora{euro}.")
    return None


# ------------------------------------------------------------------------------------------- consumi ---
def _leggi_energia():
    try:
        return json.loads(FILE_ENERGIA.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def segna_energia(watt, adesso=None):
    """Somma i watt nel tempo: wattora per ogni ora (se ne tengono 48) e totale di oggi."""
    adesso = adesso or time.time()
    d = _leggi_energia()
    ore, passati = d.get("ore", {}), min(max(0, adesso - d.get("t", adesso)), 300)     # computer spento: niente consumi inventati
    chiave = time.strftime("%Y-%m-%d %H", time.localtime(adesso))
    ore[chiave] = round(ore.get(chiave, 0) + watt * passati / 3600, 2)
    d = {"t": adesso, "ore": dict(sorted(ore.items())[-48:])}
    nuovo = FILE_ENERGIA.with_suffix(".nuovo")
    nuovo.write_text(json.dumps(d), encoding="utf-8")
    nuovo.replace(FILE_ENERGIA)
    return d


def energia(adesso=None):
    prese = sorted(tutte_le_prese(), key=lambda p: -p["watt"])
    if not prese:
        return None
    adesso, ore = adesso or time.time(), _leggi_energia().get("ore", {})
    oggi = time.strftime("%Y-%m-%d", time.localtime(adesso))
    kwh = sum(v for k, v in ore.items() if k.startswith(oggi)) / 1000
    ultime = [time.localtime(adesso - 3600 * i) for i in range(11, -1, -1)]
    return {"watt": sum(p["watt"] for p in prese), "prese": prese[:8], "kwh": round(kwh, 2), "euro": round(kwh * COSTO, 2) if COSTO else None,
            "ore": [{"ora": time.strftime("%H", t), "wh": round(ore.get(time.strftime("%Y-%m-%d %H", t), 0))} for t in ultime]}


def ciclo():
    """In sottofondo, ogni minuto."""
    while True:
        try:
            prese = [p["watt"] for p in tutte_le_prese()]
            if prese and not _memo["errore"]:
                segna_energia(sum(prese))
        except Exception as e:
            print("Consumi:", type(e).__name__, flush=True)
        time.sleep(60)
