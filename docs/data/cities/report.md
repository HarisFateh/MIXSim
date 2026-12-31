# MIXSim on four Berlin district networks

352 runs. TTS in veh h, PA in veh, CT in min after the end of the 1 h demand period. A run that does not clear within the 3 h clearance window is marked with x in the figures and listed at the end of this report. Its TTS is a lower bound.

Runs that did not clear: 5 of 352. Largest conservation residual: 3.81e-06 veh.

## Networks

| city            |   zones |   street_nodes |   signalized |   links |   street_links |   cells |   movements |   od_pairs_total |   od_pairs_kept |   trips_total |   stretched_links |   dead_end_uturns |   min_cell_m |   dt_s |
|:----------------|--------:|---------------:|-------------:|--------:|---------------:|--------:|------------:|-----------------:|----------------:|--------------:|------------------:|------------------:|-------------:|-------:|
| Friedrichshain  |      23 |            201 |           37 |     546 |            339 |    1634 |        1110 |              506 |             233 |       11205.1 |                46 |                 8 |         28.3 |      2 |
| Prenzlauer Berg |      38 |            314 |           29 |     787 |            451 |    2258 |        1453 |             1406 |             528 |       16659.9 |                61 |                 9 |         28.3 |      2 |
| Mitte           |      36 |            361 |           58 |     907 |            583 |    2447 |        1786 |             1260 |             546 |       11481.9 |                53 |                11 |         28.3 |      2 |
| Tiergarten      |      26 |            333 |           35 |     792 |            560 |    2276 |        1489 |              644 |             205 |       10754.9 |               161 |                 7 |         28.3 |      2 |

## E1 CAV penetration and signal control

TTS [veh h]

|                             |    0.0 |   0.25 |    0.5 |   0.75 |    1.0 |
|:----------------------------|-------:|-------:|-------:|-------:|-------:|
| ('Friedrichshain', 'DPFT')  | 1762.6 | 1694   | 1656.4 | 1548.8 | 1424.7 |
| ('Friedrichshain', 'FT')    | 1943.4 | 1824.9 | 1822.2 | 1739.8 | 1644.3 |
| ('Friedrichshain', 'MP')    | 1815.3 | 1831.2 | 1697.5 | 1640.6 | 1543.9 |
| ('Prenzlauer Berg', 'DPFT') | 3673.1 | 3088.9 | 2811.9 | 2280.8 | 1978.7 |
| ('Prenzlauer Berg', 'FT')   | 3383.9 | 3135.4 | 2649.1 | 2373.4 | 2114   |
| ('Prenzlauer Berg', 'MP')   | 2789.1 | 2656.9 | 2328   | 1951.6 | 1664.2 |
| ('Mitte', 'DPFT')           | 1592.2 | 1503.7 | 1409   | 1353.9 | 1261.9 |
| ('Mitte', 'FT')             | 2139.5 | 2057.9 | 1961.2 | 1876.9 | 1776   |
| ('Mitte', 'MP')             | 1708.8 | 1612.6 | 1515.7 | 1455.8 | 1393.2 |
| ('Tiergarten', 'DPFT')      | 2210   | 1999.6 | 1800.8 | 1762.9 | 1538.3 |
| ('Tiergarten', 'FT')        | 2411.7 | 2212.4 | 2108   | 1904.1 | 1815   |
| ('Tiergarten', 'MP')        | 2024.6 | 1801.1 | 1839.1 | 1639.8 | 1671.9 |

TTS change against 0 % CAV [%]

