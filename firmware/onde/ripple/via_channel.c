// Échanges avec VIA (et onde.py) : lecture et écriture des réglages.
// SPDX-License-Identifier: GPL-2.0-or-later

#include "ripple.h"
#include "settings.h"
#include "via.h"

// Numéro du premier effet (l'Onde) annoncé à VIA et au Keychron Launcher, les autres
// suivent. Les vrais numéros commencent à 23, or le Launcher réserve 23 et 24 à
// "Per Key RGB" et "Mix RGB" : il masquerait alors les réglages.
#define VIA_FIRST_EFFECT 32
#define VIA_EFFECT_SHIFT (VIA_FIRST_EFFECT - RGB_MATRIX_CUSTOM_RIPPLE)

typedef struct {
    void   *address;
    uint8_t size;
} field_t;

#define FIELD(name) {&ripple_settings.name, sizeof(ripple_settings.name)}

// Réglages par numéro VIA, les mêmes que dans via/k10_pro_onde.json et k10/clavier.py.
static const field_t fields[] = {
    [1]  = FIELD(amplitude),
    // 2 a servi à l'inversion, devenue un effet à part
    [3]  = FIELD(hold),
    [4]  = FIELD(fade),
    [5]  = FIELD(heat_color),
    [6]  = FIELD(heat_presses),
    // 7 a servi au temps avant retour quand il s'arrêtait à 10 s, 8 à un réglage retiré
    [9]  = FIELD(trough),
    [10] = FIELD(heat_spread),
    [11] = FIELD(heat_memory),
};

// Message VIA : commande, canal, numéro du réglage, valeur. La réponse le modifie.
static void settings_command(uint8_t *data) {
    uint8_t *command = &data[0];
    uint8_t  id      = data[2];
    uint8_t *value   = &data[3];

    if (*command == id_custom_save) {
        settings_save();
        return;
    }
    if (id >= ARRAY_SIZE(fields) || !fields[id].size) {
        *command = id_unhandled;
        return;
    }

    const field_t *field = &fields[id];
    if (*command == id_custom_set_value) {
        memcpy(field->address, value, field->size);
        ripple_settings.heat_presses = MIN(MAX(ripple_settings.heat_presses, HEAT_PRESSES_MIN), HEAT_PRESSES_MAX);
    } else {
        memcpy(value, field->address, field->size);
    }
}

static uint8_t mode_from_via(uint8_t effect) {
    if (ripple_is_effect(effect - VIA_EFFECT_SHIFT)) return effect - VIA_EFFECT_SHIFT;
#ifdef ONDE_MINIMAL
    if (effect) return RGB_MATRIX_CUSTOM_RIPPLE; // les autres effets n'existent pas, 0 = éteint
#endif
    return effect;
}

// Éclairage de QMK, en décalant le numéro de nos effets à l'aller et au retour.
static void lighting_command(uint8_t *data, uint8_t length) {
    bool     is_effect = data[0] != id_custom_save && data[2] == id_qmk_rgb_matrix_effect;
    uint8_t *effect    = &data[3];

    if (is_effect && data[0] == id_custom_set_value) *effect = mode_from_via(*effect);
    via_qmk_rgb_matrix_command(data, length);
    if (is_effect && ripple_is_effect(*effect)) *effect += VIA_EFFECT_SHIFT;
}

// Remplace l'aiguillage par défaut de quantum/via.c.
void via_custom_value_command(uint8_t *data, uint8_t length) {
    switch (data[1]) {
        case id_custom_channel:
            settings_command(data);
            break;
        case id_qmk_rgb_matrix_channel:
            lighting_command(data, length);
            break;
        default:
            data[0] = id_unhandled;
    }
}
