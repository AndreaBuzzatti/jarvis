"""Il contenuto delle finestre: a riposo (solo scritte luminose) e aperte (sul vetro).

Ogni finestra dice quando ha qualcosa da mostrare (`c_e`): se manca il dato non compare. Le funzioni di disegno ricevono i dati
del server; quella aperta può segnare delle zone toccabili (per esempio + e − della temperatura).
"""
import calendar
import math
from datetime import datetime

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFontMetrics, QLinearGradient, QPen

import pianta
from disegno import (AZZURRO, BIANCO, BLU, LUCE, ROSSO, TENUE, TESTO, VERDE, alfa, logo, mischia, mono, numero, orbitron, scritta, taglia)

SX, DX, SU = Qt.AlignmentFlag.AlignLeft, Qt.AlignmentFlag.AlignRight, Qt.AlignmentFlag.AlignTop
CENTRO = Qt.AlignmentFlag.AlignHCenter
AMBRA, CALDO = QColor(255, 179, 92), QColor(255, 70, 70)
GIORNI = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"]


def F(D, nome, base=None):
    return D["finestre"].get(nome) or ({} if base is None else base)


def gradi(v):
    try:
        return f"{float(v):.1f}°".replace(".", ",")
    except (TypeError, ValueError):
        return "–"


def etichetta_rossa(p, x, y, testo, font, destra=False, alto=22, margine=8, a=225):
    """MARK III: scritta bianca su un rettangolo rosso (come i cartellini dei film). Restituisce la larghezza."""
    larg = QFontMetrics(font).horizontalAdvance(testo) + 2 * margine
    r = QRectF(x - larg if destra else x, y, larg, alto)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(alfa(ROSSO, a))
    p.drawRect(r)
    scritta(p, r, testo, font, BIANCO, Qt.AlignmentFlag.AlignCenter)
    return larg


def titolo_finestra(p, x, y, w, testo, destra=False, D=None):
    font = orbitron(13, spazio=4)
    if D and D.get("mark") == 3:
        etichetta_rossa(p, x + w if destra else x, y - 3, testo, font, destra)
    else:
        scritta(p, QRectF(x, y, w, 20), testo, font, AZZURRO, (DX if destra else SX) | SU)


def distintivo(p, x, y, n, D, alto=22, px=13, oggi=False):
    """La crescita di oggi: "▲ +12". Nel MARK III su un cartellino rosso, nel MARK II in verde."""
    if not n or n <= 0:
        return 0
    testo = f"▲ +{numero(n)}" + (" OGGI" if oggi else "")
    font = orbitron(px)
    if D.get("mark") == 3:
        return etichetta_rossa(p, x, y, testo, font, alto=alto, margine=7)
    scritta(p, QRectF(x, y, 400, alto), testo, font, VERDE, SX | Qt.AlignmentFlag.AlignVCenter)
    return QFontMetrics(font).horizontalAdvance(testo)


def chiudi(p, w, zone):
    r = QRectF(w - 62, 18, 40, 40)
    p.setPen(QPen(alfa(LUCE, 170), 2))
    p.drawLine(r.topLeft() + QPointF(12, 12), r.bottomRight() - QPointF(12, 12))
    p.drawLine(r.topRight() + QPointF(-12, 12), r.bottomLeft() + QPointF(12, -12))
    zone.append((r.adjusted(-10, -10, 10, 10), ("chiudi",)))


def testa(p, w, testo, tipo=None, D=None):
    x = 40
    if tipo:
        logo(p, tipo, QRectF(40, 26, 40, 40))
        x = 92
    if D and D.get("mark") == 3:                    # MARK III: titolo su cartellino rosso, trattino rosso sotto
        etichetta_rossa(p, x, 30, testo, orbitron(17, spazio=5), alto=32, margine=12)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(alfa(ROSSO, 230))
        p.drawRect(QRectF(x, 70, 18, 3))
    else:
        scritta(p, QRectF(x, 36, w - x - 80, 24), testo, orbitron(16, spazio=5), AZZURRO)