|                             |   0% |   25% |   50% |   75% |   100% |
|:----------------------------|-----:|------:|------:|------:|-------:|
| ('Friedrichshain', 'DPFT')  |    0 |  -3.9 |  -6   | -12.1 |  -19.2 |
| ('Friedrichshain', 'FT')    |    0 |  -6.1 |  -6.2 | -10.5 |  -15.4 |
| ('Friedrichshain', 'MP')    |    0 |   0.9 |  -6.5 |  -9.6 |  -14.9 |
| ('Prenzlauer Berg', 'DPFT') |    0 | -15.9 | -23.4 | -37.9 |  -46.1 |
| ('Prenzlauer Berg', 'FT')   |    0 |  -7.3 | -21.7 | -29.9 |  -37.5 |
| ('Prenzlauer Berg', 'MP')   |    0 |  -4.7 | -16.5 | -30   |  -40.3 |
| ('Mitte', 'DPFT')           |    0 |  -5.6 | -11.5 | -15   |  -20.7 |
| ('Mitte', 'FT')             |    0 |  -3.8 |  -8.3 | -12.3 |  -17   |
| ('Mitte', 'MP')             |    0 |  -5.6 | -11.3 | -14.8 |  -18.5 |
| ('Tiergarten', 'DPFT')      |    0 |  -9.5 | -18.5 | -20.2 |  -30.4 |
| ('Tiergarten', 'FT')        |    0 |  -8.3 | -12.6 | -21   |  -24.7 |
| ('Tiergarten', 'MP')        |    0 | -11   |  -9.2 | -19   |  -17.4 |

FT and DPFT against MP at the same share [%]

|                             |   0% |   25% |   50% |   75% |   100% |
|:----------------------------|-----:|------:|------:|------:|-------:|
| ('Friedrichshain', 'DPFT')  | -2.9 |  -7.5 |  -2.4 |  -5.6 |   -7.7 |
| ('Friedrichshain', 'FT')    |  7.1 |  -0.3 |   7.3 |   6.1 |    6.5 |
| ('Prenzlauer Berg', 'DPFT') | 31.7 |  16.3 |  20.8 |  16.9 |   18.9 |
| ('Prenzlauer Berg', 'FT')   | 21.3 |  18   |  13.8 |  21.6 |   27   |
| ('Mitte', 'DPFT')           | -6.8 |  -6.8 |  -7   |  -7   |   -9.4 |
| ('Mitte', 'FT')             | 25.2 |  27.6 |  29.4 |  28.9 |   27.5 |
| ('Tiergarten', 'DPFT')      |  9.2 |  11   |  -2.1 |   7.5 |   -8   |
| ('Tiergarten', 'FT')        | 19.1 |  22.8 |  14.6 |  16.1 |    8.6 |

## E2 CAV time gap (MP)

TTS [veh h]. The HDV time gap is 1.3 s, so tau_CAV = 1.3 s means CAVs that only differ by label, and 1.8-2.6 s are conservative CAVs.

|                          |    25% |    50% |    75% |    100% |
|:-------------------------|-------:|-------:|-------:|--------:|
| ('Friedrichshain', 0.6)  | 1619   | 1571.4 | 1510   |  1412.6 |
| ('Friedrichshain', 0.9)  | 1831.2 | 1697.5 | 1640.6 |  1543.9 |
| ('Friedrichshain', 1.3)  | 1917.6 | 1917.6 | 1917.6 |  1917.6 |
| ('Friedrichshain', 1.8)  | 1927.3 | 2296.9 | 2607.3 |  2956.9 |
| ('Friedrichshain', 2.6)  | 2435.7 | 3296.7 | 4235.7 |  6150   |
| ('Prenzlauer Berg', 0.6) | 2217.1 | 1884   | 1508.2 |  1407.1 |
| ('Prenzlauer Berg', 0.9) | 2656.9 | 2328   | 1951.6 |  1664.2 |
| ('Prenzlauer Berg', 1.3) | 2717.2 | 2717.2 | 2717.2 |  2717.2 |
| ('Prenzlauer Berg', 1.8) | 3477   | 4201.2 | 4967.9 |  5963.8 |
| ('Prenzlauer Berg', 2.6) | 4598.9 | 6478   | 9351.2 | 11944.2 |
| ('Mitte', 0.6)           | 1561.2 | 1422.5 | 1353.9 |  1297.2 |
| ('Mitte', 0.9)           | 1612.6 | 1515.7 | 1455.8 |  1393.2 |
| ('Mitte', 1.3)           | 1696.4 | 1696.4 | 1696.4 |  1696.4 |
| ('Mitte', 1.8)           | 1790.7 | 1955.6 | 2058.2 |  2192   |
| ('Mitte', 2.6)           | 1976.1 | 2412.4 | 3001.1 |  3695.4 |
| ('Tiergarten', 0.6)      | 1757.9 | 1698.7 | 1591.3 |  1602.9 |
| ('Tiergarten', 0.9)      | 1801.1 | 1839.1 | 1639.8 |  1671.9 |
| ('Tiergarten', 1.3)      | 1994.6 | 1994.6 | 1994.6 |  1994.6 |
| ('Tiergarten', 1.8)      | 2328.9 | 2496.3 | 2815.3 |  2919.7 |
| ('Tiergarten', 2.6)      | 2560.2 | 3324.1 | 4102.1 |  4859.9 |

