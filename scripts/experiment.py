"""A/B experiment sample-size calculator and evaluator. Standard library only."""
import argparse
import json
import math
import sys


def _norm_cdf(z):
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def _norm_ppf(p):
    # Peter John Acklam's rational approximation (error < 1.15e-9 on (0,1)).
    if not (0.0 < p < 1.0):
        raise ValueError("Probability must be strictly between 0 and 1")
    a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02,
          1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00]
    b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02,
          6.680131188771972e+01, -1.328068155288572e+01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00,
         -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00,
         3.754408661907416e+00]
    plow, phigh = 0.02425, 1.0 - 0.02425
    if p < plow:
        q = math.sqrt(-2.0 * math.log(p))
        return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1.0)
    if p > phigh:
        q = math.sqrt(-2.0 * math.log(1.0 - p))
        return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1.0)
    q = p - 0.5
    r = q * q
    return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q / (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1.0)


def _log_comb(n, k):
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)


def _fisher_two_sided(a, b, c, d):
    # Exact two-sided p-value for 2x2 table [[a, b], [c, d]]
    r1, r2 = a + b, c + d
    c1, n = a + c, a + b + c + d
    lo, hi = max(0, c1 - r2), min(r1, c1)
    denom = _log_comb(n, c1)
    p_obs = math.exp(_log_comb(r1, a) + _log_comb(r2, c1 - a) - denom)
    tol = 1e-12
    total = 0.0
    for k in range(lo, hi + 1):
        pk = math.exp(_log_comb(r1, k) + _log_comb(r2, c1 - k) - denom)
        if pk <= p_obs + tol:
            total += pk
    return min(1.0, total)


def _wilson_ci(c, n, z):
    p = c / n
    denom = 1.0 + (z * z) / n
    center = (p + (z * z) / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)) / denom
    return max(0.0, center - half), min(1.0, center + half)


def calc_sample_size(p0, mde_abs, alpha=0.05, power=0.80, daily_traffic=None):
    if not (0.0 < p0 < 1.0):
        raise ValueError("baseline rate must be between 0 and 1 (exclusive)")
    if not (0.0 < alpha < 0.5) or not (0.5 < power < 1.0):
        raise ValueError("alpha must be in (0, 0.5) and power in (0.5, 1)")
    p1 = p0 + mde_abs
    if mde_abs <= 0 or p1 >= 1.0:
        raise ValueError("Minimum detectable effect must yield 0 < baseline + mde < 1")
    z_alpha = _norm_ppf(1.0 - alpha / 2.0)
    z_beta = _norm_ppf(power)
    p_bar = 0.5 * (p0 + p1)
    num = (z_alpha * math.sqrt(2.0 * p_bar * (1.0 - p_bar)) +
           z_beta * math.sqrt(p0 * (1.0 - p0) + p1 * (1.0 - p1))) ** 2
    per_variant = int(math.ceil(num / ((p1 - p0) ** 2)))
    total = per_variant * 2
    out = {
        "baseline_rate": round(p0, 6),
        "target_rate": round(p1, 6),
        "mde_abs_pp": round(mde_abs * 100.0, 3),
        "mde_rel_pct": round((mde_abs / p0) * 100.0, 2),
        "alpha": alpha,
        "power": power,
        "sample_per_variant": per_variant,
        "total_sample": total,
    }
    if daily_traffic is not None:
        if daily_traffic <= 0:
            raise ValueError("daily_traffic must be positive")
        days = int(math.ceil(total / daily_traffic))
        out["estimated_days"] = days
        if days > 90:
            out["feasibility_warning"] = "low_traffic_over_90_days_consider_bigger_change_or_upstream_metric"
    return out


