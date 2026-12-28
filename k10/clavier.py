"""Le K10 Pro vu par le reste du programme : touches, macros, éclairage et Onde."""
from .commun import Erreur
from .keymap import COUCHES, TAILLE_KEYMAP
from .via import Commande, LiaisonVia

CANAL_ONDE, CANAL_RGB = 0, 3

# Numéros VIA de l'éclairage.
LUMINOSITE, EFFET, VITESSE, COULEUR = 1, 2, 3, 4
# Les 4 crans de vitesse du protocole sans canaux ; valeurs réelles de quantum/via.c.
CRANS_VITESSE = (15, 63, 127, 189)

# Onde, Onde heatmap, puis leurs versions inversées.
EFFETS_ONDE = range(32, 36)
EFFET_ONDE = EFFETS_ONDE[0]
# Numéro VIA et nombre d'octets de chaque réglage ("delai" : durée du fondu).
REGLAGES_ONDE = {
    "amplitude": (1, 1),
    "maintenir": (3, 1),
    "delai": (4, 1),
    "couleur_2": (5, 2),
    "appuis_couleur_2": (6, 1),
    "creux": (9, 1),
    "diffusion": (10, 1),
    "memoire_couleur_2": (11, 1),
}


class Clavier:
    """À utiliser avec `with`, pour libérer le clavier à la fin."""

    def __init__(self, chemin):
        self._via = LiaisonVia(chemin)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self._via.fermer()

    @property
    def protocole(self):
        return self._via.protocole

    @property
    def a_canaux(self):
        return self._via.a_canaux

    # Touches et macros

    def lire_keymap(self):
        couches = self._via.envoyer(Commande.LIRE_NOMBRE_COUCHES, echo=1)[1]
        if couches != COUCHES:
            raise Erreur(f"{couches} couches sur le clavier au lieu de {COUCHES} : modèle inattendu")
        return self._via.lire_zone(Commande.LIRE_KEYMAP, TAILLE_KEYMAP)

    def ecrire_keymap(self, donnees):
        self._via.ecrire_zone(Commande.ECRIRE_KEYMAP, donnees)

    def reinitialiser_keymap(self):
        """Remet la keymap du firmware et la renvoie (à faire suivre d'une écriture)."""
        self._via.envoyer(Commande.REINITIALISER_KEYMAP)
        return self.lire_keymap()

    def taille_macros(self):
        return self._via.lire_nombre(Commande.LIRE_TAILLE_MACROS)

    def lire_macros(self):
        return self._via.lire_zone(Commande.LIRE_MACROS, self.taille_macros())

    def ecrire_macros(self, donnees):
        self._via.ecrire_zone(Commande.ECRIRE_MACROS, donnees)

    # Éclairage

    def lire_eclairage(self):
        vitesse = self._via.lire_valeur(CANAL_RGB, VITESSE)[0]
        if not self.a_canaux:
            vitesse = CRANS_VITESSE[min(vitesse, len(CRANS_VITESSE) - 1)]
        teinte, saturation = self._via.lire_valeur(CANAL_RGB, COULEUR)[:2]
        return {
            "luminosite": self._via.lire_valeur(CANAL_RGB, LUMINOSITE)[0],
            "effet": self._via.lire_valeur(CANAL_RGB, EFFET)[0],
            "vitesse": vitesse,
            "teinte": teinte,
            "saturation": saturation,
        }

    def ecrire_eclairage(self, eclairage):
        vitesse = eclairage["vitesse"]
        if not self.a_canaux:
            vitesse = min(range(len(CRANS_VITESSE)), key=lambda cran: abs(CRANS_VITESSE[cran] - vitesse))
        self._via.ecrire_valeur(CANAL_RGB, EFFET, eclairage["effet"])
        self._via.ecrire_valeur(CANAL_RGB, LUMINOSITE, eclairage["luminosite"])
        self._via.ecrire_valeur(CANAL_RGB, VITESSE, vitesse)
        self._via.ecrire_valeur(CANAL_RGB, COULEUR, eclairage["teinte"], eclairage["saturation"])
        self._via.enregistrer(CANAL_RGB)

    # Onde

    def lire_onde(self):
        """Réglages de l'Onde, ou None si un autre firmware est installé."""
        if not self.a_canaux:
            return None
        onde = {}
        for nom, (numero, taille) in REGLAGES_ONDE.items():
            valeur = self._via.lire_valeur(CANAL_ONDE, numero)
            if valeur is not None:
                onde[nom] = valeur[0] if taille == 1 else list(valeur[:taille])
        return onde or None

    def ecrire_onde(self, onde):
        for nom, (numero, taille) in REGLAGES_ONDE.items():
            if nom in onde:  # une sauvegarde plus ancienne peut avoir d'autres réglages
                octets = [onde[nom]] if taille == 1 else onde[nom]
                self._via.ecrire_valeur(CANAL_ONDE, numero, *octets)
        self._via.enregistrer(CANAL_ONDE)
