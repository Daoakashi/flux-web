#!/usr/bin/env python3
"""Relais Flux : permet à FluxLite et Flux Remote de joindre un PC Flux depuis n'importe où, sans rien ouvrir sur la
box du client.

Principe
--------
* Le PC Flux se connecte de lui-même au relais (connexion sortante, toujours autorisée par les box, en 4G comme
  derrière un CGNAT) et prouve son identité avec la clé privée de son serveur : personne ne peut se faire passer
  pour lui.
* Hors WiFi, le téléphone (ou Flux Remote) se connecte au relais en donnant la clé du serveur. Le relais demande au
  PC Flux d'ouvrir une connexion de données, puis colle les deux bout à bout.
* La connexion chiffrée (TLS) se fait ensuite directement entre le téléphone et le PC Flux, au travers du relais, avec
  vérification de la clé : le relais ne voit que des octets chiffrés. Il ne connaît ni les comptes, ni les mots de
  passe, ni les images.

Protocole (lignes de texte terminées par « \\n », puis octets bruts)
-------------------------------------------------------------------
Hôte (PC Flux), connexion de contrôle :
    -> FLUXRELAIS/1 HOTE <clé publique SPKI en base64> <version de Flux> <nom encodé URL>
    <- DEFI <nombre aléatoire en base64>
    -> PREUVE <signature ECDSA-SHA256 de « FLUXRELAIS-HOTE-1: » + nombre aléatoire, en base64>
    <- OK <clé du serveur>                         (ou ERREUR <code> <message>)
    puis   <- OUVRIR <session> <ip du client>   /   <- PING   ->  PONG
Hôte, connexion de données (une par connexion de client) :
    -> FLUXRELAIS/1 DONNEES <session>
    <- OK, puis octets bruts
Client (FluxLite, Flux Remote) :
    -> FLUXRELAIS/1 CLIENT <clé du serveur>
    <- OK, puis octets bruts (la poignée de main TLS commence)   ou   <- ERREUR <code> <message>
Test :
    -> FLUXRELAIS/1 PING            <- PONG <version du relais>

Commandes
---------
    python3 flux_relais.py serveur [--dossier D] [--port P]   lance le relais
    python3 flux_relais.py statut [--dossier D]                PC Flux connectés, connexions en cours
    python3 flux_relais.py autoriser CLE [--dossier D]         n'accepter que certains PC Flux (liste blanche)
    python3 flux_relais.py retirer CLE [--dossier D]
    python3 flux_relais.py cles [--dossier D]
    python3 flux_relais.py tester HOTE[:PORT]                  vérifie qu'un relais répond
"""

import argparse
import asyncio
import base64
import collections
import hashlib
import json
import os
import secrets
import signal
import socket
import sys
import time
import urllib.parse
import urllib.request

VERSION = "1.0.0"
PROTOCOLE = "FLUXRELAIS/1"
PORT_DEFAUT = 443
ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
DOMAINE_PREUVE = b"FLUXRELAIS-HOTE-1:"

DELAI_ACCUEIL = 10          # secondes pour envoyer la première ligne
DELAI_OUVERTURE = 12        # secondes laissées au PC Flux pour ouvrir la connexion de données
INTERVALLE_PING = 25
SILENCE_MAX = 80            # sans réponse du PC Flux pendant ce temps : il est considéré comme parti
LIGNE_MAX = 4096
TAMPON = 65536

CONFIG_DEFAUT = {
    "port": PORT_DEFAUT,
    "cles_autorisees": [],          # vide = tout PC Flux peut s'inscrire ; sinon seulement ces clés
    "connexions_par_hote": 64,      # connexions simultanées maximum vers un même PC Flux
    "connexions_par_ip": 200,       # connexions simultanées maximum depuis une même adresse IP
    "connexions_max": 5000,
    "duckdns": {"domaine": "", "jeton": ""},
}


# --- outils ---------------------------------------------------------------------------------------------
def journal(*morceaux):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), *morceaux, flush=True)


def base32(octets):
    sortie, tampon, bits = [], 0, 0
    for o in octets:
        tampon = (tampon << 8) | o
        bits += 8
        while bits >= 5:
            bits -= 5
            sortie.append(ALPHABET[(tampon >> bits) & 31])
        tampon &= (1 << bits) - 1
    if bits:
        sortie.append(ALPHABET[(tampon << (5 - bits)) & 31])
    return "".join(sortie)


