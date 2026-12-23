setcpm(131/4)

// kick — steady club pulse
$: s("bd*4").bank("RolandTR909")
  .gain(0.94).orbit(1)
  .duckorbit(2).duckattack(0.16).duckdepth(0.82)

// hats — long open upbeats with a faint trailing tick
$: stack(
  s("[~ oh]*4").gain(0.39).clip(0.86),
  s("[~ ~ ~ hh] [hh ~ ~ ~] [~ ~ ~ hh] [~ ~ ~ <hh ~>]").gain(0.16).clip(0.42)
  ).bank("RolandTR909").hpf(4900)
  .lpf(sine.range(9400,13200).slow(16)).orbit(1)

// bass — broad pulse shoulders and accented rolling upbeats
$: note("<[~ c2 c2 g2 ~ c2 c2 c2 ~ c2 c2 g2 ~ c2 c2 bb1] [~ c2 c2 c2 ~ g1 c2 eb2 ~ c2 c2 g2 ~ c2 c2 g1] [~ ab1 ab1 eb2 ~ ab1 ab1 ab1 ~ ab1 ab1 eb2 ~ ab1 ab1 g1] [~ ab1 ab1 ab1 ~ eb2 ab1 c2 ~ ab1 ab1 eb2 ~ ab1 bb1 c2] [~ eb2 eb2 bb2 ~ eb2 eb2 eb2 ~ eb2 eb2 bb2 ~ eb2 eb2 d2] [~ eb2 eb2 eb2 ~ bb1 eb2 g2 ~ eb2 eb2 bb2 ~ eb2 d2 c2] [~ bb1 bb1 f2 ~ bb1 bb1 bb1 ~ bb1 bb1 f2 ~ bb1 bb1 ab1] [~ bb1 bb1 bb1 ~ f2 bb1 d2 ~ bb1 bb1 f2 ~ bb1 d2 g1]>")
  .s("pulse").pw(0.36).pwrate(0.28).pwsweep(0.09)
  .adsr("0.004:0.175:0:0.032").legato(0.94)
  .lpf(sine.range(550,1050).slow(8)).lpq(1.15)
  .lpenv(1.45).lpdecay(0.105).lpsustain(0)
  .velocity("0.7 0.76 1 0.73").gain(0.62).orbit(2)

// pluck — syncopated high windows over the rolling bass
$: note("<[~ g4 bb4 ~ d5 ~ g4 eb5 ~ bb4 ~ g4 d5 ~ ~ eb5] [~ g4 ~ bb4 ~ d5 eb5 ~ g5 ~ d5 ~ ~ ~ ~ ~] [~ eb4 g4 ~ bb4 ~ c5 eb5 ~ g4 ~ bb4 c5 ~ ~ g5] [~ eb5 ~ c5 ~ bb4 g4 ~ eb5 ~ c5 ~ ~ ~ ~ ~] [~ bb4 d5 ~ f5 ~ bb4 g5 ~ d5 ~ bb4 f5 ~ ~ g5] [~ bb4 ~ d5 ~ f5 g5 ~ bb5 ~ f5 ~ ~ ~ ~ ~] [~ f4 bb4 ~ c5 ~ d5 f5 ~ bb4 ~ d5 c5 ~ ~ f5] [~ d5 ~ c5 ~ bb4 f4 ~ d5 ~ c5 ~ ~ ~ ~ ~]>")
  .s("supersaw").unison(4).detune(0.11).spread(0.65)
  .adsr("0.004:0.19:0:0.115").hpf(410)
  .lpf(sine.range(2900,5800).slow(16)).lpq(1.45)
  .lpenv(1.3).lpdecay(0.11).lpsustain(0)
  .delay(0.24).delaysync(3/16).delayfeedback(0.46)
  .room(0.43).roomsize(8).gain(0.43).orbit(5)

// pad — warm low inversions with a slowly opening top
$: note("<[c3,g3,bb3,eb4] [ab2,eb3,g3,c4] [eb3,g3,bb3,d4] [bb2,f3,bb3,d4]>").slow(2)
  .s("supersaw").unison(6).detune(0.21).spread(0.98)
  .adsr("0.65:0.8:0.68:1.45")
  .hpf(195).lpf(sine.range(780,2050).slow(16)).lpq(1.35)
  .phaser(0.13).phaserdepth(0.42)
  .room(0.59).roomsize(7).gain(0.22).orbit(3)

// lead — connected vowel answers in the empty last five sixteenths
$: note("<~ [~@11 eb5@2 d5 c5@2] ~ [~@11 c5@2 eb5@3] ~ [~@11 g5@2 f5 eb5@2] ~ [~@11 d5@2 c5@3]>")
  .s("pulse").pw(0.32).pwrate(0.48).pwsweep(0.13)
  .legato(1.12).adsr("0.027:0.22:0.72:0.19")
  .penv(-0.65).pattack(0.008).pdecay(0.085).vib(5.3).vibmod(0.12)
  .vowel("<o [o a] o [a e] o [e a] o [a o]>")
  .hpf(380).lpf(sine.range(2400,5100).slow(8)).lpq(2.8)
  .pan(sine.range(0.26,0.74).slow(3))
  .delay(0.46).delaysync(3/16).delayfeedback(0.59)
  .room(0.31).roomsize(5).gain(0.49).orbit(4)
