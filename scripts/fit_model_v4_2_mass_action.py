import csv
import json
import os
import numpy as np
from scipy import stats
from scipy.integrate import solve_ivp
from scipy.optimize import least_squares

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCORES_CSV = os.path.join(BASE_DIR, "results", "tractiss_sample_module_scores.csv")
RESULTS_DIR = os.path.join(BASE_DIR, "results")

RTX_SCHEDULE = (0.0, 14.0, 168.0, 182.0)
T_OBS = np.array([0.0, 112.0, 336.0])
TAU_E = 140.0
GAMMA_B_REC = 0.0025


def rtx_pk_pd(t, dose_days, t_half=21.0, ec50=0.30):
    k_el = np.log(2.0) / t_half
    conc = sum(np.exp(-k_el * (t - d)) for d in dose_days if t >= d)
    return float(conc / (ec50 + conc)) if conc > 0.0 else 0.0


def rhs_v42_ma(t, y, theta, y0_6, f_bounds, dose_days=(), ifn_days=(), fib_days=(), pc_days=()):
    E, B, Nels, Pl, I, F, Apop = y
    B0, N0, Pl0, I0, F0, Apop0 = y0_6
    f_lo, f_hi = f_bounds
    k_B, k_els, k_F_drift, k_F_rev, k_apop_drift, k_apop_rev = theta

    u_rtx = rtx_pk_pd(t, dose_days, 21.0, 0.30)
    u_ifn = rtx_pk_pd(t, ifn_days, 14.0, 0.30)
    u_fib = rtx_pk_pd(t, fib_days, 14.0, 0.30)
    u_pc = rtx_pk_pd(t, pc_days, 14.0, 0.30)

    dE = (u_rtx - E) / TAU_E
    dB = -k_B * (E * E) * max(B, 0.0) + GAMMA_B_REC * (B0 - B)
    b_drop = max(B0 - B, 0.0)
    dNels = -k_els * b_drop * max(Nels, 0.0) + 0.0005 * (N0 - Nels)

    dPl = -0.025 * u_pc * max(Pl, 0.0)
    dI = -0.030 * u_ifn * max(I, 0.0)

    excess_F = max(F - f_lo, 0.0)
    room_F = max(f_hi - F, 0.0)
    dF = (k_F_drift * room_F - k_F_rev * b_drop * excess_F) * (1.0 - 0.85 * u_fib) - 0.015 * u_fib * excess_F
    dApop = (k_apop_drift - k_apop_rev * b_drop) * (1.0 - 0.70 * u_ifn)

    return [dE, dB, dNels, dPl, dI, dF, dApop]


