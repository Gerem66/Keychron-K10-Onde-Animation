// SPDX-License-Identifier: GPL-2.0-or-later

// Les touches d'origine de Keychron, sans changement.
#include "../via/keymap.c"
#include "ripple/ripple.h"

void keyboard_post_init_user(void) {
    ripple_init();
}

void matrix_scan_user(void) {
    ripple_scan();
}
