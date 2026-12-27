"""Sauvegarde et restauration des réglages : touches, macros, éclairage et Onde."""
import json
import os

from .clavier import EFFET_HEATMAP, EFFET_ONDE, Clavier
from .commun import DERNIERS_REGLAGES, Erreur, creer_dossier_prive
from .flash import en_dfu
from .keymap import adapter_keymap
from .via import PROTOCOLE_A_CANAUX, chercher_clavier

EFFET_DE_REPLI = 20  # Reactive Multinexus, présent dans tous les firmwares


def lire_json(chemin):
    return json.loads(chemin.read_text())


def ecrire_json(chemin, contenu):
    """Lisible par vous seul : les macros peuvent contenir du texte privé."""
    creer_dossier_prive(chemin.parent)
    chemin.unlink(missing_ok=True)
    with os.fdopen(os.open(chemin, os.O_WRONLY | os.O_CREAT, 0o600), "w") as f:
        json.dump(contenu, f, indent=2)


def lire_reglages(clavier):
    return {
        "protocole": clavier.protocole,
        "keymap": clavier.lire_keymap().hex(),
        "macros": clavier.lire_macros().rstrip(b"\0").hex(),
        "eclairage": clavier.lire_eclairage(),
        "onde": clavier.lire_onde(),
    }


def sauver_reglages():
    """Réglages du clavier branché, ou les derniers connus s'il est déjà en mode flash."""
    if chemin := chercher_clavier():
        with Clavier(chemin) as clavier:
            reglages = lire_reglages(clavier)
        ecrire_json(DERNIERS_REGLAGES, reglages)
        return reglages
    if en_dfu() and DERNIERS_REGLAGES.exists():
        print("Clavier déjà en mode flash : utilisation des derniers réglages sauvegardés.")
        return lire_json(DERNIERS_REGLAGES)
    raise Erreur("K10 Pro ANSI RGB introuvable : câble branché et interrupteur sur Cable ?")


def restaurer_reglages(clavier, reglages, activer_onde=False):
    keymap = _restaurer_keymap(clavier, reglages)
    macros = _restaurer_macros(clavier, reglages)
    _restaurer_eclairage(clavier, reglages, activer_onde)
    if clavier.lire_keymap() != keymap or not clavier.lire_macros().startswith(macros):
        raise Erreur("La relecture des touches ne correspond pas à la sauvegarde")
    print("  réglages remis et vérifiés")


def _restaurer_keymap(clavier, reglages):
    """Renvoie la keymap écrite, convertie si le firmware a changé."""
    keymap = bytes.fromhex(reglages["keymap"])
    ancien_protocole = reglages["protocole"] < PROTOCOLE_A_CANAUX
    if clavier.a_canaux:
        keymap, inconnues = adapter_keymap(keymap, clavier.reinitialiser_keymap(), ancien_protocole)
        for couche, ligne, colonne, code in inconnues:
            print(f"  ! touche couche {couche} ligne {ligne} colonne {colonne} (code {code:#06x}) non reconnue, "
                  "remise par défaut")
    elif not ancien_protocole:
        raise Erreur("Ces réglages viennent d'un firmware plus récent que celui du clavier")
    clavier.ecrire_keymap(keymap)
    return keymap


def _restaurer_macros(clavier, reglages):
    """Renvoie les macros écrites."""
    macros = bytes.fromhex(reglages["macros"])
    taille = clavier.taille_macros()
    if len(macros) >= taille:
        print("  ! macros trop longues pour ce firmware, non remises")
        return b""
    clavier.ecrire_macros(macros.ljust(taille, b"\0"))
    return macros


def _restaurer_eclairage(clavier, reglages, activer_onde):
    eclairage = dict(reglages["eclairage"])
    if clavier.lire_onde() is not None:
        if reglages.get("onde"):
            clavier.ecrire_onde(reglages["onde"])
        if activer_onde:
            eclairage["effet"] = EFFET_ONDE
    elif eclairage["effet"] in (EFFET_ONDE, EFFET_HEATMAP):
        eclairage["effet"] = EFFET_DE_REPLI
    clavier.ecrire_eclairage(eclairage)
