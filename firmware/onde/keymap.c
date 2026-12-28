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

#ifdef ONDE_MINIMAL
// Les touches qui changent d'animation ne proposent que les ondes et « éteint ». Au
// relâchement, comme QMK.
bool process_record_user(uint16_t keycode, keyrecord_t *record) {
    if ((keycode != RGB_MOD && keycode != RGB_RMOD) || record->event.pressed) return true;

    bool shifted = get_mods() & MOD_MASK_SHIFT;
    ripple_step((keycode == RGB_MOD) != shifted);
    return false;
}
#endif
