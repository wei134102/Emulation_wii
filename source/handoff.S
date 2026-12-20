/* Leaf trampoline executed from MEM2. No stack or runtime calls while overwriting MEM1. */
.text
.balign 32
.global handoff_begin
.global handoff_end
handoff_begin:
    mr 6,3
    mr 7,4
    mr 8,5
    lwz 20,0(6)
    lwz 9,4(6)
    lwz 10,8(6)
    cmpwi 10,0
    beq .Lsections
    add 12,9,10
    mr 11,9
    li 0,0
.Lzero:
    stb 0,0(11)
    addi 11,11,1
    cmplw 11,12
    blt .Lzero
    bl .Lcache
.Lsections:
    lwz 14,12(6)
    addi 15,6,16
.Lnext:
    cmpwi 14,0
    beq .Largs
    lwz 10,0(15)
    lwz 9,4(15)
    lwz 11,8(15)
    add 10,7,10
    add 12,9,11
    mr 11,9
.Lcopy:
    lbz 0,0(10)
    stb 0,0(11)
    addi 10,10,1
    addi 11,11,1
    cmplw 11,12
    blt .Lcopy
    bl .Lcache
    addi 15,15,12
    addi 14,14,-1
    b .Lnext
.Largs:
    # _arg tag is at entry+4; the writable __argv starts one word later.
    addi 9,20,8
    addi 12,9,24
    mr 11,9
.Largcopy:
    lwz 0,0(8)
    stw 0,0(11)
    addi 8,8,4
    addi 11,11,4
    cmplw 11,12
    blt .Largcopy
    bl .Lcache
    mtctr 20
    bctr
.Lcache:
    rlwinm 9,9,0,0,26
.Lline:
    dcbst 0,9
    sync
    icbi 0,9
    addi 9,9,32
    cmplw 9,12
    blt .Lline
    sync
    isync
    blr
handoff_end:
