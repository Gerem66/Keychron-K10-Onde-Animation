// SPDX-License-Identifier: GPL-2.0-or-later
//
// Réglages communs aux deux effets. Couleur principale, vitesse et luminosité n'y
// sont pas : ce sont ceux de QMK.
#pragma once

#include "quantum.h"

// Appuis pour atteindre la 2e couleur.
#define HEAT_PRESSES_MIN 2
#define HEAT_PRESSES_MAX 30

typedef struct {
    uint8_t hue;
    uint8_t sat;
} hue_sat_t;

// Copié tel quel en mémoire permanente : changer SETTINGS_MAGIC avec son contenu.
typedef struct {
    uint8_t   magic;
    uint8_t   amplitude;
    uint8_t   invert;
    uint8_t   hold; // l'onde dure tant que la touche est enfoncée
    uint8_t   fade; // allongement du fondu
    uint8_t   heat_presses;
    hue_sat_t heat_color;
    uint8_t   heat_memory;
    uint8_t   trough;      // largeur du creux devant l'onde, 0 = aucun
    uint8_t   heat_spread; // diffusion de la chaleur, 255 = la même dans toute la zone
} ripple_settings_t;

extern ripple_settings_t ripple_settings;

void settings_load(void);
void settings_save(void);
