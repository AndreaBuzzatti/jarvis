"""Esempio di ESTENSIONE (per chi programma). È spenta perché il nome comincia con "_":
rinominala in moneta.py e riavvia Jarvis. Ogni file .py qui dentro con una funzione gestisci(frase)
viene caricato da solo: se la funzione restituisce un testo, Jarvis dice quello; se restituisce None, ci pensa il
cervello come sempre. Niente da cambiare in server.py.
"""
import random


def gestisci(frase):
    if "lancia una moneta" in frase.lower() or "testa o croce" in frase.lower():
        return random.choice(["È uscito testa.", "È uscita croce."])
    return None
