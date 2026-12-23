"""Rebuild an internal numeric index from the 2024 anonymized archive only."""
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1] / "results"
TBL = ROOT / "tables"
manifest = json.loads((ROOT / "archive.json").read_bytes())
assert manifest["mode"] == "study"
for path, item in manifest["files"].items():
    assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == item["sha256"], path

def read(name, **where):
    paths = sorted((TBL / name).glob("part-*.csv")) if (TBL / name).is_dir() else [TBL / (name + ".csv")]
    assert paths
    for path in paths:
        part = path.stem[-3:] + "/" if len(paths) > 1 else ""
        with path.open(newline="", encoding="utf-8") as f:
            data = csv.DictReader(f)
            for r in data:
                if all(r[k] == str(v) for k, v in where.items()):
                    yield dict(r, L=part + str(data.line_num))

def primary(name, **where):
    return list(read("sampled-" + name, variant="base", hours=8, p=10, **where))

def add(s):
    lines.append(s + "\n\n")

def pretty(x):
    if x is None or x == "":
        return "—"
    if isinstance(x, float) or (isinstance(x, str) and ("." in x or "e-" in x)):
        try:
            return f"{float(x):.6g}"
        except ValueError:
            pass
    return str(x).replace("|", "\\|")

def table(headers, rows):
    h = headers.split() if isinstance(headers, str) else headers
    body = ["| " + " | ".join(h) + " |", "|" + "---|" * len(h)]
    for r in rows:
        assert len(r) == len(h), (h, r)
        body.append("| " + " | ".join(map(pretty, r)) + " |")
    assert len(body) > 2, h
    add("\n".join(body))

def show(rows, cols):
    table(cols, ([r[k] for k in cols.split()] for r in rows))

def join(*items):
    return " / ".join(map(pretty, items))

def fields(r, cols):
    return join(*(r[k] for k in cols.split()))

def total(rows, col):
    return sum(int(r[col]) for r in rows)

def limits(rows):
    return rows[0]["L"] + "–" + rows[-1]["L"]

def source(name, note=""):
    ext = "" if name == "sampled-pairs" else ".csv"
    add(f"[{name}{ext}](../../results/tables/{name}{ext}) {note}".rstrip())

def save(file, cols, rows):
    with (OUT / file).open("w", encoding="utf-8", newline="") as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(cols.split())
        w.writerows(rows)

lines = []
inputs = json.loads((ROOT / "run/inputs.json").read_bytes())
dels = json.loads((ROOT / "run/treatments.json").read_bytes())
assert inputs["year"] == 2024
criteria = list(read("sampled-criteria"))
c = {r["variant"]:r for r in criteria}
base = c["base"]
N, T = int(base["N"]), int(base["T"])
assert (N,T) == (inputs["eligible"],inputs["totals"]["T"])
adj = "stock flag balanced small uniform reserved dyadic sqrt exact".split()
ages = "age_basic age_convex age_tight age_tail".split()
cov = primary("coverage")
by = {r["method"]:r for r in cov}
assert set(by) == set(adj + [f+"_block" for f in adj] + ages + ["paired","demand_only","demand_removed"])
dec = primary("decisions")
assert len(dec) == N and total(dec,"T") == T
for f, r in by.items():
    for label in ("accept", "reject", "abstain"):
        members = [k for k in dec if k[f] == label]
        assert len(members) == int(r[label]) and total(members,"T") == int(r[label+"_T"])
    assert int(r["settled"]) == int(r["accept"]) + int(r["reject"])

