setcpm(88/4)

// kick
$: s("bd ~ ~ bd ~ ~ bd ~").bank("OberheimDMX").gain(0.85)

// snare
$: s("~ sd").bank("OberheimDMX").gain(0.7).room(0.6).roomsize(4)

// hats
$: s("hh*16").bank("OberheimDMX").gain("0.28 0.12 0.2 0.12")

// bass
$: note("<d2 bb1 f1 c2>").struct("x x x x x x x [x x]").s("sawtooth").lpf(600).decay(0.2).sustain(0.3).gain(0.55)

// brass pad
$: note("<[d3,f3,a3] [bb2,d3,f3] [f3,a3,c4] [c3,e3,g3]>").s("sawtooth").attack(0.05).decay(0.4).sustain(0.6).release(0.8).lpf(1600).lpenv(2).lpattack(0.1).gain(0.28).room(0.3)

// lead
$: n("<[4 ~ 2 ~] [~ 0 ~ 2] [4 ~ 5 4] [2 ~ ~ ~]>").scale("D4:minor").s("triangle").vib(5).vibmod(0.2).decay(0.5).sustain(0.4).gain(0.3).delay(0.4).delaytime(0.34).delayfeedback(0.4)