def tasto(p, r, testo, D, zone, cosa):
    """Un tasto dentro una finestra (come ASCOLTA e UPGRADE in basso): bordo luminoso, d'oro nel MARK III."""
    p.setPen(QPen(alfa(QColor(255, 200, 90), 220) if D.get("mark") == 3 else alfa(LUCE, 170), 1.6))
    p.setBrush(alfa(BLU, 34))
    p.drawRoundedRect(r, 14, 14)
    scritta(p, r, testo, orbitron(14, spazio=4), BIANCO, Qt.AlignmentFlag.AlignCenter)
    zone.append((r.adjusted(-8, -8, 8, 8), cosa))


def pagina(D):
    """La pagina scelta con le frecce SU e GIÙ a fianco della finestra (0 = la prima)."""
    return int((D or {}).get("pagina") or 0)


def segna_pagine(D, n):
    """Dice all'interfaccia quante pagine ha la finestra (per le frecce e la barretta)."""
    i = (D or {}).get("info")
    if i is not None:
        i["pagine"] = max(1, int(n))


def _tasto_colore(p, r, testo, c, zone, cosa, acceso=False):
    p.setPen(QPen(alfa(c, 255 if acceso else 150), 2.4 if acceso else 1.4))
    p.setBrush(alfa(c, 70 if acceso else 22))
    p.drawRoundedRect(r, 16, 16)
    scritta(p, r, testo, orbitron(13, spazio=3), BIANCO, Qt.AlignmentFlag.AlignCenter)
    zone.append((r.adjusted(-6, -6, 6, 6), cosa))


def euro(x):
    return f"{x:.2f} €".replace(".", ",")


def colore_co2(co2):
    return BIANCO if co2 < 1000 else AMBRA if co2 < 1400 else ROSSO


def impegni(D):
    a = F(D, "agenda")
    return [("oggi", e) for e in a.get("oggi") or []] + [("domani", e) for e in a.get("domani") or []]


# ================================================================= a riposo
def r_ora(p, w, h, D):
    t = datetime.now()
    scritta(p, QRectF(0, 0, w, 54), t.strftime("%H:%M"), orbitron(46), BIANCO, DX | SU)
    scritta(p, QRectF(0, 58, w, 22), f"{GIORNI[t.weekday()]} {t.day} {MESI[t.month - 1]}", mono(15), TENUE, DX | SU)


def r_meteo(p, w, h, D):
    m = F(D, "meteo")
    titolo_finestra(p, 0, 0, w, "METEO", True, D)
    scritta(p, QRectF(0, 24, w, 40), f"{m.get('gradi', '–')}°", orbitron(30), BIANCO, DX | SU)
    scritta(p, QRectF(0, 64, w, 20), f"{m.get('cielo', '')} · {m.get('min')}–{m.get('max')}° · pioggia {m.get('pioggia') or 0}%".lower(), mono(13), TENUE, DX | SU)


def _con_gradi(D):
    return [(n, s) for n, s in F(F0(D), "stanze").items() if s.get("attuale") is not None]


def F0(D):
    return {"finestre": F(D, "casa")}


def r_casa(p, w, h, D):
    casa, stanze = F(D, "casa"), _con_gradi(D)
    titolo_finestra(p, 0, 0, w, "CASA", True, D)
    if casa.get("errore") or not stanze:
        scritta(p, QRectF(0, 30, w, 60), "Home Assistant non risponde" if casa.get("errore") else "Nessun termometro nelle aree", mono(14), TENUE, DX | SU)
        return
    nome, s = stanze[0]
    scritta(p, QRectF(0, 22, w, 50), gradi(s["attuale"]), orbitron(40), BIANCO, DX | SU)
    accese = sum(x.get("accese") or 0 for x in casa["stanze"].values())
    luci = "luci spente" if not accese else "1 luce accesa" if accese == 1 else f"{accese} luci accese"
    scritta(p, QRectF(0, 72, w, 20), taglia(p, f"{nome.lower()} · {luci}", mono(14), w), mono(14), TENUE, DX | SU)
    for i, (nome, s) in enumerate(stanze[1:4]):
        y = 100 + 27 * i
        scritta(p, QRectF(0, y, w - 90, 24), taglia(p, nome.lower(), mono(16), w - 90), mono(16), TESTO, DX | SU)
        scritta(p, QRectF(0, y, w, 24), gradi(s["attuale"]), mono(16, 700), CALDO if s.get("scalda") else BIANCO, DX | SU)


