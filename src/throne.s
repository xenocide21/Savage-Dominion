; ---------------------------------------------------------------- THE THRONE OF ETERNITY
; The Sovereign's introduction in his Great Hall (tools/stage_throne.py), round 1 of the
; tournament's last fight, played in the fight engine itself: the same arena, fighters and
; camera carry straight on into the fight.  From bossIntro (phIntro) every tick while it runs:
; C set = the introduction has the phase, C clear = it's over (the usual ROUND 1 / FIGHT!).
;
;   WALK   the fighter walks in from the hall's far left, the camera tracking them, and
;          stops short of the throne; The Sovereign sits on it at the far end (off the
;          fighting plane: fZ THR_Z, up on the platform: fY THR_Y), motionless
;   HUSH   silence
;   RISE   he rises; his theme begins
;   DESC   he steps down off the platform and walks the length of the hall to them
;   TALK   the dialogue (tools/throne_text.py: pages in the BG3 band at the foot of the
;          screen; A or B hurries it on), the fighter's own answer in the middle
;   SURGE  the hall answers his power: the arena lit magenta, the stained glass cracking
;          (CGRAM 44), dimensional energy in the walls (46) and round the throne (61), the far
;          wall rippling (HDMA ch4 on BG2HOFS), debris rising, the braziers flaring
;   HAND   he raises one hand and it all subsides
;   POS    the fighter steps in; the camera settles on the usual framing; the HUD returns
;   NAME   "THE SOVEREIGN" - then the usual ROUND 1, FIGHT!
; Once seen (thrSeen, kept in battery RAM with the records) START skips it, straight to
; NAME with everything where the fight needs it.

.import dlgScript, dlgResp, dlgNames, thrPal
.import m7_chr, m7_map, m7_floorA, m7_floorZ, m7_split, m7_pal, m7_sky, m7_skyL
.import m7_door0, m7_door1, m7_door2, m7_door3, m7_guard0, m7_guard1, m7_guard2

TS_SETUP = 0
TS_WALK  = 1
TS_HUSH  = 2
TS_RISE  = 3
TS_DESC  = 4
TS_TALK  = 5
TS_SURGE = 6
TS_HAND  = 7
TS_POS   = 8
TS_NAME  = 9
TS_XEST  = 10                           ; outside (Mode 7): the establishing shot
TS_XWALK = 11                           ; ... the fighter walks up to the doors
TS_XIN   = 12                           ; ... into the dark beyond them; the camera follows
TS_XCUT  = 13                           ; ... the dark: the hall loads behind it
TS_DONE  = 14

THR_Z    = .loword(-401)                ; the throne: this far behind the fighting plane ...
THR_Y    = 68                           ; ... and up on its platform (tools/stage_throne.py)
THR_X0   = .loword(-300)                ; the fighter comes in here
THR_STOP = .loword(-96)                 ; ... and stops here
THR_P1   = .loword(-52)                 ; the fight's places (engine.s newRound)
THR_P2   = 52
DLG_ROW0 = 21                           ; the band's first row (BG3 rows 21..27; 21..24 seen)
NDEB     = 8                            ; debris

throneIntro:
        .a16
        lda     thrS
        cmp     #TS_DONE
        bcc     :+
        clc                             ; over: the usual intro
        rtl
:       inc     thrT
        stz     phaseT                  ; (the usual intro waits)
        lda     thrSeen                 ; seen before: START skips it
        beq     @run
        lda     thrS
        cmp     #TS_POS
        bcc     :+
        cmp     #TS_XEST
        bcc     @run
:       lda     padP
        and     #PAD_START
        beq     @run
        jsr     thrSkip
@run:   lda     thrS
        asl     a
        tax
        jsr     (.loword(thrStates),x)
        jsr     thrDebris
        jsr     thrWaveBuild
        sec
        rtl

thrStates:
        .word   .loword(thrSetup), .loword(thrWalk), .loword(thrHush), .loword(thrRise), .loword(thrDesc)
        .word   .loword(thrTalk), .loword(thrSurge), .loword(thrHand), .loword(thrPos), .loword(thrName)
        .word   .loword(thrXEst), .loword(thrXWalk), .loword(thrXIn), .loword(thrXCut)

thrNext:                                ; A = the next state
        .a16
        sta     thrS
        stz     thrT
        rts

; ---------------------------------------------------------------- the states
thrSetup:
        .a16
        lda     #THR_X0
        sta     fX
        stz     fX+2
        stz     fZ
        stz     fY
        lda     #THR_Z
        sta     fZ+2
        lda     #THR_Y
        sta     fY+2
        stz     fHid
        stz     fHid+2
        ldx     #0
        lda     #AN_WALKF
        jsl     setAnimL
        ldx     #2
        lda     #AN_THRONE_SIT
        jsl     setAnimL
        jsl     musicStopL              ; (silence: the hall, and him)
        lda     #1
        sta     thrOn                   ; (the HUD hidden, the camera ours)
        sta     hudChg
        stz     thrLv
        stz     thrWave
        stz     domTint
        lda     #$FFFF
        sta     thrLvC
        jsr     thrBandClear
        MA8
        stz     msgBuf
        stz     comboBuf
        MA16
        ldx     #NDEB * 2 - 2           ; no debris yet