add("# 2024 numeric index · protocol §§4–8")
add("Internal lookup for the [2024 study](../../full-plan.md). Source data from Agência Nacional de Energia Elétrica, Brazil, [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). See [input controls](../../study/inputs.md), [sampled tables](../../study/tables.md) and [timing and prices](../../study/timing-cost.md).")
add(f"Run `python3 -B build.py` here using Python 3.11 with assertions enabled. Inputs are [results/archive.json](../../results/archive.json) and its archived outputs. SHA-256 of the manifest is `{hashlib.sha256((ROOT/'archive.json').read_bytes()).hexdigest()}`. L is the physical CSV line including header line 1. Multipart locators give part number/line. A range plus a row filter selects only matching rows. Each CSV extract includes source locators. Decimal display uses six significant digits. — means undefined or inapplicable. A literal zero is measured. Fractions are on 0–1 unless marked pp or %. A/R/U denotes accept, reject and abstain.")
add(f"Default filter is variant=base, hours=8, p=10, minutes=15, unit=key. N={N} keys, {base['operators']} operators, T={T} sampled unit-ticks ({base['unit_h']} unit-hours), P={inputs['totals']['P']} sampled excess ticks. Every share uses these denominators unless a table specifies a subset, alternate grid, replay or operator target. Convert T to unit-hours by multiplying by grid minutes/60. C and E in input and timing records use continuous unit-ms. C in sampled coverage is the settled fraction.")
add("[Decisions and ages](#decisions) · [Prices](#prices) · [Subsets and attribution](#subsets) · [Witnesses](#witnesses) · [Menu and timing](#timing) · [Support and weights](#support) · [Input controls](#controls) · [Replays](#replays) · [Operator comparisons](#operators)")
add('<a id="decisions"></a>')
add("## §4 · Decisions and sharp versus matched block calculations")
source("sampled-coverage","Primary rows. Δ is the pp change from each row’s own stock reference. New/lost are counts against that reference. Exact+/− counts exact-only and method-only settlements. Paired+ counts additional paired settlements over this method. The demand rows are auditor masks.")
table("L method A/R/U settled settled_T C C_weighted new/lost Δ/weightedΔ exact+/− paired+ false_A/R",
      ([r["L"],r["method"],fields(r,"accept reject abstain"),r["settled"],r["settled_T"],r["C"],r["C_weighted"],fields(r,"gained lost"),fields(r,"delta_pp delta_weighted_pp"),fields(r,"exact_extra exact_lost"),r["paired_extra"],fields(r,"false_accept false_reject")] for r in cov))
source("sampled-decisions",f"Primary key labels L{limits(dec)}. [sampled-widths.csv](../../results/tables/sampled-widths.csv) uses variant=base, hours=8 for key-level mass components. L columns below refer to sampled-coverage.csv. Widths are fractions, while exact W, sharp extra and matched slack use ticks. Window-only settlements compare each field to its block on the same keys.")
table("L-window/block field width-mean/median/weighted block-mean/median/weighted W extra L−B window-only window-only_T", (
    [join(by[f]["L"],by[f+"_block"]["L"]),f,fields(by[f],"width_mean width_median width_weighted"),fields(by[f+"_block"],"width_mean width_median width_weighted"),by[f]["W"],by[f]["extra"],by[f+"_block"]["slack"],int(by[f]["settled"])-int(by[f+"_block"]["settled"]),int(by[f]["settled_T"])-int(by[f+"_block"]["settled_T"])] for f in adj))
source("sampled-pairs","[Pair directions](pairs.csv) lists every overall and high-overlap pair on the primary grid, with one-sided accept/reject counts, masses and source part/line. The following rows compare the age fields with flag and exact. Each side counts cases it alone settles.")
pairs = [r for r in read("sampled-pairs", hours=8,p=10) if r["variant"] in ("base","m30") and r["subset"] in ("all","high_overlap")]
pc = "L subset N T operators A B A_only A_only_T B_only B_only_T A_only_accept A_only_reject B_only_accept B_only_reject B_minus_A_pp B_minus_A_weighted_pp"
save("pairs.csv",pc,([r[k] for k in pc.split()] for r in pairs if r["variant"]=="base"))
assert len([r for r in pairs if r["variant"]=="base"])==len(cov)*(len(cov)-1)
for r in pairs:
    assert int(r["A_only"])+int(r["B_only"])+int(r["both"])+int(r["neither"])==int(r["N"])
    assert int(r["A_only_T"])+int(r["B_only_T"])+int(r["both_T"])+int(r["neither_T"])==int(r["T"])
ap = [r for r in pairs if r["subset"]=="all" and r["A"] in ("flag","exact") and r["B"] in ages]
assert len(ap)==16
show(ap,"L minutes N T A B A_only B_only A_only_T B_only_T")
source("sampled-coverage","Age scenarios. m30 uses the 30-minute grid. Width normalization uses the indicated T per row for pooled width and each key’s T for mean and median.")
show([r for r in read("sampled-coverage",hours=8,p=10) if r["variant"] in ("base","m30") and r["method"] in ages],"L minutes N T method accept reject abstain settled_T width_mean width_median width_weighted")
source("sampled-accuracy","Forced estimates against paired sampled labels. Each prediction uses the entire primary panel. Errors are absolute share differences. [Per-key estimates](../../results/tables/sampled-estimates.csv) use variant=base and hours=8.")
show(primary("accuracy"),"L estimate accept reject false_accept false_accept_T false_reject false_reject_T mean_abs_share_error median_abs_share_error weighted_abs_share_error")

