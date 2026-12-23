# From outage counts to decisions

This companion to *What Can Aggregate Outage Reports Certify About Long Interruptions?* gives the calculations behind the paper and additional tests. Throughout, **accept** means at most 10% of interruption time lies beyond eight hours per episode. **Reject** means more than 10%. An undecided case admits no conclusion from the stated test. Only a pair of compatible histories on opposite sides establishes that the message itself cannot settle a case.

## Reading the evidence

Extract the full release and run `python3 -B run_checks.py` inside `outage-audit`. See `AUDIT.md` in that directory for dependencies, source releases, hashes, optional source processing and coverage of the offline check. The smaller `outage-verifier` tests the sampled construction separately. All paths in the table below start at `outage-audit/outage-replay`. Here `extra` stands for `cycle-2/evidence`, and `paired` for `revision/paired-repair`.

| Question | Where to start |
|---|---|
| Which claims preceded observation? | `full-plan.md`, `paired/transfer/freeze-original.txt` |
| Which report settled each annual case? | `paired/transfer/run24-01/base.csv` and `run25-01/base.csv` in the same parent directory |
| What can one age reveal? | `extra/six_exact.py`, `extra/six-exact-01` |
| When do two ages suffice? | `paired/exact`, `extra/pair_transfer.py`, `extra/pair25-01` |
| Which timing alternatives reverse the decision? | `paired/exact/elapsed.csv`, `extra/elapsed-01/elapsed.csv` |
| Do edited records change the result? | `extra/treated-offline.py` and `extra/treated-01` |
| Who gains, and how close are the cases? | `extra/release-02/margin.csv` and `recurrence.csv` |
| What do wrong decisions cost under assumed weights? | `extra/losses-01.csv` and `extra/correction-01` |
| How often are small cells involved? | `extra/release-02/suppression.csv` and `suppression-detail.csv` |
| Which dated queries succeed? | `extra/dated-02/summary.csv` and `dated.csv` |
| What does matching orders change? | `extra/segment-funnel-01.csv`, `extra/alt-02`, `extra/annual-02`, `extra/matches-01` |

The panels use Agência Nacional de Energia Elétrica (ANEEL), Brazil, interruption and emergency data under the Open Database License 1.0. Each panel contains starts in its indicated year and retains their tails. Local keys are year-specific. Reported operator counts use trimmed abbreviations. They do not establish that two abbreviations identify different organizations. The 2023 pilot informed selection of the allowance. The original plan covers the primary 2024 comparison. The 2025 transfer uses an internal rule freeze after limited contact with two source fragments. Later analyses, including the age optimizations, altered inputs, timing alternatives, loss weights, small-cell screens and dated workload, are exploratory on inspected records.

## 1. Stock and continuity

At each boundary the two stocks have minimum $m$. If $r$ units carry over in the same episode, $d=m-r$ is the smaller of sampled starts and ends. The receiver knows stocks and the calendar. Through the last possible first tick, send a symbol only when $m>0$. Later, the whole current stock must carry over.

The following codes take the smallest and largest integer $d$ in each received bin and reverse their order when converting to carries. Intersect each bin with $0,\ldots,m$. Edges belong to the interval on their right. Skip empty bins.

| Code | Sent value or left edges |
|---|---|
| Flag | $1$ if $d>0$, else $0$ |
| Balanced | $\lfloor 2d/(m+1)\rfloor$ |
| Small turnover | $1$ if $d\ge\min(2,m)$, else $0$ |
| Uniform | $\lfloor 8d/(m+1)\rfloor$ |
| Reserved | $0$ at zero, else $1+\lfloor 7(d-1)/m\rfloor$ |
| Dyadic | $0,1,2,4,8,16,32,64$ |
| Square root | $0$ and $1+\lceil mj^2/49\rceil$ for $j=0,\ldots,7$ |

For each positive stock block, subtract the allowance times the maximum number of starts from total exposure and take the positive part. Sum these block values. This legitimate lower bound misses the timing of starts within blocks. With exact carries, it settles 90 of 236 histories including acceptances, compared with 184 for the sharp test. A positive flag anywhere in an allowance window lets the minimum number of survivors be zero. Only a window with no positive flag can raise the lower bound. A flag can reduce the upper by exactly one only at a minimum of $m$ in the window.

The auditor has access to richer messages than a field recipient. For stocks $(2,4,2)$ at allowance two, two positive flags can hide either carries $(0,0)$ or $(1,1)$. The exact ranges are respectively $[0,0]$ and $[0,1]$ of eight. The same pair of bits therefore conceals whether exact carries would help.

## 2. Bounds from ages

Let $\nu$ denote ticks per hour, $h=2\nu$, $g=3h$, $Z=A_6$, $W=A_{12}$ and $Q=A_8$. Each age count is inclusive and refers to the same uninterrupted run. Sum an age series to obtain sampled excess at its age. For noninteger tick horizons extend excess by summing the same positive parts. The resulting convex function of hours satisfies

$$
\max\{3P(12),5P(6)-2P(3),4P(12)-P(24)\}
\le 3P(8)\le 2P(6)+P(12).
$$

Use only terms available from the message. Round bounds inward to integer unit-ticks. Monotonicity gives the first lower bound, extending neighboring secants gives the next two, and the upper is interpolation. At each tick a future twelve-hour survivor within four hours already counts in $Q$, and anyone in $Q$ counted in $Z$ throughout the previous two hours. Thus

$$
\max_{0\le j\le2h} W_{t+j}\le Q_t\le\min_{0\le j\le h}Z_{t-j}.
$$

For a lower bound from six hours alone, set $S=x-Z$. Every unit now aged six to under eight was in $S$ at every lag from $h$ to $g$. At least $d_s=[Z_s-Z_{s-1}]_+$ units entered $Z$ at $s$. All entrants over $(q,q+g]$ spent tick $q$ in $S$. Subtract the mandatory entrants first. Spare capacity and the remaining lower bound are

$$
R_q=S_q-\sum_{q<s\le q+g}d_s,\qquad
H_t=\left[Z_t-\sum_{t-h<s\le t}d_s-\min_{h\le j\le g}R_{t-j}\right]_+ .
$$

After the last possible first tick $J$, force $H_t=x_t$ from $J+g+h$ on. Where available, raise $H_t$ by taking the maximum with the future $W$ lower bound. Put $C=Z-W$. The age band eight to under twelve is contained in $C$ throughout the previous two hours. Also, $C_{t+2h}$ represents units now aged two to under eight. They and $Q_t$ are disjoint and occupy all those preceding stocks. This gives two more upper bounds.

$$
Q_t\le\min_{0\le j\le h}\{W_t+C_{t-j},\ x_{t-j}-C_{t+2h}\}.
$$

Finally, with $Y=Z-H$, the six-to-under-eight cohorts at $t$ and $t-h$ are disjoint subsets of $S_{t-2h}$. Their combined size cannot exceed this stock. Each $Y$ is the corresponding cohort size plus the residual $Q-H$. Each residual enters at most twice. Consequently

$$
P(8)\ge\sum_t H_t+
\left\lceil\tfrac12\sum_t[Y_t+Y_{t-h}-S_{t-2h}]_+\right\rceil .
$$

On one half-hour input this increases the lower bound from 123,263 to 123,505 against 123,429 allowed. The following steps use progressively richer inequalities on 2024, before optimization.

| Age information | Lag only | Account for rises | Joint bound |
|---|---:|---:|---:|
| Six hours, 15 min | 226 | 232 | 232 |
| Six hours, 30 min | 226 | 231 | 232 |
| Both, 15 min | 233 | 235 | 235 |
| Both, 30 min | 233 | 235 | 236 |

Earlier tests using only monotonicity, convexity and the local minima and maxima settled 136 histories from the six- and twelve-hour totals, then 191 and 192 with three- and 24-hour totals added, then 222 and 220 with both timelines. Combining these decisions with exact carry decisions settled 223 on either grid. At quarter hours, 39 of 52 exact abstentions were settled by that planned age calculation, including 14 severe cases. One previous decision was lost. At half hours the corresponding gain and loss were 35 and three. The later paired inequalities recovered 51 of 52 and 48 of 48 exact abstentions, including all severe cases.

### Exact sampled comparisons

For the six-hour field choose entries $q_j$ into $Z$ between $d_j$ and $Z_j$, with $0\le j-g\le J$ required for positive entry. Each entry consumes one unit of $S$ for the previous $g$ ticks. Require $S_t-\sum_{t<j\le t+g}q_j$ to be nonnegative, nonincreasing from $J$ and zero by $J+g$. Fill this remainder with single ticks before $J$ and runs starting at $J$ thereafter. Apply the retention theorem to $Z$ with carries $Z_j-q_j$ and deadline $J+g$. The minimum at additional lag $a$ is the minimum of $\sum_t[Z_t-\sum_{t-a<j\le t}q_j]_+$. For the maximum use the mandatory entries. The checks construct integer runs and compare with dual prices.

For the pair first cancel simultaneous entries and exits of $W$ by continuing the departing run along the entrant's tail and ending the entrant at age twelve hours. All transferred ticks are fully charged for sampled allowances between six and twelve hours. Peel off the positive rises of $W$ with their preceding $g$ young ticks then $g$ middle-band ticks. For each remaining interval $[i-g,j)$, assign nonnegative integer multiplicity, with $0\le i-g\le J$ and $i<j\le\min(i+g,n)$ for $n$ ticks. Cover remaining $Z-W$ exactly on $[i,j)$ and respect spare $x-Z$ capacity on $[i-g,i)$. For total allowance $b$ the objective adds $[j-i+g-b]_+$ per copy plus the peeled contribution. The relaxed young tail alone only supplies an outer bound. Verify the actual legal fill as above. Prices certify the bound and the integer runs attain it.

For the 18 initial paired elapsed abstentions in 2024, four sampled objectives per input gave 72 verified optimizations. Four fractional components needed integer search. The split solve took 8.08 processor seconds and 25.25 elapsed seconds in this run. Only one of 36 simple sampled endpoints was tight. Total widths fell 44% and 43% without new sampled decisions. K0103 spans 43,282 to 43,401 out of 433,555 at 15 minutes.

### Why one field can lose

* For K0103 at quarter hours start four runs at 796, 805, 21,347 and 21,352, of lengths 35, 30, 30 and 42. Exchange ends within each pair for lengths 39, 26, 47 and 25. The continuing candidates stay in the same age band during the exchange. All six standard age series, stocks and carries persist, while excess changes from 43,349 to 43,358 of 433,555.
* For K0153 take ages one, three or six hours separately. Start runs at rises of the given count, end youngest first on falls and prepend the corresponding pre-age ticks. Fill spare stock. At 15 minutes excess rises from 98,696 of 1,006,199 to 129,060, 113,176 or 101,435. At half hours it rises from 49,275 of 504,558 to 65,135, 57,004 or 50,808.
* For K0048 split episodes of at most twelve hours into single ticks. The twelve-, 24- and 48-hour counts persist. Excess falls from 46,918 to 39,779 of 434,451 at 15 minutes and from 23,744 to 20,007 of 217,639 at 30 minutes.

Together these show the minimum field count to reach the best sampled coverage of fixed subsets of those six ages on the unmodified 2024 records. A tailored eight-hour age count directly answers the target. There is no corresponding general claim about all possible encodings, other years, modified records or elapsed-time audits.

## 3. What the grid misses

Let $D$ be trusted total elapsed exposure for the same cohort, including invisible runs. A run visible for $k$ ticks lasts between $k-1$ and $k+1$ tick intervals. Compare $D/10$ in tick units to sampled bounds evaluated one tick above the allowance for rejection and one tick below for acceptance. In the age bounds keep $g$ fixed, replace the extra lag $h$ by $\lambda=h+1$ below and $h-1$ above, and replace lookahead $2h$ by $g-\lambda$. Use $J+g+\lambda$ for forced qualification and $\lambda$ for the spacing of disjoint cohorts. The argument needs $2\lambda\le g$. Intersecting the resulting bounds with convexity added no decisions.

For 2024 the original stocks, flags and exact carries with $D$ settled 48, 134 and 176 cases at 15 minutes and 45, 115 and 164 at half hours. The sufficient paired test covered 98.18% and 97.10% of elapsed exposure. The following numbers count histories.

| Year and resolution | Six-hour sufficient | Six-hour maximum | Pair sufficient | Pair maximum | Pair still ambiguous |
|---|---:|---:|---:|---:|---:|
| 2024, 15 min | 226 | 228 | 230 | 231 | 5 |
| 2024, 30 min | 216 | 220 | 224 | 225 | 11 |
| 2025, 15 min | 219 | 224 | 228 | 229 | 10 |
| 2025, 30 min | 205 | 208 | 219 | 219 | 20 |

Each maximum is for these exact input messages and these observed histories. It follows by certifying one decision or constructing both, without any assertion that elapsed endpoints are attained. The earlier 2024 paired calculation used all four objectives. Five and eleven opposite cases remained, four and ten with the original sampled pairing. The original sampled lower bound at the shifted lag forced rejection for the other two pairings. Giving both aligned grids still leaves the quarter-hour alternatives because the coarser series is a projection.

