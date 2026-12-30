"""MARK III – la grafica di Jarvis a tutto schermo: globo, casa in 3D, finestre di vetro. Mouse o schermo touch.

Si accende da sola con Jarvis (avvia.py) o a mano:  .venv/bin/python interfaccia/jarvis_mark3.py
La prima volta parte in stile MARK II: il tasto UPGRADE fa la trasformazione. Con DOWNGRADE si torna indietro.

Cosa si fa (dito o mouse):
  - scrivere e premere Invio = parlare con Jarvis dalla tastiera;
  - tocco sul globo o ASCOLTA = Jarvis ascolta (serve il microfono); trascinato giù, il globo va al centro;
  - tocco su una finestra = si apre. Si sposta trascinandola, si ingrandisce con due dita (o Ctrl + rotella), si chiude con la ✕
    o lanciandola verso il bordo. Le frecce accanto: leggi ad alta voce, pagina prima, pagina dopo;
  - la casa: vedi casa3d.py;
  - tasto F2 (o 8-10 dita che si aprono) = resta solo il globo; di nuovo = torna tutto. Cinque dita che si stringono = tutto a posto;
  - F11 = schermo intero, Esc = cancella quello che stai scrivendo, poi esce dallo schermo intero.
Le finestre compaiono solo se c'è qualcosa da mostrare.
"""
import faulthandler
import math
import os
import re
import sys
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QEvent, QLineF, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFontMetrics, QIcon, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QPolygonF, QRadialGradient
from PySide6.QtWidgets import QApplication, QWidget

import disegno
import suono
from casa3d import Casa3D, gradi
from dati import Dati
from disegno import (ACCIAIO, AZZURRO, BIANCO, BLU, LUCE, ORO, RAME, ROSSO, TENUE, TESTO, alfa, carica_caratteri, con_bagliore, mischia, mono,
                     numero, orbitron, sagoma, scritta, vetro)
from finestre import FINESTRE, voce_finestra
from sfondo import Globo, Sfondo, pieno

CARTELLA = Path(__file__).resolve().parent.parent
FILE_MARK = CARTELLA / "mark.txt"
W, H = 1920, 1080              # la scena si disegna sempre a questa misura e si adatta allo schermo
W_COL = 380                    # larghezza delle due colonne di finestre
MARGINE = 26                   # spazio attorno alle scritte per il bagliore
M_VETRO = 30                   # spazio attorno al vetro per il suo bagliore
BASE_COLONNE, ALTEZZA_COLONNE = 1018, 150


def porta():
    """La porta del server: JARVIS_PORTA nel .env, se no 8765."""
    try:
        m = re.search(r"(?m)^\s*JARVIS_PORTA\s*=\s*(\d+)", (CARTELLA / ".env").read_text(encoding="utf-8-sig", errors="ignore"))
        return int(m.group(1)) if m else 8765
    except OSError:
        return 8765


