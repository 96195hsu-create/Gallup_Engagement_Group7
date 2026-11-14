# Ranking rule sensitivity, 2026-11-13

Evaluation v5.1, 3.3. Report only, no threshold. Rows per team-year and variant: `ranking_sensitivity_2026-11-13.csv`.

- Team-years (shown, at least 3 eligible items): 111
- Baseline R0+P0 reproduces the stored picks: yes, 100%
- P0 reproduces the stored percentiles: yes, 100%

R0 average, R1 min, R2 dense ranks; P0 at or below, P1 strictly below, P2 midpoint percentiles. The four outcome columns add up to the team-years (a changed strength is counted there once); the last two count each change on its own.

| variant | unchanged | strength changed | opportunity set changed | order swap only | strength changed (any) | opportunity set changed (any) |
| --- | --- | --- | --- | --- | --- | --- |
| R0+P0 | 111 | 0 | 0 | 0 | 0 | 0 |
| R0+P1 | 107 | 2 | 2 | 0 | 2 | 2 |
| R0+P2 | 110 | 1 | 0 | 0 | 1 | 0 |
| R1+P0 | 93 | 7 | 7 | 4 | 7 | 9 |
| R1+P1 | 91 | 8 | 8 | 4 | 8 | 10 |
| R1+P2 | 91 | 8 | 7 | 5 | 8 | 9 |
| R2+P0 | 81 | 9 | 14 | 7 | 9 | 15 |
| R2+P1 | 83 | 10 | 13 | 5 | 10 | 14 |
| R2+P2 | 84 | 9 | 12 | 6 | 9 | 13 |

## Support Center - Evening and Customer Success, 2026

| team | variant | strength | opportunities | outcome |
| --- | --- | --- | --- | --- |
| Support Center - Evening | R0+P0 | Q12 | Q07 Q02 | unchanged |
| Support Center - Evening | R0+P1 | Q12 | Q07 Q02 | unchanged |
| Support Center - Evening | R0+P2 | Q12 | Q07 Q02 | unchanged |
| Support Center - Evening | R1+P0 | Q12 | Q07 Q02 | unchanged |
| Support Center - Evening | R1+P1 | Q12 | Q07 Q02 | unchanged |
| Support Center - Evening | R1+P2 | Q12 | Q07 Q02 | unchanged |
| Support Center - Evening | R2+P0 | Q12 | Q07 Q02 | unchanged |
| Support Center - Evening | R2+P1 | Q12 | Q07 Q02 | unchanged |
| Support Center - Evening | R2+P2 | Q12 | Q07 Q02 | unchanged |
| Customer Success | R0+P0 | Q02 | Q12 Q04 | unchanged |
| Customer Success | R0+P1 | Q02 | Q12 Q04 | unchanged |
| Customer Success | R0+P2 | Q02 | Q12 Q04 | unchanged |
| Customer Success | R1+P0 | Q02 | Q12 Q04 | unchanged |
| Customer Success | R1+P1 | Q02 | Q12 Q04 | unchanged |
| Customer Success | R1+P2 | Q02 | Q12 Q04 | unchanged |
| Customer Success | R2+P0 | Q02 | Q12 Q04 | unchanged |
| Customer Success | R2+P1 | Q02 | Q12 Q04 | unchanged |
| Customer Success | R2+P2 | Q02 | Q12 Q04 | unchanged |

## Course case (SPEC 13.1)

| rank method | strength | opportunities |
| --- | --- | --- |
| R0 average | Q03 | Q02 Q06 |
| R1 min | Q03 | Q02 Q06 |
| R2 dense | Q03 | Q02 Q06 |