The additional check in `elapsed_v2.py` covers all 84 single-age abstentions across both years and the 31 transfer pair abstentions. For a sampled interval $[i,j)$ and spacing $\Delta$ seconds, use short endpoints $\max(0,i\Delta-1)$ and $(j-1)\Delta+1$. For the long candidate stretch runs of at least eight sampled hours to $\max(0,(i-1)\Delta+1)$ and $j\Delta-1$. Keep all occupied ticks. Fill missing exposure with invisible copies of $[1,\Delta-1)$ and at most one shorter remainder. The check verifies a nonnegative fill, equal total seconds and the correct calendar. This construction allows arbitrary anonymous arrivals between ticks.

Where the two candidates agree, optimize the missing side at the shifted sampled lag, check a bound or construct the new interval assignment, and check its timing. For example, 2025 K0173 at 15 minutes has the paired upper $257288\times900=231559200$ seconds, below 232,520,301.6 allowed. It must accept. In K0201 at 30 minutes the paired lower is $49332\times1800=88797600$ seconds. Histories at 88,806,036 and 104,959,676 lie on opposite sides of 88,876,056. The true elapsed decision cannot be inferred.

### Without trusted exposure

For visible duration $y$ the convex function $10[y-b]_+-y$ peaks at one of the endpoints of $[k-1,k+1]$. In tick units the maximum is $8[k-b+1]_++2[k-b]_+-(k-1)$. Invisible runs cannot increase the total. Each visible run crosses $k-1$ boundaries. Thus with a floor $F$ on total carry, $8U(b-1)+2U(b)\le F$ suffices for acceptance. With age series $V$ at lag $a$,

$$
F_t(V)=V_t+\sum_{t<s<t+a}[V_s-V_{s-1}]_+
$$

is a lower bound on carry into $t$. Future mandatory entrants in the indicated range already crossed this boundary and are distinct from the units currently in $V$. Floors can be combined by taking maxima. Flag lower carries are $\ell_t$.

| Source of both uppers | Floor | 15 min | 30 min |
|---|---|---:|---:|
| Flag | $\sum\ell_t$ | 43 | 30 |
| Exact carries | $\sum r_t$ | 44 | 38 |
| Pair | $\sum F_t(Z)$ | 3 | 1 |
| Pair | $\max_{V=A_1,Z}\sum F_t(V)$ | 61 | 54 |
| Pair | $\sum\ell_t$ | 64 | 52 |
| Pair | $\sum r_t$ | 66 | 57 |
| Pair | $\sum\max(F_t(Z),F_t(W),\ell_t)$ | 65 | 52 |

These are sufficient 2024 acceptance counts. Several rows require an extra report beyond the pair. A run of 36 ticks has four excess ticks on the quarter-hour grid. Ten unseen half-tick episodes change its elapsed excess share from $4/36$ to $4/41$. With no cap on unseen exposure, no rejection follows from the sampled messages alone.

## 4. Consequences for a reporting system

### Confidence and loss

Keep certified decisions first. Answer additional cases by decreasing distance of estimated share from 0.1, breaking ties by year-specific key. For net flow take $r=m$. Uniform retention estimates share by summing $x_{t-b}\prod_{j=t-b+1}^{t}(r_j/x_{j-1})$ over ticks and dividing by total sampled exposure. Empty transitions contribute zero. For an interval midpoint use $(L+U)/(2T)$. Here A and R in the last columns denote errors in the indicated direction. Cases can differ at equal quotas.

| Year | Decisions | Deferred | Method | False A | False R |
|---|---:|---:|---|---:|---:|
| 2024 | 213 | 23 | Net, flag midpoint or exact midpoint | 0 | 0 |
| 2024 | 236 | 0 | Net | 1 | 3 |
| 2024 | 236 | 0 | Flag midpoint | 1 | 1 |
| 2024 | 236 | 0 | Exact midpoint | 0 | 4 |
| 2025 | 216 | 23 | Net | 1 | 3 |
| 2025 | 216 | 23 | Flag midpoint | 3 | 0 |
| 2025 | 216 | 23 | Exact midpoint | 0 | 0 |
| 2025 | 239 | 0 | Net | 2 | 10 |
| 2025 | 239 | 0 | Flag midpoint | 6 | 3 |
| 2025 | 239 | 0 | Exact midpoint | 1 | 8 |

A deferral costs one by convention. Add the count of false acceptances times their cost and false rejections times theirs. In 2024 a flag certificate alone defers 93 times. A full flag midpoint makes two mistakes, giving an equal-cost break-even of 46.5 per error. At full coverage in 2025, an acceptance error costing ten and rejection error costing one gives flag loss 63 and exact loss 18. Reversing the weights gives 36 and 81. These are scenarios, excluding reporting and delay costs. No realized losses were observed.