## E3 demand level

|                                |   x0.6 |   x0.8 |   x1.0 |   x1.2 |    x1.4 |
|:-------------------------------|-------:|-------:|-------:|-------:|--------:|
| ('Friedrichshain', 'FT', 0.0)  |  716.8 | 1195.7 | 1943.4 | 3418.2 |  6653.4 |
| ('Friedrichshain', 'FT', 0.5)  |  680.1 | 1155.3 | 1822.2 | 3054.4 |  5418   |
| ('Friedrichshain', 'FT', 1.0)  |  675.4 | 1095.1 | 1644.3 | 2544.1 |  4804.5 |
| ('Friedrichshain', 'MP', 0.0)  |  651.2 | 1070.7 | 1815.3 | 4746.2 | 10646.9 |
| ('Friedrichshain', 'MP', 0.5)  |  643.5 | 1043.9 | 1697.5 | 3291.1 |  8874.9 |
| ('Friedrichshain', 'MP', 1.0)  |  626.6 | 1011.7 | 1543.9 | 2651.6 |  7117   |
| ('Prenzlauer Berg', 'FT', 0.0) |  696.6 | 1282.5 | 3383.9 | 8270.3 | 31048   |
| ('Prenzlauer Berg', 'FT', 0.5) |  690.3 | 1171.6 | 2649.1 | 7576.5 | 35795.5 |
| ('Prenzlauer Berg', 'FT', 1.0) |  671.7 | 1068.3 | 2114   | 5162.7 | 16578.6 |
| ('Prenzlauer Berg', 'MP', 0.0) |  693.8 | 1129.6 | 2789.1 | 8402   | 39962.5 |
| ('Prenzlauer Berg', 'MP', 0.5) |  674.5 | 1055.9 | 2328   | 8348.6 | 38599.8 |
| ('Prenzlauer Berg', 'MP', 1.0) |  671.1 | 1016.1 | 1664.2 | 8774.1 | 34680.8 |
| ('Mitte', 'FT', 0.0)           |  717.7 | 1326.3 | 2139.5 | 3371   |  5193.5 |
| ('Mitte', 'FT', 0.5)           |  671.8 | 1195   | 1961.2 | 2912.4 |  4480.3 |
| ('Mitte', 'FT', 1.0)           |  657.4 | 1080.9 | 1776   | 2654.1 |  3801.5 |
| ('Mitte', 'MP', 0.0)           |  639   | 1049.4 | 1708.8 | 2658.9 |  4724   |
| ('Mitte', 'MP', 0.5)           |  638.3 |  981.4 | 1515.7 | 2337.8 |  3784   |
| ('Mitte', 'MP', 1.0)           |  626.9 |  948.4 | 1393.2 | 2024.1 |  3131   |
| ('Tiergarten', 'FT', 0.0)      |  710.7 | 1298.8 | 2411.7 | 4690.3 |  8399   |
| ('Tiergarten', 'FT', 0.5)      |  690   | 1168.1 | 2108   | 3717.2 |  7225.6 |
| ('Tiergarten', 'FT', 1.0)      |  641   | 1079.3 | 1815   | 3159.7 |  5458.6 |
| ('Tiergarten', 'MP', 0.0)      |  688.5 | 1160.4 | 2024.6 | 3688.2 |  6422.6 |
| ('Tiergarten', 'MP', 0.5)      |  657.9 | 1153.8 | 1839.1 | 3312.9 |  5225.1 |
| ('Tiergarten', 'MP', 1.0)      |  640   | 1067.1 | 1671.9 | 2595.6 |  4319.9 |

