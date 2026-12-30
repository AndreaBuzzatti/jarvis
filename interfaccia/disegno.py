"""Attrezzi di disegno comuni: colori, caratteri, scritte con bagliore, loghi dei social, lastra di vetro."""
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QColor, QFont, QFontDatabase, QImage, QLinearGradient, QPainter, QPainterPath, QPen,
                           QPixmap, QRadialGradient)

QUI = Path(__file__).resolve().parent

BLU = QColor(46, 168, 255)
AZZURRO = QColor(92, 192, 255)
LUCE = QColor(160, 215, 255)
TESTO = QColor(207, 232, 255)
BIANCO = QColor(255, 255, 255)
TENUE = QColor(127, 166, 200)
VERDE = QColor(125, 255, 207)
ROSSO = QColor(255, 59, 48)
RAME = QColor(255, 154, 94)
ACCIAIO = QColor(223, 230, 238)
ORO = QColor(255, 200, 90)

_FAMIGLIE = {}


def carica_caratteri():
    fid = QFontDatabase.addApplicationFont(str(QUI.parent / "web" / "font" / "Orbitron.ttf"))
    fam = QFontDatabase.applicationFontFamilies(fid)
    _FAMIGLIE["orbitron"] = fam[0] if fam else "Sans"
    disponibili = set(QFontDatabase.families())
    _FAMIGLIE["mono"] = next((f for f in ("DejaVu Sans Mono", "Menlo", "Consolas", "Liberation Mono", "Monospace") if f in disponibili), "Monospace")


def colora(hex_colore):
    """Il colore scelto con COLORE nel .env: cambia sul posto tutti gli azzurri della grafica (chi li usa ha lo stesso oggetto)."""
    base = QColor(hex_colore)
    if base.isValid():
        for c, luce in ((BLU, 0), (AZZURRO, .25), (LUCE, .6)):
            nuovo = mischia(base, BIANCO, luce)
            c.setRgb(nuovo.red(), nuovo.green(), nuovo.blue())


def orbitron(px, peso=QFont.Weight.Bold, spazio=0.0):
    f = QFont(_FAMIGLIE.get("orbitron", "Sans"))
    f.setPixelSize(int(px))
    f.setWeight(QFont.Weight(peso) if isinstance(peso, int) else peso)
    if spazio:
        f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, spazio)
    return f


def mono(px, peso=QFont.Weight.Normal):
    f = QFont(_FAMIGLIE.get("mono", "Monospace"))
    f.setPixelSize(int(px))
    f.setWeight(QFont.Weight(peso) if isinstance(peso, int) else peso)
    return f


def mischia(a, b, t):
    t = max(0.0, min(1.0, t))
    return QColor(int(a.red() + (b.red() - a.red()) * t), int(a.green() + (b.green() - a.green()) * t),
                  int(a.blue() + (b.blue() - a.blue()) * t), int(a.alpha() + (b.alpha() - a.alpha()) * t))


def alfa(c, a):
    c = QColor(c)
    c.setAlpha(max(0, min(255, int(a))))
    return c


def numero(n):
    try:
        return f"{int(n):,}".replace(",", ".")
    except (TypeError, ValueError):
        return "–"