At quarter hours the 2024 stock, flag, reserved and exact midpoints made respectively 44, two, two and four mistakes at full coverage. Flag missed no severe case and exact missed three. Exact mean absolute error was 0.61 percentage points versus 1.82 for flag. The two exact endpoints alone made 31 false acceptances and 21 false rejections, respectively. Uniform retention with exact carries made two false acceptances and one false rejection. With net flow, retaining youngest or oldest gave 25 false acceptances or 25 false rejections. Centering stocks including zeros to $z$, the ratio $\sum_{t\ge b}z_tz_{t-b}/\sum_tz_t^2$ made 57 mistakes, 56 after clipping to stock bounds. The stationary Poisson interpretation is tenuous for shared disruptions.

At 213 decisions, stock, flag, reserved and exact midpoints made 35, zero, zero and zero mistakes, against worst-case counts of 160, 70, 48 and 29. Net and flag shared 207 decisions. At 30 and 60 minutes net missed zero and one, flag one and two. Independent uniform carries with expected $m/2$ except where forced made 140 quota mistakes. A retrospective variant subtracts the median signed error of other operators on the same year and grid, clips and ranks again. On 2025 the 216-answer error counts for net, flag and exact become three, three and zero at 15 minutes and three, seven and zero at 30 minutes. This adjustment uses contemporaneous labels. It cannot demonstrate prospective calibration.

### What is charged

Let $w(n)=\lceil\log_2 n\rceil$. Charge additional bits beyond shared calendar and stocks. Pad once per history or per active day. Each annual excess sum costs $w(T+1)$ bits and an interval costs twice this. Two exact-carry length histograms support all allowances but lose dates. Send their common run count $R$ in $w(T+1)$ bits. For each support of $s$ distinct lengths among $n$ ticks, pay $w(n+1)+w(\binom ns)+w(\binom{R-1}{s-1})$ for size, ranked lengths and cumulative counts. This costs 209,098 bytes in 2024.

Among $M$ symbols with $q$ exceptions to zero turnover, compare fixed, rank among $K$ reachable symbols, bitmap plus $w(K-1)$ bits per exception and explicit indices replacing bitmap by $w(M+1)+q\,w(M)$. Prefix the shortest adaptive choice with two bits. For the analytical ranked price replace $q\,w(M)$ by $w(\binom Mq)$. Predict each age by its previous value clipped to stock, initially zero. At positive-stock ticks charge for the count of errors, ranked error positions and $w(x_t)$ bits per error excluding the prediction. Preserve state across midnight and pad series jointly. Resetting daily raises the pair from 798,922 to 841,873 bytes. A common 16-byte header per active day adds 1,303,072 bytes to every active-day design. No charge estimates real transport, synchronization, access control or publisher effort.

### Reusing a report

At day end ask all three questions at six, eight and twelve hours over that day and over its final six hours. Preserve incident ages across midnight. Ignore empty windows. Intersect stock bounds with age bounds. For counts $V$ at lag $a$ the target $a+d$ with $0<d\le a$ has upper bound the minimum since $t-d$. For the lower, subtract from $V_t$ the spare $x_{t-a}-V_{t-a}$ after mandatory rises in $(t-a,t-d]$. Bound earlier targets below by future counts through the lag difference or day end, whichever comes first. In the paired upper omit the term using the future middle band when it requires observations after day end.

A daily sum costs $w(T_{\rm day}+1)$ bits. Subtract excluded hours' stock bounds for subwindows. For cumulative bits, difference prefix intervals split at the threshold. These sufficient tests give a simulated workload, with no observed demand for the questions. A trusted publisher knowing all six questions in advance can send six decisions in one padded byte per active day.

For a 10% tolerance and allowances two, four, eight, twelve and 24 hours, the flag added 235, 206, 90, 37 and one rejections, respectively. Exact carries settled 236, 228, 184, 162 and 199. At 5%, flags also added one, two and one acceptances at eight, twelve and 24 hours. At 24 hours and 20%, 227 exact decisions covered 86.26% of exposure. Flags changed the first feasible allowance in the 10% menu 235 times, never the first guaranteed allowance. No menu option gave a guarantee in 49 cases. Searching integer ticks found 61 earlier guarantees, 22 above 24 hours. All 39 within the menu range improved by a single tick.

## 5. Sensitivity to recording and disclosure

