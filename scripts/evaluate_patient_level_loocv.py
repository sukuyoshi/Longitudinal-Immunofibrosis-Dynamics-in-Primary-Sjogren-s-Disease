import itertools
import json
import os
import sys
import numpy as np
from scipy import stats

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS_DIR = os.path.join(BASE_DIR, "results")
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
import fit_model_v4_2_mass_action as m42


def main():
    complete = m42.load_complete3()
    pt_ids = sorted(complete.keys())
    pt_data = {
        pid: {
            "arm": complete[pid]["arm"],
            "obs": np.array([m42.extract_vec(complete[pid]["weeks"][wk]) for wk in (0, 16, 48)]),
        }
        for pid in pt_ids
    }

    opt_full, fb_full = m42.fit_on_patients(pt_data)
    theta_hat = opt_full.x
    J_norm = opt_full.jac * theta_hat[None, :]
    svals = np.linalg.svd(J_norm, compute_uv=False)
    jac_cond = float(svals[0] / svals[-1])
    fim = J_norm.T @ J_norm
    eigvals = np.linalg.eigvalsh(fim)[::-1]
    fim_cond = float(eigvals[0] / eigvals[-1])

    dyn_idx = [0, 1, 4, 5]
    obs_dyn_blocks = []
    cv_dyn_blocks = []
    obs_all_blocks = []
    cv_all_blocks = []

    for held in pt_ids:
        train = {k: v for k, v in pt_data.items() if k != held}
        opt_cv, fb_cv = m42.fit_on_patients(train)
        info = pt_data[held]
        sched = m42.RTX_SCHEDULE if info["arm"] == "RTX" else ()
        obs = info["obs"]
        pred = m42.sim_patient(obs[0], opt_cv.x, fb_cv, sched)
        d_o = obs[1:, :] - obs[0:1, :]
        d_p = pred[1:, :] - obs[0:1, :]
        obs_dyn_blocks.append(d_o[:, dyn_idx].ravel())
        cv_dyn_blocks.append(d_p[:, dyn_idx].ravel())
        obs_all_blocks.append(d_o.ravel())
        cv_all_blocks.append(d_p.ravel())

    obs_dyn = np.array(obs_dyn_blocks)
    cv_dyn = np.array(cv_dyn_blocks)
    obs_all = np.array(obs_all_blocks)
    cv_all = np.array(cv_all_blocks)

    r_dyn, p_dyn_nom = stats.pearsonr(obs_dyn.ravel(), cv_dyn.ravel())
    rmse_dyn = float(np.sqrt(np.mean((obs_dyn - cv_dyn) ** 2)))
    null_dyn = float(np.sqrt(np.mean(obs_dyn ** 2)))
    r2_dyn = 1.0 - float(np.sum((obs_dyn - cv_dyn) ** 2)) / float(np.sum((obs_dyn - np.mean(obs_dyn)) ** 2))

    r_all, p_all_nom = stats.pearsonr(obs_all.ravel(), cv_all.ravel())
    rmse_all = float(np.sqrt(np.mean((obs_all - cv_all) ** 2)))
    null_all = float(np.sqrt(np.mean(obs_all ** 2)))
    r2_all = 1.0 - float(np.sum((obs_all - cv_all) ** 2)) / float(np.sum((obs_all - np.mean(obs_all)) ** 2))

    n_pt = len(pt_ids)
    o_flat_dyn = obs_dyn.ravel()
    o_cent_dyn = o_flat_dyn - np.mean(o_flat_dyn)
    o_norm_dyn = float(np.linalg.norm(o_cent_dyn))

    o_flat_all = obs_all.ravel()
    o_cent_all = o_flat_all - np.mean(o_flat_all)
    o_norm_all = float(np.linalg.norm(o_cent_all))

    n_perm = 0
    ge_r_dyn = 0
    le_rmse_dyn = 0
    ge_r_all = 0
    le_rmse_all = 0

    for perm in itertools.permutations(range(n_pt)):
        n_perm += 1
        p_dyn = cv_dyn[list(perm)].ravel()
        p_cent = p_dyn - np.mean(p_dyn)
        rp = float(np.dot(o_cent_dyn, p_cent) / (o_norm_dyn * np.linalg.norm(p_cent)))
        rmsep = float(np.sqrt(np.mean((o_flat_dyn - p_dyn) ** 2)))
        if rp >= r_dyn - 1e-12:
            ge_r_dyn += 1
        if rmsep <= rmse_dyn + 1e-12:
            le_rmse_dyn += 1

        p_all = cv_all[list(perm)].ravel()
        pa_cent = p_all - np.mean(p_all)
        rpa = float(np.dot(o_cent_all, pa_cent) / (o_norm_all * np.linalg.norm(pa_cent)))
        rmsepa = float(np.sqrt(np.mean((o_flat_all - p_all) ** 2)))
        if rpa >= r_all - 1e-12:
            ge_r_all += 1
        if rmsepa <= rmse_all + 1e-12:
            le_rmse_all += 1

    pt_mse_diff = np.mean((obs_dyn ** 2) - ((obs_dyn - cv_dyn) ** 2), axis=1)
    n_pt_improved = int(np.sum(pt_mse_diff > 0))
    wilcoxon_pt_p = float(stats.wilcoxon(pt_mse_diff, alternative="greater").pvalue)

    out = {
        "jacobian_condition_number": round(jac_cond, 4),
        "jacobian_singular_values": [round(float(x), 4) for x in svals],
        "fim_condition_number": round(fim_cond, 4),
        "fim_eigenvalues": [round(float(x), 4) for x in eigvals],
        "dyn72": {
            "pearson_r": round(float(r_dyn), 4),
            "observation_level_nominal_p": float(f"{p_dyn_nom:.4e}"),
            "R2": round(r2_dyn, 4),
            "rmse": round(rmse_dyn, 4),
            "null_rmse": round(null_dyn, 4),
            "exact_patient_block_perm_total": n_perm,
            "exact_patient_block_perm_p_r_onesided": round(ge_r_dyn / n_perm, 6),
            "exact_patient_block_perm_p_rmse_onesided": round(le_rmse_dyn / n_perm, 6),
            "n_patients_beating_null": n_pt_improved,
            "patient_level_wilcoxon_mse_reduction_p": round(wilcoxon_pt_p, 6),
        },
        "all108": {
            "pearson_r": round(float(r_all), 4),
            "observation_level_nominal_p": float(f"{p_all_nom:.4e}"),
            "R2": round(r2_all, 4),
            "rmse": round(rmse_all, 4),
            "null_rmse": round(null_all, 4),
            "exact_patient_block_perm_p_r_onesided": round(ge_r_all / n_perm, 6),
            "exact_patient_block_perm_p_rmse_onesided": round(le_rmse_all / n_perm, 6),
        },
    }

    sens_path = os.path.join(RESULTS_DIR, "model_v4_2_sensitivity_and_dyn72.json")
    if os.path.exists(sens_path):
        sens = json.load(open(sens_path, encoding="utf-8"))
        sens["identifiability_exact"] = {
            "jacobian_condition_number": out["jacobian_condition_number"],
            "fim_condition_number": out["fim_condition_number"],
            "jacobian_singular_values": out["jacobian_singular_values"],
            "fim_eigenvalues": out["fim_eigenvalues"],
        }
        sens["patient_level_permutation_exact"] = {
            "dyn72": out["dyn72"],
            "all108": out["all108"],
        }
        with open(sens_path, "w", encoding="utf-8") as f:
            json.dump(sens, f, indent=2, ensure_ascii=False)

    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
