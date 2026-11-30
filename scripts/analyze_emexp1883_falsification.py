import csv
import gzip
import json
import math
import os
import numpy as np
from scipy import stats

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data", "E-MEXP-1883")
RESULTS_DIR = os.path.join(BASE_DIR, "results")
os.makedirs(RESULTS_DIR, exist_ok=True)

MODULES = {
    "P_parenchyma": ["AQP5", "AQP3", "MUC5B", "MUC7", "LTF", "LYZ", "PIP", "AMY1A", "CLDN1", "CDH1", "EPCAM"],
    "D_damage_fibrosis": ["COL1A1", "COL3A1", "FN1", "TGFB1", "MMP9", "CASP3", "BAX", "VIM", "ACTA2", "TIMP1"],
    "I_cyt_effector": ["IFI44L", "MX1", "ISG15", "IFIT1", "CXCL10", "TNFSF13B", "CD19", "CD38", "GZMB", "STAT1"],
    "I_reg_tolerance": ["FOXP3", "IL2RA", "CTLA4", "IL10", "TGFBR2", "IKZF2", "TIGIT", "LAG3", "TNFRSF18", "ENTPD1"],
    "B_cell_core": ["CD19", "MS4A1", "CD79A", "CD79B", "BLK", "CD38", "TNFRSF17", "MZB1"],
    "IFN_core": ["IFI44L", "MX1", "ISG15", "IFIT1", "IFIT3", "OAS1", "RSAD2", "IFI6"],
    "Fibrosis_ECM_pure": ["COL1A1", "COL1A2", "COL3A1", "FN1", "ACTA2", "TIMP1", "LOX", "POSTN", "TGFB1"],
    "Apoptosis_Damage_pure": ["CASP3", "BAX", "MMP9", "VIM"],
    "T_cell_core": ["CD3D", "CD3E", "CD4", "CD8A", "IL7R", "CCR7"],
}


def load_gpl570_map(gpl_path, target_genes):
    probe_to_gene = {}
    in_table = False
    id_idx = None
    sym_idx = None
    with gzip.open(gpl_path, "rt", encoding="utf-8", errors="replace") as f:
        for line in f:
            s = line.rstrip("\r\n")
            if s == "!platform_table_begin":
                in_table = True
                header = next(f).rstrip("\r\n").split("\t")
                id_idx = header.index("ID")
                sym_idx = header.index("Gene symbol")
                continue
            if s == "!platform_table_end":
                break
            if in_table:
                parts = s.split("\t")
                if len(parts) > max(id_idx, sym_idx):
                    pid = parts[id_idx].strip()
                    raw_sym = parts[sym_idx].strip()
                    if not raw_sym or "///" in raw_sym:
                        continue
                    sym = raw_sym.upper()
                    if sym in target_genes:
                        probe_to_gene[pid] = sym
    return probe_to_gene


def parse_sdrf(sdrf_path):
    records = []
    with open(sdrf_path, "r", encoding="utf-8", errors="replace") as f:
        rows = list(csv.reader(f, delimiter="\t"))
    header = rows[0]
    src_i = header.index("Source Name")
    ind_i = header.index("Characteristics[individual]")
    clin_i = header.index("Characteristics[clinical information]")
    drug_i = header.index("Factor Value[compound]")
    file_i = header.index("Derived Array Data File")
    for r in rows[1:]:
        clin = r[clin_i]
        visit = "V0" if "V0" in clin else "V5"
        eva = 1 if "EVA=1" in clin else 0
        sf36 = 1 if "SF36=1" in clin else 0
        records.append({
            "sample_id": r[src_i].strip(),
            "patient_id": r[ind_i].strip(),
            "visit": visit,
            "eva": eva,
            "sf36": sf36,
            "any_resp": 1 if (eva == 1 or sf36 == 1) else 0,
            "strict_resp": 1 if (eva == 1 and sf36 == 1) else 0,
            "drug": r[drug_i].strip(),
            "file": r[file_i].strip(),
        })
    return records


