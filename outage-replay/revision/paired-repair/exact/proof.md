# Exact comparison for two age counts

This post-observation calculation uses complete observed grids, including their January tails. Each grid stands alone. The report supplies the stock x, the counts Z and W of units aged at least six and twelve hours, the grid and start-year support. It omits carries, identities, other ages and episode pairings. All counts and multiplicities are nonnegative integers. A run [s,e) occupies ticks s through e−1. Its first tick can be J, the first tick of the next year, since a start strictly before that tick can first appear then. Require 0 ≤ s ≤ J, s < e ≤ n, and zero stock outside the report. Write g for six hours in ticks, b for eight, and P(a) for the sum of (e−s−a) positive parts with multiplicities.

## Strip the oldest group

For any g ≤ a ≤ 2g, an age-2g entrant at t and a run leaving W just before t can be paired one unit at a time. End the entrant immediately before t, when its run has already occupied 2g ticks. Extend the departing run through the entrant’s remaining ticks. Its start already satisfies support. All reassigned ticks belong to W and each contributes one to P(a) in either run. The change preserves x, Z, W and the objective. Repeating at each tick leaves exactly the positive first differences of W as W entrants, with zero before the report. This step can change the other ages, and the later construction can change carries.

An entrant at t now requires [t−2g,t−g) in x−Z and [t−g,t) in Z−W. Its start t−2g must be in [0,J]. Every old tick contributes one to P(a), plus 2g−a per mandatory entrant for its pre-W ticks. Pairing the net rises and falls of W thus has no effect on this total or the two prefix requirements. The solver matches in first-in order and the checker uses last-in order. Remove these runs to leave capacities C in x−Z and demands M in Z−W.

## Optimize what remains

For each integer i with 0 ≤ i−g ≤ J and each i < j ≤ min(i+g,n), let y(i,j) count remaining runs [i−g,j). They occupy the middle band [i,j) and use [i−g,i) in the younger band. Omit an interval if any required capacity or demand is zero. Require the following constraints at every tick t.

* The sum of y over i ≤ t < j equals M(t).
* The sum over i−g ≤ t < i is at most C(t).

The remaining objective is the sum of y(i,j) times max(0,j−i−(a−g)). Any actual history maps to a feasible integer y by the previous step. Young-only runs contribute zero. We relax the final support constraints on unused younger capacity for the optimization bound. For attainment we explicitly fill it. Use single ticks before J. From J onward the remainder must be nonincreasing and zero at and after J+g. For each drop from t to t+1 start that many runs at J and end them at t+1. The verifier checks those conditions, replays every run and retests all three fields, start support and the objective. A failed fill would invalidate an endpoint claim.

For a lower endpoint set the sign σ to 1 and for an upper endpoint to −1. A candidate bound consists of integer prices u(t) ≤ 0 for capacity and unrestricted v(t) for demand, with positive integer denominator q. For every eligible column, verify

    sum u[i−g:i] + sum v[i:j] ≤ q σ max(0,j−i−(a−g)).

Multiplying by the unknown y and summing proves that (u·C + v·M)/q is a lower bound on the signed residual objective. Equality with an explicit feasible integer solution proves optimality. The checker uses Python integers for these tests and enumerates eligible columns independently. It checks the concatenated prices globally even though the optimizer partitions at gaps of at least g between eligible starts. Such gaps separate both the demand rows and the capacity rows, since either kind of interval spans at most g ticks. A fractional optimizer returned on some objectives prompted a bounded integer search. No general integrality property is assumed.

## Continuous witnesses

Let Δ be the grid step in seconds. For fixed sampled [s,e), an actual onset lies in ((s−1)Δ,sΔ] intersected with the start year, and a restoration in ((e−1)Δ,eΔ]. Duration divided by Δ is within one tick of e−s. Runs invisible on this grid cannot exceed eight hours. Thus the minimum sampled P(b+1) times Δ bounds continuous excess from below, and the maximum sampled P(b−1) times Δ bounds it from above. The shifted optima are sampled values, and continuous endpoints need not be attained. In particular, a start at the first tick cannot move earlier. The decision test uses the trusted total D for this same cohort. Ten times the upper bound at most D proves acceptance. Ten times the lower bound greater than D proves rejection.

To establish ambiguity, construct two actual continuous histories and verify 10 times the smaller excess ≤ D < 10 times the larger excess. The shorter assignment starts each run one second before its first occupied tick and ends one second after the last. The longer assignment uses that same rule for runs occupying fewer than b ticks. For each other run it starts one second after the previous tick and ends one second before the first excluded tick. Clamp starts at zero. Check the exact ceiling of each endpoint and each aligned age cutpoint, the start-year restriction and strictly positive duration. The construction preserves the sampled runs within each assignment. For the original-pairing check both assignments use the same observed sampled runs. For the reassigned check the two assignments use separate integer witnesses for the two shifted optima.

When their visible durations sum to less than D, fill the difference with durations wholly between ticks. Divide the residual seconds by Δ−2. Distribute the quotient as full intervals from one second after a tick to one second before the next, evenly over the start-year gaps, giving the first gaps one extra interval if needed. Place any remaining seconds in one more interval starting one second after tick zero. These additions have no sample and no excess. Verify the exact total for each assignment. No observation of those hidden episodes is claimed. Their use exploits unrestricted integer multiplicities with no customer, simultaneous-population, event-count or common-restoration constraints. Results need not apply under any of those restrictions, nor when the two grids are jointly supplied.
