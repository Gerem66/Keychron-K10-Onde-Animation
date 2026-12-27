// SPDX-License-Identifier: GPL-2.0-or-later
//
// L'Onde heatmap garde une chaleur par LED : chaque onde qui passe en dépose un peu,
// ce qui tire sa couleur vers la 2e. Selon la diffusion, ce dépôt se concentre sur la
// touche pressée ou couvre toute la zone. Une LED restée au repos l'oublie.
#pragma once

#include "quantum.h"

// À appeler au début de chaque image, après waves_begin_frame().
void heat_begin_frame(void);

// Met à jour la chaleur d'une LED et renvoie sa part de 2e couleur (0 à 255).
uint8_t heat_update(uint8_t led, bool at_rest);
