"""La pianta della casa per la grafica: dalle misure di personalizza/pianta.txt o, se manca, inventata dalle stanze che ci sono.

Tutto viene riportato a una casa di circa 9 metri per 9: così disegno, etichette e gesti funzionano con un monolocale e con una villa.
"""
import math
import re
import unicodedata

LATO, BORDO = 920, 26
ESEMPIO = ["Soggiorno", "Cucina", "Camera", "Bagno", "Studio"]      # finché la casa non è collegata


def _n(t):
    t = "".join(c for c in unicodedata.normalize("NFKD", t.lower()) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def _a_griglia(nomi):
    """Stanze disposte da sole: righe da due o tre, larghe in modo un po' diverso perché sembri una casa."""
    per_riga = 1 if len(nomi) == 1 else 2 if len(nomi) <= 6 else 3 if len(nomi) <= 9 else 4
    righe = [nomi[i:i + per_riga] for i in range(0, len(nomi), per_riga)]
    fuori, y = [], 0
    for i, riga in enumerate(righe):
        alto = 300 if len(righe) > 2 else 420
        pesi = [1.25 if (i + j) % 2 == 0 else 1.0 for j in range(len(riga))]
        x, unita = 0, 900 / sum(pesi)
        for nome, peso in zip(riga, pesi):
            fuori.append({"nome": nome, "x0": x, "x1": x + peso * unita, "y0": y, "y1": y + alto})
            x += peso * unita
        y += alto
    return fuori


def prepara(scritta, nomi):
    """(stanze, larghezza, profondità). `scritta` = le righe di pianta.txt; `nomi` = le stanze di Home Assistant."""
    giusti = {_n(x): x for x in nomi}
    stanze = [dict(s, nome=giusti.get(_n(s["nome"]), s["nome"])) for s in scritta] or _a_griglia(nomi[:12] or ESEMPIO)
    x0, y0 = min(s["x0"] for s in stanze), min(s["y0"] for s in stanze)
    lato = max(max(s["x1"] for s in stanze) - x0, max(s["y1"] for s in stanze) - y0)
    k = (LATO - 2 * BORDO) / lato
    fuori = {}
    for s in stanze:                                        # mezzo muro di stacco attorno a ogni stanza
        fuori[s["nome"]] = {"nome": s["nome"].upper()[:18], "x0": BORDO + (s["x0"] - x0) * k + 7, "x1": BORDO + (s["x1"] - x0) * k - 7,
                            "y0": BORDO + (s["y0"] - y0) * k + 7, "y1": BORDO + (s["y1"] - y0) * k - 7}
    return fuori, max(s["x1"] for s in fuori.values()) + BORDO + 7, max(s["y1"] for s in fuori.values()) + BORDO + 7


def finestre(stanze, largo, profondo):
    """Una finestra in mezzo a ogni muro che dà fuori: (asse, dove, da, a)."""
    fuori, vicino = [], BORDO + 20
    for s in stanze.values():
        for asse, dove, sta, a, b in (("y", 0, s["y0"] < vicino, s["x0"], s["x1"]), ("y", profondo, s["y1"] > profondo - vicino, s["x0"], s["x1"]),
                                      ("x", 0, s["x0"] < vicino, s["y0"], s["y1"]), ("x", largo, s["x1"] > largo - vicino, s["y0"], s["y1"])):
            if sta and b - a > 90:
                mezzo, meta = (a + b) / 2, min(48, (b - a) * .22)
                fuori.append((asse, dove, mezzo - meta, mezzo + meta))
    return fuori


def posti(stanze, largo, profondo):
    """Dove va il centro di ogni stanza quando la casa si apre: più lontano dal centro."""
    cx, cy = largo / 2, profondo / 2
    fuori = {}
    for k, s in stanze.items():
        dx, dy = (s["x0"] + s["x1"]) / 2 - cx, (s["y0"] + s["y1"]) / 2 - cy
        spinta = 1.34 + (.12 if math.hypot(dx, dy) < 120 else 0)
        fuori[k] = (cx + dx * spinta, cy + dy * spinta)
    return fuori
