# Exploratory methods for M09–M11 and F17

These are separate post-observation checks. The [five original layouts](../../../full-plan.md) and [their observed costs](../../../results/tables/cost-layouts.csv) remain unchanged. The pre-implementation record retains the criticisms and conflict review. The continuing review identifies the fixed-weight alternative and the missed-replacement example. The original screen asks about eight hours at 15 minutes per tick and a 10% tolerance. Unit weights count copies of reported episodes.

## M09 and F17. Compare the same position code on each field

Consider a nonempty batch of M eligible boundaries. Given the agreed field and each public capacity, let K be the number of reachable symbols there. The default is the symbol at zero turnover. Let q be the number of other symbols. Using the enumerative approach in [Cover, Proposition 1 and its inverse, pp. 73–74](https://isl.stanford.edu/~cover/papers/transIT/0073cove.pdf#page=2), send q and the lexicographic rank of its marked subset, then retain the original nondefault ranks at marked positions. With w(z) the ceiling of log base two of z, the length is

    w(M+1) + w(binomial(M,q)) + V bits,
    V = sum over marked positions of w(K−1).

For exact turnover V is the sum of w(m) on positive turnovers. For flags V is zero. Empty batches cost zero. At q=0 or q=M the subset rank occupies no bits. The count is still sent. Pack most significant bit first and zero-pad once to a whole byte per history or per destination day. The symbols, inference and decisions stay identical. This retrospective comparison requires batch buffering and excludes shared stocks, identifiers, processing, headers and transport.

[Analytical archive check](analytic.py) inverts the old padded cost E for a payload with known positional bits A to bound V by max(0,8E−7−A) through 8E−A. For index A=w(M+1)+q w(M). For bitmap A=M. The adaptive option adds two bits to the smallest unpadded length, which further restricts possible V when checked against the original fixed length with its unknown padding. Summing padded ranges gives [the original index-only bound and a tighter joint check](analytic-01.txt).

The [supplementary calculation](compare.py) uses only the anonymous daily sufficient statistics and key summaries from the [companion analysis](../age/statistics_support.py). It checks the original bitmap and index costs for each individual history, day-batched and whole, under all eight transmitted fields. It also tests each exact whole-history value width against the archive-only range before aggregating.

## M10. Later whole-history queries

Let H₋(k) and H₊(k) be the weighted counts of runs of length k produced by retaining youngest at lower carries and oldest at upper carries, respectively. The same two histories work at every allowance because neither retention order depends on that allowance. Consequently the endpoint functions are the two sums of H(k) times max(k−b,0). They support every subsequent whole-history b and tolerance on this grid. The publisher needs only transitions and shared stocks. A receiver must trust that transformation. The histograms describe extremizers, and the true pairing can remain unknown.

For a counterexample to dated reuse, take unit stock for four ticks and two successive runs of lengths 1 and 3. Reversing their order preserves both histograms. The first three ticks contain zero excess in the first case and one in the second at b=2.

The two histograms can be stored in 2n w(T+1) bits before padding, where n is the shared number of ticks. A sparse option codes the number s of nonempty lengths in w(n+1) bits, ranks the subset in w(binomial(n,s)) bits, and sends s multiplicities in w(T) bits each using the values 1 through T. A second sparse option uses the common number R of unit runs under exact transitions. Send R once in w(T+1) bits and replace each histogram's multiplicities by the rank of its s−1 internal cumulative sums among the R−1 possible positive cut positions. The receiver recovers the multiplicities by differencing those cuts with endpoints 0 and R. Charge both histograms together with one byte padding step. These are illustrative prices. Histograms sacrifice timing and need not be smaller than a well-coded timeline.

## M11. One possible error in a decoded report

Assume stocks, support and grid are correct, and allow at most one incorrect symbol at an unknown eligible boundary j. One symbol means one decoded turnover flag or count. A single flipped bit of a compressed packet can change several decoded symbols and is outside this model. Nor does the model protect against missing source rows or wrong stocks.

The smallest possible lower endpoint is the original L less the largest sum of Lₜ over ticks from j to j+b−1 inclusive, truncated at the last tick. Indeed, a replacement with zero carry at j is always possible at an eligible boundary. It eliminates every lower contribution containing j and cannot affect any other contribution. For the largest possible upper endpoint, replace uⱼ by mⱼ. Within each crossing window the gain is min(mⱼ, minimum of the other upper capacities) minus the old Uₜ. Use infinity for an empty other set. Sum the gains for each j, then add their maximum to U. Only a unique minimum can help. Both extrema are attained by the corresponding corrected report and retention order. With no eligible boundary both changes are zero.

Only cases already accepted but left open under stock require that upper calculation. All 53 stock acceptances survive. All remaining old abstentions still admit both answers. An old rejection survives exactly when the worst lower total still exceeds T/10. An old acceptance survives exactly when the worst upper total is at most T/10. The calculation in [compare.py](compare.py) uses the stock upper bound where sufficient and records an exact upper change only where necessary. This yields sharp decisions without claiming a sharp upper number for rows where it is unused.

At constant unit stock for 36 ticks an uninterrupted episode gives four excess ticks over b=32. Complete replacement after 18 ticks gives none. Missing that turnover falsely certifies rejection. Swapping the observed and actual cases falsely certifies acceptance. Allowing one mistake restores abstention in both cases. A weaker guard based on peak stock alone can subtract at most b times peak stock and add at most b times peak stock, or b for the flag upper, intersecting with stock bounds. If an exact count can differ by only one unit, either endpoint changes by at most b. This last numeric restriction does not apply to an arbitrary decoded flag error.

## Checks and reproduction

Run from this directory using Python 3.11.11 with assertions enabled, more-itertools 11.1.0 and the [existing study environment](../../../study/requirements.txt). The synthetic companion test limits numerical libraries to one thread. The calculations use short, low-priority paced processes. The final argument below must be a new output directory.

```sh
nice -n 15 python3 -B -u examples.py
nice -n 15 python3 -B -u analytic.py
nice -n 15 python3 -B -u test_statistics.py
nice -n 15 python3 -B -u compare.py ../age/run-01/daily.csv.gz ../age/run-01/key.csv rerun
```

[Small examples](examples-01.txt) use the existing independent scalar codebooks, exhaustive episode oracle and more-itertools for combination unranking. [Companion extraction checks](test_statistics-01.txt) compare the actual numerical implementation with simple tests that vary one transition at a time. They also check support and composition ranks independently. Full-panel follow-up prices are analytical byte counts. Only the synthetic examples serialize the new layout. There is no general compression optimum or measured field-error rate.

The [readback script](readback.py) checks the companion and original source digest match, recomputes whole and daily flag and exact charges, checks original and new choices for every field, reconstructs the two-histogram charge and validates the guard decisions and totals. Run `nice -n 15 python3 -B -u readback.py ../age/run-01 results-01`. The [saved readback](readback-01.txt) is an implementation check by the production worker. A separate verifier owns closure.
