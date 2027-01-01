"""Statistical helper functions (numpy / scipy only)."""
import numpy as np
from scipy import stats
from scipy.stats import norm


def two_prop_test(x1, n1, x2, n2, alpha=0.05):
    """Two-sided two-proportion z-test (pooled SE) with unpooled CI for the difference.
    Group 1 = treatment, group 2 = control."""
    p1, p2 = x1 / n1, x2 / n2
    diff = p1 - p2
    pooled = (x1 + x2) / (n1 + n2)
    se_pool = np.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
    z = diff / se_pool if se_pool > 0 else 0.0
    p_val = 2 * norm.sf(abs(z))
    se = np.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    zc = norm.ppf(1 - alpha / 2)
    out = {"p_treat": p1, "p_ctrl": p2, "diff": diff, "z": z, "p_value": p_val,
           "diff_ci_low": diff - zc * se, "diff_ci_high": diff + zc * se,
           "rel_lift": diff / p2 if p2 > 0 else np.nan}
    if x1 > 0 and x2 > 0:
        se_log = np.sqrt((1 - p1) / x1 + (1 - p2) / x2)
        rr = p1 / p2
        out.update({"risk_ratio": rr,
                    "rel_lift_ci_low": rr * np.exp(-zc * se_log) - 1,
                    "rel_lift_ci_high": rr * np.exp(zc * se_log) - 1})
    else:
        out.update({"risk_ratio": np.nan, "rel_lift_ci_low": np.nan, "rel_lift_ci_high": np.nan})
    return out


def wilson_ci(x, n, alpha=0.05):
    z = norm.ppf(1 - alpha / 2)
    p = x / n
    denom = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return centre - half, centre + half


def cohens_h(p1, p2):
    return 2 * np.arcsin(np.sqrt(p1)) - 2 * np.arcsin(np.sqrt(p2))


def sample_size_per_group(p_base, mde_abs, alpha=0.05, power=0.8):
    """Per-group n to detect an absolute uplift `mde_abs` over baseline (equal allocation)."""
    p2 = p_base + mde_abs
    za, zb = norm.ppf(1 - alpha / 2), norm.ppf(power)
    pbar = (p_base + p2) / 2
    num = (za * np.sqrt(2 * pbar * (1 - pbar)) + zb * np.sqrt(p_base * (1 - p_base) + p2 * (1 - p2))) ** 2
    return int(np.ceil(num / mde_abs**2))


def min_detectable_effect(n1, n2, p_base, alpha=0.05, power=0.8):
    """Approximate absolute MDE given group sizes (normal approximation)."""
    za, zb = norm.ppf(1 - alpha / 2), norm.ppf(power)
    return (za + zb) * np.sqrt(p_base * (1 - p_base) * (1 / n1 + 1 / n2))


def achieved_power(p1, n1, p2, n2, alpha=0.05):
    se = np.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    return float(norm.cdf(abs(p1 - p2) / se - norm.ppf(1 - alpha / 2)))


def bayesian_ab(x1, n1, x2, n2, draws=200_000, seed=42):
    """Beta(1,1) priors -> posterior of each rate, P(treatment > control), lift credible interval."""
    rng = np.random.default_rng(seed)
    a = rng.beta(1 + x1, 1 + n1 - x1, draws)
    b = rng.beta(1 + x2, 1 + n2 - x2, draws)
    lift = a / b - 1
    return {"prob_treat_better": float((a > b).mean()),
            "expected_rel_lift": float(lift.mean()),
            "lift_cred_low": float(np.percentile(lift, 2.5)),
            "lift_cred_high": float(np.percentile(lift, 97.5)),
            "samples_treat": a[:5000], "samples_ctrl": b[:5000]}


def holm_adjust(pvals):
    """Holm-Bonferroni adjusted p-values."""
    p = np.asarray(pvals, dtype=float)
    m = len(p)
    order = np.argsort(p)
    adj = np.empty(m)
    running = 0.0
    for rank, idx in enumerate(order):
        running = max(running, (m - rank) * p[idx])
        adj[idx] = min(1.0, running)
    return adj


def logit_fit(X, y, names, max_iter=50, tol=1e-8):
    """Logistic regression via Newton-Raphson/IRLS. Returns (rows, log-likelihood)."""
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    beta = np.zeros(X.shape[1])
    for _ in range(max_iter):
        p = 1 / (1 + np.exp(-(X @ beta)))
        W = p * (1 - p)
        step = np.linalg.solve((X * W[:, None]).T @ X, X.T @ (y - p))
        beta += step
        if np.max(np.abs(step)) < tol:
            break
    p = 1 / (1 + np.exp(-(X @ beta)))
    cov = np.linalg.inv((X * (p * (1 - p))[:, None]).T @ X)
    se = np.sqrt(np.diag(cov))
    z = beta / se
    pv = 2 * norm.sf(np.abs(z))
    ll = float(np.sum(y * np.log(p + 1e-15) + (1 - y) * np.log(1 - p + 1e-15)))
    rows = [{"term": nm, "coef": beta[i], "std_err": se[i], "z": z[i], "p_value": pv[i],
             "odds_ratio": np.exp(beta[i]), "or_ci_low": np.exp(beta[i] - 1.96 * se[i]),
             "or_ci_high": np.exp(beta[i] + 1.96 * se[i])} for i, nm in enumerate(names)]
    return rows, ll, p


def auc_score(y, score):
    """ROC-AUC via rank statistic."""
    y = np.asarray(y)
    ranks = stats.rankdata(score)
    n1 = y.sum()
    n0 = len(y) - n1
    return float((ranks[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))
