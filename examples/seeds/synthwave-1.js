setcpm(100/4)

// kick
$: s("bd*4").bank("LinnDrum").gain(0.85)

// snare
$: s("~ sd ~ sd").bank("LinnDrum").gain(0.7).room(0.5).roomsize(3)

// hats
$: s("hh*8").bank("LinnDrum").gain("0.3 0.18")

// bass
$: note("<a1 f1 c2 g1>").struct("x*8").s("sawtooth").lpf(500).lpq(4).decay(0.15).sustain(0.2).gain(0.55)

// pad
$: note("<[a3,c4,e4] [f3,a3,c4] [c4,e4,g4] [g3,b3,d4]>").s("supersaw").attack(0.3).release(1).lpf(2200).gain(0.25).room(0.4)

// arpeggio
$: note("<[a4 c5 e5 c5]*2 [f4 a4 c5 a4]*2 [c5 e5 g5 e5]*2 [g4 b4 d5 b4]*2>").s("square").decay(0.12).sustain(0).lpf(3000).gain(0.22).delay(0.35).delaytime(0.3)
