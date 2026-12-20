setcpm(115/4)

// drum machine
$: s("bd ~ ~ ~ sd ~ ~ ~ bd ~ bd ~ sd ~ ~ ~").bank("RolandTR707").gain(0.8)

// hats
$: s("hh*8").bank("RolandTR707").gain("0.3 0.2")

// bass sequence
$: note("e2 e3 e2 e3 g2 g3 a2 a3").s("square").lpf(800).decay(0.12).sustain(0).gain(0.5)

// melody
$: note("<[e4 ~ g4 a4 ~ b4 ~ ~] [d5 ~ b4 a4 ~ g4 ~ ~]>").s("triangle").decay(0.25).sustain(0.2).gain(0.4).delay(0.2).delaytime(0.26)
