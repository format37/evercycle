setcpm(72/4)

// drums
$: s("bd ~ [~ bd] ~, ~ sd ~ sd, hh*8").bank("AkaiMPC60").swingBy(1/3, 4).lpf(4000).gain(0.6)

// keys
$: note("<[f3,a3,c4,e4] [e3,g3,b3,d4] [d3,f3,a3,c4] [g3,b3,d4,f4]>").struct("x ~ [~ x] ~").s("piano").lpf(1500).gain(0.4).room(0.4)

// bass
$: note("<f2 e2 d2 g1>").struct("x ~ x [~ x]").s("sine").decay(0.5).sustain(0.3).gain(0.65)

// melody
$: n("<[~ 4 ~ 2] [~ ~ 3 ~] [~ 4 2 0] [~ ~ ~ 1]>").scale("C4:major").s("triangle").decay(0.4).sustain(0).gain(0.3).delay(0.3).delaytime(0.416).vib(4).vibmod(0.15)

// vinyl
$: s("crackle*4").density(0.03).gain(0.2)