:       lda     #240
        sta     thrPY,x
        dex
        dex
        bpl     :-
        lda     #THR_X0 + 96
        sta     thrCX
        jsr     thrXEnter               ; outside first: the castle
        lda     #TS_XEST
        jmp     thrNext

thrWalk:                                ; in through the hall, the camera with them
        .a16
        lda     thrT                    ; (out of the dark of the doorway)
        and     #1
        bne     :+
        MA8
        lda     dimLvl
        beq     :+
        dec     dimLvl
:       MA16
        lda     fX
        clc
        adc     #2
        sta     fX
        clc
        adc     #96
        bmi     :+
        lda     #0
:       sta     thrCX
        lda     fX
        cmp     #THR_STOP
        bmi     @r
        lda     #THR_STOP
        sta     fX
        ldx     #0
        lda     #AN_IDLE
        jsl     setAnimL
        lda     #TS_HUSH
        jmp     thrNext
@r:     rts

thrHush:
        .a16
        lda     thrT
        cmp     #70
        bcc     :+
        lda     #TS_RISE
        jmp     thrNext
:       rts

thrRise:                                ; he rises; his theme begins
        .a16
        lda     thrT
        cmp     #1
        bne     :+
        ldx     #2
        lda     #AN_THRONE_RISE
        jsl     setAnimL
        lda     #SONG_SOVEREIGN
        jsl     musicPlayL
        rts
:       cmp     #96
        bcc     :+
        ldx     #2
        lda     #AN_THRONE_WALK
        jsl     setAnimL
        lda     #TS_DESC
        jmp     thrNext
:       rts

thrDesc:                                ; down off the platform and the length of the hall
        .a16
        lda     fY+2                    ; (the steps: down a little each tick)
        beq     :+
        dec     a
        sta     fY+2
:       lda     fZ+2
        clc
        adc     #2
        bmi     :+
        lda     #0
:       sta     fZ+2
        clc                             ; (drawing over to his side as he comes)
        adc     #401
        lsr     a
        lsr     a
        lsr     a
        sta     fX+2
        lda     thrT                    ; the camera eases over to frame them both
        and     #3
        bne     :+
        jsr     thrCamMid
:       lda     fZ+2
        bne     @r
        stz     fY+2
        lda     #THR_P2
        sta     fX+2
        ldx     #2
        lda     #AN_IDLE
        jsl     setAnimL
        lda     #TS_TALK
        jsr     thrNext
        jmp     dlgStart
@r:     rts

thrTalk:
        .a16
        jsr     dlgTick
        bcc     :+
        rts
:       jsr     thrBandClear            ; the last word: the hall answers him
        lda     #SFX_OVRUP
        jsl     playSfxL
        lda     #TS_SURGE
        jmp     thrNext

thrSurge:                               ; the hall answers his power
        .a16
        lda     thrT
        cmp     #1
        bne     :+
        lda     #1
        sta     thrWave
        lda     #30
        sta     shakeT
        lda     #SFX_THUD
        jsl     playSfxL
:       lda     thrT                    ; the light climbs
        lsr     a
        lsr     a
        cmp     #16
        bcc     :+
        lda     #15
:       sta     thrLv
        lda     thrT                    ; the arena's light pulses magenta
        lsr     a
        lsr     a
        lsr     a
        and     #1
        inc     a
        sta     domTint
        lda     thrT                    ; tremors
        and     #$1F
        bne     :+
        lda     #10
        sta     shakeT
        lda     #SFX_OVRUP
        jsl     playSfxL
:       lda     thrT
        cmp     #150
        bcc     :+
        lda     #TS_HAND
        jmp     thrNext
:       rts

thrHand:                                ; one raised hand, and it all subsides
        .a16
        lda     thrT
        cmp     #1
        bne     :+
        ldx     #2
        lda     #AN_THRONE_HAND
        jsl     setAnimL
        rts
:       cmp     #26                     ; (the hand at its height: the hall stills)
        bcc     @r
        bne     :+
        lda     #SFX_GONG
        jsl     playSfxL
:       lda     thrT
        and     #3
        bne     :+
        lda     thrLv
        beq     :+
        dec     thrLv
:       lda     thrLv
        cmp     #6
        bcs     :+
        stz     domTint
        stz     thrWave