def r_energia(p, w, h, D):
    e = F(D, "energia")
    titolo_finestra(p, 0, 0, w, "CONSUMI", True, D)
    scritta(p, QRectF(0, 24, w, 40), f"{numero(e.get('watt'))} W", orbitron(30), BIANCO, DX | SU)
    costo = f" · {euro(e['euro'])}" if e.get("euro") is not None else ""
    scritta(p, QRectF(0, 64, w, 20), f"oggi {e.get('kwh', 0):.1f} kWh".replace(".", ",") + costo, mono(13), TENUE, DX | SU)


def r_agenda(p, w, h, D):
    lista = impegni(D)
    quando = lista[0][0] if lista else "oggi"
    titolo_finestra(p, 0, 0, w, "AGENDA · " + quando.upper(), True, D)
    righe = [((e.get("ora") + "  ") if e.get("ora") else "") + e.get("titolo", "") for q, e in lista if q == quando] or ["Niente in agenda"]
    for i, r in enumerate(righe[:3]):
        scritta(p, QRectF(0, 28 + 24 * i, w, 22), taglia(p, r, mono(15), w), mono(15), TESTO, DX | SU)


def r_avvisi(p, w, h, D):
    avvisi = F(D, "avvisi", [])
    titolo_finestra(p, 0, 0, w, f"AVVISI · {len(avvisi)}", True, D)
    scritta(p, QRectF(0, 28, w, 44), avvisi[0]["testo"] if avvisi else "", mono(14), AMBRA, DX | SU, a_capo=True)


def r_youtube(p, w, h, D):
    y = F(D, "youtube")
    logo(p, "youtube", QRectF(2, 10, 54, 54))
    n = numero(y.get("iscritti"))
    scritta(p, QRectF(76, 6, w - 76, 40), n, orbitron(32), BIANCO)
    distintivo(p, 76 + QFontMetrics(orbitron(32)).horizontalAdvance(n) + 14, 14, y.get("crescita"), D)
    scritta(p, QRectF(76, 46, w - 76, 20), "ISCRITTI", mono(13), TENUE)


def r_conversazione(p, w, h, D):
    titolo_finestra(p, 0, 0, w, "CONVERSAZIONE", D=D)
    conv = F(D, "conversazione", [])
    if not conv:
        scritta(p, QRectF(0, 30, w, 60), "Scriva qualcosa e prema Invio, oppure tocchi ASCOLTA.", mono(14), TENUE, SX | SU, a_capo=True)
        return
    c = conv[-1]
    if c.get("tu"):
        scritta(p, QRectF(0, 30, w, 22), taglia(p, "› " + c["tu"], mono(14), w), mono(14), TENUE)
    scritta(p, QRectF(0, 54, w, h - 56), c.get("jarvis", ""), mono(14), TESTO, SX | SU, a_capo=True)


def r_posta(p, w, h, D):
    titolo_finestra(p, 0, 0, w, "MAIL", D=D)
    posta = F(D, "posta", [])
    scritta(p, QRectF(0, 24, w, 40), str(len(posta)), orbitron(30), BIANCO)
    scritta(p, QRectF(0, 64, w, 20), "importante" if len(posta) == 1 else "importanti", mono(13), TENUE)


def r_promemoria(p, w, h, D):
    titolo_finestra(p, 0, 0, w, "PROMEMORIA", D=D)
    lista = F(D, "promemoria", [])
    righe = [f"{x['quando']}  {x['cosa']}" for x in lista] or ["· " + x["testo"] for x in F(D, "appunti", [])]
    for i, r in enumerate(righe[:3]):
        scritta(p, QRectF(0, 28 + 22 * i, w, 20), taglia(p, r, mono(14), w), mono(14), TESTO)


def r_modalita(p, w, h, D):
    m = F(D, "modalita")
    titolo_finestra(p, 0, 0, w, "MODALITÀ", D=D)
    c = QColor(m.get("colore") or "#2ea8ff")
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(c)
    p.drawEllipse(QRectF(2, 36, 16, 16))
    scritta(p, QRectF(30, 28, w - 30, 36), m.get("nome") or "ASSISTENTE", orbitron(18, spazio=3), mischia(c, BIANCO, .35))


