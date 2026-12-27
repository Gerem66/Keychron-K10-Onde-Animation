// SPDX-License-Identifier: GPL-2.0-or-later

#include "waves.h"
#include "maths.h"
#include "settings.h"
#include "lib/lib8tion/lib8tion.h"

// Distances en unités QMK : une touche fait environ 10 de large et 13 de haut.
#define MAX_WAVES 64        // ondes simultanées, la plus ancienne est recyclée au-delà
#define RADIUS_MIN 20       // amplitude 0 : les touches voisines
#define RADIUS_MAX 320      // amplitude 255 : tout le clavier, même depuis un coin
#define EDGE_MIN 10         // largeur minimale du fondu en bordure de portée
#define FRONT_WIDTH 8       // montée juste devant l'onde, pour un déplacement fluide
#define TROUGH_MAX 80       // largeur maximale du creux devant l'onde
#define TAIL_LENGTH 220     // longueur minimale du fondu
#define FADE_EXTRA_MAX 5000 // allongement maximal du fondu, en ms
#define FADE_EASE 90        // courbe du fondu : 0 = linéaire, 255 = départ et fin très doux
#define RATE_MIN 20         // vitesse 0 ; plus petit = plus lent
#define RATE_MAX 255        // vitesse 255
#define MAX_TRAVEL_MS 15000 // au-delà, un trajet est forcément terminé

// Un appui, suivi jusqu'à la fin de son onde.
typedef struct {
    uint32_t pressed_at;
    uint32_t released_at;
    uint16_t reach; // la plus grande limite atteinte, voir wave_t
    uint8_t  led;
    bool     held;
    bool     alive;
    uint8_t  dist[RGB_MATRIX_LED_COUNT]; // calculées une fois, à l'appui
} hit_t;

// Une onde telle qu'elle est pendant une image.
typedef struct {
    const uint8_t *dist;
    uint16_t       reach;        // limite atteinte par l'avant de l'onde, montée comprise
    uint16_t       reach_before; // la même à l'image précédente, 0 si l'onde est neuve
    uint16_t       back;         // limite atteinte par le début du fondu, 0 s'il attend
} wave_t;

static hit_t hits[MAX_WAVES];

// Image en cours. Les ondes vont de la plus récente à la plus ancienne.
static wave_t   waves[MAX_WAVES];
static uint8_t  wave_count;
static uint16_t radius; // portée
static uint16_t edge;   // largeur du fondu en bordure de portée
static uint16_t tail;   // longueur du fondu derrière l'onde
static uint16_t trough; // largeur du creux devant l'onde

// ------------------------------------------------------------------ appuis

// Un emplacement libre, sinon la plus ancienne onde dont la touche est relâchée.
static hit_t *pick_slot(void) {
    hit_t *oldest = NULL;
    for (uint8_t i = 0; i < MAX_WAVES; i++) {
        hit_t *hit = &hits[i];
        if (!hit->alive) return hit;
        if (hit->held) continue;
        if (!oldest || timer_elapsed32(hit->pressed_at) > timer_elapsed32(oldest->pressed_at)) oldest = hit;
    }
    return oldest ? oldest : &hits[0];
}

void waves_press(uint8_t led) {
    hit_t      *hit    = pick_slot();
    led_point_t center = g_led_config.point[led];

    hit->pressed_at = timer_read32();
    hit->reach      = 0;
    hit->led        = led;
    hit->held       = true;
    hit->alive      = true;
    for (uint8_t i = 0; i < RGB_MATRIX_LED_COUNT; i++) {
        int16_t dx   = g_led_config.point[i].x - center.x;
        int16_t dy   = g_led_config.point[i].y - center.y;
        hit->dist[i] = sqrt16(dx * dx + dy * dy);
    }
}

void waves_release(uint8_t led) {
    for (uint8_t i = 0; i < MAX_WAVES; i++) {
        if (!hits[i].held || hits[i].led != led) continue;
        hits[i].held        = false;
        hits[i].released_at = timer_read32();
    }
}

// ----------------------------------------------------------- début d'image

static uint16_t travel(uint32_t elapsed, uint16_t rate) {
    return MIN(elapsed, MAX_TRAVEL_MS) * rate >> 8;
}

