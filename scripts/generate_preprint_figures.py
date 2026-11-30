import csv
import json
import os
import numpy as np
from scipy.integrate import solve_ivp
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS_DIR = os.path.join(BASE_DIR, "results")
FIG_DIR = os.path.join(BASE_DIR, "figures")
os.makedirs(FIG_DIR, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9.5,
    "axes.titlesize": 10.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 9.5,
    "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5,
    "legend.fontsize": 8.2,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.dpi": 300,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})

COL_RTX = "#0072B2"
COL_PLA = "#D55E00"
COL_POS = "#009E73"
COL_NEG = "#CC79A7"
COL_GRAY = "#7F7F7F"
COL_GOLD = "#E69F00"
COL_DARK = "#222222"


def save_fig(fig, stem):
    fig.savefig(os.path.join(FIG_DIR, f"{stem}.png"), dpi=300, bbox_inches="tight", pad_inches=0.28)
    fig.savefig(os.path.join(FIG_DIR, f"{stem}.pdf"), bbox_inches="tight", pad_inches=0.28)
    plt.close(fig)


def make_figure1():
    em = json.load(open(os.path.join(RESULTS_DIR, "emexp1883_falsification_results.json"), encoding="utf-8"))["log2_primary"]
    sf_pred = em["baseline_V0_prediction"]["SF36_Response"]
    dyn = em["paired_dynamics_V0_to_V5"]
    pts = em["paired_patient_trajectories"]

    fig, axes = plt.subplots(1, 3, figsize=(15.2, 4.7), gridspec_kw={"width_ratios": [1.05, 1.15, 1.05]})

    mod_order = [
        ("IFN_core", "Type I IFN core"),
        ("I_cyt_effector", "Composite I_cyt"),
        ("P_parenchyma", "Parenchyma (P)"),
        ("Apoptosis_Damage_pure", "Apoptosis / Damage"),
        ("D_damage_fibrosis", "Composite D (legacy)"),
        ("Fibrosis_ECM_pure", "ECM Fibrosis"),
        ("B_cell_core", "B-cell core"),
        ("I_reg_tolerance", "Treg tolerance"),
    ]
    labels = [x[1] for x in mod_order][::-1]
    aurocs = [sf_pred[x[0]]["auroc_higher_predicts_responder"] for x in mod_order][::-1]
    pvals = [sf_pred[x[0]]["perm_p_10k"] for x in mod_order][::-1]
    colors = [COL_POS if a >= 0.85 else (COL_PLA if a < 0.50 else COL_GRAY) for a in aurocs]

    y = np.arange(len(labels))
    axes[0].barh(y, aurocs, color=colors, alpha=0.88, height=0.65, edgecolor=COL_DARK, linewidth=0.5)
    axes[0].axvline(0.5, color=COL_DARK, linestyle="--", linewidth=0.9)
    axes[0].set_yticks(y)
    axes[0].set_yticklabels(labels)
    axes[0].set_xlim(0.0, 1.18)
    axes[0].set_xlabel("Baseline V0 AUROC (SF-36 Response)")
    axes[0].set_title("A. Baseline Predictor Falsification (N = 13)")
    for yi, a, pv in zip(y, aurocs, pvals):
        star = " *" if pv < 0.01 else ""
        axes[0].text(a + 0.02, yi, f"{a:.3f}{star}", va="center", fontsize=8.0, fontweight="bold" if pv < 0.01 else "normal")
    axes[0].text(0.52, 0.2, "* perm p = 0.0026", fontsize=7.8, color=COL_POS, fontweight="bold")

    dyn_mods = [
        ("Apoptosis_Damage_pure", "Apoptosis\n(paired\np=0.024*)"),
        ("Fibrosis_ECM_pure", "ECM Fib.\n(R vs NR\np=0.049*)"),
        ("I_cyt_effector", "Effector\nI_cyt"),
        ("B_cell_core", "B-cell\ncore"),
        ("P_parenchyma", "Parenchyma\nP"),
    ]
    x = np.arange(len(dyn_mods))
    w = 0.34
    r_means = [dyn[m[0]]["delta_any_resp_mean"] for m in dyn_mods]
    nr_means = [dyn[m[0]]["delta_non_resp_mean"] for m in dyn_mods]

    axes[1].bar(x - w / 2, r_means, width=w, color=COL_RTX, alpha=0.85, label="Any-Resp. (N=8)", edgecolor=COL_DARK, linewidth=0.5)
    axes[1].bar(x + w / 2, nr_means, width=w, color=COL_PLA, alpha=0.85, label="Non-resp. (N=3)", edgecolor=COL_DARK, linewidth=0.5)
    axes[1].axhline(0.0, color=COL_DARK, linewidth=0.8)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels([m[1] for m in dyn_mods], fontsize=6.8)
    axes[1].set_ylabel("Paired Change V5 - V0 (Z-score)")
    axes[1].set_title("B. Longitudinal Tissue Shift (N = 11 pairs)")
    axes[1].set_ylim(-0.78, 0.52)
    axes[1].legend(frameon=False, loc="lower right")

    for row in pts:
        x0 = row["IFN_core_V0_z"]
        y0 = row["Fibrosis_ECM_pure_V0_z"]
        x1 = row["IFN_core_V5_z"]
        y1 = row["Fibrosis_ECM_pure_V5_z"]
        is_r = row["any_resp"] == 1
        col = COL_RTX if is_r else COL_PLA
        axes[2].annotate(
            "", xy=(x1, y1), xytext=(x0, y0),
            arrowprops=dict(arrowstyle="->", color=col, lw=1.5, alpha=0.85),
        )
        axes[2].scatter([x0], [y0], color=col, s=36, edgecolor=COL_DARK, linewidth=0.6, zorder=4)
    axes[2].scatter([], [], color=COL_RTX, edgecolor=COL_DARK, label="Responder (V0 -> V5)")
    axes[2].scatter([], [], color=COL_PLA, edgecolor=COL_DARK, label="Non-responder (V0 -> V5)")
    axes[2].axvline(0.0, color=COL_GRAY, linestyle=":", linewidth=0.8)
    axes[2].axhline(0.0, color=COL_GRAY, linestyle=":", linewidth=0.8)
    axes[2].set_xlim(-1.90, 1.75)
    axes[2].set_ylim(-0.90, 1.88)
    axes[2].set_xlabel("Type I IFN Core (Z-score)")
    axes[2].set_ylabel("ECM Fibrosis Program (Z-score)")
    axes[2].set_title("C. Individual Phase-Space Trajectories")
    axes[2].annotate("Reversible\nhigh-IFN/ECM", xy=(0.75, 0.55), xytext=(0.12, 1.48),
                     fontsize=7.6, color=COL_RTX, fontweight="bold",
                     arrowprops=dict(arrowstyle="->", color=COL_RTX, lw=0.9))
    axes[2].annotate("Low-IFN\nfibrosis rise", xy=(-0.55, 0.05), xytext=(-1.78, 0.85),
                     fontsize=7.6, color=COL_PLA, fontweight="bold",
                     arrowprops=dict(arrowstyle="->", color=COL_PLA, lw=0.9))
    axes[2].legend(frameon=False, loc="upper left", fontsize=7.6)

    fig.suptitle("Figure 1. A Priori Specified Longitudinal Falsification in Corticosteroid-Free Cohort (E-MEXP-1883)", y=0.985, fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    save_fig(fig, "Figure1_EMEXP1883_Falsification")


def make_figure2():
    val = json.load(open(os.path.join(RESULTS_DIR, "tractiss_emtab15225_validation.json"), encoding="utf-8"))
    rows = val["patient_trajectories"]
    by_pt = {}
    for r in rows:
        by_pt.setdefault(r["patient_id"], {"arm": r["arm"], "w": {}})
        by_pt[r["patient_id"]]["w"][int(r["week"])] = r

    panels = [
        ("CD20_Bcell_target", "A. Tissue CD20+ B Cells", "W16 p=0.413 | W48 p=0.0159*"),
        ("Plasma_cell_longlived", "B. Long-Lived Plasma Cells", "W16 p=0.905 | W48 p=0.730 (ns)"),
        ("IFN_core", "C. Type I IFN Signature", "W16 p=0.556 | W48 p=0.905 (ns)"),
        ("Immunofibroblast_ELS_niche", "D. ELS Immunofibroblast Niche", "W16->48 trend (p=0.905 ns)"),
        ("Apoptosis_Damage_pure", "E. Tissue Apoptosis / Damage", "W16 p=0.0318* | W48 p=0.111"),
        ("Fibrosis_ECM_pure", "F. ECM Fibrosis Program", "W48 RTX -0.045 vs Pla +0.173"),
    ]

    fig, axes = plt.subplots(2, 3, figsize=(14.8, 8.2), sharex=True)
    weeks = np.array([0, 16, 48])

    for ax, (mod, title, p_txt) in zip(axes.ravel(), panels):
        col_key = f"{mod}_log2tpm"
        for arm, col, lbl in [("RTX", COL_RTX, "Rituximab (N=5)"), ("Placebo", COL_PLA, "Placebo (N=4)")]:
            trajs = []
            for pid, info in sorted(by_pt.items()):
                if info["arm"] != arm:
                    continue
                vals = np.array([info["w"][wk][col_key] for wk in weeks], dtype=float)
                delta = vals - vals[0]
                trajs.append(delta)
                ax.plot(weeks, delta, color=col, alpha=0.28, linewidth=1.1, marker="o", markersize=3.5)
            arr = np.vstack(trajs)
            mean_v = np.mean(arr, axis=0)
            sem_v = np.std(arr, axis=0, ddof=1) / np.sqrt(arr.shape[0])
            ax.errorbar(weeks, mean_v, yerr=sem_v, color=col, linewidth=2.4, marker="o", markersize=6, capsize=3.5, label=lbl, zorder=5)

        ax.axhline(0.0, color=COL_DARK, linestyle="--", linewidth=0.7, alpha=0.6)
        ax.axvspan(0, 2, color="#B0D4F1", alpha=0.35)
        ax.axvspan(24, 26, color="#B0D4F1", alpha=0.35)
        ax.set_title(title, pad=8)
        ax.text(0.03, 0.93, p_txt, transform=ax.transAxes, fontsize=8.0, fontweight="bold" if "*" in p_txt else "normal",
                color=COL_RTX if "*" in p_txt else COL_DARK, va="top",
                bbox=dict(boxstyle="round,pad=0.22", facecolor="#F7F9FB", edgecolor="#D0D7DE", linewidth=0.6))
        ax.set_xticks([0, 16, 24, 48])
        ax.set_xlim(-3, 52)

    axes[0, 0].set_ylabel("Change from Week 0 (log2 TPM)")
    axes[1, 0].set_ylabel("Change from Week 0 (log2 TPM)")
    for ax in axes[1, :]:
        ax.set_xlabel("Trial Week (shaded: RTX courses W0-2 & W24-26)")
    axes[0, 0].legend(frameon=False, loc="lower left")

    fig.suptitle("Figure 2. TRACTISS Double-Blind RCT Longitudinal Salivary Gland Trajectories (27/27 Complete Samples)", y=0.995, fontsize=12.0, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.97])
    save_fig(fig, "Figure2_TRACTISS_RCT_Longitudinal")


def make_figure3():
    em = json.load(open(os.path.join(RESULTS_DIR, "emexp1883_falsification_results.json"), encoding="utf-8"))["log2_primary"]["paired_dynamics_V0_to_V5"]
    tr = json.load(open(os.path.join(RESULTS_DIR, "tractiss_emtab15225_validation.json"), encoding="utf-8"))["arm_longitudinal_deltas"]

    mods = [
        ("CD20_Bcell_target", "B_cell_core", "CD20+ B Cells"),
        ("Immunofibroblast_ELS_niche", None, "ELS Immunofibroblasts"),
        ("Apoptosis_Damage_pure", "Apoptosis_Damage_pure", "Apoptosis / Damage"),
        ("Fibrosis_ECM_pure", "Fibrosis_ECM_pure", "ECM Fibrosis"),
        ("Plasma_cell_longlived", None, "Long-Lived Plasma Cells"),
        ("IFN_core", "IFN_core", "Type I IFN Core"),
        ("P_parenchyma", "P_parenchyma", "Parenchyma (P)"),
    ]

    em_manual = {
        "CD20_Bcell_target": -0.155,
        "Immunofibroblast_ELS_niche": -0.208,
        "Plasma_cell_longlived": 0.109,
    }

    mat = np.zeros((len(mods), 3))
    ann = []
    for i, (tr_k, em_k, _) in enumerate(mods):
        v_em = em_manual[tr_k] if tr_k in em_manual else em[em_k]["delta_mean_z"]
        v_w16 = tr[tr_k]["W0_to_W16"]["rtx_mean_dlog2tpm"] - tr[tr_k]["W0_to_W16"]["placebo_mean_dlog2tpm"]
        v_w48 = tr[tr_k]["W0_to_W48"]["rtx_mean_dlog2tpm"] - tr[tr_k]["W0_to_W48"]["placebo_mean_dlog2tpm"]
        mat[i, :] = [v_em, v_w16, v_w48]

        p16 = tr[tr_k]["W0_to_W16"]["mwu_exact_p"]
        p48 = tr[tr_k]["W0_to_W48"]["mwu_exact_p"]
        s0 = f"{v_em:+.2f}" + ("*" if tr_k == "Apoptosis_Damage_pure" else "")
        s1 = f"{v_w16:+.2f}" + ("*" if p16 is not None and p16 < 0.05 else "")
        s2 = f"{v_w48:+.2f}" + ("*" if p48 is not None and p48 < 0.05 else "")
        ann.append([s0, s1, s2])

    fig, ax = plt.subplots(figsize=(8.6, 5.2))
    im = ax.imshow(mat, cmap="RdBu_r", vmin=-1.5, vmax=1.5, aspect="auto")
    ax.set_yticks(np.arange(len(mods)))
    ax.set_yticklabels([m[2] for m in mods], fontsize=9.5)
    ax.set_xticks([0, 1, 2])
    ax.set_xticklabels([
        "Cohort 1: E-MEXP-1883\n1-Course RTX (dZ, N=11)",
        "Cohort 2: TRACTISS W16\n1-Course RTX-Pla (dlog2)",
        "Cohort 2: TRACTISS W48\n2-Course RTX-Pla (dlog2)",
    ], fontsize=9.0)

    for i in range(len(mods)):
        for j in range(3):
            val = mat[i, j]
            tc = "white" if abs(val) > 0.78 else COL_DARK
            ax.text(j, i, ann[i][j], ha="center", va="center", color=tc, fontsize=9.5,
                    fontweight="bold" if "*" in ann[i][j] else "normal")

    cbar = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.04)
    cbar.set_label("Treatment Shift (Negative = Suppression vs Baseline/Placebo)")
    ax.set_title("Figure 3. Cross-Cohort Directional Replication Across Independent Platforms (* p < 0.05)", pad=12)
    fig.tight_layout()
    save_fig(fig, "Figure3_CrossCohort_Consistency")


