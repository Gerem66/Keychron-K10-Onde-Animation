// Dans cet ordre : ripple_is_effect() et les numéros annoncés à VIA en dépendent.
RGB_MATRIX_EFFECT(RIPPLE)
RGB_MATRIX_EFFECT(RIPPLE_HEAT)
RGB_MATRIX_EFFECT(RIPPLE_INVERTED)
RGB_MATRIX_EFFECT(RIPPLE_HEAT_INVERTED)

#ifdef RGB_MATRIX_CUSTOM_EFFECT_IMPLS
#    include "ripple/ripple.h"

static bool RIPPLE(effect_params_t *params) {
    return ripple_render(params, false, false);
}

static bool RIPPLE_HEAT(effect_params_t *params) {
    return ripple_render(params, true, false);
}

static bool RIPPLE_INVERTED(effect_params_t *params) {
    return ripple_render(params, false, true);
}

static bool RIPPLE_HEAT_INVERTED(effect_params_t *params) {
    return ripple_render(params, true, true);
}
#endif
