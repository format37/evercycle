setcpm(108/4)

// drum machine
$: s("bd ~ sd ~ bd bd sd ~").bank("RolandTR707").gain(0.8)

// clicks
$: s("~ rim ~ rim ~ rim rim ~").bank("RolandTR707").gain(0.3)

// bass
$: note("c2 ~ c2 g2 ~ c2 bb1 ~").s("sawtooth").lpf(500).decay(0.2).sustain(0.1).gain(0.55)

// chords
$: note("<[c4,e4,g4] [f4,a4,c5] [g4,b4,d5] [f4,a4,c5]>").s("square").lpf(1200).attack(0.02).release(0.3).gain(0.2)

// lead
$: note("g4 ~ e4 ~ c4 ~ e4 g4").s("sine").decay(0.2).sustain(0.3).gain(0.35).delay(0.25).delaytime(0.28)
