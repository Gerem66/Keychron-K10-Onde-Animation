// SPDX-License-Identifier: GPL-2.0-or-later

#include "settings.h"

#define SETTINGS_MAGIC 0xAA
_Static_assert(sizeof(ripple_settings_t) == EECONFIG_USER_DATA_SIZE, "EECONFIG_USER_DATA_SIZE à ajuster dans config.h");

static const ripple_settings_t defaults = {
    .magic        = SETTINGS_MAGIC,
    .amplitude    = 128,
    .heat_presses = 5,
    .heat_color   = {.hue = 0, .sat = 255}, // rouge
    .heat_memory  = 10,                     // 1 s
    .trough       = 128,
    .heat_spread  = 0, // surtout les touches pressées
};

ripple_settings_t ripple_settings;

void settings_load(void) {
    eeconfig_read_user_datablock(&ripple_settings);
    if (ripple_settings.magic != SETTINGS_MAGIC) ripple_settings = defaults;
}

void settings_save(void) {
    eeconfig_update_user_datablock(&ripple_settings);
}
