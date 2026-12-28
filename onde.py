#!/usr/bin/env python3
"""Animations « Onde » et « Onde heatmap » pour le Keychron K10 Pro (ANSI RGB).

  ./onde.py installer   sauvegarde le clavier, installe l'Onde, remet vos touches
                        (--minimal : sans les animations de Keychron)
  ./onde.py revenir     remet le firmware et les réglages d'avant
  ./onde.py restaurer   remet vos touches si une installation s'est interrompue
  ./onde.py etat        affiche ce qui tourne sur le clavier
  ./onde.py compiler    recompile après une modification de firmware/onde/
"""
import argparse
import subprocess
import sys
import time

from k10.clavier import Clavier
from k10.commun import (DERNIERS_REGLAGES, FIRMWARE_MINIMAL, FIRMWARE_OFFICIEL, FIRMWARE_ONDE, FLASH_AVANT_MAJ,
                        FLASH_ORIGINE, RACINE, REGLAGES_ORIGINE, VIA_MINIMAL, VIA_ONDE, Erreur, attendre)
from k10.compilation import compiler_firmware
from k10.flash import copier_flash, en_dfu, flasher, passer_en_dfu, preparer_acces_usb
from k10.reglages import ecrire_json, lire_json, restaurer_reglages, sauver_reglages
from k10.via import chercher_clavier


def installer(options):
    firmware, via = (FIRMWARE_MINIMAL, VIA_MINIMAL) if options.minimal else (FIRMWARE_ONDE, VIA_ONDE)
    if not firmware.exists():
        raise Erreur("Firmware absent, lancez d'abord : ./onde.py compiler")
    reprise = en_dfu() and FLASH_ORIGINE.exists()  # flash précédent interrompu
    reglages = sauver_reglages()
    mise_a_jour = reglages["onde"] is not None
    print("Réglages, touches et macros sauvegardés.")
    confirmer("Mettre à jour l'Onde ?" if mise_a_jour else "Installer l'Onde sur le clavier ?", options.oui)
    preparer_acces_usb()

    taille = passer_en_dfu()
    if not options.sans_copie and not reprise:
        premiere_copie = not mise_a_jour and not FLASH_ORIGINE.exists()
        print("\nCopie du firmware actuel...")
        copier_flash(taille, FLASH_ORIGINE if premiere_copie else FLASH_AVANT_MAJ)
    if not mise_a_jour and not REGLAGES_ORIGINE.exists():
        ecrire_json(REGLAGES_ORIGINE, reglages)
    print("\nInstallation de l'Onde...")
    flasher(firmware)

    with reconnecter() as clavier:
        if clavier.lire_onde() is None:
            raise Erreur("Le clavier a redémarré sans l'Onde")
        restaurer_reglages(clavier, reglages, activer_onde=not mise_a_jour)
    print(f"\nC'est installé. Les réglages se font dans VIA (https://usevia.app) avec {via.relative_to(RACINE)} : "
          "voir README.md")


def revenir(options):
    if FLASH_ORIGINE.exists():
        firmware, nom = FLASH_ORIGINE, "le firmware d'origine de ce clavier"
    else:
        firmware, nom = FIRMWARE_OFFICIEL, "le firmware officiel Keychron (pas de copie de l'original)"
    reglages = lire_json(REGLAGES_ORIGINE) if REGLAGES_ORIGINE.exists() else sauver_reglages()
    confirmer(f"Remettre {nom} ?", options.oui)
    preparer_acces_usb()
    passer_en_dfu()
    flasher(firmware)
    with reconnecter() as clavier:
        restaurer_reglages(clavier, reglages)
    print("\nClavier revenu à son état d'origine.")


def restaurer(options):
    chemin = chercher_clavier()
    if not chemin or not DERNIERS_REGLAGES.exists():
        raise Erreur("Clavier ou sauvegarde introuvable")
    with Clavier(chemin) as clavier:
        restaurer_reglages(clavier, lire_json(DERNIERS_REGLAGES))


def etat(options):
    chemin = chercher_clavier()
    if not chemin:
        print("Clavier en mode flash." if en_dfu() else "K10 Pro ANSI RGB introuvable.")
        return
    with Clavier(chemin) as clavier:
        print(f"K10 Pro sur {chemin}, protocole VIA {clavier.protocole}")
        print(f"Onde : {clavier.lire_onde() or 'non installée'}")
        print(f"Éclairage : {clavier.lire_eclairage()}")
    print(f"Copie du firmware d'origine : {'oui' if FLASH_ORIGINE.exists() else 'non'}")


def compiler(options):
    compiler_firmware()
    print(f"\nPrêt : {FIRMWARE_ONDE}\n       {FIRMWARE_MINIMAL}\n"
          "Pour l'envoyer au clavier : ./onde.py installer, avec --minimal pour le second")


def confirmer(question, oui):
    # En mode flash le clavier ne tape plus : inutile d'attendre une réponse.
    if oui or en_dfu():
        return
    if input(f"\n{question} [o/N] ").strip().lower() not in ("o", "oui"):
        raise Erreur("Annulé, rien n'a été modifié")


def reconnecter():
    """Attend le retour du clavier après un flash."""
    chemin = attendre(chercher_clavier, 30, "\nRedémarrage du clavier...") or attendre(
        chercher_clavier, 120, "Pas encore visible : débranchez puis rebranchez le câble (interrupteur sur Cable)...")
    if not chemin:
        raise Erreur("Firmware écrit, mais clavier non détecté. Rebranchez-le puis lancez : ./onde.py restaurer")
    time.sleep(2)  # fin de l'initialisation et droits udev
    return Clavier(chemin)


def lire_options():
    parseur = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commandes = parseur.add_subparsers(required=True, metavar="commande")
    for fonction in (installer, revenir, restaurer, etat, compiler):
        commande = commandes.add_parser(fonction.__name__)
        commande.set_defaults(fonction=fonction)
        if fonction in (installer, revenir):
            commande.add_argument("--oui", action="store_true", help="ne pas demander confirmation")
        if fonction is installer:
            commande.add_argument("--minimal", action="store_true",
                                  help="installer seulement les quatre ondes, sans les animations de Keychron")
            commande.add_argument("--sans-copie", action="store_true", help="ne pas copier le firmware actuel")
    return parseur.parse_args()


def main():
    options = lire_options()
    try:
        options.fonction(options)
    except Erreur as e:
        sys.exit(f"\nErreur : {e}")
    except subprocess.CalledProcessError as e:
        sys.exit(f"\nErreur : la commande {e.cmd[0]} a échoué")
    except KeyboardInterrupt:
        sys.exit("\nInterrompu")


if __name__ == "__main__":
    main()
