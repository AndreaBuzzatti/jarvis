"""La casa in 3D al centro dello schermo: linee luminose che girano piano da sole quando nessuno le tocca.

La pianta arriva da pianta.py (personalizza/pianta.txt, o le stanze di Home Assistant). Gesti, col dito o col mouse:
  - su una stanza, fermo mezzo secondo e poi su/giù = temperatura (mezzo grado ogni 36 px): parte quando lasci. Se ti muovi subito
    gira la casa, così niente cambi per sbaglio;
  - sul punto CASA sopra il tetto, su/giù = tutte le stanze insieme (chiede conferma);
  - nel vuoto = gira e inclina la casa · due dita o rotella = ingrandisci e sposta;
  - doppio tocco (o 3-4 dita aperte di scatto) = la casa si apre nelle stanze; di nuovo = si ricompone.
Dopo 20 secondi torna da sola alla vista di partenza. I comandi non partono da qui: `imposta(piano)` e `chiedi(delta)` li
passano all'interfaccia, che li manda al server (che applica le regole di casa.py).
"""
import math

import numpy as np
from PySide6.QtCore import QLineF, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFontMetrics, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF

import pianta
from disegno import BIANCO, BLU, ORO, ROSSO, alfa, con_bagliore, mischia, mono, orbitron, scritta, sprite_luce

GRONDA, COLMO = 230, 460
LASTRA = 22                     # spessore della stanza quando la casa è esplosa
DIST = 2600
PIXEL_PER_MEZZO_GRADO = 36

CHIARO = QColor(191, 230, 255)
ARANCIO = QColor(255, 138, 31)
NOME = QColor(156, 201, 238)
SPENTO = QColor(111, 140, 168)


FONDO = QColor(7, 22, 38)        # il colore medio dello sfondo dietro la casa


def pieno(colore, a):
    """Il colore come apparirebbe trasparente (a = 0..1) sopra lo sfondo, ma pieno: molto più veloce da disegnare."""
    return mischia(FONDO, QColor(colore.red(), colore.green(), colore.blue()), max(0.0, min(1.0, a)))


def tetto(y, yc, e=0.0):
    return (GRONDA + (COLMO - GRONDA) * (1 - abs(y - yc) / yc)) * (1 - e) + LASTRA * e


def gradi(t):
    return "--" if t is None else f"{t:.1f}°".replace(".", ",")


def _guscio(largo, profondo, finestre):
    """Le linee dei muri (L) e quelle più leggere del tetto (T)."""
    L, T, yc = [], [], profondo / 2

    def rett(a, b, c, d):
        L.extend([(a, b), (b, c), (c, d), (d, a)])
    rett((0, 0, 0), (largo, 0, 0), (largo, profondo, 0), (0, profondo, 0))
    for x in (0, largo):                                         # i due muri a capanna
        L.extend([((x, 0, 0), (x, 0, GRONDA)), ((x, profondo, 0), (x, profondo, GRONDA)),
                  ((x, 0, GRONDA), (x, yc, COLMO)), ((x, yc, COLMO), (x, profondo, GRONDA))])
    L.extend([((0, 0, GRONDA), (largo, 0, GRONDA)), ((0, profondo, GRONDA), (largo, profondo, GRONDA)), ((0, yc, COLMO), (largo, yc, COLMO))])
    for x in range(70, int(largo) - 20, 70):                     # travi del tetto
        T.extend([((x, 0, GRONDA), (x, yc, COLMO)), ((x, yc, COLMO), (x, profondo, GRONDA))])
    for y in (yc / 2, profondo - yc / 2):
        T.append(((0, y, tetto(y, yc)), (largo, y, tetto(y, yc))))
    for asse, dove, a, b in finestre:
        if asse == "y":
            rett((a, dove, 90), (b, dove, 90), (b, dove, 200), (a, dove, 200))
        else:
            rett((dove, a, 90), (dove, b, 90), (dove, b, 200), (dove, a, 200))
    return np.array(L, float), np.array(T, float)


def _blocco(s, e, yc):
    """La stanza come scatola col coperchio che segue il tetto; esplodendo si abbassa fino a diventare una lastra."""
    x0, x1, y0, y1 = s["x0"], s["x1"], s["y0"], s["y1"]
    L = []
    angoli = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for k in range(4):
        a, b = angoli[k], angoli[(k + 1) % 4]
        L.append(((*a, 0), (*b, 0)))
    for x, y in angoli:
        L.append(((x, y, 0), (x, y, tetto(y, yc, e))))
    for y in (y0, y1):
        L.append(((x0, y, tetto(y, yc, e)), (x1, y, tetto(y, yc, e))))
    colmo = y0 < yc < y1
    for x in (x0, x1):
        if colmo:
            L += [((x, y0, tetto(y0, yc, e)), (x, yc, tetto(yc, yc, e))), ((x, yc, tetto(yc, yc, e)), (x, y1, tetto(y1, yc, e)))]
        else:
            L.append(((x, y0, tetto(y0, yc, e)), (x, y1, tetto(y1, yc, e))))
    if colmo:
        L.append(((x0, yc, tetto(yc, yc, e)), (x1, yc, tetto(yc, yc, e))))
    return np.array(L, float)