## E4 spatially heterogeneous composition (50 % CAV overall)

Half of the trips (by volume) are all CAV and the other half all HDV.

|                           |   uniform |   CAVs from the west |   CAVs from the centre |   CAVs on long trips |
|:--------------------------|----------:|---------------------:|-----------------------:|---------------------:|
| ('Friedrichshain', 'FT')  |    1822.2 |               1851.3 |                 1800.5 |               1764.2 |
| ('Friedrichshain', 'MP')  |    1697.5 |               1694.5 |                 1675.3 |               1601.5 |
| ('Prenzlauer Berg', 'FT') |    2649.1 |               2411.9 |                 2560.9 |               2477.4 |
| ('Prenzlauer Berg', 'MP') |    2328   |               2240.1 |                 2287.8 |               2019.1 |
| ('Mitte', 'FT')           |    1961.2 |               1971.6 |                 1976.2 |               1920.2 |
| ('Mitte', 'MP')           |    1515.7 |               1522.3 |                 1590.2 |               1473.1 |
| ('Tiergarten', 'FT')      |    2108   |               2098.8 |                 2082.7 |               1998.5 |
| ('Tiergarten', 'MP')      |    1839.1 |               1771.1 |                 1886.7 |               1737   |

change against uniform [%]

|                           |   uniform |   CAVs from the west |   CAVs from the centre |   CAVs on long trips |
|:--------------------------|----------:|---------------------:|-----------------------:|---------------------:|
| ('Friedrichshain', 'FT')  |         0 |                  1.6 |                   -1.2 |                 -3.2 |
| ('Friedrichshain', 'MP')  |         0 |                 -0.2 |                   -1.3 |                 -5.7 |
| ('Prenzlauer Berg', 'FT') |         0 |                 -9   |                   -3.3 |                 -6.5 |
| ('Prenzlauer Berg', 'MP') |         0 |                 -3.8 |                   -1.7 |                -13.3 |
| ('Mitte', 'FT')           |         0 |                  0.5 |                    0.8 |                 -2.1 |
| ('Mitte', 'MP')           |         0 |                  0.4 |                    4.9 |                 -2.8 |
| ('Tiergarten', 'FT')      |         0 |                 -0.4 |                   -1.2 |                 -5.2 |
| ('Tiergarten', 'MP')      |         0 |                 -3.7 |                    2.6 |                 -5.6 |

## E5 lost time (5 s per phase change) and cycle length