### Population, exclusions and timing

One operator reported 9,223 zero durations. The lost time is unknown. Clean excludes entire histories containing zero durations or weights. The population restriction excludes seven histories in which stocks exceeded a population maximum. Blank orders share a stratum in order-level calculations. The unscheduled subset matches the trimmed, case-folded phrase “não programada” in `DscTipoInterrupcao`. Code 3 in `IdeMotivoInterrupcao` (dictionary `IdeMotivoExpurgo`) accounts for 41.03% of exposure and 72.07% of excess. Its coding has been questioned. No extrapolation to a corrected national classification is justified.

Drop the row or nonempty order of greatest elapsed exposure within each history, breaking ties by start, end, weight then input order, or lexically for orders. For a common shock sensitivity rank rolling weeks starting at midnight through the last occupied day by clipped elapsed exposure. Greedy disjoint maxima with earliest ties began May 2, October 9 and March 21. Removing entire intersecting rows lost 20.19% of sampled time and 44.70% of excess. Leaving out operators gave flag gains of 35.62 to 40.91 percentage points. Clean cleared the five-point demanding condition, but four of 22 further operator deletions missed it.

| 2024 treatment | Flag gains | Demanding gains | Exact open | Severe open |
|---|---:|---:|---:|---:|
| Original | 90 | 9 | 52 | 20 |
| Five minutes | 104 | 15 | 56 | 23 |
| Half hour | 82 | 6 | 48 | 17 |
| Hour | 70 | 1 | 46 | 16 |
| Shift by 7.5 minutes | 91 | 11 | 51 | 18 |
| Clean (136 histories) | 55 | 7 | 27 | 10 |
| Population restriction (229) | 87 | 8 | 52 | 20 |
| Collapse equal time, weight and order | 90 | 9 | 53 | 20 |
| Omit multi-end orders | 110 | 9 | 51 | 20 |
| Unscheduled | 97 | 10 | 51 | 17 |
| Exclude code 3 | 68 | 2 | 70 | 18 |
| Drop row | 88 | 9 | 62 | 23 |
| Drop order | 92 | 8 | 61 | 22 |
| Drop weeks | 84 | 6 | 56 | 21 |

The age comparisons in `AUDIT.md` collapse by times and weight, without requiring order equality. Those calculations have different inputs from the collapse row above. Multi-end omission invalidated the K0048 sampled witness. Time-weight collapse invalidated the K0103 swap, while its optimized quarter-hour acceptance then contradicted elapsed rejection. K0153 persisted wherever retained. Clean excludes all three. Failure of an existing witness does not show that no alternative assignment exists.

At 15 minutes, omitting every other age left 224 paired decisions. Expanding stock and both age counts by one in either direction at positive stocks left 217. Clip below at zero and ages above by upper stock. For lower and upper endpoints $l,u$, use $Z_l$, rises $[Z_{l,t}-Z_{u,t-1}]_+$, spare $x_u-Z_l$, future $W_l$, forced $x_l$ and signed $Y=Z_l-H$ in the lower calculation. Above use $Z_u,W_u,x_u$, adding $Z_u-W_l$ or subtracting $[Z_l-W_u]_+$ for the middle band. Compare acceptance to $\sum x_l$ and rejection to $\sum x_u$. These are stresses with arbitrary dependence.

Bracketing strict and inclusive age reports gives 235 decisions per grid. Measuring equality from first observation gives 232 and 228. At quarter hours exact elapsed equality at six and twelve hours occurred in 132,995 and 38,477 unit-ticks, exceeding one unit at 2,961 and 1,253 history-ticks. Corresponding half-hour unit counts were 85,353 and 23,531. A decoded carry error of one unit changes either exact sum by at most 32 and preserves all 184 original exact decisions. Freeing one eligible symbol arbitrarily in turn retains 122 flag and 161 exact decisions. Packet corruption can affect several decoded symbols.

### Repeated rows and operators

The 2025 panel contains 741,926 distinct decoded 18-field rows. Counts of two, four and six occur for 740,836, 1,078 and 12 distinct rows. Common halving and one copy per decoded row are separate sensitivities. The 238 histories with recurrent abbreviations include all 50 cases within two percentage points, all 71 added flag decisions, the one near gain and all four demanding gains. With either treatment the last count is five. The single new abbreviation is far from the threshold and stock-certified, with 6,339 excess of 796,779 unit-ticks after either treatment. In K0087 common halving leaves the demanding upper reduction at 2,962 while halving the stock upper to 459,221. The reduced upper clears 456,642.7 allowed. This effect is possible because a flag reduces a window upper by one, independent of scale. Half-hour halving adds a flag acceptance.

