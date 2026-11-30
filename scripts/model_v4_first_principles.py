import json
import os
import numpy as np
from scipy.integrate import solve_ivp

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS_DIR = os.path.join(BASE_DIR, "results")
os.makedirs(RESULTS_DIR, exist_ok=True)

FIXED_BIO = {
    "t_half_rtx_days": 21.0,
    "ec50_rtx": 0.30,
    "t_half_ifn_days": 14.0,
    "t_half_fib_days": 14.0,
    "gamma_I": 0.14,
    "gamma_B": 0.10,
    "gamma_N": 0.018,
    "gamma_F": 0.08,
    "K_I": 0.42,
    "K_B": 0.42,
    "K_N": 0.45,
    "K_F": 0.45,
    "b_IB": 0.10,
    "b_IN": 0.06,
    "a_B": 0.07,
    "c_BN": 0.06,
    "c_BI": 0.08,
    "c_NB": 0.015,
    "c_NF": 0.012,
    "r_P": 0.045,
    "d_PI": 0.040,
    "d_PF": 0.025,
    "eps_S": 0.0012,
    "mu_S": 0.0001,
    "k_rtx_B": 0.65,
    "k_ifn_blk": 0.85,
    "k_fib_blk": 0.80,
}

FREE_PARAMS = {
    "a_I": 0.13,
    "a_F_ifn": 0.085,
    "a_F_auto": 0.055,
    "s_mech": 1.00,
}


def hill2(x, K):
    x2 = x * x
    return x2 / (K * K + x2)


def drug_effect(t, dose_days, t_half=21.0, ec50=0.30):
    k_el = np.log(2.0) / t_half
    conc = sum(np.exp(-k_el * (t - d)) for d in dose_days if t >= d)
    return float(conc / (ec50 + conc)) if conc > 0.0 else 0.0


def rhs_v4(t, y, fp, rtx_days=(), ifn_days=(), fib_days=(), freeze_S=False):
    I, B, N, F, P, S = np.maximum(y, 0.0)
    fb = FIXED_BIO
    u_rtx = drug_effect(t, rtx_days, fb["t_half_rtx_days"], fb["ec50_rtx"])
    u_ifn = drug_effect(t, ifn_days, fb["t_half_ifn_days"], 0.30)
    u_fib = drug_effect(t, fib_days, fb["t_half_fib_days"], 0.30)

    drive_I = fp["a_I"] * hill2(I, fb["K_I"]) + fb["b_IB"] * hill2(B, fb["K_B"]) + fb["b_IN"] * hill2(N, fb["K_N"])
    dI = drive_I * (1.0 - fb["k_ifn_blk"] * u_ifn) - fb["gamma_I"] * I

    drive_B = fb["a_B"] * hill2(B, fb["K_B"]) + fb["c_BN"] * hill2(N, fb["K_N"]) + fb["c_BI"] * hill2(I, fb["K_I"])
    dB = drive_B - (fb["gamma_B"] + fb["k_rtx_B"] * u_rtx) * B

    drive_N = fb["c_NB"] * hill2(B, fb["K_B"]) + fb["c_NF"] * hill2(F, fb["K_F"])
    dN = drive_N - fb["gamma_N"] * N

    auto_F = fp["a_F_auto"] * (1.0 + fp["s_mech"] * S) * hill2(F, fb["K_F"])
    dF = (fp["a_F_ifn"] * hill2(I, fb["K_I"]) + auto_F) * (1.0 - fb["k_fib_blk"] * u_fib) - fb["gamma_F"] * F

    cap_P = max(1.0 - S, 0.05)
    dP = fb["r_P"] * P * (1.0 - P / cap_P) - (fb["d_PI"] * hill2(I, fb["K_I"]) + fb["d_PF"] * hill2(F, fb["K_F"])) * P

    if freeze_S:
        dS = 0.0
    else:
        dS = fb["eps_S"] * hill2(F, fb["K_F"]) * (1.0 - S) - fb["mu_S"] * S

    return [dI, dB, dN, dF, dP, dS]


