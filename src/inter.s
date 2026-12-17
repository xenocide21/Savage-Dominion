; =============================================================================
; Tournament intermission: between fights, and after a defeat.
;
; It is the select display (scene SC_SELECT, selPhase 2) with its own art: the
; player's fighter in the red panel, the next opponent (or the one who won) in the
; blue one, and between them a stone pole stacked with the ladder's portraits,
; first opponent at the bottom (BG1, built at entry; the pole is in the BG2 map
; int_bg2_map).  The player's portrait (an OBJ copy in its own palette, in the
; player 1 frame) stands beside the pole level with the next opponent; after a win
; it climbs one place.  Beaten opponents are shaded.
;
; Under the panels: the last fight's stats (time, rounds, combos, best combo,
; damage dealt and taken) and a countdown.  Won: FIGHT IN 10, CONTINUE (the
; default, A skips the wait) or FORFEIT.  Lost: CONTINUE? 10, RETRY (the same
; opponent again) or FORFEIT; the countdown running out is a forfeit (game over).
;
; The code lives in BANK3 (bank 0 is full): it is entered with jsl and reaches the
; bank-0 routines through the far stubs below.  The data bank stays $80, so the
; variables and registers are plain absolute; this bank's own data is read long.
; All routines A16 / I16 unless noted.
; =============================================================================
.import int_bg2_map, sel_portmap, sel_thumb, otgMask, fxList, pullList, fracList, farMask, math_fight, math_dom1, math_dom2, math_mist1, math_mist2, math_mist3, spl_tiles, spl_maps

INT_SECS  = 10                  ; the countdown
INT_HOLD  = 30                  ; ticks before the marker climbs
INT_SLIDE = 32                  ; ticks the climb takes
THUMB_X   = 84                  ; the player's marker (24 x 24 in its 32 x 32 sprite)
THUMB_T   = 460                 ; its OBJ tiles: columns 12-14 of rows 12-14 (sel_obj leaves them blank)
THUMB_PAL = 6
POLE_X    = INT_COL * 8 + INT_DX ; the pole's portraits, left edge
IM_WON    = 1
IM_LOST   = 2

; ---------------------------------------------------------------- far stubs (bank 0)
.segment "CODE"
emitSprL:       jsr     emitSpr
                rtl
playSfxL:       jsr     playSfx
                rtl
startAttackL:   jsr     startAttack
                rtl
dispOffL:       jsr     dispOff
                rtl
dispOnL:        jsr     dispOn
                rtl
loadStageL:     sep     #$20
                jsr     loadStage
                jsr     setupHdma
                rep     #$20
                rtl
setMsgL:        jsr     setMsg
                rtl
setAnimL:       jsr     setAnim
                rtl
oppCharL:       jsr     oppChar
                rtl
selPlaceL:      jsr     selPlace
                rtl
selPulseL:      jsr     selPulse
                rtl
numStrL:        jsr     numStr
                rtl
timeStrL:       jsr     timeStr
                rtl
audioContextL:  jsr     audioContext
                rtl
rngStepL:       jsr     rngStep
                rtl
musicPlayL:     jsr     musicPlay
                rtl
musicStopL:     jsr     musicStop
                rtl
saveRecordsL:   jsr     saveRecords
                rtl
enterMenuL:     jsr     enterMenuDisplay
                rtl
menuLookL:      jsr     menuLook
                rtl
scrLogoL:       jsr     scrLogo
                rtl
fadeSetL:       jsr     fadeSet
                rtl
scrClearL:      jsr     scrClear
                rtl
toMenuL:        stz     mSel
                jsr     toMenu
                rtl
enterSelL:      jsr     enterSelectDisplay
                rtl
enterFightL:    jsr     enterFightDisplay
                rtl
newRoundL:      MA8
                jsr     newRound
                MA16
                rtl
newMatchL:      MA8
                jsr     newMatch
                MA16
                rtl

.segment "BANK3"

; ---------------------------------------------------------------- the CPU difficulty
; one row per CPU level (aiLevel: diffLv 0..10 + ladder 0..4), copied to aiPrm each
; think.  Row 4 is the old ladder level 0, row 7 the old level 3.  1 star opens on
; row 0 (slow, passive, never parries); 6 stars opens on row 10 and climbs to 14:
; near-frame-perfect reactions, guards almost everything, parries and punishes
; every opening, long strings, breaks combos and hits harder.
; columns (AP_*): react, rmask, atk, breath, combo, brk, parry, punish, aa, guard,
;                 back, fin, dmg, jump, hold, alert, def, refill (64-byte rows)
aiParam:
        .word             60, 31, 20, 110, 1, 0, 0, 0, 0, 40, 90, 1, 12, 6, 6, 0, 20, 0 ; 0  1 star
        .res    64 - 36
        .word             54, 31, 26, 100, 1, 0, 8, 16, 8, 55, 110, 2, 13, 8, 7, 0, 19, 0 ; 1
        .res    64 - 36
        .word             46, 15, 32, 90, 2, 0, 20, 40, 24, 75, 130, 2, 14, 10, 8, 0, 18, 0 ; 2  2 stars
        .res    64 - 36
        .word             40, 15, 38, 80, 2, 0, 32, 64, 40, 95, 145, 3, 15, 12, 9, 0, 17, 0 ; 3
        .res    64 - 36
        .word             34, 15, 45, 72, 2, 0, 48, 96, 64, 120, 165, 3, 16, 14, 10, 0, 16, 0 ; 4  3 stars
        .res    64 - 36
        .word             28, 15, 80, 48, 4, 1, 96, 144, 120, 120, 165, 4, 16, 14, 10, 0, 16, 0 ; 5
        .res    64 - 36
        .word             22, 15, 115, 24, 6, 2, 144, 192, 176, 130, 170, 5, 16, 14, 10, 0, 16, 0 ; 6  4 stars
        .res    64 - 36
        .word             16, 15, 150, 0, 8, 3, 192, 240, 232, 140, 178, 6, 16, 14, 10, 0, 16, 0 ; 7
        .res    64 - 36
        .word             13, 15, 165, 0, 9, 5, 210, 248, 240, 155, 188, 7, 17, 16, 10, 60, 15, 0 ; 8  5 stars
        .res    64 - 36
        .word             11, 7, 180, 0, 10, 7, 225, 255, 248, 175, 200, 7, 18, 16, 11, 110, 14, 0 ; 9
        .res    64 - 36
        .word             8, 7, 195, 0, 12, 10, 240, 255, 255, 200, 215, 8, 20, 18, 12, 170, 12, 1 ; 10 6 stars
        .res    64 - 36
        .word             6, 7, 205, 0, 14, 14, 248, 255, 255, 215, 226, 8, 22, 18, 12, 200, 11, 1 ; 11
        .res    64 - 36
        .word             5, 3, 215, 0, 16, 18, 252, 255, 255, 228, 236, 8, 24, 20, 12, 225, 10, 1 ; 12
        .res    64 - 36
        .word             4, 3, 225, 0, 18, 22, 255, 255, 255, 238, 244, 8, 26, 20, 12, 240, 9, 1 ; 13
        .res    64 - 36
        .word             3, 1, 235, 0, 20, 26, 255, 255, 255, 246, 250, 8, 28, 22, 12, 250, 8, 1 ; 14
        .res    64 - 36
        .word             2, 1, 245, 0, 24, 31, 255, 255, 255, 252, 254, 8, 32, 24, 12, 255, 8, 1 ; 15
        .res    64 - 36

; X = CPU, Y = opponent, waiting out its reaction time: C set to think now, when the
; opponent's attack is starting in reach and this level's alertness (AP_ALERT) says so
aiAlert:
        .a16
        lda     aiPrm+AP_ALERT
        beq     @no
        lda     fState,y
        cmp     #ST_ATTACK
        bne     @no
        lda     fState,x
        cmp     #ST_ATTACK
        bcs     @no                     ; (busy)
        lda     dist
        cmp     #100
        bcs     @no
        lda     rng
        and     #$00FF
        cmp     aiPrm+AP_ALERT
        bcs     @no
        stz     aiT,x
        sec
        rtl
@no:    clc
        rtl

; ---------------------------------------------------------------- damage and evasion
; X = attacker, oi = defender, tmp0 = damage: the difficulty (in the tournament the CPU's
; blows scale by AP_DMG / 16, the player's by AP_DEF / 16), then a fragile defender
; (fragTab, /16: Kato takes more)
dmgScale:
        .a16
        lda     scene
        ora     gmode
        ora     p2Human
        bne     @frag
        lda     aiPrm+AP_DMG
        cpx     #2
        beq     :+
        lda     aiPrm+AP_DEF
:       jsr     @mul
@frag:  jsr     ovrOn                   ; System Override: heavier blows
        bcc     @ovn
        ldy     #MR_FLAGS
        lda     [mp],y
        and     #MVF_HYD
        beq     :+
        lda     #OVR_HYD
        bra     :++
:       lda     #OVR_BLD
:       jsr     @mul
@ovn:   phx                             ; ... and a venting fighter takes more
        ldx     oi
        lda     fOvrV,x
        plx
        cmp     #0
        beq     :+
        lda     #OVR_VNT
        jsr     @mul
:       lda     rearHit                 ; from behind (hitFace)
        beq     :+
        lda     #REAR_MUL
        jsr     @mul
:       phx
        ldx     oi
        lda     fChar,x
        and     #$00FF
        tax
        lda     f:fragTab,x
        plx
        and     #$00FF
        beq     @r
        jsr     @mul
@r:     rtl
@mul:   cmp     #16                     ; tmp0 = tmp0 * A / 16, at least 1
        beq     @mr
        sta     tmp3
        lda     #0
        ldy     tmp0
        beq     @mr
:       clc
        adc     tmp3
        dey
        bne     :-
        lsr     a
        lsr     a
        lsr     a
        lsr     a
        bne     :+
        lda     #1
:       sta     tmp0
@mr:    rts

; ---------------------------------------------------------------- the way back from FINISH THEM
; X = the dizzy fighter, every tick: a human mashes (a tick with any new press, button or
; direction, counts), the CPU mashes by its level (aiLv * 3 / 256 a tick: barely at 1 star,
; nearly always in time at IMPOSSIBLE; the practice dummy never).  REC_NEED of them before
; the dizzy runs out and they break free: a sliver of health, the round goes on.  C set then.
REC_NEED = 24           ; about 3 seconds of honest mashing (the dizzy lasts 5)
REC_HP   = HPMAX * 5 / 100
dizzyMash:
        .a16
        cpx     #0
        beq     @human
        lda     p2Human
        bne     @human
        lda     gmode
        cmp     #GM_PRACT
        beq     @no                     ; (the practice dummy stays down)
        jsl     rngStepL
        lda     rng
        and     #$00FF
        sta     tmp0
        lda     aiLv
        asl     a
        adc     aiLv
        cmp     tmp0
        bcc     @no
        beq     @no
        bra     @count
@human: lda     fVinP,x
        beq     @no
@count: inc     fRecov,x
        lda     fRecov,x
        cmp     #REC_NEED
        bcs     @free
@no:    clc
        rtl
@free:  stz     fRecov,x                ; SECOND WIND!
        lda     #REC_HP
        sta     fHP,x
        stz     fState,x
        stz     fTimer,x
        stz     fBufT,x
        stz     finPhase
        lda     #AN_IDLE
        jsl     setAnimL
        lda     #8
        sta     fFlash,x
        lda     #12
        sta     shakeT
        lda     #1
        sta     hudChg
        lda     #SFX_BREAKER
        jsl     playSfxL
        phx
        ldy     #.loword(txtFree)
        jsl     setMsgL
        plx
        sec
        rtl

; X = attacker, Y = defender: C set when the defender is in a Shadow Step's slip (a dash
; with its timer still above their evadeTab: the first part of it only)
evadeCheck:
        .a16
        lda     fHid,x                  ; an ambusher out of sight neither hits nor is hit
        ora     fHid,y
        beq     :+
        sec
        rtl
:       lda     fState,y
        cmp     #ST_DASH
        bne     @no
        phx
        lda     fChar,y
        and     #$00FF
        tax
        lda     f:evadeTab,x
        plx
        and     #$00FF
        beq     @no
        cmp     fTimer,y
        bcs     @no
        sec
        rtl