At 30 minutes the original 2025 stocks, flags, exact, simple single and simple paired reports settle 48, 109, 171, 234 and 236 cases. Excluding 11 histories touched by prior linkage samples leaves 226 and 225 simple pair decisions of 228 on the two grids. The earlier simple paired tests did not reverse elapsed decisions. Optimization added a contrary half-hour acceptance in K0196. With $D$, halving preserved both simple age counts. Taking one row per time-weight triple yielded 218 and 205 six-hour decisions and 229 and 219 paired decisions. Both of these treatments preserved sampled pair labels and net errors. They are distinct from keeping one copy of each complete row.

### Small counts

Keep stock visible. Withhold $A_8$ at ticks with positive stock at most one, five or ten. Use zero and stock for each hidden count, keeping every visible term. At 15 minutes on 2024, 1,139,931 of 5,081,427 positive-stock ticks were singletons. Of these, 457,849 had reached six hours, 366,592 eight and 232,542 twelve. Withholding singleton ages still settled 234 histories. Thresholds five and ten settled 222 and 215. In the original 2025 data no singleton existed. Taking one copy per complete row produced 1,158,953 singleton ticks out of 5,108,751. The three screens settled 235, 216 and 202 of 239. These figures measure decision loss under suppression. Neighboring reports can reveal withheld counts. No privacy protection, attack probability or field error rate was measured.

## 6. Interpreting the emergency register

The first two segments use single-operator row groups with overlapping dates and codes. Keep shared whole months. Trim identifiers, omit blanks and zero orders, require valid increasing clocks and positive interruption weights. Match within operator and group. For the first segment (July through September 2025, zero-based emergency group 2 and interruption group 3) the order never equals the associated interruption number. Matching to occurrence ID instead gives the following progression.

| Condition | Distinct orders within group | Interruption rows |
|---|---:|---:|
| ID present and time intervals overlap | 14,874 | 29,748 |
| Both endpoints match | 13,549 | 27,098 |
| One distinct interval and associated number per ID | 13,549 | 27,098 |
| At least one occupied quarter-hour tick | 13,543 | 27,086 |

Six orders never reach a tick. Reverse uniqueness gives the same visible orders. Among 98 groups four exact-carry decisions were open. Fixing one unit in every matched order changed none. Using full matching weights gave two acceptances and one rejection. In the second segment (February through May, groups 5 and 10) both keys reached 38,520 visible orders. Among 115 groups 23 were open. Fixing one unit in each matched order settled three, and full weight settled 16.

The third group by code illustrates a different question. A single order spanning 137 ticks appeared twice at weight 33. Fixing one, 33 or 66 units in this order alone lowers the upper from 81,398 to 81,375, 80,639 or 79,872 out of 799,206. Only the last accepts. Collapsing by times, weight and order gives 39,936 of 399,603 at 33 fixed units, again accepting.

The two segments together reached just one open annual history and settled none. The full 2025 emergency file contained 11,580,049 rows. Requiring a unique clock pair and occurrence per associated number and a single number per occurrence reached 33 of the 75 open annual histories. Fixing one unit per matched order settled two, full weight 20. With order equal to occurrence ID and one interval and associated number per ID, 38 were reached and six or 28 settled. Reverse uniqueness preserved decisions. Keeping a single copy per complete interruption row raised the unit counts to four and ten, preserving the full-weight counts. All 50 row groups in the 2024-labelled emergency file showed 2025 starts in metadata.

The registers may share upstream systems. No customer identity, independent observation, affected weight, cross-year generalization, true operational cost or representative deployment has been established. The linkages measure how conditional restrictions change the set of supported decisions.


## 7. Comparing reports on the archived inputs

These additional checks are exploratory. They retain the controls above. All three result files are under outage-replay/cycle-2/evidence/comparisons-03.

### Which calibration information is available?

For each grid and each method, scores.csv uses the same 239 histories starting in 2025. The three methods use net uniform retention, the flag midpoint and the exact-carry midpoint. Preserve all certificates first in the pooled ranks, then use decreasing absolute distance from 0.1 and key order. A score of 0.1 accepts. The archived predictions are unchanged for offset “none”. For “same” use the median signed error (score minus sampled reference share) of the other operators that year. Each numbered offset instead takes one of the 38 archived 2024 leave-one-operator-out medians for that method and grid and applies it to the entire 2025 panel. A number identifies a 2024 fold only. There is no matching to 2025. Subtract the offset and clip to the information bounds before ranking. This compares available timing at fixed quotas. It supplies neither a fitted new predictor nor a prospective choice among offsets. Prior labels predate the annual panel but 37 of the 38 reporting abbreviations recur.