add('<a id="prices"></a>')
add("## §5 · Incremental padded bytes")
source("cost-frontier","Base only. Layout totals in [cost-layouts.csv](../../results/tables/cost-layouts.csv) filter by the same batch and field. Cost order is fixed/rank/bitmap/index/adaptive. Stock has only a zero fixed charge. Counts compare the panel-selected charge for each group with the panel-selected exact scheme. Prices exclude shared stocks. Each batch horizon covers the same N histories.")
layouts=defaultdict(list)
for r in read("cost-layouts",variant="base"):
    layouts[r["batch"],r["field"]].append(r)
front = list(read("cost-frontier",variant="base"))
table("L-front/layouts batch field layout-bytes selected bytes median settled covered_T nondominated cheaper/equal/dearer", (
    [join(r["L"],limits(ll)),r["batch"],r["field"],join(*(l["bytes"] for l in ll)),r["mode"],r["bytes"],r["median_bytes"],r["settled"],r["covered_T"],r["nondominated"],fields(r,"cheaper equal dearer")]
    for r in front for ll in [layouts[r["batch"],r["field"]]]))
for r in front:
    ll=layouts[r["batch"],r["field"]]
    assert [x["layout"] for x in ll]==(["fixed"] if r["field"]=="stock" else ["fixed","rank","bitmap","index","adaptive"])
    pick = min(ll,key=lambda x:int(x["bytes"]))
    assert pick["bytes"]==r["bytes"] and (pick["layout"]==r["mode"] or r["field"]=="stock")
    assert r["settled"]==by[r["field"]]["settled"] and r["covered_T"]==by[r["field"]]["settled_T"]
source("cost-reversals","Base pairs. Differences are first minus second in bytes. Rows below have a strict aggregate or group reversal, or compare flag with exact. Changed includes ties.")
rev = list(read("cost-reversals",variant="base"))
comp = list(read("cost-comparisons",variant="base"))
add(f"L{limits(rev)} · {total(rev,'reversed')}/{len(rev)} strict aggregate reversals, {total(rev,'order_changed')}/{len(rev)} aggregate switches including ties. [cost-comparisons.csv](../../results/tables/cost-comparisons.csv) L{limits(comp)} · {total(comp,'strict_majority_opposes')}/{len(comp)} strict majority oppositions across both batches.")
show([r for r in rev if int(r["reversed"]) or int(r["groups_reversed"]) or (r["first"],r["second"])==("flag","exact")],"L first second whole_delta daily_delta groups_reversed groups_changed")
source("cost-vs-fixed","Selected exact against fixed flag. [cost-keys.csv](../../results/tables/cost-keys.csv) gives key-level prices filtered by variant, batch and field.")
show([r for r in read("cost-vs-fixed",variant="base",field="exact",other_fixed="flag") if any(f["batch"]==r["batch"] and f["field"]=="exact" and f["mode"]==r["layout"] for f in front)],"L batch layout delta_bytes cheaper equal dearer")
source("cost-menu","Closed-cohort answers, totals and dense histogram.")
show(read("cost-menu"),"L field groups bytes median_bytes")
source("cost-ages","Age counts by cadence and batch.")
show(read("cost-ages"),"L variant batch field groups bytes median_bytes")

