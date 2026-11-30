import csv
import json
import math
import os
import numpy as np
from scipy import stats

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST_CSV = os.path.join(BASE_DIR, "data", "E-MTAB-15225", "emtab15225_tractiss_manifest.csv")
QUANT_DIR = os.path.join(BASE_DIR, "data", "E-MTAB-15225", "salmon_quant")
TX2GENE_TSV = os.path.join(BASE_DIR, "reference", "tx2gene_grch38_r113.tsv")
RESULTS_DIR = os.path.join(BASE_DIR, "results")
os.makedirs(RESULTS_DIR, exist_ok=True)

MODULES = {
    "P_parenchyma": ["AQP5", "AQP3", "MUC5B", "MUC7", "LTF", "LYZ", "PIP", "AMY1A", "CLDN1", "CDH1", "EPCAM"],
    "D_damage_fibrosis": ["COL1A1", "COL3A1", "FN1", "TGFB1", "MMP9", "CASP3", "BAX", "VIM", "ACTA2", "TIMP1"],
    "I_cyt_effector": ["IFI44L", "MX1", "ISG15", "IFIT1", "CXCL10", "TNFSF13B", "CD19", "CD38", "GZMB", "STAT1"],
    "I_reg_tolerance": ["FOXP3", "IL2RA", "CTLA4", "IL10", "TGFBR2", "IKZF2", "TIGIT", "LAG3", "TNFRSF18", "ENTPD1"],
    "IFN_core": ["IFI44L", "MX1", "ISG15", "IFIT1", "IFIT3", "OAS1", "RSAD2", "IFI6"],
    "CD20_Bcell_target": ["MS4A1", "CD19", "CD79A", "CD79B", "BLK", "CD22"],
    "Plasma_cell_longlived": ["SDC1", "MZB1", "PRDM1", "XBP1", "JCHAIN", "TNFRSF17", "IGKC"],
    "Immunofibroblast_ELS_niche": ["PDPN", "FAP", "CXCL13", "CCL19", "CCL21", "TNFSF13B", "ICAM1", "VCAM1", "IL7", "LTBR"],
    "Fibrosis_ECM_pure": ["COL1A1", "COL1A2", "COL3A1", "FN1", "ACTA2", "TIMP1", "LOX", "POSTN", "TGFB1"],
    "Myofibroblast_Scar": ["COL1A1", "COL1A2", "COL3A1", "ACTA2", "LOX", "LOXL2", "POSTN", "FN1"],
    "Apoptosis_Damage_pure": ["CASP3", "BAX", "MMP9", "VIM"],
}


def load_tx2gene():
    t2g = {}
    with open(TX2GENE_TSV, "r", encoding="utf-8") as f:
        r = csv.reader(f, delimiter="\t")
        next(r, None)
        for row in r:
            if len(row) >= 3 and row[2].strip():
                t2g[row[0].strip()] = row[2].strip().upper()
    return t2g


def aggregate_quant_sf(sf_path, t2g):
    tpm_sum = {}
    cnt_sum = {}
    with open(sf_path, "r", encoding="utf-8") as f:
        r = csv.reader(f, delimiter="\t")
        next(r, None)
        for row in r:
            if len(row) < 5:
                continue
            tid = row[0].strip()
            sym = t2g.get(tid)
            if not sym:
                continue
            tpm = float(row[3])
            cnt = float(row[4])
            tpm_sum[sym] = tpm_sum.get(sym, 0.0) + tpm
            cnt_sum[sym] = cnt_sum.get(sym, 0.0) + cnt
    return tpm_sum, cnt_sum


