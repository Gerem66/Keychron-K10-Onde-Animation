"""Liaison USB avec le clavier : trames du protocole VIA, sur hidraw."""
import os
import select
import time
from enum import IntEnum
from pathlib import Path

from .commun import Erreur

ID_CLAVIER = "0003:00003434:000002A0"
DESCRIPTEUR_VIA = bytes.fromhex("0660ff0961")

TAILLE_TRAME = 32
TAILLE_BLOC = 28  # données par trame, après la commande, l'adresse et la longueur
ESSAIS, DELAI_REPONSE = 3, 5
REFUS = 0xFF

# Protocole 10 : firmware d'usine. À partir du 11, les réglages sont rangés par canal.
PROTOCOLE_A_CANAUX = 11


class Commande(IntEnum):
    LIRE_PROTOCOLE = 0x01
    REINITIALISER_KEYMAP = 0x06
    ECRIRE_VALEUR = 0x07
    LIRE_VALEUR = 0x08
    ENREGISTRER = 0x09
    LIRE_TAILLE_MACROS = 0x0D
    LIRE_MACROS = 0x0E
    ECRIRE_MACROS = 0x0F
    LIRE_NOMBRE_COUCHES = 0x11
    LIRE_KEYMAP = 0x12
    ECRIRE_KEYMAP = 0x13


def chercher_clavier():
    """Chemin hidraw du K10 Pro, ou None s'il n'est pas branché."""
    for noeud in sorted(Path("/sys/class/hidraw").glob("hidraw*")):
        try:
            if ID_CLAVIER not in (noeud / "device/uevent").read_text():
                continue
            if (noeud / "device/report_descriptor").read_bytes().startswith(DESCRIPTEUR_VIA):
                return Path("/dev") / noeud.name
        except OSError:
            continue
    return None


class LiaisonVia:
    def __init__(self, chemin):
        try:
            self._fd = os.open(chemin, os.O_RDWR)
        except PermissionError:
            raise Erreur(f"Accès refusé à {chemin} (règle udev Keychron manquante ?)")
        self.protocole = self.lire_nombre(Commande.LIRE_PROTOCOLE)
        self.a_canaux = self.protocole >= PROTOCOLE_A_CANAUX

    def fermer(self):
        os.close(self._fd)

    def envoyer(self, *octets, echo=None):
        """Envoie une commande et renvoie la réponse, ou None si le firmware la refuse.

        La réponse répète les `echo` premiers octets envoyés (tous par défaut).
        """
        envoi = bytes(octets)
        echo = len(envoi) if echo is None else echo
        for _ in range(ESSAIS):
            os.write(self._fd, b"\0" + envoi.ljust(TAILLE_TRAME, b"\0"))
            limite = time.monotonic() + DELAI_REPONSE
            while (reste := limite - time.monotonic()) > 0:
                if not select.select([self._fd], [], [], reste)[0]:
                    break
                recu = os.read(self._fd, TAILLE_TRAME)
                if recu[:echo] == envoi[:echo]:
                    return recu
                if recu[0] == REFUS and recu[1:echo] == envoi[1:echo]:
                    return None
        raise Erreur("Le clavier ne répond pas (Launcher ou VIA ouvert dans un navigateur ?)")

    def lire_nombre(self, commande):
        """Nombre de 16 bits qui suit la commande dans la réponse."""
        return int.from_bytes(self.envoyer(commande, echo=1)[1:3], "big")

    # Zones de mémoire (keymap, macros), transférées par blocs.

    def lire_zone(self, commande, taille):
        zone = b""
        while len(zone) < taille:
            n = min(TAILLE_BLOC, taille - len(zone))
            zone += self.envoyer(commande, *len(zone).to_bytes(2, "big"), n)[4 : 4 + n]
        return zone

    def ecrire_zone(self, commande, donnees):
        for debut in range(0, len(donnees), TAILLE_BLOC):
            bloc = donnees[debut : debut + TAILLE_BLOC]
            self.envoyer(commande, *debut.to_bytes(2, "big"), len(bloc), *bloc, echo=4)

    # Réglages (éclairage, Onde).

    def _adresse(self, canal, numero):
        """Sans canaux, seul l'éclairage est réglable et ses numéros commencent à 0x80."""
        return (canal, numero) if self.a_canaux else (0x7F + numero,)

    def lire_valeur(self, canal, numero):
        """Octets du réglage, ou None s'il n'existe pas dans ce firmware."""
        adresse = self._adresse(canal, numero)
        reponse = self.envoyer(Commande.LIRE_VALEUR, *adresse)
        return None if reponse is None else reponse[1 + len(adresse) :]

    def ecrire_valeur(self, canal, numero, *octets):
        adresse = self._adresse(canal, numero)
        self.envoyer(Commande.ECRIRE_VALEUR, *adresse, *octets, echo=1 + len(adresse))

    def enregistrer(self, canal):
        """Garde les réglages du canal en mémoire permanente."""
        self.envoyer(Commande.ENREGISTRER, *([canal] if self.a_canaux else []))