def autonomous_fibrosis_roots(S_val, fp):
    g = FIXED_BIO["gamma_F"]
    K = FIXED_BIO["K_F"]
    A = fp["a_F_auto"] * (1.0 + fp["s_mech"] * S_val)
    disc = (A / g) ** 2 - 4.0 * (K ** 2)
    if disc < 0.0:
        return {"autonomous_bistable": False, "roots": [0.0]}
    f_low = 0.5 * ((A / g) - np.sqrt(disc))
    f_high = 0.5 * ((A / g) + np.sqrt(disc))
    return {"autonomous_bistable": True, "roots": [0.0, round(float(f_low), 4), round(float(f_high), 4)]}


def compute_analytic_S_crit(fp):
    g = FIXED_BIO["gamma_F"]
    K = FIXED_BIO["K_F"]
    return float((2.0 * g * K / fp["a_F_auto"] - 1.0) / fp["s_mech"])


def compute_fim_identifiability(scenarios, fp, param_keys=None):
    keys = list(fp.keys()) if param_keys is None else list(param_keys)
    t_eval = np.array([0.0, 112.0, 336.0])
    eps = 1e-4

    def sim_stack(params):
        blocks = []
        for y0, rtx_d, ifn_d in scenarios:
            sol = solve_ivp(lambda t, y: rhs_v4(t, y, params, rtx_days=rtx_d, ifn_days=ifn_d), [0.0, 336.0], y0, t_eval=t_eval, method="RK45")
            blocks.append(sol.y[[0, 1, 3, 4], :].ravel())
        return np.concatenate(blocks)

    base = sim_stack(fp)
    jac_cols = []
    for k in keys:
        p2 = dict(fp)
        p2[k] = fp[k] * (1.0 + eps)
        col = (sim_stack(p2) - base) / (fp[k] * eps)
        jac_cols.append(col)
    J = np.column_stack(jac_cols)
    J_norm = J * np.array([fp[k] for k in keys])[None, :]
    svals = np.linalg.svd(J_norm, compute_uv=False)
    cond = float(svals[0] / max(svals[-1], 1e-12))
    return {
        "free_params": keys,
        "n_free_params": len(keys),
        "n_observations": int(base.size),
        "normalized_singular_values": [round(float(x), 5) for x in svals],
        "condition_number": round(cond, 2),
        "identifiable_full_rank": bool(cond < 50.0 and svals[-1] > 1e-2),
    }


def simulate_archetype(name, y0, fp):
    t_eval = np.linspace(0.0, 360.0, 361)
    protocols = {
        "Placebo_Untreated": {"rtx": (), "ifn": (), "fib": ()},
        "RTX_SingleCourse_D0_D14": {"rtx": (0.0, 14.0), "ifn": (), "fib": ()},
        "RTX_TRACTISS_W0_W2_W24_W26": {"rtx": (0.0, 14.0, 168.0, 182.0), "ifn": (), "fib": ()},
        "RTX_Plus_IFN_SyncPulse_60d": {"rtx": (0.0, 14.0, 42.0), "ifn": (0.0, 14.0, 28.0, 42.0), "fib": ()},
        "RTX_Plus_IFN_Plus_AntiFib_60d": {"rtx": (0.0, 14.0, 42.0), "ifn": (0.0, 14.0, 28.0, 42.0), "fib": (0.0, 14.0, 28.0, 42.0)},
        "NicheSynced_98d_TriplePulse": {"rtx": (0.0, 14.0, 56.0, 98.0), "ifn": (0.0, 14.0, 28.0, 42.0, 56.0, 70.0, 84.0, 98.0), "fib": (0.0, 14.0, 28.0, 42.0, 56.0, 70.0, 84.0, 98.0)},
    }
    out = {"archetype": name, "y0": y0, "protocols": {}}
    for pname, cfg in protocols.items():
        sol = solve_ivp(
            lambda t, y: rhs_v4(t, y, fp, rtx_days=cfg["rtx"], ifn_days=cfg["ifn"], fib_days=cfg["fib"]),
            [0.0, 360.0],
            y0,
            t_eval=t_eval,
            method="RK45",
        )
        y112 = sol.y[:, 112]
        y360 = sol.y[:, 360]
        out["protocols"][pname] = {
            "Week16": {k: round(float(v), 4) for k, v in zip(["I", "B", "N", "F", "P", "S"], y112)},
            "Day360_OffDrug": {k: round(float(v), 4) for k, v in zip(["I", "B", "N", "F", "P", "S"], y360)},
            "Delta_F_W16": round(float(y112[3] - y0[3]), 4),
            "Delta_F_D360": round(float(y360[3] - y0[3]), 4),
            "Delta_P_D360": round(float(y360[4] - y0[4]), 4),
            "DrugFree_Remission_D360": bool(y360[0] < 0.15 and y360[3] < 0.15 and y360[4] > 0.45),
        }
    return out


