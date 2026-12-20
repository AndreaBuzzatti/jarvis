"""MARK II – Jarvis sul telefono: i riquadri, adatti a chiunque.

La pagina /telefono mostra dei riquadri, e ognuno compare solo se c'è quello che serve per riempirlo:
  avvisi    sempre (se non c'è niente: "tutto tranquillo")
  meteo     se nel .env ci sono LAT e LON
  agenda    se nel .env c'è CALENDARIO_ICAL (l'indirizzo segreto iCal di Google Calendar, o di un altro calendario)
  casa      se nel .env ci sono HA_URL e HA_TOKEN (Home Assistant): stanze con temperatura/umidità/CO2,
            chi c'è in casa, luci accese, finestre aperte. Tutto letto dalle AREE di Home Assistant: niente nomi
            scritti qui dentro. SOLO LETTURA: da qui Jarvis non comanda nessun dispositivo.
  appunti   se ci sono appunti ("Jarvis, appunta che...")
  servizi   sempre: cosa è acceso e cosa no
Ordine e scelta dei riquadri: personalizza/telefono.txt (es. "meteo, agenda, avvisi, casa"). Senza il file, ordine
di partenza e Jarvis mostra quello che trova.
"""
import json, re, threading, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
except ImportError:                     # pragma: no cover
    ZoneInfo = None

CARTELLA = Path(__file__).resolve().parent
FILE_ORDINE = CARTELLA / "personalizza" / "telefono.txt"
NOTE = CARTELLA / "cervello" / "note.md"
TUTTI = ("avvisi", "meteo", "agenda", "casa", "appunti", "servizi")
SINONIMI = {"calendario": "agenda", "impegni": "agenda", "note": "appunti", "domotica": "casa", "stato": "servizi",
            "tempo": "meteo"}
CO2_ALTA = 1200                         # ppm: oltre, "aprire la finestra"
_cache = {}
_lucchetto = threading.Lock()


def _in_cache(chiave, secondi, funzione):
    """Il risultato di funzione() rifatto al massimo ogni tot secondi (il telefono chiede ogni 30 s)."""
    with _lucchetto:
        c = _cache.get(chiave)
        if c and time.time() - c[0] < secondi:
            return c[1]
    try:
        valore = funzione()
    except Exception as e:
        print(f"Telefono, {chiave} non disponibile:", str(e)[:120], flush=True)
        valore = c[1] if c else None            # meglio il dato di prima che niente
    with _lucchetto:
        _cache[chiave] = (time.time(), valore)
    return valore


def _get(url, intestazioni=None, timeout=6):
    req = urllib.request.Request(url, headers=dict({"User-Agent": "jarvis"}, **(intestazioni or {})))
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


# ------------------------------------------------------------------------------------------- ordine ---
def ordine():
    """I riquadri scelti in personalizza/telefono.txt (virgole o righe; # = commento), se no tutti."""
    try:
        testo = FILE_ORDINE.read_text(encoding="utf-8-sig")
    except OSError:
        return list(TUTTI)
    scelti = []
    for pezzo in re.split(r"[,\n;]", re.sub(r"#.*", "", testo)):
        nome = SINONIMI.get(pezzo.strip().lower(), pezzo.strip().lower())
        if nome in TUTTI and nome not in scelti:
            scelti.append(nome)
    return scelti or list(TUTTI)


# -------------------------------------------------------------------------------------------- meteo ---
METEO = {0: "Sereno", 1: "Quasi sereno", 2: "Poco nuvoloso", 3: "Coperto", 45: "Nebbia", 48: "Nebbia con brina",
         51: "Pioviggine leggera", 53: "Pioviggine", 55: "Pioviggine intensa", 56: "Pioviggine gelata",
         57: "Pioviggine gelata", 61: "Pioggia debole", 63: "Pioggia", 65: "Pioggia forte", 66: "Pioggia gelata",
         67: "Pioggia gelata", 71: "Neve debole", 73: "Neve", 75: "Neve forte", 77: "Nevischio", 80: "Rovesci",
         81: "Rovesci", 82: "Rovesci forti", 85: "Rovesci di neve", 86: "Rovesci di neve", 95: "Temporale",
         96: "Temporale con grandine", 99: "Temporale con grandine"}


