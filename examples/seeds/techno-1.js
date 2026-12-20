setcpm(130/4)

// kick
$: s("bd*4").bank("RolandTR909").gain(0.9)

// hats
$: s("~ hh ~ hh ~ hh ~ hh").bank("RolandTR909").gain(0.45)

// bass
$: note("c2 c2 [~ c2] c2 eb2 c2 [~ c2] bb1").s("sawtooth").lpf(600).lpq(6).decay(0.12).sustain(0).gain(0.6)

// stab
$: note("[c4,eb4,g4] ~ ~ ~ ~ [bb3,d4,f4] ~ ~").s("supersaw").lpf(1800).decay(0.2).sustain(0).gain(0.3).room(0.3)