def evaluate_ab(n0, c0, n1, c1, alpha=0.05, min_sample=0, split_ratio=0.5,
                guardrail_a=None, guardrail_b=None):
    for label, val in (("n0", n0), ("c0", c0), ("n1", n1), ("c1", c1)):
        if type(val) is not int or val < 0:
            raise ValueError(f"Expected nonnegative integer for {label}")
    if n0 == 0 or n1 == 0 or c0 > n0 or c1 > n1:
        raise ValueError("Require n > 0 and 0 <= conversions <= n for both variants")
    if not (0.0 < alpha < 0.5) or not (0.0 < split_ratio < 1.0):
        raise ValueError("Invalid alpha or split_ratio")

    p0, p1 = c0 / n0, c1 / n1
    diff = p1 - p0
    rel = ((p1 - p0) / p0) * 100.0 if p0 > 0 else None

    # Sample Ratio Mismatch (chi-square, 1 df)
    total_n = n0 + n1
    exp0, exp1 = total_n * split_ratio, total_n * (1.0 - split_ratio)
    chi2_srm = ((n0 - exp0) ** 2) / exp0 + ((n1 - exp1) ** 2) / exp1
    p_srm = 2.0 * (1.0 - _norm_cdf(math.sqrt(chi2_srm)))
    srm_flag = p_srm < 0.001

    # Pooled expected cell counts determine z-test vs Fisher exact
    pooled = (c0 + c1) / total_n
    expected_cells = [n0 * pooled, n0 * (1.0 - pooled), n1 * pooled, n1 * (1.0 - pooled)]
    if min(expected_cells) < 5.0:
        method = "fisher_exact"
        p_val = _fisher_two_sided(c0, n0 - c0, c1, n1 - c1)
        z_stat = None
    else:
        method = "two_proportion_z"
        se_pool = math.sqrt(pooled * (1.0 - pooled) * (1.0 / n0 + 1.0 / n1))
        z_stat = 0.0 if se_pool == 0 else diff / se_pool
        p_val = 2.0 * (1.0 - _norm_cdf(abs(z_stat)))

    # Newcombe 95% (or 1-alpha) CI for p1 - p0 from Wilson intervals
    z_ci = _norm_ppf(1.0 - alpha / 2.0)
    l0, u0 = _wilson_ci(c0, n0, z_ci)
    l1, u1 = _wilson_ci(c1, n1, z_ci)
    ci_lo = diff - math.sqrt((p1 - l1) ** 2 + (u0 - p0) ** 2)
    ci_hi = diff + math.sqrt((u1 - p1) ** 2 + (p0 - l0) ** 2)

    warnings = []
    if srm_flag:
        warnings.append("sample_ratio_mismatch")
    if min(n0, n1) < min_sample:
        warnings.append("below_min_sample")
    guardrail_breach = False
    if guardrail_a is not None and guardrail_b is not None:
        if guardrail_b < guardrail_a:
            warnings.append("guardrail_regressed")
            guardrail_breach = True

    if srm_flag:
        verdict = "srm_warning_do_not_trust"
    elif min(n0, n1) < min_sample:
        verdict = "underpowered_keep_running"
    elif p_val < alpha and diff > 0 and not guardrail_breach:
        verdict = "variant_winner"
    elif p_val < alpha and diff > 0 and guardrail_breach:
        verdict = "lift_with_guardrail_breach"
    elif p_val < alpha and diff < 0:
        verdict = "variant_loser"
    else:
        verdict = "inconclusive"

    return {
        "control": {"n": n0, "conversions": c0, "rate": round(p0, 6)},
        "variant": {"n": n1, "conversions": c1, "rate": round(p1, 6)},
        "lift_abs_pp": round(diff * 100.0, 3),
        "lift_rel_pct": None if rel is None else round(rel, 2),
        "ci_abs_pp": [round(ci_lo * 100.0, 3), round(ci_hi * 100.0, 3)],
        "method": method,
        "z_stat": None if z_stat is None else round(z_stat, 4),
        "p_value": round(p_val, 6),
        "alpha": alpha,
        "srm_p_value": round(p_srm, 6),
        "warnings": warnings,
        "verdict": verdict,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ss = sub.add_parser("sample-size", help="Calculate required sample size per variant")
    p_ss.add_argument("--baseline", type=float, required=True, help="Control conversion rate (0..1, e.g. 0.04)")
    grp = p_ss.add_mutually_exclusive_group(required=True)
    grp.add_argument("--mde-rel", type=float, help="Relative MDE (e.g. 0.25 for +25%%)")
    grp.add_argument("--mde-abs", type=float, help="Absolute MDE (e.g. 0.01 for +1pp)")
    p_ss.add_argument("--alpha", type=float, default=0.05)
    p_ss.add_argument("--power", type=float, default=0.80)
    p_ss.add_argument("--daily-traffic", type=float, help="Combined daily eligible visitors across both variants")

    p_ev = sub.add_parser("evaluate", help="Evaluate an A/B test result")
    p_ev.add_argument("--control-n", type=int, required=True)
    p_ev.add_argument("--control-c", type=int, required=True)
    p_ev.add_argument("--variant-n", type=int, required=True)
    p_ev.add_argument("--variant-c", type=int, required=True)
    p_ev.add_argument("--alpha", type=float, default=0.05)
    p_ev.add_argument("--min-sample", type=int, default=0)
    p_ev.add_argument("--split", type=float, default=0.5, help="Expected control traffic share")
    p_ev.add_argument("--guardrail-control", type=float)
    p_ev.add_argument("--guardrail-variant", type=float)

    args = parser.parse_args()
    try:
        if args.cmd == "sample-size":
            mde_abs = args.mde_abs if args.mde_abs is not None else args.baseline * args.mde_rel
            res = calc_sample_size(args.baseline, mde_abs, args.alpha, args.power, args.daily_traffic)
        else:
            res = evaluate_ab(args.control_n, args.control_c, args.variant_n, args.variant_c,
                              args.alpha, args.min_sample, args.split,
                              args.guardrail_control, args.guardrail_variant)
        print(json.dumps(res, indent=2))
    except ValueError as err:
        sys.exit("Experiment error: " + str(err))


if __name__ == "__main__":
    main()
