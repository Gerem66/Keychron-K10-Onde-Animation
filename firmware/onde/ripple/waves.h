// SPDX-License-Identifier: GPL-2.0-or-later
//
// Chaque appui lance une onde qui s'éloigne de la touche. Son front allume les LED,
// puis le fondu les ramène au repos : il commence dès le passage du front, ou au
// relâchement si la touche est maintenue. Chaque onde a ses propres données : un
// appui n'en interrompt jamais une autre, elles se fondent.
//
// Dans une zone déjà allumée, un creux précède le front : il ramène brièvement les
// LED au repos, pour que chaque onde se détache même en tapant vite.
#pragma once

#include "quantum.h"

void waves_press(uint8_t led);
void waves_release(uint8_t led);

// Fige les ondes pour toute la durée d'une image. À appeler avant les suivantes.
void waves_begin_frame(void);

// Lumière des ondes sur une LED (0 à 255). `at_rest` : aucune onde ne la touche.
uint8_t waves_light(uint8_t led, bool *at_rest);

// Ce que les fronts ont déposé sur une LED depuis l'image précédente : `amount` pour
// chaque onde passée en entier, moins en bordure de portée. `focus` : baisse avec la
// distance à la touche pressée, 0 = aucune.
uint32_t waves_deposit(uint8_t led, uint16_t amount, uint8_t focus);
