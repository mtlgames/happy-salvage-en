.psx
.open "SLPS_028.21", 0x8000F800

; SELECT_WINDOW once divided the longest byte length by two.
; Use a centered 17-cell field + one cell for the cursor instead.
.org 0x8003378c
    addiu a3,zero,17

; Item names overwrite a buffer prefilled with eight SJIS spaces.
; An odd byte count exposed a lone 0x40 (newline) and a 17-byte
; name overwrote the original NUL. Terminate at the actual length.
.org 0x8002f898
    beqz a0,finishItem

; Keep the stock canvas clear, LF/@ handling, row count and GPU upload.
; s0 = string, s1 = pixel x, s2 = row. An ASCII ! is printable.
.org 0x8002c5e0
    nop
.org 0x8002c600
    j glyph
    sltiu t0,v1,128

; Replace two unused text helpers. Japanese and ASCII bitmaps both
; use eleven MSB-first pairs of bytes. English adds an advance byte.
.org 0x8002c32c
.area 0x1ac
glyph:
    bnez t0,latin
    addiu a1,zero,22
    jal 0x8002c6a0
    nop
    addiu s0,s0,2
    b draw
    addiu t8,zero,12
latin:
    lui t0,0x800c
    lw v0,-0x1040(t0)
    sll t0,v1,1
    addu t0,t0,v1
    sll t0,t0,3
    lui t1,1
    addu v0,v0,t1
    addu v0,v0,t0
    addiu v0,v0,0x1e00
    lbu t8,22(v0)
    addiu s0,s0,1
draw:
    beqz t8,0x8002c638
    nop
    addiu t0,zero,2880
    multu s2,t0
    addu t7,s1,t8
    sltiu t0,t7,361
    beqz t0,0x8002c638
    lui t1,0x800c
    addiu t1,t1,-0xdd8
    xori t6,s4,1
    sltu t6,zero,t6
    addiu t6,t6,1
    mflo t0
    addu t1,t1,t0
    addiu t9,v0,22
row:
    lbu t0,0(v0)
    lbu t2,1(v0)
    sll t0,t0,8
    or t0,t0,t2
    move t2,s1
pixel:
    andi t3,t0,0x8000
    beqz t3,skip
    srl t4,t2,1
    addu t4,t4,t1
    lbu t5,0(t4)
    andi t3,t2,1
    sll t3,t3,2
    sllv t3,t6,t3
    or t5,t5,t3
    sb t5,0(t4)
skip:
    addiu t2,t2,1
    bne t2,t7,pixel
    sll t0,t0,1
    addiu v0,v0,2
    bne v0,t9,row
    addiu t1,t1,180
    j 0x8002c638
    move s1,t7
finishItem:
    addu a1,a1,a2
    j 0x8002f8bc
    sb zero,0(a1)
.endarea
.close