Each row gives wrong acceptances, wrong rejections and deferrals. Add one for a deferral and either ten and one or one and ten for the two types of error. These are scenarios. At 216 pooled answers net errors drop from four and five to three each with all prior offsets. At half hours the flag's original four errors become three to six with prior offsets and seven with same-year labels. At 239 half-hour answers, the exact midpoint goes from 0/8 to 2/7 wrong acceptances/rejections for every prior offset. Loss changes from 8 to 27 at 10/1, and from 80 to 72 at 1/10. No measured cost follows.

The operator comparison reserves the ceiling of nine tenths of each abbreviation's count, producing 229 answers. It keeps certificate priority within each operator. This hard quota defers one exact-carry certificate on either grid. The alternative floor keeps it, for 230 answers. For the unadjusted exact midpoint both allocation rules give six errors on each grid. Pooled rankings at those same counts have four and five errors respectively, compared with zero at 216. Quotas and selected histories matter. This is allocation within the same annual panel.

### What carries across the start-year boundary?

Boundary.csv pools the two available start cohorts without a join. Use the recorded affected counts times retained copies. Shift 2024 tick indices by the length of the leap year. At quarter hours let s and e be the resulting first and excluded last tick and h the window end measured from January 1, 2025, 00:00. A copy contributes its weight times max(0, min(e,h) − max(0,s)) to exposure. For excess replace s by s + 32, retaining the original onset. Use 16 at half hours. The last window stops at the start of 2026. A row first visible at the boundary can have started shortly before it.

In the first tick 115 prior histories contribute 6,008 units, of which 5,924 occupied the preceding quarter-hour tick and 446 have reached eight hours. New starts add 34. Over the first six hours the new panel gives zero excess out of 70,538 unit-ticks. The two together give 40,626 out of 160,190. The corresponding half-hour counts are zero of 34,330 and 19,641 of 80,001. Adding the older cohort changes acceptance to rejection on both grids. The first day accepts and the year rejects with either treatment. These pooled windows neither change the original start-cohort determinations nor recover complete incoming stocks, linked groups, prior unobserved years or a live feed.

### Why no single standard age matches the pair with trusted elapsed exposure

Use both grids on the same histories selected by sampled quarter-hour excess shares from 8 through 12 percent inclusive. These are 29 original histories in 2024 and 50 in 2025. For each standard age separately, retain the stock and that age timeline. Try the observed sampled intervals. For an age below eight hours, enter the age series on its positive rises and match falls by ending oldest or youngest first. Prepend the required ticks, then fill remaining stock as in section 2. For a longer age, split each run ending by the year boundary and lasting at most that age into single ticks. Verify stock and reported age at every tick. This uses sampled age defined by consecutive occupied ticks.

For each candidate try the two endpoint choices from section 3 and keep only nonnegative exposure fills. The code checks sampled occupancy, year start and the onset deadline. Invisible episodes fill the exact difference in seconds without contributing excess. In age-limits.csv each row gives the original trusted D and two excess values and construction choices with 10 low ≤ D < 10 high. A row therefore forces abstention for any valid procedure using these messages. Absence of a row implies nothing. Counts of distinct such histories give the following lower bounds.

| Year and grid | 1 h | 3 h | 6 h | 12 h | 24 h | 48 h | Exact 6 h abstentions | Exact pair abstentions |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2024 15 min | 24 | 18 | 6 | 16 | 18 | 18 | 8 | 5 |
| 2024 30 min | 28 | 19 | 12 | 21 | 21 | 21 | 16 | 11 |
| 2025 15 min | 45 | 32 | 11 | 28 | 30 | 30 | 15 | 10 |
| 2025 30 min | 49 | 38 | 20 | 32 | 34 | 34 | 31 | 20 |

The final two columns use the entire panels and the separately verified maxima in section 3. In every row the other five standard ages each leave more histories ambiguous than the pair, even counting only the displayed near cases. For six hours alone use the exact full-panel abstentions, especially the 31 versus 20 at half hours in 2025. Thus two fields are needed to attain this pair's elapsed coverage among fixed subsets of these standard ages on each of these four panels with trusted exposure. This does not prove that all six do no better, or extend to other calendars, modified records, active carry-in or asynchronous clocks.