def compute_auroc(y_true, scores):
    y = np.asarray(y_true, dtype=int)
    s = np.asarray(scores, dtype=float)
    pos = s[y == 1]
    neg = s[y == 0]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    u_stat, _ = stats.mannwhitneyu(pos, neg, alternative="two-sided", method="exact")
    return float(u_stat / (len(pos) * len(neg)))


def permutation_pvalue_diff(y_true, scores, n_perm=10000, seed=2026):
    rng = np.random.default_rng(seed)
    y = np.asarray(y_true, dtype=int)
    s = np.asarray(scores, dtype=float)
    obs = abs(float(np.mean(s[y == 1]) - np.mean(s[y == 0])))
    cnt = 0
    for _ in range(n_perm):
        yp = rng.permutation(y)
        val = abs(float(np.mean(s[yp == 1]) - np.mean(s[yp == 0])))
        if val >= obs - 1e-12:
            cnt += 1
    return float((cnt + 1) / (n_perm + 1))


def load_gene_matrix(records, probe_to_gene, use_log2=True):
    genes = sorted(set(probe_to_gene.values()))
    gene_idx = {g: i for i, g in enumerate(genes)}
    n_samples = len(records)
    mat = np.full((len(genes), n_samples), np.nan, dtype=float)
    raw_quantiles = []
    for s_idx, rec in enumerate(records):
        gene_vals = {g: [] for g in genes}
        all_vals = []
        fpath = os.path.join(DATA_DIR, rec["file"])
        with open(fpath, "r", encoding="utf-8", errors="replace") as f:
            reader = csv.reader(f, delimiter="\t")
            next(reader, None)
            for row in reader:
                if len(row) < 2:
                    continue
                pid = row[0].strip()
                try:
                    val = float(row[1])
                except ValueError:
                    continue
                all_vals.append(val)
                if pid in probe_to_gene:
                    gene_vals[probe_to_gene[pid]].append(val)
        arr = np.asarray(all_vals, dtype=float)
        raw_quantiles.append({
            "sample_id": rec["sample_id"],
            "min": float(np.min(arr)),
            "median": float(np.median(arr)),
            "p95": float(np.percentile(arr, 95)),
            "max": float(np.max(arr)),
        })
        for g, vs in gene_vals.items():
            if len(vs) > 0:
                v_med = float(np.median(vs))
                if use_log2:
                    mat[gene_idx[g], s_idx] = math.log2(max(v_med, 1e-6))
                else:
                    mat[gene_idx[g], s_idx] = v_med
    return genes, mat, raw_quantiles


