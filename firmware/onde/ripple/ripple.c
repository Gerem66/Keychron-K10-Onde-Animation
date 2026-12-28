// Point d'entrée des effets, appelé par QMK.
// SPDX-License-Identifier: GPL-2.0-or-later

#include "ripple.h"
#include "heat.h"
#include "maths.h"
#include "settings.h"
#include "waves.h"

#define FIRST_MODE RGB_MATRIX_CUSTOM_RIPPLE
#define LAST_MODE RGB_MATRIX_CUSTOM_RIPPLE_HEAT_INVERTED

void ripple_init(void) {
    settings_load();
}

bool ripple_is_effect(uint8_t mode) {
    return mode >= FIRST_MODE && mode <= LAST_MODE;
}

void ripple_step(bool forward) {
    uint8_t mode = rgb_matrix_get_mode();
    if (!rgb_matrix_is_enabled() || !ripple_is_effect(mode)) {
        rgb_matrix_enable(); // d'abord : éteint, QMK ignore les changements d'effet
        rgb_matrix_mode(forward ? FIRST_MODE : LAST_MODE);
    } else if (mode == (forward ? LAST_MODE : FIRST_MODE)) {
        rgb_matrix_disable();
    } else {
        rgb_matrix_mode(forward ? mode + 1 : mode - 1);
    }
}

// ------------------------------------------------------------------ appuis

static void on_key(uint8_t led, bool pressed) {
    if (!pressed) {
        waves_release(led); // même si un autre effet est actif
    } else if (rgb_matrix_is_enabled() && ripple_is_effect(rgb_matrix_get_mode())) {
        waves_press(led);
    }
}

// Lit la matrice plutôt que les keycodes : macros et touches Fn comptent aussi.
void ripple_scan(void) {
    static matrix_row_t previous[MATRIX_ROWS];

    for (uint8_t row = 0; row < MATRIX_ROWS; row++) {
        matrix_row_t current = matrix_get_row(row);
        matrix_row_t changed = current ^ previous[row];
        previous[row]        = current;
        if (!changed) continue;

        for (uint8_t col = 0; col < MATRIX_COLS; col++) {
            matrix_row_t mask = (matrix_row_t)1 << col;
            uint8_t      led  = g_led_config.matrix_co[row][col];
            if ((changed & mask) && led != NO_LED) on_key(led, current & mask);
        }
    }
}

// ---------------------------------------------------------------- couleurs

// Couleur entre la principale (0) et la 2e (255). Suit la roue des teintes, car un
// mélange direct des deux lumières passerait par du blanc.
static HSV color_between(uint8_t share) {
    HSV color = rgb_matrix_config.hsv;
    if (!share) return color;

    // Le blanc n'a pas de teinte : il prend celle de l'autre couleur.
    hue_sat_t second = ripple_settings.heat_color;
    uint8_t   from   = color.s ? color.h : second.hue;
    uint8_t   to     = second.sat ? second.hue : color.h;
    int16_t   turn   = (int8_t)(to - from); // par le petit côté de la roue

    color.h = from + turn * share / 255;
    color.s = blend(color.s, second.sat, share);
    return color;
}

// Couleur d'une LED, selon la lumière des ondes et sa part de 2e couleur.
static HSV led_color(uint8_t light, uint8_t share, bool inverted) {
    // Inversé : au repos la couleur principale, l'onde y creuse du noir. Plus
    // elle est chaude, plus ce creux se remplit de la 2e couleur.
    if (inverted) {
        uint8_t glow = scale_exact(light, share);
        light        = 255 - light + glow;
        share        = light ? glow * 255 / light : 0;
    }

    HSV color = color_between(share);
    color.v   = scale_exact(light, color.v);
    return color;
}

// ------------------------------------------------------------------- rendu

// QMK découpe chaque image en plusieurs appels, le premier avec iter == 0.
bool ripple_render(effect_params_t *params, bool heat, bool inverted) {
    RGB_MATRIX_USE_LIMITS(led_min, led_max);
    if (params->iter == 0) {
        waves_begin_frame();
        if (heat) heat_begin_frame();
    }

    for (uint8_t i = led_min; i < led_max; i++) {
        RGB_MATRIX_TEST_LED_FLAGS();

        bool    at_rest;
        uint8_t light = waves_light(i, &at_rest);
        uint8_t share = heat ? heat_update(i, at_rest) : 0;
        RGB     rgb   = hsv_to_rgb(led_color(light, share, inverted));
        rgb_matrix_set_color(i, rgb.r, rgb.g, rgb.b);
    }
    return rgb_matrix_check_finished_leds(led_max);
}