def main():
    fp = dict(FREE_PARAMS)
    s_crit = compute_analytic_S_crit(fp)
    bif_scan = [{"S_scar": round(float(sv), 3), **autonomous_fibrosis_roots(float(sv), fp)} for sv in np.linspace(0.0, 0.7, 15)]

    archetypes = [
        ("Endotype1_HighIFN_ActiveFib_LowScar_ID6Like", [1.05, 0.85, 0.35, 0.90, 0.55, 0.08]),
        ("Endotype2_HighIFN_HighNiche_BorderlineScar", [1.20, 1.05, 0.90, 0.95, 0.45, 0.25]),
        ("Endotype3_LowIFN_AutonomousFib_HighScar_ID12_14Like", [0.05, 0.10, 0.15, 0.75, 0.35, 0.55]),
    ]
    sim_results = [simulate_archetype(nm, y0, fp) for nm, y0 in archetypes]
    fim_scenarios = [
        (archetypes[0][1], (0.0, 14.0, 168.0, 182.0), ()),
        (archetypes[0][1], (), ()),
        (archetypes[2][1], (0.0, 14.0, 168.0, 182.0), ()),
    ]
    fim_4p = compute_fim_identifiability(fim_scenarios, fp, ["a_I", "a_F_ifn", "a_F_auto", "s_mech"])
    fim_3p = compute_fim_identifiability(fim_scenarios, fp, ["a_I", "a_F_ifn", "a_F_auto"])

    report = {
        "model_version": "v4_0_first_principles_slow_fast_immunofibrosis",
        "healthy_origin_eigenvalues": [-FIXED_BIO["gamma_I"], -FIXED_BIO["gamma_B"], -FIXED_BIO["gamma_N"], -FIXED_BIO["gamma_F"]],
        "niche_decay_time_constant_days": round(1.0 / FIXED_BIO["gamma_N"], 2),
        "fixed_literature_params": FIXED_BIO,
        "free_identifiable_params": fp,
        "analytic_autonomous_fibrosis_S_crit": round(s_crit, 4),
        "saddle_node_formula": "S_crit = (2 * gamma_F * K_F / a_F_auto - 1) / s_mech",
        "fim_identifiability_4params": fim_4p,
        "fim_identifiability_3params_reduced": fim_3p,
        "autonomous_fibrosis_bifurcation_scan": bif_scan,
        "endotype_protocol_simulations": sim_results,
    }

    out_path = os.path.join(RESULTS_DIR, "model_v4_first_principles_analysis.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(f"Healthy Origin Eigenvalues: {report['healthy_origin_eigenvalues']}")
    print(f"Niche Decay Time Constant tau_N = {report['niche_decay_time_constant_days']} days")
    print(f"Analytic Saddle-Node Threshold S_crit = {s_crit:.4f} ({s_crit*100:.1f}%)")
    print(f"FIM 4-param: full_rank={fim_4p['identifiable_full_rank']}, cond={fim_4p['condition_number']}")
    print(f"FIM 3-param: full_rank={fim_3p['identifiable_full_rank']}, cond={fim_3p['condition_number']}, svals={fim_3p['normalized_singular_values']}")
    for sr in sim_results:
        print(f"\n=== {sr['archetype']} ===")
        for pn, pv in sr["protocols"].items():
            d360 = pv["Day360_OffDrug"]
            print(
                f"  {pn:32s} | W16 dF={pv['Delta_F_W16']:+.3f} | D360: I={d360['I']:.3f} B={d360['B']:.3f} N={d360['N']:.3f} F={d360['F']:.3f} P={d360['P']:.3f} S={d360['S']:.3f} | Rem={pv['DrugFree_Remission_D360']}"
            )


if __name__ == "__main__":
    main()