def cle_de_spki(spki):
    """Même calcul que Flux, FluxLite et Flux Remote : SHA-256 de la clé publique, 160 premiers bits, base32."""
    return base32(hashlib.sha256(spki).digest()[:20])


def normaliser_cle(texte):
    t = "".join(c for c in str(texte or "").upper() if c not in " -_.")
    return t.translate(str.maketrans({"O": "0", "I": "1", "L": "1", "U": "V"}))


def cle_valide(cle):
    return len(cle) == 32 and all(c in ALPHABET for c in cle)


def formater_cle(cle):
    return "-".join(cle[i:i + 4] for i in range(0, len(cle), 4))


def verifier_preuve(spki, nonce, signature):
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    cle = serialization.load_der_public_key(spki)
    if not isinstance(cle, ec.EllipticCurvePublicKey):
        return False
    try:
        cle.verify(signature, DOMAINE_PREUVE + nonce, ec.ECDSA(hashes.SHA256()))
        return True
    except InvalidSignature:
        return False


def octets_lisibles(n):
    for unite in ("o", "Ko", "Mo", "Go", "To"):
        if n < 1024 or unite == "To":
            return f"{n:.0f} {unite}" if unite == "o" else f"{n:.1f} {unite}".replace(".", ",")
        n /= 1024


def duree_lisible(s):
    s = int(s)
    if s < 120:
        return f"{s} s"
    if s < 7200:
        return f"{s // 60} min"
    if s < 172800:
        return f"{s // 3600} h {s % 3600 // 60:02d}"
    return f"{s // 86400} j {s % 86400 // 3600} h"


class Config:
    """relais.json dans le dossier de données. Relu automatiquement s'il change (pas besoin de redémarrer)."""

    def __init__(self, dossier):
        self.chemin = os.path.join(dossier, "relais.json")
        self.d = dict(CONFIG_DEFAUT)
        self._mtime = None
        self.relire(force=True)

    def relire(self, force=False):
        try:
            m = os.path.getmtime(self.chemin)
        except OSError:
            m = None
        if not force and m == self._mtime:
            return False
        self._mtime = m
        d = dict(CONFIG_DEFAUT)
        if m is not None:
            try:
                with open(self.chemin, encoding="utf-8") as f:
                    lu = json.load(f)
                if isinstance(lu, dict):
                    d.update(lu)
            except (OSError, ValueError) as e:
                journal("Configuration illisible, valeurs par défaut :", e)
        d["cles_autorisees"] = [normaliser_cle(c) for c in d.get("cles_autorisees") or [] if c]
        self.d = d
        return True

    def get(self, cle):
        return self.d.get(cle, CONFIG_DEFAUT.get(cle))

    def enregistrer(self):
        os.makedirs(os.path.dirname(self.chemin), exist_ok=True)
        try:
            avant = os.stat(self.chemin)
        except OSError:
            avant = None
        tmp = self.chemin + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.d, f, indent=2, ensure_ascii=False)
        os.chmod(tmp, 0o640)  # contient le jeton DuckDNS : lisible seulement par le relais
        if avant is not None and hasattr(os, "geteuid") and os.geteuid() == 0:
            os.chown(tmp, avant.st_uid, avant.st_gid)  # « sudo flux-relais autoriser » : le relais garde son fichier
        os.replace(tmp, self.chemin)


# --- relais ---------------------------------------------------------------------------------------------------
class Hote:
    def __init__(self, cle, nom, version, ip, writer):
        self.cle, self.nom, self.version, self.ip, self.writer = cle, nom, version, ip, writer
        self.depuis = self.vu = time.time()
        self.sessions = 0
        self.octets = 0
        self.verrou = asyncio.Lock()

    async def envoyer(self, ligne):
        async with self.verrou:
            self.writer.write(ligne.encode() + b"\n")
            await self.writer.drain()


