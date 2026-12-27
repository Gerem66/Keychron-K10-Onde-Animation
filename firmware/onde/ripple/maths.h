// Petits calculs sur des valeurs de 0 à 255.
// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once

#include <stdint.h>

// Produit exact. scale8() de QMK arrondit 255 x 255 à 254 : chaque onde assombrirait
// alors un peu tout le clavier en mode inversé.
static inline uint8_t scale_exact(uint8_t a, uint8_t b) {
    return (uint16_t)a * b / 255;
}

static inline uint8_t blend(uint8_t from, uint8_t to, uint8_t amount) {
    return ((uint16_t)from * (255 - amount) + (uint16_t)to * amount) / 255;
}

// Position d'un curseur VIA vers la grandeur réglée. Courbe quadratique : les curseurs
// restent précis sur les petites valeurs.
static inline uint32_t slider(uint8_t value, uint32_t min, uint32_t max) {
    return min + (uint64_t)(value * value) * (max - min) / (255 * 255);
}
