#include <drm/drm.h>
#include <drm/drm_mode.h>
#include <drm/drm_fourcc.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>

#define PTR(x) ((uintptr_t)(x))
static int draw(int fd) {
    struct drm_mode_card_res r={0};
    uint32_t cons[32], crtcs[32];
    if(ioctl(fd, DRM_IOCTL_MODE_GETRESOURCES,&r) || r.count_connectors>32 || r.count_crtcs>32) return 1;
    r.connector_id_ptr=PTR(cons); r.crtc_id_ptr=PTR(crtcs);
    r.count_connectors=32; r.count_crtcs=32;
    r.count_encoders=0; r.count_fbs=0;
    if(ioctl(fd, DRM_IOCTL_MODE_GETRESOURCES,&r) || r.count_connectors>32 || r.count_crtcs>32) return 1;
    for(unsigned i=0;i<r.count_connectors;i++){
        struct drm_mode_get_connector c={.connector_id=cons[i]};
        struct drm_mode_modeinfo modes[128];
        uint32_t encs[32];
        if(ioctl(fd,DRM_IOCTL_MODE_GETCONNECTOR,&c) || c.connection!=1 ||
           c.connector_type!=DRM_MODE_CONNECTOR_DSI || !c.count_modes || c.count_modes>128 || c.count_encoders>32) continue;
        c.modes_ptr=PTR(modes); c.encoders_ptr=PTR(encs); c.count_props=0;
        c.count_modes=128; c.count_encoders=32;
        if(ioctl(fd,DRM_IOCTL_MODE_GETCONNECTOR,&c) || !c.count_modes || c.count_modes>128 || c.count_encoders>32) continue;
        struct drm_mode_modeinfo mode=modes[0];
        for(unsigned j=0;j<c.count_modes;j++) if(modes[j].type & DRM_MODE_TYPE_PREFERRED){mode=modes[j];break;}
        uint32_t crtc=0;
        for(unsigned j=0;j<=c.count_encoders && !crtc;j++){
            struct drm_mode_get_encoder e={.encoder_id=j ? encs[j-1] : c.encoder_id};
            if(!e.encoder_id) continue;
            if(ioctl(fd,DRM_IOCTL_MODE_GETENCODER,&e)) continue;
            crtc=e.crtc_id;
            for(unsigned k=0;!crtc && k<r.count_crtcs;k++) if(e.possible_crtcs & (1u<<k)) crtc=crtcs[k];
        }
        /* An inactive output may have no encoder route yet. SETCRTC
         * validates each candidate against this specific DSI connector. */
        if(!crtc && !r.count_crtcs) return 2;
        struct drm_mode_create_dumb b={.width=mode.hdisplay,.height=mode.vdisplay,.bpp=32};
        if(ioctl(fd,DRM_IOCTL_MODE_CREATE_DUMB,&b)) return 3;
        struct drm_mode_fb_cmd2 fb={.width=b.width,.height=b.height,.pitches={b.pitch},.handles={b.handle}};
        const uint32_t formats[]={DRM_FORMAT_XRGB8888,DRM_FORMAT_ARGB8888,DRM_FORMAT_XBGR8888,DRM_FORMAT_ABGR8888};
        for(unsigned n=0;n<sizeof(formats)/sizeof(formats[0]);n++){
            fb.pixel_format=formats[n];
            if(!ioctl(fd,DRM_IOCTL_MODE_ADDFB2,&fb)) break;
        }
        if(!fb.fb_id) return 4;
        struct drm_mode_map_dumb map={.handle=b.handle};
        if((uint64_t)b.pitch*b.height>b.size || b.pitch<(uint64_t)b.width*4) return 5;
        char *p=MAP_FAILED;
        if(!ioctl(fd,DRM_IOCTL_MODE_MAP_DUMB,&map)) p=mmap(0,b.size,PROT_READ|PROT_WRITE,MAP_SHARED,fd,map.offset);
        if(p==MAP_FAILED){
            struct drm_prime_handle prime={.handle=b.handle,.flags=DRM_CLOEXEC|DRM_RDWR};
            if(ioctl(fd,DRM_IOCTL_PRIME_HANDLE_TO_FD,&prime)) return 5;
            p=mmap(0,b.size,PROT_READ|PROT_WRITE,MAP_SHARED,prime.fd,0);
            close(prime.fd);
            if(p==MAP_FAILED) return 6;
        }
        const uint32_t colors[]={0xffff2020,0xff20ff20,0xff2020ff};
        for(unsigned y=0;y<b.height;y++){
            uint32_t *row=(uint32_t*)(p+(size_t)y*b.pitch);
            for(unsigned x=0;x<b.width;x++) row[x]=colors[3*y/b.height];
        }
        struct drm_mode_crtc s={.crtc_id=crtc,.fb_id=fb.fb_id,.set_connectors_ptr=PTR(&cons[i]),.count_connectors=1,.mode_valid=1,.mode=mode};
        int applied=crtc && ioctl(fd,DRM_IOCTL_MODE_SETCRTC,&s)==0;
        for(unsigned k=0;!applied && k<r.count_crtcs;k++){
            if(!crtcs[k] || crtcs[k]==crtc) continue;
            s.crtc_id=crtcs[k];
            applied=ioctl(fd,DRM_IOCTL_MODE_SETCRTC,&s)==0;
        }
        if(!applied) return 7;
        close(open("/dev/kms-active",O_CREAT|O_WRONLY,0600));
        sleep(50);
        return 0;
    }
    return 1;
}
int main(void){
    int stage=1;
    for(int i=0;i<8;i++){
        char name[32]; snprintf(name,sizeof name,"/dev/card%d",i);
        int fd=open(name,O_RDWR); if(fd<0) continue;
        int ret=draw(fd);
        for(unsigned attempt=0;ret==2 && attempt<10;attempt++){
            sleep(1);
            ret=draw(fd);
        }
        close(fd); if(!ret) return 0;
        if(ret>stage) stage=ret;
    }
    return stage;
}