def run_analysis(use_log2=True):
    target_genes = set(g for gl in MODULES.values() for g in gl)
    gpl_path = os.path.join(DATA_DIR, "GPL570.annot.gz")
    sdrf_path = os.path.join(DATA_DIR, "E-MEXP-1883.sdrf.txt")

    probe_to_gene = load_gpl570_map(gpl_path, target_genes)
    records = parse_sdrf(sdrf_path)
    genes, mat, raw_quantiles = load_gene_matrix(records, probe_to_gene, use_log2=use_log2)
    gene_to_idx = {g: i for i, g in enumerate(genes)}

    v0_indices = [i for i, r in enumerate(records) if r["visit"] == "V0"]
    v0_means = np.nanmean(mat[:, v0_indices], axis=1, keepdims=True)
    v0_stds = np.nanstd(mat[:, v0_indices], axis=1, ddof=1, keepdims=True)
    v0_stds = np.where(v0_stds < 1e-8, 1.0, v0_stds)
    z_mat = (mat - v0_means) / v0_stds

    module_matched = {}
    mod_z = {}
    mod_sig = {}
    for m_name, g_list in MODULES.items():
        avail = [g for g in g_list if g in gene_to_idx]
        module_matched[m_name] = avail
        idxs = [gene_to_idx[g] for g in avail]
        scores = np.nanmean(z_mat[idxs, :], axis=0)
        mod_z[m_name] = scores
        mod_sig[m_name] = 1.0 / (1.0 + np.exp(-1.5 * scores))

    mod_z["Ratio_D_minus_P"] = mod_z["D_damage_fibrosis"] - mod_z["P_parenchyma"]
    mod_z["Ratio_Fib_minus_Bcell"] = mod_z["Fibrosis_ECM_pure"] - mod_z["B_cell_core"]
    mod_z["Ratio_Icyt_minus_D"] = mod_z["I_cyt_effector"] - mod_z["D_damage_fibrosis"]

    v0_map = {r["patient_id"]: i for i, r in enumerate(records) if r["visit"] == "V0"}
    v5_map = {r["patient_id"]: i for i, r in enumerate(records) if r["visit"] == "V5"}
    paired_ids = sorted(set(v0_map.keys()) & set(v5_map.keys()), key=lambda x: int(x))

    paired_dynamics = {}
    for m_name in list(MODULES.keys()):
        v0_vals = np.array([mod_z[m_name][v0_map[p]] for p in paired_ids])
        v5_vals = np.array([mod_z[m_name][v5_map[p]] for p in paired_ids])
        deltas = v5_vals - v0_vals
        w_stat, w_p = stats.wilcoxon(deltas, alternative="two-sided")
        t_stat, t_p = stats.ttest_rel(v5_vals, v0_vals)

        any_mask = np.array([records[v0_map[p]]["any_resp"] == 1 for p in paired_ids])
        strict_mask = np.array([records[v0_map[p]]["strict_resp"] == 1 for p in paired_ids])

        u_any, p_any = stats.mannwhitneyu(deltas[any_mask], deltas[~any_mask], alternative="two-sided", method="exact")
        u_str, p_str = stats.mannwhitneyu(deltas[strict_mask], deltas[~strict_mask], alternative="two-sided", method="exact")

        paired_dynamics[m_name] = {
            "n_pairs": len(paired_ids),
            "v0_mean_z": round(float(np.mean(v0_vals)), 4),
            "v5_mean_z": round(float(np.mean(v5_vals)), 4),
            "delta_mean_z": round(float(np.mean(deltas)), 4),
            "delta_median_z": round(float(np.median(deltas)), 4),
            "wilcoxon_p": round(float(w_p), 5),
            "paired_t_p": round(float(t_p), 5),
            "delta_any_resp_mean": round(float(np.mean(deltas[any_mask])), 4),
            "delta_non_resp_mean": round(float(np.mean(deltas[~any_mask])), 4),
            "delta_any_vs_non_mwu_p": round(float(p_any), 5),
            "delta_strict_resp_mean": round(float(np.mean(deltas[strict_mask])), 4),
            "delta_non_strict_mean": round(float(np.mean(deltas[~strict_mask])), 4),
            "delta_strict_vs_other_mwu_p": round(float(p_str), 5),
        }

    endpoints = {
        "Any_Response_EVA_or_SF36": [records[i]["any_resp"] for i in v0_indices],
        "Strict_Response_EVA_and_SF36": [records[i]["strict_resp"] for i in v0_indices],
        "EVA_Response": [records[i]["eva"] for i in v0_indices],
        "SF36_Response": [records[i]["sf36"] for i in v0_indices],
    }

    baseline_prediction = {}
    for ep_name, y_vec in endpoints.items():
        y_arr = np.asarray(y_vec, dtype=int)
        ep_res = {}
        for m_name, score_arr in mod_z.items():
            s_v0 = np.array([score_arr[i] for i in v0_indices])
            pos = s_v0[y_arr == 1]
            neg = s_v0[y_arr == 0]
            auroc_high_pos = compute_auroc(y_arr, s_v0)
            _, mwu_p = stats.mannwhitneyu(pos, neg, alternative="two-sided", method="exact")
            perm_p = permutation_pvalue_diff(y_arr, s_v0, n_perm=10000, seed=2026)
            ep_res[m_name] = {
                "n_pos": int(np.sum(y_arr == 1)),
                "n_neg": int(np.sum(y_arr == 0)),
                "pos_mean_z": round(float(np.mean(pos)), 4),
                "neg_mean_z": round(float(np.mean(neg)), 4),
                "diff_pos_minus_neg": round(float(np.mean(pos) - np.mean(neg)), 4),
                "auroc_higher_predicts_responder": round(auroc_high_pos, 4),
                "auroc_higher_predicts_nonresponder": round(1.0 - auroc_high_pos, 4),
                "mwu_exact_p": round(float(mwu_p), 5),
                "perm_p_10k": round(float(perm_p), 5),
            }
        baseline_prediction[ep_name] = ep_res

    patient_rows = []
    for pid in paired_ids:
        i0 = v0_map[pid]
        i5 = v5_map[pid]
        rec = records[i0]
        row = {
            "patient_id": pid,
            "eva": rec["eva"],
            "sf36": rec["sf36"],
            "any_resp": rec["any_resp"],
            "strict_resp": rec["strict_resp"],
        }
        for m_name in ["P_parenchyma", "D_damage_fibrosis", "I_cyt_effector", "I_reg_tolerance", "B_cell_core", "IFN_core", "Fibrosis_ECM_pure"]:
            row[f"{m_name}_V0_z"] = round(float(mod_z[m_name][i0]), 4)
            row[f"{m_name}_V5_z"] = round(float(mod_z[m_name][i5]), 4)
            row[f"{m_name}_delta_z"] = round(float(mod_z[m_name][i5] - mod_z[m_name][i0]), 4)
        for m_name in ["P_parenchyma", "D_damage_fibrosis", "I_cyt_effector", "I_reg_tolerance"]:
            row[f"{m_name}_V0_sig"] = round(float(mod_sig[m_name][i0]), 4)
            row[f"{m_name}_V5_sig"] = round(float(mod_sig[m_name][i5]), 4)
        patient_rows.append(row)

    v0_all_rows = []
    for i in v0_indices:
        rec = records[i]
        row = {
            "patient_id": rec["patient_id"],
            "paired": 1 if rec["patient_id"] in paired_ids else 0,
            "eva": rec["eva"],
            "sf36": rec["sf36"],
            "any_resp": rec["any_resp"],
            "strict_resp": rec["strict_resp"],
        }
        for m_name in ["P_parenchyma", "D_damage_fibrosis", "I_cyt_effector", "I_reg_tolerance", "B_cell_core", "IFN_core", "Fibrosis_ECM_pure"]:
            row[f"{m_name}_V0_z"] = round(float(mod_z[m_name][i]), 4)
        v0_all_rows.append(row)

    corr_tests = {}
    d_v0_paired = np.array([mod_z["D_damage_fibrosis"][v0_map[p]] for p in paired_ids])
    fib_v0_paired = np.array([mod_z["Fibrosis_ECM_pure"][v0_map[p]] for p in paired_ids])
    b_v0_paired = np.array([mod_z["B_cell_core"][v0_map[p]] for p in paired_ids])
    dp_paired = np.array([mod_z["P_parenchyma"][v5_map[p]] - mod_z["P_parenchyma"][v0_map[p]] for p in paired_ids])
    dicyt_paired = np.array([mod_z["I_cyt_effector"][v5_map[p]] - mod_z["I_cyt_effector"][v0_map[p]] for p in paired_ids])
    db_paired = np.array([mod_z["B_cell_core"][v5_map[p]] - mod_z["B_cell_core"][v0_map[p]] for p in paired_ids])

    for label, x, y in [
        ("D_V0_vs_Delta_P", d_v0_paired, dp_paired),
        ("Fibrosis_V0_vs_Delta_P", fib_v0_paired, dp_paired),
        ("D_V0_vs_Delta_Icyt", d_v0_paired, dicyt_paired),
        ("Bcell_V0_vs_Delta_Bcell", b_v0_paired, db_paired),
        ("Bcell_V0_vs_Delta_P", b_v0_paired, dp_paired),
    ]:
        rho, pval = stats.spearmanr(x, y)
        corr_tests[label] = {"spearman_rho": round(float(rho), 4), "p_value": round(float(pval), 5)}

    return {
        "scale_mode": "log2" if use_log2 else "raw",
        "n_total_samples": len(records),
        "n_v0_samples": len(v0_indices),
        "n_paired_patients": len(paired_ids),
        "paired_patient_ids": paired_ids,
        "module_matched_genes": module_matched,
        "raw_data_quantiles_first3": raw_quantiles[:3],
        "paired_dynamics_V0_to_V5": paired_dynamics,
        "baseline_V0_prediction": baseline_prediction,
        "spearman_trajectory_correlations": corr_tests,
        "paired_patient_trajectories": patient_rows,
        "all_v0_patients": v0_all_rows,
    }