# ================================================================= aperte
def _elenco(p, x, y0, w, fondo, righe, D):
    """Righe (testo, carattere, colore, rientro) una sotto l'altra, a pagine: si sfogliano col dito, con la rotella o con le frecce."""
    pagine, y = [[]], y0
    for testo, font, colore, rientro in righe:
        alto = QFontMetrics(font).boundingRect(0, 0, int(w - rientro), 4000, int(Qt.TextFlag.TextWordWrap), testo).height() + 8
        if y + alto > fondo and pagine[-1]:
            pagine.append([])
            y = y0
        pagine[-1].append((y, min(alto, fondo - y0), testo, font, colore, rientro))
        y += alto
    segna_pagine(D, len(pagine))
    for y, alto, testo, font, colore, rientro in pagine[min(pagina(D), len(pagine) - 1)]:
        scritta(p, QRectF(x + rientro, y, w - rientro, alto), testo, font, colore, SX | SU, a_capo=True)


def a_ora(p, w, h, D, zone):
    t = datetime.now()
    testa(p, w, f"{MESI[t.month - 1].upper()} {t.year}", D=D)
    chiudi(p, w, zone)
    scritta(p, QRectF(40, 80, w - 80, 70), t.strftime("%H:%M"), orbitron(56), BIANCO)
    x0, y0, cw, ch = 40, 190, (w - 80) / 7, 52
    for i, g in enumerate("LMMGVSD"):
        scritta(p, QRectF(x0 + i * cw, y0, cw, 20), g, mono(14), TENUE, CENTRO)
    for riga, settimana in enumerate(calendar.monthcalendar(t.year, t.month)):
        for col, giorno in enumerate(settimana):
            if giorno:
                r = QRectF(x0 + col * cw, y0 + 28 + riga * ch, cw, ch)
                if giorno == t.day:
                    p.setPen(QPen(AZZURRO, 1.6))
                    p.setBrush(alfa(BLU, 50))
                    p.drawRoundedRect(r.adjusted(6, 4, -6, -4), 10, 10)
                scritta(p, r.adjusted(0, 14, 0, 0), str(giorno), mono(18), BIANCO if giorno == t.day else TESTO, CENTRO | SU)


def a_meteo(p, w, h, D, zone):
    m = F(D, "meteo")
    testa(p, w, "METEO", D=D)
    chiudi(p, w, zone)
    scritta(p, QRectF(40, 92, 300, 80), f"{m.get('gradi', '–')}°", orbitron(64), BIANCO)
    scritta(p, QRectF(300, 104, w - 340, 30), m.get("cielo", ""), mono(24), TESTO)
    scritta(p, QRectF(300, 140, w - 340, 24), f"umidità {m.get('umidita', '–')}% · vento {m.get('vento', '–')} km/h", mono(15), TENUE)
    for i, (nome, g) in enumerate((("OGGI", m), ("DOMANI", m.get("domani") or {}))):
        x = 40 + i * (w - 80) / 2
        scritta(p, QRectF(x, 210, 300, 20), nome, orbitron(13, spazio=4), AZZURRO)
        scritta(p, QRectF(x, 238, 300, 40), f"{g.get('min', '–')}° / {g.get('max', '–')}°", orbitron(26), BIANCO)
        scritta(p, QRectF(x, 282, 300, 24), f"pioggia {g.get('pioggia') or 0}%", mono(15), TENUE)


