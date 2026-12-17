; =============================================================================
; fighting engine: 60 Hz state machine per fighter, hit detection, rounds, AI
; Conventions: routines are entered with A 8-bit (like the rest of the code) unless
; marked .a16; X = fighter slot (0 / 2) for per-fighter routines.
; Virtual input (fVin): PAD_RIGHT = forward (toward opponent), PAD_LEFT = back,
; PAD_UP = jump, PAD_DOWN = crouch, R = guard,
; double-tap forward / back = dash / backdash.
; =============================================================================
.macro MA16
        rep     #$20
        .a16
.endmacro
.macro MA8
        sep     #$20
        .a8
.endmacro

ST_NEUTRAL = 0
ST_SIDE    = 1
ST_ATTACK  = 2
ST_HIT     = 3
ST_BLOCK   = 4
ST_FALL    = 5
ST_AIR     = 6
ST_DOWN    = 7
ST_GETUP   = 8
ST_THROWN  = 9
ST_KO      = 10
ST_WIN     = 11
ST_RINGOUT = 12
ST_JUMP    = 13
ST_LAND    = 14
ST_DASH    = 15
ST_DIZZY   = 16
ST_FINISH  = 17         ; performing a finisher (scripted)
ST_FINISHED = 18        ; on the receiving end
JUMPV      = 1900       ; jump launch speed (1/256 hu per tick): apex about 63 hu
JUMPF      = 580        ; forward drift: carries a jump over a nearby opponent
JUMPB      = 440
WALKF      = 440
WALKB      = 330
SIDEV      = 600

SC_FIGHT  = 0
SC_TITLE  = 1
SC_SELECT = 2
; CPU difficulty rows (aiParam)
AI_LEVELS = 16
AP_REACT  = 0           ; reaction: base ticks
AP_RMASK  = 2           ;           + (rng & mask)
AP_ATK    = 4           ; attack chance up close /256
AP_BREATH = 6           ; ticks to wait after attacking
AP_COMBO  = 8           ; strings stop at this many hits
AP_BRK    = 10          ; combo breaker chance /32 a tick when caught
AP_PARRY  = 12          ; aiTactic chances /256
AP_PUNISH = 14
AP_AA     = 16
AP_GUARD  = 18          ; under attack: roll < GUARD guards, < BACK backs off, else jabs
AP_BACK   = 20
AP_FIN    = 22          ; finisher on a dizzy opponent: /8
AP_DMG    = 24          ; the CPU's damage in the tournament, /16
AP_JUMP   = 26          ; jump-in chance at range /256
AP_HOLD   = 28          ; ticks a guard is held
AP_ALERT  = 30          ; an attack coming: chance /256 a tick to react at once
AP_DEF    = 32          ; the damage the CPU takes in the tournament, /16
AP_REFILL = 34          ; 1: the CPU's combo breaker never runs out
AP_SIZE   = 36          ; (rows are 64 bytes)

PH_INTRO = 0
PH_FIGHT = 1
PH_END   = 2
PH_MATCH = 3

HPMAX   = 208
RAGE_HP = HPMAX / 3     ; a berserker under this rages: hits harder, armor holds longer
GRAV    = 80            ; 1/256 hu per tick^2 (launches, juggles, knockdowns)
JGRAV   = 112           ; a fighter's own jump is quicker: about 34 ticks of air
FWD     = PAD_RIGHT
BACK    = PAD_LEFT
BUTTONS = PAD_Y | PAD_X | PAD_B | PAD_A | PAD_L

; move record (16 bytes, from fighters.py)
MR_ANIM = 0
MR_A0   = 1
MR_A1   = 2
MR_LVL  = 3
MR_DMG  = 4
MR_REACT = 5
KD_ENDER = 4            ; an ender knocks down from this combo hit on (opener + a double first)
COMBO_CAP = 12          ; the hit that knocks down whatever it is (a combo can go no longer)
COMBO_DECAY = 2         ; stagger lost per combo hit past the fourth
KD_LAUNCH = 4           ; a launcher launches from this combo hit on
MR_ADV  = 7
MR_AIR  = 6             ; 1 = air attack
MR_STEP = 8
MR_HJ   = 9
MR_TOTAL = 10
MR_FLAGS = 11
MR_HX0   = 12           ; hitbox around the striking joint: x (forward) 12..13, y (up) 14..15
MR_WIN   = 16           ; hit windows: start, end for each of up to 3 hits (16..21; window 0 = A0, A1)
MR_NHIT  = 22           ; hits in this move: 1..3 (auto-doubles 2, linkers 3)
MR_KIND  = 23           ; combo role: 0 opener, 1 auto-double, 2 linker, 3 ender
MR_WLVL  = 24           ; each window's hit height (24..26): 0 high, 1 mid, 2 low; $FF = the move's
SPRAY_LEN = 40          ; ticks a blood spray lasts (4 per step of sprayTab)
MR_GRAB  = 30           ; grapple: its id + 1 (0 = an ordinary throw)
MR_WHJ   = 27           ; each window's striking joint (27..29, joint * 3); $FF = the move's
MR_SIZE  = 32
HURT     = NJOINT * 3   ; offset of the two hurtboxes (x0 x1 y0 y1) in a frame
JUGGLEY  = 28           ; extra vertical reach against a fighter being juggled


; ---------------------------------------------------------------- match setup
gameInit:
        .a8
        ldx     #4                  ; JACK
        stx     fChar
        ldx     #5                  ; LUNA
        stx     fChar+2
        MA16
        lda     #$ACE1
        sta     rng
        stz     p2Human
        lda     #330
        sta     camDist
        lda     #10
        sta     musLv
        sta     sfxLv
        jsr     writeVol
        lda     #$FF
        sta     recNew
        jsr     toSplash
        MA8
        rts

newMatch:
        .a8
        lda     #1
        sta     palDirty
        sta     shapeDirty
        MA16
        lda     scene
        bne     :+
        lda     #CTX_MATCH              ; (the CPU's theme in the tournament, the arena's otherwise)
        jsr     audioContext
:       MA8
        MA16
        stz     fWins
        stz     fWins+2
        jsl     statReset
        lda     #1
        sta     roundNum
        MA8
        ; fall through
newRound:
        .a8
        MA16
        lda     #.loword(-52)
        sta     fX
        lda     #52
        sta     fX+2
        ldx     #0
@f:     stz     fZ,x
        stz     fY,x
        stz     fXF,x
        stz     fZF,x
        stz     fYF,x
        stz     fVY,x
        stz     fPush,x
        stz     fState,x
        stz     fCrouch,x
        stz     fGuard,x
        stz     fBufT,x
        stz     fDownT,x
        stz     fGrab,x
        stz     fRage,x
        stz     fArmor,x
        stz     fVinO,x
        stz     fAir,x
        stz     fAirAtk,x
        stz     fJumpV,x
        stz     fTapT,x
        stz     fTapD,x
        stz     fCombo,x
        jsr     clearUses
        lda     #1
        sta     fBreak,x
        lda     #HPMAX
        sta     fHP,x
        lda     #AN_IDLE
        jsr     setAnim
        inx
        inx
        cpx     #4
        bne     @f
        stz     fFace
        lda     #128
        sta     fFace+2
        lda     #3
        sta     fFrame+2                ; desync the idle bob
        stz     phase
        stz     phaseT
        stz     hitStop
        stz     sparkT
        stz     goreJ
        stz     poolT
        stz     sprayT
        stz     shakeT
        stz     wpnInit
        lda     #$00FF
        sta     shakeV
        stz     finVJ
        stz     finHold
        stz     muzT
        stz     comboT
        stz     comboBuf
        stz     finPhase
        stz     finOrb
        stz     camOrbit
        stz     dimT
        stz     aiSeqI
        stz     aiSeqI+2
        stz     aiFinGo
        stz     aiFinGo+2
        MA8
        stz     dimLvl
        MA16
        lda     #60
        sta     timeSec
        stz     secTick
        stz     camYaw
        lda     #1
        sta     hudChg
        MA8
        jsr     facing
        ldx     #2
        jsr     framePtr
        rts

; ---------------------------------------------------------------- per tick
gameTick:
        .a8
        lda     APUIO1
        sta     dbgApu
        lda     APUIO0
        sta     dbgApu+1
        lda     APUIO2
        sta     dbgApu2
        lda     APUIO3
        sta     dbgApu2+1
        MA16
        lda     dbgPlay                 ; (test hooks: play a song / stinger on request)
        beq     :+
        dec     a
        stz     dbgPlay
        jsr     musicPlay
        lda     #$00FF
        jsr     audioLayers
:       lda     dbgSting
        beq     :+
        dec     a
        stz     dbgSting
        jsr     audioSting
:       inc     frameCount
        jsr     rngStep
        lda     scene
        cmp     #SC_SPLASH
        bcc     :+
        jsr     menuSceneTick
        MA8
        rts
        .a16
:       lda     paused
        beq     :+
        jsr     pauseTick
        MA8
        rts
        .a16
:       lda     scene
        cmp     #SC_SELECT
        bne     :+
        jsr     selectTick
        jmp     @anims
:       cmp     #SC_TITLE
        bne     :+
        lda     frameCount
        and     #$1F
        bne     :+
        inc     hudChg                  ; blink PRESS START
:       jsr     buildInputs
        lda     hitStop
        beq     :+
        dec     hitStop
        jmp     @cam
:       lda     slowmo
        beq     :+
        dec     slowmo
        lsr     a
        bcc     :+
        jmp     @cam                ; KO slow motion: every other tick
:       jsr     phaseLogic
        ldx     #0
        jsr     fighterTick
        ldx     #2
        jsr     fighterTick
        jsr     collide
        ldx     #0
        jsr     bounds
        ldx     #2
        jsr     bounds
        ldx     #0
        jsr     hitCheck
        ldx     #2
        jsr     hitCheck
        jsr     comboTick
        lda     scene
        bne     :+
        jsr     audioLayerTick          ; the song builds with the fight
:
        lda     finPhase
        cmp     #2
        bcc     :+
        lda     camOrbit
        clc
        adc     finOrb
        and     #$00FF
        sta     camOrbit
:       lda     dimT
        beq     @anims
        dec     dimT
        bne     @anims
        MA8
        stz     dimLvl
        MA16
@anims: ldx     #0
        jsr     animStep
        ldx     #2
        jsr     animStep
        lda     fFlash
        beq     :+
        dec     fFlash
:       lda     fFlash+2
        beq     :+
        dec     fFlash+2
:       lda     sparkT
        beq     :+
        dec     sparkT
:       lda     sprayT
        beq     @cam
        inc     sprayT
        cmp     #SPRAY_LEN
        bcc     @cam
        stz     sprayT
@cam:   lda     #$00FF                  ; the floor shakes under a slam (BG1/BG2 v-scroll)
        ldy     shakeT
        beq     @shk
        dec     shakeT
        tya
        and     #2
        beq     :+
        lda     #$0001
        bra     @shk
:       lda     #$00FD
@shk:   sta     shakeV
        lda     selDisp                 ; the arena's palette animations
        bne     :+
        jsr     stgAnimTick
:       jsr     poolTick                ; (also through slow motion and after the bell)
        MA8
        jsr     facing
        jsr     cameraFollow
        rts

rngStep:
        .a16
        lda     rng
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        eor     rng
        sta     rng
        lsr     a
        lsr     a
        lsr     a
        lsr     a
        lsr     a
        lsr     a
        lsr     a
        lsr     a
        lsr     a
        eor     rng
        sta     rng
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        eor     rng
        sta     rng
        rts

; ---------------------------------------------------------------- inputs
buildInputs:
        .a16
        lda     scene
        cmp     #SC_TITLE
        bne     @fight
        lda     padP
        ora     padP+2
        and     #PAD_START
        beq     @in
        lda     #SFX_CONFIRM
        jsr     playSfx
        stz     mSel
        jmp     toMenu
@fight: ; START: pause (P1; in 2 player either pad)
        lda     scene
        bne     @in
        lda     phase
        cmp     #PH_FIGHT
        bne     @in
        ldx     #0
        lda     padP
        and     #PAD_START
        bne     @pause
        lda     gmode
        cmp     #GM_VS
        bne     @in
        ldx     #2
        lda     padP+2
        and     #PAD_START
        beq     @in
@pause: stx     pauseSlot
        lda     #1
        sta     paused
        stz     pauseSel
        sta     hudChg
        lda     #SFX_SELECT
        jmp     playSfx
@in:    ; practice: SELECT leaves the dummy dizzy (finisher practice)
        lda     gmode
        cmp     #GM_PRACT
        bne     @in2
        lda     scene
        bne     @in2
        lda     padP
        and     #PAD_SEL
        beq     @in2
        lda     finPhase
        bne     @in2
        lda     fState+2
        bne     @in2
        ldx     #2
        jsr     tryDizzy
@in2:   ; slot 0: P1 pad (or the CPU in demo mode)
        lda     demo
        beq     :+
        ldx     #0
        jsr     aiThink
        bra     @p1
:       lda     fX+2
        sec
        sbc     fX
        bpl     :+                  ; P1 on the left (or level): right means forward
        lda     pad
        jsr     mirrorPad
        bra     @p1
:       lda     pad
@p1:    ldx     phase
        cpx     #PH_FIGHT
        beq     :+
        lda     #0
:       ldx     #0
        jsr     setVin
        ; slot 2: P2 pad (mirrored while P2 stands on the right) or the CPU
        lda     p2Human
        beq     @cpu
        lda     fX+2
        sec
        sbc     fX
        bmi     :+                  ; P2 on the left: right already means forward
        lda     pad+2
        jsr     mirrorPad
        bra     @p2
:       lda     pad+2
        bra     @p2
@cpu:   lda     gmode
        cmp     #GM_PRACT
        bne     :+
        lda     scene
        bne     :+
        lda     #0                      ; practice dummy: never fights back
        bra     @p2
:       ldx     #2
        jsr     aiThink
@p2:    ldx     phase
        cpx     #PH_FIGHT
        beq     :+
        lda     #0
:       ldx     #2
        ; fall through
setVin:
        .a16
        sta     fVin,x
        eor     fVinO,x
        and     fVin,x
        sta     fVinP,x
        lda     fVin,x
        sta     fVinO,x
        jsr     histPush
        ; buffer attack presses
        lda     fVinP,x
        and     #BUTTONS
        beq     :+
        sta     fBuf,x
        lda     fVin,x
        sta     fBufV,x
        lda     #12
        sta     fBufT,x
:       rts

; A16 = pad bits -> the same with left and right exchanged
mirrorPad:
        .a16
        sta     tmp0
        and     #.loword(~(PAD_LEFT | PAD_RIGHT))
        sta     tmp1
        lda     tmp0
        and     #PAD_RIGHT
        asl     a
        ora     tmp1
        sta     tmp1
        lda     tmp0
        and     #PAD_LEFT
        lsr     a
        ora     tmp1
        rts

; ---------------------------------------------------------------- fighter state machine
fighterTick:
        .a16
        jsl     ambTick                 ; Hunter's Ambush (inter.s)
        lda     fX,x
        sta     fOldX,x
        lda     fZ,x
        sta     fOldZ,x
        lda     fBufT,x
        beq     :+
        dec     fBufT,x
:       lda     fTapT,x
        beq     :+
        dec     fTapT,x
:       ; knockback slide along fPushA
        lda     fPush,x
        beq     :++
        ldy     fPushA,x
        jsr     addPos
        lda     fPush,x
        sec
        sbc     #22
        bpl     :+
        lda     #0
:       sta     fPush,x
:       lda     finPhase
        cmp     #1
        bne     :+
        jsr     finCheck
        bcc     :+
        rts
:       lda     fState,x
        asl     a
        tay
        lda     stateTab,y
        sta     tmp6
        jmp     (tmp6)

stateTab:
        .word   .loword(stNeutral), .loword(stSide), .loword(stAttack), .loword(stHit), .loword(stBlock), .loword(stFall), .loword(stAir)
        .word   .loword(stDown), .loword(stGetup), .loword(stThrown), .loword(stKO), .loword(stWin), .loword(stRingout)
        .word   .loword(stJump), .loword(stHit), .loword(stDash)
        .word   .loword(stDizzy), .loword(stFinish), .loword(stFinished)

