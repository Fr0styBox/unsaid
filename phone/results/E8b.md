# E8b: E8 with the baseline fault fixed, at 3 traffic volumes (28 December 2026)
**Verdict: scale helps the system, and only scale.** At 2,000 a day it finds nothing. At 10,000 a person reading flagged traces is still as fast or faster up to 1%. At 50,000 the system wins on the pooled median. It never finds the handover kind. Script: `e8b_volume.py`. Fixed: normal, calibration and stream days come from 1 pool. The baseline is the 14 days before the update, frozen. The score uses the day-to-day spread.

**False alarms (unchanged days, mean, range by kind):** 2,000: 1.0% (0.4 to 1.3). 10,000: 3.5% (2.3 to 5.3). 50,000: 3.6% (2.5 to 5.1). Target 3.3%.
**Median days, all 8 kinds pooled: system / A (50 flagged) / B (50 random)**

| Share | 2,000 | 10,000 | 50,000 |
|---|---|---|---|
| 0.1% | >60 / 31 / 53 | >60 / 31 / 53 | 11 / 32 / 54 |
| 0.2% | >60 / 16 / 27 | 46.5 / 16 / 28 | 3 / 16 / 27 |
| 0.5% | >60 / 7 / 11 | 10 / 6 / 11 | 1 / 6 / 11 |
| 1% | >60 / 4 / 6 | 3 / 3 / 6 | 1 / 4 / 6 |
| 2% | >60 / 2 / 3 | 1 / 2 / 3 | 1 / 2 / 3 |

**Found within 3 / 7 / 14 days, in %. System is minus its control. The persons' control finds 0.**

| Share | System 2,000 | System 10,000 | System 50,000 | A (any volume) | B (any volume) |
|---|---|---|---|---|---|
| 0.1% | 0/0/1 | 2/3/7 | 20/38/55 | 0/3/14 | 0/0/4 |
| 0.2% | 0/0/1 | 5/10/20 | 49/70/79 | 2/14/45 | 0/4/17 |
| 0.5% | 0/0/0 | 23/41/59 | 78/84/84 | 16/59/85 | 4/26/67 |
| 1% | 1/1/2 | 50/71/82 | 85/86/85 | 49/85/90 | 18/67/97 |
| 2% | 4/8/15 | 81/86/87 | 87/86/85 | 81/90/94 | 58/97/100 |

**Control, nothing added (system credited within 3 / 7 / 14 / 60 days):** 2,000: 0/0/0/1%. 10,000: 0/1/1/6%. 50,000: 1/2/3/8%. Median always over 60.
**Worst kind:** handover to a human. System: median over 60 in every cell, and within 14 days it matches its control except 6% against 2 to 4% at 2%. Person A needs 51 to 60 days at 0.5% and 12 to 14 at 2%. Person B needs 3 to 12 days at 0.5% and up.
**Who wins where (median days)**
- 2,000: a person, at every share.
- 10,000: A at 0.2% and 0.5%. Tie at 1%. System at 2%. At 0.1% A. Within 3 days the system beats A at 0.2% and 0.5%.
- 50,000: system at every share. Exceptions: handover, and "enable roaming" at 0.1% (42 days against 28).
**Likely cause at 2,000 (not tested):** 1 alarm level for all names and shapes. Items never seen in the 14 days set it (2 sightings), so common items need a huge jump.

**Limits**
- 1 pool for both sides makes unchanged days cleaner than real life. Real traffic drifts.
- Volume comes from drawing the same recorded runs again. It shows counting power, not new information.
- Persons see every failure in front of them and never raise a false alarm.

**Page file:** `page/scale.json` rewritten. The system beats its control at 10,000 and 50,000, not at 2,000 (shown as not found).