def meteo(env):
    if not (env.get("LAT") and env.get("LON")):
        return None

    def leggi():
        u = ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s&current=temperature_2m,weather_code,"
             "relative_humidity_2m,wind_speed_10m&daily=temperature_2m_max,temperature_2m_min,"
             "precipitation_probability_max&timezone=auto&forecast_days=2"
             % (float(env["LAT"]), float(env["LON"])))
        d = json.loads(_get(u))
        c, g = d["current"], d["daily"]
        return {"gradi": round(c["temperature_2m"]), "cielo": METEO.get(c["weather_code"], "Variabile"),
                "min": round(g["temperature_2m_min"][0]), "max": round(g["temperature_2m_max"][0]),
                "pioggia": g["precipitation_probability_max"][0], "umidita": c["relative_humidity_2m"],
                "vento": round(c["wind_speed_10m"]),
                "domani": {"min": round(g["temperature_2m_min"][1]), "max": round(g["temperature_2m_max"][1]),
                           "pioggia": g["precipitation_probability_max"][1]}}
    return _in_cache("meteo", 600, leggi)


# ------------------------------------------------------------------------------------------- agenda ---
def _righe_ical(testo):
    """Le righe del calendario, con quelle spezzate (che iniziano con uno spazio) rimesse insieme."""
    righe = []
    for r in testo.replace("\r\n", "\n").split("\n"):
        if r[:1] in (" ", "\t") and righe:
            righe[-1] += r[1:]
        elif r:
            righe.append(r)
    return righe


def _quando(chiave, valore, locale):
    """DTSTART;TZID=Europe/Rome:20261220T100000 → (datetime nell'ora di casa, tutto_il_giorno)."""
    parametri = dict(p.split("=", 1) for p in chiave.split(";")[1:] if "=" in p)
    valore = valore.strip()
    if parametri.get("VALUE") == "DATE" or len(valore) == 8:
        return datetime.strptime(valore[:8], "%Y%m%d"), True
    d = datetime.strptime(valore[:15], "%Y%m%dT%H%M%S")
    if valore.endswith("Z") and ZoneInfo:
        d = d.replace(tzinfo=ZoneInfo("UTC"))
    elif parametri.get("TZID") and ZoneInfo:
        try:
            d = d.replace(tzinfo=ZoneInfo(parametri["TZID"].strip('"')))
        except Exception:
            return d, False
    else:
        return d, False                         # ora "fluttuante": è già quella di casa
    return d.astimezone(locale).replace(tzinfo=None), False


def _testo_ical(v):
    return v.replace("\\n", " ").replace("\\,", ",").replace("\\;", ";").replace("\\\\", "\\").strip()


GIORNI_ICAL = {"MO": 0, "TU": 1, "WE": 2, "TH": 3, "FR": 4, "SA": 5, "SU": 6}


