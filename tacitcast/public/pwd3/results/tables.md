# PWD3 development estimates

All 199 labelled tasks were previously seen. Each task carries the same weight. Lower scaled CRPS is better. The unlabelled human tasks have no scores. See the [experiment](../../../docs/loop-core.md) and [protocol](../protocol.md).

## Privileged diagnosis

Each row uses the cross-fitted listener as its baseline. The denominator here is the gap to the supplied reader. The matched-time rows preserve the original source pointer after review.

| Intervention | Score | Gain | Gap closed |
| --- | ---: | ---: | ---: |
| Cross-fitted PWD2 | 0.307123 | +0.000000 | 0.00% |
| Add every supporting document | 0.307606 | -0.000484 | -0.65% |
| Filter original pile | 0.310683 | -0.003560 | -4.80% |
| Filter original pile and supply matched times | 0.302996 | +0.004127 | 5.57% |
| Add and filter | 0.311575 | -0.004452 | -6.00% |
| Add, filter and supply matched times | 0.304751 | +0.002372 | 3.20% |
| Supplied reader | 0.232970 | +0.074152 | 100.00% |

## Unrestricted rounds

Recovery at round three uses the improvement over history from the supplied stack or the supplied reader. The interval is for the absolute gain in scaled CRPS. Routing uses the unrestricted rows for its fixed question budgets.

| Condition | History | R1 | R2 | R3 | Of stack | Of reader | 95% interval vs history |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| documents | 0.314673 | 0.289648 | 0.291638 | 0.291325 | 31.37% | 28.58% | [+0.005489, +0.042036] |
| chat | 0.314673 | 0.330490 | 0.329461 | 0.329143 | -19.44% | -17.71% | [-0.067283, +0.013624] |
| no_record | 0.314673 | 0.289648 | 0.285618 | 0.290055 | 33.08% | 30.13% | [+0.005905, +0.044419] |
| mixed | 0.314673 | 0.300302 | 0.291181 | 0.290756 | 32.14% | 29.27% | [+0.008801, +0.041684] |
| checks | 0.314673 | 0.290399 | 0.291908 | 0.291289 | 31.42% | 28.62% | [+0.004568, +0.043342] |
| no_time | 0.314673 | 0.296842 | 0.294447 | 0.294115 | 27.62% | 25.16% | [+0.006250, +0.037208] |
| ask | 0.314673 | 0.289648 | 0.289585 | 0.290078 | 33.05% | 30.10% | [+0.009453, +0.041970] |
| fixed | 0.314673 | 0.289648 | 0.289550 | 0.289644 | 33.63% | 30.63% | [+0.009123, +0.043248] |
| random | 0.314673 | 0.289648 | 0.287863 | 0.287876 | 36.01% | 32.80% | [+0.010574, +0.045032] |
| open | 0.314673 | 0.301026 | 0.330427 | 0.349264 | -46.48% | -42.34% | [-0.105333, +0.014344] |
| open_reader | 0.314673 | 0.309296 | 0.303822 | 0.299640 | 20.20% | 18.40% | [+0.001007, +0.028989] |

## With the shared history stop

Recovery at round three uses the improvement over history from the supplied stack or the supplied reader. The interval is for the absolute gain in scaled CRPS. Routing uses the unrestricted rows for its fixed question budgets.

| Condition | History | R1 | R2 | R3 | Of stack | Of reader | 95% interval vs history |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| documents | 0.314673 | 0.289648 | 0.291625 | 0.291312 | 31.39% | 28.59% | [+0.005489, +0.042049] |
| chat | 0.314673 | 0.330490 | 0.329461 | 0.329143 | -19.44% | -17.71% | [-0.067283, +0.013624] |
| no_record | 0.314673 | 0.289648 | 0.285610 | 0.290136 | 32.97% | 30.03% | [+0.005799, +0.044340] |
| mixed | 0.314673 | 0.300302 | 0.291181 | 0.290756 | 32.14% | 29.27% | [+0.008801, +0.041684] |
| checks | 0.314673 | 0.290399 | 0.291895 | 0.291276 | 31.44% | 28.64% | [+0.004578, +0.043361] |
| no_time | 0.314673 | 0.296842 | 0.294433 | 0.294102 | 27.64% | 25.18% | [+0.006280, +0.037224] |
| ask | 0.314673 | 0.289648 | 0.289690 | 0.290183 | 32.91% | 29.97% | [+0.009278, +0.041875] |
| fixed | 0.314673 | 0.289648 | 0.289648 | 0.289742 | 33.50% | 30.51% | [+0.009013, +0.043135] |
| random | 0.314673 | 0.289648 | 0.287968 | 0.287968 | 35.88% | 32.69% | [+0.010508, +0.045017] |
| open | 0.314673 | 0.300885 | 0.332379 | 0.326472 | -15.85% | -14.44% | [-0.065207, +0.021222] |
| open_reader | 0.314673 | 0.309296 | 0.303925 | 0.299830 | 19.94% | 18.17% | [+0.000750, +0.028850] |

