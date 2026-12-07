.global _start
.text
_start:
    adr x0, delay
    mov x1, xzr
    mov x8, #101
    svc #0
    ldr w0, =0xfee1dead
    ldr w1, =0x28121969
    ldr w2, =0xa1b2c3d4
    adr x3, mode
    mov x8, #142
    svc #0
    // If the kernel declines the request, let its PID 1 failure be visible.
    mov x0, #1
    mov x8, #93
    svc #0
.balign 8
delay: .quad 20, 0
mode: .asciz "bootloader"