def _ripetizioni(inizio, regola, fino_a):
    """Le date di un evento che si ripete (RRULE: giornaliero, settimanale, mensile, annuale) fino a fino_a."""
    r = dict(p.split("=", 1) for p in regola.split(";") if "=" in p)
    freq, passo = r.get("FREQ", ""), int(r.get("INTERVAL", "1") or 1)
    conta = int(r["COUNT"]) if r.get("COUNT") else None
    limite = fino_a
    if r.get("UNTIL"):
        try:
            limite = min(limite, datetime.strptime(r["UNTIL"][:8], "%Y%m%d") + timedelta(days=1))
        except ValueError:
            pass
    giorni = sorted(GIORNI_ICAL[g[-2:]] for g in r.get("BYDAY", "").split(",") if g[-2:] in GIORNI_ICAL)
    fatte, n = [], 0
    if freq == "WEEKLY" and giorni:
        lunedi = inizio - timedelta(days=inizio.weekday())
        settimana = 0
        while n < 3000:
            for g in giorni:
                d = lunedi + timedelta(weeks=settimana, days=g)
                if d < inizio:
                    continue
                if d >= limite or (conta is not None and len(fatte) >= conta):
                    return fatte
                fatte.append(d)
            settimana += passo
            n += 1
        return fatte
    d = inizio
    while d < limite and (conta is None or len(fatte) < conta) and n < 20000:
        fatte.append(d)
        n += 1
        if freq == "DAILY":
            d = inizio + timedelta(days=passo * n)
        elif freq == "WEEKLY":
            d = inizio + timedelta(weeks=passo * n)
        elif freq == "MONTHLY":
            mese = inizio.month - 1 + passo * n
            try:
                d = inizio.replace(year=inizio.year + mese // 12, month=mese % 12 + 1)
            except ValueError:                  # il 31 in un mese che non ce l'ha: salto
                continue
        elif freq == "YEARLY":
            try:
                d = inizio.replace(year=inizio.year + passo * n)
            except ValueError:                  # 29 febbraio
                continue
        else:
            break
    return fatte


def eventi_ical(testo, oggi, giorni=2, fuso="Europe/Rome"):
    """Gli eventi da oggi per tot giorni: [{"giorno": 0/1, "ora": "09:30" o "", "titolo", "luogo"}]."""
    locale = ZoneInfo(fuso) if ZoneInfo else None
    inizio_finestra = datetime.combine(oggi, datetime.min.time())
    fine_finestra = inizio_finestra + timedelta(days=giorni)
    eventi, spostati, ev = [], set(), None
    for riga in _righe_ical(testo):
        chiave, _, valore = riga.partition(":")
        nome = chiave.split(";")[0].upper()
        if riga.startswith("BEGIN:VEVENT"):
            ev = {"esclusi": set()}
        elif riga.startswith("END:VEVENT") and ev is not None:
            if "inizio" in ev:
                eventi.append(ev)
            ev = None
        elif ev is None:
            continue
        elif nome == "DTSTART":
            ev["inizio"], ev["giornata"] = _quando(chiave, valore, locale)
        elif nome == "DTEND":
            ev["fine"], _ = _quando(chiave, valore, locale)
        elif nome == "SUMMARY":
            ev["titolo"] = _testo_ical(valore)
        elif nome == "LOCATION":
            ev["luogo"] = _testo_ical(valore)
        elif nome == "RRULE":
            ev["regola"] = valore
        elif nome == "EXDATE":
            for v in valore.split(","):
                ev["esclusi"].add(_quando(chiave, v, locale)[0])
        elif nome == "RECURRENCE-ID":
            ev["sposta"] = _quando(chiave, valore, locale)[0]
        elif nome == "UID":
            ev["uid"] = valore
        elif nome == "STATUS" and valore.strip().upper() == "CANCELLED":
            ev["annullato"] = True
    for e in eventi:                             # istanze modificate: tolgo quella originale della serie
        if e.get("sposta"):
            spostati.add((e.get("uid"), e["sposta"]))
    fuori = []
    for e in eventi:
        durata = (e.get("fine") or e["inizio"] + timedelta(days=1 if e["giornata"] else 0)) - e["inizio"]
        date_ev = _ripetizioni(e["inizio"], e["regola"], fine_finestra) if e.get("regola") else [e["inizio"]]
        for d in date_ev:
            if d in e["esclusi"] or (not e.get("sposta") and (e.get("uid"), d) in spostati) or e.get("annullato"):
                continue
            fine = d + max(durata, timedelta(minutes=1))
            if fine <= inizio_finestra or d >= fine_finestra:
                continue
            for g in range(giorni):              # un evento di più giorni compare in ognuno
                giorno = inizio_finestra + timedelta(days=g)
                if d < giorno + timedelta(days=1) and fine > giorno:
                    fuori.append({"giorno": g, "ora": "" if e["giornata"] or d < giorno else d.strftime("%H:%M"),
                                  "titolo": e.get("titolo") or "(senza titolo)", "luogo": e.get("luogo", "")[:60]})
    fuori.sort(key=lambda x: (x["giorno"], x["ora"], x["titolo"]))   # prima quelli di tutto il giorno
    return fuori


def agenda(env):
    indirizzi = [u.strip() for u in env.get("CALENDARIO_ICAL", "").split(",") if u.strip()]
    if not indirizzi:
        return None

    def leggi():
        tutti = []
        for u in indirizzi:
            if u.startswith("webcal://"):
                u = "https://" + u[len("webcal://"):]
            tutti += eventi_ical(_get(u, timeout=10).decode("utf-8", errors="replace"), date.today())
        tutti.sort(key=lambda x: (x["giorno"], x["ora"] or "", x["titolo"]))
        return {"oggi": [e for e in tutti if e["giorno"] == 0], "domani": [e for e in tutti if e["giorno"] == 1]}
    return _in_cache("agenda", 600, leggi)


# -------------------------------------------------------------------------------------------- casa ---
_TEMPLATE_AREE = ("{% set ns = namespace(r=[]) %}{% for a in areas() %}{% set ns.r = ns.r + "
                  "[{'nome': area_name(a), 'entita': area_entities(a)}] %}{% endfor %}{{ ns.r | tojson }}")


def _numero(s):
    try:
        v = float(s)
        return v if v == v else None            # niente NaN
    except (TypeError, ValueError):
        return None


def riassumi_casa(aree, stati):
    """Dalle aree e dagli stati di Home Assistant: stanze, persone, luci accese, finestre aperte. Niente nomi fissi."""
    per_id = {s["entity_id"]: s for s in stati}
    stanze = []
    for a in aree:
        misure = {"temp": [], "umidita": [], "co2": []}
        obiettivo = None
        for eid in a.get("entita", []):
            s = per_id.get(eid)
            if not s or s.get("state") in ("unavailable", "unknown", None):
                continue
            at = s.get("attributes", {})
            classe = at.get("device_class")
            if eid.startswith("sensor."):
                v = _numero(s["state"])
                if v is None:
                    continue
                if classe == "temperature" and -30 < v < 60:
                    misure["temp"].append(v)
                elif classe == "humidity" and 0 <= v <= 100:
                    misure["umidita"].append(v)
                elif classe == "carbon_dioxide" and 200 < v < 10000:
                    misure["co2"].append(v)
            elif eid.startswith("climate."):
                if _numero(at.get("current_temperature")) is not None and not misure["temp"]:
                    misure["temp"].append(_numero(at["current_temperature"]))
                if _numero(at.get("temperature")) is not None and s["state"] != "off":
                    obiettivo = _numero(at["temperature"])
        if not any(misure.values()):
            continue
        media = lambda xs: sum(xs) / len(xs) if xs else None
        t, u, c = media(misure["temp"]), media(misure["umidita"]), media(misure["co2"])
        stanze.append({"nome": a["nome"], "temp": round(t, 1) if t is not None else None,
                       "umidita": round(u) if u is not None else None, "co2": round(c) if c is not None else None,
                       "obiettivo": obiettivo})
    persone = [{"nome": s.get("attributes", {}).get("friendly_name") or s["entity_id"][7:],
                "in_casa": s.get("state") == "home"}
               for s in stati if s["entity_id"].startswith("person.")]
    luci = [s for s in stati if s["entity_id"].startswith("light.") and s.get("state") == "on"]
    aperte = [s.get("attributes", {}).get("friendly_name") or s["entity_id"]
              for s in stati if s["entity_id"].startswith("binary_sensor.") and s.get("state") == "on"
              and s.get("attributes", {}).get("device_class") in ("window", "door", "garage_door", "opening")]
    if not (stanze or persone or luci or aperte):
        return None
    return {"stanze": stanze, "persone": persone, "luci_accese": len(luci), "aperte": aperte}


def casa(env):
    url, token = env.get("HA_URL", "").rstrip("/"), env.get("HA_TOKEN", "")
    if not (url and token):
        return None

    def leggi():
        aut = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
        req = urllib.request.Request(url + "/api/template", json.dumps({"template": _TEMPLATE_AREE}).encode(),
                                     dict(aut, **{"User-Agent": "jarvis"}))
        with urllib.request.urlopen(req, timeout=6) as r:
            aree = json.loads(r.read())
        stati = json.loads(_get(url + "/api/states", aut))
        return riassumi_casa(aree, stati)
    return _in_cache("casa", 30, leggi)


# ------------------------------------------------------------------------------------------ appunti ---
def appunti(quanti=5):
    try:
        righe = [r[2:].strip() for r in NOTE.read_text(encoding="utf-8", errors="ignore").splitlines() if r.startswith("- ")]
    except OSError:
        return None
    fuori = []
    for r in righe[-quanti:][::-1]:
        m = re.match(r"(\d{2}/\d{2}/\d{4}) (\d{2}:\d{2}) (.*)", r)
        fuori.append({"data": m.group(1)[:5] if m else "", "testo": (m.group(3) if m else r)[:160]})
    return fuori or None


# ------------------------------------------------------------------------------------------- avvisi ---
def avvisi(posta, servizi, dati_casa):
    fuori = []
    for s in servizi:
        if s.get("nota") == "chiave sbagliata":
            fuori.append({"tipo": "errore", "testo": f"{s['nome']}: la chiave nel file .env non funziona."})
    if dati_casa:
        for st in dati_casa["stanze"]:
            if st.get("co2") and st["co2"] >= CO2_ALTA:
                fuori.append({"tipo": "casa", "testo": f"{st['nome']}: aria pesante ({st['co2']} ppm), meglio aprire."})
        for nome in dati_casa["aperte"]:
            fuori.append({"tipo": "casa", "testo": f"Aperta: {nome}."})
        if dati_casa["persone"] and not any(p["in_casa"] for p in dati_casa["persone"]) and dati_casa["luci_accese"]:
            n = dati_casa["luci_accese"]
            fuori.append({"tipo": "casa", "testo": f"Nessuno in casa e {n} {'luce accesa' if n == 1 else 'luci accese'}."})
    for testo in posta[:3]:
        fuori.append({"tipo": "posta", "testo": testo[:220]})
    return fuori


# --------------------------------------------------------------------------------------------- tutto ---
def dati(env, servizi, posta):
    """Tutto quello che serve alla pagina /telefono, con l'elenco dei riquadri da mostrare nell'ordine giusto."""
    with ThreadPoolExecutor(3) as ex:            # meteo, agenda e casa insieme: il più lento decide
        f_meteo, f_agenda, f_casa = ex.submit(meteo, env), ex.submit(agenda, env), ex.submit(casa, env)
        r = {"meteo": f_meteo.result(), "agenda": f_agenda.result(), "casa": f_casa.result()}
    r["appunti"] = appunti()
    servizi = list(servizi) + [
        {"nome": "Meteo", "ok": bool(r["meteo"]), "nota": "" if env.get("LAT") else "facoltativo: LAT e LON"},
        {"nome": "Agenda", "ok": bool(r["agenda"] is not None),
         "nota": "" if env.get("CALENDARIO_ICAL") else "facoltativa: CALENDARIO_ICAL"},
        {"nome": "Home Assistant", "ok": bool(r["casa"]),
         "nota": "" if env.get("HA_URL") else "facoltativo: HA_URL e HA_TOKEN"}]
    r["servizi"] = servizi
    r["avvisi"] = avvisi(posta, servizi, r["casa"])
    mostra = [n for n in ordine() if n in ("avvisi", "servizi") or r.get(n)]
    return {"riquadri": mostra, "dati": {n: r[n] for n in mostra}, "ora": time.strftime("%H:%M")}