add('<a id="subsets"></a>')
add("## §6 · Distance, overlap and joint gains")
source("sampled-subsets","Within-subset denominators. The 8–12 interval includes both endpoints. Overlap groups split T or positive P at one half. Distance bins are absolute pp from 10%, inclusive on finite right edges.")
show(primary("subsets"),"L subset N operators T gain gain_operators gain_T gain_pp gain_weighted_pp accept reject")
source("sampled-gains","Flag versus stock by paired class and distance. Cell fractions condition on the class and band. Class and full fractions divide the same numerator by the class total and N, respectively.")
show(primary("gains",method="flag"),"L direction band class_N cell_N cell_T gain gain_T cell_fraction class_fraction full_fraction")
dircols = "L method reference direction band class_N class_T cell_N cell_T gain gain_T loss loss_T"
save("directions.csv",dircols,([r[k] for k in dircols.split()] for r in primary("gains")))
add("[Gains and losses by direction](directions.csv) uses sampled-gains.csv at the primary setting for every report. For each paired class the all row and the four bins give overlapping summaries. Each bin has its own denominator.")
source("sampled-ranks","Sharp one- and three-bit comparisons on all and high-overlap keys. Lead compares with the strongest alternative in that field’s own budget.")
show([r for r in primary("ranks") if r["subset"] in ("all","high_overlap") and r["method"] in adj],"L subset N T budget method settled settled_T lead_pp")
source("sampled-criteria",f"L{base['L']} · [sampled-overlap.csv](../../results/tables/sampled-overlap.csv) has key-level masses for the primary filter. Upper and lower changes here sum over all eligible keys.")
table("measure ticks denominator fraction",([k,base[k],inputs["totals"]["P"] if k=="overlap_P" else T,base[k+"_fraction"]] for k in ["lower_change","upper_change","mixed_T","overlap_T","overlap_P"]))
gain = primary("attribution")
joint = primary("joint")
inter = primary("intersections",direction="all")
assert len(joint)==36 and total(joint,"keys")==len(gain)==int(base["gain"])
assert total(joint,"cell_T")==total(gain,"T")==int(base["gain_T"])
assert total(gain,"D")==int(inter[0]["D"])
source("sampled-intersections",f"Direction=all. Full denominators N and T. Within-gain denominators are {base['gain']} keys, {base['gain_ops']} operators and {base['gain_T']} ticks. Masks retain or remove demanding increments.")
show(inter,"L intersection keys cell_ops cell_T fraction weighted within_gain within_gain_T")
source("sampled-attribution",f"L{limits(gain)} · D is directional endpoint movement for newly settled keys only. Each split is calculated separately. Positive denotes a positive turnover flag, both denotes both stock directions, slack denotes positive exact local width and demand denotes demanding windows. Complement and included mass sum to D. The source also carries W, local W and paired distance for each gain.")
table("property included excluded D included/D", ([k,inter[0][k+"_D"],inter[0]["other_"+k+"_D"],inter[0]["D"],inter[0][k+"_fraction"]] for k in ["positive","both","slack","demand"]))
source("sampled-joint",f"L{limits(joint)} · all {len(joint)} cells. The {sum(int(r['keys'])==0 for r in joint)} unlisted cells have zero members, zero mass and undefined pooled widths. W/T and local W/T below use the cell’s T. Local W uses demanding windows with positive directional contribution. The last columns split each normalized width at 4 pp.")
table("L direction suffices flag-block exact-block keys ops T W/T local-W/T W<4/≥4 local<4/≥4", (
    [r["L"],r["direction"],r["demand_suffices"],r["flag_block"],r["exact_block"],r["keys"],r["cell_ops"],r["cell_T"],r["W_weighted"],r["local_W_weighted"],fields(r,"W_lt4 W_ge4"),fields(r,"local_W_lt4 local_W_ge4")] for r in joint if int(r["keys"])))
for r in joint:
    bucket=[g for g in gain if g["paired"]==r["direction"] and all(g[k]==r[k] for k in ("flag_block","exact_block","demand_suffices"))]
    assert len(bucket)==int(r["keys"]) and total(bucket,"T")==int(r["cell_T"])
    if bucket:
        assert all(total(bucket,k)==int(r[k]) for k in ("W","local_W"))
    else:
        assert r["W_weighted"]==r["local_W_weighted"]==""

add('<a id="witnesses"></a>')
add("### Exact endpoint witnesses")
source("sampled-endpoints","Signed distances use 100 × endpoint/T − 10. Severe requires lower ≤8% and upper >12%. [Witness map](witnesses.csv) joins every primary exact abstention to the matching decompressed line in [run/records.jsonl.gz](../../results/run/records.jsonl.gz). The archive stores witness run counts and endpoint excess by horizon.")
ends = primary("endpoints")
records = {}
with gzip.open(ROOT/"run/records.jsonl.gz","rt",encoding="utf-8") as f:
    for n, line in enumerate(f, 1):
        rec = json.loads(line)
        if rec["variant"]=="base":
            records[rec["key"]]=(n,rec["witness"])
