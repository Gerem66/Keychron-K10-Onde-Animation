// SPDX-License-Identifier: GPL-2.0-or-later

#include "heat.h"
#include "maths.h"
#include "settings.h"
#include "waves.h"

#define HEAT_PER_PRESS 2048   // chaleur déposée par un appui
#define HEAT_FOCUS_MAX 255    // diffusion au minimum : une touche voisine chauffe 11 fois moins
#define HEAT_MEMORY_MIN 100   // ms au repos avant de repartir de la couleur principale
#define HEAT_MEMORY_MAX 10000 // curseur au maximum
_Static_assert(HEAT_PRESSES_MAX * HEAT_PER_PRESS <= UINT16_MAX, "la chaleur maximale doit tenir sur 16 bits");

typedef struct {
    uint16_t level; // HEAT_PER_PRESS par onde reçue
    uint16_t idle;  // ms passées au repos
} heat_t;

static heat_t heats[RGB_MATRIX_LED_COUNT];

// Image en cours.
static uint16_t full;    // chaleur qui donne entièrement la 2e couleur
static uint16_t memory;  // ms au repos avant l'oubli complet
static uint16_t elapsed; // ms depuis l'image précédente
static uint8_t  focus;   // baisse du dépôt en s'éloignant de la touche, 0 = aucune

void heat_begin_frame(void) {
    static uint32_t previous;

    uint32_t since = timer_elapsed32(previous);
    previous       = timer_read32();

    full    = ripple_settings.heat_presses * HEAT_PER_PRESS;
    memory  = slider(ripple_settings.heat_memory, HEAT_MEMORY_MIN, HEAT_MEMORY_MAX);
    elapsed = MIN(since, memory);
    focus   = slider(255 - ripple_settings.heat_spread, 0, HEAT_FOCUS_MAX);
    if (since >= memory) memset(heats, 0, sizeof(heats)); // retour d'un autre effet
}

// Garde tout pendant la moitié du délai, puis oublie peu à peu : l'oubli ne crée ainsi
// pas de saut de couleur entre deux LED voisines.
static void cool_down(heat_t *heat, bool at_rest) {
    heat->idle = at_rest ? MIN(heat->idle + elapsed, memory) : 0;
    if (heat->idle >= memory) {
        heat->level = 0;
    } else if (heat->idle > memory / 2) {
        heat->level -= MIN(heat->level, (uint32_t)full * elapsed / (memory / 2));
    }
}

uint8_t heat_update(uint8_t led, bool at_rest) {
    heat_t *heat = &heats[led];
    cool_down(heat, at_rest);
    uint32_t level = heat->level + waves_deposit(led, HEAT_PER_PRESS, focus);
    heat->level    = MIN(level, full);

    // La 1re onde garde la couleur principale, la dernière a la 2e couleur.
    if (heat->level <= HEAT_PER_PRESS) return 0;
    return (uint32_t)(heat->level - HEAT_PER_PRESS) * 255 / (full - HEAT_PER_PRESS);
}