def mappa_calore(p, r, D):
    """La pianta a puntini: più grandi e più rossi dove fa caldo rispetto a quanto chiesto, e dove si sta scaldando."""
    dati = F(F0(D), "stanze")
    stanze, largo, profondo = pianta.prepara(F(D, "pianta", []), list(dati))
    k = min(r.width() / largo, r.height() / profondo)
    ox, oy = r.left() + (r.width() - largo * k) / 2, r.top() + (r.height() - profondo * k) / 2
    freddo, tiepido, caldo = QColor(0, 190, 200), QColor(60, 150, 255), QColor(255, 60, 120)
    passo = 15
    for nome, z in stanze.items():
        s = dati.get(nome) or {}
        t, ob = s.get("attuale"), s.get("obiettivo")
        base = .2 if t is None else max(0.0, min(.6, .25 + (t - (ob if ob is not None else 20)) * .1))
        q = QRectF(ox + z["x0"] * k, oy + z["y0"] * k, (z["x1"] - z["x0"]) * k, (z["y1"] - z["y0"]) * k)
        c, raggio = q.center(), max(40.0, min(q.width(), q.height()) * .45)
        p.setPen(Qt.PenStyle.NoPen)
        for i in range(int(q.width() // passo)):
            for j in range(int(q.height() // passo)):
                x, y = q.left() + passo * (i + .5), q.top() + passo * (j + .5)
                v = base + (.75 * math.exp(-((x - c.x()) ** 2 + (y - c.y()) ** 2) / (2 * raggio ** 2)) if s.get("scalda") else 0)
                v = min(1.0, v)
                p.setBrush(alfa(mischia(freddo, tiepido, v * 2) if v < .5 else mischia(tiepido, caldo, (v - .5) * 2), 120 + 120 * v))
                p.drawEllipse(QPointF(x, y), 1.3 + 3.2 * v, 1.3 + 3.2 * v)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(alfa(CALDO, 230), 2.2) if s.get("scalda") else QPen(alfa(LUCE, 110), 1))
        p.drawRect(q)
        font = orbitron(11, spazio=2)
        testo = taglia(p, z["nome"], font, q.width() - 16)
        if D.get("mark") == 3:
            larg = QFontMetrics(font).horizontalAdvance(testo) + 14
            etichetta_rossa(p, c.x() - larg / 2, q.top() + 8, testo, font, alto=18, margine=7)
        else:
            scritta(p, QRectF(q.left(), q.top() + 8, q.width(), 18), testo, font, AZZURRO, CENTRO)
        scritta(p, QRectF(q.left(), q.top() + 32, q.width(), 24), gradi(t) if t is not None else "", orbitron(15), BIANCO, CENTRO)


def _quadrato(p, r, segno, zone, cosa):
    p.setPen(QPen(alfa(AZZURRO, 170), 1.6))
    p.setBrush(alfa(BLU, 30))
    p.drawRoundedRect(r, 14, 14)
    scritta(p, r, segno, orbitron(28), BIANCO, Qt.AlignmentFlag.AlignCenter)
    zone.append((r.adjusted(-4, -6, 4, 6), cosa))


def a_casa(p, w, h, D, zone):
    casa = F(D, "casa")
    stanze, attese = list((casa.get("stanze") or {}).items()), D.get("attese", {})
    testa(p, w, "CASA", D=D)
    chiudi(p, w, zone)
    segna_pagine(D, math.ceil(len(stanze) / 4))
    y = 104
    for nome, s in stanze[min(pagina(D), max(0, math.ceil(len(stanze) / 4) - 1)) * 4:][:4]:
        ob = attese.get(nome, s.get("obiettivo"))
        p.setPen(QPen(alfa(BLU, 40), 1))
        p.drawLine(QPointF(40, y - 8), QPointF(780, y - 8))
        if s.get("scalda"):
            g = QLinearGradient(QPointF(30, 0), QPointF(790, 0))
            g.setColorAt(0, alfa(CALDO, 85))
            g.setColorAt(1, alfa(CALDO, 0))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(g)
            p.drawRoundedRect(QRectF(30, y - 4, 760, 94), 12, 12)
        scritta(p, QRectF(40, y + 10, 190, 26), taglia(p, nome, mono(20), 185), mono(20), TESTO)
        nota = "▲ scalda" if s.get("scalda") else f"CO₂ {s['co2']} ppm" if s.get("co2") else f"umidità {s['umidita']}%" if s.get("umidita") else ""
        scritta(p, QRectF(40, y + 44, 190, 20), nota, mono(13), CALDO if s.get("scalda") else colore_co2(s["co2"]) if s.get("co2") else TENUE)
        scritta(p, QRectF(232, y + 6, 160, 50), gradi(s.get("attuale")), orbitron(32), BIANCO)
        if ob is not None:
            scritta(p, QRectF(400, y + 2, 100, 20), "obiettivo", mono(12), TENUE)
            scritta(p, QRectF(400, y + 22, 100, 34), gradi(ob), orbitron(20), VERDE if nome in attese else BIANCO)
            if casa.get("comandi"):
                _quadrato(p, QRectF(500, y + 8, 60, 54), "−", zone, ("temperatura", nome, -.5))
                _quadrato(p, QRectF(570, y + 8, 60, 54), "+", zone, ("temperatura", nome, .5))
        if s.get("luci"):
            accesa, r = bool(s.get("accese")), QRectF(646, y + 8, 134, 54)
            if casa.get("comandi"):
                _tasto_colore(p, r, "LUCE " + ("ON" if accesa else "OFF"), AMBRA if accesa else BLU, zone,
                              ("frase", f"{'spegni' if accesa else 'accendi'} la luce in {nome}"), accesa)
            else:
                scritta(p, r, "luce accesa" if accesa else "luce spenta", mono(13), AMBRA if accesa else TENUE, Qt.AlignmentFlag.AlignCenter)
        y += 106
    mappa_calore(p, QRectF(830, 92, w - 870, h - 150), D)
    permesso = "" if casa.get("comandi") else " · sola lettura (HA_COMANDI nel file .env)"
    scritta(p, QRectF(40, h - 40, w - 300, 20), f"limiti {casa.get('minima', 15):g}–{casa.get('massima', 25):g} °C · aggiornato alle "
            f"{casa.get('aggiornato', '–')}{permesso}", mono(12), TENUE)


def a_energia(p, w, h, D, zone):
    e = F(D, "energia")
    testa(p, w, "CONSUMI", D=D)
    chiudi(p, w, zone)
    costo = euro(e["euro"]) if e.get("euro") is not None else "–"
    for i, (nome, valore) in enumerate((("ADESSO", f"{numero(e.get('watt'))} W"), ("OGGI", f"{e.get('kwh', 0):.1f} kWh".replace(".", ",")), ("COSTO DI OGGI", costo))):
        x = 40 + i * (w - 80) / 3
        scritta(p, QRectF(x, 96, 280, 20), nome, mono(13), TENUE)
        scritta(p, QRectF(x, 118, 300, 46), valore, orbitron(32), BIANCO)
    prese = e.get("prese") or []
    massimo, y = max([x["watt"] for x in prese] + [1]), 196
    for x in prese[:6]:
        scritta(p, QRectF(40, y, 230, 22), taglia(p, x["nome"], mono(15), 225), mono(15), TESTO)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(alfa(BLU, 45))
        p.drawRoundedRect(QRectF(280, y + 5, w - 460, 10), 5, 5)
        p.setBrush(ROSSO if D.get("mark") == 3 else BLU)
        p.drawRoundedRect(QRectF(280, y + 5, max(3, (w - 460) * x["watt"] / massimo), 10), 5, 5)
        scritta(p, QRectF(w - 170, y, 130, 22), f"{numero(x['watt'])} W", mono(15, 700), BIANCO, DX | SU)
        y += 32
    ore = e.get("ore") or []
    alto, base, massimo = h - 470, h - 62, max([x["wh"] for x in ore] + [1])
    for i, x in enumerate(ore):
        cx, a = 40 + (i + .5) * (w - 80) / len(ore), alto * x["wh"] / massimo
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(alfa(ROSSO if D.get("mark") == 3 else BLU, 190))
        p.drawRect(QRectF(cx - 18, base - a, 36, a))
        scritta(p, QRectF(cx - 40, base + 6, 80, 18), x["ora"], mono(12), TENUE, CENTRO)
        if x["wh"]:
            scritta(p, QRectF(cx - 40, base - a - 20, 80, 18), numero(x["wh"]), mono(12), TESTO, CENTRO)
    scritta(p, QRectF(40, h - 32, w - 80, 18), "wattora nelle ultime 12 ore, solo le prese che misurano", mono(12), TENUE)


def a_agenda(p, w, h, D, zone):
    testa(p, w, "AGENDA", D=D)
    chiudi(p, w, zone)
    righe = []
    for quando in ("oggi", "domani"):
        lista = [e for q, e in impegni(D) if q == quando]
        righe.append((quando.upper(), orbitron(14, spazio=4), AZZURRO, 0))
        righe += [(f"{e.get('ora') or 'tutto il giorno'}  {e.get('titolo', '')}" + (f"  ({e['luogo']})" if e.get("luogo") else ""), mono(17), TESTO, 20) for e in lista]
        righe += [] if lista else [("niente", mono(16), TENUE, 20)]
    _elenco(p, 40, 100, w - 80, h - 40, righe, D)


def a_avvisi(p, w, h, D, zone):
    testa(p, w, "AVVISI", D=D)
    chiudi(p, w, zone)
    _elenco(p, 40, 100, w - 80, h - 40, [("▲ " + a["testo"], mono(17), AMBRA if a.get("tipo") != "errore" else CALDO, 0) for a in F(D, "avvisi", [])]
            or [("Tutto tranquillo.", mono(17), TENUE, 0)], D)


def a_youtube(p, w, h, D, zone):
    y = F(D, "youtube")
    testa(p, w, "YOUTUBE", "youtube", D)
    chiudi(p, w, zone)
    n = numero(y.get("iscritti"))
    scritta(p, QRectF(40, 88, 400, 60), n, orbitron(44), BIANCO)
    distintivo(p, 60 + QFontMetrics(orbitron(44)).horizontalAdvance(n), 104, y.get("crescita"), D, alto=26, px=15, oggi=True)
    recenti = y.get("recenti") or []
    per = max(1, int((h - 210) // 46))
    segna_pagine(D, math.ceil(len(recenti) / per))
    for i, v in enumerate(recenti[min(pagina(D), max(0, math.ceil(len(recenti) / per) - 1)) * per:][:per]):
        yy = 170 + 46 * i
        scritta(p, QRectF(40, yy, w - 330, 24), taglia(p, v["titolo"], mono(16), w - 340), mono(16), TESTO)
        scritta(p, QRectF(w - 280, yy, 130, 24), numero(v["visualizzazioni"]), mono(16, 700), BIANCO, DX | SU)
        scritta(p, QRectF(w - 140, yy, 100, 24), "♥ " + numero(v["mi_piace"]), mono(14), TENUE, DX | SU)


def a_conversazione(p, w, h, D, zone):
    testa(p, w, "CONVERSAZIONE", D=D)
    chiudi(p, w, zone)
    righe = []
    for c in reversed(F(D, "conversazione", [])):
        righe += [(f"› {c.get('ora', '')}  {c['tu']}", mono(15), TENUE, 0)] if c.get("tu") else []
        righe.append((c.get("jarvis", "") + "\n", mono(16), TESTO, 0))
    _elenco(p, 40, 96, w - 80, h - 40, righe or [("Ancora niente oggi.", mono(16), TENUE, 0)], D)


def a_posta(p, w, h, D, zone):
    testa(p, w, "MAIL IMPORTANTI", D=D)
    chiudi(p, w, zone)
    _elenco(p, 40, 96, w - 80, h - 40, [(x + "\n", mono(16), TESTO, 0) for x in F(D, "posta", [])], D)


def a_promemoria(p, w, h, D, zone):
    testa(p, w, "PROMEMORIA E APPUNTI", D=D)
    chiudi(p, w, zone)
    righe = [(f"{x['quando']}  {x['cosa']}", mono(17), BIANCO, 0) for x in F(D, "promemoria", [])]
    appunti = F(D, "appunti", [])
    if appunti:
        righe.append(("APPUNTI", orbitron(13, spazio=4), AZZURRO, 0))
        righe += [((x.get("data", "") + "  " + x["testo"]).strip(), mono(16), TESTO, 0) for x in appunti]
    _elenco(p, 40, 100, w - 80, h - 40, righe, D)


def a_modalita(p, w, h, D, zone):
    m = F(D, "modalita")
    testa(p, w, "MODALITÀ", D=D)
    chiudi(p, w, zone)
    larg = (w - 80 - 24) / 2
    for i, x in enumerate(m.get("tutti") or []):
        r = QRectF(40 + (i % 2) * (larg + 24), 104 + (i // 2) * 164, larg, 140)
        _tasto_colore(p, r, "", QColor(x["colore"]), zone, ("modalita", x["id"]), x["id"] == m.get("modo"))
        scritta(p, r.adjusted(0, 34, 0, 0), x["nome"], orbitron(20, spazio=3), BIANCO, CENTRO)
        scritta(p, r.adjusted(0, 78, 0, 0), x["frase"], mono(14), TENUE, CENTRO)


def _detti(v):
    return f"{v:g}".replace(".", ",") + " gradi"


def voce_finestra(fid, D):
    """Quello che Jarvis legge ad alta voce con la freccia accanto alla finestra."""
    if fid == "ora":
        t = datetime.now()
        return f"Sono le {t:%H:%M} di {GIORNI[t.weekday()]} {t.day} {MESI[t.month - 1]}."
    if fid == "meteo":
        m, d = F(D, "meteo"), F(D, "meteo").get("domani") or {}
        return (f"Adesso {m.get('gradi')} gradi, {str(m.get('cielo', '')).lower()}. Oggi da {m.get('min')} a {m.get('max')} gradi. "
                f"Domani da {d.get('min')} a {d.get('max')}, pioggia al {d.get('pioggia') or 0} per cento.")
    if fid == "casa":
        return " ".join(f"{n}: {_detti(s['attuale'])}." for n, s in _con_gradi(D))
    if fid == "energia":
        e = F(D, "energia")
        return f"In questo momento la casa consuma {e.get('watt')} watt. Oggi {e.get('kwh', 0):.1f} chilowattora."
    if fid == "agenda":
        lista = impegni(D)
        return " ".join(f"{q.capitalize()}{' alle ' + e['ora'] if e.get('ora') else ''}: {e.get('titolo', '')}." for q, e in lista) or "Niente in agenda."
    if fid == "avvisi":
        return " ".join(a["testo"] for a in F(D, "avvisi", []))
    if fid == "youtube":
        y = F(D, "youtube")
        v = (y.get("recenti") or [{}])[0]
        return f"{y.get('iscritti')} iscritti, oggi {y.get('crescita') or 0} in più. L'ultimo video, {v.get('titolo', '')}, ha {v.get('visualizzazioni', 0)} visualizzazioni."
    if fid == "conversazione":
        conv = F(D, "conversazione", [])
        return conv[-1].get("jarvis", "") if conv else ""
    if fid == "posta":
        return " ".join(F(D, "posta", []))[:1500]
    if fid == "promemoria":
        return " ".join(f"{x['quando']}: {x['cosa']}." for x in F(D, "promemoria", []))
    return ""


# chi: (titolo, colonna, altezza a riposo, grandezza aperta, disegno a riposo, disegno aperto, c'è qualcosa da mostrare?)
sempre = lambda f: True      # noqa: E731
FINESTRE = {
    "youtube": ("YOUTUBE", "sx", 74, (980, 640), r_youtube, a_youtube, lambda f: f.get("youtube")),
    "conversazione": ("CONVERSAZIONE", "sx", 136, (980, 640), r_conversazione, a_conversazione, sempre),
    "posta": ("MAIL", "sx", 86, (980, 640), r_posta, a_posta, lambda f: f.get("posta")),
    "promemoria": ("PROMEMORIA", "sx", 94, (900, 600), r_promemoria, a_promemoria, lambda f: f.get("promemoria") or f.get("appunti")),
    "modalita": ("MODALITÀ", "sx", 62, (900, 460), r_modalita, a_modalita, sempre),
    "ora": ("ORA", "dx", 84, (760, 560), r_ora, a_ora, sempre),
    "meteo": ("METEO", "dx", 84, (900, 340), r_meteo, a_meteo, lambda f: f.get("meteo")),
    "casa": ("CASA", "dx", 184, (1300, 600), r_casa, a_casa, lambda f: f.get("casa")),
    "energia": ("CONSUMI", "dx", 84, (1080, 660), r_energia, a_energia, lambda f: f.get("energia")),
    "agenda": ("AGENDA", "dx", 98, (980, 640), r_agenda, a_agenda, lambda f: f.get("agenda") is not None),
    "avvisi": ("AVVISI", "dx", 74, (980, 480), r_avvisi, a_avvisi, lambda f: f.get("avvisi")),
}