stNeutral:
        .a16
        stz     fGuard,x
        jsr     turnToward
        jsr     tryAttack
        bcc     :+
        rts
:       ; Up: jump (with the forward / back held as drift)
        lda     fVinP,x
        and     #PAD_UP
        beq     :+
        jmp     startJump
:       ; double-tap forward / back: dash
        lda     fVinP,x
        and     #(FWD | BACK)
        beq     @noTap
        cmp     fTapD,x
        bne     :+
        ldy     fTapT,x
        beq     :+
        stz     fTapT,x
        stz     fTapD,x
        jmp     startDash
:       sta     fTapD,x
        lda     #14
        sta     fTapT,x
@noTap: lda     fVin,x
        and     #PAD_DOWN
        beq     @stand
        lda     #1
        sta     fCrouch,x
        lda     fVin,x
        and     #(BACK | PAD_R)
        beq     :+
        lda     #1
        sta     fGuard,x
        lda     #AN_CGUARD
        jmp     wantAnim
:       lda     #AN_CROUCH
        jmp     wantAnim
@stand: stz     fCrouch,x
        lda     fVin,x
        and     #PAD_R
        beq     :+
        lda     #1
        sta     fGuard,x
        lda     #AN_GUARD
        jmp     wantAnim
:       lda     fVin,x
        and     #BACK
        beq     :+
        lda     #1
        sta     fGuard,x
        lda     #.loword(-WALKB)
        jsr     walkSelf
        lda     #AN_WALKB
        jmp     wantAnim
:       lda     fVin,x
        and     #FWD
        beq     :+
        lda     #WALKF
        jsr     walkSelf
        lda     #AN_WALKF
        jmp     wantAnim
:       lda     #AN_IDLE
        ; fall through
wantAnim:
        .a16
        cmp     fAnim,x
        beq     :+
        jmp     setAnim
:       rts

; A = +1 (into the screen) / -1 (out of the screen)
startSide:
        .a16
        sta     fSideD,x
        lda     #ST_SIDE
        sta     fState,x
        lda     #13
        sta     fTimer,x
        stz     fCrouch,x
        lda     #AN_SIDESTEP
        jmp     setAnim

stSide:
        .a16
        jsr     turnToward
        jsr     tryAttack
        bcc     :+
        rts
:       ; local +z = into the screen for the left fighter; flip for the right one
        lda     fSideD,x
        cpx     #0
        beq     :+
        eor     #$FFFF
        inc     a
:       sta     tmp0
        lda     fFace,x
        sec
        sbc     #64
        and     #$00FF
        tay
        lda     #SIDEV
        bit     tmp0
        bpl     :+
        lda     #.loword(-SIDEV)
:       jsr     addPos
        dec     fTimer,x
        bne     @done
        lda     fVin,x                  ; holding R + the direction keeps circling
        and     #PAD_R
        beq     :+
        lda     #PAD_UP
        ldy     fSideD,x
        bpl     @hd
        lda     #PAD_DOWN
@hd:    and     fVin,x
        beq     :+
        lda     #13
        sta     fTimer,x
        rts
:       stz     fState,x
@done:  rts

; carry set if an attack started (from the input buffer).
; tryChain: same, but only string follow-ups of the current move (fMove)
tryChain:
        .a16
        lda     fMove,x
        jsr     pickMove
        bcs     startBuf
        rts
tryAttack:
        .a16
        lda     #$FF
        jsr     pickMove
        bcs     startBuf
        rts
startBuf:
        .a16
        stz     fBufT,x
        jsr     startAttack
        sec
        rts
; after a connecting hit, the combo grammar (the Killer Instinct structure):
;   opener, auto-double or linker -> auto-double, linker or ender;  ender -> nothing
; A plain button (no direction) after an opener or a linker is that button's auto-double;
; any other input picks its move as usual, kept only if the grammar allows its role.  Repeats
; aren't refused: each repeat of a move in a combo hits for less and staggers for less.
STG_DEC: .byte  0, 6, 12, 20, 24                 ; stagger lost by the 1st..5th+ use of a move in a combo
KIND_OK: .byte  %1110, %1110, %1110, %0000      ; allowed next roles (bit = kind): after anything but an ender, a double, linker or ender
tryCancel:
        .a16
        ldy     #MR_KIND
        lda     [mp],y
        and     #$00FF
        tay
        lda     KIND_OK,y
        and     #$00FF
        sta     tmp6                    ; roles allowed next
        beq     @no
        lda     #$FF
        jsr     pickMove
        bcc     @no
        sta     tmp4
        jsl     ovrKeep                 ; (a System Override follow-up: never an auto-double in its place)
        bcs     @have
        lda     tmp1                    ; a plain button: the auto-double, where one may follow
        bne     @have
        lda     tmp0
        cmp     #5
        bcs     @have                   ; (L is the throw / breaker, never a double)
        lda     tmp6
        and     #%0010
        beq     @have
        lda     #5                      ; auto-doubles sit in the input table under dir 5
        sta     tmp1
        lda     #$FF
        sta     chainFrom
        jsr     findMove
        bcc     @have
        sta     tmp4
@have:  ; the candidate's role must be allowed, and never the same move twice in a row
        lda     tmp4
        cmp     fMove,x
        beq     @no
        lda     fMove,x
        pha
        lda     tmp4
        sta     fMove,x
        jsr     setMovePtr
        pla
        sta     fMove,x
        ldy     #MR_FLAGS
        lda     [mp],y
        and     #MVF_CANCEL
        beq     @no
        ldy     #MR_KIND
        lda     [mp],y
        and     #$00FF
        jsr     winBit                  ; (1 << kind)
        and     tmp6
        beq     @no
        lda     tmp4
        jsr     setMovePtr              ; (mp: back to the current move)
        lda     tmp4
        jmp     startBuf
@no:    jsr     setMovePtr
        clc
        rts

; A = move id, X = slot -> Y = index into fUses (clobbers A)
useIndex:
        .a16
        cpx     #0
        beq     :+
        clc
        adc     #MAXMOVES
:       tay
        rts

; X = slot: a new combo starts, forget which moves were used
clearUses:
        .a16
        lda     #0
        jsr     useIndex
        phx
        tyx
        MA8
        ldy     #MAXMOVES
:       stz     fUses,x
        inx
        dey
        bne     :-
        MA16
        plx
        rts

; A = chain-from move ($FF none) -> carry set, A = move id (from the input buffer)
pickMove:
        .a16
        sta     chainFrom
        lda     fBufT,x
        bne     :+
        clc
        rts
:       ; button code: L 5, Y 1, X 2, B 3, A 4
        lda     fBuf,x
        ldy     #5
        bit     #PAD_L
        bne     @dir
        ldy     #1
        bit     #PAD_Y
        bne     @dir
        ldy     #2
        bit     #PAD_X
        bne     @dir
        ldy     #3
        bit     #PAD_B
        bne     @dir
        ldy     #4
@dir:   sty     tmp0
        ; direction: air 4, d 3 (down held or crouching), f 1, b 2, none 0
        ldy     #0
        lda     chainFrom
        cmp     #$FF
        bne     @have                   ; strings ignore the stick
        ldy     #4
        lda     fAir,x
        bne     @have
        ldy     #3
        lda     fCrouch,x
        bne     @have
        lda     fBufV,x                 ; the stick as it was when the button went in
        ora     fVin,x
        bit     #PAD_DOWN
        bne     @have
        ldy     #1
        bit     #FWD
        bne     @have
        ldy     #2
        bit     #BACK
        bne     @have
        ldy     #0
@have:  sty     tmp1
        jsr     findMove
        bcs     @go
        lda     tmp1
        beq     @none
        cmp     #4
        beq     @none                   ; nothing in the air for this button
        stz     tmp1
        jsr     findMove
        bcs     @go
@none:  clc
        rts
@go:    sec
        rts

; tmp0 = button code, tmp1 = dir, chainFrom -> carry set, A = move id
; (per-character input table: button, dir, from-move ($FF = none), move; 0 ends)
findMove:
        .a16
        lda     fChar,x
        and     #$00FF
        asl     a
        tay
        jsl     inPick                  ; (the System Override table while it is on: inter.s)
        sta     inP
        lda     #^ch0_inputs            ; (all of them in BANK3)
        sta     inP+2
        ldy     #0
@lp:    lda     [inP],y                 ; lo = button, hi = dir
        and     #$00FF
        beq     @no
        cmp     tmp0
        bne     @next
        iny
        lda     [inP],y
        dey
        and     #$00FF
        cmp     tmp1
        bne     @next
        iny
        iny
        lda     [inP],y
        dey
        dey
        and     #$00FF
        cmp     chainFrom
        bne     @next
        iny
        iny
        iny
        lda     [inP],y
        and     #$00FF
        sec
        rts
@next:  iny
        iny
        iny
        iny
        bra     @lp
@no:    clc
        rts

;  X = attacker, oi = defender -> C set if the attacker punishes (punishTab) and the
;  defender is in an attack past its active window: recovering, open.  Keeps mp, tmp0.
punishCheck:
        .a16
        lda     fChar,x
        and     #$00FF
        tay
        lda     punishTab,y
        and     #$00FF
        bne     :+
        clc
        rts
:       ldy     oi
        lda     fState,y
        cmp     #ST_ATTACK
        beq     :+
        clc
        rts
:       lda     mp
        pha
        lda     mp+2
        pha
        lda     tmp0
        pha
        phx
        ldx     oi
        jsr     setMovePtr
        ldy     #MR_A1                  ; past the end of its active window
        lda     [mp],y
        and     #$00FF
        cmp     fFrame,x                ; C: A1 >= frame (still swinging)
        plx
        pla
        sta     tmp0
        pla
        sta     mp+2
        pla
        sta     mp
        bcs     :+
        sec                             ; past it: open
        rts
:       clc
        rts

; PUNISH! on the combo line (a combo count written later this hit takes it over)
punishMsg:
        .a16
        inc     dbgPun
        phx
        MA8
        ldx     #0
:       lda     txtPunish,x
        sta     comboBuf,x
        beq     :+
        inx
        bra     :-
:       MA16
        plx
        lda     #60
        sta     comboT
        lda     #1
        sta     hudChg
        rts

;  X = attacker, oi = defender (in ST_ATTACK) -> C set if the defender's move armors
;  this blow.  Keeps the attacker's move pointer.
armorCheck:
        .a16
        lda     mp
        pha
        lda     mp+2
        pha
        lda     tmp0
        pha
        phx
        ldx     oi
        jsr     setMovePtr
        lda     3,s                     ; (setMovePtr uses tmp0: the damage)
        sta     tmp0
        ldy     #MR_FLAGS
        lda     [mp],y
        and     #MVF_ARMOR
        beq     @no
        ldy     #MR_A1                  ; through the end of its active window
        lda     [mp],y
        and     #$00FF
        cmp     fFrame,x
        bcc     @no
        lda     #2                      ; hits it can take: 2, 3 in a rage
        ldy     fRage,x
        beq     :+
        lda     #3
:       cmp     fArmor,x
        beq     @no
        bcc     @no
        lda     fHP,x                   ; (not the blow that would finish him)
        cmp     tmp0
        bcc     @no
        beq     @no
        plx
        pla
        sta     tmp0
        pla
        sta     mp+2
        pla
        sta     mp
        sec
        rts
@no:    plx
        pla
        sta     tmp0
        pla
        sta     mp+2
        pla
        sta     mp
        clc
        rts

; the armored blow: he takes the damage and keeps going.  X = attacker (on the stack: the
; caller's X, as resolveHit's own exit)
armorHit:
        .a16
        lda     #2
        sta     fHitDone,x
        phx
        ldx     oi
        lda     fHP,x
        sec
        sbc     tmp0
        sta     fHP,x
        inc     fArmor,x
        jsr     rageCheck
        lda     #6
        sta     fFlash,x
        lda     #5
        sta     hitStop
        lda     #1
        sta     hudChg
        lda     #SFX_HITHV
        jsr     playSfx
        plx
        rts

; X = a fighter who just lost HP: a berserker going under RAGE_HP flies into his rage
rageCheck:
        .a16
        lda     fRage,x
        bne     @r
        lda     fHP,x
        beq     @r
        cmp     #RAGE_HP
        bcs     @r
        lda     fChar,x
        and     #$00FF
        tay
        lda     rageTab,y
        and     #$00FF
        beq     @r
        lda     #1
        sta     fRage,x
        lda     #12
        sta     fFlash,x
        lda     #SFX_ROAR
        jsr     playSfx
        phx
        MA8                             ; BERSERK! on the combo line
        ldx     #0
:       lda     txtBerserk,x
        sta     comboBuf,x
        beq     :+
        inx
        bra     :-
:       MA16
        plx
        lda     #120
        sta     comboT
        lda     #1
        sta     hudChg
@r:     rts

; A = move id
startAttack:
        .a16
        stz     fArmor,x                ; a fresh move: its armor holds again
        sta     fMove,x
        lda     fAir,x
        bne     :+
        jsr     turnToward              ; ground moves aim at the opponent
:       jsr     setMovePtr
        jsl     ambStart
        ldy     #MR_LVL
        lda     [mp],y
        and     #$00FF
        sta     fLevel,x
        ldy     #MR_ANIM
        lda     [mp],y
        and     #$00FF
        jsr     setAnim
        lda     #ST_ATTACK
        sta     fState,x
        stz     fHitDone,x
        stz     fHitMask,x
        stz     fShot,x
        stz     fTimer,x
        stz     fDownT,x
        stz     fGuard,x
        stz     fCrouch,x
        jsr     voiceAttack             ; a fighter with a voice shouts instead (voiceTab)
        bcc     :+
        jmp     playSfx
:       ldy     #MR_FLAGS
        lda     [mp],y
        and     #MVF_BLADE
        beq     :+
        lda     #SFX_BLADE              ; a sword cut: a ringing steel whoosh
        jmp     playSfx
:       lda     #SFX_SWISH
        jmp     playSfx

; X = a fighter starting a move (mp: its record) -> C set and A = the SFX of their shout:
; the heavy blows (damage 15+, enders) always, the rest every other one.  voiceTab is each
; fighter's first voice SFX: +0 the cry, +1 the yell, +2 going down (0: no voice)
voiceAttack:
        .a16
        lda     fChar,x
        and     #$00FF
        tay
        lda     voiceTab,y
        and     #$00FF
        beq     @no
        sta     vTmp
        ldy     #MR_DMG
        lda     [mp],y
        and     #$00FF
        cmp     #15
        bcs     @hv
        ldy     #MR_KIND
        lda     [mp],y
        and     #$00FF
        cmp     #3
        beq     @hv
        lda     rng
        and     #$0100
        beq     @no
        lda     vTmp
        sec
        rts
@hv:    lda     vTmp
        inc     a
        sec
        rts
@no:    clc
        rts

; X = a fighter, A = 1 (the yell) or 2 (going down): their voice, if they have one
voiceSay:
        .a16
        sta     vTmp
        lda     fChar,x
        and     #$00FF
        tay
        lda     voiceTab,y
        and     #$00FF
        beq     :+
        clc
        adc     vTmp
        jmp     playSfx
:       rts

; mp = this fighter's move record
setMovePtr:
        .a16
        lda     fMove,x
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a                       ; *32 = MR_SIZE
        sta     tmp0
        lda     fChar,x
        and     #$00FF
        asl     a
        asl     a
        tay
        lda     moveTab,y
        clc
        adc     tmp0
        sta     mp
        MA8
        lda     moveTab+2,y
        sta     mp+2
        MA16
        rts

stAttack:
        .a16
        inc     fTimer,x
        jsr     setMovePtr
        jsr     shotFire                ; a sidearm shot: flash and bang on its first active frame
        lda     fAir,x
        beq     @ground
        ; air attack: keep flying
        jsr     jumpPhys
        bcc     :+
        lda     #10                     ; landing recovery after an air attack
        jmp     toLand