def con_bagliore(w, h, disegna, colore=BLU, forza=1.0):
    """Disegna con `disegna(painter)` su un'immagine trasparente e ci aggiunge sotto il bagliore blu (ologramma)."""
    w, h = max(1, int(w)), max(1, int(h))
    base = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
    base.fill(0)
    p = QPainter(base)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    disegna(p)
    p.end()
    finale = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
    finale.fill(0)
    q = QPainter(finale)
    for passo, intensita in ((4, 1.0), (11, 0.8)):
        piccola = base.scaled(max(1, w // passo), max(1, h // passo), Qt.AspectRatioMode.IgnoreAspectRatio,
                              Qt.TransformationMode.SmoothTransformation)
        alone = piccola.scaled(w, h, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        r = QPainter(alone)
        r.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
        r.fillRect(alone.rect(), alfa(colore, 255 * min(1.0, intensita * forza)))
        r.end()
        q.drawImage(0, 0, alone)
        q.drawImage(0, 0, alone)
    q.drawImage(0, 0, base)
    q.end()
    return QPixmap.fromImage(finale)


def scritta(p, rect, testo, font, colore=TESTO, allinea=Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, a_capo=False):
    p.setFont(font)
    p.setPen(colore)
    flag = allinea | (Qt.TextFlag.TextWordWrap if a_capo else Qt.AlignmentFlag(0))
    p.drawText(QRectF(rect), int(flag), testo)


def taglia(p, testo, font, larghezza):
    from PySide6.QtGui import QFontMetrics
    return QFontMetrics(font).elidedText(testo, Qt.TextElideMode.ElideRight, int(larghezza))


def barra(p, rect, quota, colore=BLU):
    rect = QRectF(rect)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(alfa(colore, 45))
    p.drawRoundedRect(rect, rect.height() / 2, rect.height() / 2)
    piena = QRectF(rect.left(), rect.top(), rect.width() * max(0.0, min(1.0, quota or 0)), rect.height())
    p.setBrush(colore)
    p.drawRoundedRect(piena, rect.height() / 2, rect.height() / 2)


# ---------------------------------------------------------------- loghi (disegnati, linea blu)
def logo(p, tipo, rect, colore=AZZURRO, spessore=2.4):
    r = QRectF(rect)
    p.save()
    p.translate(r.left(), r.top())
    p.scale(r.width() / 48, r.height() / 48)
    p.setPen(QPen(colore, spessore, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(Qt.BrushStyle.NoBrush)
    if tipo == "youtube":
        p.drawRoundedRect(QRectF(4, 10, 40, 28), 9, 9)
        t = QPainterPath(QPointF(20, 17))
        t.lineTo(20, 31); t.lineTo(32, 24); t.closeSubpath()
        p.fillPath(t, colore)
    elif tipo == "instagram":
        p.drawRoundedRect(QRectF(6, 6, 36, 36), 11, 11)
        p.drawEllipse(QPointF(24, 24), 8.5, 8.5)
        p.setBrush(colore)
        p.drawEllipse(QPointF(34.5, 13.5), 1.8, 1.8)
    elif tipo == "tiktok":
        path = QPainterPath(QPointF(26, 7))
        path.lineTo(26, 30.5)
        path.arcTo(QRectF(13, 24, 13, 13), 0, -270)
        path.moveTo(26, 7)
        path.cubicTo(27, 12.5, 30.6, 16, 36, 16.5)
        p.drawPath(path)
    p.restore()


# ---------------------------------------------------------------- lastra di vetro
def sagoma(r, piccolo=6, grande=24):
    """Rettangolo con due angoli stretti e due larghi, come i vetri del pannello web."""
    r = QRectF(r)
    g = min(grande, r.width() / 2, r.height() / 2)
    s = min(piccolo, g)
    path = QPainterPath()
    path.moveTo(r.left() + s, r.top())
    path.lineTo(r.right() - g, r.top())
    path.arcTo(QRectF(r.right() - 2 * g, r.top(), 2 * g, 2 * g), 90, -90)
    path.lineTo(r.right(), r.bottom() - s)
    path.arcTo(QRectF(r.right() - 2 * s, r.bottom() - 2 * s, 2 * s, 2 * s), 0, -90)
    path.lineTo(r.left() + g, r.bottom())
    path.arcTo(QRectF(r.left(), r.bottom() - 2 * g, 2 * g, 2 * g), 270, -90)
    path.lineTo(r.left(), r.top() + s)
    path.arcTo(QRectF(r.left(), r.top(), 2 * s, 2 * s), 180, -90)
    path.closeSubpath()
    return path


def vetro(p, r, accento, bordo, opacita=1.0):
    r = QRectF(r)
    path = sagoma(r)
    p.setBrush(Qt.BrushStyle.NoBrush)
    for k in range(4, 0, -1):                                   # bagliore attorno
        p.setPen(QPen(alfa(BLU, 11 * (5 - k) * opacita), k * 6))
        p.drawPath(path)
    g = QLinearGradient(r.topLeft(), r.bottomRight())
    g.setColorAt(0, QColor(70, 120, 170, int(200 * opacita)))     # più coprente: con più finestre una sopra
    g.setColorAt(.35, QColor(22, 52, 86, int(215 * opacita)))     # l'altra le scritte non si mescolano
    g.setColorAt(1, QColor(6, 18, 32, int(238 * opacita)))
    p.fillPath(path, g)
    p.setPen(QPen(alfa(bordo, 150 * opacita), 1.5))
    p.drawPath(path)
    riflesso = QLinearGradient(r.left(), 0, r.right(), 0)
    riflesso.setColorAt(0, alfa(BIANCO, 0)); riflesso.setColorAt(.5, alfa(BIANCO, 120 * opacita)); riflesso.setColorAt(1, alfa(BIANCO, 0))
    p.setPen(QPen(riflesso, 1))
    p.drawLine(QPointF(r.left() + r.width() * .1, r.top() + 1), QPointF(r.right() - r.width() * .1, r.top() + 1))
    p.setPen(Qt.PenStyle.NoPen)
    for k, a in ((6, 40), (3, 90), (0, 255)):                    # barretta in alto con il suo bagliore
        p.setBrush(alfa(accento, a * opacita))
        p.drawRect(QRectF(r.left() + 26 - k, r.top() - k / 2, 72 + 2 * k, 3 + k))


def sprite_luce(raggio, colore, centro=255):
    """Un punto di luce sfumato, disegnato una volta e poi solo copiato (veloce)."""
    d = int(raggio * 2)
    img = QImage(d, d, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(0)
    p = QPainter(img)
    g = QRadialGradient(raggio, raggio, raggio)
    g.setColorAt(0, QColor(235, 248, 255, centro))
    g.setColorAt(.25, alfa(colore, 150))
    g.setColorAt(1, alfa(colore, 0))
    p.fillRect(img.rect(), g)
    p.end()
    return QPixmap.fromImage(img)
