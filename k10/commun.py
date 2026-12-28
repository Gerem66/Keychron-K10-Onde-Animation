"""Chemins du projet et petits outils partagés."""
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
OUTILS = RACINE / "outils"
SOURCES_ONDE = RACINE / "firmware/onde"
FIRMWARE_ONDE = RACINE / "firmware/k10_pro_onde.bin"
FIRMWARE_MINIMAL = RACINE / "firmware/k10_pro_onde_minimal.bin"
FIRMWARE_OFFICIEL = RACINE / "firmware/k10_pro_officiel.bin"
VIA_ONDE = RACINE / "via/k10_pro_onde.json"
VIA_MINIMAL = RACINE / "via/k10_pro_onde_minimal.json"

SAUVEGARDES = RACINE / "sauvegardes"
FLASH_ORIGINE = SAUVEGARDES / "origine/flash.bin"
REGLAGES_ORIGINE = SAUVEGARDES / "origine/reglages.json"
FLASH_AVANT_MAJ = SAUVEGARDES / "avant_maj.bin"
DERNIERS_REGLAGES = SAUVEGARDES / "derniers_reglages.json"


class Erreur(Exception):
    """Problème expliqué à l'utilisateur, affiché sans trace Python."""


def attendre(condition, delai, message):
    """Premier résultat vrai de `condition`, ou None après `delai` secondes."""
    print(message, flush=True)
    limite = time.monotonic() + delai
    while time.monotonic() < limite:
        if resultat := condition():
            return resultat
        time.sleep(0.5)
    return None


def creer_dossier_prive(dossier):
    dossier.mkdir(parents=True, exist_ok=True, mode=0o700)