:       lda     fAnimEnd,x
        beq     :+
        lda     #ST_JUMP
        sta     fState,x
        lda     #AN_JUMP
        jmp     setAnim
:       rts
@ground:
        lda     fHitDone,x
        cmp     #2
        bne     :+
        jsr     lastWinOver             ; a multi-hit move plays out all its hits first
        bcc     :+
        jsr     tryCancel               ; it connected: cancel into the next hit
        bcc     :+
        rts
:       ; lunge forward until the active window ends
        ldy     #MR_A1
        lda     [mp],y
        and     #$00FF
        cmp     fFrame,x
        bcc     @late
        beq     @late
        ldy     #MR_STEP
        lda     [mp],y
        and     #$00FF
        beq     @end
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        jsr     walkSelf
        bra     @end
@late:  ldy     #MR_GRAB                ; a grapple that caught nothing: he stumbles out of it
        lda     [mp],y
        and     #$00FF
        beq     :+
        lda     fHitDone,x
        bne     :+
        lda     #18
        jmp     toLand
:       ; strings: from the end of the active window the next hit can cancel in (on a
        ; whiff or a block; once it connects, only the combo grammar above continues it)
        lda     fHitDone,x
        cmp     #2
        beq     @end
        jsr     tryChain
        bcc     @end
        rts
@end:   lda     fAnimEnd,x
        beq     :+
        stz     fState,x
        jsr     tryAttack               ; buffered follow-up
:       rts

; ---------------------------------------------------------------- jump / dash
startJump:
        .a16
        lda     #ST_JUMP
        sta     fState,x
        lda     #1
        sta     fAir,x
        stz     fAirAtk,x
        stz     fCrouch,x
        stz     fGuard,x
        stz     fTapT,x
        lda     #JUMPV
        sta     fVY,x
        lda     fVin,x
        ldy     #0
        bit     #FWD
        beq     :+
        ldy     #JUMPF
:       bit     #BACK
        beq     :+
        ldy     #.loword(-JUMPB)
:       tya
        sta     fJumpV,x
        lda     #SFX_SWISH
        jsr     playSfx
        lda     #AN_JUMP
        jmp     setAnim

stJump:
        .a16
        ; input leniency: on a pad the diagonal's Up often lands a frame or two before its
        ; forward / back, so a jump that took off straight still picks up its drift during
        ; the first 6 ticks of the rise
        lda     fJumpV,x
        bne     @ljDone
        lda     fVY,x
        bmi     @ljDone
        cmp     #(JUMPV - 6 * JGRAV)
        bcc     @ljDone
        lda     fVin,x
        ldy     #0
        bit     #FWD
        beq     @ljB
        ldy     #JUMPF
@ljB:   bit     #BACK
        beq     @ljSet
        ldy     #.loword(-JUMPB)
@ljSet: tya
        sta     fJumpV,x
@ljDone:
        lda     fAirAtk,x
        bne     :+
        jsr     tryAttack
        bcc     :+
        lda     #1
        sta     fAirAtk,x
        rts
:       jsr     jumpPhys
        bcc     :+
        lda     #4
        jmp     toLand
:       rts

; drift + gravity; carry set on landing
jumpPhys:
        .a16
        lda     fJumpV,x
        beq     :+
        jsr     walkSelf
:       jmp     airPhys

; A = landing recovery ticks
toLand:
        .a16
        sta     fTimer,x
        stz     fAir,x
        stz     fY,x
        stz     fVY,x
        lda     #ST_LAND
        sta     fState,x
        jsr     turnToward              ; may have landed on the other side
        lda     #AN_CROUCH
        jmp     setAnim


; ---------------------------------------------------------------- dizzy / finishers
; input history: each newly pressed direction / button becomes a token (F 1, B 2,
; D 3, Y 4, X 5, B 6, A 7, L 8) shifted into fHist2:fHist; 40 idle ticks clear it
histPush:
        .a16
        lda     fHistT,x
        inc     a
        sta     fHistT,x
        cmp     #40
        bcc     :+
        stz     fHist,x
        stz     fHist2,x
:       lda     fVinP,x
        bne     :+
        rts
:       sta     tmp0
        ldy     #0
@lp:    lda     tmp0
        and     histBits,y
        beq     @n
        tya
        lsr     a
        inc     a
        sta     tmp1
        lda     fHist2,x
        xba
        and     #$FF00
        sta     fHist2,x
        lda     fHist,x
        xba
        and     #$00FF
        ora     fHist2,x
        sta     fHist2,x
        lda     fHist,x
        xba
        and     #$FF00
        ora     tmp1
        sta     fHist,x
        stz     fHistT,x
@n:     iny
        iny
        cpy     #16
        bne     @lp
        rts
histBits: .word FWD, BACK, PAD_DOWN, PAD_Y, PAD_X, PAD_B, PAD_A, PAD_L

; X = fighter whose HP just hit 0.  Match-deciding KO -> dizzy at a sliver of health.
tryDizzy:
        .a16
        lda     finPhase
        bne     @no
        lda     phase
        cmp     #PH_FIGHT
        bne     @no
        txa
        eor     #2
        tay
        lda     gmode
        cmp     #GM_PRACT
        beq     :+                      ; practice: finishers any time
        lda     fWins,y
        cmp     #1
        bne     @no
:       jsl     roofCheck               ; the Rooftop: an ULTRA COMBO throws them off (inter.s)
        bcc     :+
        rts
:       lda     #0
        sta     fBufT,y                 ; the attacker's queued follow-ups are dropped
        lda     #1
        sta     fHP,x
        sta     finPhase
        lda     #ST_DIZZY
        sta     fState,x
        lda     #300
        sta     fTimer,x
        stz     fY,x
        stz     fVY,x
        stz     fAir,x
        stz     fPush,x
        stz     fCrouch,x
        stz     fGuard,x
        stz     fRecov,x                ; (the way back: mashed, from nothing)
        lda     #AN_DIZZY
        jsr     setAnim
        lda     #14
        sta     hitStop
        lda     #8
        sta     fFlash,x
        lda     #SFX_GONG
        jsr     playSfx
        phx
        ldy     #.loword(txtFinish)
        jsr     setMsg
        plx
        sec
        rts
@no:    clc
        rts

stDizzy:
        .a16
        jsl     dizzyMash               ; mashing out of it (inter.s): C set, back in the fight
        bcc     :+
        rts
:       dec     fTimer,x
        bne     :+
        stz     fHP,x                   ; nobody finished them: they drop
        ldy     #0
        phx
        jsr     setMsg
        plx
        jmp     toDown
:       rts

; X = fighter (finPhase 1): finisher code entered in range? -> carry set, started
finCheck:
        .a16
        txa
        eor     #2
        tay
        lda     fState,y
        cmp     #ST_DIZZY
        bne     @no
        lda     fState,x
        cmp     #ST_NEUTRAL
        beq     @ok
        cmp     #ST_SIDE
        beq     @ok
        cmp     #ST_DASH
        beq     @ok
        cmp     #ST_ATTACK
        bne     @no
@ok:    lda     dist
        bpl     :+
        eor     #$FFFF
        inc     a
:       cmp     #90
        bcs     @no
        lda     fChar,x
        and     #$00FF
        asl     a
        tay
        lda     finLoTab,y
        cmp     fHist,x
        bne     @no
        lda     finHiTab,y
        cmp     fHist2,x
        bne     @no
        jsr     startFinisher
        sec
        rts
@no:    clc
        rts

