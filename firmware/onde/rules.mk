VIA_ENABLE = yes
RGB_MATRIX_CUSTOM_USER = yes
SRC += ripple/ripple.c ripple/waves.c ripple/heat.c ripple/settings.c ripple/via_channel.c

# Le même code sert aux deux variantes, compilées sous deux noms : voir k10/compilation.py.
ifeq ($(strip $(KEYMAP)), onde_minimal)
    OPT_DEFS += -DONDE_MINIMAL
endif
