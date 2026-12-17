; =============================================================================
; Character select (its own display) and arena select (the fight display).
;
; Select display: Mode 1, BG2 backdrop (two player panels, grid wells), BG1 the
; 6 x 2 portrait grid, BG3 text (the menu's text buffer, scrBuf), OBJ the two
; fighters - drawn by the Super FX exactly as in a fight - and the cursor frames.
; The fighters stand in their panels: lifted (fY) and spaced (fX) so the fight
; camera puts their feet on the panels' floor discs.
;
; Each player has a cursor (selCur), a lock (selDone) and a hidden flag (selHide:
; the cursor is on a fighter not built yet, so there is no model to show).  Both
; pads are read every tick; neither touches the other's state.  Practice: once
; player 1 is locked, the same pad picks the dummy.  Tournament: the CPU's pick
; follows player 1's (oppChar), and the match starts in a random arena.  2 player
; and practice go on to the arena select: the old select view (the fighters in
; the arena), with left / right choosing the arena.
; All routines A16 / I16 unless noted.
; =============================================================================
.include "select.inc"
.import sel_bg1_tiles, sel_bg2_tiles, sel_bg1_map, sel_bg2_map, sel_pal, sel_obj, sel_objpal, sel_pulse
.import selInfo, selChar, charSlot, sel_vwf

SEL_LIFT  = 97          ; hu: feet from FEET_Y (fight floor) up to SEL_FEET_Y
SEL_X     = 82          ; hu either side of the centre: the panels' centres
SEL_WAIT  = 45          ; ticks from both locked in to the next screen
CUR_T1    = 448         ; OBJ tiles of the cursor frames (tools/select_art.py)
CUR_T2    = 452
CUR_TC    = 456
ATTR_W    = $2000       ; BG3 text: white
ATTR_P1   = $2400       ;           player 1 red
ATTR_P2   = $2800       ;           player 2 blue
ATTR_G    = $2C00       ;           gold

; ---------------------------------------------------------------- display
enterSelectDisplay:
        .a16
        jsr     dispOff
        MA8
        jsr     initHardware
        jsr     loadGraphics            ; font, OBJ tiles, registers: the fight's
        lda     #$80
        sta     VMAIN
        VDMA    sel_bg1_tiles, $0000, SEL_BG1_NT * 32
        VDMA    sel_bg2_tiles, $1000, SEL_BG2_NT * 32
        VDMA    sel_bg1_map, $3000, 32 * 32 * 2      ; (all 32 rows: the scroll shows the last ones at the top)
        VDMA    sel_bg2_map, $3800, 32 * 28 * 2
        VDMA    sel_obj, $7C00, 64 * 32
        stz     CGADD                   ; text, portraits, backdrop
        ldx     #$2200
        stx     DMAP0
        ldx     #.loword(sel_pal)
        stx     A1T0L
        lda     #^sel_pal
        sta     A1B0
        ldx     #256
        stx     DAS0L
        lda     #$01
        sta     MDMAEN
        lda     #$C0                    ; OBJ palettes 4 and 5: cursors
        sta     CGADD
        ldx     #.loword(sel_objpal)
        stx     A1T0L
        lda     #^sel_objpal
        sta     A1B0
        ldx     #64
        stx     DAS0L
        lda     #$01
        sta     MDMAEN
        lda     #$30                    ; BG1 map $3000, BG2 map $3800, both 32 x 32
        sta     BG1SC
        lda     #$38
        sta     BG2SC
        lda     #$10                    ; BG1 tiles $0000, BG2 tiles $1000
        sta     BG12NBA
        stz     TS                      ; no colour math (no shadows here)
        stz     CGWSEL
        stz     CGADSUB
        stz     BG1HOFS
        stz     BG1HOFS
        stz     BG2HOFS
        stz     BG2HOFS
        lda     #$FF - SEL_BG1_DY       ; the portrait grid sits a few lines below its tile rows
        sta     BG1VOFS
        stz     BG1VOFS
        lda     #^selInfo
        sta     sp+2
        lda     #1
        sta     palDirty
        sta     shapeDirty
        stz     hudDirty
        MA16
        stz     panX
        stz     bandDirty
        stz     dispMode                ; (the fight display's NMI and render loop)
        lda     #1
        sta     selDisp
        ldx     #0                      ; no sprites left over from the fight (#32): every
:       lda     #224 << 8               ;  one parked below the screen, the high table clear
        sta     oamBuf,x
        inx
        inx
        inx
        inx
        cpx     #512
        bne     :-
:       stz     oamBuf,x
        inx
        inx
        cpx     #544
        bne     :-
        jsr     scrClear
        lda     selPhase
        cmp     #2
        bne     :+
        jsl     interVram               ; the tournament intermission's art
:       jsr     dispOn
        rts

; NMI (fight display, select screen): cursor colours, then the text layer, but only
; in a vblank without a fighter upload (the two together would overrun it)
selNmi:
        .a8
        lda     #$C2
        sta     CGADD
        ldx     #0
:       lda     selPC,x
        sta     CGDATA
        inx
        cpx     #4
        bne     :-
        lda     #$D2
        sta     CGADD
:       lda     selPC,x
        sta     CGDATA
        inx
        cpx     #8
        bne     :-
        lda     ntmp2
        ora     selBusy
        bne     @r
        lda     selVwf                  ; a panel's text strips (1.5 KB)
        beq     @map
        ldx     #0
        ldy     #$5000 + VWF_T0 * 8
        lsr     a
        bcs     :+
        ldx     #2
        ldy     #$5000 + (VWF_T0 + 16 * SEL_VWF_LINES) * 8
:       lda     selVwf
        and     vwfClr,x
        sta     selVwf
        lda     #$80
        sta     VMAIN
        sty     VMADDL
        ldy     #$1801
        sty     DMAP0
        rep     #$20
        lda     selVsrc,x
        clc
        adc     #.loword(sel_vwf)
        sta     A1T0L
        sep     #$20
        lda     #^sel_vwf
        sta     A1B0
        ldy     #16 * SEL_VWF_LINES * 16
        sty     DAS0L
        lda     #$01
        sta     MDMAEN
@map:   lda     scrDirty
        beq     @r
        stz     scrDirty
        lda     #$80
        sta     VMAIN
        ldx     #$5800
        stx     VMADDL
        ldx     #$1801
        stx     DMAP0
        ldx     #.loword(scrBuf)
        stx     A1T0L
        lda     #^scrBuf
        sta     A1B0
        ldx     #32 * 28 * 2
        stx     DAS0L
        lda     #$01
        sta     MDMAEN
@r:     rts
vwfClr: .byte $FE, 0, $FD, 0

; ---------------------------------------------------------------- entry
; from the main menu (goSel picks the opening fighters) or after a 2 player / practice match
toSelect:
        .a16
        lda     #SC_SELECT
        sta     scene
        stz     demo
        lda     #CTX_SELECT
        jsr     audioContext
        lda     gmode
        cmp     #GM_VS
        beq     :+
        lda     #0
:       sta     p2Human
        stz     selDone
        stz     selDone+2
        stz     selT
        stz     ladder
        stz     selPhase
        stz     selHide
        stz     selHide+2
        lda     gmode
        bne     :+
        jsr     oppChar                 ; tournament: the first opponent
        sta     fChar+2
:       ldx     #0
        jsr     selFromChar
        ldx     #2
        jsr     selFromChar
        MA8
        jsr     newRound
        MA16
        jsr     enterSelectDisplay
        jsr     selPlace
        jsr     selPulse
        jmp     selDraw

; X = slot: cursor on its fighter's grid cell
selFromChar:
        .a16
        lda     fChar,x
        and     #$00FF
        tay
        lda     charSlot,y
        and     #$00FF
        sta     selCur,x
        rts

; the fighters in their panels
selPlace:
        .a16
        lda     #.loword(-SEL_X)
        sta     fX
        lda     #SEL_X
        sta     fX+2
        lda     #SEL_LIFT
        sta     fY
        sta     fY+2
        stz     fZ
        stz     fZ+2
        rts

; ---------------------------------------------------------------- per tick
selectTick:
        .a16
        lda     selPhase
        beq     @sel
        cmp     #2
        bcs     :+
        jmp     arenaTick
:       jsl     interTick               ; (the tournament intermission)
        rts
@sel:   lda     selDone
        beq     @p1
        lda     selDone+2
        beq     @p1
        inc     selT                    ; both locked in: a moment of victory poses, then on
        lda     selT
        cmp     #SEL_WAIT
        bcc     @pulse
        jmp     selAdvance
@p1:    lda     gmode
        cmp     #GM_PRACT
        bne     :+
        lda     selDone                 ; practice: once your fighter is in, your pad picks the dummy
        beq     :+                      ; (before your own pick: the press that locks it is not reused)
        ldx     #2
        lda     padP
        jsr     selInput
        bra     @pulse
:       ldx     #0
        lda     padP
        jsr     selInput
        lda     scene
        cmp     #SC_SELECT
        bne     @r
        lda     selPhase
        bne     @r
        lda     gmode
        bne     :+
        jsr     selCpu                  ; tournament
        bra     @pulse
:       cmp     #GM_VS
        bne     @pulse
        ldx     #2                      ; 2 player: the second pad, on its own
        lda     padP+2
        jsr     selInput
@pulse: jmp     selPulse
@r:     rts

; tournament: the CPU's fighter follows player 1's choice; it is ready when they are
selCpu:
        .a16
        jsr     oppChar
        cmp     fChar+2
        beq     :+
        ldx     #2
        jsr     selSet
        ldx     #2
        jsr     selFromChar
        jsr     selDraw
:       lda     selDone
        cmp     selDone+2
        beq     :+
        sta     selDone+2
        ldx     #2
        lda     #AN_WIN
        jsr     setAnim
        jsr     selDraw
:       rts

; X = slot, A = newly pressed buttons (one press, one step: holding does not repeat)
selInput:
        .a16
        sta     tmp4
        lda     selDone,x
        beq     @browse
        lda     tmp4                    ; locked in: B takes it back
        and     #PAD_B
        beq     @r
        stz     selDone,x
        lda     #SFX_CONFIRM
        jsr     playSfx
        lda     #AN_IDLE
        jsr     setAnim
        jmp     selDraw
@r:     rts
@browse:
        lda     tmp4
        and     #PAD_B
        beq     @dir
        cpx     #0
        bne     :+
        lda     #SFX_CONFIRM            ; player 1: back to the main menu
        jsr     playSfx
        stz     mSel
        jmp     toMenu
:       lda     gmode                   ; practice dummy: back to your own pick
        cmp     #GM_PRACT
        bne     @dir
        stz     selDone
        ldx     #0
        lda     #AN_IDLE
        jsr     setAnim
        lda     #SFX_CONFIRM
        jsr     playSfx
        jmp     selDraw
@dir:   ; the grid wraps: left / right round a row, up / down between the rows
        lda     selCur,x
        sta     tmp5
        ldy     #0
:       cmp     #SEL_COLS
        bcc     :+
        sbc     #SEL_COLS
        iny
        bra     :-
:       sta     tmp6                    ; column
        sty     tmp7                    ; row
        lda     tmp4
        and     #PAD_RIGHT
        beq     :+
        inc     tmp6
:       lda     tmp4
        and     #PAD_LEFT
        beq     :+
        dec     tmp6
        bpl     :+
        lda     #SEL_COLS - 1
        sta     tmp6
:       lda     tmp6
        cmp     #SEL_COLS
        bcc     :+
        stz     tmp6
:       lda     tmp4
        and     #(PAD_UP | PAD_DOWN)
        beq     :+
        lda     tmp7
        eor     #1
        sta     tmp7
:       lda     tmp7
        beq     :+
        lda     #SEL_COLS
:       clc
        adc     tmp6
        cmp     tmp5
        beq     @conf
        sta     selCur,x
        phx
        lda     tmp4
        pha
        jsr     selShow                 ; (redraws the text: uses X and the temporaries)
        pla
        sta     tmp4
        plx
@conf:  lda     tmp4
        and     #(PAD_A | PAD_X | PAD_Y | PAD_START)
        beq     @done
        ldy     selCur,x
        lda     selChar,y
        and     #$00FF
        cmp     #$00FF
        bne     :+
        lda     #SFX_BLOCK              ; still to be built: can't be picked
        jmp     playSfx
:       lda     #SFX_CONFIRM
        jsr     playSfx
        lda     #1
        sta     selDone,x
        lda     #AN_WIN
        jsr     setAnim
        jmp     selDraw
@done:  rts

; X = slot: the cursor moved - show its fighter (or hide the preview for a locked slot)
selShow:
        .a16
        ldy     selCur,x
        lda     selChar,y
        and     #$00FF
        cmp     #$00FF
        bne     :+
        lda     #1
        sta     selHide,x
        lda     #SFX_SELECT
        jsr     playSfx
        jmp     selDraw
:       stz     selHide,x
        cmp     fChar,x
        bne     :+
        lda     #SFX_SELECT
        jsr     playSfx
        lda     #AN_IDLE
        jsr     setAnim
        jmp     selDraw
:       jsr     selSet                  ; (sound, palettes, shapes, idle)
        jmp     selDraw

; both locked in
selAdvance:
        .a16
        stz     selT
        lda     gmode
        bne     @arena
        jsr     rngStep                 ; tournament: a random arena, straight in
        lda     rng                     ; (the final bout will take the boss arena, once built)
        and     #$00FF
:       cmp     #NARENA
        bcc     :+
        sbc     #NARENA
        bra     :-
:       sta     arena
        jsr     enterFightDisplay
        stz     scene                   ; FIGHT!
        MA8
        jsr     newMatch
        MA16
        rts
@arena: lda     #1
        sta     selPhase
        jsr     enterFightDisplay
        MA8
        jsr     newRound                ; the fighters, idle in the arena
        MA16
        lda     #SFX_CONFIRM
        jsr     playSfx
        lda     #1
        sta     hudChg
        rts

; arena select (fight display): left / right picks the arena, A fights, B goes back
arenaTick:
        .a16
        lda     padP
        ldx     gmode
        cpx     #GM_VS
        bne     :+
        ora     padP+2                  ; either player
:       sta     tmp4
        and     #PAD_B
        beq     @lr
        lda     #SFX_CONFIRM
        jsr     playSfx
        stz     selPhase                ; back to the fighters: both unlocked
        stz     selDone
        stz     selDone+2
        MA8
        jsr     newRound
        MA16
        jsr     enterSelectDisplay
        jsr     selPlace
        lda     gmode
        cmp     #GM_PRACT
        bne     :+
        lda     #1                      ; practice: your fighter stays in, re-pick the dummy
        sta     selDone
        ldx     #0
        lda     #AN_WIN
        jsr     setAnim
:       jmp     selDraw
@lr:    lda     tmp4
        and     #(PAD_LEFT | PAD_RIGHT)
        beq     @go
        lda     tmp4
        and     #PAD_RIGHT
        beq     :+
        lda     arena
        inc     a
        cmp     #NARENA
        bcc     @set
        lda     #0
        bra     @set
:       lda     arena
        dec     a
        bpl     @set
        lda     #NARENA - 1
@set:   sta     arena
        jsr     dispOff                 ; the new arena's backdrop
        MA8
        jsr     loadStage
        jsr     setupHdma
        MA16
        jsr     dispOn
        lda     #SFX_SELECT
        jsr     playSfx
        lda     #1
        sta     hudChg
        rts
@go:    lda     tmp4
        and     #(PAD_A | PAD_X | PAD_Y | PAD_START)
        beq     :+
        lda     #SFX_CONFIRM
        jsr     playSfx
        stz     selPhase
        stz     scene                   ; FIGHT!
        MA8
        jsr     newMatch
        MA16
:       rts

; cursor colours: pulsing while browsing, steady once locked in
selPulse:
        .a16
        lda     frameCount
        lsr     a
        and     #$001F
        cmp     #16
        bcc     :+
        eor     #$001F
:       sta     tmp0
        ldx     #0
@s:     lda     tmp0
        ldy     selDone,x
        beq     :+
        lda     #15
:       asl     a
        asl     a
        asl     a                       ; level * 8
        sta     tmp1
        txa
        asl     a                       ; slot 0 -> bytes 0-3, slot 2 -> 4-7
        tay
        clc
        adc     tmp1
        phx
        tax
        lda     f:sel_pulse,x
        sta     selPC,y
        lda     f:sel_pulse+2,x
        sta     selPC+2,y
        plx
        inx
        inx
        cpx     #4
        bne     @s
        rts

; ---------------------------------------------------------------- cursor sprites
selSprites:
        .a16
        lda     selPhase
        cmp     #2
        bne     :+
        jsl     interSprites
        rts
:       ldx     #0
@c:     phx
        lda     selCur,x
        ldy     #0
:       cmp     #SEL_COLS
        bcc     :+
        sbc     #SEL_COLS
        iny
        bra     :-
:       sta     tmp0                    ; x = GRID_X + col * 24 - 4
        asl     a
        adc     tmp0
        asl     a
        asl     a
        asl     a
        clc
        adc     #SEL_GRID_X - 4
        sta     tmp0
        lda     #SEL_GRID_Y - 4
        cpy     #0
        beq     :+
        lda     #SEL_GRID_Y + SEL_CELL - 4
:       sta     tmp1
        lda     #CUR_T1 | (4 << 9) | $3000
        cpx     #0
        beq     :+
        lda     #CUR_T2 | (5 << 9) | $3000
        ldy     gmode
        bne     :+
        lda     #CUR_TC | (5 << 9) | $3000
:       sta     tmp2
        lda     #1
        sta     tmp3
        jsr     emitSpr
        plx
        inx
        inx
        cpx     #4
        bne     @c
        rts

; ---------------------------------------------------------------- text
; the whole text layer: title, both panels, both status corners
selDraw:
        .a16
        lda     #1
        sta     selBusy                 ; (the NMI must not upload a half-drawn layer)
        jsr     scrClear
        lda     #ATTR_G
        sta     scrAttr
        ldy     #.loword(stTitle)
        lda     gmode
        cmp     #GM_PRACT
        bne     :+
        lda     selDone
        beq     :+
        ldy     #.loword(stDummy)
:       lda     #1
        stz     tmp5
        ldx     #32
        stx     tmp6
        jsr     selStr
        ldx     #0
        jsr     selPanel
        ldx     #2
        jsr     selPanel
        ldx     #0
        jsr     selStatus
        ldx     #2
        jsr     selStatus
        stz     selBusy
        lda     #1
        sta     scrDirty
        rts

; X = slot: name, origin, style, weapon and biography of the fighter under its cursor
selPanel:
        .a16
        stx     tmp7
        lda     #0
        cpx     #0
        beq     :+
        lda     #16
:       sta     tmp5
        lda     #16
        sta     tmp6
        lda     selCur,x                ; record: 7 words
        asl     a
        sta     tmp4
        asl     a
        asl     a
        asl     a
        sec
        sbc     tmp4
        sta     tmp4                    ; slot * 14
        lda     #ATTR_P1
        ldx     tmp7
        beq     :+
        lda     #ATTR_P2
:       sta     scrAttr
        lda     #2
        ldy     #0
        jsr     selField                ; full name
        ldx     tmp7
        jsr     selVwfMap               ; origin, style, weapon, biography: variable-width strips
        ldx     tmp7
        lda     selHide,x
        beq     :+
        ldy     #.loword(stSoon)        ; not built yet: no model to show
        lda     #8
        jsr     selStr
:       ldx     tmp7
        rts

; X = slot (tmp7): the panel's info lines are pre-rendered variable-width text (tools/vwf.py),
; 16 tiles per line; point rows 15..20 at the panel's tiles and queue the slot's strips for the NMI
VWF_T0 = 64                             ; BG3 tiles: player 1 64..159, player 2 160..255
selVwfMap:
        .a16
        lda     selCur,x                ; source: slot * 1536
        xba
        asl     a
        asl     a
        sta     tmp0
        lsr     a
        clc
        adc     tmp0
        sta     selVsrc,x
        lda     #1
        cpx     #0
        beq     :+
        lda     #2
:       ora     selVwf
        sta     selVwf
        lda     #VWF_T0
        cpx     #0
        beq     :+
        lda     #VWF_T0 + 16 * SEL_VWF_LINES
:       sta     tmp1                    ; tile
        lda     #SEL_VWF_ROW * 32
        clc
        adc     tmp5
        asl     a
        tax                             ; scrBuf offset
        ldy     #0                      ; line
@ln:    lda     vwfAttr,y
        cmp     #$FFFF
        bne     :+
        lda     #ATTR_P1                ; the weapon line: the player's colour
        phx
        ldx     tmp7
        beq     @p1
        lda     #ATTR_P2
@p1:    plx
:       ora     tmp1
        sta     tmp2
        lda     #16
        sta     tmp3
:       lda     tmp2
        sta     f:scrBuf,x
        inc     tmp2
        inx
        inx
        dec     tmp3
        bne     :-
        lda     tmp1
        clc
        adc     #16
        sta     tmp1
        txa
        clc
        adc     #32                     ; next row (16 columns on)
        tax
        iny
        iny
        cpy     #SEL_VWF_LINES * 2
        bne     @ln
        rts
vwfAttr: .word ATTR_W, ATTR_G, $FFFF, ATTR_W, ATTR_W, ATTR_W

; A = row, Y = field offset in the slot's record (tmp4 = record offset)
selField:
        .a16
        pha
        tya
        clc
        adc     tmp4
        tax
        lda     f:selInfo,x
        tay
        pla
        ; fall through
; Y = text (selInfo's bank), A = row, tmp5 = first column, tmp6 = width: centred
selStr:
        .a16
        sta     tmp0
        sty     sp
        ldy     #0
:       lda     [sp],y
        and     #$00FF
        beq     :+
        iny
        bra     :-
:       tya
        eor     #$FFFF
        sec
        adc     tmp6
        lsr     a                       ; (width - length) / 2
        clc
        adc     tmp5
        sta     tmp1
        lda     tmp0
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        clc
        adc     tmp1
        asl     a
        tax
        ldy     #0
@lp:    lda     [sp],y
        and     #$00FF
        beq     @end
        sec
        sbc     #32
        ora     scrAttr
        sta     f:scrBuf,x
        inx
        inx
        iny
        bra     @lp
@end:   lda     #1
        sta     scrDirty
        rts

; X = slot: who is choosing, beside the grid, and whether they are in
selStatus:
        .a16
        stx     tmp7
        lda     #0
        cpx     #0
        beq     :+
        lda     #25
:       sta     tmp5
        lda     #7
        sta     tmp6
        lda     #ATTR_P1
        ldy     #.loword(st1P)
        cpx     #0
        beq     @lab
        lda     #ATTR_P2
        ldy     #.loword(st2P)
        ldx     gmode
        cpx     #GM_VS
        beq     @lab
        ldy     #.loword(stCPU)
        cpx     #GM_PRACT
        bne     @lab
        ldy     #.loword(stDum)
@lab:   sta     scrAttr
        lda     #22
        jsr     selStr
        ldx     tmp7
        lda     selDone,x
        beq     @ch
        lda     #ATTR_G
        sta     scrAttr
        ldy     #.loword(stReady)
        lda     #24
        jsr     selStr
        ldx     tmp7                    ; anyone but the CPU can take it back
        bne     :+
        lda     gmode
        cmp     #GM_PRACT
        bne     @back
        lda     selDone+2               ; practice: B undoes the dummy first
        bne     @done
        bra     @back
:       lda     gmode
        beq     @done
@back:  lda     #ATTR_W
        sta     scrAttr
        ldy     #.loword(stBack)
        lda     #26
        jsr     selStr
        bra     @done
@ch:    lda     #ATTR_W
        sta     scrAttr
        cpx     #0
        beq     @pick
        lda     gmode
        beq     @done                   ; the CPU: nothing to say until you choose
        cmp     #GM_PRACT
        bne     @pick
        lda     selDone                 ; the dummy waits for your own pick
        beq     @done
@pick:  ldy     #.loword(stChoose)
        lda     #24
        jsr     selStr
@done:  ldx     tmp7
        rts

; ---------------------------------------------------------------- arena select HUD (hudCompose)
arenaHud:
        .a16
        ldy     #.loword(txtArenaT)
        lda     #0
        jsr     hudCenter
        lda     fChar
        ldx     #(64 + 1 * 2)
        jsr     hudName
        lda     fChar+2
        ldx     #(64 + 24 * 2)
        jsr     hudName
        lda     arena
        asl     a
        tax
        ldy     arenaNames,x
        lda     #2
        jsr     hudCenter
        lda     #('<' - 32) | ATTR_G
        sta     hudBuf + (128 + 8 * 2)
        lda     #('>' - 32) | ATTR_G
        sta     hudBuf + (128 + 23 * 2)
        ldy     #.loword(txtArenaH)
        lda     #3
        jmp     hudCenter

.segment "RODATA"
txtArenaT:  .byte "SELECT ARENA", 0
txtArenaH:  .byte "A: FIGHT    B: BACK", 0

.segment "BANK16"                       ; (selInfo's bank: selStr reads them long)
stTitle:  .byte "SELECT YOUR FIGHTER", 0
stDummy:  .byte "CHOOSE THE DUMMY", 0
stSoon:   .byte "COMING SOON", 0
st1P:     .byte "1P", 0
st2P:     .byte "2P", 0
stCPU:    .byte "CPU", 0
stDum:    .byte "DUMMY", 0
stReady:  .byte "READY!", 0
stChoose: .byte "CHOOSE", 0
stBack:   .byte "B:BACK", 0
.segment "CODE"
