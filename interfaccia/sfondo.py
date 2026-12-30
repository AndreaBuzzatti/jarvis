"""Lo sfondo vivo: pavimento a reticolo in prospettiva, neuroni che fluttuano e il globo .

- Il pavimento sparisce in lontananza; si illumina sotto i neuroni bassi e vibra quando Jarvis parla.
- I neuroni (punti piccoli e nitidi) formano tre grandi nuvole collegate che vagano piano; dentro la nuvola ognuno
  gira attorno al centro, così restano vicini e uniti. Quando si tocca il globo convergono tutti verso di lui. Lungo i collegamenti scorrono di continuo piccoli impulsi di luce;
  ogni tanto un collegamento si accende tutto. Più veloci quando Jarvis elabora.
- Quando Jarvis ascolta o parla quasi tutti i neuroni si radunano sul globo, poi si sciolgono di nuovo in rete.
- MARK III: al centro del globo si accende il nucleo (triangolo luminoso con gli anelli a tacche).
- Il globo può essere anche un ologramma dorato: sfera fatta di archi spezzati, tracce a circuito, anelli interni,
  una spirale, bordi sfrangiati e scintille, in luce additiva. Sempre lo stesso disegno: a riposo piccolo e lento, quando
  Jarvis ascolta o parla grande e più veloce; con la voce pulsa e si accende. I neuroni (orbite) continuano a girare attorno.
"""
import math, os, random

import numpy as np
from PySide6.QtCore import QLineF, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QPolygonF, QRadialGradient

from disegno import BLU, LUCE, RAME, alfa, mischia, sprite_luce

# stile dello sfondo: "neuroni", "filamenti", "particelle" oppure "orbite" (si può provare con JARVIS_SFONDO=...)
STILE = os.environ.get("JARVIS_SFONDO", "orbite")
GLOBO = os.environ.get("JARVIS_GLOBO", "sfera")      # "ologramma" (dorato), "organico" o "sfera"
N_NEURONI = 110
N_GRUPPI = 3
N_SFERA = 340
RAGGIO_LINK = 105