:       lda     thrT
        cmp     #96
        bcc     @r
        stz     thrLv
        stz     domTint
        stz     thrWave
        ldx     #2
        lda     #AN_IDLE
        jsl     setAnimL
        ldx     #0
        lda     #AN_WALKF
        jsl     setAnimL
        lda     #TS_POS
        jmp     thrNext
@r:     rts

thrPos:                                 ; the fighter steps in; the camera settles
        .a16
        lda     fX
        cmp     #THR_P1
        bpl     :+
        inc     a
        sta     fX
        cmp     #THR_P1
        bne     :+
        ldx     #0
        lda     #AN_IDLE
        jsl     setAnimL
:       jsr     thrCamMid
        lda     fX
        cmp     #THR_P1
        bmi     @r
        lda     thrCX                   ; (there: the camera exactly where the fight puts it)
        cmp     thrMid
        bne     @r
        stz     thrOn                   ; the HUD back, the camera the fight's
        lda     #1
        sta     hudChg
        lda     #TS_NAME
        jmp     thrNext
@r:     rts

thrName:                                ; "THE SOVEREIGN", then the usual intro
        .a16
        lda     thrT
        cmp     #1
        bne     :+
        phx
        MA8
        ldx     #0
@c:     lda     f:txtThrName,x
        sta     comboBuf,x
        beq     @e
        inx
        bra     @c
@e:     MA16
        plx
        lda     #110
        sta     comboT
        lda     #1
        sta     hudChg
        lda     #SFX_GONG
        jsl     playSfxL
        rts
:       cmp     #70
        bcc     :+
        lda     #1                      ; seen: next time it can be skipped
        sta     thrSeen
        lda     #TS_DONE
        jmp     thrNext
:       rts

txtThrName: .byte "THE SOVEREIGN", 0

; the camera one step toward the fighters' midpoint (thrMid)
thrCamMid:
        .a16
        lda     fX
        clc
        adc     fX+2
        cmp     #$8000
        ror     a
        sta     thrMid
        lda     thrCX
        cmp     thrMid
        beq     @r
        bmi     :+
        dec     thrCX
        rts
:       inc     thrCX
@r:     rts

; START: straight to the fight's places, everything put right
thrSkip:
        .a16
        lda     thrExt                  ; (outside: back to the hall first)
        beq     :+
        jsr     thrXLeave
:       MA8
        stz     dimLvl
        MA16
        stz     fHid
        stz     fHid+2
        stz     thrHid
        lda     #THR_P1
        sta     fX
        lda     #THR_P2
        sta     fX+2
        stz     fZ
        stz     fZ+2
        stz     fY
        stz     fY+2
        ldx     #0
        lda     #AN_IDLE
        jsl     setAnimL
        ldx     #2
        lda     #AN_IDLE
        jsl     setAnimL
        stz     thrLv
        stz     thrWave
        stz     domTint
        ldx     #NDEB * 2 - 2
:       lda     #240
        sta     thrPY,x
        dex
        dex
        bpl     :-
        jsr     thrBandClear
        lda     #SONG_SOVEREIGN
        jsl     musicPlayL
        lda     fX                      ; (the camera where the fight puts it)
        clc
        adc     fX+2
        cmp     #$8000
        ror     a
        sta     thrCX
        sta     thrMid
        stz     thrOn
        lda     #1
        sta     hudChg
        lda     #TS_NAME
        jmp     thrNext

; ---------------------------------------------------------------- the dialogue
; pages of tools/throne_text.py in the band (BG3 rows 21..24): the speaker's name, then up
; to three rows, typed out a character a tick; A or B shows it all, then turns the page
dlgStart:
        .a16
        stz     dlgI
        stz     dlgR
        jmp     dlgLoad