def make_figure4():
    v42 = json.load(open(os.path.join(RESULTS_DIR, "tractiss_model_v4_2_mass_action_loocv.json"), encoding="utf-8"))
    sc_rows = list(csv.DictReader(open(os.path.join(RESULTS_DIR, "tractiss_sample_module_scores.csv"), encoding="utf-8-sig")))

    fig, axes = plt.subplots(1, 3, figsize=(15.4, 4.7), gridspec_kw={"width_ratios": [0.95, 1.10, 1.15]})

    svals = np.array(v42["jacobian_singular_values"], dtype=float)
    svals_norm = svals / svals[0]
    p_names = [f"SV {i+1}" for i in range(len(svals_norm))]
    x = np.arange(len(svals_norm))
    axes[0].bar(x, svals_norm, color=COL_RTX, alpha=0.85, width=0.58, edgecolor=COL_DARK, linewidth=0.6)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(p_names, fontsize=8.5)
    axes[0].set_ylabel("Normalized Jacobian Singular Value (s_i / s_1)")
    axes[0].set_title("A. Structural Identifiability (Jacobian SVD)")
    axes[0].set_ylim(0, 1.18)
    for xi, val in zip(x, svals_norm):
        axes[0].text(xi, val + 0.025, f"{val:.2f}", ha="center", fontsize=8.0, fontweight="bold")
    axes[0].text(0.24, 0.93, f"6 params | Jac cond = {v42['jacobian_condition_number']:.2f} (FIM = {v42['fim_condition_number']:.1f})\nDyn 4-mod (72 obs): r=0.463, R2=+0.184\nExact patient-block perm p = 0.0173",
                 transform=axes[0].transAxes, fontsize=7.1, color=COL_POS, fontweight="bold",
                 va="top", bbox=dict(boxstyle="round,pad=0.25", facecolor="#F0FAF5", edgecolor=COL_POS, linewidth=0.7))

    import sys
    sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
    import fit_model_v4_2_mass_action as m42
    complete = m42.load_complete3()
    pt_data = {pid: {"arm": info["arm"], "obs": np.array([m42.extract_vec(info["weeks"][wk]) for wk in (0, 16, 48)])}
               for pid, info in sorted(complete.items())}

    var_colors = {0: COL_RTX, 1: COL_GOLD, 4: COL_PLA, 5: COL_POS}
    var_labels = {0: "CD20 B-cell", 1: "ELS Immunofib.", 4: "ECM Fibrosis", 5: "Apoptosis"}
    all_o, all_p = [], []
    plotted = set()
    for held in sorted(pt_data.keys()):
        train = {k: v for k, v in pt_data.items() if k != held}
        opt_cv, fb_cv = m42.fit_on_patients(train)
        info = pt_data[held]
        sched = m42.RTX_SCHEDULE if info["arm"] == "RTX" else ()
        obs = info["obs"]
        pred = m42.sim_patient(obs[0], opt_cv.x, fb_cv, sched)
        d_o = obs[1:, :] - obs[0:1, :]
        d_p = pred[1:, :] - obs[0:1, :]
        all_o.extend(d_o.ravel())
        all_p.extend(d_p.ravel())
        for vi in (0, 1, 4, 5):
            lbl = var_labels[vi] if vi not in plotted else None
            plotted.add(vi)
            axes[1].scatter(d_p[:, vi], d_o[:, vi], color=var_colors[vi], s=32, alpha=0.82, edgecolor=COL_DARK, linewidth=0.4, label=lbl)

    axes[1].plot([-1.5, 1.5], [-1.5, 1.5], color=COL_DARK, linestyle="--", linewidth=0.9)
    axes[1].axhline(0, color=COL_GRAY, linestyle=":", linewidth=0.7)
    axes[1].axvline(0, color=COL_GRAY, linestyle=":", linewidth=0.7)
    axes[1].set_xlim(-1.4, 1.1)
    axes[1].set_ylim(-1.85, 2.65)
    axes[1].set_xlabel("Out-of-Sample LOOCV Predicted Change")
    axes[1].set_ylabel("Observed Change (log2 TPM)")
    axes[1].set_title("B. Strict LOOCV (72 dyn obs: r=0.463, pt-perm p=0.017)")
    axes[1].legend(frameon=False, loc="upper left", fontsize=7.8)

    pv = v42["per_variable_loocv"]
    v_order = [
        ("CD20_Bcell", "CD20 B-cell\n(r=+0.639*)"),
        ("Apoptosis_Damage", "Apoptosis\n(r=+0.442)"),
        ("Immunofibroblast_ELS", "ELS Fib.\n(r=+0.397)"),
        ("Fibrosis_ECM", "ECM Fib.\n(r=+0.281)"),
    ]
    x2 = np.arange(len(v_order))
    w = 0.35
    null_vals = [pv[k[0]]["null_zero_rmse"] for k in v_order]
    cv_vals = [pv[k[0]]["loocv_rmse"] for k in v_order]
    axes[2].bar(x2 - w / 2, null_vals, width=w, color=COL_GRAY, alpha=0.65, label="Null (0-change)", edgecolor=COL_DARK, linewidth=0.5)
    axes[2].bar(x2 + w / 2, cv_vals, width=w, color=COL_RTX, alpha=0.88, label="Model v4.2 LOOCV", edgecolor=COL_DARK, linewidth=0.5)
    axes[2].set_xticks(x2)
    axes[2].set_xticklabels([k[1] for k in v_order], fontsize=8.0)
    axes[2].set_ylabel("RMSE (log2 TPM)")
    axes[2].set_title("C. Per-Module LOOCV vs Null Benchmark")
    axes[2].set_ylim(0, 1.05)
    for xi, nv, cv in zip(x2, null_vals, cv_vals):
        pct = (1.0 - cv / nv) * 100.0
        y_lbl = max(cv, nv) + 0.025 if (nv - cv) < 0.07 else cv + 0.028
        x_lbl = xi + w / 2 + (0.045 if (nv - cv) >= 0.07 else 0.01)
        axes[2].text(x_lbl, y_lbl, f"-{pct:.1f}%", ha="center", fontsize=7.4, color=COL_RTX, fontweight="bold")
    axes[2].legend(frameon=False, loc="upper right")

    fig.suptitle("Figure 4. Identifiable First-Principles Model v4.2: Strict LOOCV on Full 27-Sample TRACTISS RCT", y=0.985, fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    save_fig(fig, "Figure4_Model_v42_LOOCV_Identifiability")


def make_figure5():
    v4_th = json.load(open(os.path.join(RESULTS_DIR, "model_v4_first_principles_analysis.json"), encoding="utf-8"))
    v42 = json.load(open(os.path.join(RESULTS_DIR, "tractiss_model_v4_2_mass_action_loocv.json"), encoding="utf-8"))

    fig, axes = plt.subplots(1, 3, figsize=(15.4, 4.7), gridspec_kw={"width_ratios": [1.0, 1.15, 1.05]})

    g = 0.08
    K = 0.45
    a_auto = 0.055
    s_mech = 1.0
    s_crit = (2.0 * g * K / a_auto - 1.0) / s_mech
    s_grid = np.linspace(0.0, 0.70, 300)
    s_hi, f_hi, s_un, f_un = [], [], [], []
    for sv in s_grid:
        A = a_auto * (1.0 + s_mech * sv)
        disc = (A / g) ** 2 - 4.0 * K * K
        if disc >= 0.0:
            s_hi.append(sv * 100.0)
            f_hi.append(0.5 * (A / g + np.sqrt(disc)))
            s_un.append(sv * 100.0)
            f_un.append(0.5 * (A / g - np.sqrt(disc)))

    axes[0].plot(s_grid * 100.0, np.zeros_like(s_grid), color=COL_POS, linewidth=2.5, label="Healthy F*=0 (stable)")
    axes[0].plot(s_hi, f_hi, color=COL_PLA, linewidth=2.5, label="Autonomous fibrosis F*+ (stable)")
    axes[0].plot(s_un, f_un, color=COL_DARK, linestyle="--", linewidth=1.6, label="Separatrix F*- (unstable)")
    axes[0].axvline(s_crit * 100.0, color=COL_GOLD, linestyle=":", linewidth=1.8)
    axes[0].scatter([s_crit * 100.0], [K], color=COL_GOLD, s=55, edgecolor=COL_DARK, zorder=6)
    axes[0].text(s_crit * 100.0 + 1.5, 0.12, f"S_crit = {s_crit*100:.1f}%\n(Saddle-Node)", fontsize=8.0, color="#9A6700", fontweight="bold")
    axes[0].set_xlabel("Irreversible Scar Fraction S (%)")
    axes[0].set_ylabel("Equilibrium Active Fibrosis F* (at IFN=0)")
    axes[0].set_title("A. Analytic Bifurcation (Theory)")
    axes[0].set_ylim(-0.08, 1.25)
    axes[0].legend(frameon=False, loc="upper left", fontsize=7.6)

    import sys
    sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
    import fit_model_v4_2_mass_action as m42
    complete = m42.load_complete3()
    rtx_y0 = np.mean([m42.extract_vec(info["weeks"][0]) for info in complete.values() if info["arm"] == "RTX"], axis=0)
    theta = np.array(v42["fitted_params_full"], dtype=float)
    fb = tuple(v42["f_bounds_train_full"])

    regimens = [
        ("Placebo\n(Natural)", (), (), (), ()),
        ("TRACTISS\nRTX Only", (0, 14, 168, 182), (), (), ()),
        ("Sync Pulse:\nRTX+IFN+PC", (0, 14, 56, 98), (0, 14, 28, 42, 56, 70, 84, 98), (), (0, 14, 56, 98)),
        ("Quad Pulse:\n+Anti-Fib", (0, 14, 56, 98), (0, 14, 28, 42, 56, 70, 84, 98), (0, 14, 28, 42, 56, 70, 84, 98), (0, 14, 56, 98)),
    ]
    t_eval = np.array([0.0, 112.0, 336.0])
    dB, dI, dPl, dF = [], [], [], []
    for _, rd, id_, fd, pd in regimens:
        pr = m42.sim_patient(rtx_y0, theta, fb, rd, ifn_days=id_, fib_days=fd, pc_days=pd, t_eval=t_eval)
        d = (pr[2] - pr[0]) / np.maximum(pr[0], 1e-6) * 100.0
        dB.append(d[0])
        dPl.append(d[2])
        dI.append(d[3])
        dF.append(d[4])

    x = np.arange(len(regimens))
    w = 0.19
    axes[1].bar(x - 1.5 * w, dB, width=w, color=COL_RTX, label="CD20 B-cell", edgecolor=COL_DARK, linewidth=0.4)
    axes[1].bar(x - 0.5 * w, dPl, width=w, color=COL_NEG, label="Long-lived Plasma", edgecolor=COL_DARK, linewidth=0.4)
    axes[1].bar(x + 0.5 * w, dI, width=w, color=COL_GOLD, label="Type I IFN", edgecolor=COL_DARK, linewidth=0.4)
    axes[1].bar(x + 1.5 * w, dF, width=w, color=COL_PLA, label="ECM Fibrosis", edgecolor=COL_DARK, linewidth=0.4)
    axes[1].axhline(0.0, color=COL_DARK, linewidth=0.8)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels([r[0] for r in regimens], fontsize=7.8)
    axes[1].set_ylim(-108, 22)
    axes[1].set_ylabel("Predicted W48 Relative Change (% of log2 TPM)")
    axes[1].set_title("B. Counterfactual Model Prediction (W48)")
    axes[1].legend(frameon=False, ncol=2, loc="lower left", fontsize=7.4)

    axes[2].set_xlim(0, 10)
    axes[2].set_ylim(0, 10)
    axes[2].axis("off")
    axes[2].set_title("C. Falsifiable Preclinical Mouse Study Design")
    arms = [
        (7.8, "Arm 1: Vehicle Control (n=10-12)", "#EAECEF", "Natural ELS + IFN + fibrosis progression"),
        (5.6, "Arm 2: Anti-CD20 Alone (n=10-12)", "#D6EAF8", "B-cell drop; persistent PC/IFN -> relapse"),
        (3.4, "Arm 3: Sync Anti-CD20 + IFN/JAK (+/- PC)", "#D5F5E3", "Finite 90d pulse -> test off-drug remission"),
        (1.2, "Arm 4: Arm 3 + Anti-Fibrotic (Late Scar)", "#FCF3CF", "Test S_crit reversal in low-IFN/high-scar"),
    ]
    for y0, title_a, bg, desc in arms:
        rect = patches.FancyBboxPatch((0.2, y0), 9.6, 1.65, boxstyle="round,pad=0.15", facecolor=bg, edgecolor=COL_DARK, linewidth=0.8)
        axes[2].add_patch(rect)
        axes[2].text(0.5, y0 + 1.15, title_a, fontsize=8.3, fontweight="bold", color=COL_DARK)
        axes[2].text(0.5, y0 + 0.42, desc, fontsize=7.6, color="#333333")
    axes[2].text(5.0, 0.25, "Endpoints (off-drug D60-120): salivary flow, ELS area, Sirius Red fibrosis",
                 ha="center", fontsize=7.1, style="italic", color=COL_DARK)

    fig.suptitle("Figure 5. Preclinical Mechanistic Predictions & Falsifiable Experimental Blueprint (Model Hypothesis)", y=0.985, fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    save_fig(fig, "Figure5_Preclinical_Hypothesis_Multitarget_Pulse")


def main():
    make_figure1()
    make_figure2()
    make_figure3()
    make_figure4()
    make_figure5()
    print("Generated all 5 figures (PNG 300dpi + PDF) in:", FIG_DIR)


if __name__ == "__main__":
    main()
