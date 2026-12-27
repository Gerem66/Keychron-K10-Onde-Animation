"""Format de la keymap, et sa conversion d'un firmware à l'autre."""
import struct

COUCHES, LIGNES, COLONNES = 4, 6, 21
NOMBRE_TOUCHES = COUCHES * LIGNES * COLONNES
TAILLE_KEYMAP = NOMBRE_TOUCHES * 2
FORMAT = f">{NOMBRE_TOUCHES}H"

# Touches Fn des premières versions de l'Onde, à effacer des keymaps sauvegardées.
RACCOURCIS_RETIRES = range(0x7E0F, 0x7E1B)

# Du protocole 10 au 12 : premier code, dernier code, nouveau premier code.
PLAGES = (
    (0x0000, 0x00EC, 0x0000),  # touches de base
    (0x00ED, 0x00FF, 0x00CD),  # souris
    (0x0100, 0x1FFF, 0x0100),  # touche avec modificateur
    (0x4000, 0x4FFF, 0x4000),  # Layer-Tap
    (0x5000, 0x501F, 0x5200),  # TO
    (0x5100, 0x511F, 0x5220),  # MO
    (0x5200, 0x521F, 0x5240),  # DF
    (0x5300, 0x531F, 0x5260),  # TG
    (0x5400, 0x541F, 0x5280),  # OSL
    (0x5500, 0x551F, 0x52A0),  # OSM
    (0x5800, 0x581F, 0x52C0),  # TT
    (0x5C00, 0x5C00, 0x7C00),  # bootloader
    (0x5C14, 0x5C14, 0x7013),  # NKRO
    (0x5CC2, 0x5CCC, 0x7820),  # rétroéclairage
    (0x5F12, 0x5F21, 0x7700),  # macros
    # Touches propres à Keychron : leur ordre a changé.
    (0x5F80, 0x5F83, 0x7E02),
    (0x5F84, 0x5F85, 0x7E00),
    (0x5F86, 0x5F8E, 0x7E06),
    (0x6000, 0x7FFF, 0x2000),  # Mod-Tap
)


def traduire(code):
    """Code de touche du protocole 10 vers le protocole 12, None si inconnu."""
    for premier, dernier, nouveau in PLAGES:
        if premier <= code <= dernier:
            return nouveau + code - premier
    return None


def adapter_keymap(ancienne, par_defaut, ancien_protocole):
    """Convertit une keymap ; les touches inconnues reprennent leur valeur par défaut.

    Renvoie aussi ces touches inconnues : (couche, ligne, colonne, code).
    """
    resultat, inconnues = [], []
    paires = zip(struct.unpack(FORMAT, ancienne), struct.unpack(FORMAT, par_defaut))
    for i, (ancien, defaut) in enumerate(paires):
        nouveau = traduire(ancien) if ancien_protocole else ancien
        if nouveau is None:
            reste, colonne = divmod(i, COLONNES)
            inconnues.append((*divmod(reste, LIGNES), colonne, ancien))
        if nouveau is None or nouveau in RACCOURCIS_RETIRES:
            nouveau = defaut
        resultat.append(nouveau)
    return struct.pack(FORMAT, *resultat), inconnues