startFinisher:
        .a16
        stx     finSlot
        lda     #2
        sta     finPhase
        stz     fHist,x
        stz     fHist2,x
        stz     fBufT,x
        stz     fCombo,x
        stz     fCrouch,x
        stz     fGuard,x
        stz     fAir,x
        stz     fY,x
        stz     fVY,x
        lda     #ST_FINISH
        sta     fState,x
        jsl     statFatal               ; (the tournament's count: ending.s)
        txa
        eor     #2
        tay
        lda     #ST_FINISHED
        sta     fState,y
        lda     #0
        sta     fAir,y
        lda     fChar,x
        and     #$00FF
        asl     a
        tay
        lda     finTab,y
        sta     finPtr
        stz     finWait
        stz     finVHit
        stz     finKill
        stz     finGun
        lda     #$FF
        sta     finHitF
        lda     #SFX_CONFIRM
        jmp     playSfx

stFinish:
        .a16
        jsr     turnToward
        lda     fAir,x
        beq     @gnd
        jsr     jumpPhys
        bcc     @act
        stz     fAir,x
        lda     #AN_IDLE
        jsr     setAnim
        bra     @act
@gnd:   lda     finHold                 ; (unless the script keeps its distance)
        bne     @act
        lda     dist                    ; stay on top of the victim
        bpl     :+
        eor     #$FFFF
        inc     a
:       cmp     #44
        bcc     @act
        lda     #520
        jsr     walkSelf
@act:   lda     finHitF
        cmp     fFrame,x
        bne     :+
        lda     finHitOK
        bne     :+
        inc     finHitOK
        lda     finKill
        beq     @nh
        jsr     finDeath
        bra     :+
@nh:    jsr     finHit
:       lda     finWait
        beq     finStep
        dec     finWait
        beq     finStep
        rts

; run script steps until one takes time.  X = finisher
finStep:
        .a16
        lda     finPtr                  ; (the scripts are in BANK3)
        sta     finL
        lda     finBank
        sta     finL+2
        ldy     #1
        lda     [finL],y
        and     #$00FF
        sta     finP1
        iny
        lda     [finL],y
        and     #$00FF
        sta     finP2
        iny
        lda     [finL],y
        and     #$00FF
        sta     finP3
        lda     [finL]
        and     #$00FF
        cmp     #26
        bcc     :+
        lda     #0
:       asl     a
        tay
        lda     finOps,y
        sta     tmp6
        lda     finPtr
        clc
        adc     #4
        sta     finPtr
        txa
        eor     #2
        tay                             ; Y = victim
        jmp     (tmp6)
finOps: .word   .loword(fopEnd), .loword(fopAnim), .loword(fopWait), .loword(fopDim), .loword(fopLaunch)
        .word   .loword(fopJump), .loword(fopSlow), .loword(fopName), .loword(fopFinal), .loword(fopOrbit)
        .word   .loword(fopVAnim), .loword(fopVHit), .loword(fopPose), .loword(fopFAnim), .loword(fopKO)
        .word   .loword(fopVTurn), .loword(fopGunOn), .loword(fopVDeath), .loword(fopFreeze), .loword(fopSpray)
        .word   .loword(fopVJoint), .loword(fopSfx), .loword(fopSong), .loword(fopKBack), .loword(fopVPush)
        .word   .loword(fopExt)

fopExt:                                 ; ("ext", n, p): a finisher's own machinery (inter.s finExt)
        jsl     finExt                  ; (C set: it takes time - finWait)
        bcs     :+
        jmp     finStep
:       rts

fopEnd: lda     finPtr
        sec
        sbc     #4
        sta     finPtr
        lda     #60
        sta     finWait
        rts
; ---- Fatality steps
fopVAnim:                               ; the victim plays one of its base anims
        phx
        tyx
        lda     finP1
        jsr     setAnim
        plx
        jmp     finStep
fopVTurn:                               ; the victim is turned to face away
        lda     fFace,y
        eor     #$0080
        and     #$00FF
        sta     fFace,y
        jmp     finStep
fopGunOn:                               ; from here the scripted blows are gunshots
        lda     #1
        sta     finGun
        jmp     finStep
fopVDeath:                              ; the victim's death anim for the killing blow
        lda     finP1
        sta     finDeathAn
        jmp     finStep
fopFreeze:                              ; how long time stands still at the kill
        lda     finP1
        sta     finFreeze
        jmp     finStep
fopSpray:                               ; the kill throws a blood spray (2: straight up)
        lda     finP1
        bne     :+
        lda     #1
:       sta     finSpray
        jmp     finStep
fopVJoint:                              ; where the scripted blows bleed from (joint)
        lda     finP1
        asl     a
        sta     finVJ
        jmp     finStep
fopSfx: lda     finP1
        jsr     playSfx
        jmp     finStep
fopKBack:                               ; the killer steps back to give them room (and stays there)
        lda     #1
        sta     finHold
        lda     finP1
        asl     a
        asl     a
        asl     a
        asl     a
        sta     fPush,x
        lda     fFace,y
        and     #$00FF
        sta     fPushA,x
        jmp     finStep
fopVPush:                               ; the victim drives forward, at the killer
        lda     finP1
        asl     a
        asl     a
        asl     a
        asl     a
        sta     fPush,y
        lda     fFace,y
        and     #$00FF
        sta     fPushA,y
        jmp     finStep
fopSong:                                ; music: 0 = silence, n = that song
        lda     finP1
        bne     :+
        jsr     musicStop
        jmp     finStep
:       dec     a
        jsr     musicPlay
        jmp     finStep
fopVHit:                                ; victim's reaction to the scripted blows
        lda     finP1
        sta     finVHit
        jmp     finStep
fopPose:                                ; an anim with no blow in it
        lda     finP1
        jsr     setAnim
        lda     #$FF
        sta     finHitF
        stz     finKill
        lda     finP3
        sta     finWait
        rts
fopFAnim:                               ; an anim whose blow kills
        lda     #1
        sta     finKill
        bra     fopAnim2
fopKO:                                  ; the body stays down: the round is over
        lda     #3
        sta     finPhase
        lda     gmode
        cmp     #GM_PRACT
        beq     @pr
        lda     #ST_KO                  ; KO check ends the round ("FATALITY")
        sta     fState,y
        jmp     finStep                 ; (the killer holds his pose)
@pr:    stz     goreJ                   ; practice: the dummy gets back up, cleaned up
        stz     poolT
        lda     #HPMAX
        sta     fHP,y
        lda     #1
        sta     hudChg
        lda     #ST_DOWN
        sta     fState,y
        lda     #40
        sta     fTimer,y
        stz     fState,x
        lda     #AN_IDLE
        jsr     setAnim
        stz     finVHit
        jmp     finStep
fopAnim:
        stz     finKill
fopAnim2:
        lda     finP1
        jsr     setAnim
        lda     finP2
        sta     finHitF
        stz     finHitOK
        lda     finP3
        sta     finWait
        lda     #SFX_SWISH
        jmp     playSfx
fopWait:
        lda     finP1
        sta     finWait
        rts
fopDim: MA8
        lda     finP1
        sta     dimLvl
        MA16
        lda     finP2
        sta     dimT
        jmp     finStep
fopLaunch:
        lda     finP1
        asl     a
        asl     a
        asl     a
        asl     a
        sta     fVY,y
        lda     finP2
        asl     a
        asl     a
        asl     a
        asl     a
        sta     fPush,y
        lda     fFace,x
        and     #$00FF
        sta     fPushA,y
        lda     #1
        sta     fAir,y
        phx
        tyx
        lda     #AN_LAUNCHED
        jsr     setAnim
        plx
        jmp     finStep
fopJump:
        lda     #1
        sta     fAir,x
        lda     finP1
        asl     a
        asl     a
        asl     a
        asl     a
        sta     fVY,x
        lda     finP2
        bit     #$0080
        beq     :+
        ora     #$FF00
:       asl     a
        asl     a
        asl     a
        sta     fJumpV,x
        lda     #AN_JUMP
        jsr     setAnim
        lda     #SFX_SWISH
        jsr     playSfx
        jmp     finStep
fopSlow:
        lda     finP1
        sta     slowmo
        jmp     finStep
fopName:
        phx
        lda     fChar,x
        and     #$00FF
        asl     a
        tay
        lda     finNameTab,y
        tay
        jsr     setMsg
        plx
        jmp     finStep
fopOrbit:
        lda     finP1
        sta     finOrb
        jmp     finStep
fopFinal:
        ; the last blow: K.O., and the victim goes flying (often right out of the ring)
        jsr     finHit
        ldy     finSlot
        tya
        eor     #2
        tay
        lda     #0
        sta     fHP,y
        sta     fAir,y
        lda     #9
        sta     fAirHits,y
        lda     finP1
        asl     a
        asl     a
        asl     a
        asl     a
        sta     fVY,y
        lda     finP2
        asl     a
        asl     a
        asl     a
        asl     a
        sta     fPush,y
        lda     #ST_AIR
        sta     fState,y
        lda     #12
        sta     fFlash,y
        sta     hitStop
        phx
        tyx
        lda     #AN_LAUNCHED
        jsr     setAnim
        plx
        lda     #3
        sta     finPhase
        stz     fState,x
        lda     #AN_IDLE
        ldy     fAir,x
        beq     :+
        lda     #1                      ; finished in mid-air: fall back to the floor
        sta     fAirAtk,x
        lda     #ST_JUMP
        sta     fState,x
        lda     #AN_JUMP
:       jsr     setAnim
        lda     #SFX_HITHV
        jmp     playSfx

; a scripted blow lands on the victim.  X = finisher
finHit:
        .a16
        lda     finVHit                 ; a Fatality is not a combo: no hit count
        bne     :+
        inc     fCombo,x
        lda     fCombo,x
        jsr     showCombo
:
        txa
        eor     #2
        tay
        lda     #5
        sta     fFlash,y
        lda     finVHit
        bne     @held
        lda     #160
        sta     fPush,y
        lda     fFace,x
        and     #$00FF
        sta     fPushA,y
        lda     #2                      ; blood on the victim's chest
        bra     @sp
@held:  lda     finVJ                   ; Fatality: held in place, blood from the face (or where the script says)
        bne     @sp
        lda     #3 * 2
@sp:    cpy     #0
        beq     :+
        clc
        adc     #JBASE
:       sta     sparkJ
        lda     #12
        sta     sparkT
        lda     #3
        sta     hitStop
        lda     finGun                  ; a gunshot: muzzle flash at the killer's gun
        beq     @fist
        lda     #19 * 2
        cpx     #0
        beq     :+
        clc
        adc     #JBASE
:       sta     muzJ
        lda     #7
        sta     muzT
        lda     #SFX_SHOT
        bra     :+
@fist:  lda     fCombo,x
        lsr     a
        lda     #SFX_HIT
        bcc     :+
        lda     #SFX_HITHV
:       jsr     playSfx                 ; (the gunshot joins here)
        txa
        eor     #2
        tay
        phx
        tyx
        lda     finVHit
        bne     :++
        lda     fAir,x
        beq     :+
        lda     #520                    ; airborne: keep them up there
        sta     fVY,x
        lda     #AN_LAUNCHED
        bra     :++
:       lda     #AN_HIT
:       jsr     setAnim
        plx
        rts

; the Fatality blood pool keeps spreading (poolT counts up from the kill); the
; muzzle flash dies away
poolTick:
        .a16
        lda     muzT
        beq     :+
        dec     muzT
:       lda     poolT
        beq     :+
        cmp     #255
        bcs     :+
        inc     poolT
:       rts

; X = attacker, mp = its move.  A move flagged MVF_SHOT fires when its active window
; opens: muzzle flash at the gun's muzzle (joint 19) and the shot sound, hit or miss.
; The hit itself is the move's long hitbox (hitscan), checked like any other.
shotFire:
        .a16
        ldy     #MR_FLAGS
        lda     [mp],y
        and     #MVF_SHOT
        beq     @no
        jsr     winCount
        stz     winK
        ldy     #MR_WIN
@lp:    lda     [mp],y                  ; this window's start
        and     #$00FF
        cmp     fFrame,x
        beq     :+
        bcs     @next
:       phy
        lda     winK
        jsr     winBit
        ply
        sta     winS
        and     fShot,x
        bne     @next
        lda     winS
        ora     fShot,x
        sta     fShot,x
        lda     #19 * 2
        cpx     #0
        beq     :+
        clc
        adc     #JBASE
:       sta     muzJ
        lda     #7
        sta     muzT
        lda     #SFX_SHOT
        jmp     playSfx
@next:  iny
        iny
        inc     winK
        lda     winK
        cmp     winN
        bcc     @lp
@no:    rts

; ---- hit windows (mp = the move, X = the fighter)
; winN = the move's number of hit windows (1..3)
winCount:
        .a16
        phy
        ldy     #MR_NHIT
        lda     [mp],y
        and     #$00FF
        bne     :+
        lda     #1
:       sta     winN
        ply
        rts
; A = window index -> A = its bit (1, 2, 4)
winBit:
        .a16
        tay
        lda     #1
        cpy     #0
        beq     @r
:       asl     a
        dey
        bne     :-
@r:     rts
; carry set (winK = window) if fFrame is inside a hit window that hasn't resolved yet
winAt:
        .a16
        jsr     winCount
        stz     winK
        ldy     #MR_WIN
@lp:    lda     [mp],y
        and     #$00FF
        sta     winS
        lda     fFrame,x
        cmp     winS
        bcc     @next
        iny
        lda     [mp],y
        dey
        and     #$00FF
        sta     winS
        lda     fFrame,x
        cmp     winS
        bcs     @next
        phy
        lda     winK
        jsr     winBit
        ply
        and     fHitMask,x
        bne     @next
        lda     winK                    ; this window's own height, if it has one
        clc
        adc     #MR_WLVL
        tay
        lda     [mp],y
        and     #$00FF
        cmp     #$FF
        beq     :+
        sta     fLevel,x
:       lda     winK                    ; ... and its own striking joint (a kick, then the sword)
        clc
        adc     #MR_WHJ
        tay
        lda     [mp],y
        and     #$00FF
        cmp     #$FF
        bne     :+
        ldy     #MR_HJ
        lda     [mp],y
        and     #$00FF
:       sta     curHJ
        sec
        rts
@next:  iny
        iny
        inc     winK
        lda     winK
        cmp     winN
        bcc     @lp
        clc
        rts
; carry set once the move's last hit window has landed or gone by
lastWinOver:
        .a16
        jsr     winCount
        lda     winN
        dec     a
        sta     winK
        jsr     winBit
        and     fHitMask,x
        bne     @yes
        lda     winK
        asl     a
        clc
        adc     #MR_WIN + 1
        tay
        lda     [mp],y                  ; the last window's end
        and     #$00FF
        sta     winS
        lda     fFrame,x
        cmp     winS
        bcs     @yes
        clc
        rts
@yes:   sec
        rts

; the killing blow of a Fatality.  X = killer
finDeath:
        .a16
        jsr     finHit                  ; blood from the face, one more on the count
        txa
        eor     #2
        tay
        lda     #0
        sta     fHP,y
        lda     #1
        sta     hudChg
        lda     sparkJ                  ; the ruined head keeps bleeding
        inc     a
        inc     a
        sta     goreJ
        lda     #1                      ; and the blood starts to pool
        sta     poolT
        lda     finFreeze               ; time stands still for a moment
        bne     :+
        lda     #10
:       sta     hitStop
        lda     #40
        sta     slowmo
        lda     finSpray                ; the wound sprays
        beq     :+
        lda     sparkJ
        sta     sprayJ
        lda     #$8000                  ; (the renderer takes the wound's position as drawn)
        sta     sprayX
        txa
        eor     #2
        tay
        lda     fFace,y
        and     #$0080
        eor     #$0080                  ; (out the far side of the wound, away from the killer)
        sta     sprayD
        lda     #23                     ; already flying when time stops: it hangs in the air
        sta     sprayT
        lda     finSpray
        cmp     #2
        bne     :+
        lda     #1
        sta     sprayD                  ; a fountain out of the neck, from its first drops
        sta     sprayT
:       stz     finVHit
        stz     finKill
        stz     finGun
        stz     finSpray
        stz     finFreeze
        lda     finDeathAn
        bne     :+
        lda     #AN_V_DEAD
:       stz     finDeathAn
        phx
        tyx
        jsr     setAnim
        plx
        lda     #SFX_HITHV
        jmp     playSfx

stFinished:
        .a16
        lda     fAir,x
        beq     :+
        jsr     airPhys
        bcc     :+
        stz     fAir,x
        lda     #SFX_THUD
        jsr     playSfx
        lda     #AN_DOWN
        jmp     setAnim
:       rts


; A = FWD (dash in) or BACK (backdash)
startDash:
        .a16
        cmp     #FWD
        bne     @back
        lda     #900
        sta     fDashV,x
        lda     #12
        sta     fTimer,x
        lda     #AN_DASHF
        bra     @go
@back:  lda     #.loword(-780)
        sta     fDashV,x
        lda     #11
        sta     fTimer,x
        lda     #AN_DASHB
@go:    jsl     dashMod                 ; (a phantom's dash is faster: inter.s)
        pha
        lda     #ST_DASH
        sta     fState,x
        stz     fCrouch,x
        stz     fGuard,x
        pla
        jmp     setAnim

stDash:
        .a16
        jsr     turnToward
        lda     fDashV,x
        bmi     :+
        jsr     tryAttack               ; dash-in strikes
        bcc     :+
        rts
:       lda     fDashV,x
        jsr     walkSelf
        dec     fTimer,x
        bne     :+
        stz     fState,x
:       rts

stHit:
stBlock:
        .a16
        dec     fTimer,x
        bne     @r
        lda     fHP,x
        beq     @ko                     ; the combo that emptied the bar is over
        stz     fState,x
        jmp     guardNow
@r:     rts
@ko:    jmp     toDown

; X = fighter, back in neutral this tick: a guard held through a stagger or a get-up is up
; at once (a blow landing before the neutral state has run is blocked, not a free reset)
guardNow:
        .a16
        stz     fCrouch,x
        lda     fVin,x
        and     #PAD_DOWN
        beq     :+
        inc     fCrouch,x
:       lda     fVin,x
        and     #(BACK | PAD_R)
        beq     :+
        lda     #1
        sta     fGuard,x
:       rts

stFall:
        .a16
        dec     fTimer,x
        bne     :+
        jmp     toDown
:       rts

stThrown:
        .a16
        lda     fGrab,x
        beq     :+
        jmp     grabTick
:       dec     fTimer,x
        bne     :+
        jmp     toDown
:       rts

; ---------------------------------------------------------------- grapples
; The thrower's move holds the victim from the grab to its last frame: the victim plays
; its own victim anim for that grapple (fitted to its body: tools/fighters.py GRABS), in
; step with him, and stands where that grapple's table puts it, frame by frame: forward
; of where he stood (along his facing) and up off the floor.  Each listed impact frame
; lands with a thud and a shake.  At the end the victim lies there, knocked down.
; X = victim, A = grapple id + 1, [mp] = the thrower's move
grabStart:
        .a16
        sta     fGrab,x
        dec     a
        tay
        lda     #0
        cpy     #0
        beq     @m1
@mul:   clc
        adc     #NFIGHTER
        dey
        bne     @mul
@m1:    sta     tmp0
        lda     fChar,x
        and     #$00FF
        clc
        adc     tmp0
        sta     tmp0
        asl     a
        adc     tmp0                    ; * 3
        phx                             ; (the table is in BANK3: read long)
        tax
        lda     f:grapPtr+2,x
        and     #$00FF
        tay
        lda     f:grapPtr,x
        plx
        sta     fGrabP,x
        tya
        sta     fGrabB,x
        txa
        eor     #2
        tay                             ; Y = thrower
        lda     fX,y
        sta     fGrabX,x
        lda     fZ,y
        sta     fGrabZ,x
        lda     fFace,y
        eor     #$0080
        and     #$00FF
        sta     fFace,x
        lda     #ST_THROWN
        sta     fState,x
        lda     #0
        sta     fPush,x
        sta     fPush,y
        stz     fAir,x
        stz     fVY,x
        stz     fCrouch,x
        stz     fGuard,x
        lda     #$FFFF
        sta     fGrabF,x
        lda     #8
        sta     hitStop
        ; the thrower: from the grab frame on, in step with the victim
        phx
        tyx
        ldy     #MR_A0
        lda     [mp],y
        and     #$00FF
        sta     fFrame,x
        stz     fTick,x
        MA8
        jsr     framePtr
        MA16
        plx
        jsr     grabTab
        lda     [tmp0]
        and     #$00FF
        jsr     setAnim
        ; fall through: place it
; X = victim: stand where the table says for this frame
grabPlace:
        .a16
        jsr     grabTab
        lda     fFrame,x
        asl     a
        clc
        adc     #6
        tay
        lda     [tmp0],y                ; forward | up << 8 (half-texels)
        sta     gTmp
        lda     fGrabX,x
        sta     fX,x
        lda     fGrabZ,x
        sta     fZ,x
        stz     fXF,x
        stz     fZF,x
        lda     gTmp
        and     #$00FF
        bit     #$0080
        beq     :+
        ora     #$FF00
:       xba
        and     #$FF00                  ; * 256 (sub-units)
        pha
        lda     fFace,x
        eor     #$0080
        and     #$00FF
        tay                             ; the thrower's facing
        pla
        jsr     addPos
        lda     gTmp
        xba
        and     #$00FF
        sta     fY,x
        rts
; X = victim -> tmp0..tmp0+2 = long pointer to its grapple table
grabTab:
        .a16
        lda     fGrabB,x
        xba
        sta     tmp0+1                  ; bank -> tmp0+2
        lda     fGrabP,x
        sta     tmp0
        rts
grabTick:
        .a16
        lda     fAnimEnd,x
        bne     @end
        jsr     grabPlace
        lda     fFrame,x
        cmp     fGrabF,x
        beq     @done
        sta     fGrabF,x
        jsr     grabTab
        ldy     #2
@imp:   lda     [tmp0],y
        and     #$00FF
        cmp     fFrame,x
        beq     @hit
        iny
        cpy     #6
        bne     @imp
@done:  rts
@hit:   ; the slam: a heavy thud, the floor shakes, a spark on the body
        lda     #SFX_HITHV
        jsr     playSfx
        lda     #6
        sta     hitStop
        lda     #12
        sta     shakeT
        lda     #1 * 2
        cpx     #0
        beq     :+
        clc
        adc     #JBASE
:       sta     sparkJ
        lda     #12
        sta     sparkT
        rts
@end:   stz     fGrab,x
        stz     fY,x
        jmp     toDown

stAir:
        .a16
        jsr     airPhys
        bcc     :+
        jmp     toDown
:       rts

stRingout:
        .a16
        jsr     airPhys
        lda     fY,x
        bpl     :+
        cmp     #.loword(-300)
        bcs     :+
        lda     #.loword(-300)
        sta     fY,x
        stz     fVY,x
:       rts

; gravity; carry set when landing on the floor (ring-out falls through)
airPhys:
        .a16
        ldy     #GRAV
        lda     fState,x
        cmp     #ST_JUMP
        beq     @own
        cmp     #ST_ATTACK
        bne     @fall               ; (finisher leaps keep the floatier arc)
@own:   ldy     #JGRAV
@fall:  sty     tmp6
        lda     fVY,x
        sec
        sbc     tmp6
        sta     fVY,x
        MA8
        clc
        lda     fYF,x
        adc     fVY,x
        sta     fYF,x
        MA16
        lda     fVY,x
        xba
        and     #$00FF
        bit     #$0080
        beq     :+
        ora     #$FF00
:       adc     fY,x
        sta     fY,x
        lda     fState,x
        cmp     #ST_RINGOUT
        beq     @no
        lda     fY,x
        bpl     @no
        stz     fY,x
        stz     fVY,x
        sec
        rts
@no:    clc
        rts

toDown:
        .a16
        lda     #SFX_THUD
        jsr     playSfx
        stz     fY,x
        stz     fVY,x
        lda     gmode
        cmp     #GM_PRACT
        bne     :+
        lda     fHP,x                   ; practice: a "KO" just puts them down, healed
        bne     :+
        lda     #HPMAX
        sta     fHP,x
        lda     #1
        sta     hudChg
:       lda     fHP,x
        bne     :+
        lda     slowmo
        bne     @kst
        lda     #60
        sta     slowmo
@kst:   lda     #2                      ; (a fighter cries out going down)
        jsr     voiceSay
        lda     #ST_KO
        sta     fState,x
        lda     #AN_KO
        jmp     setAnim
:       lda     #ST_DOWN
        sta     fState,x
        lda     #50
        sta     fTimer,x
        lda     #AN_DOWN
        jmp     setAnim

stDown:
        .a16
        ; tech: a button after 16 ticks gets up early
        lda     fTimer,x
        cmp     #34
        bcs     :+
        lda     fVinP,x
        and     #(BUTTONS | PAD_UP | PAD_DOWN | FWD | BACK)
        beq     :+
        lda     #1
        sta     fTimer,x
:       dec     fTimer,x
        bne     :+
        lda     #ST_GETUP
        sta     fState,x
        lda     #AN_GETUP
        jmp     setAnim
:       rts

stGetup:
        .a16
        lda     fAnimEnd,x
        beq     :+
        stz     fState,x
        jsr     guardNow
        lda     gmode
        cmp     #GM_PRACT
        bne     :+
        lda     finPhase                ; practice: finisher over, camera back
        beq     :+
        stz     finPhase
        stz     finOrb
        stz     camOrbit
:       rts

stKO:
stWin:
        .a16
        rts

; ---------------------------------------------------------------- movement helpers
; A16 = speed (1/256 hu per tick, signed) along this fighter's facing
walkSelf:
        .a16
        pha
        lda     fFace,x
        and     #$00FF
        tay
        pla
        ; fall through
; A16 = speed, Y = angle (0..255): fX,fZ += speed * (cos, sin)  (with 8-bit fractions)
addPos:
        .a16
        sta     mBw
        sty     tmp6
        MA8
        lda     cos8,y
        sta     mB
        jsr     smul16x8
        .a16
        sta     tmp5
        MA8
        clc
        lda     fXF,x
        adc     tmp5
        sta     fXF,x
        MA16
        lda     tmp5
        xba
        and     #$00FF
        bit     #$0080
        beq     :+
        ora     #$FF00
:       adc     fX,x
        sta     fX,x
        ldy     tmp6
        MA8
        lda     sin8,y
        sta     mB
        jsr     smul16x8
        .a16
        sta     tmp5
        MA8
        clc
        lda     fZF,x
        adc     tmp5
        sta     fZF,x
        MA16
        lda     tmp5
        xba
        and     #$00FF
        bit     #$0080
        beq     :+
        ora     #$FF00
:       adc     fZ,x
        sta     fZ,x
        rts

; face the opponent (side view: left or right, at once)
turnToward:
        .a16
        jsl     ambTurn                 ; held facing (ambushed)
        bcc     :+
        rts
:       lda     lineAng
        cpx     #0
        beq     :+
        clc
        adc     #128
:       and     #$00FF
        sta     fFace,x
        rts

; keep fighters apart; dist = separation along the line between them
collide:
        .a16
        lda     fX+2
        sec
        sbc     fX
        sta     mBw
        MA8
        ldy     lineAng
        lda     cos8,y
        sta     mB
        jsr     smul16x8
        .a16
        sta     tmp4
        lda     fZ+2
        sec
        sbc     fZ
        sta     mBw
        MA8
        ldy     lineAng
        lda     sin8,y
        sta     mB
        jsr     smul16x8
        .a16
        clc
        adc     tmp4
        sta     dist
        lda     fGrab                   ; a grapple holds them where it wants them
        ora     fGrab+2
        ora     fHid                    ; an ambusher out of sight
        ora     fHid+2
        bne     @done
        ; airborne fighters pass over
        lda     fY
        ora     fY+2
        cmp     #24
        bcs     @done
        ; how close they can stand: the sum of the two fighters' body radii
        lda     fChar
        and     #$00FF
        tay
        lda     radTab,y
        and     #$00FF
        sta     tmp5
        lda     fChar+2
        and     #$00FF
        tay
        lda     radTab,y
        and     #$00FF
        clc
        adc     tmp5
        sta     tmp5
        lda     dist
        bmi     :+
        cmp     tmp5
        bcs     @done
:       lda     tmp5
        sec
        sbc     dist
        cmp     tmp5
        bcc     :+
        lda     tmp5
:       asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a                       ; *128: half the overlap per fighter
        sta     tmp7
        ldx     #2
        ldy     lineAng
        jsr     addPos
        lda     lineAng
        clc
        adc     #128
        and     #$00FF
        tay
        lda     tmp7
        ldx     #0
        jsr     addPos
@done:  rts

; stage limits: walls at either end, and the fighters can't get further apart than
; the screen shows.  Everyone stays on the fighting plane.
bounds:
        .a16
        lda     roofT                   ; (the Rooftop's drop: off the edge)
        beq     :+
        rts
:       lda     splS                    ; (BEYOND THE FOURTH WALL: off the plane, at the camera;
        ora     thrOn                   ;  the throne room's introduction: down the hall)
        bne     :+
        stz     fZ,x
:       lda     thrExt                  ; (outside the castle: no arena walls)
        bne     @sep
        lda     fX,x
        bmi     @left
        cmp     #STAGE_HALF + 1
        bcc     @sep
        lda     #STAGE_HALF
        bra     @wall
@left:  cmp     #.loword(-STAGE_HALF)
        bcs     @sep
        lda     #.loword(-STAGE_HALF)
@wall:  sta     fX,x
@sep:   lda     thrOn                   ; (the throne room's introduction: they're far apart)
        bne     @done
        txa
        eor     #2
        tay
        lda     fX,x
        sec
        sbc     fX,y
        bmi     @below
        cmp     #MAXSEP + 1
        bcc     @done
        lda     fX,y
        clc
        adc     #MAXSEP
        sta     fX,x
        rts
@below: cmp     #.loword(-MAXSEP)
        bcs     @done
        lda     fX,y
        sec
        sbc     #MAXSEP
        sta     fX,x
@done:  rts

; ---------------------------------------------------------------- hits
hitCheck:
        .a16
        lda     fState,x
        cmp     #ST_ATTACK
        beq     :+
@no:    rts
:       jsr     setMovePtr
        jsr     winAt                   ; inside a hit window that hasn't landed yet?
        bcc     @no
        txa
        eor     #2
        sta     oi
        tay
        ; can the opponent be hit at all?
        lda     fState,y
        cmp     #ST_FALL
        beq     @no
        cmp     #ST_DIZZY
        bne     :+
        lda     fTimer,y                ; a moment of grace for the finisher input
        cmp     #270
        bcs     @no
        lda     fState,y
:       cmp     #ST_JUMP
        bcs     :+                      ; jump, landing, dash: open
        cmp     #ST_DOWN
        bcc     :+
        jsl     otgCheck                ; down, getup, thrown, KO ...: only a grounded
        bcc     @no                     ; follow-up on a fallen body (inter.s)
:       lda     fLevel,x
        cmp     #9
        bne     @strike
        ; throw: standing, grounded, not mid-hit
        lda     fState,y
        cmp     #ST_HIT
        bcs     @no
        lda     fCrouch,y
        bne     @no
        lda     fAir,y
        bne     @no
        bra     @geo
@strike:
        ; lows pass under jumpers
        cmp     #2
        bne     :+
        lda     fY,y
        cmp     #12
        bcs     @no
        lda     fLevel,x
:       ; high attacks pass over crouchers
        cmp     #0
        bne     @geo
        lda     fCrouch,y
        beq     @geo
        rts
@geo:   jsl     evadeCheck              ; (a Shadow Step slips it: inter.s)
        bcc     :+
        rts
:       ; how far in front of the attacker the opponent stands (negative: behind)
        lda     fX,y
        sec
        sbc     fX,x
        sta     tmp4
        lda     fFace,x
        and     #$0080
        beq     :+
        lda     #0
        sec
        sbc     tmp4
        sta     tmp4
:       lda     fLevel,x
        cmp     #9
        bne     @boxes
        ; throw range: in front, close (reach grows with the two body radii)
        lda     fChar
        and     #$00FF
        tay
        lda     radTab,y
        and     #$00FF
        sta     tmp0
        lda     fChar+2
        and     #$00FF
        tay
        lda     radTab,y
        and     #$00FF
        clc
        adc     tmp0
        adc     #4
        sta     tmp0                    ; (36 + 4 for two 18s: as before)
        jsl     grabReach               ; (a grapple at range: inter.s)
        lda     tmp4
        sec
        sbc     #8
        cmp     tmp0
        bcs     @miss
        jmp     resolveHit
@miss:  rts
@boxes: ; the attacker's hitbox: around the striking joint of this frame,
        ; tmp0..tmp1 forward, tmp2..tmp3 up (from the floor)
        txy
        cpx     #0
        beq     :+
        ldy     #3
:       lda     fPtr,y
        sta     jp
        lda     fPtr+1,y
        sta     jp+1
        ldy     curHJ                   ; (this window's striking joint, from winAt)
        lda     [jp],y                  ; jx (lo) / jy (hi)
        sta     tmp5
        jsr     sext
        sta     tmp0
        sta     tmp1
        lda     tmp5
        xba
        jsr     sext
        clc
        adc     #JY_BIAS                ; (heights are stored JY_BIAS half-texels low)
        clc
        adc     fY,x
        sta     tmp2
        sta     tmp3
        ldy     #MR_HX0
        lda     [mp],y
        jsr     sext
        clc
        adc     tmp0
        sta     tmp0
        iny
        lda     [mp],y
        jsr     sext
        clc
        adc     tmp1
        sta     tmp1
        iny
        lda     [mp],y
        jsr     sext
        clc
        adc     tmp2
        sta     tmp2
        iny
        lda     [mp],y
        jsr     sext
        clc
        adc     tmp3
        sta     tmp3
        ; juggled opponents are a little easier to catch
        ldy     oi
        lda     fState,y
        cmp     #ST_AIR
        bne     :+
        lda     tmp2
        sec
        sbc     #JUGGLEY
        sta     tmp2
        lda     tmp3
        clc
        adc     #JUGGLEY
        sta     tmp3
:       ; the defender's hurtboxes: same facing (we are behind them) or mirrored
        lda     fFace,x
        eor     fFace,y
        and     #$0080
        sta     tmp5
        cpy     #0
        beq     :+
        ldy     #3
:       lda     fPtr,y
        sta     jp
        lda     fPtr+1,y
        sta     jp+1
        ldy     #HURT
        jsr     boxHit
        bcs     @hit
        ldy     #HURT + 4
        jsr     boxHit
        bcs     @hit
        rts
@hit:   jmp     resolveHit

; Y = offset of a hurtbox (x0 x1 y0 y1) at [jp]; carry set if the hitbox
; tmp0..tmp3 overlaps it.  tmp4 = defender's forward distance, tmp5 = 0 when both
; face the same way.  X preserved.
boxHit:
        .a16
        phx
        ldx     oi
        lda     [jp],y                  ; x0
        jsr     sext
        sta     tmp6
        iny
        lda     [jp],y                  ; x1
        jsr     sext
        sta     tmp7
        lda     tmp5
        beq     @same
        lda     tmp6                    ; facing each other: x0..x1 -> -x1..-x0
        eor     #$FFFF
        inc     a
        pha
        lda     tmp7
        eor     #$FFFF
        inc     a
        sta     tmp6
        pla
        sta     tmp7
@same:  lda     tmp4
        clc
        adc     tmp6                    ; their near edge
        sec
        sbc     tmp1                    ; beyond our far edge?
        beq     :+
        bpl     @no
:       lda     tmp4
        clc
        adc     tmp7                    ; their far edge
        sec
        sbc     tmp0                    ; short of our near edge?
        bmi     @no
        iny
        lda     [jp],y                  ; y0
        jsr     sext
        clc
        adc     fY,x
        sec
        sbc     tmp3
        beq     :+
        bpl     @no
:       iny
        lda     [jp],y                  ; y1
        jsr     sext
        clc
        adc     fY,x
        sec
        sbc     tmp2
        bmi     @no
        plx
        sec
        rts
@no:    plx
        clc
        rts

; low byte of A, sign extended
sext:
        .a16
        and     #$00FF
        bit     #$0080
        beq     :+
        ora     #$FF00
:       rts

; X = attacker, oi = defender, mp = move
;  X = attacker, oi = defender.  A move flagged MVF_PARRY (a sword counter) parries
;  anything that reaches it before its own cut: the blow is knocked aside with a clang,
;  the attacker staggers, and the counter's cut comes straight out.  Throws aren't parried.
parryCheck:
        .a16
        lda     fLevel,x
        cmp     #9
        bne     :+
        clc
        rts
:       ldy     oi
        lda     fState,y
        cmp     #ST_ATTACK
        beq     :+
        clc
        rts
:
        phx
        tyx
        jsr     setMovePtr              ; the defender's move
        ldy     #MR_FLAGS
        lda     [mp],y
        and     #MVF_PARRY
        beq     @nope
        ldy     #MR_A0
        lda     [mp],y
        and     #$00FF
        cmp     fFrame,x
        bcc     @nope
        beq     @nope
        sta     fFrame,x                ; parried: the counter cuts at once
        lda     #2
        sta     fHitDone,x              ; (and can cancel on as if it had landed)
        plx
        jsr     setMovePtr              ; (mp: the attacker's again)
        lda     #ST_HIT                 ; the attacker is knocked off balance
        sta     fState,x
        lda     #30
        sta     fTimer,x
        lda     #200
        sta     fPush,x
        txy
        lda     oi
        tax
        lda     fFace,x
        and     #$00FF
        tyx
        sta     fPushA,x
        lda     #AN_HIT
        jsr     setAnim
        lda     #6
        sta     hitStop
        lda     #6 * 2                  ; sparks off the steel at the attacker's hand
        cpx     #0
        beq     :+
        clc
        adc     #JBASE
:       sta     sparkJ
        lda     #6
        sta     sparkT
        lda     #SFX_CLANG
        jsr     playSfx
        sec
        rts
@nope:  plx
        jsr     setMovePtr
@no:    clc
        rts

resolveHit:
        .a16
        lda     fHitMask,x
        sta     hitPrev
        lda     winK
        jsr     winBit
        ora     fHitMask,x
        sta     fHitMask,x
        lda     fHitDone,x
        bne     :+
        lda     #1
        sta     fHitDone,x
:       jsr     parryCheck              ; caught by a sword counter's parry?
        bcc     :+
        rts
:
        ; blood on the victim, where the blow lands: head (high), chest (mid,
        ; throws), knee (low).  Index into the projected joint arrays (joint * 2)
        ldy     #MR_LVL
        lda     [mp],y
        and     #$00FF
        tay
        lda     #1 * 2                  ; mid / throw: chest
        cpy     #0
        bne     :+
        lda     #3 * 2                  ; high: head
:       cpy     #2
        bne     :+
        lda     #11 * 2                 ; low: near knee
:       cpx     #0
        bne     :+
        clc
        adc     #JBASE                  ; attacker is P1: the victim is P2
:       sta     sparkJ
        lda     #12
        sta     sparkT
        lda     #1
        sta     hudChg
        ; attacker's remaining frames -> stun base (ticks)
        ldy     #MR_TOTAL
        lda     [mp],y
        and     #$00FF
        sec
        sbc     fFrame,x
        asl     a
        sta     tmp6
        ldy     #MR_ADV
        lda     [mp],y
        and     #$00FF
        bit     #$0080
        beq     :+
        ora     #$FF00
:       asl     a
        clc
        adc     tmp6
        sta     tmp6                    ; remaining + advantage (ticks)
        ; push the defender away from the attacker (not along the attacker's facing:
        ; a crossing-up jump strikes from behind its own back) and turn it that way
        ldy     oi
        lda     fX,y
        sec
        sbc     fX,x
        beq     @level
        bmi     :+
        lda     #0
        bra     @push
:       lda     #128
        bra     @push
@level: lda     fFace,x
        and     #$00FF
@push:  sta     tmp7                    ; push direction
        eor     #128
        jsl     hitFace                 ; (turns them to the blow; notes a rear hit: inter.s)
        ; ---- blocked?
        lda     fLevel,x
        cmp     #9
        beq     @hit
        lda     fGuard,y
        beq     @hit
        lda     fState,y
        beq     :+                      ; neutral (incl. walking back) guards
        cmp     #ST_BLOCK
        bne     @hit                    ; ... and so does blockstun
:
        lda     fCrouch,y
        beq     @stGuard
        lda     fLevel,x
        cmp     #2
        bne     @hit                    ; mids beat crouch guard
        bra     @block
@stGuard:
        lda     fLevel,x
        cmp     #2
        beq     @hit                    ; lows beat standing guard
@block: phx
        tyx
        lda     #ST_BLOCK
        sta     fState,x
        lda     tmp6
        cmp     #6
        bpl     :+
        lda     #6
:       sta     fTimer,x
        lda     #380
        sta     fPush,x
        lda     tmp7
        sta     fPushA,x
        lda     #4
        sta     hitStop
        lda     #6
        sta     sparkT
        lda     #SFX_BLOCK
        jsr     playSfx
        plx
        rts
@hit:   lda     #2
        sta     fHitDone,x              ; connected: cancels open up
        ; ---- combo breaker: defender mashes L during an auto-double or a linker (as in
        ;      Killer Instinct: openers and enders can't be broken), once per round
        lda     fCombo,x
        cmp     #2
        bcc     @nobrk
        ldy     #MR_KIND
        lda     [mp],y
        and     #$00FF
        beq     @nobrk                  ; opener
        cmp     #3
        beq     @nobrk                  ; ender
        lda     fLevel,x
        cmp     #9
        beq     @nobrk
        ldy     oi
        lda     fState,y
        cmp     #ST_HIT
        bne     @nobrk
        lda     fBreak,y
        beq     @nobrk
        lda     fBufT,y
        beq     @nobrk
        lda     fBuf,y
        and     #PAD_L
        beq     @nobrk
        jmp     comboBreaker
@nobrk: ; ---- combo count: hits on an opponent still reeling
        ldy     oi
        lda     fState,y
        cmp     #ST_AIR
        beq     @kindOk
        cmp     #ST_HIT
        beq     @kindOk
        cmp     #ST_DOWN                ; (a grounded follow-up carries the combo on)
        beq     @kindOk
        stz     fCombo,x                ; not reeling: a fresh combo
        jsr     clearUses
@kindOk:
        ldy     #MR_KIND
        lda     [mp],y
        and     #$00FF
        sta     fLastKind,x
        ; uses of each move in this combo, for the repeat decay (damage and stagger).
        ; Multi-hit moves count once, on their first hit
        lda     hitPrev
        bne     @useDone
        lda     fMove,x                 ; count this move against the combo
        jsr     useIndex
        MA8
        lda     fUses,y
        cmp     #7
        bcs     :+
        inc     a
        sta     fUses,y
:       MA16
@useDone:
        lda     fMove,x                 ; repN: how many times this move has been used in the combo
        jsr     useIndex
        lda     fUses,y
        and     #$00FF
        bne     :+
        lda     #1
:       sta     repN
        inc     fCombo,x
        lda     fCombo,x
        cmp     #2
        bcc     :+
        jsr     showCombo
:       ; ---- damage: single hits are weak (half), every combo hit adds 1/16 more
        ;      (up to 2.5x); throws full; counter hit +25%, juggles 75%
        ldy     #MR_DMG
        lda     [mp],y
        and     #$00FF
        ldy     fLevel,x
        cpy     #9
        beq     @dmg
        lsr     a
        sta     tmp3
        lda     fCombo,x
        dec     a
        cmp     #24
        bcc     :+
        lda     #24
:       clc
        adc     #16
        tay
        lda     #0
:       clc
        adc     tmp3
        dey
        bne     :-
        lsr     a
        lsr     a
        lsr     a
        lsr     a
        bne     @dmg
        lda     #1
@dmg:   sta     tmp0
        ; repeats of one move in a combo: 1st full damage, 2nd 3/4, 3rd 1/2, 4th on 1/4
        lda     repN
        cmp     #2
        bcc     @rpD
        lda     tmp0
        lsr     a
        lsr     a
        sta     tmp3                    ; a quarter
        lda     repN
        cmp     #5
        bcc     :+
        lda     #4
:       dec     a                       ; quarters off: 1, 2, 3
        tay
        lda     tmp0
:       sec
        sbc     tmp3
        dey
        bne     :-
        cmp     #1
        bpl     :+
        lda     #1
:       sta     tmp0
@rpD:   ; ---- the berserker: in a rage he hits 25% harder; his hide takes less (defTab)
        lda     fChar,x
        and     #$00FF
        tay
        lda     rageTab,y
        and     #$00FF
        beq     @nrg
        lda     fHP,x
        cmp     #RAGE_HP
        bcs     @nrg
        lda     tmp0
        lsr     a
        lsr     a
        clc
        adc     tmp0
        sta     tmp0
@nrg:   ; ---- precision (punishTab): a blow into an opponent still recovering from their own
        ;      attack - whiffed or blocked - lands 3/8 harder, and says so
        jsr     punishCheck
        bcc     @npn
        lda     tmp0
        lsr     a
        lsr     a
        sta     tmp3
        lsr     a
        clc
        adc     tmp3
        clc
        adc     tmp0
        sta     tmp0
        jsr     punishMsg
@npn:   ldy     oi
        lda     fChar,y
        and     #$00FF
        tay
        lda     defTab,y
        and     #$00FF
        beq     @ndf                    ; 0 = takes it all
        sta     tmp3
        lda     #0
        ldy     tmp0
        beq     @ndf
:       clc
        adc     tmp3
        dey
        bne     :-
        xba
        and     #$00FF
        bne     :+
        lda     #1
:       sta     tmp0
@ndf:   jsl     dmgScale                ; ---- difficulty, a fragile defender (inter.s)
@ndm:   ; ---- armor: a heavy move (MVF_ARMOR) takes blows up to the end of its active
        ;      window without breaking (2 a move, 3 in a rage): the damage, not the reaction
        lda     fLevel,x
        cmp     #9
        beq     @nar                    ; (throws still take him)
        ldy     oi
        lda     fState,y
        cmp     #ST_ATTACK
        bne     @nar
        jsr     armorCheck
        bcc     @nar
        jmp     armorHit
@nar:
        ldy     oi
        lda     fState,y
        cmp     #ST_ATTACK
        bne     :+
        lda     tmp0
        lsr     a
        lsr     a
        clc
        adc     tmp0
        sta     tmp0
:       lda     fState,y
        cmp     #ST_AIR
        bne     :+
        lda     tmp0
        lsr     a
        lsr     a
        eor     #$FFFF
        sec
        adc     tmp0
        sta     tmp0
:       ; ---- reaction: knockdowns / launches only end combos (3+ hits), punish a
        ;      counter hit, or as sweeps (3); otherwise a stagger.  Enders only knock down as
        ;      the end of a real combo (an auto-double or linker before them)
        ldy     #MR_REACT
        lda     [mp],y
        and     #$00FF
        sta     tmp1
        beq     @rdone
        cmp     #3
        bne     :+
        lda     #1
        sta     tmp1
        bra     @rdone
:       ldy     #KD_ENDER               ; knockdown ender: a long combo only
        cmp     #1
        beq     :+
        ldy     #KD_LAUNCH              ; launcher: a long combo only
:       tya
        dec     a
        cmp     fCombo,x
        bcc     @rdone
        stz     tmp1
@rdone: lda     fCombo,x
        sta     tmp4
        cmp     #COMBO_CAP              ; a string this long: its last blow knocks them down
        bcc     :+                      ; (the combo is over; they get up and play again)
        lda     tmp1
        bne     :+
        inc     tmp1
:
        lda     fLevel,x
        sta     tmp2
        phx
        ldx     oi
        lda     fHP,x
        sec
        sbc     tmp0
        bcs     :+
        lda     #0
:       sta     fHP,x
        jsr     rageCheck
        lda     fHP,x
        bne     :+
        jsr     tryDizzy                ; match-deciding KO: FINISH THEM!
        bcc     :+
        plx
        rts
:       lda     fHP,x
        bne     :+
        lda     tmp4
        cmp     #3
        bcs     :+                      ; in a combo: keep them up (overkill!)
        lda     #90
        sta     slowmo
        lda     tmp1                    ; KO: at least a knockdown
        bne     :+
        inc     tmp1
:       lda     tmp7
        sta     fPushA,x
        stz     fCrouch,x
        stz     fGuard,x
        lda     #7
        sta     hitStop
        lda     #6
        sta     fFlash,x
        lda     #SFX_HIT
        ldy     tmp1
        bne     :+
        ldy     tmp4
        cpy     #5
        bcc     :++
:       lda     #SFX_HITHV
:       pha
        ldy     #MR_FLAGS
        lda     [mp],y
        and     #MVF_BLADE
        beq     :+
        pla
        lda     #SFX_SLASH              ; the sword bites
        pha
:       ldy     #MR_FLAGS
        lda     [mp],y
        and     #MVF_STEEL
        beq     :+
        pla
        lda     #SFX_CLANG              ; steel on bone
        pha
:       pla
        jsr     playSfx
        jsl     otgLand                 ; on a fallen body: it stays down (inter.s)
        bcc     :+
        plx
        rts
:       lda     tmp2
        cmp     #9
        bne     :+
        jmp     @thrown
:       lda     fAir,x
        beq     :+
        stz     fAir,x                  ; knocked out of a jump
        lda     #500
        sta     fVY,x
        brl     @air2
:       lda     fState,x
        cmp     #ST_AIR
        bne     :+
        brl     @juggle
:
        lda     tmp1
        cmp     #1
        bne     :+
        brl     @knock
:       cmp     #2
        bne     :+
        brl     @launch
:       ; stagger: long enough to link the next hit; little push inside a combo
        lda     #ST_HIT
        sta     fState,x
        lda     tmp6
        clc
        adc     #18
        cmp     #26
        bpl     :+
        lda     #26
:       sta     tmp3
        ; each repeat of the same move staggers less (STG_DEC), so spamming one
        ; move lets them recover and the combo drops on its own; variety keeps it going
        lda     repN
        cmp     #5
        bcc     :+
        lda     #5
:       tay
        lda     STG_DEC-1,y
        and     #$00FF
        eor     #$FFFF
        sec
        adc     tmp3
        sta     tmp3
        ; and the longer the combo, the shorter each stagger (COMBO_DECAY a hit past the
        ; fourth): mashed strings fall apart, timed ones still run long before the cap
        lda     tmp4
        sec
        sbc     #4
        bcc     @stg
        beq     @stg
        tay
        lda     tmp3
:       sec
        sbc     #COMBO_DECAY
        dey
        bne     :-
        cmp     #6
        bpl     :+
        lda     #6
:       sta     tmp3
@stg:   lda     tmp3
        sta     fTimer,x
        lda     #300
        ldy     tmp4
        cpy     #2
        bcc     :+
        lda     #70
:       sta     fPush,x
        lda     #AN_HIT
        ldy     tmp2
        cpy     #2
        bne     :+
        lda     #AN_HITLOW
:       jsr     setAnim
        plx
        rts
@knock: lda     #ST_FALL
        sta     fState,x
        lda     #28
        sta     fTimer,x
        lda     #760
        sta     fPush,x
        lda     #9
        sta     hitStop
        lda     #AN_FALL
        jsr     setAnim
        plx
        rts
@launch:
        lda     #1500
        sta     fVY,x
@air2:  stz     fAirHits,x
        lda     #ST_AIR
        sta     fState,x
        lda     #300
        sta     fPush,x
        lda     #9
        sta     hitStop
        lda     #AN_LAUNCHED
        jsr     setAnim
        plx
        rts
@juggle:
        inc     fAirHits,x
        lda     fAirHits,x
        cmp     #8
        bcs     :+
        lda     #1000                   ; pop back up (less each hit)
        sta     fVY,x
:       lda     #340
        sta     fPush,x
        plx
        rts
@thrown:
        ldy     #MR_GRAB
        lda     [mp],y
        and     #$00FF
        beq     :+
        jsr     grabStart               ; a grapple: held for the whole move
        plx
        rts
:       lda     #ST_THROWN
        sta     fState,x
        lda     #40
        sta     fTimer,x
        stz     fPush,x
        lda     #10
        sta     hitStop
        lda     #AN_THROWN
        jsr     setAnim
        plx
        rts

; ---------------------------------------------------------------- animation
; A16 = anim id
setAnim:
        .a16
        sta     fAnim,x
        stz     fFrame,x
        stz     fTick,x
        stz     fAnimEnd,x
        MA8
        jsr     framePtr
        MA16
        rts

; advance every 2 ticks (30 fps animation); loops or holds the last frame
animStep:
        .a16
        jsl     ovrAnim                 ; (System Override: faster)
        inc     fTick,x
        lda     fTick,x
        lsr     a
        bcs     @done
        lda     fChar,x
        and     #$00FF
        asl     a
        asl     a
        tay
        lda     fAnim,x
        asl     a
        asl     a
        clc
        adc     #2
        adc     animTabLo,y
        sta     tmp0
        MA8
        lda     animTabBk,y
        sta     tmp0+2
        lda     [tmp0]
        MA16
        and     #$00FF
        sta     tmp2
        lda     fFrame,x
        inc     a
        cmp     tmp2
        bcc     @set
        ldy     fAnim,x
        cpy     #NBASEANIM
        bcs     :+                      ; moves never loop
        lda     animLoop,y
        and     #$00FF
        bne     @wrap
:
        lda     #1
        sta     fAnimEnd,x
@done:  rts
@wrap:  lda     #0
@set:   sta     fFrame,x
        MA8
        jsr     framePtr
        MA16
        rts

; ---------------------------------------------------------------- rounds
phaseLogic:
        .a16
        inc     phaseT
        lda     phase
        asl     a
        tay
        lda     phaseTab,y
        sta     tmp6
        jmp     (tmp6)
phaseTab: .word .loword(phIntro), .loword(phFight), .loword(phEnd), .loword(phMatch)

phIntro:
        .a16
        jsl     bossIntro               ; (the Sovereign's own entrance: inter.s)
        bcc     :+
        rts
:       lda     phaseT
        cmp     #1
        bne     :+
        ldy     #.loword(txtRound)
        jsr     setMsg
        lda     roundNum
        clc
        adc     #'0'
        MA8
        sta     msgBuf+6
        MA16
        lda     roundNum                ; tournament: the new opponent's phrase as they step in
        cmp     #1
        bne     @ir
        lda     gmode
        ora     scene
        bne     @ir
        ldx     #2
        jmp     audioIntro
@ir:    rts
:       cmp     #80
        bne     :+
        lda     #SFX_GONG
        jsr     playSfx
        ldy     #.loword(txtFight)
        jmp     setMsg
:       cmp     #100
        bne     :+
        lda     #PH_FIGHT
        sta     phase
:       rts

phFight:
        .a16
        lda     phaseT
        cmp     #150
        bne     :+
        ldy     #0
        jsr     setMsg
:       lda     gmode
        cmp     #GM_PRACT
        bne     :+
        lda     phaseT                  ; practice: no clock, nobody loses
        cmp     #160
        bne     @prr
        ldy     #.loword(txtPrHint)
        jsr     setMsg
@prr:   rts
:       lda     gmode
        bne     :+
        inc     isTime                  ; (this fight's)
        inc     tTime                   ; tournament time (fighting only)
        bne     :+
        dec     tTime
:       lda     finPhase
        beq     :+
        cmp     #3
        bne     @noclk
:       ; clock
        inc     secTick
        lda     secTick
        cmp     #60
        bcc     :+
        stz     secTick
        lda     #1
        sta     hudChg
        dec     timeSec
        bne     @noclk
        lda     #2
        sta     endKind
        ldy     #.loword(txtTime)
        jmp     endRound
:
@noclk: ; ring out?
        lda     fState
        cmp     #ST_RINGOUT
        beq     @ring
        lda     fState+2
        cmp     #ST_RINGOUT
        beq     @ring
        ; KO?  (an empty bar only counts once they're down: combos can overkill)
        lda     fState
        cmp     #ST_KO
        beq     @ko
        lda     fState+2
        cmp     #ST_KO
        beq     @ko
        rts
@ring:  lda     #1
        sta     endKind
        ldy     #.loword(txtRing)
        lda     finPhase
        cmp     #3
        bne     :+
        ldy     #.loword(txtFin)
:       jmp     endRound
@ko:    stz     endKind
        ldy     #.loword(txtKO)
        lda     finPhase
        cmp     #3
        bne     :+
        ldy     #.loword(txtFin)
:
        ; fall through
endRound:
        .a16
        jsr     setMsg
        lda     #SFX_GONG
        jsr     playSfx
        lda     #PH_END
        sta     phase
        stz     phaseT
        ; winner: ring-out loser / KO / more health; $FF = draw
        lda     #$FF
        sta     winner
        lda     fState
        cmp     #ST_RINGOUT
        bne     :+
        lda     #2
        sta     winner
        rts
:       lda     fState+2
        cmp     #ST_RINGOUT
        bne     :+
        stz     winner
        rts
:       lda     fHP
        cmp     fHP+2
        beq     :+
        bcc     @p2
        stz     winner
        rts
@p2:    lda     #2
        sta     winner
:       rts

phEnd:
        .a16
        lda     phaseT
        cmp     #100
        bne     @t2
        jsl     statRound
        ldx     winner
        cpx     #4
        bcs     :+
        inc     fWins,x
        lda     #1
        sta     hudChg
        lda     fState,x
        cmp     #ST_BLOCK + 1
        bcs     :+
        lda     #ST_WIN
        sta     fState,x
        lda     #AN_WIN
        jsr     setAnim
        lda     #1                      ; (the victory shout)
        jsr     voiceSay
:       rts
@t2:    cmp     #130
        bne     @t3
        ; announce the winner
        ldx     winner
        cpx     #4
        bcs     :+
        jsr     msgWins
:       rts
@t3:    cmp     #260
        bne     :+
        lda     fWins
        cmp     #2
        bcs     @match
        lda     fWins+2
        cmp     #2
        bcs     @match
        inc     roundNum
        MA8
        jsr     newRound
        MA16
:       rts
@match: lda     #PH_MATCH
        sta     phase
        stz     phaseT
        rts

phMatch:
        .a16
        lda     phaseT
        cmp     #1
        bne     @t1
        lda     scene
        bne     @t1r
        ldx     #0                      ; the winner's victory phrase
        lda     fWins
        cmp     fWins+2
        bcs     @win
        ldx     #2
@win:   jmp     audioWin
@t1r:   rts
@t1:    cmp     #40
        bne     @t2
        lda     scene
        bne     :+                      ; attract: nothing to say
        lda     gmode
        bne     :+
        ldy     #.loword(txtOver)
        lda     fWins
        cmp     #2
        bcc     @say
        lda     ladder
        cmp     #LADDER_LEN - 1
        bcc     :+
        ldy     #.loword(txtChamp)
@say:   jmp     setMsg
:       rts
@t2:    cmp     #200
        beq     :+
        rts
:       lda     scene
        beq     :+
        jmp     toSplash                ; attract: back to the splash
:       lda     gmode
        beq     :+
        jmp     toSelect                ; versus: back to the select screen
:       jsl     interEnter              ; tournament: the intermission (or the records)
        rts

; ---------------------------------------------------------------- pause menu
; items: RESUME, MOVE LIST (not in 2 player), FORFEIT / EXIT
pauseTick:
        .a16
        lda     pauseSlot
        tax
        lda     padP,x
        sta     tmp0
        ldy     #4                      ; last item index * 2
        lda     gmode
        cmp     #GM_VS
        bne     :+
        ldy     #2
:       sty     tmp1
        lda     tmp0
        and     #PAD_DOWN
        beq     :++
        lda     pauseSel
        cmp     tmp1
        bcc     :+
        lda     #$FFFE
:       inc     a
        inc     a
        sta     pauseSel
        bra     @mv
:       lda     tmp0
        and     #PAD_UP
        beq     @sel
        lda     pauseSel
        bne     :+
        lda     tmp1
        inc     a
        inc     a
:       dec     a
        dec     a
        sta     pauseSel
@mv:    lda     #1
        sta     hudChg
        lda     #SFX_SELECT
        jmp     playSfx
@sel:   lda     tmp0
        and     #PAD_START
        beq     :+
        stz     pauseSel                ; START again: resume
        bra     @go
:       lda     tmp0
        and     #(PAD_A | PAD_B)
        bne     :+
        rts
:       and     #PAD_B
        beq     @go
        stz     pauseSel                ; B: resume
@go:    lda     #SFX_CONFIRM
        jsr     playSfx
        lda     pauseSel
        beq     @resume
        lda     gmode
        cmp     #GM_VS
        bne     :+
        lda     pauseSel                ; 2 player: item 1 = forfeit
        cmp     #2
        beq     @quit
:       lda     pauseSel
        cmp     #2
        bne     @quit
        ldx     pauseSlot               ; move list for whoever paused
        lda     fChar,x
        and     #$00FF
        jmp     toMoves
@quit:  stz     paused
        stz     mSel
        jmp     toMenu
@resume:
        stz     paused
        lda     #1
        sta     hudChg
        rts

; arcade opponent: the characters after the player's, in order
oppChar:
        .a16
        lda     bossDbg                 ; (test hook: the boss)
        bne     :+
        lda     ladder                  ; the end of the ladder: the Sovereign
        cmp     #LADDER_LEN
        bcc     :++
:       lda     #NFIGHTER - 1
        rts
:       lda     fChar
        and     #$00FF
        sec
        adc     ladder                  ; char + 1 + ladder
:       cmp     #NPLAY
        bcc     :+
        sbc     #NPLAY
        bra     :-
:       rts

; random fighter, 0 .. NFIGHTER-1
rndChar:
        .a16
        jsr     rngStep
        lda     rng
        and     #$001F
:       cmp     #NPLAY
        bcc     :+
        sbc     #NPLAY
        bra     :-
:       rts

toTitle:
        .a16
        lda     #CTX_MENU
        jsr     audioContext
        lda     #SC_TITLE
        sta     scene
        stz     paused
        lda     dispMode
        ora     selDisp
        bne     :+
        jsr     dispOff                 ; (already in the fight display: re-pick the HDMA tables)
        MA8
        jsr     setupHdma
        MA16
        jsr     dispOn
        bra     :++
:       jsr     enterFightDisplay
:       lda     #1
        sta     bandDirty
        lda     #1
        sta     demo
        stz     p2Human
        jsr     rndChar
        sta     fChar
        jsr     rndChar
        sta     fChar+2
        lda     #1
        sta     hudChg
        MA8
        jsr     newMatch
        MA16
        rts

; X = slot, A = character
selSet:
        .a16
        and     #$00FF
        sta     fChar,x
        MA8
        lda     #1
        sta     palDirty
        sta     shapeDirty
        MA16
        sta     hudChg
        lda     #SFX_SELECT
        jsr     playSfx
        lda     #AN_IDLE
        jmp     setAnim

; Y = text address (0-terminated, RODATA) or 0 to clear
setMsg:
        .a16
        lda     #1
        sta     hudChg
        MA8
        ldx     #0
        cpy     #0
        beq     @end
:       lda     a:0,y
        beq     @end
        sta     msgBuf,x
        iny
        inx
        cpx     #29
        bne     :-
@end:   stz     msgBuf,x
        MA16
        rts

; A16 = n -> comboBuf = "<n><Y text>", Y text 0-terminated (X preserved)
numText:
        .a16
        phx
        phy
        ldy     #0
:       cmp     #10
        bcc     :+
        sbc     #10
        iny
        bra     :-
:       sta     tmp3
        ldx     #0
        tya
        beq     :+
        clc
        adc     #'0'
        MA8
        sta     comboBuf
        MA16
        inx
:       lda     tmp3
        clc
        adc     #'0'
        MA8
        sta     comboBuf,x
        inx
        ply
:       lda     a:0,y
        sta     comboBuf,x
        beq     :+
        iny
        inx
        bra     :-
:       MA16
        lda     #1
        sta     hudChg
        plx
        rts

; A16 = hit count during a combo
showCombo:
        .a16
        ldy     #.loword(txtHits)
        jsr     numText
        lda     #90
        sta     comboT
        rts

; combo over?  (defender back on their feet / blocking / down) -> rank it
comboTick:
        .a16
        ldx     #0
        jsr     comboEnd
        ldx     #2
        jsr     comboEnd
        lda     comboT
        beq     :+
        dec     comboT
        bne     :+
        MA8
        stz     comboBuf
        MA16
        lda     #1
        sta     hudChg
:       rts

comboEnd:
        .a16
        lda     fCombo,x
        beq     @r
        txa
        eor     #2
        tay
        lda     fState,y
        cmp     #ST_HIT
        beq     @r
        cmp     #ST_AIR
        beq     @r
        cmp     #ST_FALL
        beq     @r
        cmp     #ST_FINISHED
        beq     @r
        lda     gmode
        cmp     #GM_PRACT
        bne     :+
        lda     fHP,y                   ; practice: the dummy heals between combos
        beq     :+
        lda     #HPMAX
        sta     fHP,y
        lda     #1
        sta     hudChg
:       lda     fCombo,x
        stz     fCombo,x
        cmp     #3
        bcc     @r
        pha
        lda     gmode
        bne     :+
        cpx     #0
        bne     :+
        lda     scene
        bne     :+
        jsl     statCombo               ; tournament: combos of 3+ hits
:       pla
        ; "<n> HIT <RANK> COMBO"
        pha
        cmp     #22
        bcc     :+
        lda     #21
:       asl     a
        tay
        lda     rankTab-6,y
        tay
        pla
        jsr     numText
        lda     #150
        sta     comboT
        lda     #SFX_COMBO
        jmp     playSfx
@r:     rts

rankTab: .word  .loword(rk3), .loword(rk4), .loword(rk5), .loword(rk6), .loword(rk7), .loword(rk8)
        .word   .loword(rk9), .loword(rk10), .loword(rk11), .loword(rk12), .loword(rk12), .loword(rk12)
        .word   .loword(rk12), .loword(rk16), .loword(rk16), .loword(rk16), .loword(rk16), .loword(rk16), .loword(rk21)
rk3:    .byte   " HIT TRIPLE COMBO", 0
rk4:    .byte   " HIT SUPER COMBO", 0
rk5:    .byte   " HIT HYPER COMBO", 0
rk6:    .byte   " HIT BRUTAL COMBO", 0
rk7:    .byte   " HIT MASTER COMBO", 0
rk8:    .byte   " HIT AWESOME COMBO", 0
rk9:    .byte   " HIT BLASTER COMBO", 0
rk10:   .byte   " HIT MONSTER COMBO", 0
rk11:   .byte   " HIT KING COMBO", 0
rk12:   .byte   " HIT KILLER COMBO!", 0
rk16:   .byte   " HIT INSANE COMBO!", 0
rk21:   .byte   " HIT ULTRA COMBO!!!", 0
txtBreak: .byte "COMBO BREAKER!", 0

; X = attacker, oi = defender who broke the combo
comboBreaker:
        .a16
        stz     fCombo,x
        ldy     oi
        lda     fBreak,y
        dec     a
        sta     fBreak,y
        lda     #0
        sta     fBufT,y
        sta     fState,y                ; defender recovers at once
        lda     fFace,y
        and     #$00FF
        sta     fPushA,x
        lda     #600
        sta     fPush,x
        lda     #ST_HIT
        sta     fState,x
        lda     #34
        sta     fTimer,x
        lda     #8
        sta     fFlash,x
        lda     #AN_HIT
        jsr     setAnim
        phx
        ldx     oi
        lda     #AN_GUARD
        jsr     setAnim
        plx
        lda     #14
        sta     hitStop
        lda     #SFX_BREAKER
        jsr     playSfx
        MA8
        ldy     #0
:       lda     txtBreak,y
        sta     comboBuf,y
        beq     :+
        iny
        bra     :-
:       MA16
        lda     #150
        sta     comboT
        lda     #1
        sta     hudChg
        rts

; X = winner slot: "<NAME> WINS"
msgWins:
        .a16
        lda     fChar,x
        and     #$00FF
        sta     tmp0
        asl     a
        asl     a
        asl     a
        sec
        sbc     tmp0                    ; *7
        tay
        MA8
        ldx     #0
:       lda     fighterNames,y
        cmp     #' '
        beq     :+
        sta     msgBuf,x
        iny
        inx
        cpx     #7
        bne     :-
:       ldy     #0
:       lda     txtWins,y
        sta     msgBuf,x
        beq     :+
        iny
        inx
        bra     :-
:       lda     #1
        sta     hudChg
        MA16
        rts

txtRound: .byte "ROUND 1", 0
txtFight: .byte "FIGHT!", 0
txtKO:    .byte "K.O.", 0
txtRing:  .byte "RING OUT!", 0
txtTime:  .byte "TIME", 0
txtWins:  .byte " WINS", 0
txtPaused: .byte "- PAUSED -", 0
txtPrHint: .byte "SELECT: DIZZY THE DUMMY", 0
pauseTxt:  .word .loword(tpR), .loword(tpM), .loword(tpF), .loword(tpE)
pauseTxtS: .word .loword(tpR2), .loword(tpM2), .loword(tpF2), .loword(tpE2)
tpR:  .byte "RESUME", 0
tpM:  .byte "MOVE LIST", 0
tpF:  .byte "FORFEIT", 0
tpE:  .byte "EXIT PRACTICE", 0
tpR2: .byte "> RESUME <", 0
tpM2: .byte "> MOVE LIST <", 0
tpF2: .byte "> FORFEIT <", 0
tpE2: .byte "> EXIT PRACTICE <", 0
txtHits:  .byte " HITS", 0
txtBerserk: .byte "BERSERK!", 0
txtPunish: .byte "PUNISH!", 0
txtFin:   .byte "FATALITY", 0
txtFinish: .byte "FINISH THEM!", 0
txtFree:   .byte "SECOND WIND!", 0
txtOver:  .byte "DEFEATED", 0
txtChamp: .byte "CHAMPION!", 0
txtTitle: .byte "SAVAGE DOMINION", 0
txtStart: .byte "PRESS START", 0
txtReady: .byte "READY!", 0

; ---------------------------------------------------------------- HUD (BG3 rows 1..4)
; row 0: names + round pips, row 1: health bars + clock, row 3: message
hudCompose:
        .a8
        lda     hudChg
        bne     :+
        rts
:       stz     hudChg
        lda     selDisp
        beq     :+
        rts                             ; the select screen's text is its own (selDraw)
:       MA16
        ldx     #0
        lda     #$2000                  ; blank, priority
:       sta     hudBuf,x
        inx
        inx
        cpx     #256
        bne     :-
        lda     thrOn                   ; (the throne room's introduction: no HUD, the band its own)
        beq     :+
        jmp     @out
:       lda     scene
        cmp     #SC_TITLE
        bne     :+
        jsr     bandCompose
        jmp     @out
:       jsr     bandClear
        lda     scene
        bne     @sel
        jmp     @fight
@sel:   jsr     arenaHud                ; (the arena select; the fighter select draws its own text)
        jmp     @out
@fight: lda     paused
        beq     @names
        ; pause menu over the HUD rows
        ldy     #.loword(txtPaused)
        lda     #0
        jsr     hudCenter
        ldx     #0
@pi:    phx
        txa
        lsr     a
        inc     a
        sta     tmp6                    ; row
        lda     gmode
        cmp     #GM_VS
        bne     :+
        txa                             ; 2 player: no move list (memory only!)
        beq     :+
        clc
        adc     #2
        tax
:       lda     gmode
        cmp     #GM_PRACT
        bne     :+
        cpx     #4
        bne     :+
        ldx     #6                      ; practice: "EXIT PRACTICE"
:       ldy     pauseTxt,x
        lda     1,s
        cmp     pauseSel
        bne     :+
        ldy     pauseTxtS,x
:       lda     tmp6
        jsr     hudCenter
        plx
        inx
        inx
        lda     gmode
        cmp     #GM_VS
        bne     :+
        cpx     #4
        beq     @pd
:       cpx     #6
        bne     @pi
@pd:    jmp     @out
@names: ; names
        lda     fChar
        ldx     #1*2
        jsr     hudName
        lda     fChar+2
        ldx     #24*2
        jsr     hudName
        ; round pips
        ldx     #9*2
        lda     fWins
        ldy     #$2400
        jsr     hudPips
        ldx     #21*2
        lda     fWins+2
        ldy     #$2800
        jsr     hudPips
        ; P1 bar (cols 1..13, fills from the left)
        lda     fHP
        lsr     a
        sta     tmp0
        ldx     #(32 + 1) * 2
        ldy     #13
:       lda     tmp0
        cmp     #9
        bcc     :+
        lda     #8
:       pha
        clc
        adc     #BAR_TILE0 | $2400
        sta     hudBuf,x
        pla
        eor     #$FFFF
        sec
        adc     tmp0
        sta     tmp0
        inx
        inx
        dey
        bne     :--
        ; P2 bar (cols 30..18, mirrored)
        lda     fHP+2
        lsr     a
        sta     tmp0
        ldx     #(32 + 30) * 2
        ldy     #13
:       lda     tmp0
        cmp     #9
        bcc     :+
        lda     #8
:       pha
        clc
        adc     #BAR_TILE0 | $6800
        sta     hudBuf,x
        pla
        eor     #$FFFF
        sec
        adc     tmp0
        sta     tmp0
        dex
        dex
        dey
        bne     :--
        ; clock
        lda     timeSec
        ldy     #0
:       cmp     #10
        bcc     :+
        sbc     #10
        iny
        bra     :-
:       clc
        adc     #('0' - 32) | $2000
        sta     hudBuf + (32 + 16) * 2
        tya
        clc
        adc     #('0' - 32) | $2000
        sta     hudBuf + (32 + 15) * 2
        ; combo counter / rank on row 2
        ldy     #.loword(comboBuf)
        lda     #2
        jsr     hudCenter
        ; message, centred on row 3
        ldy     #.loword(msgBuf)
        lda     #3
        jsr     hudCenter
@out:   MA8
        lda     #1
        sta     hudDirty
        rts

; Y = 0-terminated text (bank $80 / low RAM), A = row: centred
hudCenter:
        .a16
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        sta     tmp2                    ; row * 64
        sty     tmp3
        ldx     #0
:       lda     a:0,y
        and     #$00FF
        beq     :+
        iny
        inx
        bra     :-
:       txa
        lsr     a
        eor     #$FFFF
        sec
        adc     #16
        asl     a
        clc
        adc     tmp2
        tax
        ldy     tmp3
        ; fall through
; Y = text, X = hud offset
hudText:
        .a16
:       lda     a:0,y
        and     #$00FF
        beq     :+
        sec
        sbc     #32
        ora     #$2000
        sta     hudBuf,x
        inx
        inx
        iny
        bra     :-
:       rts

; A = character, X = hud offset
hudName:
        .a16
        and     #$00FF
        sta     tmp0
        asl     a
        asl     a
        asl     a
        sec
        sbc     tmp0
        tay
        lda     #7
        sta     tmp1
:       lda     fighterNames,y
        and     #$00FF
        sec
        sbc     #32
        ora     #$2000
        sta     hudBuf,x
        iny
        inx
        inx
        dec     tmp1
        bne     :-
        rts

; A = wins, X = hud offset, Y = attribute
hudPips:
        .a16
        sta     tmp0
        sty     tmp1
        lda     #BAR_TILE0
        ldy     tmp0
        beq     :+
        lda     #BAR_TILE0 + 8
:       ora     tmp1
        sta     hudBuf,x
        lda     #BAR_TILE0
        ldy     tmp0
        cpy     #2
        bcc     :+
        lda     #BAR_TILE0 + 8
:       ora     tmp1
        sta     hudBuf+2,x
        rts

; ---------------------------------------------------------------- CPU fighter (X = slot)
; returns A16 = virtual pad for this tick
aiThink:
        .a16
        jsr     rngStep
        txa
        eor     #2
        tay                             ; Y = opponent
        jsr     aiLevel
        sta     aiLv
        phx                             ; this level's row of aiParam -> aiPrm
        phy
        xba
        lsr     a
        lsr     a                       ; * 64
        tax
        ldy     #0
:       lda     f:aiParam,x
        sta     aiPrm,y
        inx
        inx
        iny
        iny
        cpy     #AP_SIZE
        bne     :-
        ply
        plx
        ; opponent dizzy: go for the finisher (more often at higher levels)
        lda     fState,y
        cmp     #ST_DIZZY
        beq     :+
        stz     aiFinGo,x
        brl     @nfin
:       lda     aiFinGo,x
        bne     @fgo
        lda     #2
        sta     aiFinGo,x
        lda     fChar,x                 ; (THE SOVEREIGN never passes one up)
        and     #$00FF
        cmp     #NFIGHTER - 1
        beq     :+
        lda     aiPrm+AP_FIN
        sta     tmp0
        lda     rng
        and     #$0007
        cmp     tmp0
        bcs     @fgo2                   ; no: just knock them out
:
        lda     #1
        sta     aiFinGo,x
        stz     aiSeqI,x
        lda     #10                     ; let go of the stick first
        sta     aiSeqT,x
@fgo:   cmp     #1
        beq     :+
@fgo2:  brl     @nfin
:       stz     aiPress,x
        lda     dist
        bpl     :+
        eor     #$FFFF
        inc     a
:       cmp     #60
        bcc     @seq
        stz     aiSeqI,x
        lda     #10
        sta     aiSeqT,x
        lda     #FWD
        sta     aiHold,x
        brl     @out
@seq:   stz     aiHold,x
        lda     aiSeqT,x
        beq     :+
        dec     aiSeqT,x
        brl     @out
:       lda     aiSeqI,x
        cmp     #4
        bcc     :+
        stz     aiSeqI,x                ; didn't take: try again
        lda     #40
        sta     aiSeqT,x
        brl     @out
:       lda     fChar,x
        and     #$00FF
        asl     a
        asl     a
        clc
        adc     aiSeqI,x
        tay
        lda     finSeqTab,y
        and     #$00FF
        dec     a
        asl     a
        tay
        lda     histBits,y
        sta     aiPress,x
        inc     aiSeqI,x
        lda     #6
        sta     aiSeqT,x
        brl     @out
@nfin:
        ; combo breaker attempts when caught in a combo
        lda     fState,x
        cmp     #ST_HIT
        bne     @nbrk
        lda     fCombo,y
        cmp     #2
        bcc     @nbrk
        lda     rng
        and     #$001F
        cmp     aiPrm+AP_BRK
        bcs     @nbrk
        lda     aiPrm+AP_REFILL
        beq     :+
        sta     fBreak,x
:       lda     #PAD_L
        sta     aiPress,x
        brl     @out
@nbrk:  ; combos: after a connecting hit, press a follow-up (longer combos at higher levels)
        lda     fState,x
        cmp     #ST_ATTACK
        bne     @nstr
        lda     fHitDone,x
        cmp     #2
        bne     @nstr
        lda     aiPrm+AP_COMBO
        cmp     fCombo,x
        bcc     @nstr                   ; long enough for this level
        beq     @nstr
        lda     rng
        and     #$0003
        bne     @nstr
        lda     fChar,x
        and     #$00FF
        asl     a
        phy
        tay
        lda     aiChTab,y
        sta     tmp2
        lda     fMove,x
        asl     a
        tay
        lda     (tmp2),y
        bne     :+
        lda     fChar,x                 ; no string: cancel into a random move
        and     #$00FF
        asl     a
        tay
        lda     aiTab,y
        sta     tmp2
        lda     rng+1
        and     #$000F
        asl     a
        tay
        lda     (tmp2),y
        sta     tmp0
        and     #(PAD_DOWN | PAD_LEFT | PAD_RIGHT)
        sta     aiHold,x
        lda     tmp0
        and     #(PAD_Y | PAD_X | PAD_B | PAD_A)
:       ply
        sta     aiPress,x
        brl     @out
@nstr:  ; air: kick on the way down when in range
        lda     fState,x
        cmp     #ST_JUMP
        bne     @nair
        lda     fVY,x
        bmi     :+
        brl     @out
:
        lda     dist
        cmp     #90
        bcc     :+
        brl     @out
:
        lda     #PAD_B
        sta     aiPress,x
        brl     @out
@nair:  lda     aiT,x
        beq     :+
        jsl     aiAlert                 ; (high levels: an attack coming cuts the wait)
        bcs     :+
        dec     aiT,x
        brl     @out
:       stz     aiHold,x
        lda     rng                     ; reaction time: base + random
        and     aiPrm+AP_RMASK
        clc
        adc     aiPrm+AP_REACT
        sta     aiT,x
        lda     fState,x
        cmp     #ST_ATTACK
        bcs     @out                    ; busy
        lda     rng+1
        and     #$00FF
        sta     tmp0                    ; r
        lda     fState,y
        cmp     #ST_ATTACK
        bne     @notAtk
        lda     dist
        cmp     #100
        bcs     @notAtk
        jsr     aiTactic                ; a counter-fighter's answers first
        bcc     :+
        brl     @press
:       ; defend
        lda     tmp0
        cmp     aiPrm+AP_GUARD
        bcs     @d2
        lda     #BACK
        pha
        lda     fLevel,y
        cmp     #2
        bne     :+
        pla
        ora     #PAD_DOWN               ; low: crouch guard
        pha
:       lda     fLevel,y
        bne     :+
        lda     tmp0
        cmp     #60
        bcs     :+
        pla                             ; high: sometimes duck under it
        lda     #PAD_DOWN
        pha
:       pla
        sta     aiHold,x
        lda     aiPrm+AP_HOLD
        sta     aiT,x
        bra     @out
@d2:    cmp     aiPrm+AP_BACK
        bcs     :+
        lda     #BACK                   ; back away and guard
        sta     aiHold,x
        lda     #6
        sta     aiT,x
        bra     @out
:       lda     #PAD_Y
@press: sta     aiPress,x
@out:   lda     aiHold,x
        ora     aiPress,x
        stz     aiPress,x
        rts
@notAtk:
        jsr     aiTactic                ; (the anti-air)
        bcc     :+
        brl     @press
:       lda     fState,y
        cmp     #ST_AIR
        bne     :+
        lda     dist
        cmp     #70
        bcs     @wait
        lda     #PAD_X                  ; juggle!
        bra     @press
:       cmp     #ST_FALL
        bcs     @wait
        lda     dist
        bmi     @close
        cmp     #64
        bcc     @close
        lda     #FWD
        sta     aiHold,x
        lda     tmp0
        cmp     aiPrm+AP_JUMP
        bcs     @out
        lda     dist
        cmp     #150
        bcs     @out
        lda     #PAD_UP                 ; jump in
        bra     @press
@wait:  lda     #10
        sta     aiT,x
        bra     @out
@close: lda     aiPrm+AP_ATK            ; attack chance /256
        sta     tmp1
        phy                             ; a pressing fighter smells blood: +64 under RAGE_HP
        lda     fChar,x
        and     #$00FF
        asl     a
        asl     a
        asl     a
        tay
        lda     aiTacTab+6,y
        ply
        and     #$00FF
        beq     :+
        lda     fHP,y
        cmp     #RAGE_HP
        bcs     :+
        lda     tmp1
        adc     #64
        sta     tmp1
:
        lda     tmp0
        cmp     tmp1
        bcs     @c2
        ; attack: pick one of this fighter's ground moves; then a breather
        lda     aiPrm+AP_BREATH
        clc
        adc     aiT,x
        sta     aiT,x
        lda     fChar,x
        and     #$00FF
        asl     a
        tay
        lda     aiTab,y
        sta     tmp2
        lda     rng
        and     #$000F
        asl     a
        tay
        lda     (tmp2),y
        bit     #PAD_L
        beq     :+
        ldy     dist
        cpy     #42
        bcc     :+
        lda     #PAD_Y                  ; too far to throw: jab instead
:       sta     tmp0
        and     #(PAD_UP | PAD_DOWN | PAD_LEFT | PAD_RIGHT)
        sta     aiHold,x
        lda     tmp0
        and     #BUTTONS
        brl     @press
@c2:    cmp     #190
        bcs     :+
        lda     #BACK
        sta     aiHold,x
        lda     #12
        sta     aiT,x
        brl     @out
:       cmp     #222
        bcs     :+
        lda     #PAD_R                  ; sidestep out
        sta     aiHold,x
        lda     #6
        sta     aiT,x
        lda     #PAD_DOWN
        brl     @press
:       lda     #PAD_R
        sta     aiHold,x
        lda     #14
        sta     aiT,x
        brl     @out

; a counter-fighter's tactics (aiTacTab), X = CPU, Y = opponent -> C set and A = the pad
; bits to press.  Chances (/256) come from the difficulty row (aiPrm):
;   the opponent's attack just starting, in reach: the parry      AP_PARRY
;   the opponent's attack past its active window: the punisher    AP_PUNISH
;   the opponent in the air coming in: the anti-air               AP_AA
aiTactic:
        .a16
        lda     tmp0                    ; (setMovePtr below uses tmp0; the caller's random roll)
        pha
        lda     mp
        pha
        lda     mp+2
        pha
        phy
        lda     fChar,x
        and     #$00FF
        asl     a
        asl     a
        asl     a
        sta     tmp2                    ; aiTacTab offset
        jsr     rngStep
        lda     rng
        and     #$00FF
        sta     tmp1                    ; r
        lda     fState,y
        cmp     #ST_JUMP
        beq     @aa
        cmp     #ST_ATTACK
        beq     :+
        brl     @no
:       ; the opponent's move: starting, or spent?
        phx
        tyx
        jsr     setMovePtr
        ldy     #MR_A1
        lda     [mp],y
        and     #$00FF
        cmp     fFrame,x
        lda     fFrame,x
        plx
        bcc     @pun                    ; past its active window: open
        cmp     #4
        bcs     @no                     ; too late to catch it
        lda     dist
        cmp     #70
        bcs     @no
        lda     aiPrm+AP_PARRY
        cmp     tmp1
        bcc     @no
        ldy     tmp2
        lda     aiTacTab,y              ; the parry
        bra     @go
@pun:   lda     dist
        cmp     #80
        bcs     @no
        lda     aiPrm+AP_PUNISH
        cmp     tmp1
        bcc     @no
        ldy     tmp2
        lda     aiTacTab+4,y            ; the punisher
        bra     @go
@aa:    lda     dist
        cmp     #72
        bcs     @no
        lda     aiPrm+AP_AA
        cmp     tmp1
        bcc     @no
        ldy     tmp2
        lda     aiTacTab+2,y            ; the anti-air
@go:    beq     @no
        ply
        sta     tmp1
        pla
        sta     mp+2
        pla
        sta     mp
        pla
        sta     tmp0
        lda     tmp1
        sec
        rts
@no:    ply
        pla
        sta     mp+2
        pla
        sta     mp
        pla
        sta     tmp0
        clc
        rts

; CPU level 0..15, the row of aiParam: the OPTIONS difficulty (diffLv 0..10, 1 to 6
; stars by halves) through starLv, plus half the tournament ladder position, rounded up
; (+0 .. +6); the attract demo plays at 7
aiLevel:
        .a16
        lda     scene
        beq     :+
        lda     #7
        rts
:       lda     gmode
        beq     :+
        lda     #.loword(-1)            ; (outside the tournament: no ladder)
        bra     :++
:       lda     ladder
        inc     a
        lsr     a
:       phx                             ; + the stars' opening level (starLv)
        pha
        ldx     diffLv
        lda     f:starLv,x
        and     #$00FF
        clc
        adc     1,s
        sta     1,s
        pla
        plx
        cmp     #AI_LEVELS
        bcc     :+
        lda     #AI_LEVELS - 1
:       rts

; the CPU level each difficulty opens the tournament on (diffLv: 1 to 6 stars in half
; stars).  Playtested (issue 29): the scale squeezed between the old 3 stars (now 1 star:
; still a fight) and the old 6 stars (still 6: IMPOSSIBLE stays where it was); 3 stars
; now opens where the old 4.5 did.  The ladder adds a half step a fight on top.
starLv: .byte   4, 5, 5, 6, 7, 7, 8, 8, 9, 9, 10

