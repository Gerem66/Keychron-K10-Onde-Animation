// Onde : effets RGB réactifs pour le Keychron K10 Pro.
// SPDX-License-Identifier: GPL-2.0-or-later
//
//   ripple.c       point d'entrée : lit les appuis et colore les LED
//   waves.c        les ondes : déplacement, fondu, creux
//   heat.c         la chaleur de l'Onde heatmap, qui mène à la 2e couleur
//   settings.c     les réglages, gardés en mémoire permanente
//   via_channel.c  les échanges avec VIA
#pragma once

#include "quantum.h"

void ripple_init(void);
void ripple_scan(void);

// `heat` : la couleur tire vers la 2e là où les ondes passent souvent.
// `inverted` : clavier allumé au repos, l'onde l'éteint.
bool ripple_render(effect_params_t *params, bool heat, bool inverted);

// Vrai pour l'Onde, l'Onde heatmap et leurs versions inversées.
bool ripple_is_effect(uint8_t mode);

// Passe à l'effet suivant ou précédent, dans l'ordre : éteint, puis les quatre ondes.
void ripple_step(bool forward);
