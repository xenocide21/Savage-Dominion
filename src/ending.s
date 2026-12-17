; =============================================================================
; The tournament's conclusion (BANK3, included from inter.s):
;   - the tournament's totals (losses, perfect rounds, Fatalities, continues)
;   - the champion's screen (intermission mode IM_CHAMP): THE SOVEREIGN HAS FALLEN, then
;     the results; the completion is scored and recorded once (recAdd)
;   - the final defeat (intermission IM_LOST against the Sovereign): THE DOMINION REMAINS
;     UNBROKEN, the tournament so far, RETRY / FORFEIT (the intermission's own choice)
;   - the leaderboard and the fighters' records: battery RAM block 2 (versioned, checked),
;     the RECORDS screen (recDraw: two pages)
;   - the end credits: a slow scroll on BG3 (lines streamed into the map ring as they come
;     up), then THANK YOU FOR PLAYING, then the main menu
; All routines A16 / I16, DBR $80.
; =============================================================================

IM_CHAMP = 3
MATT_H   = $2400        ; headings on the menu display (palette 1: palette 3 there is the
                        ;  logo's dark blood)

; ---------------------------------------------------------------- battery RAM block 2
; $70:F040, 128 bytes (rec2 is its copy in RAM):
;   +0   "SD"            magic
;   +2   2               version
;   +4   5 entries x 10  the leaderboard, best first:
;          +0 score (0: empty)   +2 time (ticks)   +4 fighter, difficulty
;          +6 perfect rounds, Fatalities           +8 continues, losses
;   +54  12 fighters x 6 clears, fastest clear (ticks, $FFFF: none), best score
;   +126 checksum: $5D5D + the 63 words before it
R2_ADDR  = $700000 + REC_ADDR + $40
R2_MAGIC = $4453
R2_VER   = 2
R2_ENT   = 4
R2_NENT  = 5
R2_ESZ   = 10
R2_FTR   = 54
R2_SUM   = 126
NEW_E    = crRow            ; (scratch: the new entry, while the credits aren't running)

; ---------------------------------------------------------------- the tournament's totals
; (goSel, menu.s: a new tournament or match)
tReset:
        .a16
        stz     tLoss
        stz     tPerf
        stz     tFatal
        stz     tCont
        stz     tDone
        rtl

; X = the fighter starting a finisher (startFinisher, engine.s): player 1's in the tournament
statFatal:
        .a16
        cpx     #0
        bne     :+
        lda     gmode
        ora     scene
        bne     :+
        inc     tFatal
:       rtl

; ---------------------------------------------------------------- load / save
recLoad:
        .a16
        MA8
        lda     #SCMR_CPU
        sta     GSU_SCMR
        MA16
        ldx     #0
:       lda     f:R2_ADDR,x
        sta     rec2,x
        inx
        inx
        cpx     #128
        bne     :-
        lda     rec2
        cmp     #R2_MAGIC
        bne     @bad
        lda     rec2+2
        cmp     #R2_VER
        bne     @bad
        jsr     recSum
        cmp     rec2 + R2_SUM
        bne     @bad
        ; whole and current: still, nothing out of range is shown
        ldx     #R2_ENT
@san:   lda     rec2+4,x
        and     #$00FF
        cmp     #NPLAY
        bcs     @clr
        lda     rec2+4,x
        xba
        and     #$00FF
        cmp     #11
        bcc     @nx
@clr:   stz     rec2,x
        stz     rec2+2,x
        stz     rec2+4,x
        stz     rec2+6,x
        stz     rec2+8,x
@nx:    txa
        clc
        adc     #R2_ESZ
        tax
        cpx     #R2_ENT + R2_NENT * R2_ESZ
        bne     @san
        rtl
@bad:   ; never written, from an older build or damaged: start clean, keeping any
        ; completions in the first build's table (time, combos, fighter / difficulty)
        jsr     recFresh
        ldx     #0
@mig:   stx     eI
        lda     recs,x
        cmp     #$FFFF
        beq     @mnx
        sta     NEW_E+2
        lda     recs+4,x
        and     #$00FF
        cmp     #NPLAY
        bcs     @mnx
        lda     recs+4,x
        xba
        and     #$00FF
        cmp     #11
        bcs     @mnx
        lda     recs+4,x
        sta     NEW_E+4
        stz     NEW_E+6
        stz     NEW_E+8
        jsr     scoreCalc
        jsr     entryPlace
        jsr     ftrUpdate
@mnx:   lda     eI
        clc
        adc     #6
        tax
        cpx     #30
        bne     @mig
        rtl                             ; (written out with the next completion)

recFresh:
        .a16
        ldx     #0
:       stz     rec2,x
        inx
        inx
        cpx     #128
        bne     :-
        lda     #R2_MAGIC
        sta     rec2
        lda     #R2_VER
        sta     rec2+2
        ldx     #R2_FTR
:       lda     #$FFFF
        sta     rec2+2,x
        txa
        clc
        adc     #6
        tax
        cpx     #R2_FTR + NPLAY * 6
        bne     :-
        rts

; -> A = the checksum of rec2
recSum:
        .a16
        lda     #$5D5D
        ldx     #0
:       clc
        adc     rec2,x
        inx
        inx
        cpx     #R2_SUM
        bne     :-
        rts

; (a completion: the only write) the GSU must be idle
recSave:
        .a16
        MA8
        lda     #SCMR_CPU
        sta     GSU_SCMR
        MA16
        lda     #R2_MAGIC
        sta     rec2
        lda     #R2_VER
        sta     rec2+2
        jsr     recSum
        sta     rec2 + R2_SUM
        ldx     #0
:       lda     rec2,x
        sta     f:R2_ADDR,x
        inx
        inx
        cpx     #128
        bne     :-
        rts

; ---------------------------------------------------------------- scoring
; NEW_E +2 time, +4 fighter / difficulty, +6 perfects / Fatalities, +8 continues / losses
; -> NEW_E +0 = 2000 + 400 a difficulty step + 40 a perfect round + 80 a Fatality
;               - 200 a continue - a second of fighting (/64 ticks); 1 .. 9999
scoreCalc:
        .a16
        lda     #2000
        sta     tmp0
        lda     NEW_E+5                 ; difficulty
        and     #$00FF
        ldy     #400
        jsr     @madd
        lda     NEW_E+6                 ; perfects
        and     #$00FF
        ldy     #40
        jsr     @madd
        lda     NEW_E+7                 ; Fatalities
        and     #$00FF
        ldy     #80
        jsr     @madd
        lda     NEW_E+2                 ; the clock
        lsr     a
        lsr     a
        lsr     a
        lsr     a
        lsr     a
        lsr     a
        sta     tmp1
        lda     NEW_E+8                 ; continues
        and     #$00FF
        cmp     #50
        bcc     :+
        lda     #50
:       tax
        lda     tmp1
:       cpx     #0
        beq     :+
        clc
        adc     #200
        dex
        bra     :-
:       sta     tmp1                    ; the deductions
        lda     tmp0
        sec
        sbc     tmp1
        bcc     @one
        beq     @one
        cmp     #9999
        bcc     :+
        lda     #9999
:       sta     NEW_E
        rts
@one:   lda     #1
        sta     NEW_E
        rts
@madd:  sty     tmp2                    ; tmp0 += A * Y
        tax
:       cpx     #0
        beq     :+
        lda     tmp0
        clc
        adc     tmp2
        sta     tmp0
        dex
        bra     :-
:       rts

; X = an entry's offset in rec2: carry set if NEW_E ranks above it (score, then the
; faster time, then fewer continues; an equal result stays below the older one)
entryBeats:
        .a16
        lda     NEW_E
        cmp     rec2,x
        beq     :+
        rts                             ; (carry: higher)
:       lda     rec2+2,x
        cmp     NEW_E+2
        beq     :+
        rts                             ; (carry: theirs slower)
:       lda     rec2+8,x
        and     #$00FF
        sta     tmp1
        lda     NEW_E+8
        and     #$00FF
        cmp     tmp1
        bcs     :+
        sec
        rts
:       clc
        rts

; NEW_E into the leaderboard where it ranks -> recNew = slot, or $FF (it doesn't qualify:
; nothing is overwritten)
entryPlace:
        .a16
        lda     #$FF
        sta     recNew
        ldx     #R2_ENT
        stz     eJ
@f:     jsr     entryBeats
        bcs     @ins
        txa
        clc
        adc     #R2_ESZ
        tax
        inc     eJ
        lda     eJ
        cmp     #R2_NENT
        bne     @f
        rts
@ins:   lda     eJ
        sta     recNew
        stx     tmp3                    ; down one, from the last
        ldx     #R2_ENT + (R2_NENT - 1) * R2_ESZ
:       cpx     tmp3
        beq     :+
        lda     rec2 - R2_ESZ,x
        sta     rec2,x
        lda     rec2 - R2_ESZ + 2,x
        sta     rec2+2,x
        lda     rec2 - R2_ESZ + 4,x
        sta     rec2+4,x
        lda     rec2 - R2_ESZ + 6,x
        sta     rec2+6,x
        lda     rec2 - R2_ESZ + 8,x
        sta     rec2+8,x
        txa
        sec
        sbc     #R2_ESZ
        tax
        bra     :-
:       lda     NEW_E
        sta     rec2,x
        lda     NEW_E+2
        sta     rec2+2,x
        lda     NEW_E+4
        sta     rec2+4,x
        lda     NEW_E+6
        sta     rec2+6,x
        lda     NEW_E+8
        sta     rec2+8,x
        rts

; NEW_E's fighter: one more clear, the fastest and the best kept
ftrUpdate:
        .a16
        lda     NEW_E+4
        and     #$00FF
        sta     tmp1
        asl     a
        adc     tmp1
        asl     a                       ; * 6
        clc
        adc     #R2_FTR
        tax
        lda     rec2,x
        cmp     #999
        bcs     :+
        inc     a
        sta     rec2,x
:       lda     NEW_E+2
        cmp     rec2+2,x
        bcs     :+
        sta     rec2+2,x
:       lda     NEW_E
        cmp     rec2+4,x
        bcc     :+
        sta     rec2+4,x
:       rts

; the tournament won (interEnter, display switched: the GSU idle): score it, rank it,
; keep it - once
recAdd:
        .a16
        lda     tDone
        beq     :+
        rts
:       inc     tDone
        lda     tTime
        sta     NEW_E+2
        lda     fChar                   ; fighter, difficulty
        and     #$00FF
        sta     tmp0
        lda     diffLv
        xba
        and     #$FF00
        ora     tmp0
        sta     NEW_E+4
        lda     tFatal
        jsr     @cap
        xba
        sta     tmp0
        lda     tPerf
        jsr     @cap
        ora     tmp0
        sta     NEW_E+6
        lda     tLoss
        jsr     @cap
        xba
        sta     tmp0
        lda     tCont
        jsr     @cap
        ora     tmp0
        sta     NEW_E+8
        jsr     scoreCalc
        lda     NEW_E
        sta     tScore
        jsr     entryPlace
        jsr     ftrUpdate
        jmp     recSave
@cap:   cmp     #256
        bcc     :+
        lda     #255
:       rts

; ---------------------------------------------------------------- text helpers
; X = text (this bank) -> Y = its length
tLen:
        .a16
        stx     sp
        MA8
        lda     #^tLen
        sta     sp+2
        MA16
        ldy     #0
:       lda     [sp],y
        and     #$00FF
        beq     :+
        iny
        bra     :-
:       rts

; A = row, X = text, Y = the centre column (scrAttr)
ctrAt:
        .a16
        sta     tmp6
        sty     tmp7
        phx
        jsr     tLen
        tya
        lsr     a
        eor     #$FFFF
        sec
        adc     tmp7                    ; centre - len / 2
        sta     tmp7
        lda     tmp6
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        clc
        adc     tmp7
        plx
        jmp     iStr

; A = row, X = text: across the screen
ctrRow:
        .a16
        ldy     #16
        bra     ctrAt

; diffLv -> numBuf "3.5" (stars: 1 + level / 2)
diffStr:
        .a16
        lda     diffLv
        lsr     a
        clc
        adc     #'1'
        MA8
        sta     numBuf
        lda     #'.'
        sta     numBuf+1
        lda     #'0'
        sta     numBuf+2
        MA16
        lda     diffLv
        and     #1
        beq     :+
        MA8
        lda     #'5'
        sta     numBuf+2
        MA16
:       MA8
        stz     numBuf+3
        MA16
        rts

; A = a byte's value -> numBuf (the number)
byteStr:
        .a16
        and     #$00FF
        jsl     numStrL
        rts

; Y = row, X = label, A = value (numBuf already, if A = $FFFF): label at column eI,
; value right-aligned at column eJ
statAt:
        .a16
        cmp     #$FFFF
        beq     :+
        phx
        phy
        jsl     numStrL
        ply
        plx
:       sty     tmp7
        lda     #ATT_W
        sta     scrAttr
        tya
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        clc
        adc     eI
        jsr     iStr
        lda     #MATT_H
        sta     scrAttr
        lda     tmp7
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        clc
        adc     eJ
        jmp     iNumR

; ---------------------------------------------------------------- the intermission's music
interMusic:
        .a16
        lda     #CTX_END_WIN
        ldy     interMode
        cpy     #IM_CHAMP
        beq     :+
        lda     #CTX_END_LOSE
        jsr     isFinal
        beq     :+
        lda     #CTX_SELECT
:       jsl     audioContextL
        rts

; -> Z set: the intermission after losing to the Sovereign (A, X kept)
isFinal:
        .a16
        sta     tmp6
        lda     interMode
        cmp     #IM_LOST
        bne     :+
        lda     fChar+2
        and     #$00FF
        cmp     #NFIGHTER - 1
:       php
        lda     tmp6
        plp
        rts

; the right panel after losing to the Sovereign: the tournament so far
tourStats:
        .a16
        lda     #19
        sta     eI
        lda     #30
        sta     eJ
        lda     #MATT_H
        sta     scrAttr
        ldx     #.loword(etSoFar)
        lda     #14
        ldy     #24
        jsr     ctrAt
        lda     ladder
        ldx     #.loword(etWins)
        ldy     #15
        jsr     statAt
        lda     tLoss
        ldx     #.loword(etLoss)
        ldy     #16
        jsr     statAt
        lda     tPerf
        ldx     #.loword(etPerf)
        ldy     #17
        jsr     statAt
        lda     tFatal
        ldx     #.loword(etFatal)
        ldy     #18
        jsr     statAt
        lda     tCont
        ldx     #.loword(etCont)
        ldy     #19
        jsr     statAt
        lda     tTime
        jsl     timeStrL
        lda     #$FFFF
        ldx     #.loword(etTime)
        ldy     #20
        jmp     statAt

; ---------------------------------------------------------------- the champion's screen
; (interDraw, scrBuf cleared, selBusy set) chPh 0: the victory; 1: the results
champDraw:
        .a16
        lda     #ATT_R                  ; the champion's name plate
        sta     scrAttr
        ldy     fChar
        lda     #2 * 32 + 4
        jsr     iName
        lda     chPh
        beq     :+
        jmp     @res
:       lda     #MATT_H
        sta     scrAttr
        ldx     #.loword(ecFallen)
        lda     #1
        jsr     ctrRow
        lda     #ATT_W                  ; the right panel (his model hidden): the throne
        sta     scrAttr
        ldx     #.loword(ecThrone1)
        lda     #5
        ldy     #24
        jsr     ctrAt
        ldx     #.loword(ecThrone2)
        lda     #6
        ldy     #24
        jsr     ctrAt
        ldx     #.loword(ecThrone3)
        lda     #7
        ldy     #24
        jsr     ctrAt
        lda     #MATT_H
        sta     scrAttr
        ldx     #.loword(ecNew1)
        lda     #10
        ldy     #24
        jsr     ctrAt
        ldx     #.loword(ecNew2)
        lda     #11
        ldy     #24
        jsr     ctrAt
        ldx     #.loword(ecNew3)
        lda     #12
        ldy     #24
        jsr     ctrAt
        ldx     #.loword(ecChamp1)      ; (under the champion)
        lda     #16
        ldy     #7
        jsr     ctrAt
        ldx     #.loword(ecChamp2)
        lda     #17
        ldy     #7
        jsr     ctrAt
        lda     iT                      ; (the prompt once it has been seen)
        cmp     #CH_MIN
        bcs     :+
        brl     @done
:
        lda     #ATT_W
        sta     scrAttr
        ldx     #.loword(ecHelpR)
        lda     #26 * 32 + 19
        jsr     iStr
        brl     @done
@res:   lda     #MATT_H
        sta     scrAttr
        ldx     #.loword(ecTitle)
        lda     #1
        jsr     ctrRow
        ; the left panel: the tournament
        lda     #1
        sta     eI
        lda     #12
        sta     eJ
        lda     tTime
        jsl     timeStrL
        lda     #$FFFF
        ldx     #.loword(etTime)
        ldy     #15
        jsr     statAt
        lda     ladder
        ldx     #.loword(etWins)
        ldy     #16
        jsr     statAt
        lda     tLoss
        ldx     #.loword(etLoss)
        ldy     #17
        jsr     statAt
        lda     tPerf
        ldx     #.loword(etPerf)
        ldy     #18
        jsr     statAt
        lda     tFatal
        ldx     #.loword(etFatal)
        ldy     #19
        jsr     statAt
        lda     tCont
        ldx     #.loword(etCont)
        ldy     #20
        jsr     statAt
        ; the right panel: difficulty, result, score, rank
        lda     #ATT_W
        sta     scrAttr
        ldx     #.loword(ecDiff)
        lda     #4
        ldy     #24
        jsr     ctrAt
        jsr     diffStr
        lda     #MATT_H
        sta     scrAttr
        lda     #5 * 32 + 22
        jsr     iNumR
        ldx     #.loword(ecStars)
        lda     #5 * 32 + 24
        jsr     iStr
        lda     #ATT_W
        sta     scrAttr
        ldx     #.loword(ecResult)
        lda     #7
        ldy     #24
        jsr     ctrAt
        lda     #MATT_H
        sta     scrAttr
        ldx     #.loword(ecChampion)
        lda     #8
        ldy     #24
        jsr     ctrAt
        lda     #ATT_W
        sta     scrAttr
        ldx     #.loword(ecScore)
        lda     #10
        ldy     #24
        jsr     ctrAt
        lda     tScore
        jsl     numStrL
        lda     #MATT_H
        sta     scrAttr
        lda     #11 * 32 + 26
        jsr     iNumR
        lda     recNew
        cmp     #$FF
        beq     @unr
        ldx     #.loword(ecRank)        ; "LEADERBOARD #n"
        lda     #13 * 32 + 18
        jsr     iStr
        lda     recNew
        clc
        adc     #'1' - 32
        ora     scrAttr
        sta     f:scrBuf + (13 * 32 + 31) * 2
        bra     @hist
@unr:   lda     #ATT_W
        sta     scrAttr
        ldx     #.loword(ecUnranked)
        lda     #13
        ldy     #24
        jsr     ctrAt
@hist:  ; the right panel, below: this fighter's record
        lda     #19
        sta     eI
        lda     #30
        sta     eJ
        lda     #MATT_H
        sta     scrAttr
        ldx     #.loword(ecRecord)
        lda     #15
        ldy     #24
        jsr     ctrAt
        lda     fChar
        and     #$00FF
        sta     tmp0
        asl     a
        adc     tmp0
        asl     a
        clc
        adc     #R2_FTR
        sta     eK
        tax
        lda     rec2,x
        ldx     #.loword(ecClears)
        ldy     #16
        jsr     statAt
        ldx     eK
        lda     rec2+2,x
        jsl     timeStrL
        lda     #$FFFF
        ldx     #.loword(ecFast)
        ldy     #17
        jsr     statAt
        ldx     eK
        lda     rec2+4,x
        ldx     #.loword(ecBest)
        ldy     #18
        jsr     statAt
        lda     #ATT_W
        sta     scrAttr
        ldx     #.loword(ecHelpC)
        lda     #26 * 32 + 19
        jsr     iStr
@done:  stz     selBusy
        lda     #1
        sta     scrDirty
        rts

CH_MIN  = 40            ; ticks before the champion's screen takes a button
CH_AUTO = 480           ; the victory: on to the results by itself

; (interTick) the champion's screen
champTick:
        .a16
        lda     iT
        cmp     #1
        bne     :+
        lda     #SFX_GONG
        jsl     playSfxL
:       lda     iT
        cmp     #CH_MIN
        bne     :+
        jsr     interDraw               ; (now with its prompt)
:       lda     iT
        cmp     #CH_MIN
        bcc     @r
        lda     chPh
        bne     @res
        lda     iT
        cmp     #CH_AUTO
        bcs     @adv
        lda     padP
        and     #(PAD_A | PAD_START)
        beq     @r
@adv:   inc     chPh
        stz     iT
        lda     #SFX_CONFIRM
        jsl     playSfxL
        jsr     interDraw
@r:     rtl
@res:   lda     padP
        and     #(PAD_A | PAD_START)
        beq     @r
        lda     #SFX_CONFIRM
        jsl     playSfxL
        stz     interMode               ; the intermission is over: the credits
        stz     selPhase
        stz     selDone
        stz     selDone+2
        stz     selHide+2
        jmp     crStart

; ---------------------------------------------------------------- the records screen
; recPg 0: the leaderboard; 1: the fighters
recDraw:
        .a16
        jsl     scrClearL
        lda     #1
        jsl     scrLogoL
        lda     recPg
        beq     :+
        jmp     @ftr
:       lda     #MATT_H
        sta     scrAttr
        ldx     #.loword(erTitle)
        lda     #7
        jsr     ctrRow
        lda     rec2 + R2_ENT           ; (the first slot empty: there are none)
        bne     :+
        lda     #ATT_W
        sta     scrAttr
        ldx     #.loword(erNone1)
        lda     #13
        jsr     ctrRow
        lda     #MATT_H
        sta     scrAttr
        ldx     #.loword(erNone2)
        lda     #15
        jsr     ctrRow
        brl     @foot
:       lda     #ATT_W
        sta     scrAttr
        ldx     #.loword(erHead)
        lda     #9 * 32
        jsr     iStr
        stz     eI                      ; slot
@ent:   lda     eI                      ; X = its offset, eK = its row
        asl     a
        sta     tmp0
        asl     a
        asl     a
        clc
        adc     tmp0                    ; * 10
        clc
        adc     #R2_ENT
        sta     eJ
        lda     eI
        asl     a
        clc
        adc     #11
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        sta     eK
        lda     #ATT_W                  ; (the newest in gold)
        ldy     eI
        cpy     recNew
        bne     :+
        lda     #MATT_H
:       sta     scrAttr
        lda     eI                      ; rank
        clc
        adc     #'1' - 32
        ora     scrAttr
        pha
        lda     eK
        asl     a
        tax
        pla
        sta     f:scrBuf,x              ; (column 0)
        ldx     eJ
        lda     rec2,x
        bne     :+
        ldx     #.loword(erEmpty)
        lda     eK
        clc
        adc     #2
        jsr     iStr
        brl     @enx
:       lda     rec2+4,x                ; fighter
        tay
        lda     eK
        clc
        adc     #2
        jsr     iName
        ldx     eJ                      ; difficulty
        lda     rec2+5,x
        and     #$00FF
        pha
        lda     diffLv
        sta     eL
        pla
        sta     diffLv
        jsr     diffStr
        lda     eL
        sta     diffLv
        lda     eK
        clc
        adc     #12
        jsr     iNumR
        ldx     eJ                      ; time
        lda     rec2+2,x
        jsl     timeStrL
        lda     eK
        clc
        adc     #18
        jsr     iNumR
        ldx     eJ                      ; perfect rounds
        lda     rec2+6,x
        jsr     byteStr
        lda     eK
        clc
        adc     #21
        jsr     iNumR
        ldx     eJ                      ; Fatalities
        lda     rec2+7,x
        jsr     byteStr
        lda     eK
        clc
        adc     #24
        jsr     iNumR
        ldx     eJ                      ; continues (9 at most shown)
        lda     rec2+8,x
        and     #$00FF
        cmp     #10
        bcc     :+
        lda     #9
:       jsl     numStrL
        lda     eK
        clc
        adc     #26
        jsr     iNumR
        ldx     eJ                      ; score
        lda     rec2,x
        jsl     numStrL
        lda     eK
        clc
        adc     #31
        jsr     iNumR
@enx:   inc     eI
        lda     eI
        cmp     #R2_NENT
        beq     :+
        brl     @ent
:       lda     recNew
        cmp     #$FF
        beq     @foot
        lda     #MATT_H
        sta     scrAttr
        ldx     #.loword(erNew)
        lda     #22
        jsr     ctrRow
@foot:  lda     #ATT_W
        sta     scrAttr
        ldx     #.loword(erHelp0)
        lda     recPg
        beq     :+
        ldx     #.loword(erHelp1)
:       lda     #25
        jsr     ctrRow
        lda     #1
        sta     scrDirty
        rtl
@ftr:   ; the fighters: clears, the fastest, the best score
        lda     #MATT_H
        sta     scrAttr
        ldx     #.loword(erFTitle)
        lda     #6
        jsr     ctrRow
        lda     #ATT_W
        sta     scrAttr
        ldx     #.loword(erFHead)
        lda     #8 * 32
        jsr     iStr
        stz     eI
@fl:    lda     eI
        asl     a
        adc     eI
        asl     a
        clc
        adc     #R2_FTR
        sta     eJ
        lda     eI
        clc
        adc     #9
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        sta     eK
        lda     #ATT_W
        sta     scrAttr
        ldy     eI
        lda     eK
        clc
        adc     #3
        jsr     iName
        ldx     eJ
        lda     rec2,x
        bne     :+
        ldx     #.loword(erFNone)
        lda     eK
        clc
        adc     #16
        jsr     iStr
        bra     @fnx
:       lda     #MATT_H
        sta     scrAttr
        lda     rec2,x
        jsl     numStrL
        lda     eK
        clc
        adc     #17
        jsr     iNumR
        ldx     eJ
        lda     rec2+2,x
        jsl     timeStrL
        lda     eK
        clc
        adc     #25
        jsr     iNumR
        ldx     eJ
        lda     rec2+4,x
        jsl     numStrL
        lda     eK
        clc
        adc     #30
        jsr     iNumR
@fnx:   inc     eI
        lda     eI
        cmp     #NPLAY
        beq     :+
        brl     @fl
:
        brl     @foot

; ---------------------------------------------------------------- the end credits
CR_SPEED = 2            ; ticks a pixel
CR_FIRST = 28           ; the first line that scrolls in (0..27: the opening screen)

; from the champion's screen: to the menu display, the opening screen, the scroll
crStart:
        .a16
        lda     #SC_CREDITS
        sta     scene
        stz     selDisp
        jsl     enterMenuL
        jsl     menuLookL
        ldx     #G_FIGHT * 2            ; (the lineup in shadow: the words read clearly)
        ldy     #(G_FIGHT + LINE_N - 1) * 2
        lda     #3
        jsl     fadeSetL
        ldx     #G_SCEN * 2
        lda     #7
        sta     fadeLv,x
        ldx     #G_TEXT * 2             ; the words fade in
        ldy     #G_LOGO3 * 2
        lda     #0
        jsl     fadeSetL
        lda     #CTX_CREDITS
        jsl     audioContextL
        jsl     scrClearL
        lda     #9
        jsl     scrLogoL
        lda     #ATT_W
        sta     scrAttr
        ldx     #.loword(ecIndie)
        lda     #15
        jsr     ctrRow
        lda     #1
        sta     scrDirty
        stz     crY
        stz     crRowF
        stz     crPh
        stz     crT
        stz     mT
        lda     #$FFFF                  ; (row 0 at line 1, as the menu has it)
        sta     crVofs
        lda     #.loword(crLines)
        sta     crSrc
        lda     #1
        sta     crOn
        rtl

; (menu scene SC_CREDITS)
crTick:
        .a16
        inc     crT
        lda     crPh
        beq     @scroll
        cmp     #1
        beq     @out
        cmp     #3
        bne     :+
        brl     @leave
:
        ; ---- THANK YOU FOR PLAYING: in, held, then the menu
        lda     crT
        cmp     #17
        bcs     :+
        jsr     crFade
:       lda     crT
        cmp     #40
        bcc     @r
        cmp     #CR_THANKS
        bcs     @menu
        jsr     crPress
        beq     @r
@menu:  lda     #3                      ; (out, then the menu)
        sta     crPh
        stz     crT
        rtl
@scroll:
        lda     crT
        cmp     #17
        bcs     :+
        jsr     crFade
:       lda     mT
        cmp     #60
        bcc     :+
        jsr     crPress                 ; skipped: straight to the last words
        bne     @skip
:       lda     crT
        and     #CR_SPEED - 1
        bne     @r
        lda     crY
        and     #7
        bne     :+
        jsr     crStream                ; a row boundary: the line coming up next
:       inc     crY
        lda     crY
        dec     a
        sta     crVofs
        lda     crY
        cmp     #(CR_LAST + 1) * 8      ; the last line gone: the end
        bcc     @r
@skip:  lda     #1
        sta     crPh
        stz     crT
@r:     rtl
@out:   ; ---- the scroll fades out, then the last words
        lda     crT
        cmp     #17
        bcs     :+
        lda     #16
        sec
        sbc     crT
        jsr     crLevel
        rtl
:       lda     #$FFFF                  ; (back to the top: the words are dark)
        sta     crVofs
        stz     crRowF
        jsl     scrClearL
        lda     #6
        jsl     scrLogoL
        lda     #MATT_H
        sta     scrAttr
        ldx     #.loword(ecThanks)
        lda     #13
        jsr     ctrRow
        lda     #ATT_W
        sta     scrAttr
        ldx     #.loword(ecSD)
        lda     #16
        jsr     ctrRow
        lda     #MATT_H
        sta     scrAttr
        ldx     #.loword(ecAwaits)
        lda     #20
        jsr     ctrRow
        lda     #1
        sta     scrDirty
        lda     #2
        sta     crPh
        stz     crT
        rtl
@leave: ; ---- out, then the main menu
        lda     crT
        cmp     #17
        bcs     :+
        lda     #16
        sec
        sbc     crT
        jsr     crLevel
        rtl
:       stz     crOn                    ; (the scroll at rest: as the menu has it)
        jsl     toMenuL
        rtl

CR_THANKS = 480         ; THANK YOU FOR PLAYING: held this long, unless a button

; the words' level: up over the first 16 ticks of a part
crFade:
        .a16
        lda     crT
crLevel:
        ldx     #G_TEXT * 2
        ldy     #G_LOGO3 * 2
        jsl     fadeSetL
        rts

; -> Z clear: A, B or START just pressed (either pad)
crPress:
        .a16
        lda     padP
        ora     padP+2
        and     #(PAD_A | PAD_B | PAD_START)
        rts

; the line that comes up at the bottom next (crY / 8 + 28) into crRow, for the map row
; it will scroll into
crStream:
        .a16
        ldx     #0
        lda     #$2000
:       sta     crRow,x
        inx
        inx
        cpx     #64
        bne     :-
        lda     crY
        lsr     a
        lsr     a
        lsr     a
        clc
        adc     #CR_FIRST
        sta     eI                      ; the line number
        and     #31
        asl     a
        asl     a
        asl     a
        asl     a
        asl     a
        clc
        adc     #$5800
        sta     crRowA
        MA8
        lda     #^crLines
        sta     sp+2
        MA16
@ln:    lda     crSrc                   ; any credits on this line?
        sta     sp
        lda     [sp]
        cmp     eI
        bne     @done                   ; (later, or the $FFFF end)
        ldy     #2
        lda     [sp],y
        and     #$00FF
        xba
        ora     #$2000
        sta     tmp1                    ; its attribute
        ldy     #3                      ; its length
:       lda     [sp],y
        and     #$00FF
        beq     :+
        iny
        bra     :-
:       sty     tmp2                    ; (end offset)
        tya
        sec
        sbc     #3
        lsr     a
        eor     #$FFFF
        sec
        adc     #16
        asl     a
        tax                             ; the first column
        ldy     #3
:       lda     [sp],y
        and     #$00FF
        beq     :+
        sec
        sbc     #32
        ora     tmp1
        sta     crRow,x
        inx
        inx
        iny
        bra     :-
:       iny
        tya
        clc
        adc     crSrc
        sta     crSrc
        bra     @ln
@done:  lda     #1
        sta     crRowF
        rts

; ---------------------------------------------------------------- the words
etSoFar:   .byte "TOURNAMENT", 0
etWins:    .byte "WINS", 0
etLoss:    .byte "LOSSES", 0
etPerf:    .byte "PERFECT", 0
etFatal:   .byte "FATALITY", 0
etCont:    .byte "CONTINUES", 0
etTime:    .byte "TIME", 0
itUnbroken: .byte "THE DOMINION REMAINS UNBROKEN", 0

ecFallen:  .byte "THE SOVEREIGN HAS FALLEN", 0
ecThrone1: .byte "THE THRONE OF", 0
ecThrone2: .byte "ETERNITY", 0
ecThrone3: .byte "STANDS EMPTY", 0
ecNew1:    .byte "A NEW", 0
ecNew2:    .byte "CHAMPION", 0
ecNew3:    .byte "RISES", 0
ecChamp1:  .byte "CHAMPION OF", 0
ecChamp2:  .byte "THE DOMINION", 0
ecHelpR:   .byte "A: RESULTS", 0
ecHelpC:   .byte "A: CREDITS", 0
ecTitle:   .byte "TOURNAMENT CHAMPION", 0
ecDiff:    .byte "DIFFICULTY", 0
ecStars:   .byte "STARS", 0
ecResult:  .byte "RESULT", 0
ecChampion: .byte "VICTORY", 0
ecScore:   .byte "SCORE", 0
ecRank:    .byte "LEADERBOARD #", 0
ecUnranked: .byte "NOT IN THE TOP 5", 0
ecRecord:  .byte "HISTORY", 0
ecClears:  .byte "CLEARS", 0
ecFast:    .byte "FASTEST", 0
ecBest:    .byte "BEST", 0
ecIndie:   .byte "AN INDEPENDENT GAME PROJECT", 0
ecThanks:  .byte "THANK YOU FOR PLAYING", 0
ecSD:      .byte "SAVAGE DOMINION", 0
ecAwaits:  .byte "THE DOMINION AWAITS...", 0

erTitle:   .byte "TOURNAMENT RECORDS", 0
erHead:    .byte "# FIGHTER DIF  TIME PF FT C  PTS", 0
erEmpty:   .byte "-------", 0
erNone1:   .byte "NO CHAMPIONS YET", 0
erNone2:   .byte "THE THRONE AWAITS", 0
erNew:     .byte "NEW RECORD!", 0
erHelp0:   .byte "L/R: FIGHTERS   B: BACK", 0
erHelp1:   .byte "L/R: CHAMPIONS   B: BACK", 0
erFTitle:  .byte "FIGHTER RECORDS", 0
erFHead:   .byte "   FIGHTER  CLEARS FASTEST BEST", 0
erFNone:   .byte "-", 0

; the credits: line (28 on), attribute high byte, text - in order, $FFFF the end
.macro CRL line, hi, text
        .word   line
        .byte   hi, text, 0
.endmacro
CR_G = $04              ; the menu display's bright red (palette 1)
crLines:
        CRL     32, CR_G, "CREATED BY"
        CRL     34, 0, "XENOCIDE21"
        CRL     39, CR_G, "DEVELOPMENT COLLABORATORS"
        CRL     41, 0, "OPENAI - CHATGPT (GPT-6)"
        CRL     42, 0, "PROMPTS AND DESIGN DOCUMENTS"
        CRL     44, 0, "ANTHROPIC - CLAUDE HAIKU 5.5"
        CRL     46, 0, "ANTHROPIC - CLAUDE OPUS 5.5"
        CRL     47, 0, "CODE  ART  SOUND"
        CRL     52, CR_G, "THE FIGHTERS"
        CRL     54, 0, "JACK MERCER"
        CRL     55, 0, "VERA VOLKOVA"
        CRL     56, 0, "LUNA REYES"
        CRL     57, 0, "NALIN SORAYA"
        CRL     58, 0, "MIN-JAE PARK"
        CRL     59, 0, "DIEGO SANTOS"
        CRL     60, 0, "BJORN HALVORSEN"
        CRL     61, 0, "AKARI KENJI"
        CRL     62, 0, "KATO"
        CRL     63, 0, "VARK"
        CRL     64, 0, "AEGIS-09"
        CRL     65, 0, "MALACHI"
        CRL     67, CR_G, "AND"
        CRL     68, CR_G, "THE SOVEREIGN"
        CRL     73, CR_G, "THE ARENAS"
        CRL     75, 0, "THE PIT"
        CRL     76, 0, "THE CALDERA"
        CRL     77, 0, "THE CATHEDRAL"
        CRL     78, 0, "THE LABORATORY"
        CRL     79, 0, "THE FOUNDRY"
        CRL     80, 0, "THE ROOFTOP"
        CRL     81, 0, "THE GRAVEYARD"
        CRL     82, 0, "THE THRONE OF ETERNITY"
        CRL     87, CR_G, "BUILT FOR"
        CRL     89, 0, "THE SUPER NINTENDO"
        CRL     90, 0, "AND THE SUPER FX CHIP"
        CRL     95, CR_G, "MADE WITH"
        CRL     97, 0, "CA65  PYTHON  SNES9X"
        CRL     102, CR_G, "PLAYTESTING"
        CRL     104, 0, "XENOCIDE21 AND FRIENDS"
        CRL     109, CR_G, "SPECIAL THANKS"
        CRL     111, 0, "THE OPEN-SOURCE DEVELOPMENT"
        CRL     112, 0, "COMMUNITY AND EVERYONE WHOSE"
        CRL     113, 0, "TOOLS  KNOWLEDGE AND"
        CRL     114, 0, "CONTRIBUTIONS HELPED MAKE"
        CRL     115, 0, "SAVAGE DOMINION POSSIBLE"
        CRL     120, CR_G, "SOFTWARE LICENSE"
        CRL     122, 0, "MIT LICENSE"
        CRL     123, 0, "COPYRIGHT (C) 2026 XENOCIDE21"
        .word   $FFFF
CR_LAST = 123           ; (scrolled until it is gone off the top)
