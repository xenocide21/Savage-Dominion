; =============================================================================
; sound: the SPC700 driver (boot upload) and the audio manager.
;
; The game never picks songs itself: it reports a context (audioContext) and the
; manager looks the track up in data built from tools/music.py: fixed songs per
; context, the CPU opponent's theme in the tournament, the arena's theme in 1v1
; and practice.  Songs live in ROM and are uploaded into the driver's song buffer
; when the track changes.  Stingers (character intros, victories) stay resident
; and play over the song, which steps back while they do.  In a fight the song's
; layers come in as it builds (audioLayerTick).
; Every command waits until the driver has taken the previous one (APUIO0 echo).
; All A16 / I16 unless noted; X and Y are preserved.
; =============================================================================
.include "sound.inc"
.import songLo, songBk, songLen, charTheme, charIntro, charWin, arenaTheme, ctxSong

CMD_PLAY   = $80
CMD_STOP   = $81
CMD_LAYERS = $82
CMD_UPLOAD = $83
CMD_STING  = $84
CMD_STSTOP = $85

spcUpload:
        .a8
:       ldx     APUIO0
        cpx     #$BBAA                  ; IPL ready
        bne     :-
        ldx     #SPC_LOAD
        stx     APUIO2
        lda     #1
        sta     APUIO1
        lda     #$CC
        sta     APUIO0
:       cmp     APUIO0
        bne     :-
        ldx     #0                      ; X counts every byte; the image spans two ROM banks
@lp:    cpx     #$8000
        bcs     :+
        lda     f:spcDataA,x
        bra     :++
:       lda     f:spcDataB - $8000,x    ; (the second bank: X runs on from $8000)
:       sta     APUIO1
        txa
        sta     APUIO0
:       cmp     APUIO0
        bne     :-
        inx
        cpx     #SPC_SIZE
        bne     @lp
        ldy     #SPC_ENTRY
        sty     APUIO2
        stz     APUIO1
        txa
        inc     a
        bne     :+
        inc     a
:       sta     APUIO0
:       cmp     APUIO0
        bne     :-
        rts

; (A8, after clearRam) wait for the driver to finish setting up (clearing the echo buffer
; takes a while: until then it hears nothing), then count on from its counter
audioInit:
        .a8
:       lda     APUIO2
        cmp     #$5A
        bne     :-
        lda     APUIO0
        sta     sndSeq
        lda     #$FF
        sta     curSong
        sta     curSong+1
        sta     curLayers
        stz     curLayers+1
        rts

; (A8) wait until the driver has taken the last command (or give up after a while)
sndWait:
        .a8
        phx
        ldx     #$4000
:       lda     APUIO0
        cmp     sndSeq
        beq     :+
        dex
        bne     :-
:       plx
        rts

; A = command, sndArg = its argument
sndCmd:
        .a16
        php
        sep     #$20
        .a8
        pha
        jsr     sndWait
        pla
        sta     APUIO1
        lda     sndArg
        sta     APUIO2
        inc     sndSeq
        lda     sndSeq
        sta     APUIO0
        plp
        rts

; A16 = sound effect id
playSfx:
        .a16
        jmp     sndCmd

; ---------------------------------------------------------------- the manager
; A = context (CTX_*): the right track for it
audioContext:
        .a16
        phx
        phy
        cmp     #CTX_MATCH
        bne     @fixed
        ldx     arena                   ; 1v1 and practice: the arena's theme
        lda     f:arenaTheme,x
        ldy     gmode
        bne     :+
        lda     fChar+2                 ; tournament: the CPU opponent's theme
        and     #$00FF
        tax
        lda     f:charTheme,x
:       and     #$00FF
        jsr     musicPlay
        lda     #0                      ; a fight starts on its base layers
        jsr     audioLayers
        bra     @r
@fixed: tax
        lda     f:ctxSong,x
        and     #$00FF
        cmp     #$00FF
        beq     @r
        jsr     musicPlay
        lda     #$00FF                  ; everything on
        jsr     audioLayers
@r:     ply
        plx
        rts

; A = song: upload it (unless it is already playing) and start it
musicPlay:
        .a16
        cmp     curSong
        bne     :+
        rts
