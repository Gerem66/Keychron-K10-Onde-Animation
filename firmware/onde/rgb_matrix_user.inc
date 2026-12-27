RGB_MATRIX_EFFECT(RIPPLE)
RGB_MATRIX_EFFECT(RIPPLE_HEAT)

#ifdef RGB_MATRIX_CUSTOM_EFFECT_IMPLS
#    include "ripple/ripple.h"

static bool RIPPLE(effect_params_t *params) {
    return ripple_render(params, false);
}

static bool RIPPLE_HEAT(effect_params_t *params) {
    return ripple_render(params, true);
}
#endif