assert len(records)==N and len(ends)==int(base["unresolved"]) and total(ends,"width")==int(base["W_abstain"])
def witnesses():
    for r in ends:
        n, w = records[r["key"]]
        assert r["youngest"]=="accept" and r["oldest"]=="reject"
        assert int(r["exact_L"])*100<=int(r["T"])*10<int(r["exact_U"])*100
        assert (100*int(r["exact_L"])<=8*int(r["T"]) and 100*int(r["exact_U"])>12*int(r["T"])) == (r["severe_8_12"]=="True")
        for endpoint, side, order in [("lower","L","young"),("upper","U","old")]:
            assert w[endpoint]["excess"]["8"]==int(r["exact_"+side])
            assert w[endpoint]["runs"]==int(r["witness_runs_"+order])
        yield [r["L"],n]+[r[k] for k in wcols.split()]
wcols="T P paired exact_L exact_U youngest oldest lower_pp upper_pp width severe_8_12 witness_runs_young witness_runs_old"
save("witnesses.csv","endpoint_L record_L "+wcols,witnesses())
assert len([r for r in ends if r["severe_8_12"]=="True"])==int(base["severe"])
source("sampled-criteria","Primary denominators for exact abstention and severe endpoint separation. The two ceilings are fractions of keys and exposure, respectively.")
show([base],"L N T unresolved unresolved_ops unresolved_T severe severe_ops severe_T ceiling ceiling_T")
add("The following values use sampled-criteria.csv L2 and the full exposure denominator, including conclusive histories. W_abstain restricts only the numerator. Gaps are measured over exact abstentions.")
show([base],"L W W_abstain W_fraction W_abstain_fraction below_threshold_pp above_threshold_pp")
table("endpoints-L subset n T paired-A/R lower-pp-min/max upper-pp-min/max width-ticks",(
    [limits(ends),key,len(rows),total(rows,"T"),join(*(sum(r["paired"]==d for r in rows) for d in ("accept","reject"))),
     *(join(min(float(r[k]) for r in rows),max(float(r[k]) for r in rows)) for k in ("lower_pp","upper_pp")),total(rows,"width")]
     for key in ("all","severe","other") for rows in [[r for r in ends if key=="all" or (r["severe_8_12"]=="True")== (key=="severe")]]))

add('<a id="timing"></a>')
add("## §7 · Menu and timing")
source("sampled-coverage","Base at all fifteen menu settings. Counts are settlements. Last columns use [sampled-gains.csv](../../results/tables/sampled-gains.csv), method=flag, band=all, distance_from=p. The key-level sources are [sampled-menu.csv](../../results/tables/sampled-menu.csv) plus the primary sampled-decisions.csv rows.")
menu=defaultdict(dict)
for r in read("sampled-coverage",variant="base"):
    menu[int(r["hours"]),int(r["p"])][r["method"]]=r
gm=defaultdict(dict)
for r in read("sampled-gains",variant="base",method="flag",band="all"):
    if r["distance_from"]==r["p"]:
        gm[int(r["hours"]),int(r["p"])][r["direction"]]=r
assert len(menu)==len(gm)==15
table("L-coverage h p paired-A/R stock flag flag-block exact exact-block new-A/R L-gains",(
    [limits(list(m.values())),h,p,fields(m["paired"],"accept reject"),*(m[f]["settled"] for f in ("stock","flag","flag_block","exact","exact_block")),join(g["accept"]["gain"],g["reject"]["gain"]),join(g["accept"]["L"],g["reject"]["L"])]
    for (h,p),m in sorted(menu.items()) for g in [gm[h,p]]))
source("sampled-crossings","[All crossing histograms](crossings.csv) give counts in menu order 2, 4, 8, 12, 24 hours, none and undefined for each threshold and field. Each distribution sums to N. B is a lower limit. Below, p=10%.")
cross=defaultdict(list)
for r in read("sampled-crossings"):
    cross[r["p"],r["field"]].append(r)
ticks=["2","4","8","12","24","none","undefined"]
def counts(rr,k):
    b=Counter(r[k] for r in rr)
    assert sum(b.values())==N and set(b)<=set(ticks)
    return [b[x] for x in ticks]
ck="paired first_feasible first_guaranteed block_lower_limit".split()
assert len(cross)==27
save("crossings.csv","first_L last_L p field measure N h2 h4 h8 h12 h24 none undefined",(
    [rr[0]["L"],rr[-1]["L"],p,f,k,N,*counts(rr,k)] for (p,f),rr in cross.items() for k in ck))