@no:    clc
        rtl

; X = fighter, a dash just set up: a phantom (evadeTab) dashes a quarter faster
dashMod:
        .a16
        pha
        jsr     ovrOn                   ; (System Override: faster too)
        bcs     @ovd
        phx
        lda     fChar,x
        and     #$00FF
        tax
        lda     f:evadeTab,x
        plx
        and     #$00FF
        beq     :+
@ovd:
        lda     fDashV,x
        cmp     #$8000
        ror     a
        cmp     #$8000
        ror     a                       ; / 4, signed
        clc
        adc     fDashV,x
        sta     fDashV,x
:       pla
        rtl

; X = fighter about to be drawn: C set to skip it this frame (a Shadow Step's slip
; flickers: drawn every other frame)
phantomHide:
        .a16
        lda     fHid,x                  ; an ambusher out of sight
        beq     :+
        sec
        rtl
:       jsl     roofHide                ; (the Rooftop's drop)
        bcc     :+
        rtl
:       lda     scene
        bne     @no
        lda     fState,x
        cmp     #ST_DASH
        bne     @no
        phx
        lda     fChar,x
        and     #$00FF
        tax
        lda     f:evadeTab,x
        plx
        and     #$00FF
        beq     @no
        cmp     fTimer,x
        bcs     @no
        lda     frameCount
        lsr     a
        rtl                             ; (C = odd frame)
@no:    clc
        rtl

; ---------------------------------------------------------------- Hunter's Ambush (VARK)
; A move flagged MVF_AMBUSH (Vark's bA) springs him off the top of the screen.  From
; AMB_HIDE ticks in he is gone: not drawn, can't be hit, doesn't hit, doesn't push.  He
; growls once (the tell) and AMB_LEN ticks in drops in behind the opponent and goes
; straight into the move after it in his list (the opener, a combo starter).  The
; opponent keeps the way they were facing until AMB_HOLD ticks later, so the opener (and
; the start of what follows) lands on their back: REAR_MUL.  Getting hit before he is
; gone cancels it.  AMB_COOL ticks before the next one: until then bA is only the leap.
AMB_LEN   = 64
AMB_HIDE  = 8                   ; ticks of the spring before he is gone
AMB_TELL  = 22                  ; the growl, this many ticks before he lands
AMB_GAP   = 46                  ; how far behind them he lands
AMB_HOLD  = 40
AMB_COOL  = 420
REAR_MUL  = 20                  ; rear hits: damage * 20 / 16 (1.25)

; X = fighter starting a move (mp: its record)
ambStart:
        .a16
        ldy     #MR_FLAGS
        lda     [mp],y
        and     #MVF_AMBUSH
        beq     @r
        lda     fAmbC,x
        bne     @r                      ; cooling down: only the leap
        lda     #AMB_LEN
        sta     fAmbT,x
        lda     #AMB_COOL
        sta     fAmbC,x
@r:     jsr     ovrStart                ; (System Override)
        rtl

; X = fighter, every tick before its state runs
ambTick:
        .a16
        cpx     #0
        bne     :+
        jsl     roofTick                ; (the Rooftop's drop)
:       jsr     ovrTick                 ; (System Override)
        jsr     fxTick                  ; (Grave Judgement, the Sovereign's rifts)
        jsr     pullTick                ; (Gravitational Edict)
        jsr     fracTick                ; (Fracture)
        jsr     floatGuard              ; (nobody stands on thin air)
        jsr     bossTick                ; (THE SOVEREIGN: his phases, his CPU's specials)
        lda     fHold,x
        beq     :+
        dec     fHold,x
:       lda     fAmbC,x
        beq     :+
        dec     fAmbC,x
:       lda     fAmbT,x
        bne     :+
        lda     fFrac,x                 ; (a Fracture's tear keeps them out of sight,
        bne     @r
        jsr     bossHidden              ; and so does the boss's entrance)
        bcs     @r
        stz     fHid,x
        rtl
:       lda     fState,x
        cmp     #ST_ATTACK
        beq     :+
        stz     fAmbT,x                 ; hit (or the round ended) before he got away
        stz     fHid,x
        rtl
:       dec     fAmbT,x
        lda     fAmbT,x
        cmp     #AMB_LEN - AMB_HIDE
        bcs     @r
        sta     tmp0
        lda     #1
        sta     fHid,x
        lda     tmp0
        cmp     #AMB_TELL
        bne     :+
        jsr     ambVoice
:       lda     tmp0
        beq     @drop
@r:     rtl
@drop:  stz     fHid,x
        txa
        eor     #2
        tay                             ; Y = the opponent
        ; land beyond them (on the side away from where he left), or, against a wall, in
        ; front of them
        lda     fX,y
        sec
        sbc     fX,x
        bpl     :+
        lda     fX,y
        sec
        sbc     #AMB_GAP
        bra     @cl
:       lda     fX,y
        clc
        adc     #AMB_GAP
@cl:    sta     tmp0
        bpl     :+
        eor     #$FFFF
        inc     a
:       cmp     #STAGE_HALF - 8
        bcc     @keep                   ; (tmp0 still holds the signed spot)
        lda     fX,y                    ; no room behind: the near side
        asl     a
        sec
        sbc     tmp0
@ok:    sta     tmp0
@keep:
        ; face the way to them now (lineAng is still last tick's)
        lda     tmp0
        sec
        sbc     fX,y
        bmi     :+                      ; they are toward +x: face 0
        lda     #128
        bra     :++
:       lda     #0
:       sta     fFace,x
        lda     fFace,x                 ; and the line between them now runs the other way
        cpx     #0
        beq     :+
        eor     #128
:       sta     lineAng                 ; (collide pushes along it this tick)
        lda     tmp0
        sta     fX,x
        stz     fY,x
        lda     #2
        sta     fHold,x                 ; (his own turnToward: until lineAng catches up)
        lda     #AMB_HOLD
        sta     fHold,y                 ; theirs: they don't turn round in time
        lda     #SFX_THUD
        jsl     playSfxL
        lda     fMove,x
        inc     a                       ; the opener follows the ambush in his list
        jsl     startAttackL
        rtl

; X's voice cry (the tell), if they have one
ambVoice:
        phx
        lda     fChar,x
        and     #$00FF
        tax
        lda     voiceTab,x              ; (bank $80: the data bank)
        plx
        and     #$00FF
        beq     :+
        jsl     playSfxL
:       rts

; X = attacker, Y = defender, A = the way the defender turns to face the blow.  A blow
; lands from behind when they were facing the same way as the attacker (rearHit), noted
; before they turn; the first blow also ends an ambush's hold on their facing.  Keeps Y.
hitFace:
        .a16
        pha
        stz     rearHit
        lda     fFace,y
        cmp     fFace,x
        bne     :+
        inc     rearHit
:       lda     #0                      ; a blow lands: an ambush's hold on their facing ends
        sta     fHold,y
        lda     fState,y
        cmp     #ST_DOWN
        beq     :+
        lda     #0                      ; (on their feet: the next knockdown allows a follow-up)
        sta     fOtg,y
        pla
        sta     fFace,y                 ; (and they turn to it, as always)
        rtl
:       pla                             ; lying on the floor: they don't turn over
        rtl

; ---------------------------------------------------------------- MALACHI: grounded follow-ups
; A move in its fighter's otgMask (Malachi's Grave Stomp, Low Hammer, Low Chain Sweep and
; Grave Judgement) also hits an opponent lying on the floor (ST_DOWN), once a knockdown:
; the damage lands, the body jumps under it and stays down a little longer.
; Y = defender, X = attacker, A = the defender's state (DOWN or later): C set to let it hit
otgCheck:
        .a16
        cmp     #ST_DOWN
        bne     @no
        lda     fOtg,y
        bne     @no
        phx
        phy
        lda     fMove,x
        and     #$00FF
        sta     tmp5
        lda     fChar,x
        and     #$00FF
        asl     a
        asl     a
        tax
        lda     tmp5
        cmp     #16
        bcc     :+
        inx
        inx
        sec
        sbc     #16
:       tay
        lda     f:otgMask,x
:       dey
        bmi     :+
        lsr     a
        bra     :-
:       ply
        plx
        lsr     a                       ; C = the move's bit
        rtl
@no:    clc
        rtl

; X = the defender, just hit (resolveHit): C set if it was lying on the floor (handled here)
otgLand:
        .a16
        lda     fState,x
        cmp     #ST_DOWN
        beq     :+
        jsr     fracHit                 ; (on their feet: a Fracture's tear?)
        clc
        rtl
:       lda     #1
        sta     fOtg,x
        stz     fPush,x
        lda     #8
        sta     shakeT
        lda     fHP,x
        bne     :+
        lda     #60                     ; beaten where they lie
        sta     slowmo
        lda     #ST_KO
        sta     fState,x
        lda     #AN_KO
        jsl     setAnimL
        sec
        rtl
:       lda     #40                     ; down a little longer (a tech still gets up after 6)
        cmp     fTimer,x
        bcc     :+
        sta     fTimer,x
:       lda     #AN_DOWN
        jsl     setAnimL
        sec
        rtl

; X = fighter, every tick (ambTick): a move's effects on their frames (fxList: char, move,
; frame, kind) - 1 a flash at its joint 19 (the Sovereign's trident: a rift opens), 2 a flash
; on the opponent's chest (the rift it comes out of), 3 Grave Judgement's quake (a flash at
; 19, the floor shakes, a heavy thud), 4 a shake and a flash at the lead hand (Absolute Ruin)
fxTick:
        .a16
        lda     fState,x
        cmp     #ST_ATTACK
        bne     @r
        lda     muzT
        bne     @r                      ; (once: the flash runs on through the frame's 2 ticks)
        lda     fChar,x
        and     #$00FF
        sta     tmp5
        phx
        ldy     #0
@lp:    tyx
        lda     f:fxList,x
        and     #$00FF
        cmp     #255
        beq     @no
        cmp     tmp5
        bne     @nx
        lda     f:fxList+1,x
        and     #$00FF
        plx
        phx
        cmp     fMove,x
        bne     @nx
        tyx
        lda     f:fxList+2,x
        and     #$00FF
        plx
        phx
        cmp     fFrame,x
        beq     @go
@nx:    iny
        iny
        iny
        iny
        bra     @lp
@no:    plx
@r:     rts
@go:    tyx
        lda     f:fxList+3,x
        and     #$00FF
        plx
        sta     tmp5                    ; the kind
        lda     #7
        sta     muzT
        lda     tmp5
        cmp     #2
        bne     :+
        txa                             ; 2: on the opponent's chest
        eor     #2
        beq     @j1
        lda     #1 * 2 + JBASE
        bra     @mz
@j1:    lda     #1 * 2
        bra     @mz
:       cmp     #4
        bne     :+
        lda     #9 * 2                  ; 4: his lead hand
        bra     @own
:       lda     #19 * 2                 ; 1, 3: joint 19
@own:   cpx     #0
        beq     @mz
        clc
        adc     #JBASE
@mz:    sta     muzJ
        lda     tmp5
        cmp     #3
        bcc     @rift
        lda     #16                     ; 3, 4: the floor shakes
        sta     shakeT
        lda     #SFX_THUD
        jsl     playSfxL
        rts
@rift:  lda     #SFX_OVRUP              ; 1, 2: a rift tears open
        jsl     playSfxL
        rts

; X = fighter, every tick: Gravitational Edict - through its wind-up (pullList: char, move,
; from-frame, to-frame) a grounded opponent on their feet is dragged in toward him
PULL_V   = 3                            ; hu a tick
PULL_MIN = 40                           ; ... until this close
pullTick:
        .a16
        lda     fState,x
        cmp     #ST_ATTACK
        bne     @r
        lda     fChar,x
        and     #$00FF
        sta     tmp5
        phx
        ldy     #0
@lp:    tyx
        lda     f:pullList,x
        and     #$00FF
        cmp     #255
        beq     @no
        cmp     tmp5
        bne     @nx
        lda     f:pullList+1,x
        and     #$00FF
        plx
        phx
        cmp     fMove,x
        bne     @nx
        tyx
        lda     f:pullList+2,x
        and     #$00FF
        plx
        phx
        cmp     fFrame,x
        beq     :+
        bcs     @nx                     ; not yet
:       tyx
        lda     f:pullList+3,x
        and     #$00FF
        plx
        phx
        cmp     fFrame,x
        bcs     @go
@nx:    iny
        iny
        iny
        iny
        bra     @lp
@no:    plx
@r:     rts
@go:    plx
        txa
        eor     #2
        tay                             ; Y = the opponent
        lda     fY,y
        bne     @r                      ; in the air: out of its reach
        lda     fState,y
        cmp     #ST_FALL
        bcs     @r                      ; only on their feet (neutral, side, attack, hit, block)
        lda     fX,y
        sec
        sbc     fX,x
        bpl     @pos
        cmp     #$10000 - PULL_MIN
        bcs     @r
        lda     fX,y
        clc
        adc     #PULL_V
        sta     fX,y
        rts
@pos:   cmp     #PULL_MIN
        bcc     @r
        lda     fX,y
        sec
        sbc     #PULL_V
        sta     fX,y
        rts

; X = attacker in a throw's range check (engine.s): a grapple at range (farMask) reaches
; much further - tmp0 is the reach
FAR_GRAB = 70
grabReach:
        .a16
        phx
        phy
        lda     fMove,x
        and     #$00FF
        sta     tmp1
        lda     fChar,x
        and     #$00FF
        asl     a
        asl     a
        tax
        lda     tmp1
        cmp     #16
        bcc     :+
        inx
        inx
        sec
        sbc     #16
:       tay
        lda     f:farMask,x
:       dey
        bmi     :+
        lsr     a
        bra     :-
:       ply
        plx
        lsr     a
        bcc     @r
        lda     tmp0
        clc
        adc     #FAR_GRAB
        sta     tmp0
@r:     rtl

; X = defender, just hit by a move in fracList (otgLand): a tear opens under them - out of
; sight for FRAC_T ticks, then out of a second tear in the air in front of him (fracTick)
FRAC_T   = 16
FRAC_GAP = 44                           ; hu in front of him
FRAC_Y   = 60                           ; hu up
fracHit:
        .a16
        txa
        eor     #2
        tay                             ; Y = the attacker
        lda     fState,y
        cmp     #ST_ATTACK
        bne     @r
        lda     fChar,y
        and     #$00FF
        sta     tmp5
        phx
        ldx     #0
@lp:    lda     f:fracList,x
        and     #$00FF
        cmp     #255
        beq     @no
        cmp     tmp5
        bne     @nx
        lda     f:fracList+1,x
        and     #$00FF
        cmp     fMove,y
        beq     @go
@nx:    inx
        inx
        bra     @lp
@no:    plx
@r:     rts
@go:    plx
        lda     #FRAC_T
        sta     fFrac,x
        rts

; X = fighter, every tick: a fighter in a standing state (neutral, sidestep, block, getup,
; dizzy) is on the floor - whatever left them up in the air (a tear, a grapple cut short)
floatGuard:
        .a16
        lda     thrOn                   ; (the throne room's introduction: up on the platform;
        ora     selDisp                 ;  the select screen: lifted onto their panels' discs)
        bne     @r
        lda     fY,x
        beq     @r
        lda     fState,x
        cmp     #ST_NEUTRAL
        beq     @drop
        cmp     #ST_SIDE
        beq     @drop
        cmp     #ST_BLOCK
        beq     @drop
        cmp     #ST_GETUP
        beq     @drop
        cmp     #ST_DIZZY
        bne     @r
@drop:  stz     fY,x
        stz     fVY,x
@r:     rts

; X = fighter, every tick: a fractured fighter out of sight, then dropped back in
fracTick:
        .a16
        lda     fFrac,x
        bne     :+
        rts
:       cmp     #FRAC_T
        bne     @hold
        lda     fState,x                ; the tick after the blow: only a clean hit (they
        cmp     #ST_HIT                 ; reel or go up - not a block, not a trade) opens it
        beq     @hold
        cmp     #ST_AIR
        beq     @hold
        stz     fFrac,x
        rts
@hold:  dec     fFrac,x
        beq     @out
        lda     fState,x
        cmp     #ST_HIT
        beq     :+
        cmp     #ST_AIR
        beq     :+
        stz     fFrac,x                 ; (knocked out of it some other way: back in sight)
        stz     fHid,x
        rts
:       lda     #1
        sta     fHid,x
        rts
@out:   stz     fHid,x
        lda     #ST_AIR                 ; out of the second tear: falling, open to a juggle
        sta     fState,x
        lda     #AN_LAUNCHED
        jsl     setAnimL
        txa
        eor     #2
        tay                             ; Y = him
        lda     fFace,y
        and     #$00FF
        beq     :+
        lda     fX,y                    ; facing -x
        sec
        sbc     #FRAC_GAP
        bra     :++
:       lda     fX,y
        clc
        adc     #FRAC_GAP
:       sta     tmp0
        bpl     :+
        eor     #$FFFF
        inc     a
:       cmp     #STAGE_HALF - 8
        bcs     :+                      ; (against the wall: where they are)
        lda     tmp0
        sta     fX,x
:       lda     #FRAC_Y
        sta     fY,x
        stz     fVY,x
        lda     #SFX_OVRUP
        jsl     playSfxL
        lda     #1 * 2                  ; the tear's flash where they come out
        cpx     #0
        beq     :+
        clc
        adc     #JBASE
:       sta     muzJ
        lda     #7
        sta     muzT
        rts

; X = a shadow's pelvis joint index (0: fighter 0, else fighter 2): C set to skip it
shadowHide:
        .a16
        lda     thrOn                   ; (the throne room's introduction: up on the platform,
        beq     :+                      ;  no shadow on the floor below)
        cpx     #0
        beq     :+
        lda     fY+2
        beq     :+
        sec
        rtl
:       phx
        cpx     #0
        beq     :+
        ldx     #2
:       jsl     roofHide
        plx
        bcs     @r
        lda     fHid
        cpx     #0
        beq     :+
        lda     fHid+2
:       cmp     #1
@r:     rtl

; X = fighter turning to face the opponent: C set to keep the way they face
ambTurn:
        .a16
        lda     fHold,x
        beq     :+
        sec
        rtl
:       clc
        rtl

; ---------------------------------------------------------------- System Override (AEGIS-09)
; The move ovrTab names (Aegis's bA) arms it: OVR_ARM ticks of the activation (getting hit
; in them cancels it), then OVR_LEN ticks of the override itself:
;   - her palette swaps to the override glows (two, alternating: the energy pulsing), from
;     the variants after her two normal palettes (fighters.py ovrpal; ovrBuf, ovrNmi)
;   - her animations run faster (ovrAnim: one tick in three advances a frame early)
;   - her dashes are a quarter faster (dashMod)
;   - her hydraulic blows (MVF_HYD) do OVR_HYD/16 damage, her blade work OVR_BLD/16
;   - her inputs come from her override table (inTabO): the extra follow-ups
; Then she vents for OVR_VENT ticks (a grey, dimmed palette): blows on her do OVR_VNT/16.
; OVR_COOL ticks after it ends before she can override again: until then bA is only the pose.
OVR_ARM   = 24
OVR_LEN   = 420                 ; about 7 s
OVR_VENT  = 120
OVR_COOL  = 600
OVR_HYD   = 24                  ; x1.5
OVR_BLD   = 19                  ; x1.2
OVR_VNT   = 20                  ; x1.25 while venting

; from ambStart (X = fighter, mp = the move starting)
ovrStart:
        .a16
        phx
        lda     fChar,x
        and     #$00FF
        tax
        lda     f:ovrTab,x
        plx
        and     #$00FF
        cmp     fMove,x
        bne     @r
        lda     fOvr,x
        ora     fOvrC,x
        ora     fOvrV,x
        bne     @r                      ; already on, venting or recharging: only the pose
        lda     #OVR_ARM + OVR_LEN
        sta     fOvr,x
@r:     rts

; X = fighter: C set while the override itself is on (not while arming)
ovrOn:
        lda     fOvr,x
        beq     @no
        cmp     #OVR_LEN + 1
        bcs     @no
        sec
        rts
@no:    clc
        rts

; every tick (from ambTick)
ovrTick:
        lda     fOvrC,x
        beq     :+
        dec     fOvrC,x
:       lda     fOvrV,x
        beq     :+
        dec     fOvrV,x
:       lda     fOvr,x
        beq     @pal
        cmp     #OVR_LEN + 1
        bcc     @run
        lda     fState,x                ; arming: a hit cancels it
        cmp     #ST_ATTACK
        beq     :+
        stz     fOvr,x
        bra     @pal
:       dec     fOvr,x
        lda     fOvr,x
        cmp     #OVR_LEN
        bne     @pal
        lda     #SFX_OVRUP              ; on: the power-up
        jsl     playSfxL
        lda     #6
        sta     fFlash,x
        bra     @pal
@run:   dec     fOvr,x
        bne     @pal
        lda     #OVR_VENT               ; off: she vents
        sta     fOvrV,x
        lda     #OVR_COOL
        sta     fOvrC,x
        lda     #SFX_VENT
        jsl     playSfxL
@pal:   ; which palette: 0 normal (or the boss's phase: 4 / 5), 1 / 2 the override glows, 3 the vent
        jsr     bossBase
        ldy     fOvr,x
        beq     @v
        cpy     #OVR_LEN + 1
        bcc     :+
        lda     frameCount              ; arming: flickering on
        and     #2
        lsr     a
        bra     @v
:       lda     frameCount              ; on: pulsing
        lsr     a
        lsr     a
        lsr     a
        and     #1
        inc     a
        bra     @v
@v:     ldy     fOvrV,x
        beq     :+
        lda     #3
:       cmp     fOvrPv,x
        beq     @r
        sta     fOvrPv,x
        jsr     ovrPal
@r:     rts

; X = fighter, A = variant: copy its 16 colours to ovrBuf and have the NMI upload them
ovrPal:
        asl     a                       ; variant * 64 (each: player 1, mirror match)
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        sta     tmp0
        cpx     #0                      ; the second fighter in a mirror match: the alt colours
        beq     :+
        lda     fChar
        eor     fChar+2
        and     #$00FF
        bne     :+
        lda     tmp0
        clc
        adc     #32
        sta     tmp0
:       phx
        lda     fChar,x
        and     #$00FF
        sta     tmp1
        asl     a
        clc
        adc     tmp1                    ; *3: palTab's far addresses
        tay
        lda     palTab,y
        clc
        adc     tmp0
        sta     inP
        lda     palTab+2,y
        and     #$00FF
        sta     inP+2
        txa
        asl     a
        asl     a
        asl     a
        asl     a                       ; slot 0 / 2 -> ovrBuf + 0 / 32
        tax
        ldy     #0
:       lda     [inP],y
        sta     ovrBuf,x
        inx
        inx
        iny
        iny
        cpy     #32
        bne     :-
        plx
        lda     #1
        cpx     #0
        beq     :+
        lda     #2
:       tsb     ovrDirty
        rts

; round / match start: everything off; the next tick puts the normal palette back
ovrReset:
        stz     bossPh                  ; (the boss starts each round as The Emperor;
        inc     bossPh                  ; register-size free: called from either)
        stz     domTint                 ; (and the arena's own light, rewritten next frame)
        stz     domCur
        dec     domCur
        stz     fOvr
        stz     fOvr+2
        stz     fOvrV
        stz     fOvrV+2
        stz     fOvrC
        stz     fOvrC+2
        lda     #$FF
        sta     fOvrPv
        sta     fOvrPv+2
        php                             ; (BEYOND THE FOURTH WALL: the glass wiped)
        rep     #$20
        .a16
        stz     splTC
        stz     splT
        jsr     splClear
        stz     portT
        stz     portC
        plp
        rts

; fxUpload (A8, X16, screen blanked): the override's colours go up with each new frame of
; the fighters - for a fighter whose palette just changed (ovrDirty), and again for any
; fighter in an override colour (a fighter change reloads the normal ones under it)
ovrNmi:
        .a8
        lda     ovrDirty
        lsr     a
        bcs     :+
        lda     fOvrPv
        beq     :++
        cmp     #$FF
        beq     :++
:       lda     #$80
        ldx     #0
        jsr     @up
:       lda     ovrDirty
        and     #2
        bne     :+
        lda     fOvrPv+2
        beq     :++
        cmp     #$FF
        beq     :++
:       lda     #$90
        ldx     #32
        jsr     @up
:       stz     ovrDirty
        rtl
@up:    sta     CGADD
        ldy     #32
:       lda     ovrBuf,x
        sta     CGDATA
        inx
        dey
        bne     :-
        rts

; animStep, first: under the override one tick in three advances a frame early
ovrAnim:
        .a16
        jsr     bossFast                ; (the boss's last phase: faster too)
        bcs     :+
        jsr     ovrOn
        bcc     @r
:
        lda     fTick,x
        and     #3
        cmp     #2
        bne     @r
        inc     fTick,x
@r:     rtl

; tryCancel: tmp4 = the move the string picked -> C set when it is one of the override's
; follow-ups (ovrMask: a bit per move, per character), so no auto-double takes its place
ovrKeep:
        .a16
        jsr     ovrOn
        bcc     @r
        phx
        lda     fChar,x
        and     #$00FF
        asl     a
        asl     a
        sta     tmp5
        lda     tmp4
        cmp     #16
        bcc     :+
        inc     tmp5
        inc     tmp5
        sec
        sbc     #16
:       tay
        ldx     tmp5
        lda     f:ovrMask,x
:       dey
        bmi     :+
        lsr     a
        bra     :-
:       plx
        lsr     a                       ; C = the move's bit
@r:     rtl

; findMove: Y = character * 2 -> A = its input table (the override table while it is on)
inPick:
        .a16
        jsr     ovrOn
        bcs     :+
        lda     inTab,y
        rtl
:       phx
        tyx
        lda     f:inTabO,x
        plx
        rtl

; ---------------------------------------------------------------- THE ROOFTOP: the drop
; The Rooftop's stage Fatality.  When the match-deciding KO lands on an airborne opponent
; in an ULTRA COMBO (ULTRA_HITS hits or more) on the Rooftop, they don't go dizzy: they are
; knocked clean off the building.  Phase 1: they fly out over the nearer edge (the walls
; are off: bounds) and drop out of sight.  Phase 2: the view cuts to THE DROP (the street
; at the tower's foot, a hidden arena): they fall the height of the screen and hit the
; road; a wide pool of blood spreads under them; FATALITY.  Phase 3: back to the roof,
; where the round ends as a ring-out with FATALITY and the winner's pose.
; finPhase 4 holds the clock and the round's KO / ring-out checks while it plays.
ULTRA_HITS = 21                ; the ULTRA COMBO rank (engine.s rankTab)
ROOF_EDGE  = 320                ; the roof's edges, hu from the centre (tools/stage_rooftop.py EDGE)
ROOF_FLYV  = 11                 ; hu a tick out over the edge
DROP_X     = 12                 ; where they fall past the tower's corner in THE DROP
DROP_Y     = 230                ; from how high (above the top of the view)

; X = the fighter about to go dizzy, Y = the attacker -> C set when the drop takes over
roofCheck:
        .a16
        lda     gmode
        cmp     #GM_PRACT
        beq     @no
        lda     arena
        cmp     #ARENA_ROOF
        bne     @no
        lda     roofDbg                 ; (test hook: any combo will do)
        bne     :+
        lda     fCombo,y
        cmp     #ULTRA_HITS - 1         ; (the blow being resolved counts too)
        bcc     @no
:
        lda     fY,x
        beq     @no
        bmi     @no
        stx     roofV
        lda     #1
        sta     roofT
        stz     roofHid
        lda     #4
        sta     finPhase
        stz     fHP,x
        lda     #1
        sta     hudChg
        lda     #ST_WIN                 ; (a state that does nothing: the drop moves them)
        sta     fState,x
        lda     #AN_LAUNCHED
        jsl     setAnimL
        stz     fPush,x
        lda     #0
        sta     fPush,y
        lda     #56                     ; up and away: 1/16 hu a tick
        sta     roofVY
        lda     fX,x                    ; out over the edge on their side of the attacker
        sec
        sbc     fX,y
        bne     :+
        lda     fFace,y
        and     #$0080
        beq     :+
        lda     #$FFFF
:       sta     roofDir
        lda     #12
        sta     hitStop
        jsr     roofScream
        sec
        rtl
@no:    clc
        rtl

; the victim's death cry (their voice's third sound), else the heavy hit
roofScream:
        phx
        ldx     roofV
        lda     fChar,x
        and     #$00FF
        tax
        lda     voiceTab,x
        and     #$00FF
        beq     :+
        inc     a
        inc     a
        bra     :++
:       lda     #SFX_HITHV
:       jsl     playSfxL
        plx
        rts

; every tick (from ambTick, fighter 0's): run the drop
roofTick:
        .a16
        lda     roofT
        bne     :+
        lda     roofHid                 ; after it: the fallen fighter stays hidden until
        beq     @r                      ; the next round puts them back on their feet
        ldy     roofV
        lda     fState,y
        cmp     #ST_RINGOUT
        beq     @r
        stz     roofHid
@r:     rtl
:       inc     roofT
        phx
        ldx     roofV
        lda     roofPh
        bne     :+
        jsr     roofFly
        bra     @x
:       cmp     #1
        bne     :+
        jsr     roofFall
        bra     @x
:       jsr     roofEnd
@x:     plx
        rtl

; phase 0: out over the edge and down out of sight.  X = victim
roofFly:
        lda     roofDir                 ; across the roof
        bmi     :+
        lda     fX,x
        clc
        adc     #ROOF_FLYV
        bra     :++
:       lda     fX,x
        sec
        sbc     #ROOF_FLYV
:       sta     fX,x
        bpl     :+                      ; past the edge yet?
        eor     #$FFFF
        inc     a
:       cmp     #ROOF_EDGE + 8
        lda     roofVY
        bcs     @over
        sec                             ; over the roof: a long, flat arc
        sbc     #2
        sta     roofVY
        jsr     @mv
        lda     fY,x
        cmp     #24
        bpl     @rts                    ; (signed: still clear of the roof)
        lda     #24
        sta     fY,x
@rts:   rts
@over:  sec                             ; nothing under them: down
        sbc     #7
        sta     roofVY
        jsr     @mv
        lda     fY,x
        bpl     @rts
        cmp     #.loword(-260)
        bcs     @rts
        ; out of sight below the roof: cut to the street
        phx
        jsl     dispOffL
        lda     #ARENA_FALL
        sta     arena
        jsl     loadStageL
        jsl     dispOnL
        plx
        lda     #DROP_X
        sta     fX,x
        txa
        eor     #2
        tay
        lda     #DROP_X                 ; the attacker waits out of sight overhead (and out of the way)
        sta     fX,y
        lda     #100
        sta     fY,y
        lda     #ST_WIN
        sta     fState,y
        tya
        jsr     roofBit
        sta     roofHid
        lda     #DROP_Y
        sta     fY,x
        stz     fVY,x
        lda     #1
        sta     fAir,x
        lda     #ST_FINISHED            ; (it falls them and lands them: thud, down)
        sta     fState,x
        lda     #AN_LAUNCHED
        jsl     setAnimL
        lda     #1
        sta     roofPh
        stz     roofT2
        rts
@mv:    lda     roofVY                  ; fY += roofVY / 16 (signed)
        cmp     #$8000
        ror     a
        cmp     #$8000
        ror     a
        cmp     #$8000
        ror     a
        cmp     #$8000
        ror     a
        clc
        adc     fY,x
        sta     fY,x
        rts

; A = slot (0 / 2) -> its bit in roofHid (1 / 2)
roofBit:
        lsr     a
        inc     a
        rts

; phase 1: the fall in THE DROP, the impact, the pool.  X = victim
roofFall:
        lda     roofT2
        bne     @after
        lda     fAir,x
        beq     :+
        rts
:       ; they hit the road
        lda     #SFX_HITHV
        jsl     playSfxL
        lda     #20
        sta     hitStop
        lda     #8
        sta     fFlash,x
        txa
        beq     :+
        lda     #JBASE
:       clc
        adc     #8                      ; their head joint (+2): the pool spreads from it
        sta     goreJ
        lda     #1
        sta     poolT
        sta     bigPool
        sta     roofT2
        rts
@after: inc     roofT2
        lda     roofT2
        cmp     #50
        bne     :+
        phx
        ldy     #.loword(txtFin)
        jsl     setMsgL
        lda     #SFX_GONG
        jsl     playSfxL
        plx
:       lda     roofT2
        cmp     #230
        bcc     :+
        lda     #2
        sta     roofPh
:       rts

; phase 2: back on the roof; the round ends as a ring-out (FATALITY).  X = victim
roofEnd:
        phx
        jsl     dispOffL
        lda     #ARENA_ROOF
        sta     arena
        jsl     loadStageL
        jsl     dispOnL
        plx
        txa
        eor     #2
        tay
        lda     #0
        sta     fY,y
        lda     #ST_NEUTRAL
        sta     fState,y
        lda     #.loword(-300)
        sta     fY,x
        stz     fVY,x
        stz     fAir,x
        lda     #ST_RINGOUT
        sta     fState,x
        txa
        jsr     roofBit
        sta     roofHid                 ; (they are gone from the roof)
        stz     poolT
        stz     bigPool
        stz     goreJ
        stz     roofPh
        stz     roofT
        lda     #3
        sta     finPhase
        ldy     #0
        jsl     setMsgL
        rts

; X = slot: C set when the drop has it out of sight
roofHide:
        .a16
        lda     roofHid
        beq     @no
        txa
        beq     :+
        lda     #2
        bra     :++
:       lda     #1
:       and     roofHid
        beq     @no
        sec
        rtl
@no:    clc
        rtl

; poolSpr, before it draws (tmp6 left edge, tmp1 y, tmp7 the pool's stage): in THE DROP the
; pool is far bigger - three more copies, to either side and in front
poolWide:
        .a16
        lda     bigPool
        beq     @r
        lda     tmp6
        pha
        lda     tmp1
        pha
        lda     tmp6
        sec
        sbc     #40
        jsr     @row
        pla
        pha
        sta     tmp1
        lda     tmp6
        clc
        adc     #80
        jsr     @row
        pla
        pha
        clc
        adc     #6
        sta     tmp1
        lda     tmp6
        sec
        sbc     #60
        jsr     @row
        pla
        sta     tmp1
        pla
        sta     tmp6
@r:     rtl
@row:   sta     tmp6                    ; one 64-px pool at tmp6, tmp1
        ldy     #0
@cell:  phy
        tya
        clc
        adc     tmp7
        tax
        lda     f:poolTiles,x
        ora     #(3 << 9) | $3000
        sta     tmp2
        lda     tmp6
        sta     tmp0
        stz     tmp3
        jsl     emitSprL
        lda     tmp6
        clc
        adc     #16
        sta     tmp6
        ply
        iny
        iny
        cpy     #8
        bne     @cell
        rts

; ---------------------------------------------------------------- fight stats
; a new match: clear this fight's tallies
statReset:
        .a16
        jsr     ovrReset
        stz     splHid
        stz     isTime
        stz     isCombos
        stz     isBest
        stz     isDmg
        stz     isTaken
        stz     isPerf
        rtl

; a combo of 3+ by player 1 in the tournament (its length pushed by the caller)
statCombo:
        .a16
        inc     tCombos
        inc     isCombos
        lda     4,s                     ; (pha, then jsl's 3 bytes)
        cmp     isBest
        bcc     :+
        sta     isBest
:       rtl

; a round decided (phEnd): the damage each way, perfect rounds
statRound:
        .a16
        jsr     ovrReset
        lda     scene
        ora     gmode
        bne     @r
        lda     #HPMAX
        sec
        sbc     fHP+2
        clc
        adc     isDmg
        sta     isDmg
        lda     #HPMAX
        sec
        sbc     fHP
        clc
        adc     isTaken
        sta     isTaken
        lda     winner
        bne     @r
        lda     fHP
        cmp     #HPMAX
        bne     @r
        inc     isPerf
        inc     tPerf
@r:     rtl

; ---------------------------------------------------------------- entry
; the tournament match is over (phMatch): champion, or the intermission
interEnter:
        .a16
        stz     bossIT                  ; (the next fight with the boss: his entrance again)
        stz     thrS
        stz     splHid                  ; (his Fatality's thrown body: back on its panel)
        stz     fHid
        stz     fHid+2
        lda     thrSeen                 ; (the introduction seen: kept in battery RAM)
        beq     :+
        cmp     #2
        beq     :+
        lda     #2
        sta     thrSeen
        jsl     saveRecordsL
:
        lda     fWins
        sta     isWins
        lda     fWins+2
        sta     isWins+2
        lda     fWins
        cmp     #2
        bcs     @won
        lda     #IM_LOST
        sta     interMode
        inc     tLoss
        bra     @show
@won:   inc     ladder
        lda     ladder
        cmp     #LADDER_LEN + 1         ; (after the last of the ladder: the Sovereign)
        bcc     :+
        lda     #IM_CHAMP               ; the last one: the champion (ending.s)
        sta     interMode
        stz     chPh
        bra     @show
:       lda     #IM_WON
        sta     interMode
        jsl     oppCharL
        sta     fChar+2
@show:  lda     ladder                  ; the pole's window (INT_CELLS of the ladder): the next
        sec                             ; opponent no higher than its fifth cell
        sbc     #4
        bpl     :+
        lda     #0
:       cmp     #LADDER_LEN - INT_CELLS + 1
        bcc     :+
        lda     #LADDER_LEN - INT_CELLS
:       sta     iWs
        lda     #SC_SELECT
        sta     scene
        lda     #2
        sta     selPhase
        lda     #1
        sta     selDone                 ; (player 1's frame steady, the CPU's pulsing)
        stz     selDone+2
        stz     selHide
        stz     selHide+2
        stz     selT
        stz     demo
        stz     paused
        MA8
        lda     #1
        sta     palDirty
        sta     shapeDirty
        MA16
        jsl     newRoundL
        jsl     enterSelL               ; (its hook loads the intermission's art: interVram)
        lda     interMode               ; the champion: the result kept (battery RAM: the GSU
        cmp     #IM_CHAMP               ;  is idle after the display switch)
        bne     :+
        jsr     recAdd
        lda     #1                      ; (and the Sovereign's panel is the results')
        sta     selHide+2
:       jsl     selPlaceL
        ldx     #0                      ; the winner celebrates, the other waits
        lda     #AN_WIN
        ldy     interMode
        cpy     #IM_LOST
        bne     :+
        lda     #AN_IDLE
:       jsl     setAnimL
        ldx     #2
        lda     #AN_IDLE
        ldy     interMode
        cpy     #IM_LOST
        bne     :+
        lda     #AN_WIN
:       jsl     setAnimL
        jsr     interMusic
        stz     iT
        stz     iSel
        lda     #INT_SECS * 60
        ldy     interMode
        cpy     #IM_CHAMP
        bne     :+
        lda     #0                      ; (the champion: no countdown)
:       sta     iCount
        lda     ladder                  ; the marker: beside the opponent just beaten,
        ldy     interMode               ; then up to the next
        cpy     #IM_WON
        bne     :+
        dec     a
:       cpy     #IM_CHAMP
        bne     :+
        lda     #LADDER_LEN             ; (the champion: on the Sovereign's own cell)
:       jsr     cellY
        sta     iY
        jsl     selPulseL
        jsr     interDraw
        rtl

; A = ladder slot -> A = its portrait's top line on screen
cellY:
        .a16
        sec
        sbc     iWs                     ; (its cell in the pole's window)
        sta     tmp0                    ; row INT_ROW0 - 3 * cell
        asl     a
        adc     tmp0
        eor     #$FFFF
        sec
        adc     #INT_ROW0
        asl     a
        asl     a
        asl     a
        rts

; A = ladder slot -> A = the fighter there (the player's next ones, in order)
slotChar:
        .a16
        sec
        adc     fChar                   ; char + 1 + slot
        and     #$00FF
:       cmp     #NPLAY
        bcc     :+
        sbc     #NPLAY
        bra     :-
:       rts

; ---------------------------------------------------------------- video (forced blank)
; from enterSelectDisplay (display off): the pole's portraits, the backdrop with the
; pole, the player's marker and its palette, the scroll
interVram:
        .a16
        MA8
        lda     #$80
        sta     VMAIN
        MA16
        ldx     #$3000                  ; BG1: clear, then the ladder
        stx     VMADDL
        ldx     #1024
:       stz     VMDATAL
        dex
        bne     :-
        lda     iWs                     ; slot: the window's INT_CELLS
        sta     tmp5
@slot:  lda     tmp5
        jsr     slotChar
        sta     tmp0                    ; * 36: its 9 map words, then 9 shaded (beaten)
        asl     a
        asl     a
        asl     a
        adc     tmp0
        asl     a
        asl     a
        tax
        lda     tmp5
        cmp     ladder
        bcs     :+
        txa
        clc
        adc     #18
        tax
:
        lda     tmp5
        sec
        sbc     iWs
        sta     tmp0
        asl     a
        adc     tmp0
        eor     #$FFFF
        sec
        adc     #INT_ROW0               ; top row
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        clc
        adc     #$3000 + INT_COL
        sta     tmp6
        ldy     #3
@row:   lda     tmp6
        sta     VMADDL
        lda     f:sel_portmap,x
        sta     VMDATAL
        lda     f:sel_portmap+2,x
        sta     VMDATAL
        lda     f:sel_portmap+4,x
        sta     VMDATAL
        txa
        clc
        adc     #6
        tax
        lda     tmp6
        clc
        adc     #32
        sta     tmp6
        dey
        bne     @row
        inc     tmp5
        lda     tmp5
        sec
        sbc     iWs
        cmp     #INT_CELLS
        bcc     @slot
        ; BG2: the backdrop with the pole
        ldx     #$3800
        stx     VMADDL
        MA8
        ldx     #$1801
        stx     DMAP0
        ldx     #.loword(int_bg2_map)
        stx     A1T0L
        lda     #^int_bg2_map
        sta     A1B0
        ldx     #32 * 28 * 2
        stx     DAS0L
        lda     #$01
        sta     MDMAEN
        MA16
        ; the marker: the player's portrait, 3 rows of 3 tiles
        lda     fChar
        and     #$00FF
        xba                             ; * 320
        sta     tmp0
        lsr     a
        lsr     a
        clc
        adc     tmp0
        clc
        adc     #.loword(sel_thumb)
        sta     tmp6                    ; source
        lda     #$6000 + THUMB_T * 16
        sta     tmp7                    ; destination
        ldy     #3
@tr:    lda     tmp7
        sta     VMADDL
        lda     tmp6
        sta     A1T0L
        MA8
        lda     #^sel_thumb
        sta     A1B0
        ldx     #96
        stx     DAS0L
        lda     #$01
        sta     MDMAEN
        MA16
        lda     tmp6
        clc
        adc     #96
        sta     tmp6
        lda     tmp7
        clc
        adc     #16 * 16                ; the next row of the name table
        sta     tmp7
        dey
        bne     @tr
        MA8
        lda     #$E0                    ; its palette: OBJ palette 6
        sta     CGADD
        ldx     #$2200
        stx     DMAP0
        ldx     tmp6                    ; (right after the tiles)
        stx     A1T0L
        lda     #^sel_thumb
        sta     A1B0
        ldx     #32
        stx     DAS0L
        lda     #$01
        sta     MDMAEN
        lda     #256 - INT_DX           ; the pole's cells sit INT_DX px right of the tile grid
        sta     BG1HOFS
        stz     BG1HOFS
        lda     #$FF
        sta     BG1VOFS
        stz     BG1VOFS
        MA16
        rtl

; ---------------------------------------------------------------- sprites (from selSprites)
; the player 1 frame round the marker, the marker, the CPU frame round the next one
interSprites:
        .a16
        lda     #THUMB_X - 4
        sta     tmp0
        lda     iY
        sec
        sbc     #4
        sta     tmp1
        lda     #CUR_T1 | (4 << 9) | $3000
        sta     tmp2
        lda     #1
        sta     tmp3
        jsl     emitSprL
        lda     #THUMB_X
        sta     tmp0
        lda     iY
        sta     tmp1
        lda     #THUMB_T | (THUMB_PAL << 9) | $3000
        sta     tmp2
        lda     #1
        sta     tmp3
        jsl     emitSprL
        lda     ladder
        jsr     cellY
        sec
        sbc     #4
        sta     tmp1
        lda     #POLE_X - 4
        sta     tmp0
        lda     #CUR_TC | (5 << 9) | $3000
        sta     tmp2
        lda     #1
        sta     tmp3
        jsl     emitSprL
        rtl

; ---------------------------------------------------------------- per tick (from selectTick)
interTick:
        .a16
        inc     iT
        lda     interMode
        cmp     #IM_CHAMP
        bne     :+
        jmp     champTick
:        lda     interMode               ; won: the marker climbs first
        cmp     #IM_WON
        bne     @count
        lda     iT
        cmp     #INT_HOLD
        bcc     @input
        bne     :+
        lda     #SFX_SELECT
        jsl     playSfxL
:       lda     iT
        cmp     #INT_HOLD + INT_SLIDE
        bcs     :+
        sec                             ; y = from - 24 * t / 32
        sbc     #INT_HOLD
        sta     tmp0
        asl     a
        adc     tmp0
        lsr     a
        lsr     a                       ; * 3 / 4
        sta     tmp0
        lda     ladder
        dec     a
        jsr     cellY
        sec
        sbc     tmp0
        sta     iY
        bra     @input
:       bne     @count
        lda     ladder                  ; arrived
        jsr     cellY
        sta     iY
        lda     #SFX_HIT
        jsl     playSfxL
        jsr     interDraw               ; (now with the count)
@count: lda     iCount
        beq     @input
        dec     iCount
        bne     :+
        lda     interMode               ; time's up: on to the fight, or game over
        cmp     #IM_WON
        beq     @go
        brl     @quit
:       lda     iCount
        sta     WRDIVL
        MA8
        lda     #60
        sta     WRDIVB
        MA16
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        lda     RDMPYL                  ; a whole second: redraw the count
        bne     @input
        jsr     interDraw
@input: lda     padP
        and     #(PAD_LEFT | PAD_RIGHT | PAD_UP | PAD_DOWN)
        beq     :+
        lda     iSel
        eor     #1
        sta     iSel
        lda     #SFX_SELECT
        jsl     playSfxL
        jsr     interDraw
        rtl
:       lda     padP
        and     #(PAD_A | PAD_START)
        bne     :+
        rtl
:       lda     #SFX_CONFIRM
        jsl     playSfxL
        lda     iSel
        bne     @quit
@go:    lda     interMode               ; FIGHT! (a random arena, as from the select screen)
        cmp     #IM_LOST
        bne     :+
        inc     tCont                   ; (a retry: counted against the tournament)
:       stz     interMode
        stz     selPhase
        stz     selDone
        stz     selDone+2
        jsl     rngStepL
        lda     rng
        and     #$00FF
:       cmp     #NARENA
        bcc     :+
        sbc     #NARENA
        bra     :-
:       sta     arena
        jsl     enterFightL
        stz     scene
        jsl     newMatchL
        rtl
@quit:  stz     interMode               ; forfeit: game over
        stz     selPhase
        stz     selDone
        stz     selDone+2
        jsl     toMenuL
        rtl

; ---------------------------------------------------------------- text
ATT_W = $2000
ATT_R = $2400
ATT_B = $2800
ATT_G = $2C00

; A = row * 32 + col, X = text in this bank, scrAttr
iStr:
        .a16
        asl     a
        sta     tmp4
        stx     sp
        MA8
        lda     #^iStr
        sta     sp+2
        MA16
        ldx     tmp4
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
@end:   rts

; A = row * 32 + col of the LAST character: numBuf (bank 0 RAM), right-aligned
iNumR:
        .a16
        sta     tmp4
        ldy     #0
:       lda     numBuf,y
        and     #$00FF
        beq     :+
        iny
        bra     :-
:       tya                             ; start = last - len + 1
        eor     #$FFFF
        sec
        adc     tmp4
        inc     a
        asl     a
        tax
        ldy     #0
:       lda     numBuf,y
        and     #$00FF
        beq     :+
        sec
        sbc     #32
        ora     scrAttr
        sta     f:scrBuf,x
        inx
        inx
        iny
        bra     :-
:       rts

; A = row * 32 + col, Y = fighter: its name (7 chars, from fighterNames)
iName:
        .a16
        asl     a
        sta     tmp4
        tya
        and     #$00FF
        sta     tmp0
        asl     a
        asl     a
        asl     a
        sec
        sbc     tmp0
        tay                             ; * 7
        ldx     tmp4
        lda     #7
        sta     tmp5
:       tyx
        lda     f:fighterNames,x
        ldx     tmp4
        and     #$00FF
        sec
        sbc     #32
        ora     scrAttr
        sta     f:scrBuf,x
        inc     tmp4
        inc     tmp4
        iny
        dec     tmp5
        bne     :-
        rts

; label (white) at row, col 1; then A = value (gold) right-aligned to col 9
; (columns 10-13 are the player's marker's)
; Y = row, X = label
iStat:
        .a16
        pha
        lda     #ATT_W
        sta     scrAttr
        tya
        sta     tmp7
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        inc     a
        jsr     iStr
        lda     #ATT_G
        sta     scrAttr
        pla
        jsl     numStrL
        lda     tmp7
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        clc
        adc     #9
        jmp     iNumR

; the whole text layer
interDraw:
        .a16
        lda     #1
        sta     selBusy                 ; (the NMI must not upload a half-drawn layer)
        ldx     #0
        lda     #$2000
:       sta     f:scrBuf,x
        inx
        inx
        cpx     #32 * 28 * 2
        bne     :-
        lda     interMode
        cmp     #IM_CHAMP
        bne     :+
        jmp     champDraw               ; (the champion's screen: ending.s)
:       ; title
        lda     #ATT_G
        sta     scrAttr
        lda     interMode
        cmp     #IM_WON
        bne     :+
        ldx     #.loword(itCleared)     ; "STAGE n CLEARED!"
        lda     #1 * 32 + 8
        jsr     iStr
        lda     ladder                  ; (the stage just won: ladder, 1-based)
        clc
        adc     #'0' - 32
        ora     scrAttr
        sta     f:scrBuf + (1 * 32 + 14) * 2
        bra     @names
:       ldx     #.loword(itDefeat)
        lda     #1 * 32 + 12
        jsr     isFinal
        bne     :+
        ldx     #.loword(itUnbroken)    ; (the Sovereign: THE DOMINION REMAINS UNBROKEN)
        lda     #1 * 32 + 2
:       jsr     iStr
@names: lda     #ATT_R                  ; the panels' name plates
        sta     scrAttr
        ldy     fChar
        lda     #2 * 32 + 4
        jsr     iName
        lda     #ATT_B
        sta     scrAttr
        ldy     fChar+2
        lda     #2 * 32 + 21
        jsr     iName
        ; the last fight's stats (left panel)
        lda     isTime
        jsl     timeStrL
        lda     #ATT_W
        sta     scrAttr
        ldx     #.loword(isLTime)
        lda     #15 * 32 + 1
        jsr     iStr
        lda     #ATT_G
        sta     scrAttr
        lda     #15 * 32 + 9
        jsr     iNumR
        lda     #ATT_W
        sta     scrAttr
        ldx     #.loword(isLRnd)
        lda     #16 * 32 + 1
        jsr     iStr
        lda     #ATT_G
        sta     scrAttr
        lda     isWins
        clc
        adc     #'0' - 32
        ora     scrAttr
        sta     f:scrBuf + (16 * 32 + 7) * 2
        lda     #'-' - 32
        ora     scrAttr
        sta     f:scrBuf + (16 * 32 + 8) * 2
        lda     isWins+2
        clc
        adc     #'0' - 32
        ora     scrAttr
        sta     f:scrBuf + (16 * 32 + 9) * 2
        lda     isCombos
        ldx     #.loword(isLCmb)
        ldy     #17
        jsr     iStat
        lda     isBest
        ldx     #.loword(isLBest)
        ldy     #18
        jsr     iStat
        lda     isDmg
        ldx     #.loword(isLDmg)
        ldy     #19
        jsr     iStat
        lda     isTaken
        ldx     #.loword(isLTak)
        ldy     #20
        jsr     iStat
        ; the right panel: who's next (or who won), the stage
        jsr     isFinal                 ; (lost to the Sovereign: the tournament so far)
        bne     :+
        jsr     tourStats
        brl     @cnt
:       lda     #ATT_W
        sta     scrAttr
        ldx     #.loword(itNext)
        lda     interMode
        cmp     #IM_WON
        beq     :+
        ldx     #.loword(itBeat)
:       lda     #15 * 32 + 19
        jsr     iStr
        lda     #ATT_B
        sta     scrAttr
        ldy     fChar+2
        lda     #17 * 32 + 21
        jsr     iName
        lda     #ATT_W
        sta     scrAttr
        lda     fChar+2                 ; (the Sovereign: the final stage)
        and     #$00FF
        cmp     #NFIGHTER - 1
        bne     :+
        ldx     #.loword(itFinal)
        lda     #19 * 32 + 20
        jsr     iStr
        bra     @stg
:       ldx     #.loword(itStage)       ; "STAGE n/N"
        lda     #19 * 32 + 20
        jsr     iStr
        lda     ladder
        inc     a
        jsl     numStrL
        lda     #19 * 32 + 26
        jsr     iNumR
        lda     #LADDER_LEN
        jsl     numStrL
        lda     #19 * 32 + 29
        jsr     iNumR
@stg:
        lda     isPerf
        beq     :+
        lda     #ATT_G
        sta     scrAttr
        ldx     #.loword(itPerf)
        lda     #20 * 32 + 21
        jsr     iStr
:
@cnt:   ; the bottom band, either side of the pole: the countdown on the left (clear of
        ; the marker, columns 10-13), the choice on the right
        lda     #ATT_W
        sta     scrAttr
        ldx     #.loword(itCont)
        lda     interMode
        cmp     #IM_WON
        bne     :+
        lda     iT
        cmp     #INT_HOLD + INT_SLIDE
        bcc     @menu                   ; (won, still climbing: no count yet)
        ldx     #.loword(itNextIn)
:       lda     #22 * 32 + 1
        jsr     iStr
        lda     iCount                  ; seconds left, rounded up
        clc
        adc     #59
        sta     WRDIVL
        MA8
        lda     #60
        sta     WRDIVB
        MA16
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        lda     RDDIVL
        jsl     numStrL
        lda     #ATT_G
        sta     scrAttr
        lda     #24 * 32 + 5
        jsr     iNumR
@menu:  ; the choice: CONTINUE / RETRY over FORFEIT
        ldx     #.loword(itGo)
        lda     interMode
        cmp     #IM_WON
        beq     :+
        ldx     #.loword(itRetry)
:       lda     #ATT_W
        ldy     iSel
        bne     :+
        lda     #ATT_G
:       sta     scrAttr
        lda     #22 * 32 + 21
        jsr     iStr
        lda     #ATT_W
        ldy     iSel
        beq     :+
        lda     #ATT_G
:       sta     scrAttr
        ldx     #.loword(itQuit)
        lda     #24 * 32 + 21
        jsr     iStr
        lda     #ATT_G                  ; the cursor
        sta     scrAttr
        ldx     #.loword(itCur)
        lda     #22 * 32 + 19
        ldy     iSel
        beq     :+
        lda     #24 * 32 + 19
:       jsr     iStr
        lda     #ATT_W
        sta     scrAttr
        ldx     #.loword(itHelp)
        lda     #26 * 32 + 19
        jsr     iStr
        stz     selBusy
        lda     #1
        sta     scrDirty
        rts

itCleared: .byte "STAGE   CLEARED!", 0
itDefeat:  .byte "DEFEATED", 0
itNext:    .byte "NEXT FIGHTER", 0
itBeat:    .byte "DEFEATED BY", 0
itStage:   .byte "STAGE  /", 0
itFinal:   .byte "FINAL STAGE", 0
itPerf:    .byte "PERFECT!", 0
itNextIn:  .byte "FIGHT IN", 0
itCont:    .byte "CONTINUE?", 0
itGo:      .byte "CONTINUE", 0
itRetry:   .byte "RETRY", 0
itQuit:    .byte "FORFEIT", 0
itCur:     .byte ">", 0
itHelp:    .byte "A: OK", 0
isLTime:   .byte "TIME", 0
isLRnd:    .byte "ROUND", 0
isLCmb:    .byte "COMBO", 0
isLBest:   .byte "BEST", 0
isLDmg:    .byte "DEALT", 0
isLTak:    .byte "TAKEN", 0

.segment "CODE"

.segment "BANK3"
; =============================================================================
; THE SOVEREIGN: the boss (the last fighter in the roster, BOSS = NFIGHTER - 1)
; Three phases by his health: I THE EMPEROR (100-65%), II DOMINION UNLEASHED (65-30%),
; III BEYOND REALITY (30-0%).  Each new phase stops the fight for a moment - the floor
; shakes, light bursts off him, its name goes up - and changes him: his colours (cracked,
; then breaking apart: ovrpal variants 4, 5), his music (phase II on), and, when the CPU has
; him, what he does: from phase II he takes up Absolute Dominion whenever it is ready and
; folds space (Sovereign Passage) more often; in phase III he moves faster still and throws
; Rift Lances at anyone keeping their distance.
; =============================================================================
BOSS     = NFIGHTER - 1
BOSS_P2  = HPMAX * 65 / 100
BOSS_P3  = HPMAX * 30 / 100

; X = fighter, every tick (ambTick)
bossTick:
        .a16
        lda     finPhase                ; (a finisher: BEYOND THE FOURTH WALL's machinery)
        cmp     #2
        bcc     :+
        jmp     splTick
:       lda     fChar,x
        and     #$00FF
        cmp     #BOSS
        beq     :+
        rts
:       jsr     portTick                ; (his portal)
        lda     fState,x                ; his victory, his defeat
        cmp     #ST_WIN
        bne     :+
        jmp     bossWin
:       cmp     #ST_KO
        bne     :+
        jmp     bossLose
:       stz     bossWT
        stz     bossKT
        stz     bossGone
        lda     thrOn                   ; (the throne room's introduction: its light is its own)
        bne     :++
        lda     #0                      ; the arena's light: Dominion's magenta while it's on
        jsr     ovrOn
        bcc     :+
        lda     frameCount
        lsr     a
        lsr     a
        lsr     a
        and     #1
        inc     a
:       sta     domTint
:       lda     phase
        cmp     #PH_FIGHT
        beq     :+
        rts
:       ; his phase from his health
        lda     #1
        ldy     fHP,x
        cpy     #BOSS_P2 + 1
        bcs     @ph
        lda     #2
        cpy     #BOSS_P3 + 1
        bcs     @ph
        lda     #3
@ph:    cmp     bossPh
        beq     @cpu
        bcc     @cpu                    ; (never back down a phase within a round)
        sta     bossPh
        jsr     bossShift
@cpu:   ; the CPU's boss: only player 2, only on his feet with nothing going on
        cpx     #2
        bne     @r0
        lda     p2Human
        ora     scene
        bne     @r0
        lda     fState,x
        bne     @r0                     ; (ST_NEUTRAL only)
        lda     finPhase                ; (FINISH THEM: the AI's Fatality, engine.s aiThink)
        bne     @r0
        lda     hitStop
        bne     @r0
        lda     bossPh
        cmp     #2
        bcs     :+
@r0:    rts
:
        ; II and III: Absolute Dominion whenever it is ready
        lda     fOvr,x
        ora     fOvrV,x
        ora     fOvrC,x
        bne     @pass
        phx
        lda     fChar,x
        and     #$00FF
        tax
        lda     f:ovrTab,x
        plx
        and     #$00FF
        cmp     #255
        beq     @pass
        jsl     startAttackL
        rts
@pass:  ; folding space: now and then, when it's ready (more often in III)
        lda     fAmbC,x
        bne     @lance
        jsl     rngStepL
        lda     rng
        and     #$003F
        ldy     bossPh
        cpy     #3
        bne     :+
        and     #$001F
:       cmp     #0
        bne     @lance
        lda     #BOSS_PASS
        jsl     startAttackL
        rts
@lance: ; III: a Rift Lance at anyone keeping their distance
        lda     bossPh
        cmp     #3
        bne     @r
        lda     fX
        sec
        sbc     fX+2
        bpl     :+
        eor     #$FFFF
        inc     a
:       cmp     #90
        bcc     @r
        lda     rng
        and     #$0018
        bne     @r
        lda     #BOSS_LANCE
        jsl     startAttackL
@r:     rts

; the fight stops for a moment: the shift into the new phase (bossPh)
bossShift:
        .a16
        lda     #40
        sta     hitStop
        lda     #36
        sta     shakeT
        lda     #20
        sta     fFlash,x
        lda     #1 * 2
        cpx     #0
        beq     :+
        clc
        adc     #JBASE
:       sta     muzJ
        lda     #7
        sta     muzT
        lda     #SFX_OVRUP
        jsl     playSfxL
        lda     #$FF
        sta     fOvrPv,x                ; (his colours: re-chosen this tick)
        phx
        MA8
        ldx     #0
        lda     bossPh
        cmp     #3
        beq     @t3
:       lda     f:txtPh2,x
        sta     comboBuf,x
        beq     @tx
        inx
        bra     :-
@t3:    lda     f:txtPh3,x
        sta     comboBuf,x
        beq     @tx
        inx
        bra     @t3
@tx:    MA16
        lda     #150
        sta     comboT
        lda     #1
        sta     hudChg
        lda     bossPh                  ; phase II: the music turns on him; III: the onslaught
        cmp     #2
        bne     :+
        lda     curSong                 ; (once the onslaught has begun, it never lets up)
        cmp     #SONG_SOVEREIGN3
        beq     :++
        lda     #SONG_BOSS
        jsl     musicPlayL
        bra     :++
:       lda     #SONG_SOVEREIGN3
        jsl     musicPlayL
:       plx
        rts
txtPh2: .byte   "DOMINION UNLEASHED", 0
txtPh3: .byte   "BEYOND REALITY", 0

; X = fighter (ovrTick): A = his base palette variant - the boss's phase (II 4, III 5, and
; in III the incarnation flickers: a beat of the full glow now and then), else 0
bossBase:
        .a16
        lda     fChar,x
        and     #$00FF
        cmp     #BOSS
        bne     @n
        lda     bossPh
        cmp     #2
        bcc     @n
        beq     @two
        lda     frameCount
        and     #$3C
        bne     :+
        lda     #2                      ; (a flicker)
        rts
:       lda     #5
        rts
@two:   lda     #4
        rts
@n:     lda     #0
        rts

; (fxUpload, A8 X16, screen blanked) Absolute Dominion's light on the arena: while the
; boss's Dominion is on, the colour-math HDMA runs the magenta table (pulsing between two
; strengths) with the fixed colour as its source; otherwise the fight's own (the shadows)
domNmi:
        .a8
        lda     scene                   ; (a fight only)
        bne     @r
        lda     domTint
        cmp     domCur
        beq     @r
        sta     domCur
        cmp     #3
        bcs     @mist
        ldx     #.loword(math_fight)
        ldy     #$02                    ; (sub screen: the shadows)
        cmp     #0
        beq     :+
        ldx     #.loword(math_dom1)
        ldy     #$00                    ; (the fixed colour)
        cmp     #1
        beq     :+
        ldx     #.loword(math_dom2)
:       stx     A1T2L
        tya
        sta     CGWSEL
@r:     rtl
@mist:  ldx     #.loword(math_mist1)    ; BEYOND THE FOURTH WALL: the mist (red per line,
        ldy     #$44 | ($89 << 8)       ; green and blue set here: 4/9, 2/6, 1/3)
        cmp     #3
        beq     :+
        ldx     #.loword(math_mist2)
        ldy     #$42 | ($86 << 8)
        cmp     #4
        beq     :+
        ldx     #.loword(math_mist3)
        ldy     #$41 | ($83 << 8)
:       stx     A1T2L
        rep     #$20
        tya
        sep     #$20
        sta     COLDATA
        xba
        sta     COLDATA
        stz     CGWSEL
        rtl

; X = fighter: C set while the boss's entrance keeps him out of sight
bossHidden:
        .a16
        lda     thrHid                  ; (the throne room's introduction: kept out of sight)
        beq     :++
        cpx     #0
        beq     :+
        lsr     a
:       lsr     a
        bcs     @yes
:       lda     bossGone                ; (through his portal / flickering out)
        beq     :+
        lda     fChar,x
        and     #$00FF
        cmp     #BOSS
        beq     @yes
:
        lda     splHid                  ; (BEYOND THE FOURTH WALL: the body is gone)
        beq     :+
        txa
        inc     a
        cmp     splHid
        beq     @yes
:
        cpx     #2
        bne     @no
        lda     bossIT
        beq     @no
        cmp     #BI_OUT
        bcs     @no
        lda     fChar+2
        and     #$00FF
        cmp     #BOSS
        bne     @no
@yes:   sec
        rts
@no:    clc
        rts

; X = fighter (ovrAnim): C set when the boss is in his last phase (he moves faster)
bossFast:
        .a16
        lda     fChar,x
        and     #$00FF
        cmp     #BOSS
        bne     @no
        lda     bossPh
        cmp     #3
        bne     @no
        sec
        rts
@no:    clc
        rts

; (phIntro, every tick of a round's intro) C set while the boss's own entrance runs, in
; place of the usual one: round 1 of a fight with him - the arena empty, the floor shaking,
; a tear opening in the air where he'll stand, and he steps out of it; his line.
BI_TEAR  = 30
BI_OUT   = 90
BI_LINE  = 120
BI_END   = 260
bossIntro:
        .a16
        lda     fChar+2
        and     #$00FF
        cmp     #BOSS
        beq     :+
        jmp     @no_
:
        lda     roundNum
        cmp     #1
        beq     :+
        jmp     @no_
:
        lda     arena                   ; (in his Great Hall: the throne room's introduction)
        cmp     #ARENA_THRONE
        bne     :+
        jmp     throneIntro
:
        lda     bossIT
        cmp     #BI_END
        bcc     :+
        jmp     @no_
:
        inc     bossIT
        stz     phaseT                  ; (the usual intro waits)
        lda     bossIT
        cmp     #1
        bne     :+
        MA8                             ; (no "ROUND 1" yet)
        stz     msgBuf
        MA16
        lda     #1
        sta     hudChg
        lda     #1                      ; gone: the arena empty
        sta     fHid+2
        lda     #60
        sta     shakeT
        lda     #SFX_THUD
        jsl     playSfxL
        jmp     @yes_
:       cmp     #BI_OUT
        bcs     @out
        cmp     #BI_TEAR
        beq     :+
        jmp     @yes_
:       lda     fX+2                    ; the tear opens just behind where he will stand
        sec
        sbc     fX
        bmi     :+
        lda     fX+2
        clc
        adc     #22
        bra     :++
:       lda     fX+2
        sec
        sbc     #22
:       jsr     portOpen
        lda     #20
        sta     shakeT
        lda     #SFX_OVRUP
        jsl     playSfxL
        jmp     @yes_
@out:   bne     @o2
        lda     #420                    ; he steps out of it, toward them
        sta     fPush+2
        lda     fFace+2
        and     #$00FF
        sta     fPushA+2
        stz     fHid+2
        lda     #10
        sta     fFlash+2
        lda     #24
        sta     shakeT
        lda     #SFX_THUD
        jsl     playSfxL
        jmp     @yes_
@o2:    cmp     #BI_OUT + 40            ; the tear closes behind him
        bne     :+
        jsr     portClose
        jmp     @yes_
:       cmp     #BI_LINE + 44           ; (and back to his opponent)
        bne     :+
        phx
        ldx     #2
        lda     #AN_IDLE
        jsl     setAnimL
        plx
        jmp     @yes_
:       cmp     #BI_LINE
        bne     @nl
        phx                             ; he looks out at the camera as he speaks
        ldx     #2
        lda     #NBASEANIM + BOSS_LEAVE
        jsl     setAnimL
        lda     #52
        sta     fFrame+2
        plx
        phx                             ; "Let us see how long your world survives."
        MA8
        ldx     #0
@c1:    lda     f:txtIn2,x
        sta     msgBuf,x
        beq     @c1e
        inx
        bra     @c1
@c1e:   MA16
        plx
        phx
        MA8
        ldx     #0
@c2:    lda     f:txtIn1,x            ; (the combo line sits above the message line)
        sta     comboBuf,x
        beq     @c3
        inx
        bra     @c2
@c3:    MA16
        plx
        lda     #BI_END - BI_LINE
        sta     comboT
        lda     #1
        sta     hudChg
@nl:    lda     bossIT
        cmp     #BI_END - 1
        beq     :+
        jmp     @yes_
:
        MA8                             ; (the line comes down: the usual "ROUND 1" next)
        stz     msgBuf
        MA16
        lda     #1
        sta     hudChg
@yes_:   sec
        rtl
@no_:    clc
        rtl
txtIn1: .byte   "LET US SEE HOW LONG", 0
txtIn2: .byte   "YOUR WORLD SURVIVES.", 0

.segment "BANK3"
; ---------------------------------------------------------------- BEYOND THE FOURTH WALL
; The Sovereign's Fatality: the body hurled at the camera grows until it hits the glass - a
; dark mass rushing in, the screen filled, then the burst: a pink-red mist over everything
; (domTint 3..5, colour math) and the blood left on the glass, a BG3 overlay on top of it
; all (tools/splat.py: SPL_NMAP maps, tiles from SPL_T0 over the title logo's).  The
; finisher script drives it through ("ext", n) steps (engine.s fopExt -> finExt).
SPL_NTC = (SPL_TB + 255) / 256          ; tile chunks (16 tiles a frame)
SPL_HURL = 12                           ; ticks in flight before it reaches the glass
SPL_LAST = SPL_TB - (SPL_NTC - 1) * 256

; ("ext", n, p): A16, X = the killer, Y = the victim, finP1 = n.  C set: it takes time
finExt:
        .a16
        lda     finP1
        bne     :+
        lda     #SPL_NTC                ; 0: the glass's blood goes up to VRAM (over a few frames)
        sta     splTC
        stz     splM
        stz     splS
        clc
        rtl
:       cmp     #1
        bne     :+
        lda     #1                      ; 1: the body is thrown at the camera
        sta     splS
        stz     splT
        clc
        rtl
:       cmp     #2
        bne     @n3
        phx                             ; 2: "...You were never beyond my reach."
        MA8
        ldx     #0
:       lda     f:txtFat1,x
        sta     comboBuf,x
        beq     :+
        inx
        bra     :-
:       ldx     #0
:       lda     f:txtFat2,x
        sta     msgBuf,x
        beq     :+
        inx
        bra     :-
:       MA16
        plx
        lda     #900
        sta     comboT
        lda     #1
        sta     hudChg
        clc
        rtl
@n3:    cmp     #3
        bne     :+
        lda     #1                      ; 3: the fade to black
        sta     splF
        clc
        rtl
:       cmp     #4
        bne     :+
        jsr     splClear                ; 4: (in the black) the glass wiped, the light back
        MA8
        stz     dimLvl
        stz     comboBuf
        MA16
        stz     comboT
        lda     #1
        sta     hudChg
        clc
        rtl
:       cmp     #5
        bne     :+
        lda     #1                      ; 5: (in the black) he is gone - when the light comes
        sta     bossGone                ; back the arena is empty but for "FATALITY"
        sta     fHid,x
:       clc
        rtl

txtFat1: .byte  "...YOU WERE NEVER", 0
txtFat2: .byte  "BEYOND MY REACH.", 0

; the overlay cleared (the next NMIs), the fade and the mist off.  A16
splClear:
        .a16
        lda     splM
        beq     :+
        stz     splM
        lda     #3
        sta     splR
:       stz     splS
        stz     splF
        stz     domTint
        rts

; X = fighter, every tick of a finisher (finPhase 2+; from bossTick).  A16
splTick:
        .a16
        cpx     finSlot
        beq     :+
        rts
:       lda     splF                    ; the fade: a step darker every 4 ticks
        beq     @nf
        inc     splF
        lsr     a
        lsr     a
        cmp     #16
        bcc     :+
        lda     #15
:       MA8
        sta     dimLvl
        MA16
        stz     dimT
@nf:    lda     splS
        bne     :+
        stz     domTint                 ; (no Dominion light over a finisher)
        rts
:       lda     splT
        cmp     #240
        bcs     :+
        inc     splT
:       txa
        eor     #2
        tay                             ; Y = the thrown body
        lda     splT
        cmp     #SPL_HURL
        bcs     @glass
        lsr     a                       ; in flight: at the camera, faster and faster, and up
        clc
        adc     #3
        clc
        adc     fZ,y
        sta     fZ,y
        lda     fY,y
        clc
        adc     #2
        sta     fY,y
        rts
@glass: bne     @e1
        tya                             ; it reaches the glass: out of sight, the mass rushing in
        inc     a
        sta     splHid
        lda     #1
        sta     fHid,y
        lda     #1
        bra     @map
@e1:    cmp     #SPL_HURL + 3
        bne     :+
        lda     #2
        bra     @map
:       cmp     #SPL_HURL + 6
        bne     :+
        lda     #24                     ; it fills the screen: the impact
        sta     shakeT
        lda     #SFX_HITHV
        jsl     playSfxL
        lda     #3
        bra     @map
:       cmp     #SPL_HURL + 9
        bne     :+
        lda     #3                      ; the burst: the mist, the blood on the glass
        sta     domTint
        lda     #SFX_SPLASH
        jsl     playSfxL
        lda     #4
        bra     @map
:       cmp     #SPL_HURL + 15
        bne     :+
        lda     #5
        bra     @map
:       cmp     #SPL_HURL + 24
        bne     :+
        lda     #4                      ; the mist thins ...
        sta     domTint
        rts
:       cmp     #SPL_HURL + 38
        bne     :+
        lda     #5
        sta     domTint
        rts
:       cmp     #SPL_HURL + 56
        bne     :+
        stz     domTint                 ; ... and is gone
        rts
:       cmp     #SPL_HURL + 100
        bne     :+
        lda     #6                      ; the streaks run on down the glass
        bra     @map
:       rts
@map:   sta     splM
        lda     #3
        sta     splR
        rts

; NMI, every fight frame (A8, X16): one piece of the overlay to VRAM - a chunk of its tiles,
; or a third of the current map (BG3 rows SPL_ROW0..)
splNmi:
        .a8
        lda     scene
        ora     selDisp
        beq     :+
        rtl
:       rep     #$20
        .a16
        lda     splTC
        beq     @map
        dec     splTC
        lda     #SPL_NTC - 1
        sec
        sbc     splTC                   ; chunk k
        pha
        xba                             ; k * 256 bytes
        and     #$FF00
        clc
        adc     #.loword(spl_tiles)
        sta     A1T0L
        pla
        pha
        asl     a                       ; k * 128 words ($5000 + tile * 8)
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        clc
        adc     #$5000 + SPL_T0 * 8
        sta     VMADDL
        pla
        cmp     #SPL_NTC - 1
        lda     #256
        bcc     :+
        lda     #SPL_LAST
:       sta     DAS0L
        sep     #$20
        .a8
        lda     #^spl_tiles
        bra     @go
@map:   .a16
        lda     splR
        beq     @r16
        dec     splR
        lda     #2
        sec
        sbc     splR                    ; third j (0..2)
        pha
        xba                             ; j * 256 words: 8 rows
        and     #$FF00
        clc
        adc     #$5800 + SPL_ROW0 * 32
        sta     VMADDL
        lda     splM                    ; map m: m * SPL_MAPB
        tax
        lda     #0
:       cpx     #0
        beq     :+
        clc
        adc     #SPL_MAPB
        dex
        bra     :-
:       sta     ntmp1
        pla
        pha
        xba                             ; + j * 512 bytes
        asl     a
        and     #$FE00
        clc
        adc     ntmp1
        clc
        adc     #.loword(spl_maps)
        sta     A1T0L
        pla
        cmp     #2
        lda     #512
        bcc     :+
        lda     #SPL_MAPB - 1024
:       sta     DAS0L
        sep     #$20
        .a8
        lda     #^spl_maps
@go:    .a8
        sta     A1B0
        ldx     #$1801
        stx     DMAP0
        lda     #$80
        sta     VMAIN
        lda     #$01
        sta     MDMAEN
@r8:    rtl
@r16:   sep     #$20
        .a8
        rtl

.segment "BANK3"
; ---------------------------------------------------------------- the Sovereign's portal
; A magenta tear standing in the air (OBJ, behind the fighters: render.s -> portSpr), 32x80
; from two 16x16 cells per stage, flipped (gen_assets.py PORT_*).  It opens in three stages
; (a slit, opening, open) and closes the same way.
PORT_LIFT = 88                          ; its top: this far above the feet line

; A = world x: the portal opens there.  A16
portOpen:
        .a16
        sta     portWX
        lda     #1
        sta     portT
        stz     portC
        lda     #FEET_Y - PORT_LIFT
        sta     portSY
        rts

portClose:
        .a16
        lda     portT
        beq     :+
        lda     portC
        bne     :+
        inc     portC
:       rts

; every tick (from bossTick).  A16
portTick:
        .a16
        lda     portT
        beq     @r
        lda     portC
        bne     @cl
        lda     portT
        cmp     #255
        bcs     @r
        inc     portT
@r:     rts
@cl:    inc     portC
        lda     portC
        cmp     #14
        bcc     @r
        stz     portT
        stz     portC
        rts

; render (A16): its eight sprites, behind the bodies
portSpr:
        php
        rep     #$30
        .a16
        .i16
        jsr     thrSpr                  ; (the throne room's debris and flares)
        lda     portT
        bne     :+
        plp
        rtl
:       ldy     #2                      ; stage: open 0, 1, 2 ...
        lda     portC
        beq     @op
        ldy     #1                      ; ... closing 1, 0
        cmp     #7
        bcc     @st
        ldy     #0
        bra     @st
@op:    lda     portT
        cmp     #12
        bcs     @st
        ldy     #1
        cmp     #6
        bcs     @st
        ldy     #0
@st:    tya
        asl     a
        tax
        lda     f:portCaps,x
        sta     portCap
        lda     f:portMids,x
        sta     portMid
        ; its centre on screen: 128 + (x - camX) * STAGE_SC / 256  (201/256 ~ 1 - 1/4 + 1/32)
        lda     portWX
        sec
        sbc     camX
        sta     portTmp
        cmp     #$8000
        ror     a
        cmp     #$8000
        ror     a                       ; /4
        eor     #$FFFF
        inc     a
        clc
        adc     portTmp
        sta     portTmp+2
        lda     portTmp
        ldy     #5
:       cmp     #$8000
        ror     a
        dey
        bne     :-
        clc
        adc     portTmp+2
        clc
        adc     #128 - 16
        sta     portTmp                 ; left edge
        ldy     #0                      ; cell: rows 0..3, columns 0..1
@cell:  phy
        tya
        and     #1
        beq     :+
        lda     #16
:       clc
        adc     portTmp
        sta     tmp0
        tya
        lsr     a
        asl     a
        asl     a
        asl     a
        asl     a                       ; row * 16
        clc
        adc     portSY
        sta     tmp1
        tya
        lsr     a                       ; row
        beq     @cap
        cmp     #4
        beq     @capv
        lda     frameCount              ; (the middle shimmers: flipped every few frames)
        and     #4
        beq     :+
        lda     #$8000
:       ora     portMid
        bra     @fl
@capv:  lda     portCap
        ora     #$8000                  ; (the bottom: the cap upside down)
        bra     @fl
@cap:   lda     portCap
@fl:    sta     tmp2
        tya
        and     #1
        beq     :+
        lda     #$4000                  ; (the right half: the left mirrored)
:       ora     tmp2
        ora     #(2 << 9) | $3000       ; OBJ palette 2 (colours 4-7: game.s flashPal)
        sta     tmp2
        stz     tmp3
        lda     tmp0                    ; (off the screen's edges: skipped)
        cmp     #.loword(-16)
        bcs     :+
        cmp     #256
        bcs     @nx
:       jsl     emitSprL
@nx:    ply
        iny
        cpy     #10
        bne     @cell
        plp
        rtl
portCaps: .word PORT_CAP0, PORT_CAP1, PORT_CAP2
portMids: .word PORT_MID0, PORT_MID1, PORT_MID2

; ---------------------------------------------------------------- his victory, his defeat
; X = the boss, his victory (ST_WIN): he turns away, a gesture of the hand opens a portal
; behind him, and he walks through it and is gone.  A16
BW_OPEN = 34
BW_WALK = 52
BW_GONE = 104
bossWin:
        .a16
        lda     bossWT
        cmp     #250
        bcs     :+
        inc     bossWT
:       txa
        eor     #2
        tay                             ; Y = the beaten opponent
        lda     bossWT
        cmp     #BW_OPEN
        bne     @w1
        lda     fX,x                    ; the gesture: behind him, away from them
        sec
        sbc     fX,y
        bpl     :+
        lda     fX,x
        sec
        sbc     #40
        bra     :++
:       lda     fX,x
        clc
        adc     #40
:       jsr     portOpen
        lda     #9 * 2                  ; (a flare at his hand)
        cpx     #0
        beq     :+
        clc
        adc     #JBASE
:       sta     muzJ
        lda     #7
        sta     muzT
        lda     #SFX_OVRUP
        jsl     playSfxL
        rts
@w1:    cmp     #BW_WALK
        bne     @w2
        lda     #NBASEANIM + BOSS_LEAVE ; he walks into it (the Fatality's walk away)
        jsl     setAnimL
        lda     #110
        sta     fFrame,x
@push:  lda     #560
        sta     fPush,x
        lda     fFace,y                 ; (along their facing: away from them)
        and     #$00FF
        sta     fPushA,x
        rts
@w2:    cmp     #BW_WALK + 26
        beq     @push
        cmp     #BW_GONE
        bne     @w3
        lda     #1                      ; through, and gone
        sta     bossGone
        sta     fHid,x
        lda     #SFX_OVRUP
        jsl     playSfxL
        jsr     portClose
        rts
@w3:    rts

; X = the boss, knocked out (ST_KO): his incarnation destabilises - he flickers between the
; physical and nothing, more and more, with flares breaking out of him.  A16
bossLose:
        .a16
        lda     finPhase                ; (not after a Fatality)
        cmp     #2
        bcc     :+
        rts
:       lda     bossKT
        cmp     #1000
        bcs     :+
        inc     bossKT
:       lda     bossKT
        ldy     #0                      ; out of sight this tick?
        cmp     #24
        bcc     @hd
        cmp     #90
        bcs     :+
        and     #7
        bne     @hd
        iny
        bra     @hd
:       cmp     #170
        bcs     :+
        and     #3
        bne     @hd
        iny
        bra     @hd
:       and     #1
        beq     @hd
        iny
@hd:    sty     bossGone
        tya
        sta     fHid,x
        lda     bossKT                  ; a flare breaks out of him
        cmp     #20
        bcc     @r
        and     #$000F
        bne     @r
        jsl     rngStepL
        lda     rng
        and     #$000F                  ; (joints 0..15)
        asl     a
        cpx     #0
        beq     :+
        clc
        adc     #JBASE
:       sta     muzJ
        lda     #6
        sta     muzT
        lda     #4
        sta     fFlash,x
        lda     #6
        sta     shakeT
        lda     bossKT
        and     #$001F
        bne     @r
        lda     #SFX_OVRUP
        jsl     playSfxL
@r:     rts

.segment "BANK3"
; ---------------------------------------------------------------- THE THRONE OF ETERNITY
; The Sovereign is only ever fought in his Great Hall (tools/stage_throne.py: a hidden arena,
; not in the arena select).  From enterFightDisplay, A16.
throneArena:
        .a16
        lda     gmode                   ; (the tournament)
        bne     @r
        lda     fChar+2
        and     #$00FF
        cmp     #BOSS
        bne     @r
        lda     #ARENA_THRONE
        sta     arena
@r:     rtl

.include "throne.s"
.include "ending.s"
