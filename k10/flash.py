"""Lecture et écriture du firmware, clavier en mode flash (DFU)."""
import os
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

from .commun import OUTILS, Erreur, attendre, creer_dossier_prive

VENDEUR_DFU, PRODUIT_DFU = "0483", "df11"  # tous les STM32
DEBUT_FLASH = 0x08000000

REGLE_UDEV = Path("/etc/udev/rules.d/51-stm32-dfu.rules")
CONTENU_REGLE = (f'SUBSYSTEM=="usb", ATTR{{idVendor}}=="{VENDEUR_DFU}", ATTR{{idProduct}}=="{PRODUIT_DFU}", '
                 'MODE="0660", TAG+="uaccess"\n')


def dfu_util(*arguments, silencieux=False):
    """Lance dfu-util et renvoie ce qu'il affiche.

    Son code de retour n'est pas fiable : avec :leave, l'appareil redémarre aussitôt.
    """
    outil = shutil.which("dfu-util") or str(OUTILS / "dfu-util")
    commande = [outil, "-d", f"{VENDEUR_DFU}:{PRODUIT_DFU}", *arguments]
    sortie = b""
    with subprocess.Popen(commande, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as processus:
        while bloc := processus.stdout.read1(4096):
            sortie += bloc
            if not silencieux:
                sys.stdout.buffer.write(bloc)
                sys.stdout.flush()
    return sortie.decode(errors="replace")


def en_dfu():
    """Vrai si un STM32 en mode flash est branché, même sans droits d'accès."""
    for vendeur in Path("/sys/bus/usb/devices").glob("*/idVendor"):
        try:
            produit = vendeur.with_name("idProduct")
            if (vendeur.read_text().strip(), produit.read_text().strip()) == (VENDEUR_DFU, PRODUIT_DFU):
                return True
        except OSError:
            continue
    return False


def chercher_dfu():
    """Taille de la flash si un STM32 est accessible en mode flash, sinon None."""
    if not en_dfu():
        return None
    sortie = dfu_util("--list", silencieux=True)
    zones = re.findall(rf'name="@Internal Flash\s*/{DEBUT_FLASH:#010x}/(\d+)\*(\d+)\s*K', sortie)
    if len(zones) > 1:
        raise Erreur("Plusieurs appareils en mode flash : débranchez les autres. Rien n'a été modifié")
    if not zones:
        return None
    pages, kilo_octets = map(int, zones[0])
    return pages * kilo_octets * 1024


def preparer_acces_usb():
    """Autorise l'accès au mode flash sans sudo, si aucune règle udev ne le fait déjà."""
    regles = [f for d in ("/etc/udev/rules.d", "/usr/lib/udev/rules.d") for f in Path(d).glob("*.rules")]
    if any(PRODUIT_DFU in f.read_text(errors="ignore").lower() for f in regles if os.access(f, os.R_OK)):
        return
    print(f"\nAutorisation d'accès au clavier en mode flash ({REGLE_UDEV}), sudo nécessaire une seule fois :")
    subprocess.run(["sudo", "tee", str(REGLE_UDEV)], input=CONTENU_REGLE.encode(), stdout=subprocess.DEVNULL,
                   check=True)
    subprocess.run(["sudo", "udevadm", "control", "--reload"], check=True)
    subprocess.run(["sudo", "udevadm", "trigger", "--subsystem-match=usb", f"--attr-match=idVendor={VENDEUR_DFU}"],
                   check=True)


def passer_en_dfu():
    """Guide jusqu'au mode flash et renvoie la taille de la flash."""
    if taille := chercher_dfu():
        return taille
    print("""
Mettez le clavier en mode flash (câble branché) :
  1. interrupteur du clavier sur OFF ;
  2. maintenez Échap ;
  3. interrupteur sur Cable, puis relâchez Échap.
Le clavier s'éteint et ne tape plus : c'est normal, la suite est automatique.
(Si rien ne se passe : bouton reset sous la barre d'espace.)""")
    taille = attendre(chercher_dfu, 300, "\nEn attente du clavier (5 min max)...")
    if not taille:
        raise Erreur("Mode flash non détecté. Rien n'a été modifié : remettez l'interrupteur sur Cable")
    return taille


def copier_flash(taille, destination):
    """Copie la flash et vérifie qu'il s'agit bien d'un K10 Pro."""
    creer_dossier_prive(destination.parent)
    temporaire = destination.with_suffix(".tmp")
    temporaire.unlink(missing_ok=True)
    dfu_util("-a", "0", "-s", f"{DEBUT_FLASH:#x}:{taille}", "-U", str(temporaire))
    contenu = temporaire.read_bytes() if temporaire.exists() else b""
    if len(contenu) != taille:
        temporaire.unlink(missing_ok=True)
        raise Erreur("Copie du firmware actuel impossible. Rien n'a été modifié : débranchez et rebranchez le "
                     "clavier. Pour installer quand même : --sans-copie (retour via le firmware officiel)")
    if not _est_un_k10_pro(contenu):
        temporaire.unlink()
        raise Erreur("L'appareil en mode DFU n'est pas un K10 Pro. Rien n'a été modifié")
    temporaire.chmod(0o600)
    temporaire.replace(destination)


def _est_un_k10_pro(contenu):
    pile, demarrage = struct.unpack("<II", contenu[:8])
    return pile >> 20 == 0x200 and demarrage >> 20 == 0x080 and "K10 Pro".encode("utf-16-le") in contenu


def flasher(fichier):
    # Relances automatiques : à ce stade le clavier ne peut plus rien taper.
    for essai in range(1, 4):
        sortie = dfu_util("-a", "0", "-s", f"{DEBUT_FLASH:#x}:leave", "-D", str(fichier))
        if "File downloaded successfully" in sortie:
            return
        print(f"\nÉchec de l'essai {essai}/3.")
        attendre(chercher_dfu, 30, "Nouvel essai...")
    raise Erreur("Le flash a échoué. Le clavier n'est pas perdu : son mode flash est en mémoire morte. Changez de "
                 "port USB, puis relancez la même commande avec un autre clavier ou le clavier virtuel")
