"""Compilation du firmware de l'Onde, dans un conteneur podman."""
import os
import shutil
import subprocess
from pathlib import Path

from .commun import FIRMWARE_ONDE, OUTILS, SOURCES_ONDE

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
    keymap = QMK / "keyboards/keychron/k10_pro/ansi/rgb/keymaps/onde"
    shutil.rmtree(keymap, ignore_errors=True)
    shutil.copytree(SOURCES_ONDE, keymap)

    subprocess.run(["podman", "build", "-q", "-t", IMAGE, str(OUTILS)], check=True)
    subprocess.run(["podman", "run", "--rm", "--security-opt", "label=disable", "-v", f"{QMK}:/qmk", "-w", "/qmk",
                    IMAGE, "make", f"-j{os.cpu_count()}", "keychron/k10_pro/ansi/rgb:onde", "SKIP_GIT=yes"],
                   check=True)
    shutil.copyfile(QMK / ".build/keychron_k10_pro_ansi_rgb_onde.bin", FIRMWARE_ONDE)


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