## Paired comparisons

Positive values favor the stopped document listener. Current is the cross-fitted PWD2 listener, old is the historical one, first is PWD3 round one. Named variants use the stop. Intervals use 10,000 paired block draws conditional on predictions. Omission ranges cover all 85 deletions, with fits fixed.

| Reference | Gain | 95% interval | Equal blocks | Omit one range | Win/loss/tie |
| --- | ---: | ---: | ---: | ---: | ---: |
| History | +0.023361 | [+0.005489, +0.042049] | +0.006882 | [+0.018170, +0.027299] | 45/15/139 |
| current | +0.015811 | [+0.000446, +0.031865] | +0.002800 | [+0.011553, +0.019711] | 42/20/137 |
| old | +0.015423 | [+0.000092, +0.031557] | +0.002585 | [+0.011161, +0.019321] | 41/20/138 |
| open_first | +0.009715 | [-0.011943, +0.030404] | +0.002874 | [+0.005395, +0.015979] | 46/17/136 |
| first | -0.001663 | [-0.011809, +0.005913] | -0.006607 | [-0.003377, +0.002148] | 10/3/186 |
| supplied | -0.058341 | [-0.084552, -0.034083] | -0.041415 | [-0.060455, -0.051056] | 17/56/126 |
| stack | -0.051060 | [-0.076909, -0.027831] | -0.039262 | [-0.053173, -0.044102] | 22/52/125 |
| chat | +0.037832 | [+0.002012, +0.095739] | +0.030817 | [+0.014095, +0.041843] | 30/11/158 |
| no_record | -0.001176 | [-0.005712, +0.001829] | -0.000059 | [-0.001807, +0.000718] | 2/1/196 |
| mixed | -0.000555 | [-0.011365, +0.007751] | -0.008671 | [-0.002585, +0.003262] | 23/10/166 |
| checks | -0.000036 | [-0.004391, +0.004470] | +0.002441 | [-0.001148, +0.001278] | 10/9/180 |
| no_time | +0.002790 | [-0.008312, +0.012045] | -0.003237 | [+0.001122, +0.006625] | 16/3/180 |
| ask | -0.001129 | [-0.011050, +0.006102] | -0.006201 | [-0.002837, +0.002686] | 11/3/185 |
| fixed | -0.001570 | [-0.011733, +0.005978] | -0.006449 | [-0.003283, +0.002242] | 11/3/185 |
| random | -0.003344 | [-0.013249, +0.002960] | -0.008526 | [-0.004223, +0.000459] | 8/3/188 |
| open | +0.035160 | [-0.004104, +0.091729] | +0.029344 | [+0.013587, +0.042198] | 44/17/138 |
| open_reader | +0.008518 | [-0.002188, +0.022627] | +0.003024 | [+0.002939, +0.009817] | 18/9/172 |

## Variation across folds

Same contrasts and sign as above. Folds contain 40, 40, 40, 40 and 39 tasks. Full curves by fold appear in [summary.json](summary.json).

