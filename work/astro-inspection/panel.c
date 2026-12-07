#include <linux/fb.h>
#include <fcntl.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <stdint.h>
#include <string.h>
#include <unistd.h>

static uint32_t mask(struct fb_bitfield f) {
    return f.length && f.length < 32 && f.offset < 32 ? ((1u << f.length)-1u) << f.offset : 0;
}
int main(void) {
    int fd=open("/dev/fb0",O_RDWR);
    struct fb_var_screeninfo v;
    struct fb_fix_screeninfo f;
    if(fd<0 || ioctl(fd,FBIOGET_VSCREENINFO,&v) || ioctl(fd,FBIOGET_FSCREENINFO,&f)) return 1;
    unsigned bytes=v.bits_per_pixel/8;
    if ((bytes!=2 && bytes!=3 && bytes!=4) || bytes*8!=v.bits_per_pixel || !v.yres || !v.xres ||
        ((uint64_t)v.xoffset+v.xres)*bytes>f.line_length ||
        ((uint64_t)v.yoffset+v.yres)*f.line_length>f.smem_len) return 2;
    unsigned char *p=mmap(0,f.smem_len,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
    if(p==MAP_FAILED) return 3;
    ioctl(fd,FBIOBLANK,FB_BLANK_UNBLANK);
    uint32_t colors[]={mask(v.red),mask(v.green),mask(v.blue)};
    for(unsigned y=0;y<v.yres;y++) {
        uint32_t c=colors[(uint64_t)y*3/v.yres]|mask(v.transp);
        for(unsigned x=0;x<v.xres;x++)
            memcpy(p+(uint64_t)(v.yoffset+y)*f.line_length+(v.xoffset+x)*bytes,&c,bytes);
    }
    v.activate=FB_ACTIVATE_VBL;
    ioctl(fd,FBIOPAN_DISPLAY,&v);
    return 0;
}