table("L-range field paired feasible guaranteed block-limit",([limits(rr),f,*(join(*counts(rr,k)) for k in ck)] for (p,f),rr in cross.items() if p=="10"))
source("time-summary","Base, midnight at 5, 30 and 60 minutes, and shift (+7.5 minutes at 15-minute cadence). Signed errors subtract continuous from sampled totals. Absolute errors sum absolute key errors. [time-errors.csv](../../results/tables/time-errors.csv) gives the key-level deviations.")
ts=list(read("time-summary"))
show(ts,"L variant keys defined rows invisible invisible_unit_h signed_unit_h abs_unit_h signed_excess_unit_h abs_excess_unit_h mean_abs_share_pp max_abs_share_pp aggregate_share_difference_pp")
source("continuous-fidelity","Rows shown include every nonzero disagreement plus stock, flag, exact and paired on every grid. [All rules by grid](fidelity.csv) includes zero counts, continuous exposure shares and both disagreement directions, with L locators.")
fid=list(read("continuous-fidelity"))
fc="L variant method continuous_groups eligible lost covered abstained false_accept false_reject false_accept_unit_h false_reject_unit_h continuous_fraction exposure_fraction"
save("fidelity.csv",fc,([r[k] for k in fc.split()] for r in fid))
show([r for r in fid if r["method"] in ("stock","flag","exact","paired") or int(r["false_accept"])+int(r["false_reject"])],"L variant method continuous_groups lost covered abstained false_accept false_reject false_accept_unit_h false_reject_unit_h")
source("benefit-transfer","Right and wrong use continuous paired answers. Direction columns give right/wrong counts, then masses in continuous unit-hours. Balance uses the grid’s eligible N and corresponding continuous exposure. Rows with zero selected have undefined wrong fraction.")
bt=defaultdict(dict)
for r in read("benefit-transfer"):
    bt[r["variant"],r["group"]][r["direction"]]=r
table("L variant group eligible selected A-right/wrong R-right/wrong A-hours-right/wrong R-hours-right/wrong balance exposure-balance",(
    [limits(list(g.values())),v,k,g["all"]["eligible"],g["all"]["selected"],*(fields(g[d],cols) for cols in ("right wrong","right_unit_h wrong_unit_h") for d in ("accept","reject")),g["all"]["balance"],g["all"]["exposure_balance"]] for (v,k),g in bt.items()))
source("gain-membership","Membership transitions versus base paired with [paired-transitions.csv](../../results/tables/paired-transitions.csv), method=paired, on the retained intersection. Undefined counts include either side.")
mb=defaultdict(dict)
pt=defaultdict(dict)
for r in read("gain-membership"):
    mb[r["variant"]][r["original"],r["current"]]=r
for r in read("paired-transitions",method="paired"):
    pt[r["variant"]][r["original"],r["current"]]=r
table("L-membership variant gain→gain lost added undefined L-paired A→R R→A", (
    [limits(list(g.values())),v,g["gain","gain"]["groups"],g["gain","no_gain"]["groups"],g["no_gain","gain"]["groups"],sum(int(r["groups"]) for k,r in g.items() if "undefined" in k),limits(list(pt[v].values())),pt[v]["accept","reject"]["keys"],pt[v]["reject","accept"]["keys"]] for v,g in mb.items()))

add('<a id="support"></a>')
add("### Support and matched weights")
source("sampled-relaxed","Base versus relaxed year-end support. Same keys, T and paired outcomes. The panel byte totals and L locators at right use cost-frontier.csv, variant=relaxed, in whole/daily order. [relaxed-tails.csv](../../results/tables/relaxed-tails.csv) gives key-level tail masses.")
rel=defaultdict(list)
costrel=defaultdict(list)
for r in read("sampled-relaxed"):
    rel[r["method"]].append(r)
for r in read("cost-frontier",variant="relaxed"):
    costrel[r["field"]].append(r)
table("L-range field M extra-M Δwidth changed-width changed-label changed-gain relaxed-bytes L-frontier",(
    [limits(rows),f,total(rows,"original_M"),total(rows,"relaxed_M")-total(rows,"original_M"),total(rows,"width_change"),sum(int(r["width_change"])!=0 for r in rows),sum(r["original"]!=r["relaxed"] for r in rows),sum(r["stock_gain_before"]!=r["stock_gain_after"] for r in rows),join(*(r["bytes"] for r in costrel[f])),join(*(r["L"] for r in costrel[f]))] for f in ("stock","flag","exact") for rows in [rel[f]]))