:       phx
        phy
        sta     curSong
        stz     sndArg
        lda     #CMD_STOP               ; (cut: the buffer is about to be rewritten)
        jsr     sndCmd
        ldx     curSong
        txa
        asl     a
        tax
        lda     f:songLo,x
        sta     ap
        lda     f:songLen,x
        sta     tmp7
        ldx     curSong
        MA8
        lda     f:songBk,x
        sta     ap+2
        MA16
        jsr     sndUpload
        jsr     writeVol                ; (port 3 carried data: put the levels back)
        lda     #CMD_PLAY
        jsr     sndCmd
        lda     #$FFFF
        sta     curLayers               ; (the driver keeps its mask: resend the next one)
        ply
        plx
        rts

; ap = source (long), tmp7 = length: into the song buffer, 3 bytes per handshake
sndUpload:
        .a16
        lda     #CMD_UPLOAD
        jsr     sndCmd
        MA8
        jsr     sndWait                 ; (taken: now the ports are ours)
        lda     #<SONGBUF
        sta     APUIO1
        lda     #>SONGBUF
        sta     APUIO2
        lda     tmp7
        sta     APUIO3
        jsr     @xfer
        lda     tmp7+1
        sta     APUIO1
        jsr     @xfer
        ldy     #0
@lp:    jsr     sndWait
        lda     [ap],y
        sta     APUIO1
        iny
        lda     [ap],y
        sta     APUIO2
        iny
        lda     [ap],y
        sta     APUIO3
        iny
        inc     sndSeq
        lda     sndSeq
        sta     APUIO0
        cpy     tmp7
        bcc     @lp
        jsr     sndWait
        MA16
        rts
@xfer:  .a8                             ; (the ports are set: count it, wait for the echo)
        jsr     sndWait
        inc     sndSeq
        lda     sndSeq
        sta     APUIO0
        jmp     sndWait

; A = fade speed (ticks of 1/200 s per step of 16; 0 = cut)
musicStop:
        .a16
        sta     sndArg
        lda     #$FFFF
        sta     curSong
        lda     #CMD_STOP
        jmp     sndCmd

; A = layer mask (bit n: layer n+1 audible)
audioLayers:
        .a16
        cmp     curLayers
        bne     :+
        rts
:       sta     curLayers
        sta     sndArg
        lda     #CMD_LAYERS
        jmp     sndCmd

; A = stinger (STING_*)
audioSting:
        .a16
        sta     sndArg
        lda     #CMD_STING
        jmp     sndCmd

; X = slot: that fighter's intro / victory stinger
audioIntro:
        .a16
        phx
        lda     fChar,x
        and     #$00FF
        tax
        lda     f:charIntro,x
        bra     audioCharSting
audioWin:
        .a16
        phx
        lda     #3                      ; the song bows out while the winner's phrase plays
        jsr     musicStop
        lda     fChar,x
        and     #$00FF
        tax
        lda     f:charWin,x
audioCharSting:
        and     #$00FF
        jsr     audioSting
        plx
        rts

; every fight tick: bring the layers in as the fight builds
;  round intro: base layers (more from round 2; everything on match point)
;  fighting:    + layer 1; + layer 2 after 15 s, below 2/3 health or from round 2;
;               + layer 3 on match point, in the last 10 s, or below 1/4 health
; practice: everything.
audioLayerTick:
        .a16
        lda     gmode
        cmp     #GM_PRACT
        bne     :+
        lda     #$00FF
        jmp     audioLayers
:       lda     phase
        cmp     #PH_FIGHT
        beq     @fight
        bcc     :+
        rts                             ; round over / match over: leave it
:       lda     #7
        jsr     @final
        bcs     @set
        lda     #0
        ldy     roundNum
        cpy     #2
        bcc     @set
        lda     #1
        bra     @set
@fight: lda     #1
        sta     tmp0
        lda     fHP                     ; tmp1 = the lower health
        cmp     fHP+2
        bcc     :+
        lda     fHP+2
:       sta     tmp1
        lda     timeSec
        cmp     #46
        bcc     @l2
        lda     roundNum
        cmp     #2
        bcs     @l2
        lda     tmp1
        cmp     #HPMAX * 2 / 3
        bcs     @l3
@l2:    lda     #3
        sta     tmp0
@l3:    jsr     @final
        bcs     @all
        lda     timeSec
        cmp     #11
        bcc     @all
        lda     tmp1
        cmp     #HPMAX / 4
        bcs     @done
@all:   lda     #7
        sta     tmp0
@done:  lda     tmp0
@set:   jmp     audioLayers
@final: pha                             ; carry set: someone is one round from winning
        lda     fWins
        ora     fWins+2
        cmp     #1
        pla
        rts

.segment "BANK14"
spcDataA: .incbin "spcA.bin"
.segment "BANK5"
spcDataB: .incbin "spcB.bin"
.segment "CODE"