class Relais:
    def __init__(self, dossier, port=None):
        self.dossier = dossier
        os.makedirs(dossier, exist_ok=True)
        self.config = Config(dossier)
        self.port = int(port or self.config.get("port") or PORT_DEFAUT)
        self.hotes = {}                       # clé -> Hote
        self.attente = {}                     # session -> (future, clé)
        self.par_ip = collections.Counter()   # connexions ouvertes par IP
        self.ouvertes = 0
        self.depuis = time.time()
        self.total_sessions = 0
        self.total_octets = 0
        self._serveur = None

    # --- démarrage ---------------------------------------------------------------------------------
    async def lancer(self):
        self._serveur = await asyncio.start_server(self.accueil, host=None, port=self.port, limit=TAMPON,
                                                   reuse_address=True)
        adresses = ", ".join(sorted({f"{s.getsockname()[0]}:{s.getsockname()[1]}" for s in self._serveur.sockets}))
        journal(f"Relais Flux {VERSION} en écoute sur {adresses}")
        autorisees = self.config.get("cles_autorisees")
        journal("PC Flux acceptés :", f"{len(autorisees)} clé(s) autorisée(s)" if autorisees else "tous")
        taches = [asyncio.create_task(self._boucle_statut()), asyncio.create_task(self._boucle_duckdns())]
        try:
            async with self._serveur:
                await self._serveur.serve_forever()
        finally:
            for t in taches:
                t.cancel()

    def arreter(self):
        if self._serveur is not None:
            self._serveur.close()

    # --- accueil de chaque connexion -----------------------------------------------------------------
    async def accueil(self, reader, writer):
        pair = writer.get_extra_info("peername") or ("?", 0)
        ip = str(pair[0])
        if ip.startswith("::ffff:"):
            ip = ip[7:]
        sock = writer.get_extra_info("socket")
        if sock is not None:
            try:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            except OSError:
                pass
        if self.ouvertes >= int(self.config.get("connexions_max")) or \
                self.par_ip[ip] >= int(self.config.get("connexions_par_ip")):
            await self._refuser(writer, 503, "Relais saturé, réessayez dans un instant.")
            return
        self.ouvertes += 1
        self.par_ip[ip] += 1
        try:
            ligne = await asyncio.wait_for(self._ligne(reader), DELAI_ACCUEIL)
            morceaux = ligne.split(" ")
            if len(morceaux) < 2 or morceaux[0] != PROTOCOLE:
                return
            commande = morceaux[1]
            if commande == "CLIENT" and len(morceaux) >= 3:
                await self._client(reader, writer, normaliser_cle(morceaux[2]), ip)
            elif commande == "DONNEES" and len(morceaux) >= 3:
                await self._donnees(reader, writer, morceaux[2])
            elif commande == "HOTE" and len(morceaux) >= 3:
                await self._hote(reader, writer, morceaux[2:], ip)
            elif commande == "PING":
                writer.write(f"PONG {VERSION}\n".encode())
                await writer.drain()
        except (asyncio.TimeoutError, asyncio.IncompleteReadError, asyncio.LimitOverrunError, ConnectionError,
                OSError, ValueError):
            pass
        finally:
            self.ouvertes -= 1
            self.par_ip[ip] -= 1
            if self.par_ip[ip] <= 0:
                del self.par_ip[ip]
            await self._fermer(writer)

    @staticmethod
    async def _ligne(reader):
        brut = await reader.readuntil(b"\n")
        if len(brut) > LIGNE_MAX:
            raise ValueError("ligne trop longue")
        return brut.decode("utf-8", "replace").strip()

    @staticmethod
    async def _fermer(writer):
        try:
            writer.close()
            await asyncio.wait_for(writer.wait_closed(), 5)
        except (asyncio.TimeoutError, ConnectionError, OSError):
            pass

    @staticmethod
    async def _refuser(writer, code, message):
        try:
            writer.write(f"ERREUR {code} {message}\n".encode())
            await asyncio.wait_for(writer.drain(), 5)
        except (asyncio.TimeoutError, ConnectionError, OSError):
            pass
        await Relais._fermer(writer)

    # --- PC Flux : connexion de contrôle --------------------------------------------------------------
    async def _hote(self, reader, writer, morceaux, ip):
        try:
            spki = base64.b64decode(morceaux[0], validate=True)
        except ValueError:
            return await self._refuser(writer, 400, "Clé publique illisible.")
        version = morceaux[1][:40] if len(morceaux) > 1 else ""
        nom = urllib.parse.unquote(morceaux[2])[:80] if len(morceaux) > 2 else ""
        cle = cle_de_spki(spki)
        autorisees = self.config.get("cles_autorisees")
        if autorisees and cle not in autorisees:
            journal(f"Refusé : PC Flux {formater_cle(cle)} ({nom or ip}) n'est pas dans les clés autorisées")
            return await self._refuser(writer, 403, "Ce PC Flux n'est pas autorisé sur ce relais.")
        nonce = secrets.token_bytes(32)
        writer.write(b"DEFI " + base64.b64encode(nonce) + b"\n")
        await writer.drain()
        reponse = await asyncio.wait_for(self._ligne(reader), DELAI_ACCUEIL)
        if not reponse.startswith("PREUVE "):
            return
        try:
            ok = verifier_preuve(spki, nonce, base64.b64decode(reponse[7:], validate=True))
        except Exception:  # noqa: BLE001 - clé ou signature malformée
            ok = False
        if not ok:
            journal(f"Preuve refusée pour {formater_cle(cle)} depuis {ip}")
            return await self._refuser(writer, 401, "Preuve d'identité refusée.")
        ancien = self.hotes.get(cle)
        hote = Hote(cle, nom, version, ip, writer)
        self.hotes[cle] = hote
        if ancien is not None:
            await self._fermer(ancien.writer)  # le même PC s'est reconnecté : la nouvelle connexion remplace l'ancienne
        writer.write(f"OK {cle}\n".encode())
        await writer.drain()
        journal(f"PC Flux connecté : {nom or '(sans nom)'} · {formater_cle(cle)} · {ip} · Flux {version}")
        ping = asyncio.create_task(self._ping(hote))
        try:
            while True:
                ligne = await self._ligne(reader)
                hote.vu = time.time()
                if ligne == "PONG":
                    continue
        except (asyncio.IncompleteReadError, ConnectionError, OSError, ValueError, asyncio.LimitOverrunError):
            pass
        finally:
            ping.cancel()
            if self.hotes.get(cle) is hote:
                del self.hotes[cle]
                journal(f"PC Flux déconnecté : {nom or formater_cle(cle)} (connecté pendant "
                        f"{duree_lisible(time.time() - hote.depuis)})")

    async def _ping(self, hote):
        try:
            while True:
                await asyncio.sleep(INTERVALLE_PING)
                if time.time() - hote.vu > SILENCE_MAX:
                    journal(f"PC Flux muet depuis {SILENCE_MAX} s : {hote.nom or formater_cle(hote.cle)}")
                    hote.writer.close()
                    return
                await hote.envoyer("PING")
        except (ConnectionError, OSError):
            pass

    # --- PC Flux : connexion de données ---------------------------------------------------------------
    async def _donnees(self, reader, writer, session):
        entree = self.attente.pop(session, None)
        if entree is None or entree[0].done():
            return
        fin = asyncio.get_running_loop().create_future()
        entree[0].set_result((reader, writer, fin))
        await fin  # la connexion est utilisée (puis fermée) par le client qui l'a demandée

    # --- client : FluxLite ou Flux Remote ------------------------------------------------------------
    async def _client(self, reader, writer, cle, ip):
        hote = self.hotes.get(cle) if cle_valide(cle) else None
        if hote is None:
            return await self._refuser(writer, 404, "Ce PC Flux n'est pas joignable par Internet pour l'instant "
                                                    "(éteint, hors ligne ou accès hors WiFi désactivé).")
        if hote.sessions >= int(self.config.get("connexions_par_hote")):
            return await self._refuser(writer, 429, "Trop de connexions vers ce PC Flux, réessayez dans un instant.")
        session = secrets.token_urlsafe(18)
        attente = asyncio.get_running_loop().create_future()
        self.attente[session] = (attente, cle)
        try:
            await hote.envoyer(f"OUVRIR {session} {ip}")
            r2, w2, fin = await asyncio.wait_for(attente, DELAI_OUVERTURE)
        except (asyncio.TimeoutError, ConnectionError, OSError):
            return await self._refuser(writer, 504, "Le PC Flux ne répond pas.")
        finally:
            self.attente.pop(session, None)
        hote.sessions += 1
        self.total_sessions += 1
        try:
            for w in (writer, w2):
                w.write(b"OK\n")
            await asyncio.gather(writer.drain(), w2.drain())
            a = asyncio.create_task(self._pomper(reader, w2, hote))
            b = asyncio.create_task(self._pomper(r2, writer, hote))
            _, restantes = await asyncio.wait({a, b}, return_when=asyncio.FIRST_COMPLETED)
            for t in restantes:
                t.cancel()
        except (ConnectionError, OSError):
            pass
        finally:
            hote.sessions -= 1
            await self._fermer(w2)
            if not fin.done():
                fin.set_result(None)

    async def _pomper(self, reader, writer, hote):
        try:
            while True:
                d = await reader.read(TAMPON)
                if not d:
                    break
                writer.write(d)
                await writer.drain()
                hote.octets += len(d)
                self.total_octets += len(d)
        except (ConnectionError, OSError, asyncio.IncompleteReadError):
            pass

    # --- statut et DuckDNS -------------------------------------------------------------------------------
    def statut(self):
        maintenant = time.time()
        return {
            "version": VERSION, "port": self.port, "depuis": self.depuis, "mis_a_jour": maintenant,
            "connexions_ouvertes": self.ouvertes, "sessions_total": self.total_sessions,
            "octets_total": self.total_octets,
            "hotes": [{"cle": formater_cle(h.cle), "nom": h.nom, "version": h.version, "ip": h.ip,
                       "depuis": h.depuis, "sessions": h.sessions, "octets": h.octets}
                      for h in sorted(self.hotes.values(), key=lambda h: h.nom.lower())],
        }

    async def _boucle_statut(self):
        chemin = os.path.join(self.dossier, "statut.json")
        while True:
            if self.config.relire():
                journal("Configuration relue.")
                autorisees = self.config.get("cles_autorisees")
                for cle, h in list(self.hotes.items()):
                    if autorisees and cle not in autorisees:
                        journal(f"Clé retirée : déconnexion de {h.nom or formater_cle(cle)}")
                        h.writer.close()
            try:
                tmp = chemin + ".tmp"
                with open(tmp, "w", encoding="utf-8") as f:
                    json.dump(self.statut(), f, ensure_ascii=False)
                os.chmod(tmp, 0o644)
                os.replace(tmp, chemin)
            except OSError:
                pass
            await asyncio.sleep(10)

    async def _boucle_duckdns(self):
        derniere = None
        while True:
            d = self.config.get("duckdns") or {}
            domaine = str(d.get("domaine") or "").strip().removesuffix(".duckdns.org")
            jeton = str(d.get("jeton") or "").strip()
            if domaine and jeton:
                url = "https://www.duckdns.org/update?" + urllib.parse.urlencode(
                    {"domains": domaine, "token": jeton, "ip": "", "verbose": "true"})
                try:
                    texte = await asyncio.to_thread(
                        lambda: urllib.request.urlopen(url, timeout=20).read().decode("utf-8", "replace"))
                    lignes = texte.split()
                    if not lignes or lignes[0] != "OK":
                        journal(f"DuckDNS refuse la mise à jour de {domaine}.duckdns.org : vérifiez le domaine et le "
                                "jeton dans relais.json")
                    elif len(lignes) > 1 and lignes[1] != derniere:
                        derniere = lignes[1]
                        journal(f"DuckDNS : {domaine}.duckdns.org -> {derniere}")
                except Exception as e:  # noqa: BLE001 - réseau coupé : on réessaie plus tard
                    journal("DuckDNS injoignable :", e)
            await asyncio.sleep(300)