source("matched-rates","[Matched flag versus stock](matched.csv) gives the original and replayed net gains in the intersection under equal, original T, original C and current T weights. Each row carries both the retained and full denominator, contributions and [eligibility.csv](../../results/tables/eligibility.csv) locators. Operator deletions use the anonymous criteria line as their locator. No pooled targets in matched comparisons.")
el=defaultdict(dict)
for r in read("eligibility"):
    el[r["variant"]][r["cohort"]]=r
def variant(v):
    return "omission-L"+c[v]["L"] if v.startswith("without_") else v
mcol="weight denominator gained lost old_net new_net whole_denominator net_contribution"
def matched():
    for r in read("matched-rates",method="flag"):
        v=r["variant"]
        assert v!="pooled" and r["reference"]=="stock"
        g=el[v]
        assert set(g)=={"retained","lost","new","neither"}
        yield [r["L"],c[v]["L"],limits(list(g.values())),variant(v),*(g[k]["n"] for k in ("retained","lost","new","neither")),*(r[k] for k in mcol.split())]
save("matched.csv","matched_L criteria_L eligibility_L variant retained lost_keys new_keys neither "+mcol,matched())

add('<a id="controls"></a>')
add("## §8 · Input controls and replays")
add("JSON locators below refer to [run/inputs.json](../../results/run/inputs.json). Counts before exclusions use selected, attributable reports. Dates use signed milliseconds since the beginning of 2024. Missing, nonpositive and blank keys in scan apply to the entire source. Identity checks use the selected panel. Motive categories use raw numeric codes.")
def scalars(name, data):
    values=[(k,v) for k,v in data.items() if type(v) in (int,float)]
    return [name,", ".join(f"{k}={v}" for k,v in values)]
scan=inputs["scan"]
assert scan["metadata_rows"]==scan["scanned"] and scan["selected_attributable"]==inputs["raw_rows"]==inputs["totals"]["rows"]+inputs["invalid"]["union"]["rows"]
add(f"scan.sha256 = `{scan['sha256']}`. scan.columns.motive = `{scan['columns']['motive']}`.")
table("JSON-path fields",[
    scalars("scan",{k:scan[k] for k in ("scanned","metadata_rows","missing_group","nonpositive_group","empty_agent","missing_id","selected_rows","selected_attributable","selected_empty_agent","selected_missing_id")}),
    scalars("root",inputs),*(scalars(k,inputs[k]) for k in ("identity","missing","totals","clock","population","repeats","orders")),
    *(scalars("raw_clock."+k,d) for k,d in inputs["raw_clock"].items())])
add("invalid.* includes overlapping reasons and the union. Affected keys and operators count positive row counts in by_key.*.invalid and by_operator.*.invalid. Max is the largest invalid-row count for any one operator.")
def invalid_rows():
    for k,r in inputs["invalid"].items():
        groups=[[q["invalid"][k]["rows"] for q in inputs[s].values()] for s in ("by_key","by_operator")]
        assert all(sum(group)==r["rows"] for group in groups)
        yield [k,r["rows"],*(sum(x>0 for x in group) for group in groups),max(groups[1]),r["usable_w"],r["calculable"],r["signed_ms"],r["absolute_ms"]]
table("invalid rows keys operators max usable-w calculable signed-ms absolute-ms",invalid_rows())
add("Exposure cells use all valid reports, including invisible episodes. Orders and repetition categories can overlap. Counts for type and motive before exclusion use raw_type and raw_motive. No raw code is assigned a meaning here.")
def cells():
    for k in ("totals","invisible","type","motive","population","orders","repeats"):
        rr={None:inputs[k]} if k in ("totals","invisible") else inputs[k]
        for field,x in rr.items():
            if not isinstance(x,dict):
                continue
            raw=inputs["raw_"+k].get(field,0) if k in ("type","motive") else None
            yield [k+("."+field if field else ""),raw,x.get("clusters"),*(x[i] for i in ("rows","w","T","P","C","E"))]
