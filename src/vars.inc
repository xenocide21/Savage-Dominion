; ---------------------------------------------------------------- direct page
.segment "ZEROPAGE"
tmp0:   .res 2
tmp1:   .res 2
tmp2:   .res 2
tmp3:   .res 2
tmp4:   .res 2
tmp5:   .res 2
tmp6:   .res 2
tmp7:   .res 2
mA:     .res 1          ; signed 8x8 multiply operands
mB:     .res 1
mS:     .res 1
mBw:    .res 2          ; 16-bit operand for smul16x8
muA:    .res 2          ; unsigned 16x16 operands / 32-bit result
muB:    .res 2
mu32:   .res 4
jp:     .res 3          ; long pointer: current fighter's joint frame
bp:     .res 3          ; long pointer: current fighter's ball list
nmiFlag: .res 1
renderReady: .res 1
hudDirty: .res 1
camYaw: .res 2          ; 0..255 (high byte kept 0)
camX:   .res 2          ; camera position, hu relative to arena centre
camZ:   .res 2
camDist: .res 2
panX:   .res 2
loopCount: .res 2
frameCount: .res 2
pad:    .res 4          ; held  [p1, p2]
padP:   .res 4          ; newly pressed
padOld: .res 4
R0:     .res 2          ; per-fighter camera-space origin (right / forward), hu
F0:     .res 2
cD:     .res 1          ; cos/sin of (facing - camYaw)
sD:     .res 1
cDz:    .res 1          ; ... as used on jz (sign set so the n side faces the camera)
sDz:    .res 1
cA:     .res 1          ; cos/sin of camYaw
sA:     .res 1
yOff:   .res 2          ; per-fighter height offset (hu)
jIdx:   .res 2          ; joint output index (fighter*20)
nBall:  .res 2
palBase: .res 2
ballsLeft: .res 1
halfSz: .res 2
fastPad: .res 1
fast:   .res 1          ; joint fast path: 0 general, 1 / $FF side-on
sc:     .res 1
mp:     .res 3          ; long pointer: current move record
inP:    .res 4          ; long pointer: a fighter's input table (BANK3)
finL:   .res 4          ; long pointer: the running finisher's script step (BANK3)
dlgL:   .res 4          ; long pointers: the dialogue page (throne.s) ...
dlgQ:   .res 4          ; ... a word or a name in its tables
oi:     .res 2
tickN:  .res 1
npt:    .res 3          ; NMI-only long pointer
ntmp0:  .res 2          ; NMI-only scratch
ntmp1:  .res 2
ntmp2:  .res 2
palDirty: .res 1
palPend: .res 1          ; palDirty, handed to the NMI with the next rendered frame
dimLvl: .res 1          ; screen dim (0 = full brightness)
sndSeq: .res 1          ; opponent slot (0/2)
sp:     .res 3          ; long pointer: select screen text
ap:     .res 3          ; long pointer: song upload
stgAnP: .res 3          ; long pointer: the arena's palette animations

