setcpm(172/4)

// kick and snare
$: s("bd ~ ~ ~ ~ ~ bd ~ ~ ~ bd ~ ~ ~ ~ ~, ~ ~ ~ ~ sd ~ ~ ~ ~ ~ ~ ~ sd ~ ~ ~").bank("RolandTR909").gain(0.9)

// shuffled hats
$: s("hh hh ~ hh hh ~ hh hh ~ hh hh ~ hh hh hh ~").bank("RolandTR909").gain(0.35)

// sub
$: note("d1 ~ ~ ~ ~ ~ d1 ~ ~ ~ f1 ~ ~ ~ c1 ~").s("sine").decay(0.4).sustain(0.3).gain(0.8)

// stab
$: note("~ ~ ~ [d4,f4,a4] ~ ~ ~ ~ ~ ~ [c4,e4,g4] ~ ~ ~ ~ ~").s("square").lpf(1500).decay(0.15).sustain(0).gain(0.25).delay(0.4).delaytime(0.26).delayfeedback(0.5)
