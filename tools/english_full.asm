; What the English script needs beyond the glyph renderer (tools/english.asm). Not in the marker build.
.psx
.open "SLPS_028.21", 0x8000F800

; Item names: return a row of the table behind the font (tools/insert.py), v0 = item id.
; The 18-byte name field has the item's stats behind it and cannot grow.
.org 0x8002f808
    lui t0,0x800c
    lw t0,-0x1040(t0)
    sll v0,v0,5
    lui t1,1
    ori t1,t1,0x3000
    addu t0,t0,t1
    lw ra,0x10(sp)
    addu v0,v0,t0
    jr ra
    addiu sp,sp,0x18

; Windows that show a full item or tool name: one or two 12 px cells wider.
.org 0x80028b10
    addiu a3,zero,13    ; shop stock list
.org 0x80028e24
    addiu a3,zero,12    ; purchase confirmation, three call sites
.org 0x800297b4
    addiu a3,zero,12
.org 0x80029af0
    addiu a3,zero,12
.org 0x80060a5c
    addiu a1,zero,156   ; diving: both windows 8 px left, for 12 cells that pass x 320 shrink the window to 130 px
.org 0x80060a64
    addiu a3,zero,12    ; diving: ability window
.org 0x80060a7c
    addiu a1,zero,156
.org 0x80060a84
    addiu a3,zero,12    ; diving: tool name window
.close
