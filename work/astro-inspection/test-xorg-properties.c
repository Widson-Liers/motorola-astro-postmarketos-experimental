/* Compile beside the patched driver source with its Meson include flags. */
#include "drmmode_display.c"

static unsigned writes;

int
drmModeConnectorSetProperty(int fd, uint32_t connector, uint32_t property,
                            uint64_t value)
{
    if (connector != 12 || property != 27 || value != 42)
        abort();
    writes++;
    return 0;
}

const char *
NameForAtom(Atom atom)
{
    return NULL;
}

void
xf86DrvMsg(int screen, MessageType type, const char *format, ...)
{
    abort();
}

int
main(void)
{
    Atom atom = 95;
    uint32_t data = 42;
    drmModePropertyRes range = { .prop_id = 27, .flags = DRM_MODE_PROP_RANGE };
    drmmode_prop_rec props[2] = { { 0 }, { .mode_prop = &range, .atoms = &atom } };
    drmmode_rec drm = { 0 };
    drmmode_output_private_rec display = {
        .drmmode = &drm, .output_id = 12, .num_props = 2, .props = props
    };
    xf86OutputRec output = { .driver_private = &display };
    RRPropertyValueRec value = {
        .type = XA_INTEGER, .format = 32, .size = 1, .data = &data
    };
    if (!drmmode_output_set_property(&output, atom + 1, &value) || writes)
        return 1;
    if (!drmmode_output_set_property(&output, atom, &value) || writes != 1)
        return 2;
    value.format = 8;
    if (drmmode_output_set_property(&output, atom, &value) || writes != 1)
        return 3;
    puts("PASS: missing atoms skipped, valid property written, invalid format rejected");
    return 0;
}
