"""Lo stop a voce mentre Jarvis parla: frasi e falsi allarmi, senza microfono.   python prove/prova_stop.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import ascolta_sveglia as a

N, DETTO = "jarvis", "A Treviso ora sono otto gradi, oggi si prevede pioggia."
SI = [("basta così", "chiudi"), (N + " basta", "stop"), (N + " fermati", "stop"), ("fermati " + N, "stop"), (N + " smettila", "stop"),
      ("[unk] " + N + " basta", "stop"), (N + " basta così", "chiudi")]
NO = [("basta", DETTO), (N + " stai zitto", DETTO), ("basta così " + N, DETTO), ("[unk] stop", DETTO), (N, DETTO), (N + " [unk] basta", DETTO), (N + " basta", "Basta un tocco sul pulsante."),
      ("basta così", "Se vuoi, basta così."), (N + " fermati", "Io sono %s, il tuo maggiordomo." % "Jarvis")]
for frase, atteso in SI:
    assert a.stop_a_voce(frase, DETTO) == atteso, ("doveva fermarsi", frase)
for frase, detto in NO:
    assert a.stop_a_voce(frase, detto) == "", ("non doveva fermarsi", frase, detto)
for frase in ("basta", "fermati", "basta " + N, "stop stop"):
    assert a.stop_secco(frase, DETTO), frase
for frase in ("basta un maglione", "", N, "otto gradi", "ferma la macchina"):
    assert not a.stop_secco(frase, DETTO), frase
assert not a.stop_secco("basta", "Basta un tocco.")
for frase in (N + " basta grazie", "basta", "ok basta grazie", N + " fermati"):
    assert a.solo_stop(frase), frase
for frase in ("basta un caffè al giorno", "grazie", "ferma la musica", "stop alle notifiche di oggi", ""):
    assert not a.solo_stop(frase), frase
print(len(SI) + len(NO) + 19, "prove riuscite: stop a voce")