; ---------------------------------------------------------------- low WRAM
.segment "BSS"
oamBuf: .res 544
hudBuf: .res 256
; per fighter (index 0 / 2)
fX:     .res 4          ; position, hu relative to arena centre
fZ:     .res 4
fY:     .res 4          ; height above floor (hu), for launches/jumps
fFace:  .res 4          ; facing angle (byte, word slots)
fChar:  .res 4
fAnim:  .res 4
fFrame: .res 4          ; frame within animation
fTick:  .res 4
fPtr:   .res 6          ; 24-bit pointer to the current joint frame (3 bytes each)
fPal:   .res 4          ; palette set (0 normal, 1 alt costume)
; projected joints: 40 (2 fighters x 20)
jSX:    .res JBASE * 2
jSY:    .res JBASE * 2
jFW:    .res JBASE * 2
; ball records (max 80): key, sx, sy, size, tile/attr
bKey:   .res 80
bSX:    .res 160
bSY:    .res 160
bSz:    .res 80
bAttr:  .res 160        ; tile (low 9 bits) | palette<<9
bucketN: .res 130
bucketS: .res 130
order:  .res 80
; ---- fighting engine (per fighter, word slots 0 / 2)
fState: .res 4
fTimer: .res 4
fMove:  .res 4
fLevel: .res 4
fHP:    .res 4
fVY:    .res 4
fYF:    .res 4
fXF:    .res 4
fZF:    .res 4
fPush:  .res 4
fPushA: .res 4
fHitDone: .res 4
fShot:  .res 4          ; this attack's shots fired so far (a bit per hit window)
fLastKind: .res 4       ; combo role of the last move that hit (for the combo grammar)
kindMask: .res 2
repN:   .res 2
curHJ:  .res 2          ; the striking joint (joint * 3) of the hit window being checked
sprayT: .res 2          ; directional blood spray: age in ticks (0 = none); frozen with hitStop
sprayJ: .res 2          ; ... the joint it comes from (index into jSX), its slot's display list,
sprayX: .res 2          ;     the wound's screen position at the moment of impact
sprayY: .res 2
sprayD: .res 2          ;     and which way it flies ($80 = left)
finDeathAn: .res 2      ; Fatality: the victim's death anim (0 = the crushed head, v_dead)
finFreeze: .res 2       ; Fatality: ticks everything stands still at the kill (0 = the usual 10)
finSpray: .res 2        ; Fatality: the kill throws a blood spray
finVJ:  .res 2
finHold: .res 2         ; Fatality: the killer keeps his distance (no closing in)          ; Fatality: joint the scripted blows bleed from (0 = the head)          ; uses of the attacking move in this combo (1 = first)
fHitMask: .res 4        ; this attack's hit windows already resolved (a bit per window)
fCrouch: .res 4
fGuard: .res 4
fWins:  .res 4
fVin:   .res 4
fVinP:  .res 4
fVinO:  .res 4
fRecov: .res 4          ; dizzy at FINISH THEM: mashes toward breaking free
fBuf:   .res 4
fBufT:  .res 4
fSideD: .res 4
fDownT: .res 4
fAnimEnd: .res 4
fOldX:  .res 4
fOldZ:  .res 4
fAirHits: .res 4
fGrab:  .res 4          ; held in a grapple: its id + 1 (0 = not held); see grabStart
fGrabX: .res 4          ; ... the thrower's position at the grab (the table is relative to it)
fGrabZ: .res 4
fGrabP: .res 4          ; ... long pointer to this (grapple, victim) table: address, bank
fGrabB: .res 4
fGrabF: .res 4          ; ... the last frame whose impact was played
fWpn:   .res 4
fArmor: .res 4          ; blows this move's armor has taken
fAmbT:  .res 4          ; Hunter's Ambush: ticks to go (0: none)
fAmbC:  .res 4          ; its cooldown
fHid:   .res 4          ; out of sight (ambush)
fHold:  .res 4          ; ticks the facing is held (ambushed)
rearHit: .res 2         ; the blow being resolved landed from behind
roofT:  .res 2          ; the Rooftop's drop: ticks (0 = not happening)
roofV:  .res 2          ; ... the fighter going off the edge
roofPh: .res 2          ; ... its phase
roofT2: .res 2
roofVY: .res 2
roofDir: .res 2
roofHid: .res 2         ; ... slots out of sight (bit 0: fighter 0, bit 1: fighter 2)
bigPool: .res 2
roofDbg: .res 2         ; (test hook: the drop without the ULTRA COMBO)
fOvr:   .res 4          ; System Override: ticks left (arming, then on)
fOvrV:  .res 4          ; ... venting
fOvrC:  .res 4          ; ... recharging
fOvrPv: .res 4          ; ... the palette variant showing
fOtg:   .res 4
fFrac:  .res 4          ; Fracture: ticks out of sight in the tear
bossDbg: .res 2         ; test hook: the tournament opponent is the boss
bossPh: .res 2          ; the boss's phase this round (1..3)
bossIT: .res 2          ; the boss's entrance: its tick (round 1 only)
domTint: .res 2         ; Absolute Dominion's light on the arena: 0 off, 1 / 2 its pulse
domCur: .res 2          ; ... the one the HDMA is running          ; a grounded follow-up has landed on this fallen fighter (one a knockdown)
splS:   .res 2          ; BEYOND THE FOURTH WALL: 0 off, 1 the body in flight / on the glass
splT:   .res 2          ; ... its tick
splTC:  .res 2          ; ... BG3 tile chunks uploaded (NMI, 16 a frame) - SPL_NTC: done
splM:   .res 2          ; ... the overlay on the glass (0 clear)
splR:   .res 2          ; ... its map chunks uploaded (NMI) - 3: done
splHid: .res 2          ; ... the thrown body: slot + 1 while out of sight
splF:   .res 2          ; ... the fade to black: its tick (0 off)
portT:  .res 2          ; the Sovereign's portal: ticks open (0 none)
portC:  .res 2          ; ... closing: its tick (0 not closing)
portWX: .res 2          ; ... where it stands (world x)
portSY: .res 2          ; ... its top on screen
bossWT: .res 2          ; the boss's victory: its tick
bossKT: .res 2          ; the boss's defeat (his incarnation coming apart): its tick
portCap: .res 2
portMid: .res 2
portTmp: .res 4
bossGone: .res 2        ; ... he has stepped through the portal / flickered out this tick
thrS:   .res 2          ; THE THRONE OF ETERNITY's introduction (throne.s): its state
thrT:   .res 2          ; ... the tick in it
thrOn:  .res 2          ; ... running: the HUD hidden, the camera at thrCX
thrCX:  .res 2
thrMid: .res 2          ; ... the fighters' midpoint (where the camera settles)
thrLv:  .res 2          ; ... the surge's light, 0..15 (thrNmi -> CGRAM)
thrLvC: .res 2          ; ... the level last written
thrWave: .res 2         ; ... the far wall's ripple on (HDMA ch4)
thrWaveC: .res 2
thrSeen: .res 2         ; ... seen once: START skips it (kept with the records)
thrPX:  .res 16         ; ... debris (8: x, y on screen; y 240 = none)
thrPY:  .res 16
thrWTab: .res 112 * 3 + 2  ; ... the ripple's HDMA table
dlgI:   .res 2          ; the dialogue: the script's index
dlgR:   .res 2          ; ... the page of the fighter's answer
dlgC:   .res 2          ; ... characters typed
dlgT:   .res 2          ; ... ticks since the page was typed
dlgLen: .res 2          ; ... the page's characters
thrExt: .res 2          ; THE THRONE OF ETERNITY outside (Mode 7): on
thrYaw: .res 2          ; ... the camera's yaw (cameraFollow)
thrD:   .res 2          ; ... the camera's distance from the castle's front (hu)
thrHz:  .res 2          ; ... the horizon's screen line
thrSpl: .res 2          ; ... the facade's foot's screen line
thrFS:  .res 2          ; ... the facade's Mode 7 scale (8.8)
thrVofs: .res 2         ; ... M7VOFS
thrFl:  .res 2          ; ... lightning: frames of flash left
thrPat: .res 2          ; ... a map patch for the NMI ($0n doors n, $1n guards n)
thrHdma: .res 2         ; ... HDMAEN while outside
thrHid: .res 2          ; ... kept out of sight: bit 0 the fighter, bit 1 The Sovereign
ovrDirty: .res 2        ; ... palettes for the NMI (bit 0 fighter 0, bit 1 fighter 2)
ovrBuf: .res 64
fRage:  .res 4          ; a berserker in his rage          ; a summoned weapon was drawn last frame (for its flash)
gTmp:   .res 2
; ---- the arena's palette animations (main.s loadStage / stgAnimTick / stgNmi)
stgN2:  .res 2          ; channels * 2
stgOff: .res 6          ; each channel: its header's offset in the data
stgT:   .res 6          ;   ticks to its next step
stgF:   .res 6          ;   current frame
stgCg:  .res 6          ;   first CGRAM colour
stgNF:  .res 6          ;   frames
stgCnt: .res 6          ;   colours
stgBuf: .res 96         ;   this frame's colours (32 bytes per channel)
stgDirty: .res 2        ; channels whose colours the NMI still has to upload
wpnInit: .res 2         ; weaponFlash has seen this round's first frame
shakeT: .res 2          ; floor shake: ticks left
shakeV: .res 2          ; ... this frame's v-scroll for BG1 / BG2 ($FF = still)
aiT:    .res 4
aiHold: .res 4
aiPress: .res 4
demo:   .res 2
; ---- match / round
phase:  .res 2
phaseT: .res 2
roundNum: .res 2
timeSec: .res 2
secTick: .res 2
rng:    .res 2
hitStop: .res 2
sparkJ: .res 2
sparkT: .res 2
padHead: .res 2         ; controller queue: written by the NMI, read by the main loop
padTail: .res 2
padQ:   .res PADQ_LEN * 4
lineAng: .res 2
dist:   .res 2
hudChg: .res 2
p2Human: .res 2
endKind: .res 2
winner: .res 2
msgBuf: .res 30          ; HUD message: up to 29 characters (a Fatality's name)
scene:  .res 2          ; 0 fight, 1 title (attract), 2 character select
gmode:  .res 2          ; 0 arcade (1P), 1 versus (2P)
ladder: .res 2          ; arcade: opponents beaten
selDone: .res 4
selT:   .res 2
msgBuf2: .res 20
; ---- Super FX frame pipeline
nB0:    .res 2
oamN:   .res 2
dlN:    .res 4
boxOX:  .res 4
boxOY:  .res 4
boxX0:  .res 4
boxX1:  .res 4
boxY0:  .res 4
boxY1:  .res 4
boxBW:  .res 4
boxW:   .res 4
boxH:   .res 4
boxNB:  .res 4          ; blocks in the box (6 .. 10)
boxR0:  .res 4          ; tile rows of the fighter's strip in use: first, end (exclusive)
boxR1:  .res 4
upR0:   .res 4          ; ... as latched for the frame the Super FX is drawing / that waits to go up
upR1:   .res 4
upBytes: .res 2         ; its upload size
scrPend: .res 1
uC0:    .res 2          ; rows both strips use (fxUpload)
uC1:    .res 2
irqBusy: .res 1         ; the letterbox irq is uploading
nmiLate: .res 1
dbgEndV: .res 2
dbgSrc: .res 1
dbgStartV: .res 2
dbgPun: .res 2
vTmp:   .res 2          ; (the voice routines' scratch)         ; ... and vblank began meanwhile         ; a new frame went up: the NMI sets its stage scroll
fFlash: .res 4
backSetBit: .res 2
upState: .res 1
dl0:    .res 14 + 48 * 12
dl1:    .res 14 + 48 * 12
dbgBusy: .res 2
dbgApu: .res 2
dbgApu2: .res 2
dbgPlay: .res 2         ; (tests) song + 1 to play now
dbgSting: .res 2        ; (tests) stinger + 1 to play now
curMinX: .res 2
curMaxX: .res 2
curMinY: .res 2
curMaxY: .res 2
trX:    .res 16
trY:    .res 16
trN:    .res 4
trI:    .res 4
slowmo: .res 2
bSX2:   .res 160
bSY2:   .res 160
bSz2:   .res 80
dbgUp:  .res 2
dbgUpN: .res 2          ; timing probes: NMI count at the last upload,
dbgArrN: .res 2         ; ... when render reached its wait, at the kick, and the kick's scanline
dbgKickN: .res 2
dbgKickV: .res 2
dbgLate: .res 2         ; per kick: render reached its wait N vblanks after the upload (> 0: CPU-bound)
dbgLateN: .res 2        ; count of CPU-bound frames
SCRLEN = 7 + 3 * FLOOR_BANDS
scrTab: .res SCRLEN * 2 ; BG1 scroll HDMA tables (double buffered with the tiles)
bShp:   .res 160
fFlip:  .res 4
shapeDirty: .res 1
; ---- jump / dash / strings
fAir:   .res 4          ; 1 while airborne from a jump
fJumpV: .res 4          ; horizontal jump drift (signed, along facing)
fAirAtk: .res 4         ; air attack used this jump
fTapT:  .res 4          ; double-tap window
fTapD:  .res 4          ; direction of the first tap
fDashV: .res 4          ; dash speed (signed)
fCombo: .res 4          ; hits in the current combo (attacker)
chainFrom: .res 2
winK:   .res 2          ; winAt: the hit window found
winN:   .res 2
winS:   .res 2
hitPrev: .res 2         ; resolveHit: the attack's hit mask before this hit
comboT: .res 2
fUses:  .res 2 * MAXMOVES ; times each move has landed in the current combo (bytes)
fBreak: .res 4          ; combo breakers left this round
comboBuf: .res 32
aiLv:   .res 2
aiPrm:  .res 36        ; this think's row of aiParam (the CPU difficulty)
diffLv: .res 2         ; OPTIONS difficulty 0..10: 1 to 6 stars by halves (saved)
interMode: .res 2      ; tournament intermission: 1 after a win, 2 after a defeat
iT:     .res 2          ; its ticks
iSel:   .res 2          ; 0 continue / retry, 1 forfeit
iCount: .res 2          ; countdown ticks
iY:     .res 2          ; the player's marker, screen y
iWs:    .res 2          ; the pole's window: its lowest cell's ladder slot
isTime: .res 2          ; this fight's stats: time, combos, best combo, damage dealt / taken,
isCombos: .res 2        ;   perfect rounds, rounds won (player, CPU)
isBest: .res 2
isDmg:  .res 2
isTaken: .res 2
isPerf: .res 2
isWins: .res 4
; ---- dizzy / finishers
fHist:  .res 4          ; last 4 input tokens (newest in the low byte of fHist)
fHist2: .res 4
fHistT: .res 4
finPhase: .res 2        ; 0 none, 1 dizzy, 2 finisher running, 3 finished
finSlot: .res 2         ; finishing fighter
finPtr: .res 2
finWait: .res 2
finHitF: .res 2
finHitOK: .res 2
finVHit: .res 2         ; Fatality: victim's reaction anim to scripted blows (0 = normal hits)
finKill: .res 2
finGun:  .res 2         ; Fatality: the scripted blows are gunshots (muzzle flash, bang)
goreJ:  .res 2
poolT:  .res 2
muzT:   .res 2          ; muzzle flash ticks left
muzJ:   .res 2          ; its joint (projected joint index * 2)          ; ticks since the Fatality kill (blood pool under the corpse), 0 = none          ; Fatality: joint (index + 2) wearing a lasting splatter, 0 = none         ; Fatality: the current anim's blow is the killing one
camOrbit: .res 2
dimT:   .res 2
aiSeqI: .res 4
aiSeqT: .res 4
aiFinGo: .res 4
finOrb: .res 2
finP1: .res 2
finP2: .res 2
finP3: .res 2
fBufV: .res 4          ; stick when the buffered button was pressed
; ---- menus / presentation
dispMode: .res 2        ; 0 fight display (Mode 7 + Super FX), 1 menu display
bright: .res 2          ; menu display brightness (0..15)
fadeLv: .res 24
fadeChg: .res 2
cgBuf:  .res 288
cgDirty: .res 2
scrDirty: .res 2
scrAttr: .res 2
cloudTab: .res 16
cl1:    .res 2
cl2:    .res 2
emX:    .res 24
emY:    .res 24
emV:    .res 24
emberOn: .res 2
mT:     .res 2
mSel:   .res 2
musLv:  .res 2
sfxLv:  .res 2
recs:   .res 32
recNew: .res 2
recPg:  .res 2          ; the records screen's page: 0 leaderboard, 1 the fighters
tLoss:  .res 2          ; this tournament: matches lost
tPerf:  .res 2          ; ... perfect rounds
tFatal: .res 2          ; ... Fatalities
tCont:  .res 2          ; ... continues (RETRY after a defeat)
tDone:  .res 2          ; ... its completion recorded (never twice)
tScore: .res 2          ; ... its score (on completion)
chPh:   .res 2          ; the champion's screen: 0 the victory, 1 the results
crOn:   .res 2          ; the end credits: scrolling (the menu NMI takes crVofs / crRow)
crVofs: .res 2          ; BG3 v-scroll
crRowF: .res 2          ; a line ready in crRow for VRAM crRowA
crRowA: .res 2
crRow:  .res 64
crY:    .res 2          ; pixels scrolled
crPh:   .res 2          ; 0 scrolling, 1 the last words, 2 THANK YOU FOR PLAYING
crT:    .res 2
crSrc:  .res 2          ; the next credits line
eI:     .res 2          ; (ending.s: loop and layout scratch)
eJ:     .res 2
eK:     .res 2
eL:     .res 2
chRank: .res 2
rec2:   .res 128        ; the leaderboard and fighters' records (battery RAM block 2)
tTime:  .res 2
tCombos: .res 2
mlChar: .res 2
numBuf: .res 8
nameBuf: .res 16
paused: .res 2
pauseSel: .res 2
pauseSlot: .res 2
bandDirty: .res 2
selDisp: .res 2         ; 1 = the character select display (fight display layout, select art)
selBusy: .res 2         ; selDraw is rewriting the text buffer
selPhase: .res 2        ; 0 choosing fighters, 1 choosing the arena
selCur: .res 4          ; per player: grid cell under the cursor (0..SEL_N-1)
selHide: .res 4         ; per player: the cell is a fighter still to be built (no preview)
selVwf: .res 2          ; panels whose text strips the NMI still has to upload (bit 0 / 1)
selVsrc: .res 4         ; per panel: the strips' offset in sel_vwf
selPC:  .res 8          ; cursor colours for the NMI (P1 ring, light, P2 ring, light)
arena:  .res 2          ; the arena for the next match
sndArg: .res 2          ; audio command argument
curSong: .res 2         ; song in the driver's buffer ($FFFF none)
curLayers: .res 2       ; layer mask last sent
sndTest: .res 2         ; OPTIONS sound test: the track shown
.segment "BSS7E"
scrBuf: .res 32 * 28 * 2
bandBuf: .res 7 * 32 * 2         ; home-screen band: the 6-row logo + PRESS START
thrM7A: .res 224 * 3 + 1        ; THE THRONE OF ETERNITY outside: HDMA, M7A per line
thrM7D: .res 224 * 3 + 1        ; ... M7D
thrM7Y: .res 224 * 3 + 1        ; ... M7Y
.segment "BSS"
