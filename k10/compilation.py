"""Compilation du firmware de l'Onde et de sa variante minimale, dans un conteneur podman."""
import json
import os
import shutil
import subprocess
from pathlib import Path

from .clavier import EFFETS_ONDE
from .commun import FIRMWARE_MINIMAL, FIRMWARE_ONDE, OUTILS, SOURCES_ONDE, VIA_MINIMAL, VIA_ONDE

QMK_DEPOT = "https://github.com/Keychron/qmk_firmware.git"
QMK_COMMIT = "618127a725a1773e85f13455602cf6f72ab4de17"  # branche bluetooth_playground
QMK_MODULES = ("lib/chibios", "lib/chibios-contrib", "lib/printf", "lib/lufa", "lib/vusb")

CACHE = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "k10-pro-onde"
QMK = CACHE / "qmk_firmware"
QMK_PRET = QMK / ".onde-pret"  # créé une fois le téléchargement complet
IMAGE = "k10-pro-onde"


def compiler_firmware():
    if not QMK_PRET.exists():
        _telecharger_qmk()
    subprocess.run(["podman", "build", "-q", "-t", IMAGE, str(OUTILS)], check=True)
    _compiler("onde", FIRMWARE_ONDE)
    _compiler("onde_minimal", FIRMWARE_MINIMAL)
    _ecrire_via_minimal()


def _compiler(nom, firmware):
    """Compile les sources sous ce nom de keymap, que rules.mk utilise pour choisir la variante."""
    keymap = QMK / "keyboards/keychron/k10_pro/ansi/rgb/keymaps" / nom
    shutil.rmtree(keymap, ignore_errors=True)
    shutil.copytree(SOURCES_ONDE, keymap)
    subprocess.run(["podman", "run", "--rm", "--security-opt", "label=disable", "-v", f"{QMK}:/qmk", "-w", "/qmk",
                    IMAGE, "make", f"-j{os.cpu_count()}", f"keychron/k10_pro/ansi/rgb:{nom}", "SKIP_GIT=yes"],
                   check=True)
    shutil.copyfile(QMK / f".build/keychron_k10_pro_ansi_rgb_{nom}.bin", firmware)


def _ecrire_via_minimal():
    """Le fichier VIA de l'Onde, avec seulement ses effets et « None » (éteint)."""
    definition = json.loads(VIA_ONDE.read_text())
    for reglage in definition["menus"][0]["content"][0]["content"]:
        if reglage["content"][0] == "id_qmk_rgb_matrix_effect":
            reglage["options"] = [[nom, numero] for nom, numero in reglage["options"]
                                  if numero == 0 or numero in EFFETS_ONDE]
    VIA_MINIMAL.write_text(json.dumps(definition, indent=2))


def _telecharger_qmk():
    print("Téléchargement des sources Keychron (environ 500 Mo, une seule fois)...")
    QMK.mkdir(parents=True, exist_ok=True)
    _git("init", "-q")
    _git("fetch", "-q", "--depth", "1", QMK_DEPOT, QMK_COMMIT)
    _git("checkout", "-q", "--force", "FETCH_HEAD")
    _git("submodule", "update", "--init", "--depth", "1", "--jobs", "5", *QMK_MODULES)
    QMK_PRET.touch()


def _git(*arguments):
    subprocess.run(["git", "-C", str(QMK), *arguments], check=True)