def morbido(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def esce(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def mezzo(a, b, t):
    return QRectF(a.x() + (b.x() - a.x()) * t, a.y() + (b.y() - a.y()) * t,
                  a.width() + (b.width() - a.width()) * t, a.height() + (b.height() - a.height()) * t)


class Finestra:
    def __init__(self, fid, spec):
        self.titolo, self.colonna, alto, self.dim_aperta, self.f_riposo, self.f_aperta, self.c_e = spec
        self.id, self.presente = fid, False
        self.casa = QRectF(60 if self.colonna == "sx" else W - 60 - W_COL, 150, W_COL, alto)
        self.rect = QRectF(self.casa)
        self.aperta = False
        self.pm_riposo = self.pm_aperta = None
        self.ver_riposo = self.ver_aperta = None
        self.zone = []
        self.anim = None               # (da, a, inizio, durata)
        self.svela = None              # (inizio, apre, fx, fy)
        self.vel = QPointF(0, 0)
        self.storia = []
        self.pagina, self.pagine = 0, 1
        self.t_freccia = (None, -9.0)  # quale freccia è stata toccata e quando (si illumina)
        self.ha_voce = False           # c'è qualcosa da leggere a voce
        self.t_arrivo = time.time()


class Interfaccia(QWidget):
    def __init__(self, dati):
        super().__init__()
        self.dati = dati
        self.setAttribute(Qt.WidgetAttribute.WA_AcceptTouchEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
        self.setWindowTitle("J.A.R.V.I.S. MARK III")
        self.setMinimumSize(960, 540)
        self.sigla, self.nome = "J.A.R.V.I.S.", "Jarvis"
        self.config_vista = False
        self.sfondo = Sfondo(W, H)
        self.globo = Globo(self.sfondo)
        self.casa3d = Casa3D(QPointF(W / 2, 530), 0.55, self._imposta_casa, self._chiedi_casa)
        self.conferma = None
        self.al_centro = "casa"                          # "casa" oppure "globo"
        self.globo_preso = None                          # dove il dito sta trascinando il globo
        self.t_globo = -99.0
        self.nucleo = None                               # solo il globo: istante in cui è partita
        self.t_nucleo = -99.0
        self.presa5 = self.presa8 = None
        self.colonne_h = [0.0] * 12
        self.colonne_zone = []
        self.nastro = (None, None)
        self.finestre = {fid: Finestra(fid, spec) for fid, spec in FINESTRE.items()}
        self.ordine = list(self.finestre)                # l'ultima è quella sopra
        self.ver_posti = None
        self.t = time.time()
        self.dita, self.onde = {}, []
        self.richiamo = None
        self.globo_c, self.globo_r = QPointF(W / 2, 192), 46.0
        self.raduno = self.voce = 0.0
        self.mark = 3 if self._mark_salvato() else 2
        v = float(self.mark == 3)
        self.tema_trans = (v, v, 0.0, 1.0)               # da, a, inizio, durata
        self.upgrade = self.lampo = self.rimbalzo = None
        self.attese, self.t_attese = {}, 0.0
        self.sotto = ("", 0.0)
        self.ultima_conv = None
        self.avviso = ("", 0.0, "")
        self.scrivo, self.in_attesa = "", False          # quello che si sta scrivendo; True = aspetto la risposta
        self.cache_testi, self.cache_marchio, self.pm_sigla = {}, {}, None
        self.pulsanti = []
        larghezza, gap = 178, 20
        x = W / 2 - (4 * larghezza + 3 * gap) / 2
        for pid, etichetta in (("ascolta", "ASCOLTA"), ("attesa", "ATTESA"), ("modalita", "MODALITÀ"), ("upgrade", "UPGRADE")):
            self.pulsanti.append((pid, etichetta, QRectF(x, H - 78, larghezza, 52)))
            x += larghezza + gap
        self.scala, self.spost = 1.0, QPointF(0, 0)
        self.fps, self._fotogrammi, self._t_fps = 0, 0, time.time()
        self.avvio = time.time()                         # sequenza d'avvio (anelli e controlli)
        self.sistema, self.t_sistema, self._cpu_prima = {}, 0.0, None
        self.timer = QTimer(self, timeout=self.passo, interval=16)
        self.timer.start()

    @staticmethod
    def _mark_salvato():
        try:
            return FILE_MARK.read_text(encoding="utf-8").strip() == "3"
        except OSError:
            return False

    @staticmethod
    def _salva_mark(m):
        try:
            FILE_MARK.write_text(str(m), encoding="utf-8")
        except OSError:
            pass

    # ================================================================= tempo e stato
    def tema(self):
        da, a, inizio, durata = self.tema_trans
        return da + (a - da) * morbido((self.t - inizio) / durata)

    def cambia_tema(self, verso, durata=1.4, ritardo=0.0):
        self.tema_trans = (self.tema(), verso, self.t + ritardo, durata)

    def _leggi_config(self):
        """Nome e colore scelti nel .env (li dice il server)."""
        c = self.dati.config
        if self.config_vista or not c:
            return
        self.config_vista = True
        self.nome, self.sigla = c.get("assistente") or "Jarvis", c.get("sigla") or "J.A.R.V.I.S."
        if (c.get("colore") or "").lower() not in ("", "#2ea8ff"):
            disegno.colora(c["colore"])
            self.sfondo = Sfondo(W, H)
            self.globo = Globo(self.sfondo)
            self.casa3d.cache.clear()
        self.cache_testi.clear()
        self.cache_marchio.clear()
        self.pm_sigla, self.nastro = None, (None, None)
        self.dati.versione += 1
        self.setWindowTitle(self.sigla + " MARK III")

    def _disponi(self):
        """Le finestre con qualcosa da mostrare, una sotto l'altra nelle due colonne; le altre spariscono."""
        presenti = tuple(fid for fid, f in self.finestre.items() if f.c_e(self.dati.finestre))
        if presenti == self.ver_posti:
            return
        self.ver_posti = presenti
        y = {"sx": 150, "dx": 40}
        for fid, f in self.finestre.items():
            if fid not in presenti:
                if f.aperta:
                    f.aperta, f.svela, f.anim = False, None, None
                f.presente = False
                continue
            posto = QRectF(f.casa.x(), y[f.colonna], f.casa.width(), f.casa.height())
            y[f.colonna] += f.casa.height() + 26
            if not f.presente:
                f.presente, f.t_arrivo, f.rect = True, self.t, QRectF(posto)
            elif not f.aperta and not self.nucleo and posto != f.casa:
                f.anim = (QRectF(f.rect), QRectF(posto), self.t, 0.5)
            f.casa = posto
        troppo = {c: max(1.0, (v - 26 - 40) / 800) for c, v in y.items()}
        for f in self.finestre.values():                 # colonna troppo piena: si stringe lo spazio tra una e l'altra
            if f.presente and troppo[f.colonna] > 1:
                f.casa.moveTop(40 + (f.casa.top() - 40) / troppo[f.colonna])

    def passo(self):
        adesso = time.time()
        dt = min(0.05, adesso - self.t)
        self.t = adesso
        ferma = self.isMinimized() or not self.isVisible()
        if self.timer.interval() != (400 if ferma else 16):
            self.timer.setInterval(400 if ferma else 16)
        if ferma:
            return
        self._leggi_config()
        self._disponi()
        stato = self.dati.interazione if self.dati.ok else "riposo"
        if self.upgrade:
            k = adesso - self.upgrade
            if k >= 3.0 and self.mark != 3:
                self.mark = 3
                self.lampo = self.rimbalzo = adesso
                self._salva_mark(3)
            if k > 4.0:
                self.upgrade = None
        aperta = any(f.aperta for f in self.finestre.values())
        attivo = stato in ("ascolto", "parla")
        if attivo and not aperta:                        # ascolta o parla: il globo scende al centro, grande
            c, r = QPointF(W / 2, H * .47), 190.0
        elif self.al_centro == "globo":
            c, r = QPointF(W / 2, H * .47), 150.0
        else:                                            # a riposo sta piccolo in alto, sopra la casa
            c, r = QPointF(W / 2, 192), 46.0
        if self.nucleo:
            c, r = QPointF(W / 2, H * .47), 165.0
        if self.globo_preso is not None:
            c = self.globo_preso
        if self.al_centro == "globo":
            self.casa3d.sposta(QPointF(W / 2, 205), 0.11)
        else:
            self.casa3d.sposta(QPointF(W / 2, 530), 0.55)
        k = 1 - math.exp(-dt * 4)
        self.globo_c += (c - self.globo_c) * k
        self.globo_r += (r - self.globo_r) * k
        toccato = adesso - self.t_globo < 3.0 or any(x["tipo"] == "globo" for x in self.dita.values())
        bersaglio = 1.0 if (attivo and not aperta) or toccato else (0.3 if stato == "elabora" and not aperta else 0.0)
        if self.nucleo:
            bersaglio = max(bersaglio, 0.5)
        self.raduno += (bersaglio - self.raduno) * (1 - math.exp(-dt * (4.0 if toccato else 2.2)))
        voce = (0.5 + 0.5 * abs(math.sin(adesso * 7.3)) * (0.6 + 0.4 * math.sin(adesso * 2.1))) if stato == "parla" else 0.0
        self.voce += (voce - self.voce) * (1 - math.exp(-dt * 10))
        self.sfondo.passo(dt, stato, self.raduno, self.globo_c, self.globo_r, self.voce)
        self.casa3d.aggiorna(self.dati.finestre.get("casa"), self.attese, self.dati.finestre.get("pianta") or ())
        self.casa3d.passo(dt, adesso, 1.0 if ((attivo and self.al_centro == "casa") or self.richiamo or self.conferma or self.nucleo) else 0.0)
        valori = [v for v, _, _ in self._valori_colonne()]
        massimo = max(valori + [1])
        for i in range(12):                              # le colonne crescono piano fino alla loro altezza
            j = i - (12 - len(valori))
            meta = 10 + (ALTEZZA_COLONNE - 10) * valori[j] / massimo if j >= 0 else 0
            self.colonne_h[i] += (meta - self.colonne_h[i]) * (1 - math.exp(-dt * 2.5))
        conv = self.dati.finestre.get("conversazione") or []
        if conv or self.dati.finestre:                   # sottotitolo: l'ultima risposta
            ultimo = conv[-1].get("id") if conv else 0
            if self.ultima_conv is not None and ultimo != self.ultima_conv and conv:
                self.sotto = (conv[-1].get("jarvis", ""), adesso)
            self.ultima_conv = ultimo
        if self.attese and adesso - self.t_attese > 1.5:  # temperature toccate: partono 1,5 s dopo l'ultimo tocco
            self.t_attese = adesso + 100
            self.dati.post("/casa", {"stanze": dict(self.attese)}, poi=self._casa_fatta)
        self.onde = [o for o in self.onde if adesso - o[1] < .7]
        self._muovi_finestre(dt)
        self._fotogrammi += 1
        if adesso - self._t_fps >= 1:
            self.fps, self._fotogrammi, self._t_fps = self._fotogrammi, 0, adesso
        self.update()

    def _casa_fatta(self, risposta):
        self.attese = {}
        if risposta.get("casa"):
            self.dati.finestre = dict(self.dati.finestre, casa=risposta["casa"])
        self.dati.versione += 1
        self.avviso = (risposta.get("testo") or "Il server non ha risposto.", time.time(), "CASA")

    def _imposta_casa(self, piano):
        """Temperature scelte sulla casa 3D: partono come quelle dei tasti + e − della finestra CASA."""
        self.attese.update(piano)
        self.t_attese = self.t - 1.2

    def _chiedi_casa(self, delta):
        casa = self.dati.finestre.get("casa") or {}
        lo, hi = casa.get("minima", 15), casa.get("massima", 25)
        piano, righe = {}, []
        for nome, s in (casa.get("stanze") or {}).items():
            ob = self.attese.get(nome, s.get("obiettivo"))
            if ob is not None:
                piano[nome] = max(lo, min(hi, round((ob + delta) * 2) / 2))
                righe.append(f"{nome.upper()}   {gradi(ob)} → {gradi(piano[nome])}")
        if piano:
            segno = "+" if delta > 0 else ""
            self.conferma = {"titolo": f"TUTTA LA CASA {segno}{delta:.1f} °C?".replace(".", ","), "righe": righe, "piano": piano}

    def _valori_colonne(self):
        """Le dodici colonne: gli ultimi video se c'è YouTube, se no i consumi ora per ora. (valore, etichetta, dettaglio)"""
        f = self.dati.finestre
        video = (f.get("youtube") or {}).get("recenti") or []
        if video:
            return [(v["visualizzazioni"], f"{v['visualizzazioni'] / 1000:.1f}K".replace(".", ",") if v["visualizzazioni"] >= 1000 else str(v["visualizzazioni"]),
                     f"{v['titolo']} · {numero(v['visualizzazioni'])} visualizzazioni · {numero(v['mi_piace'])} like") for v in reversed(video[:12])]
        return [(x["wh"], str(x["wh"]), f"Dalle {x['ora']}: {numero(x['wh'])} wattora") for x in (f.get("energia") or {}).get("ore") or []]

    def _muovi_finestre(self, dt):
        adesso = self.t
        tenute = {d["bersaglio"] for d in self.dita.values() if d["tipo"] == "finestra"}
        for f in list(self.finestre.values()):
            if f.anim:
                da, a, inizio, durata = f.anim
                x = (adesso - inizio) / durata
                f.rect = mezzo(da, a, esce(x))
                if x >= 1:
                    f.anim = None
            if f.svela and not f.svela[1] and adesso - f.svela[0] >= 0.32:        # vetro richiuso: torna a riposo
                f.svela = None
                f.aperta = False
                piccola = QRectF(0, 0, f.casa.width(), f.casa.height())
                piccola.moveCenter(f.rect.center())
                f.rect = piccola
                f.anim = (QRectF(piccola), QRectF(f.casa), adesso, 0.5)
            if f.id not in tenute and (abs(f.vel.x()) > 5 or abs(f.vel.y()) > 5) and not f.anim:
                f.rect.translate(f.vel * dt)
                f.vel *= 0.05 ** dt
                c = f.rect.center()
                verso_bordo = c.x() < 60 or c.x() > W - 60 or c.y() < 40 or c.y() > H - 40
                if f.aperta and verso_bordo:                                      # lanciata verso il bordo: si richiude
                    f.vel = QPointF(0, 0)
                    self.chiudi(f, None)
                elif not f.aperta:
                    if f.rect.left() < 0 or f.rect.right() > W:
                        f.vel.setX(-f.vel.x() * .5)
                        f.rect.moveLeft(max(0, min(W - f.rect.width(), f.rect.left())))
                    if f.rect.top() < 0 or f.rect.bottom() > H:
                        f.vel.setY(-f.vel.y() * .5)
                        f.rect.moveTop(max(0, min(H - f.rect.height(), f.rect.top())))

    # ================================================================= disegno
    def _dati_disegno(self):
        return {"finestre": self.dati.finestre, "attese": self.attese, "mark": self.mark}

    def _versione(self, f):
        v = (self.dati.versione, self.mark, tuple(sorted(self.attese.items())) if f.id == "casa" else (), f.pagina)
        return v + ((time.strftime("%H:%M"),) if f.id == "ora" else ())

    def _prepara(self, budget=2):
        """Ridisegna le scritte cambiate, al massimo `budget` per fotogramma (così non si sente il colpo)."""
        D = self._dati_disegno()
        for f in sorted((x for x in self.finestre.values() if x.presente), key=lambda f: not f.aperta):
            if budget <= 0:
                return
            v = self._versione(f)
            if f.ver_riposo != v:
                w, h = f.casa.width(), f.casa.height()
                def disegna(p, f=f, w=w, h=h):
                    p.translate(MARGINE, MARGINE)
                    f.f_riposo(p, w, h, D)
                f.pm_riposo = con_bagliore(w + 2 * MARGINE, h + 2 * MARGINE, disegna)
                f.ver_riposo = v
                budget -= 1
            tema = round(self.tema() * 4) / 4
            if f.aperta and f.ver_aperta != (v, f.dim_aperta, tema):
                # vetro e contenuto preparati insieme una volta sola: a ogni fotogramma si copia soltanto 
                aw, ah = f.dim_aperta
                zone, info = [], {}
                def disegna(p, f=f, aw=aw, ah=ah, zone=zone, info=info):
                    f.f_aperta(p, aw, ah, dict(D, pagina=f.pagina, info=info), zone)
                contenuto = con_bagliore(aw, ah, disegna, forza=0.45)
                img = QImage(aw + 2 * M_VETRO, ah + 2 * M_VETRO, QImage.Format.Format_ARGB32_Premultiplied)
                img.fill(0)
                q = QPainter(img)
                q.setRenderHint(QPainter.RenderHint.Antialiasing)
                vetro(q, QRectF(M_VETRO, M_VETRO, aw, ah), mischia(BLU, ROSSO, tema), mischia(ACCIAIO, RAME, tema))
                q.drawPixmap(M_VETRO, M_VETRO, contenuto)
                q.end()
                f.pm_aperta = QPixmap.fromImage(img)
                f.zone = zone
                f.ver_aperta = (v, f.dim_aperta, tema)
                f.pagine = info.get("pagine", 1)
                f.ha_voce = bool(voce_finestra(f.id, dict(D, pagina=f.pagina)))
                if f.pagina >= f.pagine:                     # il contenuto si è accorciato: torna all'ultima pagina
                    f.pagina, f.ver_aperta = f.pagine - 1, None
                budget -= 1

    def paintEvent(self, e):
        self._prepara()
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#02060c"))
        s = min(self.width() / W, self.height() / H)
        self.scala, self.spost = s, QPointF((self.width() - W * s) / 2, (self.height() - H * s) / 2)
        p.translate(self.spost)
        p.scale(s, s)
        p.setClipRect(QRectF(0, 0, W, H))
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        tema = self.tema()
        accento, bordo = mischia(BLU, ROSSO, tema), mischia(ACCIAIO, RAME, tema)
        stato = self.dati.interazione if self.dati.ok else "riposo"
        k_nucleo = self._k_nucleo()
        self.sfondo.disegna(p, self.voce)
        if k_nucleo < 1:
            p.setOpacity(1 - k_nucleo)
            self._colonne(p, tema)
            p.setOpacity(1)
        self.casa3d.disegna(p, tema, self.mark == 3)
        self.globo.disegna(p, self.globo_c, self.globo_r, self.sfondo.rotazione, tema, self.voce, stato, self.t, tema)
        self._anelli_hud(p, tema)
        if k_nucleo < 1:
            p.setOpacity(1 - k_nucleo)
            self._pannello_sistema(p)
            p.setOpacity(1)
        self._testata(p, tema)
        for fid in self.ordine:                          # finestre a riposo
            f = self.finestre[fid]
            if not f.presente or f.aperta or not f.pm_riposo:
                continue
            opac = min(1.0, max(0.0, (self.t - f.t_arrivo) / 0.6)) * self._richiamo_opacita(f)
            if opac <= 0.01:
                continue
            p.setOpacity(opac)
            r = self._richiamo_rect(f)
            if r.size() == f.casa.size():
                p.drawPixmap(QPointF(r.left() - MARGINE, r.top() - MARGINE), f.pm_riposo)
            else:
                k = r.width() / f.casa.width()
                p.drawPixmap(QRectF(r.left() - MARGINE * k, r.top() - MARGINE * k, (f.casa.width() + 2 * MARGINE) * k,
                                    (f.casa.height() + 2 * MARGINE) * k), f.pm_riposo, QRectF(f.pm_riposo.rect()))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(accento)
            p.drawRect(QRectF(r.left() - 18 if f.colonna == "sx" else r.right() + 15, r.top() + 4, 3, 26))
            p.setOpacity(1)
        for fid in self.ordine:                          # finestre aperte: la lastra di vetro nasce dal punto toccato
            if self.finestre[fid].aperta:
                self._disegna_aperta(p, self.finestre[fid], accento, bordo)
        self._parte_bassa(p, stato, tema)
        if k_nucleo > 0:
            self._linguette(p, k_nucleo, accento)
        self._nastro(p, tema)
        self._disegna_conferma(p, tema)
        self._sovrapposti(p, tema)
        self._avvio(p)
        for pos, t0 in self.onde:
            k = (self.t - t0) / .7
            p.setPen(QPen(alfa(LUCE, 200 * (1 - k)), 2.5 * (1 - k) + .5))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(pos, 24 + 90 * k, 24 + 90 * k)
        p.end()

    def _disegna_aperta(self, p, f, accento, bordo):
        r = QRectF(f.rect)
        p.save()
        if f.svela:
            inizio, apre, fx, fy = f.svela
            k = (self.t - inizio) / (0.5 if apre else 0.32)
            k = min(1.0, max(0.0, k))
            raggio = math.hypot(r.width(), r.height()) * (esce(k) if apre else 1 - k * k)
            centro = QPointF(r.left() + r.width() * fx, r.top() + r.height() * fy)
            clip = QPainterPath()
            clip.addEllipse(centro, raggio, raggio)
            p.setClipPath(clip)
            onda = 1 - k if apre else k
        else:
            onda = 0
        if f.pm_aperta:
            aw = f.dim_aperta[0]
            k = r.width() / max(1, aw)
            m = M_VETRO * k
            comparsa = max(0.0, 1 - (self.t - f.svela[0]) / 0.32) if (f.svela and not f.svela[1]) else 1.0
            p.setOpacity(comparsa)
            p.drawPixmap(r.adjusted(-m, -m, m, m), f.pm_aperta, QRectF(f.pm_aperta.rect()))
            if f.pagine > 1:
                scritta(p, QRectF(r.left(), r.bottom() - 48 * k, r.width() - 40 * k, 24 * k),
                        f"pagina {f.pagina + 1} di {f.pagine}  ·  scorri ↕", mono(max(9, int(13 * k))), TENUE,
                        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            p.setOpacity(1)
        else:
            vetro(p, r, accento, bordo)
        p.restore()
        tema = self.tema()
        if not (f.svela and not f.svela[1]):           # le tre frecce fuori dal vetro (LEGGI, SU, GIÙ) e la barretta delle pagine
            a = min(1.0, (self.t - f.svela[0]) / 0.5) if f.svela else 1.0
            colore = mischia(BLU, ROSSO, tema)
            parla = self.dati.interazione == "parla"
            attive = (f.ha_voce,
                      f.pagina > 0, f.pagina < f.pagine - 1)
            for i, q in enumerate(self._rect_frecce(f)):
                lampo = max(0.0, 1 - (self.t - f.t_freccia[1]) / 0.4) if f.t_freccia[0] == i else 0.0
                forza = (1.0 if attive[i] else 0.32) * a
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(alfa(mischia(colore, BIANCO, 0.5 * lampo), 215 * forza))
                p.drawRect(q)
                p.setPen(QPen(alfa(BIANCO, 240 * forza), 1.8))
                c = q.center()
                if i == 0 and parla and attive[0]:            # sta leggendo: un quadratino, toccandolo tace
                    p.setBrush(alfa(BIANCO, 240 * forza))
                    p.drawRect(QRectF(c.x() - 4, c.y() - 4, 8, 8))
                elif i == 0:                                   # ▶ leggi
                    p.drawPolyline(QPolygonF([QPointF(c.x() - 3, c.y() - 5), QPointF(c.x() + 3, c.y()), QPointF(c.x() - 3, c.y() + 5)]))
                else:                                          # ˄ su, ˅ giù
                    v = -1 if i == 1 else 1
                    p.drawPolyline(QPolygonF([QPointF(c.x() - 5, c.y() - 2.5 * v), QPointF(c.x(), c.y() + 2.5 * v),
                                              QPointF(c.x() + 5, c.y() - 2.5 * v)]))
            y = r.bottom() - 16
            p.setPen(QPen(alfa(BIANCO, 60 * a), 3))
            p.drawLine(QPointF(r.right() - 260, y), QPointF(r.right() - 40, y))
            larg = 220 / max(1, f.pagine)                       # la parte colorata: la pagina che si vede
            x0 = r.right() - 260 + larg * f.pagina
            p.setPen(QPen(alfa(colore, 230 * a), 3))
            p.drawLine(QPointF(x0, y), QPointF(x0 + (70 if f.pagine == 1 else larg), y))
        if onda > 0.02 and f.svela:                                # il bordo dell'onda
            inizio, apre, fx, fy = f.svela
            k = min(1.0, (self.t - inizio) / (0.5 if apre else 0.32))
            raggio = math.hypot(r.width(), r.height()) * (esce(k) if apre else 1 - k * k)
            centro = QPointF(r.left() + r.width() * fx, r.top() + r.height() * fy)
            p.save()
            clip = QPainterPath(); clip.addRect(r.adjusted(-30, -30, 30, 30))
            p.setClipPath(clip)
            p.setBrush(Qt.BrushStyle.NoBrush)
            for larg, a in ((14, 40), (6, 90), (2, 230)):
                p.setPen(QPen(alfa(LUCE, a * onda), larg))
                p.drawEllipse(centro, raggio, raggio)
            p.restore()

    def _testata(self, p, tema):
        if self.pm_sigla is None:
            self.pm_sigla = con_bagliore(700, 50, lambda q: scritta(q, QRectF(0, 14, 700, 24), self.sigla, orbitron(14, spazio=8), LUCE,
                                                                    Qt.AlignmentFlag.AlignHCenter))
        p.drawPixmap(QPointF(W / 2 - 350, 6), self.pm_sigla)
        testo = "MARK III" if self.mark == 3 else "MARK II"
        chiave = (testo, round(tema * 12))
        if chiave not in self.cache_marchio:
            self.cache_marchio = {k: v for k, v in self.cache_marchio.items() if k[0] == testo}
            self.cache_marchio[chiave] = self._marchio(testo, tema)
        pm = self.cache_marchio[chiave]
        scala = 1.0
        if self.rimbalzo and self.t - self.rimbalzo < 0.6:
            scala = 1 + 0.25 * (1 - esce((self.t - self.rimbalzo) / 0.6))
        w, h = pm.width() * scala, pm.height() * scala
        p.drawPixmap(QRectF(W / 2 - w / 2, 70 - h / 2, w, h), pm, QRectF(pm.rect()))

    def _marchio(self, testo, tema):
        """La scritta in acciaio spazzolato; nel MARK III riflessi rossi e cornice d'oro.
        Durante l'upgrade l'acciaio passa al rosso (al massimo a metà del passaggio), a upgrade finito
        torna acciaio con i riflessi rossi."""
        picco = math.sin(math.pi * max(0.0, min(1.0, tema)))       # 0 → 1 a metà → 0: il rosso del passaggio
        riflessi = {.46: (QColor(205, 42, 34), .85), .52: (QColor(122, 14, 10), .9), .82: (QColor(255, 140, 125), .5)}

        def disegna(p):
            font = orbitron(46, spazio=12)
            path = QPainterPath()
            larg = QFontMetrics(font).horizontalAdvance(testo)
            path.addText(QPointF(380 - larg / 2, 64), font, testo)
            g = QLinearGradient(0, 22, 0, 66)
            for pos, col in ((0, "#fbfdff"), (.24, "#cfd6de"), (.46, "#8b95a1"), (.52, "#5c6570"), (.6, "#a7b0bb"), (.82, "#e9eef3"), (1, "#98a1ab")):
                c = mischia(QColor(col), QColor(255, 214, 170), tema * .3)              # appena più caldo
                if pos in riflessi:                                                     # bande rosse dell'acciaio
                    c = mischia(c, riflessi[pos][0], riflessi[pos][1] * tema)
                g.setColorAt(pos, mischia(c, QColor(255, 62, 44), .8 * picco))          # rosso pieno a metà upgrade
            p.fillPath(path, g)
            if tema > 0.05:
                p.setPen(QPen(alfa(ORO, 230 * tema), 1.4))
                p.drawPath(path)
        bagliore = mischia(mischia(LUCE, ORO, tema), ROSSO, max(picco, .45 * tema))
        return con_bagliore(760, 90, disegna, colore=bagliore, forza=0.35 + .25 * picco)

    def _testo(self, chiave, larghezza, disegna, alto=140):
        if chiave not in self.cache_testi:
            if len(self.cache_testi) > 30:
                self.cache_testi.clear()
            self.cache_testi[chiave] = con_bagliore(larghezza, alto, disegna)
        return self.cache_testi[chiave]

    def _parte_bassa(self, p, stato, tema):
        larg = 1180
        aperta = any(f.aperta for f in self.finestre.values())
        x0, y0 = W / 2 - larg / 2, (H - 182 if aperta else H - 236)
        if self.scrivo:
            etichetta, testo = "SCRIVI · INVIO PER MANDARE", self.scrivo + "▌"
        elif stato == "ascolto":
            etichetta, testo = "IN ASCOLTO", ""
        elif stato == "elabora" or self.in_attesa:
            etichetta, testo = "ELABORO", ""
        elif stato == "parla" or self.t - self.sotto[1] < 12:
            etichetta, testo = self.nome.upper(), self.sotto[0]
        elif self.t - self.avviso[1] < 8:
            etichetta, testo = self.avviso[2], self.avviso[0]
        else:
            etichetta, testo = "", ""
            if self.mark == 2 and not self.upgrade and not self.nucleo:
                etichetta, testo = "NUOVO", "Tocchi UPGRADE per passare a MARK III"
        if etichetta:
            limite = 95 if aperta else 230                     # con una finestra aperta c'è posto per una riga
            if len(testo) > limite:
                testo = "…" + testo[-(limite - 2):].split(" ", 1)[-1]
            def disegna(p, etichetta=etichetta, testo=testo):
                scritta(p, QRectF(20, 10, larg, 20), etichetta, orbitron(12, spazio=6), AZZURRO, Qt.AlignmentFlag.AlignHCenter)
                scritta(p, QRectF(20, 36, larg, 100), testo, mono(22), QColor(230, 244, 255),
                        Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, a_capo=True)
            pm = self._testo(("sotto", etichetta, testo), larg + 40, disegna, alto=140 if not aperta else 80)
            p.drawPixmap(QPointF(x0 - 20, y0 - 10), pm)
            if stato in ("ascolto", "elabora") and not self.scrivo:                      # barrette che si muovono
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(alfa(LUCE, 200))
                for i in range(24):
                    a = abs(math.sin(self.t * (6 if stato == "ascolto" else 11) + i * .55)) * (18 if stato == "ascolto" else 8) + 3
                    x = W / 2 - 24 * 7 + i * 14
                    p.drawRoundedRect(QRectF(x, y0 + 60 - a / 2, 5, a), 2, 2)
        k_nucleo = self._k_nucleo()
        p.setOpacity(1 - k_nucleo)                               # in modalità nucleo i tasti spariscono
        for pid, etichetta, r in (self.pulsanti if k_nucleo < 1 else ()):
            if pid == "upgrade" and self.mark == 3:
                etichetta = "DOWNGRADE"
            premuto = any(d["tipo"] == "pulsante" and d["bersaglio"] == pid for d in self.dita.values())
            colore = mischia(alfa(LUCE, 150), alfa(ORO, 220), tema) if pid == "upgrade" else alfa(LUCE, 140)
            p.setPen(QPen(colore, 1.4))
            p.setBrush(alfa(BLU, 70 if premuto else 22))
            p.drawRoundedRect(r, 14, 14)
            scritta(p, r, etichetta, orbitron(14, spazio=4), BIANCO, Qt.AlignmentFlag.AlignCenter)
        p.setOpacity(1)

    def _sovrapposti(self, p, tema):
        if self.upgrade:
            k = self.t - self.upgrade
            if k < 1.7:                                               # la scansione che scende
                y = H * (k / 1.7)
                g = QLinearGradient(0, y - 160, 0, y)
                c = mischia(LUCE, ROSSO, k / 1.7)
                g.setColorAt(0, alfa(c, 0)); g.setColorAt(1, alfa(c, 60))
                p.fillRect(QRectF(0, y - 160, W, 160), g)
                p.setPen(QPen(alfa(BIANCO, 220), 2))
                p.drawLine(QPointF(0, y), QPointF(W, y))
            if k < 3.0:
                perc = min(100, int(k / 3.0 * 100))
                font = orbitron(13, spazio=6)
                testo = f"UPGRADE IN CORSO   {perc:3d}%"
                larg = QFontMetrics(font).horizontalAdvance("UPGRADE IN CORSO   100%") + 40
                q = QRectF(W / 2 - larg / 2, 112, larg, 28)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(alfa(ROSSO, 225))                          # cartellino rosso con barra di avanzamento
                p.drawRect(q)
                scritta(p, q, testo, font, BIANCO, Qt.AlignmentFlag.AlignCenter)
                p.setBrush(alfa(BIANCO, 50))
                p.drawRect(QRectF(q.left(), q.bottom() + 6, larg, 3))
                p.setBrush(alfa(ROSSO, 240))
                p.drawRect(QRectF(q.left(), q.bottom() + 6, larg * k / 3.0, 3))
                a = 160 + 80 * math.sin(self.t * 9)                   # mirini rossi agli angoli dello schermo
                p.setPen(QPen(alfa(ROSSO, a), 3))
                for x, y, sx, sy in ((30, 30, 1, 1), (W - 30, 30, -1, 1), (30, H - 30, 1, -1), (W - 30, H - 30, -1, -1)):
                    p.drawPolyline(QPolygonF([QPointF(x + sx * 70, y), QPointF(x, y), QPointF(x, y + sy * 70)]))
        if self.lampo and self.t - self.lampo < 1.8:                  # dopo il lampo un alone rosso sui bordi che sfuma
            k = (self.t - self.lampo) / 1.8
            g = QRadialGradient(W / 2, H / 2, W * .62)
            g.setColorAt(.55, alfa(ROSSO, 0)); g.setColorAt(1, alfa(ROSSO, 130 * (1 - k)))
            p.fillRect(QRectF(0, 0, W, H), g)
        if self.lampo and self.t - self.lampo < 0.7:
            p.fillRect(QRectF(0, 0, W, H), alfa(BIANCO, 210 * (1 - (self.t - self.lampo) / 0.7)))

    # ================================================================= colonne, nastro, conferma
    def _colonne(self, p, tema):
        """Dodici colonne che salgono dal pavimento, sei per lato: gli ultimi video o i consumi delle ultime ore."""
        valori = self._valori_colonne()
        self.colonne_zone = []
        if not valori or not any(v for v, _, _ in valori):
            return
        migliore = max(range(len(valori)), key=lambda i: valori[i][0])
        fondo = QColor(4, 12, 22)
        colori = (mischia(fondo, ROSSO, .59), mischia(fondo, ROSSO, .86), mischia(fondo, ORO, .92)) if tema > 0.5 else \
                 (mischia(fondo, LUCE, .37), mischia(fondo, LUCE, .65), mischia(fondo, BIANCO, .9))
        gruppi, posti = ([], [], []), []                 # piani normali, piani della più alta, cime
        for i, h in enumerate(self.colonne_h):
            j = i - (12 - len(valori))
            if j < 0 or h < 2:
                continue
            x = (84 + i * 60) if i < 6 else (W - 84 - (11 - i) * 60)
            p.drawPixmap(QPointF(x - 60, BASE_COLONNE - 22), self.sfondo.luce_terra)
            piani = int(h / 6)
            for k in range(piani):
                gruppi[2 if k >= piani - 3 else int(j == migliore)].append(QRectF(x - 11, BASE_COLONNE - k * 6 - 3, 22, 3))
            posti.append((j, h, x, piani))
        p.setPen(Qt.PenStyle.NoPen)
        for rett, col in zip(gruppi, colori):
            if rett:
                p.setBrush(col)
                p.drawRects(rett)
        for j, h, x, piani in posti:
            top, testo = j == migliore, valori[j][1]
            pm = self._testo(("col", testo, top), 120, lambda q, testo=testo, top=top: scritta(
                q, QRectF(0, 4, 120, 18), testo, mono(12, 700 if top else 400), BIANCO if top else TESTO, Qt.AlignmentFlag.AlignHCenter), alto=26)
            p.drawPixmap(QPointF(x - 60, BASE_COLONNE - piani * 6 - 26), pm)
            self.colonne_zone.append((QRectF(x - 28, BASE_COLONNE - h - 30, 56, h + 40), valori[j][2]))
        titolo = "ULTIMI VIDEO · VISUALIZZAZIONI" if self.dati.finestre.get("youtube") else "ULTIME 12 ORE · WATTORA"
        for x0 in (84 - 11, W - 84 - 5 * 60 - 11):
            p.drawPixmap(QPointF(x0, BASE_COLONNE + 6), self._testo(("titolo colonne", titolo), 300, lambda q: scritta(
                q, QRectF(0, 2, 300, 18), titolo, mono(11), TENUE), alto=22))

    def _nastro(self, p, tema):
        """MARK III: la striscia rossa in fondo con le notizie che scorrono."""
        if tema < 0.02:
            return
        f = self.dati.finestre
        pezzi = [self.sigla + " MARK III"]
        y = f.get("youtube") or {}
        if y:
            pezzi.append(f"ISCRITTI YOUTUBE {numero(y.get('iscritti'))}" + (f" ▲ +{numero(y['crescita'])} OGGI" if (y.get("crescita") or 0) > 0 else ""))
            if y.get("recenti"):
                v = y["recenti"][0]
                pezzi.append(f"ULTIMO VIDEO: {v['titolo'].upper()} · {numero(v['visualizzazioni'])} VISUALIZZAZIONI")
        m = f.get("meteo")
        if m:
            pezzi.append(f"METEO {m['gradi']}° {m['cielo'].upper()} · DOMANI {m['domani']['min']}–{m['domani']['max']}°")
        st = {k: s["attuale"] for k, s in ((f.get("casa") or {}).get("stanze") or {}).items() if s.get("attuale") is not None}
        if st:
            pezzi.append("CASA " + " · ".join(f"{k.upper()} {gradi(v)}" for k, v in st.items()))
        if f.get("energia"):
            pezzi.append(f"CONSUMI {numero(f['energia']['watt'])} W")
        for quando in ("oggi", "domani"):
            pezzi += [f"{quando.upper()} {e.get('ora') or ''} {e.get('titolo', '').upper()}" for e in ((f.get("agenda") or {}).get(quando) or [])[:2]]
        pezzi += [a["testo"].upper() for a in (f.get("avvisi") or [])[:3]]
        testo = "      ///      ".join(pezzi) + "      ///      "
        if self.nastro[0] != testo:
            font = mono(14, 700)
            larg = QFontMetrics(font).horizontalAdvance(testo) + 4
            pm = QPixmap(larg, 22)
            pm.fill(Qt.GlobalColor.transparent)
            q = QPainter(pm)
            q.setRenderHint(QPainter.RenderHint.TextAntialiasing)
            scritta(q, QRectF(0, 0, larg, 22), testo, font, BIANCO, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            q.end()
            self.nastro = (testo, pm)
        pm = self.nastro[1]
        y = H - 22
        p.fillRect(QRectF(0, y, W, 22), alfa(ROSSO, 140 * tema))
        p.fillRect(QRectF(0, y, W, 1.5), alfa(QColor(255, 120, 110), 230 * tema))
        p.setOpacity(tema)
        x = -((self.t * 70) % pm.width())
        while x < W:
            p.drawPixmap(QPointF(x, y), pm)
            x += pm.width()
        p.setOpacity(1)

    def _rect_conferma(self):
        c = self.conferma
        h = 190 + 30 * len(c["righe"])
        r = QRectF(W / 2 - 330, H / 2 - h / 2, 660, h)
        no = QRectF(r.center().x() - 200, r.bottom() - 84, 180, 56)
        si = QRectF(r.center().x() + 20, r.bottom() - 84, 180, 56)
        return r, no, si

    def _disegna_conferma(self, p, tema):
        if not self.conferma:
            return
        c = self.conferma
        r, no, si = self._rect_conferma()
        p.fillRect(QRectF(0, 0, W, H), QColor(0, 0, 0, 110))
        p.fillPath(sagoma(r), QColor(3, 10, 20, 225))
        vetro(p, r, mischia(BLU, ROSSO, tema), mischia(ACCIAIO, RAME, tema))
        scritta(p, QRectF(r.left(), r.top() + 32, r.width(), 30), c["titolo"], orbitron(20, spazio=3), BIANCO, Qt.AlignmentFlag.AlignHCenter)
        for i, riga in enumerate(c["righe"]):
            scritta(p, QRectF(r.left(), r.top() + 80 + 30 * i, r.width(), 26), riga, mono(18), TESTO, Qt.AlignmentFlag.AlignHCenter)
        arancio = QColor(255, 138, 31)
        for q, testo, col in ((no, "ANNULLA", LUCE), (si, "CONFERMA", arancio)):
            p.setPen(QPen(alfa(col, 200), 1.6))
            p.setBrush(alfa(col, 30))
            p.drawRoundedRect(q, 12, 12)
            scritta(p, q, testo, orbitron(15, spazio=3), col, Qt.AlignmentFlag.AlignCenter)

    # ================================================================= anelli, sistema, avvio
    def _anelli_hud(self, p, tema):
        """Anelli sottili attorno al nucleo, come nel casco di Iron Man: archi che girano e una corona di tacche."""
        c, r, t = self.globo_c, self.globo_r, self.t
        p.setBrush(Qt.BrushStyle.NoBrush)
        R1, R2 = r * 1.3, r * 1.5
        q1 = QRectF(c.x() - R1, c.y() - R1, 2 * R1, 2 * R1)
        p.setPen(QPen(pieno(LUCE, .55), max(1.2, r / 80), Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
        base = (t * 14) % 360
        for k in range(3):                                         # tre archi che girano in senso orario
            p.drawArc(q1, int(-(base + k * 120) * 16), int(-68 * 16))
        if tema > 0.05:                                            # MARK III: un arco rosso che gira al contrario
            p.setPen(QPen(pieno(ROSSO, .85 * tema), max(1.6, r / 60), Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
            p.drawArc(q1.adjusted(-r * .06, -r * .06, r * .06, r * .06), int(((t * 22) % 360) * 16), int(40 * 16))
        ang = np.radians(np.arange(90) * 4 - (t * 9) % 360)              # corona di tacche che gira al contrario
        lung = np.where(np.arange(90) % 9 == 0, r * .12, r * .05)
        x0, y0 = c.x() + np.cos(ang) * R2, c.y() + np.sin(ang) * R2
        x1, y1 = c.x() + np.cos(ang) * (R2 + lung), c.y() + np.sin(ang) * (R2 + lung)
        vis = (np.arange(90) % 30) < 24                            # con tre "buchi", come un quadrante
        p.setPen(QPen(pieno(BLU, .6), 0))
        p.drawLines([QLineF(a, b, cc, d) for a, b, cc, d, v in zip(x0.tolist(), y0.tolist(), x1.tolist(), y1.tolist(), vis.tolist()) if v])

    def _leggi_sistema(self):
        """Processore, memoria e temperatura, dove il sistema li dice; più lo stato di server, cervello e casa."""
        info = {}
        try:
            v = [int(x) for x in open("/proc/stat").readline().split()[1:8]]
            tot, ozio = sum(v), v[3] + v[4]
            if self._cpu_prima:
                dt, di = tot - self._cpu_prima[0], ozio - self._cpu_prima[1]
                info["cpu"] = max(0, min(100, round(100 * (1 - di / max(1, dt)))))
            self._cpu_prima = (tot, ozio)
            m = {r.split(":")[0]: int(r.split()[1]) for r in open("/proc/meminfo")}
            info["ram"] = ((m["MemTotal"] - m["MemAvailable"]) / 1048576, m["MemTotal"] / 1048576)
        except (OSError, KeyError, ValueError, IndexError):
            try:
                info["cpu"] = min(100, round(os.getloadavg()[0] * 100 / (os.cpu_count() or 1)))
            except (OSError, AttributeError):            # Windows non lo dice
                pass
        try:
            temp = [int(z.read_text()) / 1000 for z in Path("/sys/class/thermal").glob("thermal_zone*/temp")]
            if temp:
                info["temp"] = round(max(temp))
        except (OSError, ValueError):
            pass
        return info

    def _stati(self):
        f = self.dati.finestre
        fuori = [("SERVER", self.dati.ok)]
        fuori += [("CERVELLO", s.get("ok")) for s in f.get("servizi") or [] if s.get("nome") == "Cervello"]
        return fuori + ([("HOME ASSISTANT", not f["casa"].get("errore"))] if f.get("casa") else [])

    def _pannello_sistema(self, p):
        if self.t - self.t_sistema > 2:
            self.sistema, self.t_sistema = self._leggi_sistema(), self.t
        i = self.sistema
        riga = " · ".join(([f"CPU {i['cpu']}%"] if "cpu" in i else []) + ([f"{i['temp']} °C"] if "temp" in i else [])
                          + ([f"RAM {i['ram'][0]:.1f} / {i['ram'][1]:.0f} GB".replace(".", ",")] if "ram" in i else []) + [f"{self.fps} FPS"])
        stati = self._stati()

        def disegna(pp):
            pp.translate(MARGINE, MARGINE)
            font = orbitron(11, spazio=4)
            if self.mark == 3:
                larg = QFontMetrics(font).horizontalAdvance("SISTEMA") + 16
                pp.setPen(Qt.PenStyle.NoPen)
                pp.setBrush(alfa(ROSSO, 225))
                pp.drawRect(QRectF(0, -3, larg, 20))
                scritta(pp, QRectF(0, -3, larg, 20), "SISTEMA", font, BIANCO, Qt.AlignmentFlag.AlignCenter)
            else:
                scritta(pp, QRectF(0, 0, 300, 18), "SISTEMA", font, AZZURRO)
            scritta(pp, QRectF(0, 24, 440, 18), riga, mono(12), TENUE)
            x, fm = 0, QFontMetrics(mono(12))
            for nome, ok in stati:                       # pallino verde o rosso + nome
                pp.setPen(Qt.PenStyle.NoPen)
                pp.setBrush(QColor(125, 255, 207) if ok else ROSSO)
                pp.drawEllipse(QPointF(x + 4, 52), 3.5, 3.5)
                scritta(pp, QRectF(x + 12, 43, 300, 18), nome, mono(12), TESTO)
                x += 30 + fm.horizontalAdvance(nome)
        p.drawPixmap(QPointF(60 - MARGINE, 26 - MARGINE), self._testo(("sistema", riga, tuple(stati), self.mark), 460 + 2 * MARGINE, disegna, alto=70 + 2 * MARGINE))

    def _avvio(self, p):
        """All'accensione: anelli che si disegnano, i controlli che scorrono, poi tutto appare."""
        k = self.t - self.avvio
        if k > 3.6:
            return
        a = 1.0 if k < 2.8 else 1 - (k - 2.8) / 0.8
        p.fillRect(QRectF(0, 0, W, H), QColor(2, 6, 12, int(255 * a)))
        c = QPointF(W / 2, H * .42)
        p.setBrush(Qt.BrushStyle.NoBrush)
        for i, R in enumerate((95, 140, 190)):
            giro = min(1.0, max(0.0, (k - .15 * i) / 1.1))
            p.setPen(QPen(alfa(LUCE, 210 * a), 1.6 if i != 1 else 1.0))
            q = QRectF(c.x() - R, c.y() - R, 2 * R, 2 * R)
            p.drawArc(q, int((90 + k * 40 * (-1) ** i) * 16), int(-360 * esce(giro) * 16))
        ang = np.radians(np.arange(60) * 6 + k * 30)
        p.setPen(QPen(alfa(BLU, 200 * a * min(1, k / .8)), 1))
        p.drawLines([QLineF(c.x() + math.cos(x) * 205, c.y() + math.sin(x) * 205, c.x() + math.cos(x) * (212 if j % 5 else 222),
                            c.y() + math.sin(x) * (212 if j % 5 else 222)) for j, x in enumerate(ang.tolist())])
        scritta(p, QRectF(0, c.y() - 22, W, 44), self.sigla, orbitron(30, spazio=10), alfa(BIANCO, 255 * a * min(1, k / .6)),
                Qt.AlignmentFlag.AlignCenter)
        f = self.dati.finestre
        cervello = next((s.get("ok") for s in f.get("servizi") or [] if s.get("nome") == "Cervello"), None)
        controlli = [("AVVIO DEI SISTEMI", "OK"), ("COLLEGAMENTO AL SERVER", "OK" if self.dati.ok else "IN ATTESA"),
                     ("CERVELLO", "OK" if cervello else "IN ATTESA"),
                     ("CASA", "COLLEGATA" if (f.get("casa") or {}).get("stanze") else "FACOLTATIVA"),
                     (f"INTERFACCIA MARK {'III' if self.mark == 3 else 'II'}", "OK")]
        y = c.y() + 240
        for n, (testo, esito) in enumerate(controlli):
            t0 = .35 + n * .32
            if k < t0:
                break
            mostrati = int((k - t0) * 70)
            riga = (testo + " " + "." * (40 - len(testo)))[:mostrati]
            scritta(p, QRectF(W / 2 - 300, y, 600, 22), riga, mono(15), alfa(TESTO, 255 * a))
            if mostrati > 41:
                scritta(p, QRectF(W / 2 - 300, y, 600, 22), esito, mono(15, 700),
                        alfa(QColor(125, 255, 207) if esito in ("OK",) or esito == "COLLEGATA" else ORO, 255 * a), Qt.AlignmentFlag.AlignRight)
            y += 28
        if k > 2.1:
            scritta(p, QRectF(0, y + 14, W, 34), "ONLINE", orbitron(20, spazio=12), alfa(AZZURRO, 255 * a * min(1, (k - 2.1) / .3)),
                    Qt.AlignmentFlag.AlignHCenter)

    # ================================================================= solo il globo
    def _k_nucleo(self):
        """0 = tutto normale, 1 = modalità nucleo piena (con mezzo secondo di passaggio)."""
        k = min(1.0, (self.t - self.t_nucleo) / 0.5)
        return esce(k) if self.nucleo else 1 - esce(k)

    def _rect_linguette(self):
        out = []
        for fid, f in self.finestre.items():
            if not f.presente:
                continue
            cy, f_a = f.casa.center().y(), min(52, f.casa.height() / 2 + 8)
            r = QRectF(0, cy - f_a, 30, 2 * f_a) if f.colonna == "sx" else QRectF(W - 30, cy - f_a, 30, 2 * f_a)
            out.append((fid, r, "CHAT" if fid == "conversazione" else f.titolo, f.colonna))
        out.append(("casa3d", QRectF(W / 2 - 90, H - 54, 180, 30), "CASA 3D", "giu"))
        return out

    def _linguette(self, p, k, accento):
        for chiave, r, nome, lato in self._rect_linguette():
            spost = (1 - k) * 34
            r = r.translated(-spost if lato == "sx" else spost if lato == "dx" else 0, spost if lato == "giu" else 0)
            p.setOpacity(k)
            p.setPen(QPen(alfa(LUCE, 150), 1.2))
            p.setBrush(QColor(8, 26, 46, 230))
            p.drawRoundedRect(r.adjusted(-12 if lato == "sx" else 0, 0, 12 if lato == "dx" else 0, 12 if lato == "giu" else 0), 10, 10)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(accento)
            if lato == "giu":
                p.drawRect(QRectF(r.center().x() - 24, r.top() + 3, 48, 2.5))
            else:
                p.drawRect(QRectF(r.right() - 5 if lato == "sx" else r.left() + 2.5, r.center().y() - 20, 2.5, 40))
            pm = self._testo(("ling", nome), 130, lambda pp, nome=nome: scritta(
                pp, QRectF(0, 6, 130, 18), nome, orbitron(11, spazio=2), TESTO, Qt.AlignmentFlag.AlignHCenter), alto=30)
            p.save()
            p.translate(r.center())
            if lato != "giu":
                p.rotate(-90 if lato == "sx" else 90)
            p.drawPixmap(QPointF(-pm.width() / 2, -pm.height() / 2 + 1), pm)
            p.restore()
        p.setOpacity(1)

    def _fuori(self, f):
        w, h = f.casa.width(), f.casa.height()
        return QRectF(-w - 60, f.casa.top(), w, h) if f.colonna == "sx" else QRectF(W + 60, f.casa.top(), w, h)

    def entra_nucleo(self):
        if self.nucleo:
            return
        self.nucleo = self.t_nucleo = self.t
        self.conferma = None
        self.dita.clear()
        self.presa5 = self.presa8 = None                 # le dita del gesto, alzandosi, non comandano niente
        self.casa3d.dita, self.casa3d.gesto = {}, None
        for f in self.finestre.values():
            f.aperta, f.svela, f.vel = False, None, QPointF(0, 0)
            f.anim = (QRectF(f.rect), self._fuori(f), self.t, 0.5)
        self.dati.post("/comando", {"azione": "attesa"})        # Jarvis torna ad aspettare la parola di risveglio

    def esci_nucleo(self, apri=None):
        if not self.nucleo:
            return
        self.nucleo, self.t_nucleo = None, self.t
        for f in self.finestre.values():
            f.anim = (QRectF(f.rect), QRectF(f.casa), self.t, 0.55)
        if apri in self.finestre:                                # dalla linguetta: torna e si apre
            f = self.finestre[apri]
            f.rect = self._fuori(f)
            self.apri(f, f.rect.center())

    # ================================================================= tutto nel globo (cinque dita)
    def _richiamo_opacita(self, f):
        if not self.richiamo:
            return 1.0
        k = (self.t - self.richiamo) / 1.0
        if k >= 1:
            self.richiamo = None
            return 1.0
        return 1 - k * 2 if k < 0.5 else (k - 0.5) * 2

    def _richiamo_rect(self, f):
        if not self.richiamo:
            return f.rect
        k = (self.t - self.richiamo) / 1.0
        if k < 0.5:
            piccolo = QRectF(0, 0, f.casa.width() * .15, f.casa.height() * .15)
            piccolo.moveCenter(self.globo_c)
            return mezzo(f.rect, piccolo, esce(k * 2))
        return f.casa

    def richiama(self):
        self.richiamo = self.t
        self.casa3d.dita, self.casa3d.gesto = {}, None
        for f in self.finestre.values():
            f.aperta, f.svela, f.anim, f.vel = False, None, None, QPointF(0, 0)
        def rimetti():
            for f in self.finestre.values():
                f.rect = QRectF(f.casa)
        QTimer.singleShot(520, rimetti)

    # ================================================================= aprire, chiudere, comandare
    def apri(self, f, pos, dove=None):
        """Apre la finestra senza chiudere le altre: al centro (un po' spostata se ce ne sono già) o dove è stata lasciata."""
        fx = (pos.x() - f.rect.left()) / max(1, f.rect.width())
        fy = (pos.y() - f.rect.top()) / max(1, f.rect.height())
        aw, ah = f.dim_aperta
        if dove is None:
            n = sum(1 for g in self.finestre.values() if g.aperta and g is not f) % 5
            dove = QPointF(W / 2 + 46 * n, H / 2 + 34 + 38 * n)
        meta = QRectF(0, 0, aw, ah)
        meta.moveCenter(dove)
        meta.moveLeft(max(10, min(W - 46 - aw, meta.left())))          # a destra restano le tre frecce
        meta.moveTop(max(10, min(H - 10 - ah, meta.top())))
        f.aperta = True
        f.ver_aperta = None
        f.vel = QPointF(0, 0)
        f.anim = (QRectF(f.rect), meta, self.t, 0.45)
        f.svela = (self.t, True, max(0, min(1, fx)), max(0, min(1, fy)))
        self.ordine.remove(f.id)
        self.ordine.append(f.id)

    def chiudi(self, f, pos):
        if not f.aperta or (f.svela and not f.svela[1]):
            return
        if pos is None:
            fx = fy = 0.5
        else:
            fx = (pos.x() - f.rect.left()) / max(1, f.rect.width())
            fy = (pos.y() - f.rect.top()) / max(1, f.rect.height())
        f.anim = None
        f.svela = (self.t, False, max(0, min(1, fx)), max(0, min(1, fy)))

    def dice(self, frase):
        """Una frase scritta (o un tasto che vale una frase): va al cervello come se l'avessi detta, e la risposta si sente."""
        self.in_attesa = True

        def risposto(r):
            self.in_attesa = False
            testo = r.get("reply") or "Il server non ha risposto."
            self.sotto = (testo, time.time())
            if r.get("reply"):
                self.dati.post("/comando", {"azione": "leggi", "testo": testo})
        self.dati.post("/chat", {"message": frase}, poi=risposto)

    def azione(self, f, zona, pos):
        if zona[0] == "chiudi":
            self.chiudi(f, pos)
        elif zona[0] == "temperatura":
            _, nome, delta = zona
            casa = self.dati.finestre.get("casa") or {}
            s = (casa.get("stanze") or {}).get(nome) or {}
            base = self.attese.get(nome, s.get("obiettivo") or 20)
            self.attese[nome] = max(casa.get("minima", 15), min(casa.get("massima", 25), round((base + delta) * 2) / 2))
            self.t_attese = self.t
        elif zona[0] == "modalita":
            m = dict(self.dati.finestre.get("modalita") or {})
            m.update(next(({"modo": x["id"], "nome": x["nome"], "colore": x["colore"]} for x in m.get("tutti") or [] if x["id"] == zona[1]), {}))
            self.dati.finestre = dict(self.dati.finestre, modalita=m)
            self.dati.versione += 1
            self.dati.post("/comando", {"azione": "modalita", "valore": zona[1]})
        elif zona[0] == "frase":
            self.dice(zona[1])

    def _rect_frecce(self, f):
        r = f.rect
        return [QRectF(r.right() + 10, y, 22, 22) for y in (r.top() + 34, r.bottom() - 60, r.bottom() - 30)]

    def freccia(self, fid, i):
        """LEGGI: Jarvis dice a voce la pagina che si vede (toccata mentre parla, lo fa tacere); SU e GIÙ: le pagine."""
        f = self.finestre[fid]
        f.t_freccia = (i, self.t)
        if i == 0:
            if self.dati.interazione == "parla":
                self.dati.post("/comando", {"azione": "zitto"})
                return
            testo = voce_finestra(fid, dict(self._dati_disegno(), pagina=f.pagina))
            if testo:
                self.dati.post("/comando", {"azione": "leggi", "testo": testo})
                self.avviso = ("Leggo " + f.titolo.lower() + "…", self.t, "VOCE")
        elif i == 1 and f.pagina > 0:
            f.pagina -= 1
        elif i == 2 and f.pagina < f.pagine - 1:
            f.pagina += 1

    def pulsante(self, pid):
        if pid == "modalita":
            f = self.finestre["modalita"]
            if f.aperta:
                self.chiudi(f, None)
            else:
                self.apri(f, f.rect.center())
        elif pid in ("ascolta", "attesa"):
            if pid == "ascolta":
                self.avviso = ("Parli pure, se il microfono è collegato. Oppure scriva e prema Invio.", self.t, self.nome.upper())
            self.dati.post("/comando", {"azione": pid})
        elif pid == "upgrade" and not self.upgrade:
            if self.mark == 2:
                self.upgrade = self.t
                self.cambia_tema(1.0, durata=2.0, ritardo=0.8)
                suono.suona()
            else:
                self.mark = 2
                self.cambia_tema(0.0, durata=1.2)
                suono.giu()
                self._salva_mark(2)

    def solo_globo(self):
        if self.nucleo:
            self.esci_nucleo()
        else:
            self.entra_nucleo()

    # ================================================================= tocco
    def _scena(self, pos):
        s = getattr(self, "scala", 1.0)
        sp = getattr(self, "spost", QPointF(0, 0))
        return QPointF((pos.x() - sp.x()) / s, (pos.y() - sp.y()) / s)

    def event(self, e):
        tipo = e.type()
        if tipo in (QEvent.Type.TouchBegin, QEvent.Type.TouchUpdate, QEvent.Type.TouchEnd, QEvent.Type.TouchCancel):
            for pt in e.points():
                nome = pt.state().name if hasattr(pt.state(), "name") else str(pt.state())
                self._punto(pt.id(), self._scena(pt.position()), nome)
            if tipo in (QEvent.Type.TouchEnd, QEvent.Type.TouchCancel):
                for i in list(self.dita):
                    self._punto(i, self.dita[i]["pos"], "Released")
            e.accept()
            return True
        return super().event(e)

    def _zona_aperta(self, f, pos):
        """La zona toccata dentro una finestra aperta (come al rilascio), o None."""
        if not (f.aperta and f.pm_aperta):
            return None
        sx = f.dim_aperta[0] / max(1, f.rect.width())
        sy = f.dim_aperta[1] / max(1, f.rect.height())
        locale = QPointF((pos.x() - f.rect.left()) * sx, (pos.y() - f.rect.top()) * sy)
        return next((cosa for zona, cosa in f.zone if zona.contains(locale)), None)

    def _colpita(self, pos):
        if self.conferma:                                             # la conferma blocca tutto il resto
            _, no, si = self._rect_conferma()
            return "conferma", ("si" if si.adjusted(-8, -8, 8, 8).contains(pos) else "no" if no.adjusted(-8, -8, 8, 8).contains(pos) else "fuori")
        if self.nucleo:                                               # modalità nucleo: linguette, globo o vuoto
            for chiave, r, _, _ in self._rect_linguette():
                if r.adjusted(-8, -8, 14, 8).contains(pos):
                    return "linguetta", chiave
            g = self.globo_c
            if math.hypot(pos.x() - g.x(), pos.y() - g.y()) < self.globo_r * 1.3:
                return "globo", None
            return "nucleo_vuoto", None
        for pid, _, r in self.pulsanti:
            if r.adjusted(-8, -8, 8, 8).contains(pos):
                return "pulsante", pid
        for fid in reversed(self.ordine):
            f = self.finestre[fid]
            if f.aperta and not (f.svela and not f.svela[1]):
                for i, q in enumerate(self._rect_frecce(f)):
                    if q.adjusted(-12, -6, 14, 6).contains(pos):
                        return "freccia", (fid, i)
        for fid in reversed(self.ordine):
            f = self.finestre[fid]
            if f.aperta and f.rect.contains(pos):
                return "finestra", fid
        for fid in reversed(self.ordine):
            f = self.finestre[fid]
            if f.presente and not f.aperta and f.rect.adjusted(-16, -14, 16, 14).contains(pos):
                return "finestra", fid
        g, r = self.globo_c, max(60.0, self.globo_r * 1.3)
        if math.hypot(pos.x() - g.x(), pos.y() - g.y()) < r:
            return "globo", None
        for i, (zona, _) in enumerate(self.colonne_zone):
            if zona.contains(pos):
                return "colonna", i
        if self.casa3d.piccola() and self.casa3d.area().contains(pos):
            return "casa_piccola", None
        if self.casa3d.toccabile() and not self.casa3d.piccola() and self.casa3d.area().contains(pos):
            return "casa3d", None
        return "fondo", None

    def _media_dita(self):
        pts = [d["pos"] for d in self.dita.values()]
        c = sum(pts, QPointF(0, 0)) / len(pts)
        return sum(math.hypot(q.x() - c.x(), q.y() - c.y()) for q in pts) / len(pts)

    def _punto(self, i, pos, stato):
        adesso = self.t
        if "Pressed" in stato:
            tipo, bersaglio = self._colpita(pos)
            self.dita[i] = {"pos": pos, "inizio": pos, "t0": adesso, "tipo": tipo, "bersaglio": bersaglio, "mosso": False}
            self.onde.append((pos, adesso))
            if tipo == "casa3d":
                self.casa3d.premi(i, pos, adesso)
            if tipo == "globo":
                self.t_globo = adesso
            if tipo == "finestra":
                f = self.finestre[bersaglio]
                if f.aperta and f.pagine > 1 and f.pm_aperta:
                    k = f.rect.height() / max(1, f.dim_aperta[1])
                    if (pos.y() - f.rect.top()) / max(k, 0.01) > 80:
                        self.dita[i]["sfoglia"] = True
                f.vel = QPointF(0, 0)
                if f.anim and not f.aperta:
                    f.anim = None
                f.storia = [(adesso, f.rect.center())]
                self.ordine.remove(bersaglio)
                self.ordine.append(bersaglio)
            if len(self.dita) >= 5 and not self.presa5:
                self.presa5 = [self._media_dita(), False]
            if len(self.dita) >= 8 and not self.presa8:
                self.presa8 = [self._media_dita(), adesso, False]
            return
        d = self.dita.get(i)
        if not d:
            return
        if "Released" in stato:
            self.dita.pop(i)
            breve = adesso - d["t0"] < 0.45 and not d["mosso"]
            if d["tipo"] == "casa3d":
                self.casa3d.lascia(i, pos, adesso, annulla=bool(self.presa5))
            elif d["tipo"] == "globo":
                self.globo_preso = None
                dy = pos.y() - d["inizio"].y()
                self.t_globo = adesso
                if breve:
                    self.pulsante("ascolta")
                elif self.nucleo:
                    pass
                elif self.al_centro == "casa" and dy > 120:
                    self.al_centro = "globo"
                elif self.al_centro == "globo" and dy < -120:
                    self.al_centro = "casa"
            elif d["tipo"] == "casa_piccola" and breve:
                self.al_centro = "casa"
            elif d["tipo"] == "linguetta" and breve and not self.presa5:
                self.esci_nucleo(apri=d["bersaglio"])
            elif d["tipo"] == "nucleo_vuoto" and breve and not self.presa5:
                self.esci_nucleo()
            elif d["tipo"] == "conferma":
                if breve or d["bersaglio"] != "fuori":
                    if d["bersaglio"] == "si" and self.conferma:
                        self._imposta_casa(self.conferma["piano"])
                    self.conferma = None
            elif d["tipo"] == "colonna" and breve and d["bersaglio"] < len(self.colonne_zone):
                self.avviso = (self.colonne_zone[d["bersaglio"]][1], self.t, "DETTAGLIO")
            elif d["tipo"] == "pulsante":
                if not d.get("fatto") and math.dist((pos.x(), pos.y()), (d["inizio"].x(), d["inizio"].y())) < 40 and adesso - d["t0"] < 1.5:
                    self.pulsante(d["bersaglio"])
            elif d["tipo"] == "freccia":
                if math.dist((pos.x(), pos.y()), (d["inizio"].x(), d["inizio"].y())) < 40 and adesso - d["t0"] < 1.5:
                    self.freccia(*d["bersaglio"])
            elif d["tipo"] == "finestra" and d.get("sfoglia") and d["mosso"] and not self.presa5:
                f = self.finestre[d["bersaglio"]]
                dy, dx = pos.y() - d["inizio"].y(), pos.x() - d["inizio"].x()
                if abs(dy) > 50 and abs(dy) > abs(dx):
                    self.freccia(f.id, 2 if dy < 0 else 1)
            elif d["tipo"] == "finestra":
                f = self.finestre[d["bersaglio"]]
                if breve and not self.presa5:
                    if not f.aperta:
                        self.apri(f, pos)
                    elif f.pm_aperta:
                        cosa = self._zona_aperta(f, pos)
                        if cosa:
                            self.azione(f, cosa, pos)
                elif d["mosso"] and not any(x["bersaglio"] == f.id for x in self.dita.values()):
                    recenti = [s for s in f.storia if adesso - s[0] < 0.1] or f.storia[-2:]
                    vel = QPointF(0, 0)
                    if len(recenti) >= 2 or (recenti and adesso - recenti[0][0] > 0):
                        t0, c0 = recenti[0]
                        vel = (f.rect.center() - c0) / max(adesso - t0, 0.016)
                    veloce = math.hypot(vel.x(), vel.y()) > 1300
                    if f.aperta:
                        if veloce:                                       # lanciata: si richiude e torna al suo posto
                            self.chiudi(f, None)
                        else:
                            f.vel = vel * 0.6
                            nuova = (int(f.rect.width()), int(f.rect.height()))   # ridimensionata: ridisegno alla misura nuova
                            if abs(nuova[0] - f.dim_aperta[0]) > 4:
                                f.dim_aperta = nuova
                    elif not veloce and math.dist((f.rect.center().x(), f.rect.center().y()),
                                                  (f.casa.center().x(), f.casa.center().y())) > 180:
                        self.apri(f, pos, dove=f.rect.center())          # portata lontano dal suo posto: si apre lì
                    else:
                        f.vel = QPointF(0, 0)                            # torna al suo posto
                        f.anim = (QRectF(f.rect), QRectF(f.casa), adesso, 0.45)
            if not self.dita:
                self.presa5 = self.presa8 = None
            return
        # dito che si muove
        vecchio = d["pos"]
        d["pos"] = pos
        if math.dist((pos.x(), pos.y()), (d["inizio"].x(), d["inizio"].y())) > 16:
            d["mosso"] = True
        if self.presa8 and not self.presa8[2] and len(self.dita) >= 8 and adesso - self.presa8[1] < 1.2:
            if self._media_dita() > self.presa8[0] * 1.35:          # 8-10 dita spalancate di scatto: modalità nucleo
                self.presa8[2] = True
                if self.presa5:
                    self.presa5[1] = True
                self.entra_nucleo()
                return
        if self.presa5 and not self.presa5[1] and len(self.dita) >= 5:
            if self._media_dita() < self.presa5[0] * 0.62 and not self.nucleo:
                self.presa5[1] = True
                self.richiama()
            return
        if d["tipo"] == "casa3d":
            self.casa3d.muovi(i, pos, adesso)
            return
        if d["tipo"] == "globo" and d["mosso"] and not self.nucleo:
            self.globo_preso = QPointF(pos)
            return
        if d["tipo"] != "finestra" or not d["mosso"] or d.get("sfoglia"):
            return
        f = self.finestre[d["bersaglio"]]
        if f.svela and not f.svela[1]:
            return
        f.anim = None
        sulla = [x for x in self.dita.values() if x["bersaglio"] == f.id and x["tipo"] == "finestra"]
        if len(sulla) == 1:
            f.rect.translate(pos - vecchio)
        elif len(sulla) >= 2 and f.aperta:
            a, b = sulla[0], sulla[1]
            pa_v = vecchio if a is d else a["pos"]
            pb_v = vecchio if b is d else b["pos"]
            dv = math.dist((pa_v.x(), pa_v.y()), (pb_v.x(), pb_v.y())) or 1
            dn = math.dist((a["pos"].x(), a["pos"].y()), (b["pos"].x(), b["pos"].y()))
            k = dn / dv
            c = f.rect.center() + ((a["pos"] + b["pos"]) / 2 - (pa_v + pb_v) / 2)
            w = min(max(f.rect.width() * k, 560), W * .96)
            h = w * f.rect.height() / f.rect.width()
            f.rect = QRectF(0, 0, w, h)
            f.rect.moveCenter(c)
        f.storia = (f.storia + [(adesso, f.rect.center())])[-12:]

    # ================================================================= mouse e tastiera
    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._punto(-1, self._scena(e.position()), "Pressed")

    def mouseMoveEvent(self, e):
        self._punto(-1, self._scena(e.position()), "Updated")

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._punto(-1, self._scena(e.position()), "Released")

    def wheelEvent(self, e):
        pos, giro = self._scena(e.position()), e.angleDelta().y()
        tipo, chi = self._colpita(pos)
        if tipo == "finestra" and self.finestre[chi].aperta:
            f = self.finestre[chi]
            if e.modifiers() & Qt.KeyboardModifier.ControlModifier:     # Ctrl + rotella: più grande o più piccola
                w = min(max(f.rect.width() * math.exp(giro * .001), 560), W * .96)
                c, h = f.rect.center(), w * f.rect.height() / f.rect.width()
                f.anim, f.rect = None, QRectF(c.x() - w / 2, c.y() - h / 2, w, h)
            elif giro and self.t - f.t_freccia[1] > .25:
                self.freccia(chi, 1 if giro > 0 else 2)
        elif self.casa3d.toccabile() and self.casa3d.area().contains(pos):
            self.casa3d.rotella(pos, giro)
            self.casa3d.ultimo_tocco = self.t

    def schermo_intero(self, si=None):
        if self.isFullScreen() if si is None else not si:
            self.showMaximized()
        else:
            self.showFullScreen()

    def keyPressEvent(self, e):
        tasto = e.key()
        if tasto == Qt.Key.Key_F11:
            self.schermo_intero()
        elif tasto == Qt.Key.Key_F2:
            self.solo_globo()
        elif tasto == Qt.Key.Key_Escape:
            if self.scrivo:
                self.scrivo = ""
            elif self.conferma:
                self.conferma = None
            elif self.isFullScreen():
                self.schermo_intero(False)
        elif tasto in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if self.scrivo.strip() and not self.in_attesa:
                self.dice(self.scrivo.strip())
                self.scrivo = ""
        elif tasto == Qt.Key.Key_Backspace:
            self.scrivo = self.scrivo[:-1]
        elif e.text() and e.text().isprintable() and not e.modifiers() & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.MetaModifier):
            self.scrivo = (self.scrivo + e.text())[:400].lstrip()


def main():
    faulthandler.enable()                                # se si chiude male, nel registro c'è dove
    app = QApplication(sys.argv)
    app.setApplicationName("Jarvis MARK III")
    icona = CARTELLA / "web" / "icona.png"
    if icona.exists():
        app.setWindowIcon(QIcon(str(icona)))
    carica_caratteri()
    server = sys.argv[sys.argv.index("--server") + 1] if "--server" in sys.argv else f"http://127.0.0.1:{porta()}"
    finestra = Interfaccia(Dati(server))
    if "--finestra" in sys.argv:
        finestra.resize(1440, 810)
        finestra.show()
    else:
        finestra.showMaximized()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