class Sfondo:
    def __init__(self, w, h, stile=None):
        self.w, self.h = w, h
        self.stile = stile or STILE
        self.oy = int(h * 0.60)                 # orizzonte del pavimento
        self.ox = w / 2
        self.fisso = self._fisso(True)            # con le righe del pavimento
        self.fisso_voce = self._fisso(False)      # senza righe orizzontali: quando Jarvis parla vibrano
        self.luce = sprite_luce(18, BLU)
        self.luci = [sprite_luce(r, BLU, centro=240) for r in range(3, 9)]     # punti piccoli e nitidi
        self.luce_terra = self._luce_terra()
        rnd = np.random.default_rng(11)
        # gruppi che vagano piano (rimbalzano sui bordi) e neuroni che girano attorno al centro del loro gruppo
        self.centri = np.column_stack([np.array([w * .22, w * .5, w * .78]), np.array([h * .38, h * .62, h * .4])])
        ang = rnd.uniform(0, 2 * np.pi, N_GRUPPI)
        vel = rnd.uniform(5, 10, N_GRUPPI)
        self.vel_centri = np.column_stack([np.cos(ang) * vel, np.sin(ang) * vel])
        self.gruppo = rnd.integers(0, N_GRUPPI, N_NEURONI)
        self.orbita = np.sqrt(rnd.uniform(0, 1, N_NEURONI)) * 215 + 10      # nuvole grandi e piene, non anelli
        self.angolo = rnd.uniform(0, 2 * np.pi, N_NEURONI)
        self.giro = rnd.uniform(0.03, 0.12, N_NEURONI) * np.where(self.gruppo % 2 == 0, 1, -1)   # ogni nuvola gira compatta
        self.schiaccia = rnd.uniform(0.55, 0.8, N_NEURONI)
        self.pos = self._posizioni()
        self.taglia = rnd.uniform(0.0, 1.0, N_NEURONI)
        self.sul_globo = rnd.uniform(0, 1, N_NEURONI) < 0.92          # chi si raduna sul globo (Jarvis parla o lo tocchi)
        i = np.arange(N_SFERA) + 0.5
        y = 1 - 2 * i / N_SFERA
        r = np.sqrt(1 - y * y)
        t = i * 2.39996
        self.sfera = np.column_stack([np.cos(t) * r, y, np.sin(t) * r])
        self.meta = self.sfera[(np.arange(N_NEURONI) * 3) % N_SFERA] * rnd.uniform(0.8, 1.15, (N_NEURONI, 1))
        self.disegnati = self.pos.copy()
        self.lampi = []                         # collegamenti accesi: (i, j, istante)
        self.rotazione = 0.0
        self.t = 0.0
        self.effetto = {"filamenti": Filamenti, "particelle": Particelle, "orbite": Orbite}.get(self.stile)
        self.effetto = self.effetto(w, h, self) if self.effetto else None

    # ---------------------------------------------------------------- parti fisse
    def _fisso(self, righe):
        w, h = self.w, self.h
        pm = QPixmap(w, h)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        g = QRadialGradient(w / 2, h * .45, max(w, h) * .72)
        g.setColorAt(0, QColor("#0a2238")); g.setColorAt(.55, QColor("#04101c")); g.setColorAt(1, QColor("#01040a"))
        p.fillRect(0, 0, w, h, g)
        self._righe(p, 0.0, orizzontali=righe)
        self._ombra(p)
        p.end()
        return pm

    def _ombra(self, p):
        w, h = self.w, self.h
        nebbia = QLinearGradient(0, self.oy - 12, 0, self.oy + 150)
        nebbia.setColorAt(0, QColor(4, 16, 28, 255)); nebbia.setColorAt(1, QColor(4, 16, 28, 0))
        p.fillRect(QRectF(0, self.oy - 12, w, 162), nebbia)
        g = QRadialGradient(w / 2, h / 2, max(w, h) * .62)
        g.setColorAt(.62, QColor(0, 0, 0, 0)); g.setColorAt(1, QColor(0, 0, 0, 165))
        p.fillRect(0, 0, w, h, g)

    def _luce_terra(self):
        pm = QPixmap(120, 44)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.scale(120 / 160, 44 / 160)
        g = QRadialGradient(80, 80, 80)
        g.setColorAt(0, alfa(BLU, 70)); g.setColorAt(1, alfa(BLU, 0))
        p.fillRect(0, 0, 160, 160, g)
        p.end()
        return pm

    # ---------------------------------------------------------------- movimento
    def _posizioni(self):
        c = self.centri[self.gruppo]
        return np.column_stack([c[:, 0] + np.cos(self.angolo) * self.orbita,
                                c[:, 1] + np.sin(self.angolo) * self.orbita * self.schiaccia])

    def passo(self, dt, stato, raduno, globo_c, globo_r, voce):
        self.t += dt
        veloce = {"elabora": 3.2, "ascolto": 1.6}.get(stato, 1.0)
        self.rotazione += dt * (0.25 + (0.9 if stato in ("parla", "elabora") else 0) + (0.35 if stato == "ascolto" else 0))
        if self.effetto:
            self.effetto.passo(dt, stato, raduno, globo_c, globo_r, voce)
            return
        self.centri += self.vel_centri * dt * veloce
        for asse, lim in ((0, self.w), (1, self.h)):
            fuori = (self.centri[:, asse] < 260) | (self.centri[:, asse] > lim - 260)
            self.vel_centri[fuori, asse] = np.where(self.centri[fuori, asse] < 260, 1, -1) * np.abs(self.vel_centri[fuori, asse])
        self.angolo += self.giro * dt * veloce
        self.pos = self._posizioni()
        # posizioni sul globo che gira
        c, s = math.cos(self.rotazione), math.sin(self.rotazione)
        x = self.meta[:, 0] * c - self.meta[:, 2] * s
        y = self.meta[:, 1]
        respiro = 1 + voce * 0.12
        meta = np.column_stack([globo_c.x() + x * globo_r * 1.25 * respiro, globo_c.y() + y * globo_r * 1.25 * respiro])
        f = np.where(self.sul_globo, raduno, 0)[:, None]
        self.disegnati = self.pos + (meta - self.pos) * f
        # ogni tanto un collegamento si accende (più spesso quando elabora)
        if random.random() < dt * (2.5 if stato == "elabora" else 0.9):
            i = random.randrange(N_NEURONI)
            d = np.hypot(*(self.disegnati - self.disegnati[i]).T)
            vicini = np.where((d > 1) & (d < RAGGIO_LINK))[0]
            if len(vicini):
                self.lampi.append((i, int(random.choice(vicini)), self.t))
        self.lampi = [l for l in self.lampi if self.t - l[2] < 0.9]

    # ---------------------------------------------------------------- disegno
    def disegna(self, p, voce):
        if voce > 0.02:
            p.drawPixmap(0, 0, self.fisso_voce)
            self._righe(p, voce, orizzontali=True, radiali=False)
        else:
            p.drawPixmap(0, 0, self.fisso)
        if self.effetto:
            self.effetto.disegna(p)
            return
        P = self.disegnati
        dx = P[:, None, 0] - P[None, :, 0]
        dy = P[:, None, 1] - P[None, :, 1]
        d = np.sqrt(dx * dx + dy * dy)
        ii, jj = np.where(np.triu((d < RAGGIO_LINK) & (d > 0)))
        if len(ii) > 700:                           # radunati sul globo sono tutti vicini: ne disegno al massimo ~700
            passo = int(np.ceil(len(ii) / 700))
            ii, jj = ii[::passo], jj[::passo]
        livello = np.minimum(3, ((1 - d[ii, jj] / RAGGIO_LINK) * 4).astype(int))
        tratti = np.column_stack([P[ii], P[jj]])
        livelli = [[QLineF(*r) for r in tratti[livello == k].tolist()] for k in range(4)]
        for k, linee in enumerate(livelli):        # colore già mescolato col fondo: pieno è molto più veloce sui computer piccoli
            if linee:
                p.setPen(QPen(mischia(QColor(6, 20, 34), QColor(46, 168, 255), (18 + 20 * k) / 255), 0))
                p.drawLines(linee)
        if len(ii):                                 # impulsi che scorrono lungo i collegamenti (verso alterno)
            vicini = d[ii, jj] < RAGGIO_LINK * 0.8
            a, b = ii[vicini], jj[vicini]
            if len(a):
                seme = ((a * 37 + b * 91) % 97) / 97.0
                verso = np.where((a + b) % 2 == 0, 1.0, -1.0)
                f = (self.t * (0.35 + seme * 0.3) * verso + seme) % 1.0
                X = P[a, 0] + (P[b, 0] - P[a, 0]) * f
                Y = P[a, 1] + (P[b, 1] - P[a, 1]) * f
                p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
                p.setPen(QPen(QColor(150, 215, 255), 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.SquareCap))
                p.drawPoints([QPointF(x, y) for x, y in zip(X.tolist(), Y.tolist())])
                p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        for i, j, t0 in self.lampi:                       # collegamenti accesi con l'impulso che corre
            f = (self.t - t0) / 0.9
            a = int(220 * math.sin(math.pi * f))
            p.setPen(QPen(alfa(LUCE, a), 1.6))
            p1, p2 = QPointF(*P[i]), QPointF(*P[j])
            p.drawLine(p1, p2)
            q = p1 + (p2 - p1) * f
            p.drawPixmap(QPointF(q.x() - 6, q.y() - 6), self.luci[3])
        for (x, y), tg in zip(P.tolist(), self.taglia.tolist()):
            if y > self.oy:
                p.drawPixmap(QPointF(x - 60, y + 6), self.luce_terra)
            sp = self.luci[min(5, int(tg * 6))]
            p.drawPixmap(QPointF(x - sp.width() / 2, y - sp.height() / 2), sp)

    def _righe(self, p, voce, orizzontali=True, radiali=True):
        w, h, ox, oy = self.w, self.h, self.ox, self.oy
        for i in range(1, 31 if orizzontali else 1):
            z = i / 30
            y = oy + (z ** 2.2) * (h - oy + 120)
            p.setPen(QPen(alfa(BLU, 10 + 50 * z), 1))
            if voce > 0.02:
                pts = [QPointF(x, y + math.sin(x / 38 + i * 0.7 + self.t * 11) * 4.5 * voce * z * (1 - abs(x - ox) / w))
                       for x in range(0, w + 48, 48)]
                p.drawPolyline(QPolygonF(pts))
            else:
                p.drawLine(QPointF(0, y), QPointF(w, y))
        for k in range(-30, 31) if radiali else ():
            p.setPen(QPen(alfa(BLU, max(8, 40 - abs(k))), 1))
            p.drawLine(QPointF(ox + k * 6, oy), QPointF(ox + k * 150, h + 120))


