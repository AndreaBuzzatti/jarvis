"""Chi può dare ordini a Jarvis. server.py applica queste regole a OGNI richiesta, prima di tutto il resto.

1) SITI ESTRANEI: una pagina web aperta su un tuo dispositivo non può mandare ordini a Jarvis di nascosto. I browser dicono
   da che sito parte una richiesta (Origin, Sec-Fetch-Site): se non è la pagina di Jarvis, si rifiuta. Anche il nome con cui
   lo si chiama (Host) dev'essere uno dei suoi.
2) DA INTERNET: con «tailscale funnel», che lo aprirebbe a tutti, Jarvis non risponde. «tailscale serve» va bene.
3) LA CASA si comanda solo da questo computer e dalla tua rete Tailscale. Gli altri dispositivi del Wi-Fi (con
   JARVIS_HOST=0.0.0.0) possono parlare con Jarvis e guardare, non toccare luci e temperature.
Prove: python prove/prova_mark3.py
"""
import ipaddress
import re
import socket
import urllib.parse

_QUI = socket.gethostname().lower().removesuffix(".local").removesuffix(".lan")
NOMI = {"localhost", _QUI, _QUI + ".local", _QUI + ".lan"}


def _nome(host):
    """Il nome senza porta: "192.168.1.20:8765" -> "192.168.1.20"."""
    try:
        return (urllib.parse.urlsplit("//" + host.strip()).hostname or "").lower()
    except ValueError:
        return ""


def host_buono(host):
    if not host:                                    # i browser lo mandano sempre: chi non ce l'ha non è un sito
        return True
    nome = _nome(host)
    try:
        ipaddress.ip_address(nome)
        return True
    except ValueError:
        return nome in NOMI or bool(re.fullmatch(r"[a-z0-9-]+\.[a-z0-9-]+\.ts\.net", nome))


def da_sito_estraneo(metodo, intestazioni):
    """True = la richiesta parte da un sito che non è Jarvis (o l'ha chiamato con un nome non suo)."""
    host = intestazioni.get("Host", "")
    if not host_buono(host):
        return True
    origine = intestazioni.get("Origin")
    if origine is not None:                         # "null" compreso: pagine locali o riquadri isolati
        try:
            if urllib.parse.urlsplit(origine).netloc.lower() != host.strip().lower():
                return True
        except ValueError:
            return True
    if intestazioni.get("Sec-Fetch-Site", "") in ("cross-site", "same-site"):   # aprirlo da un link resta possibile
        return not (metodo == "GET" and intestazioni.get("Sec-Fetch-Mode") == "navigate"
                    and intestazioni.get("Sec-Fetch-Dest", "document") == "document")
    return False


def da_internet(intestazioni):
    return bool(intestazioni.get("Tailscale-Funnel-Request"))


def di_qui(ip):
    """Questo computer (anche «tailscale serve», che arriva da qui) oppure un indirizzo Tailscale."""
    ip = ip.removeprefix("::ffff:")
    try:
        return ip in ("127.0.0.1", "::1") or ipaddress.ip_address(ip) in ipaddress.ip_network("100.64.0.0/10")
    except (ValueError, TypeError):
        return False