table("JSON-path raw-rows clusters rows w T P C E",cells())
add(f"[run/treatments.json](../../results/run/treatments.json) · {dels['candidates']} window candidates, {len(dels['no_known_order'])} keys without a known order. Window index is zero-based in greedy order. End is exclusive. clipped_C uses intersections and whole.C uses full rows.")
table("windows[] start end clipped_C whole.rows whole.C whole.T whole.P",([i,r["start"],r["end_exclusive"],r["clipped_C"],*(r["whole"][k] for k in ("rows","C","T","P"))] for i,r in enumerate(dels["windows"])))
add("Removal masses from treatments.json → removed[variant], at original cadence. Eligibility uses retained/lost/new/neither in [eligibility.csv](../../results/tables/eligibility.csv).")
table("variant rows T P C E L-eligibility retained/lost/new/neither",(
    [v,*(r[k] for k in ("rows","T","P","C","E")),limits(list(el[v].values())),join(*(el[v][k]["n"] for k in ("retained","lost","new","neither")))] for v,r in dels["removed"].items()))
add('<a id="replays"></a>')
add("### Replay denominators and changes")
source("sampled-criteria","Each line has its own N, operator count and T. New A/R gives new flag decisions over stock. Demand uses demanding contributions alone. Removed counts decisions after removing those contributions. The final two column pairs count unresolved and severe keys with the corresponding exposure fraction in percent.")
replays = [r for r in criteria if r["unit"]=="key" and not r["variant"].startswith("without_")]
table("L variant N ops T stock/flag new-A/R gain-pp/T-pp demand/ops removed unresolved/T-% severe/T-%",(
    [r["L"],r["variant"],r["N"],r["operators"],r["T"],fields(r,"stock flag"),fields(r,"new_accept new_reject"),fields(r,"gain_pp gain_weighted_pp"),fields(r,"demand demand_ops"),r["removed"],fields(r,"unresolved unresolved_weighted_pp"),fields(r,"severe severe_weighted_pp")] for r in replays))
source("sampled-changes","Criteria toggles and changes to the all-key sharp flag and square-root rankings or 5 pp margins. See the same file under family=pair, subset or field for every changed comparison. [Replay totals](replays.csv) supplies exact numerators and operator breadth including anonymous deletions. [sampled-other-grids.csv](../../results/tables/sampled-other-grids.csv) covers m5 and m60, sampled-decisions.csv the other explicit per-key variants. Leave-one-operator-out results reuse base rows after removal.")
changes = [r for r in read("sampled-changes") if r["family"]=="criterion" or (r["family"]=="field" and r["setting"] in ("all|flag","all|sqrt"))]
show([dict(r,variant=variant(r["variant"])) for r in changes],"L variant setting measure base current")
rc="minutes unit N T operators paired_accept paired_reject certificate_errors stock flag new_accept new_reject gain gain_T gain_ops demand demand_T demand_ops removed removed_T removed_ops unresolved unresolved_T unresolved_ops severe severe_T severe_ops"
save("replays.csv","criteria_L variant "+rc,([r["L"],variant(r["variant"]),*(r[k] for k in rc.split())] for r in criteria))
for r in criteria:
    assert int(r["new_accept"])+int(r["new_reject"])==int(r["gain"])
    assert int(r["paired_accept"])+int(r["paired_reject"])==int(r["N"])
    if r["variant"] in dels["removed"]:
        assert int(r["T"])+dels["removed"][r["variant"]]["T"]==T

add('<a id="operators"></a>')
add("### Operator deletions and pooled targets")
source("sampled-operator-ranges","Each trial removes one operator. Source rows include all ties. Ranges here omit the operator codes. Values ending in pp use percentage points. The remaining rows give counts and mass.")
show([r for r in read("sampled-operator-ranges") if r["measure"] in "N T operators paired_accept paired_reject gain_pp gain_weighted_pp demand_pp demand_ops unresolved_pp unresolved_weighted_pp unresolved_ops severe_pp severe_weighted_pp severe_ops".split()],"L measure trials defined base minimum maximum")
source("sampled-operator-summary","One target per operator. The summed calculation adds within-key bounds before applying the threshold. The pooled calculation re-encodes the combined history. [Operator transitions](../../results/tables/sampled-operator-changes.csv) use method, sum_label and pooled_label. [Operator cases](../../results/tables/sampled-operator-cases.csv) use the same method names.")
show(read("sampled-operator-summary"),"L method N T sum_settled pooled_settled sum_only pooled_only sum_only_T pooled_only_T")
add("Pooled target in sampled-criteria.csv")
show([c["pooled"]],"L N T paired_accept paired_reject stock flag gain gain_T demand unresolved unresolved_T severe severe_T")
(OUT/"index.md").write_text("".join(lines),encoding="utf-8")