; the page at script index dlgI (or the fighter's answer, page dlgR of it) -> dlgL; C clear
; at the end of the script
dlgLoad:
        .a16
        lda     dlgI
        asl     a
        tax
        lda     f:dlgScript,x
        bne     :+
        clc
        rts
:       cmp     #$FFFF                  ; (the fighter's answer)
        bne     @pg
        lda     fChar
        and     #$00FF
        asl     a
        tax
        lda     f:dlgResp,x
        clc
        adc     dlgR
        adc     dlgR
        sta     dlgQ                    ; (dlgR_*: the answer's pages, in BANK3)
        lda     #^dlgScript
        sta     dlgQ+2
        lda     [dlgQ]
        bne     @pg
        stz     dlgR                    ; (its last page done: on with the script)
        inc     dlgI
        bra     dlgLoad
@pg:    sta     dlgL
        lda     #^dlgScript
        sta     dlgL+2
        stz     dlgC
        stz     dlgT
        MA8
        lda     [dlgL]                  ; the speaker: his last two lines land like blows
        MA16
        and     #$0080
        beq     :+
        lda     #20
        sta     shakeT
        lda     #SFX_THUD
        jsl     playSfxL
:       jsr     dlgDraw
        sec
        rts

; the next page (C clear: the script is over)
dlgTurn:
        .a16
        lda     dlgI
        asl     a
        tax
        lda     f:dlgScript,x
        cmp     #$FFFF
        bne     :+
        inc     dlgR
        jmp     dlgLoad
:       inc     dlgI
        jmp     dlgLoad

; every tick: type, wait, turn.  C clear: done
dlgTick:
        .a16
        lda     padP
        and     #PAD_A | PAD_B
        sta     tmp0
        lda     dlgC                    ; typing?
        cmp     dlgLen
        bcs     @wait
        inc     dlgC
        lda     tmp0                    ; (A / B: all of it at once)
        beq     :+
        lda     dlgLen
        sta     dlgC
:       jsr     dlgDraw
        sec
        rts
@wait:  inc     dlgT
        lda     tmp0
        bne     @turn
        lda     dlgLen                  ; (read time: a second, more for more)
        asl     a
        clc
        adc     #60
        cmp     dlgT
        bcs     @stay
@turn:  jmp     dlgTurn
@stay:  sec
        rts

; the page into the band: the speaker's name, the text's first dlgC characters; dlgLen
dlgDraw:
        .a16
        jsr     thrBandClear
        MA8
        lda     [dlgL]
        MA16
        and     #$007F
        beq     :+
        lda     fChar                   ; (the fighter's own name)
        and     #$00FF
        bra     :++
:       lda     #BOSS
:       asl     a
        tax
        lda     f:dlgNames,x
        sta     dlgQ                    ; its name (BANK3)
        lda     #^dlgNames
        sta     dlgQ+2
        lda     #1 * 2                  ; row 0, column 1
        sta     tmp2
        ldy     #0
@nm:    lda     [dlgQ],y
        and     #$00FF
        beq     :+
        phy
        ldy     tmp2
        jsr     dlgPut
        ply
        inc     tmp2
        inc     tmp2
        iny
        bra     @nm
:       lda     #':'
        ldy     tmp2
        jsr     dlgPut
        ldy     #32 * 2 + 2             ; the text: row 1, column 1
        sty     tmp2
        stz     dlgLen
        ldx     #0                      ; (characters shown so far)
        stx     tmp4
        ldy     #1
@ch:    lda     [dlgL],y
        and     #$00FF
        beq     @end
        cmp     #1
        bne     :+
        lda     tmp2                    ; (the next row)
        and     #.loword(~63)
        clc
        adc     #32 * 2 + 2
        sta     tmp2
        iny
        bra     @ch
:       inc     dlgLen
        ldx     tmp4
        cpx     dlgC
        bcs     :+
        inc     tmp4
        phy
        ldy     tmp2
        jsr     dlgPut
        ply
:       inc     tmp2
        inc     tmp2
        iny
        bra     @ch
@end:   MA8
        lda     #1
        sta     bandDirty
        MA16
        rts

; A = character, Y = band offset (bytes)
dlgPut:
        .a16
        phx
        tyx
        sec
        sbc     #32
        ora     #$2000
        sta     f:bandBuf,x
        plx
        rts

thrBandClear:
        .a16
        phx
        ldx     #0
        lda     #$2000
:       sta     f:bandBuf,x
        inx
        inx
        cpx     #7 * 32 * 2
        bne     :-
        MA8
        lda     #1
        sta     bandDirty
        MA16
        plx
        rts

; ---------------------------------------------------------------- debris
; while the hall surges, fragments of stone and motes of energy drift up through it
thrDebris:
        .a16
        ldx     #NDEB * 2 - 2
@d:     lda     thrPY,x
        cmp     #240
        bcs     @spawn
        sec                             ; up (the motes faster)
        sbc     #1
        cpx     #NDEB
        bcc     :+
        sbc     #1
:       sta     thrPY,x
        cmp     #24
        bcs     @n
        lda     #240                    ; (gone over the top)
        sta     thrPY,x
        bra     @n
@spawn: lda     thrS                    ; (only in the surge, before his hand stills it)
        cmp     #TS_SURGE
        bne     @n
        jsl     rngStepL
        lda     rng
        and     #$001F
        bne     @n
        lda     rng
        xba
        and     #$00FF
        sta     thrPX,x
        lda     #196
        sta     thrPY,x
@n:     dex
        dex
        bpl     @d
        rts

; render (from portSpr, A16 X16): the debris, the braziers' flare
thrSpr:
        .a16
        lda     arena
        cmp     #ARENA_THRONE
        beq     :+
        rts
:       ldy     #NDEB * 2 - 2
@d:     lda     thrPY,y
        cmp     #200
        bcs     @n
        sec
        sbc     #8
        sta     tmp1
        lda     thrPX,y
        sec
        sbc     #8
        and     #$01FF
        sta     tmp0
        lda     #DEBRIS_TILE0
        cpy     #NDEB
        bcc     :+
        lda     #DEBRIS_TILE1
:       ora     #(2 << 9) | $3000
        sta     tmp2
        stz     tmp3
        phy
        jsl     emitSprL
        ply
@n:     dey
        dey
        bpl     @d
        lda     thrLv                   ; the braziers flare with the surge
        cmp     #6
        bcc     @r
        lda     frameCount
        and     #2
        bne     @r
        lda     camX                    ; (the near layer's scroll: ~ camX * 3/8)
        cmp     #$8000
        ror     a
        cmp     #$8000
        ror     a
        sta     tmp4
        cmp     #$8000
        ror     a
        clc
        adc     tmp4
        sta     tmp4                    ; camX * 3/8
        ldy     #0
@b:     tyx
        lda     f:thrBraz,x
        sec
        sbc     tmp4
        sec
        sbc     #8
        cmp     #.loword(-16)
        bcs     :+
        cmp     #256
        bcs     @nb
:       and     #$01FF
        sta     tmp0
        lda     #FLOORTOP - 62
        sta     tmp1
        lda     #MUZ_TILE1 | (2 << 9) | $3000
        sta     tmp2
        stz     tmp3
        phy
        jsl     emitSprL
        ply
@nb:    iny
        iny
        cpy     #8
        bne     @b
@r:     rts
thrBraz: .word  .loword(256 - 152 - 128), .loword(256 - 104 - 128), 256 + 104 - 128, 256 + 152 - 128

; ---------------------------------------------------------------- NMI (A8 X16)
; the surge's colours (CGRAM 44 the cracks, 46 the energy in the walls, 61 the field round the
; throne: thrPal, 16 levels), the far wall's ripple (HDMA ch4 -> BG2HOFS, two lines an entry)
thrNmi:
        .a8
        lda     scene
        ora     selDisp
        beq     :+
        rtl
:       lda     arena
        cmp     #ARENA_THRONE
        beq     :+
        rtl
:       jsr     thrXNmi                 ; (outside: Mode 7)
        rep     #$20
        .a16
        lda     thrLv
        cmp     thrLvC
        beq     @wave
        sta     thrLvC
        asl     a                       ; level * 6: three colours
        sta     tmp0
        asl     a
        clc
        adc     tmp0
        tax
        sep     #$20
        .a8
        lda     #44
        sta     CGADD
        lda     f:thrPal,x
        sta     CGDATA
        lda     f:thrPal+1,x
        sta     CGDATA
        lda     #46
        sta     CGADD
        lda     f:thrPal+2,x
        sta     CGDATA
        lda     f:thrPal+3,x
        sta     CGDATA
        lda     #61
        sta     CGADD
        lda     f:thrPal+4,x
        sta     CGDATA
        lda     f:thrPal+5,x
        sta     CGDATA
        rep     #$20
        .a16
@wave:  lda     thrWave
        cmp     thrWaveC
        beq     @r
        sta     thrWaveC
        sep     #$20
        .a8
        lda     thrWave
        beq     @off
        lda     #$02                    ; ch4: BG2HOFS, written twice, two lines an entry
        sta     DMAP4
        lda     #<BG2HOFS
        sta     BBAD4
        ldx     #.loword(thrWTab)
        stx     A1T4L
        lda     #$7E
        sta     A1B4
        lda     #%00010110
        sta     HDMAEN
        rtl
@off:   lda     #%00000110
        sta     HDMAEN
        rtl
@r:     sep     #$20
        .a8
        rtl

; the ripple's table for this frame (main loop, from throneTick): panX + a travelling wave
thrWaveBuild:
        .a16
        lda     thrWave
        bne     :+
        rts
:       ldx     #0
        lda     frameCount
        asl     a
        and     #$00FF
        sta     tmp6
        ldy     #0
@l:     lda     #2
        sta     thrWTab,x               ; (2 lines, then the scroll word: the byte after)
        tya
        asl     a
        asl     a
        asl     a
        clc
        adc     tmp6
        and     #$00FF
        phx
        tax
        lda     f:sin8,x                ; -127..127 (a byte)
        plx
        and     #$00FF
        cmp     #$0080
        bcc     :+
        ora     #$FF00
:       cmp     #$8000                  ; / 32: +-4 px
        ror     a
        cmp     #$8000
        ror     a
        cmp     #$8000
        ror     a
        cmp     #$8000
        ror     a
        cmp     #$8000
        ror     a
        clc
        adc     panX
        sta     thrWTab+1,x
        inx
        inx
        inx
        iny
        cpy     #112
        bne     @l
        stz     thrWTab,x
        rts

; ---------------------------------------------------------------- outside: the castle
; Mode 7 (tools/castle_m7.py): the castle's front stands at world x XF, square to the
; fighter's path; the camera looks along +x from behind the fighter (camYaw 64), thrD hu
; from the front, horizon at screen line thrHz.  Each frame thrXTables builds three HDMA
; tables (ch4 M7A, ch5 M7D, ch6 M7Y): above the facade's foot the front, scaled by the
; distance; below it the ground in perspective, line by line.  The sky: COLDATA per line
; (ch2).  The guards and the doors change in the map itself (thrNmi: map rows).
XF       = 340                          ; the castle's front (world x)
XD_EST0  = 1150                         ; the establishing shot: from here ...
XD_EST1  = 970                          ; ... to here (the fighter's walk begins)
XHZ0     = 176                          ; ... looking up a little (the horizon low), then level
XP_GUARD = 0                            ; the fighter at x: the guards step aside ...
XP_DOOR  = 110                          ; ... the doors open
XP_IN    = 286                          ; ... in through them
XD_CUT   = 40                           ; the camera this close: dark

; into Mode 7 (display off: the castle up, the HDMA set; A16)
thrXEnter:
        .a16
        jsl     dispOffL
        MA8
        stz     VMAIN                   ; the map: the low bytes, word by word
        ldx     #0
        stx     VMADDL
        lda     #$00                    ; (one register)
        sta     DMAP0
        lda     #<VMDATAL
        sta     BBAD0
        ldx     #.loword(m7_map)
        stx     A1T0L
        lda     #^m7_map
        sta     A1B0
        ldx     #16384
        stx     DAS0L
        lda     #$01
        sta     MDMAEN
        lda     #$80                    ; the tiles: the high bytes
        sta     VMAIN
        ldx     #0
        stx     VMADDL
        lda     #<VMDATAH
        sta     BBAD0
        ldx     #.loword(m7_chr)
        stx     A1T0L
        lda     #^m7_chr
        sta     A1B0
        ldx     #M7_CHRB
        stx     DAS0L
        lda     #$01
        sta     MDMAEN
        lda     #32                     ; its colours: CGRAM 32.. (the arena's; loadStage restores them)
        sta     CGADD
        lda     #$02                    ; (one register, written twice)
        sta     DMAP0
        lda     #<CGDATA
        sta     BBAD0
        ldx     #.loword(m7_pal)
        stx     A1T0L
        lda     #^m7_pal
        sta     A1B0
        ldx     #M7_NCOL * 2
        stx     DAS0L
        lda     #$01
        sta     MDMAEN
        lda     #$07                    ; Mode 7: outside the map transparent (the sky)
        sta     BGMODE
        lda     #$80
        sta     M7SEL
        stz     M7B
        stz     M7B
        stz     M7C
        stz     M7C
        lda     #<512
        sta     M7X
        lda     #>512
        sta     M7X
        lda     #<(512 - 128)
        sta     M7HOFS
        lda     #>(512 - 128)
        sta     M7HOFS
        lda     #$02                    ; ch4 M7A, ch5 M7D, ch6 M7Y: two writes a line
        sta     DMAP4
        sta     DMAP5
        sta     DMAP6
        lda     #<M7A
        sta     BBAD4
        lda     #<M7D
        sta     BBAD5
        lda     #<M7Y
        sta     BBAD6
        ldx     #.loword(thrM7A)
        stx     A1T4L
        ldx     #.loword(thrM7D)
        stx     A1T5L
        ldx     #.loword(thrM7Y)
        stx     A1T6L
        lda     #^thrM7A
        sta     A1B4
        sta     A1B5
        sta     A1B6
        ldx     #.loword(m7_sky)        ; ch2: the sky (fixed colour added to the backdrop)
        stx     A1T2L
        lda     #^m7_sky
        sta     A1B2
        stz     CGWSEL
        MA16
        lda     #1
        sta     thrExt
        lda     #64                     ; the camera behind the fighter, looking up the path
        sta     thrYaw
        lda     #XD_EST0
        sta     thrD
        lda     #XHZ0
        sta     thrHz
        stz     thrFl
        stz     thrPat
        lda     #1                      ; the fighter out of sight until the camera is down;
        sta     fHid                    ; The Sovereign far off, unseen (no shoving)
        sta     fHid+2
        lda     #3
        sta     thrHid
        lda     #300
        sta     fX+2
        stz     fZ+2
        stz     fY+2
        jsr     thrXTables
        MA8
        lda     #%01110100              ; HDMA: ch2 sky, ch4-6 Mode 7 (not ch1: BG1's scroll)
        sta     thrHdma
        MA16
        jsl     dispOnL
        rts

; back to the arena's display (display off: the hall's graphics reloaded; A16)
thrXLeave:
        .a16
        jsl     dispOffL
        MA8
        lda     #$09
        sta     BGMODE
        stz     M7SEL
        lda     #$02                    ; (the fight's colour maths: shadows on the floor)
        sta     CGWSEL
        lda     #$FF
        sta     domCur
        MA16
        jsl     loadStageL              ; (tiles, maps, colours, the HDMA: setupHdma)
        stz     thrExt
        stz     thrYaw
        jsl     dispOnL
        rts

thrXEst:                                ; the castle: the camera drifts in, tilting down
        .a16
        lda     thrD
        sec
        sbc     #2
        cmp     #XD_EST1
        bcs     :+
        lda     #XD_EST1
:       sta     thrD
        lda     thrT                    ; (the horizon comes up, 1 line in 4 ticks)
        and     #3
        bne     :+
        lda     thrHz
        cmp     #HORIZON + 1
        bcc     :+
        dec     thrHz
:       lda     thrT                    ; lightning, and thunder
        cmp     #50
        bne     :+
        jsr     thrXBolt
:       lda     thrT
        cmp     #210
        bcc     @r
        lda     #HORIZON
        sta     thrHz
        lda     #XD_EST1
        sta     thrD
        lda     #XF                     ; the fighter steps into view from below the camera
        sec
        sbc     #XD_EST1
        clc
        adc     #270
        sta     fX
        stz     fHid
        lda     #2
        sta     thrHid
        ldx     #0
        lda     #AN_WALKF
        jsl     setAnimL
        lda     #TS_XWALK
        jmp     thrNext
@r:     jmp     thrXFrame

thrXWalk:                               ; up the path to the doors
        .a16
        lda     fX
        clc
        adc     #2
        sta     fX
        lda     #XF                     ; the camera: still until they're out ahead, then 330 behind
        sec
        sbc     fX
        clc
        adc     #330
        cmp     thrD
        bcs     :+
        sta     thrD
:       lda     fX                      ; the guards step aside ...
        cmp     #XP_GUARD
        bne     :+
        lda     #$11                    ; (guards, stage 1)
        sta     thrPat
        lda     #SFX_THUD
        jsl     playSfxL
:       lda     fX
        cmp     #XP_GUARD + 40
        bne     :+
        lda     #$12
        sta     thrPat
        lda     #SFX_THUD
        jsl     playSfxL
:       lda     fX                      ; ... the doors swing open
        cmp     #XP_DOOR
        bne     :+
        lda     #$01
        sta     thrPat
        lda     #SFX_CLANG
        jsl     playSfxL
:       lda     fX
        cmp     #XP_DOOR + 30
        bne     :+
        lda     #$02
        sta     thrPat
:       lda     fX
        cmp     #XP_DOOR + 60
        bne     :+
        lda     #$03
        sta     thrPat
        lda     #SFX_THUD
        jsl     playSfxL
:       lda     thrT
        cmp     #120
        bne     :+
        jsr     thrXBolt
:       lda     fX
        cmp     #XP_IN
        bmi     @r
        lda     #1                      ; through the doors: gone into the dark
        sta     fHid
        lda     #3
        sta     thrHid
        lda     #TS_XIN
        jsr     thrNext
@r:     jmp     thrXFrame

thrXIn:                                 ; the camera follows them in; the dark fills the view
        .a16
        lda     thrD
        sec
        sbc     #4
        cmp     #XD_CUT
        bcs     :+
        lda     #XD_CUT
:       sta     thrD
        cmp     #160                    ; (into the dark)
        bcs     :+
        lda     thrT
        and     #1
        bne     :+
        MA8
        lda     dimLvl
        cmp     #15
        beq     :+
        inc     dimLvl
:       MA16
        lda     thrD
        cmp     #XD_CUT
        bne     @r
        lda     #TS_XCUT
        jsr     thrNext
@r:     jmp     thrXFrame

thrXCut:                                ; in the dark: the hall comes up behind it
        .a16
        MA8
        lda     #15
        sta     dimLvl
        MA16
        jsr     thrXLeave
        lda     #THR_X0                 ; the fighter walks on into the hall
        sta     fX
        stz     fHid
        stz     fHid+2
        stz     thrHid
        stz     fX+2                    ; (and He is on his throne)
        lda     #THR_Z
        sta     fZ+2
        lda     #THR_Y
        sta     fY+2
        ldx     #0
        lda     #AN_WALKF
        jsl     setAnimL
        lda     #THR_X0 + 96
        sta     thrCX
        lda     #TS_WALK
        jmp     thrNext

thrXBolt:                               ; lightning: the sky flares; thunder
        .a16
        lda     #6
        sta     thrFl
        lda     #SFX_THUD
        jsl     playSfxL
        lda     #12
        sta     shakeT
        rts

; every exterior frame: the camera (cameraFollow reads thrCX, thrYaw) and the tables
thrXFrame:
        .a16
        lda     #XF
        sec
        sbc     thrD
        sta     thrCX
        lda     thrFl
        beq     thrXTables
        dec     thrFl
        ; fall through
; the three HDMA tables for thrD, thrHz (A16)
thrXTables:
        .a16
        lda     thrD                    ; the facade's foot on screen
        lsr     a
        lsr     a
        cmp     #511
        bcc     :+
        lda     #511
:       tax
        lda     f:m7_split,x
        and     #$00FF
        clc
        adc     thrHz
        sta     thrSpl
        lda     thrD                    ; the facade's scale: d / (2F) texels a pixel (8.8)
        lsr     a
        sta     tmp0
        lsr     a
        lsr     a
        lsr     a
        lsr     a
        lsr     a
        lsr     a
        eor     #$FFFF
        sec
        adc     tmp0                    ; d/2 - d/128 ~ 128 d / 259
        sta     thrFS
        lda     #M7_FB                  ; VOFS: the foot at its line
        sec
        sbc     thrSpl
        sta     thrVofs
        ldx     #0                      ; X: the table offset, Y: the line
        ldy     #0
@l:     lda     #1
        sta     f:thrM7A,x
        sta     f:thrM7D,x
        sta     f:thrM7Y,x
        cpy     thrSpl
        bcs     @floor
        lda     thrFS                   ; the castle's front
        sta     f:thrM7A+1,x
        sta     f:thrM7D+1,x
        lda     #M7_FB
        sta     f:thrM7Y+1,x
        bra     @n
@floor: tya                             ; the ground: its line below the horizon
        sec
        sbc     thrHz
        asl     a
        phx
        tax
        lda     f:m7_floorA,x
        sta     tmp1
        lda     thrD                    ; (its distance from the camera: back from the foot)
        sec
        sbc     f:m7_floorZ,x
        bpl     :+
        lda     #0
:       lsr     a
        clc
        adc     #M7_FB
        plx
        sta     f:thrM7Y+1,x
        lda     tmp1
        sta     f:thrM7A+1,x
        lda     #0
        sta     f:thrM7D+1,x
@n:     inx
        inx
        inx
        iny
        cpy     #224
        bne     @l
        MA8
        lda     #0
        sta     f:thrM7A,x
        sta     f:thrM7D,x
        sta     f:thrM7Y,x
        MA16
        rts

; NMI (A8 X16): the exterior's registers - VOFS, the sky's table (flashing), HDMA, a map patch
thrXNmi:
        .a8
        lda     thrExt
        bne     :+
        rts
:       lda     thrVofs
        sta     M7VOFS
        lda     thrVofs+1
        sta     M7VOFS
        lda     #<(512 - 128)
        sta     M7HOFS
        lda     #>(512 - 128)
        sta     M7HOFS
        ldx     #.loword(m7_sky)
        lda     thrFl
        beq     :+
        ldx     #.loword(m7_skyL)
:       stx     A1T2L
        lda     #^m7_sky
        sta     A1B2
        lda     #$03                    ; (CGADSUB twice, COLDATA twice)
        sta     DMAP2
        lda     #<CGADSUB
        sta     BBAD2
        stz     CGWSEL
        lda     thrHdma
        sta     HDMAEN
        lda     thrPat                  ; a patch of the map: the guards or the doors
        bne     :+
        rts
:       stz     thrPat
        stz     VMAIN                   ; (low bytes: the map)
        rep     #$20
        .a16
        and     #$00FF
        cmp     #$10
        bcs     @g
        asl     a                       ; the doors, stage n
        tax
        lda     f:thrDoorP,x
        sta     tmp0
        lda     #M7_DOOR_Y * 128 + M7_DOOR_X
        sta     tmp2
        lda     #M7_DOOR_H
        sta     tmp4
        lda     #M7_DOOR_W
        sta     tmp6
        bra     @go
@g:     and     #$0F                    ; the guards, stage n
        asl     a
        tax
        lda     f:thrGuardP,x
        sta     tmp0
        lda     #M7_GUARD_Y * 128 + M7_GUARD_X
        sta     tmp2
        lda     #M7_GUARD_H
        sta     tmp4
        lda     #M7_GUARD_W
        sta     tmp6
@go:    sep     #$20
        .a8
        lda     #$00
        sta     DMAP0
        lda     #<VMDATAL
        sta     BBAD0
        lda     #^m7_door0
        sta     A1B0
@row:   ldx     tmp2
        stx     VMADDL
        ldx     tmp0
        stx     A1T0L
        ldx     tmp6
        stx     DAS0L
        lda     #$01
        sta     MDMAEN
        rep     #$20
        .a16
        lda     tmp0
        clc
        adc     tmp6
        sta     tmp0
        lda     tmp2
        clc
        adc     #128
        sta     tmp2
        dec     tmp4
        sep     #$20
        .a8
        bne     @row
        rts
thrDoorP:  .word .loword(m7_door0), .loword(m7_door1), .loword(m7_door2), .loword(m7_door3)
thrGuardP: .word .loword(m7_guard0), .loword(m7_guard1), .loword(m7_guard2)
