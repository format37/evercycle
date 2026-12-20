setcpm(145/4)

// distorted kick
$: s("bd*4").bank("RolandTR909").distort(2).lpf(2500).gain(0.45)

// metal
$: s("~ metal ~ ~ ~ metal ~ metal").gain(0.35).hpf(1500).room(0.3)

// noise hats
$: s("white*8").decay(0.03).sustain(0).hpf(7000).gain("0.3 0.15")

// rumble bass
$: note("c1 ~ c1 c1 ~ c1 db1 ~").s("sawtooth").lpf(220).distort(1.5).decay(0.2).sustain(0.2).gain(0.3)

// alarm
$: note("<[c5 ~ db5 ~] ~>").s("square").lpf(2500).decay(0.08).sustain(0).gain(0.2).delay(0.4).delaytime(0.155).delayfeedback(0.6)