def _involucro(punti):
    punti = sorted(set(punti))
    if len(punti) < 3:
        return punti

    def x(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    giu, su = [], []
    for p in punti:
        while len(giu) > 1 and x(giu[-2], giu[-1], p) <= 0:
            giu.pop()
        giu.append(p)
    for p in reversed(punti):
        while len(su) > 1 and x(su[-2], su[-1], p) <= 0:
            su.pop()
        su.append(p)
    return giu[:-1] + su[:-1]

PULSAZIONE = 0.9                # pulsazioni al secondo della luce rossa quando scalda
# Il calore: ogni PERIODO parte un'ondata di ONDE anelli, a DISTANZA secondi l'uno dall'altro; ogni anello attraversa la stanza
# in VITA secondi, veloce all'inizio e poi sempre più piano.
ONDE, DISTANZA, VITA, PERIODO = 3, 0.55, 5.5, 5.8


class Casa3D:
    def __init__(self, centro, base, imposta, chiedi):
        self.centro, self.base = QPointF(centro), base  # dove sta sullo schermo e quanti pixel per cm
        self.meta_centro, self.meta_base = QPointF(centro), base
        self.base_piena = base
        self.ingombro = QRectF()
        self.imposta, self.chiedi = imposta, chiedi
        self.stanze, self.firma = {}, None
        self.giro, self.inclina, self.scala, self.px, self.py = -0.5, 0.5, 1.0, 0.0, 0.0
        self.esplosione, self.esploso, self.velo = 0.0, False, 0.0
        self.fase, self.ultimo_tocco, self.ultimo_tap = 0.0, -99.0, (-99.0, QPointF())
        self.attuale, self.obiettivo, self.scalda = {}, {}, set()
        self.minimo, self.massimo, self.dal_vivo, self.comandi = 15, 25, False, False
        self.dita, self.gesto = {}, None
        self.cache = {}
        self.punto_rosso = sprite_luce(30, ROSSO, centro=200)
        self.costruisci([], [])

    # ================================================================= dati
    def costruisci(self, scritta, nomi):
        """Rifà la casa quando cambiano le stanze o la pianta scritta."""
        firma = (repr(scritta), tuple(nomi))
        if firma == self.firma:
            return
        self.firma = firma
        stanze, self.largo, self.profondo = pianta.prepara(scritta, nomi)
        self.yc = self.profondo / 2
        self.posto = pianta.posti(stanze, self.largo, self.profondo)
        self.L, self.T = _guscio(self.largo, self.profondo, pianta.finestre(stanze, self.largo, self.profondo))
        self.stanze = {k: dict(v, chiave=k, cx=(v["x0"] + v["x1"]) / 2, cy=(v["y0"] + v["y1"]) / 2, giro=0.0, scala=1.0, fermo=0.0)
                       for k, v in stanze.items()}
        self.dita, self.gesto = {}, None

    def aggiorna(self, casa, attese, scritta=()):
        dati = (casa or {}).get("stanze") or {}
        self.costruisci(list(scritta), [n for n, s in dati.items() if s.get("attuale") is not None or s.get("obiettivo") is not None or s.get("luci")])
        self.dal_vivo = bool(dati)
        self.comandi = bool((casa or {}).get("comandi"))
        self.minimo, self.massimo = (casa or {}).get("minima", 15), (casa or {}).get("massima", 25)
        self.attuale = {n: s.get("attuale") for n, s in dati.items()}
        self.obiettivo = {n: attese.get(n, s.get("obiettivo")) for n, s in dati.items()}     # attese = toccate, non ancora confermate
        self.scalda = {n for n, s in dati.items() if s.get("scalda")}

    # ================================================================= movimento
    def passo(self, dt, adesso, velo):
        self.fase += dt
        fermo = adesso - self.ultimo_tocco
        g = self.gesto
        if g and g["tipo"] == "attesa_stanza" and adesso - g["t0"] >= 0.5 and self.dita:   # dito fermo: temperatura
            g.update(tipo="stanza", y0=next(iter(self.dita.values())).y(), nuovo=self.obiettivo.get(g["stanza"], g["nuovo"]))
        if fermo > 4 and not self.gesto and not self.esploso:
            self.giro += dt * 0.12                       # gira da sola quando nessuno la tocca
        k = 1 - math.exp(-dt * 3.5)                      # verso il posto scelto (al centro o piccola in alto)
        self.centro += (self.meta_centro - self.centro) * k
        self.base += (self.meta_base - self.base) * k
        self.px = max(-560.0, min(560.0, self.px))       # la casa resta sempre sullo schermo
        self.py = max(-300.0, min(330.0, self.py))
        if fermo > 20 and not self.dita:                 # dopo un po' torna alla vista di partenza
            k = 1 - math.exp(-dt * 1.5)
            self.scala += (1 - self.scala) * k
            self.px += -self.px * k
            self.py += -self.py * k
            self.inclina += ((0.5 if len(self.stanze) <= 6 else 0.85) - self.inclina) * k
        for s in self.stanze.values():
            if self.esploso and adesso - s["fermo"] > 4 and not (self.gesto and self.gesto.get("stanza") == s["chiave"]):
                s["giro"] += dt * 0.15
            if not self.esploso and self.esplosione < .01:
                s["giro"], s["scala"] = 0.0, 1.0
        self.esplosione += ((1.0 if self.esploso else 0.0) - self.esplosione) * min(dt * 5, 1)
        self.velo += (velo - self.velo) * min(dt * 4, 1)
        if self.velo > 0.5 and self.dita:                # una finestra si è aperta o Jarvis parla: si lascia
            self.dita, self.gesto = {}, None

    def sposta(self, centro, base):
        self.meta_centro, self.meta_base = QPointF(centro), base

    def piccola(self):
        return self.base < self.base_piena * 0.5

    def toccabile(self):
        return self.velo < 0.5

    def area(self):
        """Dove si può toccare la casa: segue la casa vera (anche spostata), con un po' di margine."""
        if self.ingombro.isNull():
            c = self.centro
            return QRectF(c.x() - 480, c.y() - 380, 960, 700)
        return self.ingombro.adjusted(-60, -90, 60, 40)

    # ================================================================= proiezione
    def _posa(self, s):
        e = self.esplosione
        px, py = self.posto[s["chiave"]]
        a = s["giro"] * e
        return (s["cx"], s["cy"], s["cx"] + (px - s["cx"]) * e, s["cy"] + (py - s["cy"]) * e,
                math.cos(a), math.sin(a), 1 + (s["scala"] - 1) * e)

    def proietta(self, P, posa=None):
        P = np.asarray(P, float)
        x, y, z = P[..., 0], P[..., 1], P[..., 2]
        if posa:
            cx, cy, tx, ty, c, s, k = posa
            dx, dy = (x - cx) * k, (y - cy) * k
            x, y, z = tx + dx * c + dy * s, ty - dx * s + dy * c, z * k
        x, y, z = x - self.largo / 2, self.yc - y, z - COLMO / 2
        cg, sg = math.cos(self.giro), math.sin(self.giro)
        X, Y = x * cg - y * sg, x * sg + y * cg
        ci, si = math.cos(self.inclina), math.sin(self.inclina)
        su, prof = z * ci + Y * si, Y * ci - z * si
        k = DIST / (DIST + prof) * self.base * self.scala * (1 - 0.35 * self.velo)
        return np.stack([self.centro.x() + self.px + X * k, self.centro.y() + self.py - su * k, prof], axis=-1)

    def _punto(self, xyz, posa=None):
        q = self.proietta(xyz, posa)
        return QPointF(float(q[0]), float(q[1]))

    def punto_casa(self):
        return self._punto((self.largo / 2, self.yc, COLMO + 90))

    # ================================================================= disegno
    def _linee(self, p, seg, colore, a, larg, alone=0, posa=None):
        a *= 1 - 0.8 * self.velo
        if a <= 0.01 or not len(seg):
            return
        self._proiettati(p, self.proietta(seg, posa), colore, a, larg, alone, gia=True)

    def _proiettati(self, p, S, colore, a, larg, alone=0, gia=False):
        if not gia:
            a *= 1 - 0.8 * self.velo
        if a <= 0.01 or not len(S):
            return
        linee = [QLineF(*r) for r in np.concatenate([S[:, 0, :2], S[:, 1, :2]], axis=1).tolist()]
        # Sui computer piccoli le linee trasparenti costano 10-20 volte quelle piene: il colore lo mescolo io con lo sfondo
        # (pieno() ) e la linea si disegna piena. Il bagliore: linea larga, punta dritta, senza smussatura.
        if alone:
            p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
            p.setPen(QPen(pieno(colore, a * .16), larg + alone * 0.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
            p.drawLines(linee)
            p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setPen(QPen(pieno(colore, a), 0 if larg <= 1.5 else larg, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
        p.drawLines(linee)

    def _anello(self, p, raggio, z, a, tacche, rot, tema):
        a *= 1 - 0.8 * self.velo
        ang = np.linspace(0, 2 * np.pi, 61)
        P = np.stack([self.largo / 2 + np.cos(ang) * raggio, self.yc + np.sin(ang) * raggio, np.full_like(ang, z)], axis=-1)
        S = self.proietta(P)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(pieno(BLU, a), 0))
        p.drawPolyline(QPolygonF([QPointF(x, y) for x, y in S[:, :2].tolist()]))
        if tacche:
            ang = np.arange(tacche) / tacche * 2 * np.pi + rot
            fuori = np.stack([self.largo / 2 + np.cos(ang) * raggio, self.yc + np.sin(ang) * raggio, np.full_like(ang, z)], axis=-1)
            dentro = np.stack([self.largo / 2 + np.cos(ang) * (raggio - 40), self.yc + np.sin(ang) * (raggio - 40), np.full_like(ang, z)], axis=-1)
            F, D = self.proietta(fuori), self.proietta(dentro)
            blu, rosse = [], []
            for i in range(tacche):
                l = QLineF(F[i, 0], F[i, 1], D[i, 0], D[i, 1])
                (rosse if tema > 0.05 and i % 9 == 0 else blu).append(l)
            p.drawLines(blu)
            if rosse:                                   # MARK III: qualche tacca rossa sulla piattaforma
                p.setPen(QPen(pieno(ROSSO, min(1, a * 2.4) * tema), 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
                p.drawLines(rosse)

    def _etichetta(self, chiave, w, h, disegna):
        if chiave not in self.cache:
            if len(self.cache) > 60:
                self.cache.clear()
            self.cache[chiave] = con_bagliore(w, h, disegna, forza=0.8)
        return self.cache[chiave]

    def _scritte(self, p, nome, s, posa, tema, mark3):
        nuova = self._meta_mostrata(nome)
        q = self._punto((s["cx"], s["cy"], 120 + 110 * self.esplosione), posa)
        sel = mischia(ARANCIO, ORO, tema)
        if nuova is not None and self.gesto["tipo"] == "casa":
            modo, righe = "tutta", (gradi(nuova), "ora " + gradi(self.attuale.get(nome)))
        elif nuova is not None:
            modo, righe = "una", (gradi(nuova), "ora " + gradi(self.attuale.get(nome)))
        else:
            ob = self.obiettivo.get(nome)
            modo, righe = "riposo", (gradi(self.attuale.get(nome)), "→ " + gradi(ob) if ob is not None else "")
        chiave = (nome, modo, righe, self.attuale.get(nome) is None, mark3, round(tema, 1) if modo != "riposo" else 0)
        W_, H_ = 280, 170

        def disegna(pp):
            centro = Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop
            grande = {"riposo": 28, "una": 52, "tutta": 34}[modo]
            fn = orbitron(13 if modo != "una" else 15, spazio=3)
            y_nome = 40 if modo == "riposo" else 22
            if mark3 and modo == "riposo":               # MARK III: il nome della stanza su un'etichetta rossa
                larg = QFontMetrics(fn).horizontalAdvance(s["nome"]) + 3 * len(s["nome"]) + 16
                pp.setPen(Qt.PenStyle.NoPen)
                pp.setBrush(alfa(ROSSO, 225))
                pp.drawRect(QRectF(W_ / 2 - larg / 2, y_nome - 3, larg, 22))
                scritta(pp, QRectF(0, y_nome, W_, 20), s["nome"], fn, BIANCO, centro)
            else:
                scritta(pp, QRectF(0, y_nome, W_, 20), s["nome"], fn, sel if modo != "riposo" else NOME, centro)
            y = y_nome + 24
            if modo == "riposo" and self.attuale.get(nome) is None:
                return                                   # niente termometro (o casa da collegare): solo il nome
            scritta(pp, QRectF(0, y, W_, grande + 14), righe[0], orbitron(grande), sel if modo != "riposo" else BIANCO, centro)
            y += grande + 10
            scritta(pp, QRectF(0, y, W_, 20), righe[1], mono(14), BLU if modo == "riposo" else QColor(207, 232, 255), centro)
        pm = self._etichetta(chiave, W_, H_, disegna)
        y0 = q.y() - (40 + 24 + 14 if modo == "riposo" else 22 + 24 + {"una": 26, "tutta": 17}[modo])
        k = 1.0 if modo != "riposo" or len(self.stanze) <= 6 or self.esplosione > .5 else .66      # tante stanze: etichette più piccole
        p.drawPixmap(QRectF(q.x() - W_ * k / 2, q.y() + (y0 - q.y()) * k, W_ * k, H_ * k), pm, QRectF(pm.rect()))

    def _geo_lastra(self, s):
        """La parte fissa della stanza esplosa (bordi, angoli, trama, quadrante): calcolata una volta sola."""
        chiave = (self.minimo, self.massimo)
        if s.get("geo", (None,))[0] == chiave:
            return s["geo"][1]
        x0, x1, y0, y1, cx, cy = s["x0"], s["x1"], s["y0"], s["y1"], s["cx"], s["cy"]
        L = min(60, (x1 - x0) / 4, (y1 - y0) / 4)
        angoli, righe, tacche = [], [], []
        for x, y, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x1, y1, -1, -1), (x0, y1, 1, -1)):
            for z in (0, LASTRA):
                angoli += [((x, y, z), (x + sx * L, y, z)), ((x, y, z), (x, y + sy * L, z))]
        d = 14
        righe += [((x0 + d, y0 + d, LASTRA), (x1 - d, y0 + d, LASTRA)), ((x1 - d, y0 + d, LASTRA), (x1 - d, y1 - d, LASTRA)),
                  ((x1 - d, y1 - d, LASTRA), (x0 + d, y1 - d, LASTRA)), ((x0 + d, y1 - d, LASTRA), (x0 + d, y0 + d, LASTRA))]
        y = y0 + 30
        while y < y1 - 20:
            righe.append(((x0 + d, y, 0), (x1 - d, y, 0)))
            y += 30
        r = min(x1 - x0, y1 - y0) * .34
        lo, hi = self.minimo, self.massimo
        for t in range(int(lo), int(hi) + 1):
            a, lungo = self._ang(t), 22 if t % 5 == 0 else 10
            tacche.append(((cx + math.cos(a) * r, cy + math.sin(a) * r, LASTRA + 1),
                           (cx + math.cos(a) * (r - lungo), cy + math.sin(a) * (r - lungo), LASTRA + 1)))
        geo = {"righe": np.array(righe, float), "angoli": np.array(angoli, float), "tacche": np.array(tacche, float),
               "arco": self._arco(cx, cy, self._ang(lo), self._ang(hi), r), "r": r}
        s["geo"] = (chiave, geo)
        return geo

    def _ang(self, t):
        lo, hi = self.minimo, self.massimo
        return math.pi * .75 + (max(lo, min(hi, t)) - lo) / (hi - lo) * math.pi * 1.5

    def _arco(self, cx, cy, da, a, raggio, n=40):
        t = np.linspace(da, a, n + 1)
        P = np.stack([cx + np.cos(t) * raggio, cy + np.sin(t) * raggio, np.full_like(t, LASTRA + 1)], axis=-1)
        return np.stack([P[:-1], P[1:]], axis=1)

    def _lastra(self, p, nome, s, e, nuova, tema):
        """La stanza esplosa: lastra con angoli, trama, scansione, quadrante e raggio. Una sola proiezione per stanza."""
        posa = self._posa(s)
        x0, x1, y0, y1, cx, cy = s["x0"], s["x1"], s["y0"], s["y1"], s["cx"], s["cy"]
        geo = self._geo_lastra(s)
        r = geo["r"]
        scelta = nuova is not None
        sel = mischia(ARANCIO, ORO, tema)
        col = sel if scelta else BLU
        scan = y0 + (y1 - y0) * ((self.fase * .25 + cx / 1000) % 1)
        meta = nuova if scelta else self.obiettivo.get(nome)
        att = self.attuale.get(nome)
        a_att = self._ang(att) if att is not None else 0
        pezzi = [geo["righe"], geo["angoli"], np.array([((x0, scan, LASTRA), (x1, scan, LASTRA))]), geo["arco"], geo["tacche"],
                 self._arco(cx, cy, self._ang(self.minimo), self._ang(meta), r + 8, 24) if meta is not None else np.zeros((0, 2, 3)),
                 np.array([((cx + math.cos(a_att) * (r + 8), cy + math.sin(a_att) * (r + 8), LASTRA + 1), (cx, cy, LASTRA)),
                           ((cx, cy, 200), (cx, cy, 200))])]
        S = self.proietta(np.concatenate(pezzi), posa)
        tagli = np.cumsum([len(x) for x in pezzi])
        righe, angoli, scansione, arco, tacche, arco_meta, extra = np.split(S, tagli[:-1])
        chiaro = mischia(QColor(255, 210, 168), QColor(255, 240, 190), tema) if scelta else CHIARO
        self._proiettati(p, righe, col, .22 * e, 1)
        self._proiettati(p, angoli, chiaro, e, 2, 8)
        self._proiettati(p, scansione, col, .7 * e, 1.5, 6)
        self._proiettati(p, arco, col, .25 * e, 1)
        self._proiettati(p, tacche, col, .5 * e, 1)
        if meta is not None:
            self._proiettati(p, arco_meta, col, e, 3, 8)
        vis = e * (1 - .8 * self.velo)
        if att is not None:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(pieno(BIANCO, vis))
            p.drawEllipse(QPointF(extra[0, 0, 0], extra[0, 0, 1]), 3.5, 3.5)
        a, b = QPointF(extra[0, 1, 0], extra[0, 1, 1]), QPointF(extra[1, 0, 0], extra[1, 0, 1])   # raggio di luce verso il nome
        g = QLinearGradient(a, b)
        g.setColorAt(0, alfa(col, 200 * vis)); g.setColorAt(1, alfa(BLU, 0))
        p.setPen(QPen(g, 1.5))
        p.drawLine(a, b)

    def _onde(self, p, nome, s, caldo):
        """Il pavimento della stanza che scalda: tinta rossa leggera e ONDE onde che partono dal centro della stanza, si
        allargano fino all'angolo più lontano sfumando, e ricominciano. Tutto ritagliato dentro i muri della stanza."""
        posa, vis = self._posa(s), (1 - .8 * self.velo) * caldo
        angoli = [(s["x0"], s["y0"]), (s["x1"], s["y0"]), (s["x1"], s["y1"]), (s["x0"], s["y1"])]
        pavimento = QPolygonF([self._punto((x, y, 0), posa) for x, y in angoli])
        bordo = QPainterPath()
        bordo.addPolygon(pavimento)
        p.save()
        p.setClipPath(bordo)
        p.setPen(Qt.PenStyle.NoPen)
        t = self.fase % PERIODO                                     # secondi dall'inizio dell'ondata
        respiro = .7 + .6 * math.exp(-((t - 1.6) / 1.4) ** 2)       # il pavimento si accende quando passa l'ondata
        p.setBrush(alfa(ROSSO, 26 * vis * respiro))
        p.drawPolygon(pavimento)
        vx, vy = s["cx"], s["cy"]
        lontano = max(math.hypot(vx - x, vy - y) for x, y in angoli)
        for k, prima in [(k, c) for c in (0, 1) for k in range(ONDE)]:   # anche l'ondata di prima finisce di sfumare
            eta = t + prima * PERIODO - k * DISTANZA
            if not 0 <= eta < VITA:
                continue
            passo = eta / VITA                                  # 0 = appena partita, 1 = arrivata in fondo
            r = lontano * (1 - (1 - passo) ** 2.2)              # veloce all'inizio, poi rallenta
            forza = (1 - passo) ** 1.3 * min(1.0, eta / .35)     # nasce morbida e si spegne
            cerchio = QPolygonF([self._punto((vx + r * math.cos(a), vy + r * math.sin(a), 0), posa)
                                 for a in (2 * math.pi * j / 56 for j in range(57))])
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(alfa(ROSSO, 16 * forza * vis))           # dentro l'onda il pavimento si "riempie"
            p.drawPolygon(cerchio)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(alfa(ROSSO, 210 * forza * vis), 2 + 5 * forza))
            p.drawPolyline(cerchio)
        p.restore()

    def _scalda(self, nome):
        return 1.0 if nome in self.scalda else 0.0

    def disegna(self, p, tema, mark3):
        if self.velo > 0.97:
            return
        e = self.esplosione
        S = self.proietta(self.L)[..., :2].reshape(-1, 2)
        self.ingombro = QRectF(QPointF(*S.min(axis=0)), QPointF(*S.max(axis=0)))
        self._anello(p, 760 + 260 * e, -40, .35, 72, self.fase * .2, tema)
        self._anello(p, 820 + 260 * e, -40, .15, 0, 0, tema)
        self._linee(p, self.T, BLU, .28 * (1 - e), 1)
        self._linee(p, self.L, BLU, .75 * (1 - e), 1.4, 7)
        sel = mischia(ARANCIO, ORO, tema)
        for nome, s in self.stanze.items():
            nuova = self._meta_mostrata(nome)
            scelta = nuova is not None or (self.gesto and self.gesto.get("stanza") == nome and self.gesto["tipo"] != "attesa_stanza")
            caldo = self._scalda(nome)
            if caldo and not scelta:                     # onde rosse che partono dal centro e riempiono la stanza
                self._onde(p, nome, s, caldo)
            colore = sel if scelta else (mischia(BLU, ROSSO, .55) if caldo else BLU)   # contorni rosati fissi: si muovono solo le onde
            self._linee(p, _blocco(s, e, self.yc), colore, 1 if scelta else .35 + .45 * e, 2 if scelta else 1.2,
                        8 if scelta else 0, self._posa(s))
            if e > .02:
                self._lastra(p, nome, s, e, nuova, tema)
        vis = 1 - 0.8 * self.velo
        for nome in [n for n in self.stanze if self.obiettivo.get(n) is not None]:    # un punto rosso per termostato: pulsa quando scalda
            x, y = self.stanze[nome]["cx"], self.stanze[nome]["cy"]
            posa = self._posa(self.stanze[nome])
            alto = 45 * (1 - e) + (LASTRA + 50) * e
            q = self._punto((x, y, alto), posa)
            if e > .02:
                base = self._punto((x, y, LASTRA), posa)
                p.setPen(QPen(alfa(QColor(255, 59, 59), 255 * e * vis), 1.2))
                p.drawLine(base, q)
            if nome in self.scalda:
                battito = .5 + .5 * math.sin(self.fase * 2 * math.pi * PULSAZIONE + x)
                r = (8 * (.7 + .3 * battito)) * 5
                p.setOpacity((.55 + .45 * battito) * vis)
                nucleo, raggio = 255, 2.8
            else:                                    # a riposo: puntino rosso fermo, visibile ma senza alone forte
                r = 2.6 * 5
                p.setOpacity(.38 * vis)
                nucleo, raggio = 200, 2.0
            p.drawPixmap(QRectF(q.x() - r, q.y() - r, 2 * r, 2 * r), self.punto_rosso, QRectF(self.punto_rosso.rect()))
            p.setOpacity(1)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(alfa(QColor(255, 176, 176), nucleo * vis))
            p.drawEllipse(q, raggio, raggio)
        if self.velo > 0.6 or self.piccola():             # piccola in alto: solo la sagoma
            return
        p.setOpacity(1 - self.velo / 0.6)
        for nome, s in self.stanze.items():
            self._scritte(p, nome, s, self._posa(s), tema, mark3)
        # il punto per tutta la casa
        c = self.punto_casa()
        attivo = self.gesto and self.gesto["tipo"] == "casa"
        rc = 16 + 3 * math.sin(self.fase * 2)
        col = sel if attivo else BLU
        p.setBrush(Qt.BrushStyle.NoBrush)
        for larg, a in ((6, 50), (1.5, 230)):
            p.setPen(QPen(alfa(col, a), larg))
            p.drawEllipse(c, rc, rc)
            r2 = QRectF(c.x() - rc - 7, c.y() - rc - 7, 2 * (rc + 7), 2 * (rc + 7))
            for inizio in (self.fase, self.fase + math.pi):
                p.drawArc(r2, int(-math.degrees(inizio) * 16), int(-math.degrees(1.6) * 16))
        if attivo:
            d = self.gesto["delta"]
            testo = ("+" if d >= 0 else "") + f"{d:.1f}°".replace(".", ",")
            pm = self._etichetta(("delta", testo, round(tema, 1)), 200, 40,
                                 lambda pp: scritta(pp, QRectF(0, 6, 200, 30), testo, orbitron(20), sel, Qt.AlignmentFlag.AlignHCenter))
            p.drawPixmap(QPointF(c.x() - 100, c.y() - 62), pm)
        else:
            sotto = "DA COLLEGARE" if not self.dal_vivo else ("STA SCALDANDO" if self.scalda else "")
            pm = self._etichetta(("punto", sotto), 220, 110, lambda pp: (
                scritta(pp, QRectF(0, 8, 220, 16), "CASA", mono(11), SPENTO, Qt.AlignmentFlag.AlignHCenter),
                scritta(pp, QRectF(0, 82, 220, 16), sotto, mono(11), ARANCIO, Qt.AlignmentFlag.AlignHCenter)))
            p.drawPixmap(QPointF(c.x() - 110, c.y() - 55), pm)
        p.setOpacity(1)

    # ================================================================= tocco
    def _meta_mostrata(self, nome):
        g = self.gesto
        if not g or self.obiettivo.get(nome) is None:
            return None
        if g["tipo"] == "stanza" and g["stanza"] == nome:
            return g["nuovo"]
        if g["tipo"] == "casa":
            return max(self.minimo, min(self.massimo, self.obiettivo[nome] + g["delta"]))
        return None

    def stanza_sotto(self, pos):
        migliore, prof = None, float("inf")
        for nome, s in self.stanze.items():
            posa = self._posa(s)
            S = self.proietta(_blocco(s, self.esplosione, self.yc), posa).reshape(-1, 3)
            poli = QPolygonF([QPointF(x, y) for x, y in _involucro([(round(a, 1), round(b, 1)) for a, b in S[:, :2].tolist()])])
            if poli.containsPoint(pos, Qt.FillRule.OddEvenFill):
                d = float(self.proietta((s["cx"], s["cy"], 0), posa)[2])
                if d < prof:
                    migliore, prof = nome, d
        return migliore

    def _centro_dita(self):
        pts = list(self.dita.values())
        return sum(pts, QPointF()) / len(pts)

    def _apertura_dita(self):
        c = self._centro_dita()
        return sum(math.hypot(q.x() - c.x(), q.y() - c.y()) for q in self.dita.values()) / len(self.dita)

    def _angolo_dita(self):
        a, b = list(self.dita.values())[:2]
        return math.atan2(b.y() - a.y(), b.x() - a.x())

    def _inizia(self, pos, adesso):
        n = len(self.dita)
        prima = self.gesto.get("stanza") if self.gesto else None
        if self.gesto and self.gesto["tipo"] == "stanza" and n > 1:
            self.gesto = None                                         # un secondo dito annulla la temperatura
        if n == 1:
            c = self.punto_casa()
            stanza = self.stanza_sotto(pos)
            if self.comandi and math.hypot(pos.x() - c.x(), pos.y() - c.y()) < 44:
                self.gesto = {"tipo": "casa", "y0": pos.y(), "delta": 0.0}
            elif stanza and self.esploso:
                self.gesto = {"tipo": "forse", "stanza": stanza, "p0": QPointF(pos), "nuovo": self.obiettivo.get(stanza)}
            elif stanza and self.comandi and self.obiettivo.get(stanza) is not None:      # si "arma" dopo mezzo secondo fermo
                self.gesto = {"tipo": "attesa_stanza", "stanza": stanza, "y0": pos.y(), "nuovo": self.obiettivo[stanza]}
            else:
                self.gesto = {"tipo": "gira"}
            self.gesto.update(t0=adesso, inizio=QPointF(pos), mosso=False)
        elif n == 2 and self.esploso and (prima or self.stanza_sotto(self._centro_dita())):
            stanza = prima or self.stanza_sotto(self._centro_dita())
            s = self.stanze[stanza]
            self.gesto = {"tipo": "due_stanza", "stanza": stanza, "ap0": self._apertura_dita(), "ang": self._angolo_dita(),
                          "scala0": s["scala"], "giro0": s["giro"]}
        else:
            c = self._centro_dita()
            self.gesto = {"tipo": "due" if n == 2 else "tre", "c0": c, "ap0": self._apertura_dita() or 1, "scala0": self.scala,
                          "t0": adesso, "ang": self._angolo_dita() if n == 2 else 0, "giro0": self.giro, "px0": self.px,
                          "py0": self.py, "fatto": False}

    def premi(self, i, pos, adesso):
        self.dita[i] = QPointF(pos)
        self.ultimo_tocco = adesso
        self._inizia(pos, adesso)

    def muovi(self, i, pos, adesso):
        if i not in self.dita or not self.gesto:
            return
        prima = self.dita[i]
        self.dita[i] = QPointF(pos)
        self.ultimo_tocco = adesso
        g = self.gesto
        if "inizio" in g and math.hypot(pos.x() - g["inizio"].x(), pos.y() - g["inizio"].y()) > 12:
            g["mosso"] = True
        if g["tipo"] == "attesa_stanza":                         # si è mosso prima del mezzo secondo: gira la casa
            if g["mosso"]:
                self.gesto = g = {"tipo": "gira", "t0": g["t0"], "inizio": g["inizio"], "mosso": True}
            else:
                return
        if g["tipo"] == "forse":
            dx, dy = pos.x() - g["p0"].x(), pos.y() - g["p0"].y()
            if math.hypot(dx, dy) > 10:
                if abs(dx) > abs(dy):
                    g["tipo"] = "gira_stanza"
                elif self.comandi and self.obiettivo.get(g["stanza"]) is not None:
                    g.update(tipo="stanza", y0=g["p0"].y())
                else:
                    g["tipo"] = "nulla"
            return
        if g["tipo"] == "nulla":
            return
        if g["tipo"] == "gira_stanza":
            s = self.stanze[g["stanza"]]
            s["giro"] += (pos.x() - prima.x()) * 0.008
            s["fermo"] = adesso
        elif g["tipo"] == "due_stanza":
            s = self.stanze[g["stanza"]]
            s["scala"] = max(.4, min(3, g["scala0"] * self._apertura_dita() / max(1, g["ap0"])))
            s["giro"] = g["giro0"] + (self._angolo_dita() - g["ang"])
            s["fermo"] = adesso
        elif g["tipo"] == "stanza":
            passi = max(-4, min(4, round((g["y0"] - pos.y()) / PIXEL_PER_MEZZO_GRADO)))   # al massimo ±2 gradi per gesto
            g["nuovo"] = max(self.minimo, min(self.massimo, self.obiettivo[g["stanza"]] + passi / 2))
        elif g["tipo"] == "casa":
            g["delta"] = max(-2.0, min(2.0, round((g["y0"] - pos.y()) / PIXEL_PER_MEZZO_GRADO) / 2))
        elif g["tipo"] == "gira":
            self.giro += (pos.x() - prima.x()) * 0.008
            self.inclina = max(0.15, min(1.35, self.inclina + (pos.y() - prima.y()) * 0.005))
        else:
            c = self._centro_dita()
            self.px, self.py = g["px0"] + c.x() - g["c0"].x(), g["py0"] + c.y() - g["c0"].y()
            ap = self._apertura_dita()
            if g["tipo"] == "due":
                self.scala = max(.3, min(3, g["scala0"] * ap / g["ap0"]))
                self.giro = g["giro0"] + (self._angolo_dita() - g["ang"])
            elif len(self.dita) in (3, 4) and not g["fatto"] and adesso - g["t0"] < 0.9:   # solo un gesto deciso
                if ap / g["ap0"] > 1.35 and not self.esploso:
                    self.esplodi(True); g["fatto"] = True
                elif ap / g["ap0"] < 0.7 and self.esploso:
                    self.esplodi(False); g["fatto"] = True

    def lascia(self, i, pos, adesso, annulla=False):
        if i not in self.dita:
            return
        self.dita.pop(i)
        g = self.gesto
        if g and g.get("stanza"):
            self.stanze[g["stanza"]]["fermo"] = adesso
        if g and not annulla:
            if g["tipo"] == "stanza" and g["nuovo"] != self.obiettivo.get(g["stanza"]):
                self.imposta({g["stanza"]: g["nuovo"]})
            elif g["tipo"] == "casa" and g["delta"]:
                self.chiedi(g["delta"])
            elif g["tipo"] in ("gira", "stanza", "forse", "attesa_stanza") and not g.get("mosso") and adesso - g.get("t0", 0) < 0.45 and not self.dita:
                t, dove = self.ultimo_tap                              # doppio tocco: esplode o si ricompone
                if adesso - t < 0.5 and math.hypot(pos.x() - dove.x(), pos.y() - dove.y()) < 60:
                    self.esplodi(not self.esploso)
                    self.ultimo_tap = (-99.0, QPointF())
                else:
                    self.ultimo_tap = (adesso, QPointF(pos))
        due_stanza = g and g["tipo"] == "due_stanza"
        if len(self.dita) == 1:                                       # resta un dito: gira soltanto
            self.gesto = {"tipo": "nulla"} if due_stanza else {"tipo": "gira", "t0": -99, "inizio": QPointF(pos), "mosso": True}
        elif self.dita:
            self._inizia(pos, adesso)
        else:
            self.gesto = None

    def rotella(self, pos, gradi_rotella):
        f = math.exp(gradi_rotella * 0.0015)
        stanza = self.stanza_sotto(pos) if self.esploso else None
        if stanza:
            s = self.stanze[stanza]
            s["scala"] = max(.4, min(3, s["scala"] * f))
        else:
            self.scala = max(.3, min(3, self.scala * f))

    def esplodi(self, si):
        self.esploso = si
        if not si:
            for s in self.stanze.values():
                s["giro"] = math.atan2(math.sin(s["giro"]), math.cos(s["giro"]))