| Reference | Fold 0 | Fold 1 | Fold 2 | Fold 3 | Fold 4 |
| --- | ---: | ---: | ---: | ---: | ---: |
| History | +0.021098 | +0.038950 | +0.004019 | +0.030756 | +0.021948 |
| current | +0.012084 | +0.037746 | +0.004011 | +0.005724 | +0.019586 |
| old | +0.010832 | +0.037705 | +0.004011 | +0.005098 | +0.019573 |
| open_first | -0.011334 | +0.028831 | +0.014571 | +0.013893 | +0.002432 |
| first | +0.008452 | -0.003496 | -0.018826 | +0.003884 | +0.001753 |
| supplied | -0.114515 | -0.044826 | -0.040776 | -0.063457 | -0.027357 |
| stack | -0.107254 | -0.031410 | -0.035562 | -0.055046 | -0.025386 |
| chat | +0.119821 | +0.033260 | -0.006055 | +0.027097 | +0.014452 |
| no_record | -0.009330 | +0.000000 | +0.003048 | +0.000433 | +0.000000 |
| mixed | -0.000454 | -0.001476 | -0.012364 | +0.006639 | +0.005017 |
| checks | +0.004178 | +0.006161 | -0.007571 | -0.001290 | -0.001698 |
| no_time | +0.004349 | +0.008983 | -0.010356 | -0.002295 | +0.013539 |
| ask | +0.008452 | -0.001042 | -0.018620 | +0.003884 | +0.001753 |
| fixed | +0.008452 | -0.003496 | -0.018620 | +0.004144 | +0.001753 |
| random | +0.000095 | -0.003496 | -0.018657 | +0.003711 | +0.001753 |
| open | -0.012267 | +0.034423 | +0.013213 | +0.131150 | +0.008619 |
| open_reader | +0.000000 | +0.000066 | +0.015587 | +0.018781 | +0.008147 |

## Simulated questions

The same first search precedes every question. Changes count consecutive forecast changes. The interval compares mean task error to the first search. Each question counts, including abstentions.

| Rule | Per task | Score | Of stack | Questions | Wrong person | Changes | Gain per question | 95% interval vs zero |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ask | 0 | 0.2896481 | 33.63% | 0 | 0 | 0 | — | [+0.000000, +0.000000] |
| ask | 1 | 0.2895852 | 33.71% | 199 | 71 | 3 | +0.0000630 | [-0.000113, +0.000313] |
| ask | 2 | 0.2900784 | 33.05% | 398 | 184 | 5 | -0.0002151 | [-0.004314, +0.002857] |
| fixed | 0 | 0.2896481 | 33.63% | 0 | 0 | 0 | — | [+0.000000, +0.000000] |
| fixed | 1 | 0.2895503 | 33.76% | 199 | 114 | 1 | +0.0000979 | [+0.000000, +0.000323] |
| fixed | 2 | 0.2896438 | 33.63% | 398 | 218 | 3 | +0.0000021 | [-0.000207, +0.000267] |
| random | 0 | 0.2896481 | 33.63% | 0 | 0 | 0 | — | [+0.000000, +0.000000] |
| random | 1 | 0.2878631 | 36.02% | 199 | 106 | 6 | +0.0017850 | [-0.000040, +0.005611] |
| random | 2 | 0.2878762 | 36.01% | 398 | 234 | 7 | +0.0008860 | [-0.000058, +0.005603] |

## Work before stopping

Full traces include all three rounds even for a stopped policy. Requests include cache hits, and exposure counts include repeated answers. The [purchase ledger](costs.json) counts each new paid response once.

| Condition | Text exposures | Model requests | USD at recorded rates | Choose R0/R1/R2/R3 |
| --- | ---: | ---: | ---: | ---: |
| documents | 3487 | 4805 | 1.25963 | 0/16/4/179 |
| chat | 3487 | 4819 | 1.21991 | 0/9/5/185 |
| no_record | 3487 | 4858 | 1.28730 | 0/16/2/181 |
| mixed | 3487 | 4276 | 1.96369 | 0/9/2/188 |
| checks | 3487 | 4806 | 1.28074 | 0/19/5/175 |
| no_time | 3487 | 4812 | 1.26280 | 0/15/4/180 |
| ask | 1534 | 2221 | 0.54060 | 0/16/0/183 |
| fixed | 1533 | 2230 | 0.55280 | 0/16/0/183 |
| random | 1514 | 2169 | 0.51652 | 0/16/2/181 |
| open | 3582 | 3288 | 1.49559 | 4/20/10/165 |
| open_reader | 3582 | 7828 | 2.25995 | 0/11/4/184 |
