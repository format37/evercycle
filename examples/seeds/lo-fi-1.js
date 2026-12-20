setcpm(80/4)

// kick
$: s("bd ~ ~ bd ~ ~ bd ~").bank("RolandTR808").lpf(900).gain(0.8)

// snare
$: s("~ sd ~ sd").bank("LinnDrum").lpf(3500).gain(0.55)

// hats
$: s("hh*8").gain("0.35 0.15 0.28 0.15").swingBy(1/3, 4).lpf(6000)

// keys
$: note("<[d3,f3,a3,c4] [g2,b2,d3,f3] [c3,e3,g3,b3] [a2,c3,e3,g3]>").struct("x ~ ~ x ~ ~ x ~").s("gm_epiano1").decay(0.8).sustain(0.2).lpf(1800).gain(0.45).room(0.3)

// bass
$: note("<d2 g1 c2 a1>").struct("x ~ ~ x ~ x ~ ~").s("triangle").lpf(500).decay(0.4).sustain(0.2).gain(0.6)

// vinyl
$: s("crackle*4").density(0.02).gain(0.25)