// Ajoute l'onde d'un appui à l'image, ou la termine si son fondu a quitté la portée.
static void add_wave(hit_t *hit, uint16_t rate) {
    uint32_t age  = timer_elapsed32(hit->pressed_at);
    uint32_t wait = 0; // attente avant le début du fondu
    if (ripple_settings.hold) wait = hit->held ? age : hit->released_at - hit->pressed_at;

    uint16_t reach = travel(age, rate) + FRONT_WIDTH;
    uint16_t back  = age > wait ? travel(age - wait, rate) : 0;
    if (back >= radius + tail) {
        hit->alive = false;
        return;
    }

    uint8_t rank = wave_count++;
    for (; rank && waves[rank - 1].reach > reach; rank--) waves[rank] = waves[rank - 1];

    // MIN et MAX : le front recule si la vitesse baisse en cours de route.
    waves[rank] = (wave_t){.dist = hit->dist, .reach = reach, .reach_before = MIN(hit->reach, reach), .back = back};
    hit->reach  = MAX(hit->reach, reach);
}

void waves_begin_frame(void) {
    uint16_t rate = RATE_MIN + (uint16_t)rgb_matrix_get_speed() * (RATE_MAX - RATE_MIN) / 255;

    radius = slider(ripple_settings.amplitude, RADIUS_MIN, RADIUS_MAX);
    edge   = MAX(radius / 4, EDGE_MIN);
    tail   = TAIL_LENGTH + travel(slider(ripple_settings.fade, 0, FADE_EXTRA_MAX), rate);
    trough = slider(ripple_settings.trough, 0, TROUGH_MAX);

    wave_count = 0;
    for (uint8_t i = 0; i < MAX_WAVES; i++) {
        if (hits[i].alive) add_wave(&hits[i], rate);
    }
}

// ---------------------------------------------------- effet d'une onde sur une LED

// Montée du front : de 0 à FRONT_WIDTH.
static uint8_t rise(uint16_t reach, uint8_t dist) {
    return reach > dist ? MIN(reach - dist, FRONT_WIDTH) : 0;
}

// Atténuation (0 à 255) en bordure de portée.
static uint8_t falloff(uint8_t dist) {
    uint16_t margin = radius - dist;
    return margin < edge ? margin * 255 / edge : 255;
}

// Force de l'onde (0 à 255).
static uint8_t wave_strength(const wave_t *wave, uint8_t led) {
    uint8_t dist = wave->dist[led];
    if (dist >= radius || dist >= wave->reach) return 0;

    uint8_t pulse = rise(wave->reach, dist) * 255 / FRONT_WIDTH;
    if (wave->back > dist) {
        uint16_t behind = wave->back - dist;
        if (behind >= tail) return 0;
        uint8_t progress = behind * 255 / tail;
        pulse            = 255 - blend(progress, ease8InOutCubic(progress), FADE_EASE);
    }
    return scale_exact(pulse, falloff(dist));
}

// Profondeur du creux (0 à 255) : il se creuse à l'approche du front, puis se referme
// pendant que l'onde rallume la LED.
static uint8_t wave_trough(const wave_t *wave, uint8_t led) {
    uint8_t dist = wave->dist[led];
    if (!trough || dist >= radius || dist >= wave->reach + trough) return 0;

    uint8_t depth;
    if (dist < wave->reach) {
        depth = 255 - rise(wave->reach, dist) * 255 / FRONT_WIDTH;
    } else {
        uint16_t margin = wave->reach + trough - dist;
        depth           = MIN(2 * margin, trough) * 255 / trough;
    }
    return scale_exact(depth, falloff(dist));
}

// ------------------------------------------------- toutes les ondes sur une LED

// Les ondes se superposent, la plus récente au-dessus : chacune prend une part de ce
// qui reste visible, puis son creux cache les plus anciennes.
uint8_t waves_light(uint8_t led, bool *at_rest) {
    uint8_t light   = 0;
    uint8_t visible = 255;
    for (uint8_t w = 0; w < wave_count && visible; w++) {
        uint8_t beneath = scale_exact(visible, 255 - wave_strength(&waves[w], led));
        light += visible - beneath;
        visible = scale_exact(beneath, 255 - wave_trough(&waves[w], led));
    }
    *at_rest = visible == 255;
    return light;
}

// Le dépôt suit la montée du front : chaleur et lumière arrivent ensemble.
uint32_t waves_deposit(uint8_t led, uint16_t amount, uint8_t focus) {
    uint32_t total = 0;
    for (uint8_t w = 0; w < wave_count; w++) {
        const wave_t *wave = &waves[w];
        uint8_t       dist = wave->dist[led];
        if (dist >= radius || dist >= wave->reach) continue;

        uint8_t climb = rise(wave->reach, dist) - rise(wave->reach_before, dist);
        if (climb) total += (uint32_t)climb * (amount / FRONT_WIDTH) * falloff(dist) / (255 + dist * focus);
    }
    return total;
}