# --- commandes ---------------------------------------------------------------------------------------------------
def dossier_defaut():
    if os.path.isdir("/var/lib/flux-relais"):
        return "/var/lib/flux-relais"
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "flux-relais")


def cmd_serveur(a):
    import importlib.util
    if importlib.util.find_spec("cryptography") is None:
        sys.exit("Le module « cryptography » manque : pip install cryptography (ou relancez installer-relais.sh)")
    relais = Relais(a.dossier, a.port)

    async def principal():
        boucle = asyncio.get_running_loop()
        for s in (signal.SIGINT, signal.SIGTERM):
            try:
                boucle.add_signal_handler(s, relais.arreter)
            except (NotImplementedError, RuntimeError):
                pass
        try:
            await relais.lancer()
        except asyncio.CancelledError:
            pass

    try:
        asyncio.run(principal())
    except PermissionError:
        sys.exit(f"Impossible d'écouter sur le port {relais.port} : il faut les droits (ports < 1024). Lancez le relais "
                 "avec le service installé par installer-relais.sh, ou choisissez un port au-dessus de 1024.")
    except OSError as e:
        sys.exit(f"Impossible de démarrer sur le port {relais.port} : {e.strerror or e}")
    journal("Relais arrêté.")


def cmd_statut(a):
    chemin = os.path.join(a.dossier, "statut.json")
    try:
        with open(chemin, encoding="utf-8") as f:
            s = json.load(f)
    except (OSError, ValueError):
        sys.exit(f"Aucun statut dans {a.dossier} : le relais est-il démarré ? (sudo systemctl status flux-relais)")
    age = time.time() - s.get("mis_a_jour", 0)
    print(f"Relais Flux {s.get('version')} · port {s.get('port')} · en marche depuis "
          f"{duree_lisible(time.time() - s.get('depuis', time.time()))}"
          + (f"  (attention : statut vieux de {duree_lisible(age)}, le relais est peut-être arrêté)" if age > 60 else ""))
    print(f"Connexions ouvertes : {s.get('connexions_ouvertes', 0)} · connexions relayées depuis le démarrage : "
          f"{s.get('sessions_total', 0)} · données : {octets_lisibles(s.get('octets_total', 0))}")
    hotes = s.get("hotes") or []
    print(f"\nPC Flux connectés : {len(hotes)}")
    for h in hotes:
        print(f"  • {h.get('nom') or '(sans nom)'}  ·  {h.get('cle')}  ·  {h.get('ip')}  ·  Flux {h.get('version')}  ·  "
              f"depuis {duree_lisible(time.time() - h.get('depuis', time.time()))}  ·  {h.get('sessions')} connexion(s)"
              f"  ·  {octets_lisibles(h.get('octets', 0))}")