def load_complete3():
    with open(SCORES_CSV, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    by_pt = {}
    for r in rows:
        pid = r["patient_id"]
        by_pt.setdefault(pid, {"arm": r["arm"], "weeks": {}})
        by_pt[pid]["weeks"][int(r["week"])] = r
    complete = {pid: info for pid, info in by_pt.items() if set(info["weeks"].keys()) == {0, 16, 48}}
    return complete


def extract_vec(r):
    return np.array([
        float(r["CD20_Bcell_target_log2tpm"]),
        float(r["Immunofibroblast_ELS_niche_log2tpm"]),
        float(r["Plasma_cell_longlived_log2tpm"]),
        float(r["IFN_core_log2tpm"]),
        float(r["Fibrosis_ECM_pure_log2tpm"]),
        float(r["Apoptosis_Damage_pure_log2tpm"]),
    ], dtype=float)


def sim_patient(y0_6, theta, f_bounds, dose_days, ifn_days=(), fib_days=(), pc_days=(), t_eval=T_OBS):
    y_init = np.concatenate([[0.0], y0_6])
    sol = solve_ivp(
        lambda t, y: rhs_v42_ma(t, y, theta, y0_6, f_bounds, dose_days=dose_days, ifn_days=ifn_days, fib_days=fib_days, pc_days=pc_days),
        [float(t_eval[0]), float(t_eval[-1])],
        y_init,
        t_eval=t_eval,
        method="RK45",
    )
    return sol.y[1:, :].T


def fit_on_patients(pt_dict):
    f0_vals = [info["obs"][0, 4] for info in pt_dict.values()]
    f_lo = float(np.percentile(f0_vals, 10))
    f_hi = float(np.percentile(f0_vals, 90)) + 0.5
    f_bounds = (f_lo, f_hi)

    def res_fn(theta):
        errs = []
        for pid, info in sorted(pt_dict.items()):
            sched = RTX_SCHEDULE if info["arm"] == "RTX" else ()
            obs = info["obs"]
            pred = sim_patient(obs[0], theta, f_bounds, sched)
            errs.append((pred[1:, :] - obs[1:, :]).ravel())
        return np.concatenate(errs)

    p0 = np.array([0.015, 0.0015, 0.001, 0.005, 0.001, 0.005])
    lb = np.array([0.001, 0.0001, 0.00005, 0.0001, 0.00005, 0.0001])
    ub = np.array([0.20, 0.05, 0.02, 0.05, 0.01, 0.05])
    opt = least_squares(res_fn, p0, bounds=(lb, ub), max_nfev=300)
    return opt, f_bounds


def main():
    complete = load_complete3()
    pt_data = {}
    for pid, info in sorted(complete.items()):
        obs = np.array([extract_vec(info["weeks"][wk]) for wk in (0, 16, 48)])
        pt_data[pid] = {"arm": info["arm"], "obs": obs}

    opt_full, fb_full = fit_on_patients(pt_data)
    theta_hat = opt_full.x

    J_norm = opt_full.jac * theta_hat[None, :]
    svals = np.linalg.svd(J_norm, compute_uv=False)
    jac_cond = float(svals[0] / max(svals[-1], 1e-12))
    fim = J_norm.T @ J_norm
    fim_eigs = np.linalg.eigvalsh(fim)[::-1]
    fim_cond = float(fim_eigs[0] / max(fim_eigs[-1], 1e-12))

    obs_deltas = []
    in_deltas = []
    cv_deltas = []
    per_var_obs = {i: [] for i in range(6)}
    per_var_cv = {i: [] for i in range(6)}
    loocv_rows = []

    for held_pid in sorted(pt_data.keys()):
        train = {k: v for k, v in pt_data.items() if k != held_pid}
        opt_cv, fb_cv = fit_on_patients(train)
        info = pt_data[held_pid]
        sched = RTX_SCHEDULE if info["arm"] == "RTX" else ()
        obs = info["obs"]
        pred_in = sim_patient(obs[0], theta_hat, fb_full, sched)
        pred_cv = sim_patient(obs[0], opt_cv.x, fb_cv, sched)

        d_obs = obs[1:, :] - obs[0:1, :]
        d_in = pred_in[1:, :] - obs[0:1, :]
        d_cv = pred_cv[1:, :] - obs[0:1, :]

        obs_deltas.append(d_obs.ravel())
        in_deltas.append(d_in.ravel())
        cv_deltas.append(d_cv.ravel())
        for vi in range(6):
            per_var_obs[vi].extend(d_obs[:, vi].tolist())
            per_var_cv[vi].extend(d_cv[:, vi].tolist())

        loocv_rows.append({
            "patient_id": held_pid,
            "arm": info["arm"],
            "obs_W48_dB": round(float(d_obs[1, 0]), 3),
            "cv_W48_dB": round(float(d_cv[1, 0]), 3),
            "obs_W48_dNels": round(float(d_obs[1, 1]), 3),
            "cv_W48_dNels": round(float(d_cv[1, 1]), 3),
            "obs_W48_dF": round(float(d_obs[1, 4]), 3),
            "cv_W48_dF": round(float(d_cv[1, 4]), 3),
            "obs_W48_dApop": round(float(d_obs[1, 5]), 3),
            "cv_W48_dApop": round(float(d_cv[1, 5]), 3),
        })

    y_obs = np.concatenate(obs_deltas)
    y_in = np.concatenate(in_deltas)
    y_cv = np.concatenate(cv_deltas)

    r_in, p_in = stats.pearsonr(y_obs, y_in)
    r_cv, p_cv = stats.pearsonr(y_obs, y_cv)
    rmse_in = float(np.sqrt(np.mean((y_obs - y_in) ** 2)))
    rmse_cv = float(np.sqrt(np.mean((y_obs - y_cv) ** 2)))
    rmse_null = float(np.sqrt(np.mean(y_obs ** 2)))
    r2_in = 1.0 - float(np.sum((y_obs - y_in) ** 2)) / float(np.sum((y_obs - np.mean(y_obs)) ** 2))
    r2_cv = 1.0 - float(np.sum((y_obs - y_cv) ** 2)) / float(np.sum((y_obs - np.mean(y_obs)) ** 2))

    var_names = ["CD20_Bcell", "Immunofibroblast_ELS", "Plasma_longlived", "IFN_core", "Fibrosis_ECM", "Apoptosis_Damage"]
    per_var_summary = {}
    for vi, vn in enumerate(var_names):
        vo = np.array(per_var_obs[vi])
        vp = np.array(per_var_cv[vi])
        rv, pv = stats.pearsonr(vo, vp) if np.std(vp) > 1e-8 else (0.0, 1.0)
        rmse_v = float(np.sqrt(np.mean((vo - vp) ** 2)))
        null_v = float(np.sqrt(np.mean(vo ** 2)))
        per_var_summary[vn] = {
            "loocv_pearson_r": round(float(rv), 4),
            "loocv_p": round(float(pv), 5),
            "loocv_rmse": round(rmse_v, 4),
            "null_zero_rmse": round(null_v, 4),
            "beats_null_rmse": bool(rmse_v < null_v),
        }

    report = {
        "model_version": "v4_2_mass_action_tractiss",
        "n_complete3_patients": len(pt_data),
        "n_total_delta_observations": int(len(y_obs)),
        "param_names": ["k_B", "k_els", "k_F_drift", "k_F_rev", "k_apop_drift", "k_apop_rev"],
        "fitted_params_full": [round(float(x), 6) for x in theta_hat],
        "f_bounds_train_full": [round(fb_full[0], 4), round(fb_full[1], 4)],
        "jacobian_condition_number": round(jac_cond, 2),
        "jacobian_singular_values": [round(float(x), 4) for x in svals],
        "fim_condition_number": round(fim_cond, 2),
        "fim_eigenvalues": [round(float(x), 4) for x in fim_eigs],
        "in_sample_r": round(float(r_in), 4),
        "in_sample_p": round(float(p_in), 8),
        "in_sample_R2": round(r2_in, 4),
        "in_sample_rmse": round(rmse_in, 4),
        "loocv_r": round(float(r_cv), 4),
        "loocv_p": round(float(p_cv), 8),
        "loocv_R2": round(r2_cv, 4),
        "loocv_rmse": round(rmse_cv, 4),
        "null_zero_change_rmse": round(rmse_null, 4),
        "beats_null_overall": bool(rmse_cv < rmse_null),
        "per_variable_loocv": per_var_summary,
        "patient_loocv_table": loocv_rows,
    }

    out_path = os.path.join(RESULTS_DIR, "tractiss_model_v4_2_mass_action_loocv.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print("=== MODEL v4.2 (MASS-ACTION FIBROSIS) STRICT LOOCV ===")
    print("Fitted 6 params:", report["fitted_params_full"], f"| Jac cond={report['jacobian_condition_number']}, FIM cond={report['fim_condition_number']}")
    print(f"In-sample ({len(y_obs)} obs): r={report['in_sample_r']} (p={report['in_sample_p']}), R2={report['in_sample_R2']}, RMSE={report['in_sample_rmse']}")
    print(f"LOOCV ({len(y_obs)} obs):     r={report['loocv_r']} (p={report['loocv_p']}), R2={report['loocv_R2']}, RMSE={report['loocv_rmse']} vs Null={report['null_zero_change_rmse']} (beats_null={report['beats_null_overall']})")
    print("\n=== PER-VARIABLE STRICT LOOCV ===")
    for vn, d in per_var_summary.items():
        print(f"  {vn:22s}: r={d['loocv_pearson_r']:+.3f} (p={d['loocv_p']:.4f}) | RMSE={d['loocv_rmse']:.3f} vs Null={d['null_zero_rmse']:.3f} | beats_null={d['beats_null_rmse']}")
    print("\n=== PATIENT LOOCV W0->W48 ===")
    for row in loocv_rows:
        print(" ", row)


if __name__ == "__main__":
    main()