def main():
    res_log2 = run_analysis(use_log2=True)
    res_raw = run_analysis(use_log2=False)

    out_json = os.path.join(RESULTS_DIR, "emexp1883_falsification_results.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump({"log2_primary": res_log2, "raw_sensitivity": res_raw}, f, indent=2, ensure_ascii=False)

    traj_csv = os.path.join(RESULTS_DIR, "emexp1883_paired_trajectories.csv")
    rows = res_log2["paired_patient_trajectories"]
    with open(traj_csv, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print("=== MATCHED GENES ===")
    for k, v in res_log2["module_matched_genes"].items():
        print(f"  {k:22s}: {len(v)}/{len(MODULES[k])} -> {v}")

    print("\n=== PAIRED LONGITUDINAL DYNAMICS (V0 -> V5, N=11, log2 scale) ===")
    for k, v in res_log2["paired_dynamics_V0_to_V5"].items():
        print(
            f"  {k:22s}: dMean={v['delta_mean_z']:+.3f} (Wilcoxon p={v['wilcoxon_p']:.4f}, t p={v['paired_t_p']:.4f}) | "
            f"AnyR d={v['delta_any_resp_mean']:+.3f} vs NonR d={v['delta_non_resp_mean']:+.3f} (p={v['delta_any_vs_non_mwu_p']:.4f})"
        )

    print("\n=== BASELINE V0 PREDICTION (N=13, log2 scale) ===")
    for ep in ["Any_Response_EVA_or_SF36", "Strict_Response_EVA_and_SF36", "EVA_Response", "SF36_Response"]:
        print(f"\n  [{ep}]")
        for m_name in ["P_parenchyma", "D_damage_fibrosis", "I_cyt_effector", "I_reg_tolerance", "B_cell_core", "IFN_core", "Fibrosis_ECM_pure", "Apoptosis_Damage_pure", "Ratio_D_minus_P", "Ratio_Fib_minus_Bcell"]:
            d = res_log2["baseline_V0_prediction"][ep][m_name]
            print(
                f"    {m_name:22s}: pos={d['pos_mean_z']:+.3f} vs neg={d['neg_mean_z']:+.3f} | "
                f"AUROC(R)={d['auroc_higher_predicts_responder']:.3f} AUROC(NR)={d['auroc_higher_predicts_nonresponder']:.3f} | "
                f"MWU p={d['mwu_exact_p']:.4f} perm p={d['perm_p_10k']:.4f}"
            )

    print("\n=== SPEARMAN TRAJECTORY CORRELATIONS (N=11) ===")
    for k, v in res_log2["spearman_trajectory_correlations"].items():
        print(f"  {k:26s}: rho={v['spearman_rho']:+.3f} (p={v['p_value']:.4f})")


if __name__ == "__main__":
    main()