def cmd_cles(a, ajouter=None, retirer=None):
    c = Config(a.dossier)
    cles = list(c.get("cles_autorisees"))
    for brut in ajouter or []:
        cle = normaliser_cle(brut)
        if not cle_valide(cle):
            sys.exit(f"Clé invalide : {brut} (32 caractères, comme affiché dans la page FluxLite de Flux)")
        if cle not in cles:
            cles.append(cle)
    for brut in retirer or []:
        cle = normaliser_cle(brut)
        if cle in cles:
            cles.remove(cle)
    if ajouter is not None or retirer is not None:
        c.d["cles_autorisees"] = cles
        try:
            c.enregistrer()
        except PermissionError:
            sys.exit("Droits insuffisants : relancez la commande avec sudo.")
        print("Enregistré : le relais en tient compte dans les 10 secondes.")
    if not cles:
        print("Aucune liste : tous les PC Flux peuvent utiliser ce relais.")
    else:
        print(f"PC Flux autorisés ({len(cles)}) :")
        for k in cles:
            print("  •", formater_cle(k))


def cmd_tester(a):
    hote, _, port = a.adresse.rpartition(":") if a.adresse.count(":") == 1 else (a.adresse, "", "")
    port = int(port or PORT_DEFAUT)
    try:
        with socket.create_connection((hote, port), timeout=8) as s:
            s.sendall(f"{PROTOCOLE} PING\n".encode())
            rep = s.recv(200).decode("utf-8", "replace").strip()
    except OSError as e:
        sys.exit(f"Relais injoignable sur {hote}:{port} : {e.strerror or e}")
    if rep.startswith("PONG"):
        print(f"OK : le relais répond sur {hote}:{port} (version {rep[5:] or '?'})")
    else:
        sys.exit(f"Réponse inattendue de {hote}:{port} : {rep!r}")