|                                    |      0% |    50% |   100% |
|:-----------------------------------|--------:|-------:|-------:|
| ('Friedrichshain', 'DPFT', 60.0)   |  2515.1 | 2117.3 | 1846.2 |
| ('Friedrichshain', 'DPFT', 90.0)   |  2990.2 | 2452.2 | 1985.3 |
| ('Friedrichshain', 'DPFT', 120.0)  |  3567.1 | 2844.4 | 2353.5 |
| ('Friedrichshain', 'FT', 60.0)     |  2429.8 | 2181.4 | 1876.3 |
| ('Friedrichshain', 'FT', 90.0)     |  2396.3 | 2226.4 | 2034.6 |
| ('Friedrichshain', 'FT', 120.0)    |  3207.4 | 2976.3 | 2645.7 |
| ('Friedrichshain', 'MP', 60.0)     |  2415.7 | 2110.1 | 1897.1 |
| ('Friedrichshain', 'MP', 90.0)     |  2964.7 | 2481.1 | 2305.1 |
| ('Friedrichshain', 'MP', 120.0)    |  4063.7 | 3214.9 | 2626   |
| ('Prenzlauer Berg', 'DPFT', 60.0)  |  5057.4 | 4086.7 | 2903.1 |
| ('Prenzlauer Berg', 'DPFT', 90.0)  |  4962.2 | 5791.8 | 3565.4 |
| ('Prenzlauer Berg', 'DPFT', 120.0) |  8004   | 7000.3 | 5479.6 |
| ('Prenzlauer Berg', 'FT', 60.0)    |  4146   | 3411.4 | 2693.2 |
| ('Prenzlauer Berg', 'FT', 90.0)    |  4783.9 | 3818.3 | 2878.1 |
| ('Prenzlauer Berg', 'FT', 120.0)   |  5537.8 | 5378.8 | 4895.9 |
| ('Prenzlauer Berg', 'MP', 60.0)    |  3743.3 | 3044.4 | 2159.5 |
| ('Prenzlauer Berg', 'MP', 90.0)    |  5941.1 | 4692.5 | 3277.5 |
| ('Prenzlauer Berg', 'MP', 120.0)   | 12596.9 | 7989.8 | 4671.2 |
| ('Mitte', 'DPFT', 60.0)            |  2070.7 | 1832.3 | 1629   |
| ('Mitte', 'DPFT', 90.0)            |  2075.6 | 1850.2 | 1665.6 |
| ('Mitte', 'DPFT', 120.0)           |  2172   | 1972.2 | 1805.9 |
| ('Mitte', 'FT', 60.0)              |  2516.8 | 2253   | 2081.7 |
| ('Mitte', 'FT', 90.0)              |  2661.4 | 2348.9 | 2127.5 |
| ('Mitte', 'FT', 120.0)             |  2847.4 | 2591.9 | 2389.5 |
| ('Mitte', 'MP', 60.0)              |  2052.7 | 1837.1 | 1629.1 |
| ('Mitte', 'MP', 90.0)              |  2330.3 | 2129.8 | 1925.7 |
| ('Mitte', 'MP', 120.0)             |  2671.5 | 2427.7 | 2262.9 |
| ('Tiergarten', 'DPFT', 60.0)       |  2689.1 | 2141.8 | 1961.1 |
| ('Tiergarten', 'DPFT', 90.0)       |  2496.8 | 2105.4 | 1778.9 |
| ('Tiergarten', 'DPFT', 120.0)      |  2721.3 | 2417.8 | 2118.6 |
| ('Tiergarten', 'FT', 60.0)         |  2852.7 | 2495.9 | 2070.6 |
| ('Tiergarten', 'FT', 90.0)         |  3010.9 | 2696.6 | 2301.6 |
| ('Tiergarten', 'FT', 120.0)        |  3446.1 | 2934.8 | 2592.1 |
| ('Tiergarten', 'MP', 60.0)         |  2589.7 | 2095.2 | 1786.3 |
| ('Tiergarten', 'MP', 90.0)         |  2817.2 | 2560.7 | 2228.5 |
| ('Tiergarten', 'MP', 120.0)        |  3383.8 | 3037.6 | 2620.9 |

## Runtime per run [s]

| city           |   count |   mean |   max |
|:---------------|--------:|-------:|------:|
| friedrichshain |      88 |    108 |   221 |
| prenzlauerberg |      88 |    350 |   957 |
| mitte          |      88 |    361 |   760 |
| tiergarten     |      88 |    157 |   244 |

## Runs that did not clear

- E3_prenzlauerberg_ft_s000_tau0.9_d1.4_L0_C60 (TTS >= 31048.0 veh h)
- E3_prenzlauerberg_ft_s050_tau0.9_d1.4_L0_C60 (TTS >= 35795.5 veh h)
- E3_prenzlauerberg_mp_s000_tau0.9_d1.4_L0_C60 (TTS >= 39962.5 veh h)
- E3_prenzlauerberg_mp_s050_tau0.9_d1.4_L0_C60 (TTS >= 38599.8 veh h)
- E3_prenzlauerberg_mp_s100_tau0.9_d1.4_L0_C60 (TTS >= 34680.8 veh h)