def main():
    t2g = load_tx2gene()
    with open(MANIFEST_CSV, "r", encoding="utf-8-sig") as f:
        manifest = list(csv.DictReader(f))

    avail_rows = []
    for row in manifest:
        sf = os.path.join(QUANT_DIR, row["sample_id"], "quant.sf")
        if os.path.exists(sf) and os.path.getsize(sf) > 1000:
            avail_rows.append(row)

    if len(avail_rows) == 0:
        print("No quant.sf files found yet.")
        return

    all_genes = sorted(set(t2g.values()))
    g2i = {g: i for i, g in enumerate(all_genes)}
    n_s = len(avail_rows)
    tpm_mat = np.zeros((len(all_genes), n_s), dtype=float)
    cnt_mat = np.zeros((len(all_genes), n_s), dtype=float)

    for s_idx, row in enumerate(avail_rows):
        sf = os.path.join(QUANT_DIR, row["sample_id"], "quant.sf")
        t_d, c_d = aggregate_quant_sf(sf, t2g)
        for g, val in t_d.items():
            tpm_mat[g2i[g], s_idx] = val
        for g, val in c_d.items():
            cnt_mat[g2i[g], s_idx] = val

    target_genes = sorted(set(g for gl in MODULES.values() for g in gl) & set(g2i.keys()))
    sub_csv = os.path.join(RESULTS_DIR, "tractiss_module_genes_tpm.csv")
    with open(sub_csv, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["gene_symbol"] + [r["sample_id"] for r in avail_rows])
        for g in target_genes:
            gi = g2i[g]
            w.writerow([g] + [round(float(tpm_mat[gi, j]), 4) for j in range(n_s)])

    log_mat = np.log2(tpm_mat + 1.0)
    w0_idxs = [j for j, r in enumerate(avail_rows) if int(r["week"]) == 0]
    ref_idxs = w0_idxs if len(w0_idxs) >= 2 else list(range(n_s))
    mu = np.mean(log_mat[:, ref_idxs], axis=1, keepdims=True)
    sd = np.std(log_mat[:, ref_idxs], axis=1, ddof=1, keepdims=True)
    sd = np.where(sd < 1e-6, 1.0, sd)
    z_mat = (log_mat - mu) / sd

    mod_z = {}
    mod_log2tpm = {}
    matched = {}
    for mn, gl in MODULES.items():
        av = [g for g in gl if g in g2i]
        matched[mn] = av
        idxs = [g2i[g] for g in av]
        mod_z[mn] = np.mean(z_mat[idxs, :], axis=0)
        mod_log2tpm[mn] = np.mean(log_mat[idxs, :], axis=0)

    sample_table = []
    for j, r in enumerate(avail_rows):
        rec = {
            "sample_id": r["sample_id"],
            "patient_id": r["patient_id"],
            "arm": r["arm"],
            "week": int(r["week"]),
            "age": r["age"],
            "sex": r["sex"],
        }
        for mn in MODULES.keys():
            rec[f"{mn}_log2tpm"] = round(float(mod_log2tpm[mn][j]), 4)
            rec[f"{mn}_z"] = round(float(mod_z[mn][j]), 4)
        sample_table.append(rec)

    st_csv = os.path.join(RESULTS_DIR, "tractiss_sample_module_scores.csv")
    with open(st_csv, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(sample_table[0].keys()))
        w.writeheader()
        w.writerows(sample_table)

    by_pt = {}
    for j, r in enumerate(avail_rows):
        by_pt.setdefault(r["patient_id"], {"arm": r["arm"], "weeks": {}})
        by_pt[r["patient_id"]]["weeks"][int(r["week"])] = j

    arm_deltas = {}
    for mn in MODULES.keys():
        arm_deltas[mn] = {}
        for d_label, w_from, w_to in [("W0_to_W16", 0, 16), ("W0_to_W48", 0, 48), ("W16_to_W48", 16, 48)]:
            rtx_d = []
            pla_d = []
            rtx_log = []
            pla_log = []
            for pid, info in sorted(by_pt.items()):
                if w_from in info["weeks"] and w_to in info["weeks"]:
                    j0 = info["weeks"][w_from]
                    j1 = info["weeks"][w_to]
                    dz = float(mod_z[mn][j1] - mod_z[mn][j0])
                    dl = float(mod_log2tpm[mn][j1] - mod_log2tpm[mn][j0])
                    if info["arm"] == "RTX":
                        rtx_d.append(dz)
                        rtx_log.append(dl)
                    else:
                        pla_d.append(dz)
                        pla_log.append(dl)
            mwu_p = None
            if len(rtx_d) >= 2 and len(pla_d) >= 2:
                _, pval = stats.mannwhitneyu(rtx_d, pla_d, alternative="two-sided", method="exact")
                mwu_p = round(float(pval), 5)
            arm_deltas[mn][d_label] = {
                "n_rtx": len(rtx_d),
                "n_placebo": len(pla_d),
                "rtx_mean_dlog2tpm": round(float(np.mean(rtx_log)), 4) if rtx_log else None,
                "placebo_mean_dlog2tpm": round(float(np.mean(pla_log)), 4) if pla_log else None,
                "rtx_mean_dz": round(float(np.mean(rtx_d)), 4) if rtx_d else None,
                "placebo_mean_dz": round(float(np.mean(pla_d)), 4) if pla_d else None,
                "mwu_exact_p": mwu_p,
            }

    summary = {
        "n_quantified_samples": n_s,
        "n_patients": len(by_pt),
        "n_rtx_patients": sum(1 for v in by_pt.values() if v["arm"] == "RTX"),
        "n_placebo_patients": sum(1 for v in by_pt.values() if v["arm"] == "Placebo"),
        "matched_genes": matched,
        "arm_longitudinal_deltas": arm_deltas,
        "patient_trajectories": sample_table,
    }

    out_json = os.path.join(RESULTS_DIR, "tractiss_emtab15225_validation.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print(f"Quantified samples analyzed: {n_s} ({len(by_pt)} patients)")
    print("=== TRACTISS LONGITUDINAL DELTAS (dlog2(TPM+1)) ===")
    for mn in MODULES.keys():
        d16 = arm_deltas[mn]["W0_to_W16"]
        d48 = arm_deltas[mn]["W0_to_W48"]
        reb = arm_deltas[mn]["W16_to_W48"]
        print(
            f"  {mn:26s} | W0->16 RTX={d16['rtx_mean_dlog2tpm']} vs Pla={d16['placebo_mean_dlog2tpm']} (p={d16['mwu_exact_p']}) | "
            f"W0->48 RTX={d48['rtx_mean_dlog2tpm']} vs Pla={d48['placebo_mean_dlog2tpm']} (p={d48['mwu_exact_p']}) | "
            f"W16->48 RTX={reb['rtx_mean_dlog2tpm']} vs Pla={reb['placebo_mean_dlog2tpm']}"
        )


if __name__ == "__main__":
    main()