def main(argv=None):
    p = argparse.ArgumentParser(prog="flux-relais", description="Relais Flux pour FluxLite et Flux Remote.")
    p.add_argument("--dossier", default=None, help="dossier des données (relais.json, statut.json)")
    sous = p.add_subparsers(dest="commande")
    s = sous.add_parser("serveur", help="lance le relais")
    s.add_argument("--port", type=int, default=None)
    sous.add_parser("statut", help="PC Flux connectés et connexions en cours")
    s = sous.add_parser("autoriser", help="ajoute une clé à la liste des PC Flux autorisés")
    s.add_argument("cle")
    s = sous.add_parser("retirer", help="retire une clé de la liste")
    s.add_argument("cle")
    sous.add_parser("cles", help="affiche la liste des PC Flux autorisés")
    s = sous.add_parser("tester", help="vérifie qu'un relais répond")
    s.add_argument("adresse")
    a = p.parse_args(argv)
    a.dossier = a.dossier or dossier_defaut()
    if a.commande in (None, "serveur"):
        if not hasattr(a, "port"):
            a.port = None
        cmd_serveur(a)
    elif a.commande == "statut":
        cmd_statut(a)
    elif a.commande == "autoriser":
        cmd_cles(a, ajouter=[a.cle])
    elif a.commande == "retirer":
        cmd_cles(a, retirer=[a.cle])
    elif a.commande == "cles":
        cmd_cles(a)
    elif a.commande == "tester":
        cmd_tester(a)


if __name__ == "__main__":
    main()
