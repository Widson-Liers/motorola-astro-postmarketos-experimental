#include <fcntl.h>
#include <linux/fb.h>
#include <stdint.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>

extern int gr_init(void) __asm__("_Z7gr_initv");
extern void gr_flip(void) __asm__("_Z7gr_flipv");
extern void gr_blank(_Bool blank) __asm__("_Z11gr_fb_blankb");
struct draw_surface {
    int width, height, pitch, pixel_bytes;
    unsigned char *data;
};
extern struct draw_surface *gr_draw;
static int display_desktop(void) {
    const size_t size = 720 * 1600 * 4;
    int fd = open("/tmp/pmos-session/root/run/portrait.rgb", O_RDONLY);
    if (fd < 0) return 1;
    unsigned char *src = mmap(0, size, PROT_READ, MAP_SHARED, fd, 0);
    if (src == MAP_FAILED || gr_init() < 0) return 3;
    gr_blank(0);
    int light = open("/sys/class/backlight/panel0-backlight/brightness", O_WRONLY);
    if (light >= 0) { if (write(light, "1024", 4) != 4) { close(light); return 5; } close(light); }
    for (;;) {
        struct draw_surface *s = gr_draw;
        if (!s || !s->data || s->pixel_bytes != 4 || s->width != 720 || s->height != 1600 ||
            s->pitch < s->width * 4) return 4;
        for (int y = 0; y < s->height; y++) {
            uint32_t *in = (uint32_t *)(src + y * 720 * 4);
            uint32_t *out = (uint32_t *)(s->data + y * s->pitch);
            for (int x = 0; x < s->width; x++) {
                uint32_t pixel = in[x];
                unsigned r = (pixel >> 16) & 255, g = (pixel >> 8) & 255, b = (pixel >> 0) & 255;
                out[x] = 0xff000000u | (b << 16) | (g << 8) | r;
            }
        }
        gr_flip();
        usleep(80000);
    }
}
void entry(void) { _exit(display_desktop()); }
