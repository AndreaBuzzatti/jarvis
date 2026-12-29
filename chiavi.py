"""Controlla le chiavi del cervello (Groq e Gemini) con una richiesta di prova, senza spendere niente.

Serve perché con una chiave sbagliata Jarvis rispondeva solo "non riesco a raggiungere il mio cervello", senza dire
che il problema era la chiave. Lo usano avvia.py (messaggio all'accensione) e server.py (risposta chiara).

    from chiavi import controlla
    controlla(env)  ->  {"groq": "ok" | "assente" | "sbagliata" | "non raggiungibile", "gemini": ...}
"""
import urllib.error
import urllib.request

PROVE = {
    "groq": ("GROQ_API_KEY", "https://api.groq.com/openai/v1/models", lambda k: {"Authorization": "Bearer " + k}),
    "gemini": ("GEMINI_API_KEY", "https://generativelanguage.googleapis.com/v1beta/models", lambda k: {"x-goog-api-key": k}),
}
DOVE = {"groq": "https://console.groq.com/keys", "gemini": "https://aistudio.google.com/apikey"}


INVISIBILI = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff\u00a0"))


def pulisci(chiave):
    """29/12 (issue #2): toglie spazi e caratteri invisibili che a volte si copiano insieme alla chiave."""
    return "".join((chiave or "").translate(INVISIBILI).split())


def nota(esito):
    """29/12 (issue #2): cosa scrivere accanto a «Cervello»: prima diceva "chiave sbagliata" anche senza internet o
    con la chiave mancante, e chi la rifaceva non risolveva mai."""
    stati = set((esito or {}).values())
    if not stati or "ok" in stati:
        return ""
    if "non raggiungibile" in stati:
        return "non raggiungibile (internet?)"
    return "chiave sbagliata" if "sbagliata" in stati else "manca la chiave"


def controlla(env, attesa=8):
    esito = {}
    for nome, (variabile, url, intestazioni) in PROVE.items():
        chiave = pulisci(env.get(variabile))
        if not chiave:
            esito[nome] = "assente"
            continue
        try:
            richiesta = urllib.request.Request(url, headers=dict(intestazioni(chiave), **{"User-Agent": "jarvis-base"}))
            urllib.request.urlopen(richiesta, timeout=attesa).read(200)
            esito[nome] = "ok"
        except urllib.error.HTTPError as e:
            esito[nome] = "sbagliata" if e.code in (400, 401, 403) else "non raggiungibile"
        except Exception:
            esito[nome] = "non raggiungibile"
    return esito


def spiegazione(esito):
    """Righe da mostrare all'accensione: una per chiave, e un avviso se il cervello non ha nessuna chiave buona."""
    righe = []
    for nome, stato in esito.items():
        variabile = PROVE[nome][0]
        if stato == "ok":
            righe.append(f"Cervello {nome.capitalize()}: chiave OK.")
        elif stato == "sbagliata":
            righe.append(f"ATTENZIONE: la chiave {variabile} nel file .env è SBAGLIATA o scaduta. Rifalla su {DOVE[nome]} "
                         "e incollala di nuovo (tutta, senza spazi).")
        elif stato == "non raggiungibile":
            righe.append(f"Cervello {nome.capitalize()}: non riesco a provarlo adesso (internet?). Riprovo quando serve.")
    if not any(s == "ok" for s in esito.values()) and not any(s == "non raggiungibile" for s in esito.values()):
        righe.append("ATTENZIONE: il cervello di Jarvis non ha nessuna chiave funzionante: risponderà solo che non riesce "
                     "a pensare. Metti una chiave GROQ_API_KEY valida nel file .env (gratuita, vedi README).")
    return righe


def frase_errore(esito):
    """Cosa dice Jarvis quando non riesce a rispondere, secondo lo stato delle chiavi."""
    sbagliate = [PROVE[n][0] for n, s in esito.items() if s == "sbagliata"]
    if sbagliate and not any(s == "ok" for s in esito.values()):
        return ("Non riesco a pensare: la chiave " + " e ".join(sbagliate) + " nel file punto env è sbagliata o scaduta. "
                "La rifaccia e la incolli di nuovo, poi riavvii Jarvis.")
    return "In questo momento non riesco a raggiungere il mio cervello. Riprovi tra poco."
