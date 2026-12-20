setcpm(125/4)

// kick
$: s("bd ~ ~ bd ~ ~ bd ~ ~ ~ bd ~ ~ bd ~ ~").bank("RolandTR808").gain(0.9)

// snare
$: s("~ ~ ~ ~ sd ~ ~ ~ ~ ~ ~ ~ sd ~ ~ ~").bank("RolandTR808").gain(0.7)

// hats
$: s("hh*16").bank("RolandTR808").gain("0.4 0.2 0.3 0.2")

// robot bass
$: note("d2 d2 ~ d3 ~ d2 f2 ~ d2 ~ d3 ~ c2 ~ c3 ~").s("square").lpf(900).decay(0.1).sustain(0.1).gain(0.5)

// arpeggio
$: note("d4 f4 a4 d5 a4 f4 d4 a3").s("triangle").decay(0.1).sustain(0).gain(0.35).delay(0.25).delaytime(0.1875)