class Globo:
    """Il globo di punti; nel MARK III con il nucleo al centro."""

    def __init__(self, sfondo, stile=None):
        self.sf = sfondo
        self.sfera = sfondo.sfera
        self.aloni = {}
        self.stile = stile or GLOBO
        rnd = np.random.default_rng(21)
        # nucleo organico: punti a chiazze (metà sparsi, metà attorno a 6 "poli"), un terzo dentro per dare volume
        n_sup, n_dentro = 560, 170
        poli = rnd.normal(size=(6, 3))
        poli /= np.linalg.norm(poli, axis=1, keepdims=True)
        sparsi = rnd.normal(size=(n_sup // 2, 3))
        chiazze = poli[rnd.integers(0, 6, n_sup - n_sup // 2)] * 1.0 + rnd.normal(scale=.24, size=(n_sup - n_sup // 2, 3))
        sup = np.vstack([sparsi, chiazze])
        sup /= np.linalg.norm(sup, axis=1, keepdims=True)
        dentro = rnd.normal(size=(n_dentro, 3))
        dentro /= np.linalg.norm(dentro, axis=1, keepdims=True)
        self.dir = np.vstack([sup, dentro])
        self.raggio = np.concatenate([rnd.uniform(.94, 1.04, n_sup), rnd.uniform(.15, .8, n_dentro) ** .7])
        self.deriva = rnd.normal(size=self.dir.shape)                         # direzione in cui ognuno ondeggia
        self.deriva -= (self.deriva * self.dir).sum(1, keepdims=True) * self.dir
        self.deriva /= np.linalg.norm(self.deriva, axis=1, keepdims=True) + 1e-9
        self.fase = rnd.uniform(0, 6.3, len(self.dir))
        self.velo = rnd.uniform(.25, .7, len(self.dir))
        self.taglia = rnd.uniform(.5, 1.25, len(self.dir)) * np.concatenate([np.ones(n_sup), np.full(n_dentro, .7)])
        self.scintille = rnd.choice(n_sup, 9, replace=False)                  # punti che ogni tanto si staccano
        if self.stile == "ologramma":
            self._prepara_ologramma()

    # ------------------------------------------------------------------ ologramma dorato
    def _prepara_ologramma(self):
        """Circa 4000 tratti fra archi, tracce a circuito,
        trattini di dati quasi orizzontali, raggi sfrangiati che escono di lato, anelli e spirale; poi bagliore."""
        rnd = np.random.default_rng(7)
        pezzi = []                                   # (punti Nx3, gruppo, luminosità, spessore)

        def a_caso_su_sfera(schiaccia=1.0):
            v = rnd.normal(size=3)
            v[1] *= schiaccia
            return v / np.linalg.norm(v)

        def arco(p0, t0, lungo, raggio, passo=.09):
            n = max(2, int(lungo / passo) + 1)
            a = np.linspace(0, lungo, n)[:, None]
            return (np.cos(a) * p0 + np.sin(a) * t0) * raggio

        def tangente(p0, orizzontale):
            if orizzontale:                          # lungo il parallelo: le righe quasi orizzontali del film
                t0 = np.array([-p0[2], 0, p0[0]]) + rnd.normal(scale=.15, size=3)
            else:
                t0 = rnd.normal(size=3)
            t0 -= t0.dot(p0) * p0
            return t0 / (np.linalg.norm(t0) + 1e-9)

        for _ in range(190):                         # guscio: archi spezzati, per lo più orizzontali
            p0 = a_caso_su_sfera()
            pezzi.append((arco(p0, tangente(p0, rnd.uniform() < .7), rnd.uniform(.08, .55), rnd.uniform(.9, 1.08)), 0,
                          rnd.uniform(.4, 1), 1.0))
        for _ in range(110):                         # tracce a circuito su più strati
            lat, lon, rr = rnd.uniform(-1.3, 1.3), rnd.uniform(0, 6.28), rnd.uniform(.55, 1.0)
            punti = []
            for gamba in range(int(rnd.integers(3, 6))):
                dlat, dlon = (0, rnd.uniform(-.45, .45)) if gamba % 2 == 0 else (rnd.uniform(-.3, .3), 0)
                for k in range(4):
                    punti.append((lat + dlat * k / 3, lon + dlon * k / 3))
                lat, lon = lat + dlat, lon + dlon
            la, lo = np.array(punti).T
            pezzi.append((np.column_stack([np.cos(la) * np.cos(lo), np.sin(la), np.cos(la) * np.sin(lo)]) * rr, 0,
                          rnd.uniform(.45, 1), .8))
        for _ in range(480):                         # trattini di dati: corti, fitti, quasi orizzontali, anche dentro
            p0 = a_caso_su_sfera() * rnd.uniform(.35, 1.05) ** .4
            d = np.array([1, rnd.normal(scale=.12), rnd.normal(scale=.5)])
            d /= np.linalg.norm(d)
            pezzi.append((np.vstack([p0, p0 + d * rnd.uniform(.03, .14)]), 0, rnd.uniform(.35, 1), .9))
        for _ in range(170):                         # bordi sfrangiati: raggi che escono, soprattutto di lato
            dd = a_caso_su_sfera(schiaccia=.45)
            uscita = np.array([np.sign(dd[0]) * rnd.uniform(.06, .32), rnd.normal(scale=.02), 0])
            base = dd * rnd.uniform(.97, 1.05)
            pezzi.append((np.vstack([base, base + uscita]), 0, rnd.uniform(.35, .9), .8))
        for raggio, inclinazione, gruppo in ((.82, .5, 1), (.68, -.9, 2), (.52, 1.3, 1), (.36, -.2, 2)):   # anelli interni
            asse = np.array([0, math.cos(inclinazione), math.sin(inclinazione)])
            u = np.cross(asse, [1, 0, 0]); u /= np.linalg.norm(u)
            v = np.cross(asse, u)
            inizio = 0.0
            while inizio < 6.2:
                lungo = rnd.uniform(.3, 1.1)
                a = np.linspace(inizio, min(6.28, inizio + lungo), 10)[:, None]
                pezzi.append(((np.cos(a) * u + np.sin(a) * v) * raggio * rnd.uniform(.97, 1.03), gruppo, rnd.uniform(.6, 1), 1.3))
                inizio += lungo + rnd.uniform(.08, .35)
        for giri, spost in ((3.2, 0.0), (2.6, 2.1)):  # due spirali luminose dal centro
            a = np.linspace(0, giri * math.pi, 60) + spost
            rr = np.linspace(.06, .9, 60)
            pezzi.append((np.column_stack([np.cos(a) * rr, np.sin(a) * rr * .35, np.sin(a) * rr]), 3, 1.0, 2.2))
        self.olo_punti = np.vstack([q[0] for q in pezzi])
        self.olo_gruppo = np.concatenate([np.full(len(q[0]), q[1]) for q in pezzi])
        fine = np.cumsum([len(q[0]) for q in pezzi])
        inizio = np.concatenate([[0], fine[:-1]])
        self.olo_seg = np.concatenate([np.column_stack([np.arange(i, f - 1), np.arange(i + 1, f)]) for i, f in zip(inizio, fine)])
        self.olo_luce = np.concatenate([np.full(f - i - 1, q[2]) for (i, f), q in zip(zip(inizio, fine), pezzi)])
        self.olo_spessore = np.concatenate([np.full(f - i - 1, q[3]) for (i, f), q in zip(zip(inizio, fine), pezzi)])
        self.olo_fase = rnd.uniform(0, 6.3, len(self.olo_seg))
        self.olo_nodi = np.array([f - 1 for f in fine[190:190 + 110]])
        self.olo_scintille = np.array([a_caso_su_sfera(schiaccia=.6) for _ in range(110)])
        self.olo_sc_fase = rnd.uniform(0, 1, 110)
        self.olo_sc_velo = rnd.uniform(.25, .6, 110)
        self.olo_aloni = {}
        self.olo_buf = None

    def _ologramma(self, p, c, r, rotazione, voce, stato, t, quanto):
        """Disegna su un'immagine a parte (a mezza risoluzione quando è grande), poi la posa con un bagliore sfocato
        sotto: la luce riempie lo spazio tra le linee come nel film."""
        scala = .5 if r > 100 else 1.0
        lato = int(r * 2.9 * scala) + 4
        nuovo = self.olo_buf is None or self.olo_buf.width() != lato
        if nuovo:
            self.olo_buf = QImage(lato, lato, QImage.Format.Format_ARGB32_Premultiplied)
        buf = self.olo_buf
        self.olo_conta = getattr(self, "olo_conta", 0) + 1
        if nuovo or self.olo_conta % 2:              # le linee 30 volte al secondo: gira piano, non si nota (metà lavoro)
            buf.fill(0)
            q = QPainter(buf)
            q.setRenderHint(QPainter.RenderHint.Antialiasing, True)   # senza, da grande si vedevano i gradini dei pixel
            q.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
            self._linee_ologramma(q, QPointF(lato / 2, lato / 2), r * scala, rotazione, voce, stato, t, quanto)
            q.end()
        dest = QRectF(c.x() - lato / scala / 2, c.y() - lato / scala / 2, lato / scala, lato / scala)
        p.save()
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
        sfocata = buf.scaled(max(1, lato // 6), max(1, lato // 6), Qt.AspectRatioMode.IgnoreAspectRatio,
                             Qt.TransformationMode.SmoothTransformation)
        p.setOpacity(.55 + .2 * voce)
        p.drawImage(dest, sfocata)                   # bagliore largo
        p.setOpacity(1.0)
        p.drawImage(dest, buf)
        p.restore()

    def _linee_ologramma(self, p, c, r, rotazione, voce, stato, t, quanto):
        attivo = stato in ("ascolto", "parla", "elabora")
        giro = rotazione * .6
        P = self.olo_punti
        out = np.empty_like(P)
        for gruppo, (velo, incl) in {0: (1.0, .32), 1: (-1.7, .9), 2: (2.3, -.4), 3: (1.4, .15)}.items():
            sel = self.olo_gruppo == gruppo
            a = giro * velo + gruppo
            cs, sn = math.cos(a), math.sin(a)
            x = P[sel, 0] * cs - P[sel, 2] * sn
            z = P[sel, 0] * sn + P[sel, 2] * cs
            y = P[sel, 1]
            ci, si = math.cos(incl + .06 * math.sin(t * .3)), math.sin(incl + .06 * math.sin(t * .3))
            out[sel] = np.column_stack([x, y * ci - z * si, y * si + z * ci])
        battito = 1 + .05 * voce * math.sin(t * 9) + .015 * math.sin(t * 1.7)
        X = c.x() + out[:, 0] * r * battito
        Y = c.y() + out[:, 1] * r * battito
        Z = out[:, 2]
        i, j = self.olo_seg[:, 0], self.olo_seg[:, 1]
        prof = (Z[i] + Z[j]) / 2
        tremolio = .8 + .2 * np.sin(t * (2.5 if attivo else 1.2) + self.olo_fase)
        bordo = np.sqrt(((X[i] - c.x()) ** 2 + (Y[i] - c.y()) ** 2)) / (r * battito)        # il guscio esterno più acceso del centro
        luce = self.olo_luce * (.3 + .55 * (prof + 1.1) / 2.1 + .25 * np.clip(bordo, 0, 1)) * tremolio * (.85 + .4 * voce)
        tieni = (np.arange(len(luce)) % 2 == 0) | (self.olo_spessore > 1.5) if r < 60 else np.ones(len(luce), bool)
        base = max(.6, r / 110)
        for k, (lo, hi) in enumerate(((0, .35), (.35, .55), (.55, .75), (.75, 9))):
            sel = tieni & (luce >= lo) & (luce < hi)
            if not sel.any():
                continue
            a = (k + 1) / 4
            colore = QColor(int(170 + 85 * a), int(70 + 115 * a), int(10 + 70 * a ** 3), int(95 + 150 * a))     # arancio, i più vicini giallo chiaro
            for spesso in (False, True):
                sel2 = sel & ((self.olo_spessore > 1.1) if spesso else (self.olo_spessore <= 1.1))
                if not sel2.any():
                    continue
                p.setPen(QPen(colore, base * (.8 + .35 * k) * (1.7 if spesso else 1), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                ii, jj = i[sel2], j[sel2]
                p.drawLines([QLineF(a1, b1, a2, b2) for a1, b1, a2, b2 in
                             zip(X[ii].tolist(), Y[ii].tolist(), X[jj].tolist(), Y[jj].tolist())])
        n = self.olo_nodi                            # nodi delle tracce a circuito
        davanti = n[Z[n] > -.2]
        p.setPen(QPen(QColor(255, 215, 140, 230), base * 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.SquareCap))
        p.drawPoints([QPointF(x, y) for x, y in zip(X[davanti].tolist(), Y[davanti].tolist())])
        u = (t * self.olo_sc_velo * (2.2 if attivo else 1) + self.olo_sc_fase) % 1.0      # scintille che si staccano
        d = self.olo_scintille
        cs, sn = math.cos(giro), math.sin(giro)
        sx = (d[:, 0] * cs - d[:, 2] * sn) * (1 + u * .6)
        sy = d[:, 1] * (1 + u * .25)
        for lo, hi, alfa_sc in ((0, .4, 240), (.4, .7, 160), (.7, 1.01, 80)):
            sel = (u >= lo) & (u < hi)
            p.setPen(QPen(QColor(255, 205, 120, alfa_sc), base * 1.9, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawPoints([QPointF(c.x() + x * r, c.y() + y * r) for x, y in zip(sx[sel].tolist(), sy[sel].tolist())])
        forte = .7 + .3 * quanto + .4 * voce        # cuore bianco-oro
        g = QRadialGradient(c, r * .2)
        g.setColorAt(0, QColor(255, 240, 200, int(min(255, 200 * forte))))
        g.setColorAt(.35, QColor(255, 160, 50, int(min(255, 110 * forte))))
        g.setColorAt(1, QColor(255, 140, 30, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(g)
        p.drawEllipse(c, r * .2, r * .2)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(255, 225, 160, int(min(255, 200 * forte))), base * 1.6))
        p.drawEllipse(c, r * .11, r * .11 * (.55 + .45 * abs(math.cos(giro * 1.4))))

    def disegna(self, p, c, r, rotazione, tema, voce, stato, t, nucleo):
        if self.stile == "ologramma":
            chiave = int(r / 6)
            if chiave not in self.olo_aloni:
                if len(self.olo_aloni) > 40:
                    self.olo_aloni.clear()
                self.olo_aloni[chiave] = sprite_luce(chiave * 8, QColor(255, 150, 40), centro=60)
            alone = self.olo_aloni[chiave]
            p.drawPixmap(QPointF(c.x() - alone.width() / 2, c.y() - alone.height() / 2), alone)
            self._ologramma(p, c, r, rotazione, voce, stato, t, nucleo)
            if stato == "parla" and voce > 0.02:             # onde della voce, dorate
                for w in range(3):
                    pts = []
                    for a in range(0, 361, 6):
                        ar = math.radians(a)
                        rr = r * (1.42 + w * .13) + math.sin(ar * 9 + w + t * 4) * 10 * voce * math.sin(ar * 3 + t)
                        pts.append(QPointF(c.x() + math.cos(ar) * rr, c.y() + math.sin(ar) * rr))
                    p.setPen(QPen(QColor(255, 190, 90, int((140 - w * 40) * min(1, voce * 1.5))), 2 - w * .5))
                    p.drawPolyline(QPolygonF(pts))
            return
        # alone
        chiave = int(r / 6)
        if chiave not in self.aloni:
            if len(self.aloni) > 40:
                self.aloni.clear()
            self.aloni[chiave] = sprite_luce(chiave * 12, BLU, centro=90)
        alone = self.aloni[chiave]
        p.drawPixmap(QPointF(c.x() - alone.width() / 2, c.y() - alone.height() / 2), alone)
        if self.stile == "organico":
            self._organico(p, c, r, rotazione, voce, stato, t)
            livello = np.zeros(0, int)
        else:
            cs, sn = math.cos(rotazione), math.sin(rotazione)
            x = self.sfera[:, 0] * cs - self.sfera[:, 2] * sn
            z = self.sfera[:, 0] * sn + self.sfera[:, 2] * cs
            y = self.sfera[:, 1]
            prof = (z + 1) / 2
            livello = np.minimum(3, (prof * 4).astype(int))
        for k in range(4 if len(livello) else 0):
            sel = livello == k
            if not sel.any():
                continue
            a = .25 + .75 * (k + .5) / 4
            p.setPen(QPen(QColor(int(150 + 90 * a), int(215 + 30 * a), 255, int(255 * a)), max(1.6, r / 70) * (0.8 + k * 0.25),
                          Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            pts = [QPointF(c.x() + xx * r, c.y() + yy * r) for xx, yy in zip(x[sel].tolist(), y[sel].tolist())]
            p.drawPoints(pts)
        # anelli orbitali: uno diventa rosso-rame nel MARK III
        p.setBrush(Qt.BrushStyle.NoBrush)
        for i, (k, inclin) in enumerate(((1.14, -12), (1.3, 9))):
            if self.sf.stile == "orbite" and (i == 0 or tema < 0.02):   # con le orbite niente doppioni (resta il rame del MARK III)
                continue
            colore = mischia(alfa(LUCE, 100), alfa(RAME, 190), tema) if i == 1 else alfa(LUCE, 90)
            p.save()
            p.translate(c)
            p.rotate(inclin)
            p.setPen(QPen(colore, 1.2 + (0.8 * tema if i == 1 else 0)))
            p.drawEllipse(QPointF(0, 0), r * k, r * k * 0.27)
            p.restore()
        # onde della voce
        if stato == "parla" and voce > 0.02:
            for w in range(3):
                pts = []
                for a in range(0, 361, 6):
                    ar = math.radians(a)
                    rr = r * (1.42 + w * .13) + math.sin(ar * 9 + w + t * 4) * 10 * voce * math.sin(ar * 3 + t)
                    pts.append(QPointF(c.x() + math.cos(ar) * rr, c.y() + math.sin(ar) * rr))
                p.setPen(QPen(alfa(LUCE, (140 - w * 40) * min(1, voce * 1.5)), 2 - w * .5))
                p.drawPolyline(QPolygonF(pts))
        disegna_nucleo(p, c, r, nucleo, voce, t)


def disegna_nucleo(p, c, r, quanto, voce, t):
    """Il cuore del globo. quanto=0: punto di luce (MARK II); quanto=1: triangolo con anello a tacche (MARK III)."""
    luce = 0.75 + 0.25 * voce + 0.05 * math.sin(t * 2.2)
    g = QRadialGradient(c, r * (0.22 + 0.25 * quanto))
    g.setColorAt(0, QColor(235, 248, 255, int(230 * luce)))
    g.setColorAt(.4, alfa(BLU, 120 * luce))
    g.setColorAt(1, alfa(BLU, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(g)
    p.drawEllipse(c, r * (0.22 + 0.25 * quanto), r * (0.22 + 0.25 * quanto))
    if quanto <= 0.01:
        return
    q = quanto
    p.save()
    p.translate(c)
    # anello a tacche: 10 trapezi che si accendono uno dopo l'altro durante l'upgrade
    ri, re = r * 0.40, r * 0.54
    for i in range(10):
        accesa = min(1.0, max(0.0, q * 10 - i))
        if accesa <= 0:
            continue
        a0 = math.radians(i * 36 - 90 + 5 + t * 6)
        a1 = math.radians(i * 36 - 90 + 31 + t * 6)
        poly = QPolygonF([QPointF(math.cos(a0) * ri, math.sin(a0) * ri), QPointF(math.cos(a0) * re, math.sin(a0) * re),
                          QPointF(math.cos(a1) * re, math.sin(a1) * re), QPointF(math.cos(a1) * ri, math.sin(a1) * ri)])
        p.setPen(QPen(alfa(LUCE, 200 * accesa), 1.2))
        p.setBrush(alfa(QColor(120, 200, 255), 70 * accesa * luce))
        p.drawPolygon(poly)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(alfa(LUCE, 160 * q), 1.5))
    p.drawEllipse(QPointF(0, 0), re + r * 0.05, re + r * 0.05)
    # triangolo rovesciato luminoso
    lato = r * 0.30 * (0.6 + 0.4 * q)
    tri = QPainterPath()
    for k in range(3):
        a = math.radians(90 + k * 120)
        punto = QPointF(math.cos(a) * lato, math.sin(a) * lato)
        tri.lineTo(punto) if k else tri.moveTo(punto)
    tri.closeSubpath()
    for larg, a in ((r * 0.16, 40), (r * 0.09, 90), (r * 0.045, 255)):
        p.setPen(QPen(QColor(220, 242, 255, int(a * q * luce)), larg, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawPath(tri)
    p.restore()


# ===================================================================== stili alternativi ai neuroni
FONDO = QColor(6, 20, 34)


def pieno(colore, a):
    """Colore già mescolato col fondo: pieno si disegna molto più in fretta (sui computer piccoli le linee trasparenti costano)."""
    return mischia(FONDO, QColor(colore.red(), colore.green(), colore.blue()), max(0.0, min(1.0, a)))


def _bezier(S, C1, C2, G, n):
    u = np.linspace(0, 1, n)[:, None]
    return (1 - u) ** 3 * S + 3 * (1 - u) ** 2 * u * C1 + 3 * (1 - u) * u ** 2 * C2 + u ** 3 * G


def _punto_su(P, u):
    """Punto a frazione u (0..1) lungo una spezzata."""
    x = u * (len(P) - 1)
    i = min(int(x), len(P) - 2)
    f = x - i
    return P[i] * (1 - f) + P[i + 1] * f


class Filamenti:
    """Filamenti di luce curvi che dai bordi arrivano al globo, con qualche ramo; impulsi che corrono verso il globo."""

    def __init__(self, w, h, sfondo):
        self.w, self.h, self.sf = w, h, sfondo
        rnd = np.random.default_rng(5)
        partenze = [(-.01, .16), (-.01, .43), (-.01, .72), (.12, 1.01), (.36, 1.02), (.64, 1.02), (.88, 1.01),
                    (1.01, .72), (1.01, .43), (1.01, .16), (.27, -.01), (.73, -.01)]
        self.fili = []
        for fx, fy in partenze:
            rami = [(rnd.uniform(.2, .6), rnd.choice([-1, 1]) * rnd.uniform(.6, 1.1), rnd.uniform(90, 220), rnd.uniform(0, 1))
                    for _ in range(int(rnd.integers(1, 3)))]
            self.fili.append({"S": np.array([fx * w, fy * h]), "curva": rnd.uniform(-.32, .32), "fase": rnd.uniform(0, 6.3),
                              "impulsi": rnd.uniform(0, 1, 6), "vel": rnd.uniform(.8, 1.25), "rami": rami})
        self.t, self.avanza, self.forza = 0.0, 0.0, 0.0
        self.linee = []

    def passo(self, dt, stato, raduno, gc, gr, voce):
        self.t += dt
        spinta = 1 + 3.5 * raduno + 1.5 * voce + (1.5 if stato == "elabora" else 0)
        self.avanza += dt * 0.11 * spinta
        self.forza = min(1.0, 0.35 + 0.5 * raduno + 0.3 * voce)
        G0 = np.array([gc.x(), gc.y()])
        self.linee = []
        for fl in self.fili:
            S = fl["S"]
            d = G0 - S
            L = np.hypot(*d) or 1
            G = G0 - d / L * gr * 1.2                       # finisce sul bordo del globo
            n = np.array([-d[1], d[0]]) / L
            off = fl["curva"] * L * (1 + .1 * math.sin(self.t * .35 + fl["fase"]))
            P = _bezier(S, S + d * .33 + n * off, S + d * .72 + n * off * .45, G, 44)
            rami = []
            for u0, lato, lung, ph in fl["rami"]:
                A = _punto_su(P, u0)
                tg = _punto_su(P, min(1, u0 + .02)) - A
                tg = tg / (np.hypot(*tg) or 1)
                ang = math.atan2(tg[1], tg[0]) + lato * (1 + .08 * math.sin(self.t * .5 + ph * 6))
                fine = A - np.array([math.cos(ang), math.sin(ang)]) * lung      # il ramo va all'indietro, verso fuori
                ctrl = (A + fine) / 2 + np.array([-math.sin(ang), math.cos(ang)]) * lung * .25
                u = np.linspace(0, 1, 14)[:, None]
                rami.append(((1 - u) ** 2 * fine + 2 * (1 - u) * u * ctrl + u ** 2 * A, ph))
            self.linee.append((P, rami, fl))

    def disegna(self, p):
        f = self.forza
        p.setBrush(Qt.BrushStyle.NoBrush)
        poli = [QPolygonF([QPointF(x, y) for x, y in P.tolist()]) for P, _, _ in self.linee]
        rami = [QPolygonF([QPointF(x, y) for x, y in R.tolist()]) for _, rr, _ in self.linee for R, _ in rr]
        vicino = [QPolygonF([QPointF(x, y) for x, y in P[30:].tolist()]) for P, _, _ in self.linee]
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        p.setPen(QPen(pieno(BLU, .09 * f / .35), 5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
        for q in poli:
            p.drawPolyline(q)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setPen(QPen(pieno(BLU, .30 * f / .35), 0))
        for q in poli:
            p.drawPolyline(q)
        p.setPen(QPen(pieno(BLU, .20 * f / .35), 0))
        for q in rami:
            p.drawPolyline(q)
        p.setPen(QPen(pieno(LUCE, .45 * f / .35), 1.3))         # più acceso vicino al globo
        for q in vicino:
            p.drawPolyline(q)
        # impulsi che corrono verso il globo, con una scia
        quanti = 2 + int(round(4 * min(1, (f - .35) / .5)))
        sprite = self.sf.luci[4]
        scia = []
        for P, rr, fl in self.linee:
            for k in range(quanti):
                u = (self.avanza * fl["vel"] + fl["impulsi"][k]) % 1.0
                q = _punto_su(P, u)
                p.drawPixmap(QPointF(q[0] - sprite.width() / 2, q[1] - sprite.height() / 2), sprite)
                for j in range(1, 5):
                    scia.append((_punto_su(P, max(0, u - j * .012)), j))
            for R, ph in rr:
                u = (self.avanza * 1.6 + ph) % 1.0
                q = _punto_su(R, u)
                scia.append((q, 0))
        for j in range(5):
            punti = [QPointF(*q) for q, jj in scia if jj == j]
            if punti:
                p.setPen(QPen(pieno(LUCE, .9 - j * .17), 2.4 - j * .35, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                p.drawPoints(punti)


class Particelle:
    """Polvere luminosa in profondità che scorre in correnti attorno al globo; al tocco ci cade dentro a spirale."""
    N = 600

    def __init__(self, w, h, sfondo):
        self.w, self.h = w, h
        rnd = self.rnd = np.random.default_rng(9)
        self.pos = np.column_stack([rnd.uniform(0, w, self.N), rnd.uniform(0, h, self.N)])
        self.z = rnd.uniform(.15, 1.0, self.N)               # profondità: 1 = vicino (più grande e veloce)
        self.fase = rnd.uniform(0, 6.3, self.N)
        self.vel = np.zeros((self.N, 2))
        self.t = 0.0

    def passo(self, dt, stato, raduno, gc, gr, voce):
        self.t += dt
        c = np.array([gc.x(), gc.y()])
        d = self.pos - c
        dist = np.hypot(d[:, 0], d[:, 1])[:, None] + 1
        tang = np.column_stack([-d[:, 1], d[:, 0]]) / dist
        giro = (18 + 2600 / (dist + 120)) * self.z[:, None] * (1 + 2 * (stato == "elabora"))
        onda = np.column_stack([np.sin(self.t * .3 + self.fase), np.cos(self.t * .23 + self.fase * 1.3)]) * 6
        dentro = -d / dist * (raduno * 420 * self.z[:, None])
        meta = tang * giro + onda + dentro
        self.vel += (meta - self.vel) * min(1, dt * 2.5)
        self.pos += self.vel * dt
        arrivati = (dist[:, 0] < gr * 1.05) & (raduno > .2)
        fuori = (self.pos[:, 0] < -30) | (self.pos[:, 0] > self.w + 30) | (self.pos[:, 1] < -30) | (self.pos[:, 1] > self.h + 30)
        rinasce = arrivati | fuori
        if rinasce.any():                                   # rinascono su un bordo a caso
            n = int(rinasce.sum())
            lato = self.rnd.integers(0, 4, n)
            x = np.where(lato == 0, -20, np.where(lato == 1, self.w + 20, self.rnd.uniform(0, self.w, n)))
            y = np.where(lato == 2, -20, np.where(lato == 3, self.h + 20, self.rnd.uniform(0, self.h, n)))
            self.pos[rinasce] = np.column_stack([x, y])
            self.vel[rinasce] = 0

    def disegna(self, p):
        brillo = .55 + .45 * np.sin(self.t * 1.7 + self.fase * 3)
        luce = self.z * brillo
        vicine = self.z > .55                               # scie corte per quelle vicine: si vedono le correnti
        if vicine.any():
            A, V = self.pos[vicine], self.vel[vicine] * .09
            p.setPen(QPen(pieno(LUCE, .5), 1.2))
            p.drawLines([QLineF(a[0], a[1], a[0] - v[0], a[1] - v[1]) for a, v in zip(A.tolist(), V.tolist())])
        for k, (lo, hi, larg) in enumerate(((0, .3, 1.7), (.3, .55, 2.3), (.55, .8, 3.0), (.8, 2, 3.8))):
            sel = (luce >= lo) & (luce < hi)
            if sel.any():
                p.setPen(QPen(pieno(LUCE, .45 + .18 * k), larg, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                p.drawPoints([QPointF(x, y) for x, y in self.pos[sel].tolist()])


class Orbite:
    """Punti che girano su orbite ellittiche sottili attorno al globo, con inclinazioni diverse; al tocco si stringono."""

    def __init__(self, w, h, sfondo):
        self.sf = sfondo
        rnd = np.random.default_rng(3)
        self.orbite = []
        for k, extra in enumerate((45, 120, 210, 320, 450, 610, 790)):
            self.orbite.append({"extra": extra, "incl": rnd.uniform(-24, 24), "piatta": rnd.uniform(.2, .4),
                                "w": (0.9 if k % 2 == 0 else -0.75) / math.sqrt(1 + extra / 120),
                                "punti": rnd.uniform(0, 6.3, int(rnd.integers(2, 4))), "scia": rnd.uniform(.3, .6)})
        self.t, self.gc, self.gr, self.stringi, self.forza = 0.0, QPointF(), 46.0, 0.0, .35

    def passo(self, dt, stato, raduno, gc, gr, voce):
        self.t += dt * (1 + 2.5 * raduno + (1.5 if stato == "elabora" else 0))
        self.gc, self.gr = QPointF(gc), gr
        self.stringi = raduno
        self.forza = min(1.0, .35 + .5 * raduno + .3 * voce)

    def disegna(self, p):
        f = self.forza
        sprite, piccolo = self.sf.luci[4], self.sf.luci[2]
        for o in self.orbite:
            a = self.gr * 1.45 + o["extra"] * (1 - .62 * self.stringi)
            b = a * o["piatta"]
            p.save()
            p.translate(self.gc)
            p.rotate(o["incl"])
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(pieno(BLU, (.22 if o["extra"] < 400 else .15) * f / .35), 0))
            p.drawEllipse(QPointF(0, 0), a, b)
            r = QRectF(-a, -b, 2 * a, 2 * b)
            for th0 in o["punti"]:
                th = th0 + self.t * o["w"]
                dietro = math.sin(th) < 0                   # metà dietro al globo: più tenue
                verso = 1 if o["w"] > 0 else -1
                p.setPen(QPen(pieno(LUCE, (.35 if dietro else .7) * f / .35), 1.4))   # scia luminosa dietro al punto
                p.drawArc(r, int(-math.degrees(th) * 16), int(math.degrees(o["scia"]) * 16 * verso))
                x, y = a * math.cos(th), b * math.sin(th)
                sp = piccolo if dietro else sprite
                p.drawPixmap(QPointF(x - sp.width() / 2, y - sp.height() / 2), sp)
            p.restore()
