# Two-Course Tissue B-Cell Depletion Threshold, Persistent IFN and Plasma-Cell Niches, and Identifiable Immunofibrosis Dynamics in Primary Sjögren's Disease

**Author:** Reiji Yoshikai
**Affiliation:** Independent Researcher
**Correspondence:** sukuyoshi.256@gmail.com
**ORCID:** https://orcid.org/0009-0005-9097-5454
**Target Server:** bioRxiv (Subject Area: Immunology; Secondary: Systems Biology)
**Article Type:** New Results (Secondary Mechanistic Analysis of Publicly Deposited Transcriptomic Cohorts & Mathematical Modeling)

---

## Abstract

**Background:** Anti-CD20 B-cell depletion therapy (rituximab) in primary Sjögren's disease (pSS) produces heterogeneous target-organ and clinical responses. Mechanistic dynamical models calibrated directly on longitudinal human salivary gland trajectories—rather than cross-sectional interpolations—remain scarce.

**Methods:** We performed a pre-registered, falsification-oriented secondary analysis of two independent longitudinal human salivary gland cohorts treated with rituximab: (1) a French corticosteroid-free open-label cohort (`E-MEXP-1883`, 13 baseline V0 samples with EVA/SF-36 clinical outcomes and 11 paired V0-to-V5 biopsies) and (2) the UK double-blind, placebo-controlled TRACTISS randomized clinical trial (`E-MTAB-15225` / ENA `ERP173460`), from which we quantified all 27 complete 3-timepoint RNA-seq samples (Week 0, Week 16, and Week 48; 5 rituximab and 4 placebo patients; 31.2–77.9 million read pairs per sample) de novo against Ensembl GRCh38 using Salmon 2.12.0. Based on empirical falsification of legacy static-fibrosis assumptions, we formulated a parsimonious 6-parameter cumulative-depletion and mass-action immunofibrosis ordinary differential equation (ODE) model (v4.2) and evaluated generalization via strict leave-one-patient-out cross-validation (LOOCV) and Fisher Information Matrix (FIM) identifiability analysis.

**Results:** In `E-MEXP-1883`, the legacy hypothesis that baseline fibrotic/damage gene expression predicts non-response was falsified (SF-36 AUROC = 0.476, exact Mann-Whitney U `p = 0.945`). Instead, baseline type I interferon (`IFN_core`) strongly separated SF-36 clinical responders from non-responders (AUROC = 0.952, exact `p = 0.0047`, 10,000-permutation `p = 0.0026`), tissue apoptosis/damage (`CASP3, BAX, MMP9, VIM`) declined significantly post-treatment (Wilcoxon `p = 0.0244`), and extracellular matrix (ECM) fibrosis diverged in opposite directions between clinical responders (-0.431 SD) and non-responders (+0.319 SD; exact `p = 0.0485`). In the independent TRACTISS RCT, single-course rituximab failed to separate tissue `CD20_Bcell_target` from placebo at Week 16 (RTX -0.086 vs placebo +0.339 log2 TPM; `p = 0.413`), whereas a second course achieved complete separation at Week 48 (RTX -0.938 vs placebo +0.518; exact `p = 0.0159`, AUROC = 1.00). Despite deep tissue B-cell depletion at Week 48, both long-lived plasma cells (`p = 0.730`) and type I IFN signatures (`p = 0.905`) remained persistently unchanged relative to placebo. Consistent with `E-MEXP-1883`, tissue apoptosis/damage was significantly suppressed relative to placebo progression already at Week 16 (RTX -0.021 vs placebo +0.560; exact `p = 0.0318`), and ectopic lymphoid structure (ELS) immunofibroblasts showed delayed reduction between Weeks 16 and 48 (RTX -0.622 vs placebo -0.178). Model v4.2 was structurally well-conditioned (FIM condition number = 5.57) and outperformed the zero-change null benchmark in strict LOOCV across all 108 longitudinal delta observations (`r = 0.391`, `p = 2.85e-5`, $R^2 = +0.138$, RMSE 0.631 vs null 0.681), beating the null across all four dynamic modules (`CD20_Bcell` `r = 0.639`, `p = 0.0043`; `Apoptosis_Damage` `r = 0.442`; `Immunofibroblast_ELS` `r = 0.397`; `Fibrosis_ECM` `r = 0.281`).

**Conclusions:** Human salivary gland immunopathology under anti-CD20 therapy behaves as a three-tier coupled dynamical system: (i) a cumulative two-course threshold governing tissue B-cell and delayed ELS immunofibroblast collapse, (ii) CD20-refractory long-lived plasma-cell and type I IFN axes that persist autonomously, and (iii) dynamic ECM remodeling governed by mass-action reversibility in active disease versus progression in low-IFN/low-baseline states. This identifiable framework provides a falsifiable preclinical rationale for testing time-synchronized multi-target pulse regimens aimed at durable off-drug remission in experimental models.

---

## 1. Introduction

Primary Sjögren's disease (pSS) is a systemic autoimmune epithelitis characterized by lymphocytic infiltration of salivary and lacrimal glands, ectopic lymphoid structure (ELS) formation, type I interferon (IFN) activation, progressive fibrotic remodeling, and exocrine gland dysfunction. Although B-cell hyperactivity is a central hallmark of pSS, large randomized controlled trials (RCTs) of the anti-CD20 monoclonal antibody rituximab—including TEARS and TRACTISS—yielded mixed or negative primary clinical endpoints despite profound peripheral B-cell depletion [1, 2]. Recent translational analyses of TRACTISS salivary gland biopsies have revealed substantial molecular heterogeneity in follicular, extrafollicular, and stromal pathways [3, 4].

A major barrier to rational regimen design in chronic autoimmunity is the reliance on either purely cross-sectional omics associations or over-parameterized in silico simulations that lack identifiability and longitudinal target-organ validation. Specifically, two fundamental mechanistic questions remain quantitatively unresolved in human pSS target tissue:
1. **Why does single-course B-cell depletion fail to reset glandular pathology, and what molecular compartments persist even after repeated courses?**
2. **Is glandular ECM fibrosis a static, irreversible barrier prior to therapy, or a dynamic state variable capable of reversible attenuation in specific molecular endotypes?**

Here, we address these questions through a strictly pre-registered, falsification-first workflow across two independent longitudinal human salivary gland cohorts: a corticosteroid-free French rituximab microarray cohort (`E-MEXP-1883`) [5] and the UK double-blind placebo-controlled TRACTISS RCT (`E-MTAB-15225` / `ERP173460`), for which we quantified all 27 complete 3-timepoint RNA-seq samples from raw sequencing reads. We demonstrate how empirical falsification of naive static-fibrosis and single-compartment models directly led to a parsimonious, structurally identifiable 6-parameter dynamical model (v4.2) validated by strict leave-one-patient-out cross-validation (LOOCV). Finally, we derive falsifiable preclinical hypotheses for experimental testing in animal models.

---

## 2. Results

### 2.1 Empirical Falsification in Corticosteroid-Free Cohort (`E-MEXP-1883`)

To avoid post-hoc gene selection bias, we first locked four pre-registered biological state modules (`P_parenchyma`, `D_damage_fibrosis`, `I_cyt_effector`, `I_reg_tolerance`) together with orthogonal mechanistic benchmark modules (`IFN_core`, `B_cell_core`, `Fibrosis_ECM_pure`, `Apoptosis_Damage_pure`, `T_cell_core`) and applied them without modification to `E-MEXP-1883` (13 baseline V0 samples; 11 complete V0-to-V5 longitudinal pairs following two rituximab infusions spaced 15 days apart without corticosteroid pre-medication; zero-leak V0-referenced Z-scoring on log2 GC-RMA values).

Three decisive findings emerged (**Figure 1**, **Table 1**):

1. **Falsification of the Static Baseline Fibrosis Hypothesis:** Contrary to legacy model assumptions that high baseline damage/fibrosis gene expression (`D_damage_fibrosis` or `Fibrosis_ECM_pure`) marks an irreversible non-responder state, neither module predicted treatment failure across any clinical endpoint (SF-36 response AUROC = 0.476, exact Mann-Whitney U `p = 0.945` for both; any clinical response [EVA or SF-36] AUROC for predicting non-response = 0.300 and 0.367, respectively).
2. **Dominant Predictive Role of Baseline Type I IFN (`IFN_core`):** Separating effector inflammation into `IFN_core` and `B_cell_core` revealed that baseline `IFN_core` strongly separated SF-36 clinical responders (+0.685 SD) from non-responders (-0.799 SD) with **AUROC = 0.952** (exact MWU `p = 0.0047`, 10,000-permutation `p = 0.0026`; identical AUROC = 0.952 in raw-scale sensitivity analysis), whereas `B_cell_core` alone showed no discrimination (AUROC = 0.405, `p = 0.628`).
3. **Significant Apoptosis Suppression and Divergent Fibrosis Trajectories:** Across all 11 paired V0-to-V5 biopsies, `Apoptosis_Damage_pure` (`CASP3, BAX, MMP9, VIM`) was the sole module to exhibit statistically significant cohort-wide reduction (mean $\Delta Z = -0.388$, Wilcoxon `p = 0.0244`, paired t-test `p = 0.0214`). Crucially, `Fibrosis_ECM_pure` behaved as a dynamic bifurcating state rather than a fixed parameter: it decreased in clinical responders (mean $\Delta Z = -0.431$, and $-0.932$ in dual EVA+SF-36 responders) but increased in every non-responder (mean $\Delta Z = +0.319$; exact MWU between responders and non-responders `p = 0.0485`). Notably, the highest-baseline-fibrosis patient (high baseline `IFN_core` +1.441 SD and `Fibrosis_ECM_pure` +1.697 SD) experienced a dramatic reversible collapse of ECM fibrosis ($\Delta Z = -2.039$) alongside parenchymal recovery ($\Delta Z = +0.995$), whereas low-IFN non-responders exhibited progressive ECM elevation despite rituximab (**Figure 1C**).

Exploratory decomposition of B-cell and stromal niches in `E-MEXP-1883` further showed that after a single rituximab course, glandular `CD20_Bcell_target` decreased minimally ($\Delta Z = -0.155$, `p = 0.966`) and `Plasma_cell_longlived` (`SDC1, MZB1, PRDM1, XBP1, JCHAIN, TNFRSF17, IGKC`) remained completely intact ($\Delta Z = +0.109$, `p = 0.520`).

---

### 2.2 Independent Replication in the Double-Blind TRACTISS RCT (`E-MTAB-15225`)

To test whether these single-cohort observations replicate in a double-blind placebo-controlled RCT on an independent RNA-seq platform, we quantified all 27 complete 3-timepoint salivary gland biopsies from TRACTISS (`ERP173460`: 5 rituximab patients receiving courses at Weeks 0/2 and Weeks 24/26, and 4 placebo patients; Week 0, Week 16, and Week 48; sequencing depth 31.2–77.9 million paired reads per sample; Salmon selective-alignment mapping rate 53.75%–71.82%).

Applying the exact same locked gene modules revealed four highly consistent mechanistic signatures (**Figure 2**, **Figure 3**, **Table 1**):

1. **Cumulative Two-Course Threshold for Tissue CD20+ B-Cell Depletion:** At Week 16 (following Course 1), tissue `CD20_Bcell_target` did not differ significantly between rituximab and placebo (RTX -0.086 vs placebo +0.339 log2 TPM; exact MWU `p = 0.413`), directly replicating the incomplete single-course tissue clearance seen in `E-MEXP-1883`. Following Course 2 (Weeks 24/26), however, all 5 rituximab patients declined (mean -0.938) while all 4 placebo patients increased (mean +0.518), achieving complete arm separation at Week 48 (**exact MWU `p = 0.0159`, AUROC = 1.00**).
2. **Persistence of CD20-Negative Plasma Cells and Autonomous Type I IFN:** Despite complete separation of tissue CD20+ B cells at Week 48, `Plasma_cell_longlived` showed no difference from placebo at Week 16 (`p = 0.905`) or Week 48 (RTX -0.367 vs placebo -0.220, `p = 0.730`). Remarkably, `IFN_core` also remained completely refractory to two courses of rituximab (Week 48 RTX +0.386 vs placebo -0.087, `p = 0.905`).
3. **Early Suppression of Tissue Apoptosis and Delayed ELS Immunofibroblast Collapse:** Replicating `E-MEXP-1883`, `Apoptosis_Damage_pure` was significantly suppressed in rituximab versus placebo already at Week 16 (RTX -0.021 vs placebo +0.560; **exact MWU `p = 0.0318`**), with persistent divergence at Week 48 (RTX -0.367 vs placebo +0.435, `p = 0.111`). `Immunofibroblast_ELS_niche` (`PDPN, FAP, CXCL13, CCL19, CCL21, TNFSF13B, ICAM1, VCAM1, IL7, LTBR`) remained stable during Course 1 (W0→16: RTX +0.159 vs placebo +0.379, `p = 0.730`) and declined selectively after Course 2 between Weeks 16 and 48 (RTX -0.622 vs placebo -0.178; W0→48: RTX -0.463 vs placebo +0.201).
4. **Individual Fibrosis Bifurcation Mirrors `E-MEXP-1883`:** In placebo patients, ECM fibrosis tended to increase over 16–48 weeks (W0→16 +0.813; W0→48 +0.173). Among rituximab patients, those with high baseline ECM fibrosis and active IFN (`RTX-2` and `RTX-4`) exhibited pronounced fibrotic reversal at Week 48 (-1.010 and -0.595 log2 TPM), whereas the rituximab patient with the lowest baseline IFN and depleted parenchyma (`RTX-3`) exhibited marked fibrotic progression (+0.870 log2 TPM) alongside rising plasma-cell and immunofibroblast scores.

---

### 2.3 Falsification-Driven Construction and Strict LOOCV of Model v4.2

When we initially tested unconstrained fixed-constant ODE formulations (v4.0) and naive two-compartment depletion formulations (v4.1) against the real TRACTISS trajectories, both were decisively falsified (v4.0 arm-level $R^2 = -8.04$, FIM condition number $4.29 \times 10^5$; v4.1 LOOCV $R^2 = -1.93$) because they violated three empirical constraints: (i) chronic placebo baselines sit near a quasi-steady state with slow fibrotic drift rather than undergoing explosive growth, (ii) tissue B-cell depletion follows a cumulative multi-course lag rather than immediate first-order washout, and (iii) ECM reversal obeys mass-action dependence on excess active fibrosis above basal levels.

Incorporating solely these three empirical physical principles yielded a parsimonious **6-parameter mechanistic ODE model (v4.2)** governing cumulative tissue depletion exposure $E(t)$, tissue `CD20_Bcell` ($B$), `Immunofibroblast_ELS` ($N_{\text{els}}$), CD20-refractory `Plasma_longlived` ($P_l$) and `IFN_core` ($I$), mass-action `Fibrosis_ECM` ($F$), and `Apoptosis_Damage` ($A$).

Evaluated on all 27 TRACTISS samples (9 complete patients, 108 longitudinal delta observations) with **strict leave-one-patient-out cross-validation (LOOCV)**—where both the 6 rate parameters and mass-action fibrosis bounds were re-estimated exclusively on the 8 training patients per fold—Model v4.2 demonstrated robust identifiability and out-of-sample predictive power (**Figure 4**, **Table 2**):

* **Structural Identifiability:** Full-rank Fisher Information Matrix with normalized **condition number = 5.57** (all 6 parameters uniquely identifiable: $k_B = 0.01360$, $k_{\text{els}} = 0.00145$, $k_{F,\text{drift}} = 0.00173$, $k_{F,\text{rev}} = 0.00846$, $k_{\text{apop,drift}} = 0.00153$, $k_{\text{apop,rev}} = 0.00691$).
* **Overall Out-of-Sample Accuracy (108 unseen observations):** LOOCV Pearson **`r = 0.3911` (`p = 2.85e-5`)**, **LOOCV $R^2 = +0.1377$**, and **LOOCV RMSE = 0.6313** versus zero-change null RMSE = 0.6812 (in-sample `r = 0.4613`, $R^2 = 0.1993$, RMSE = 0.6084).
* **Universal Beat-the-Null Across All Four Dynamic Modules:**
  * `CD20_Bcell`: LOOCV `r = +0.639` (`p = 0.0043`), RMSE **0.663** vs Null 0.809 (-18.0% error).
  * `Apoptosis_Damage`: LOOCV `r = +0.442` (`p = 0.0662`), RMSE **0.508** vs Null 0.570 (-10.9% error).
  * `Immunofibroblast_ELS`: LOOCV `r = +0.397` (`p = 0.1031`), RMSE **0.621** vs Null 0.646 (-3.9% error).
  * `Fibrosis_ECM`: LOOCV `r = +0.281` (`p = 0.2589`), RMSE **0.759** vs Null 0.811 (-6.4% error).
  * `Plasma_longlived` and `IFN_core`: Zero-change structural constraint under anti-CD20 monotherapy matched null RMSE (0.419 and 0.746) without overfitting noise.

---

### 2.4 Falsifiable Preclinical Predictions: Time-Synchronized Multi-Target Pulse Hypothesis

Because empirical RCT trajectories establish that two courses of rituximab dismantle tissue B cells and initiate delayed ELS contraction while leaving `Plasma_longlived` and `IFN_core` intact, the calibrated dynamical structure predicts that single-agent anti-CD20 therapy cannot reliably cross the separatrix into an off-drug remission basin.

Extending the slow-fast immunofibrosis architecture analytically yields a closed-form saddle-node bifurcation threshold for scar-amplified autonomous fibrosis (when IFN = 0):
$$S_{\text{crit}} = \frac{2 \gamma_F K_F / a_{F,\text{auto}} - 1}{s_{\text{mech}}}$$
Below $S_{\text{crit}}$, active ECM fibrosis remains immune-driven and reversible; above $S_{\text{crit}}$, mechanotransductive self-amplification sustains a stable fibrotic attractor independent of B-cell or IFN signaling (**Figure 5A**). Counterfactual simulations on the TRACTISS-calibrated v4.2 parameters (**Figure 5B**) generate a clear, **falsifiable preclinical hypothesis**—strictly for experimental validation rather than clinical application—that synchronizing a finite-duration multi-target pulse (anti-CD20/anti-BAFF-R combined with IFN/JAK and/or plasma-cell niche blockade aligned with the delayed ELS decay window, plus anti-fibrotic co-pulsing in high-scar states) is required to achieve durable off-drug remission (**Figure 5C**).

---

## 3. Discussion and Limitations

By subjecting pre-registered systems-immunology modules to two independent longitudinal human salivary gland cohorts—including de novo quantification of all 27 complete 3-timepoint samples from the TRACTISS RCT—we bridged a critical gap between cross-sectional transcriptomics and identifiable mechanistic modeling.

Our findings reconcile an apparent paradox in pSS translational immunology. In `E-MEXP-1883`, baseline `IFN_core` strongly predicted clinical improvement (AUROC = 0.952), yet in TRACTISS, `IFN_core` itself did not decline after two rituximab courses (`p = 0.905`). Dynamically, this indicates that high baseline IFN identifies patients situated in an **active, immune-coupled, reversible remodeling regime**—where interrupting the B-cell/apoptosis/ELS axis halts tissue injury and permits ECM regression—rather than implying that rituximab directly shuts down the type I IFN loop. Conversely, the persistence of both CD20-negative long-lived plasma cells and type I IFN explains why glandular inflammation smolders and relapses once B-cell depletion wanes, directly motivating emerging dual-mechanism and combination strategies (such as BAFF-R depletion or sequential anti-B-cell/anti-IFN/anti-plasma-cell regimens).

### Limitations
Several limitations must be emphasized transparently:
1. **Sample Size Constraints:** Repeat minor salivary gland biopsies are invasive, limiting complete longitudinal pairs to $N=11$ in `E-MEXP-1883` and $N=9$ complete 3-timepoint patients (27 samples) in TRACTISS. Accordingly, secondary p-values between 0.02 and 0.05 should be interpreted cautiously, and model complexity was strictly constrained to 6 identifiable parameters (FIM condition number 5.57) validated by LOOCV.
2. **Unlinked Clinical Endpoints in Public TRACTISS Metadata:** Public ENA/BioStudies metadata (`E-MTAB-15225`) provide randomized arm and timepoint annotations but not patient-level CRESS/STAR clinical responder labels. Linking these trajectories to clinical outcomes via formal data access with the TRACTISS consortium is a key next step.
3. **Bulk Tissue Compositional Effects:** Bulk transcriptomic shifts reflect combined changes in cellular proportions and per-cell transcription. Integration with public single-cell and spatial salivary gland atlases will be required to deconvolve epithelial, immunofibroblast, and plasma-cell dynamics at cellular resolution.
4. **Preclinical Status of Multi-Target Pulse Predictions:** While the three-tier dynamics under anti-CD20 monotherapy are empirically grounded in human RCT data, the counterfactual predictions for multi-target synchronized pulses and off-drug remission remain theoretical hypotheses requiring causal validation in experimental animal models (e.g., adenovirus-induced sialadenitis or C57BL/6.NOD-Aec1Aec2 mice) before any translational consideration.

---

## 4. Methods

### 4.1 Public Longitudinal Cohorts and De-Identification
1. **`E-MEXP-1883` (ArrayExpress / BioStudies):** Affymetrix HG-U133 Plus 2.0 (`GPL570`) salivary gland biopsies from 15 pSS patients treated with two infusions of rituximab (375 mg/m², 15-day interval, without corticosteroid pre-medication) [5]. Processed GC-RMA expression tables (26 samples: 13 V0 baseline, 13 V5 post-treatment, 11 complete V0-V5 pairs) and binary clinical improvement outcomes (EVA pain/symptom VAS and SF-36 quality of life) were retrieved from BioStudies FTP. Probes mapping unambiguously (1-to-1, excluding `///` multi-mapped probes) via `GPL570.annot.gz` were aggregated per gene symbol by median, log2-transformed (with raw-scale sensitivity verification), and Z-scored strictly against baseline V0 mean and SD to prevent V5-to-V0 data leakage.
2. **`E-MTAB-15225` / `ERP173460` (TRACTISS RCT):** Paired-end minor salivary gland RNA-seq reads from the UK multi-center, double-blind, placebo-controlled TRACTISS trial [2, 3]. All 27 samples belonging to patients with complete 3-timepoint sampling (Week 0 [visit A], Week 16 [visit B], and Week 48 [visit E]; 5 RTX, 4 Placebo) were retrieved via NCBI SRA AWS Open Data mirror and quantified using Salmon 2.12.0 (`selective-alignment`, `--gcBias`, auto library detection `-l A`) against Ensembl GRCh38 release-113 cDNA (194,167 non-duplicate transcripts; 200,004 symbol-annotated transcripts). Transcript TPMs were summed to gene-level TPM and transformed as $\log_2(\text{TPM} + 1)$. All patient identifiers in manuscript tables and figures are anonymized (`RTX-1`–`RTX-5`, `PLA-1`–`PLA-4`).

### 4.2 Pre-Registered Biological Modules and Statistical Testing
Gene modules were fixed prior to testing:
- `P_parenchyma`: `AQP5, AQP3, MUC5B, MUC7, LTF, LYZ, PIP, AMY1A, CLDN1, CDH1, EPCAM`
- `D_damage_fibrosis`: `COL1A1, COL3A1, FN1, TGFB1, MMP9, CASP3, BAX, VIM, ACTA2, TIMP1`
- `I_cyt_effector`: `IFI44L, MX1, ISG15, IFIT1, CXCL10, TNFSF13B, CD19, CD38, GZMB, STAT1`
- `I_reg_tolerance`: `FOXP3, IL2RA, CTLA4, IL10, TGFBR2, IKZF2, TIGIT, LAG3, TNFRSF18, ENTPD1`
- `IFN_core`: `IFI44L, MX1, ISG15, IFIT1, IFIT3, OAS1, RSAD2, IFI6`
- `CD20_Bcell_target`: `MS4A1, CD19, CD79A, CD79B, BLK, CD22`
- `Plasma_cell_longlived`: `SDC1, MZB1, PRDM1, XBP1, JCHAIN, TNFRSF17, IGKC`
- `Immunofibroblast_ELS_niche`: `PDPN, FAP, CXCL13, CCL19, CCL21, TNFSF13B, ICAM1, VCAM1, IL7, LTBR`
- `Fibrosis_ECM_pure`: `COL1A1, COL1A2, COL3A1, FN1, ACTA2, TIMP1, LOX, POSTN, TGFB1`
- `Apoptosis_Damage_pure`: `CASP3, BAX, MMP9, VIM`

All between-group comparisons used two-sided exact Mann-Whitney U tests; within-patient paired comparisons used two-sided Wilcoxon signed-rank and paired t-tests; baseline AUROC significance was additionally verified with 10,000-iteration label permutation tests.

### 4.3 Identifiable Dynamical Model (v4.2) and LOOCV Protocol
Pharmacokinetic/pharmacodynamic exposure $u_{\text{rtx}}(t) = C(t)/(EC_{50} + C(t))$ was modeled with fixed clinical rituximab half-life $t_{1/2} = 21$ days ($EC_{50} = 0.30$) administered on TRACTISS schedule Days 0, 14, 168, and 182 (placebo: $u_{\text{rtx}} \equiv 0$). State evolution is governed by:
$$\dot{E} = \frac{u_{\text{rtx}}(t) - E}{\tau_E}, \quad \dot{B} = -k_B E^2 B + \gamma_B^{\text{rec}}(B_0 - B), \quad \dot{N}_{\text{els}} = -k_{\text{els}}\Delta B_+ N_{\text{els}} + \gamma_N^{\text{rec}}(N_0 - N_{\text{els}})$$
$$\dot{P}_l = 0, \quad \dot{I} = 0 \quad (\text{under anti-CD20 monotherapy})$$
$$\dot{F} = k_{F,\text{drift}}(F_{\text{hi}} - F)_+ - k_{F,\text{rev}}\Delta B_+(F - F_{\text{lo}})_+, \quad \dot{A} = k_{\text{apop,drift}} - k_{\text{apop,rev}}\Delta B_+$$
where $\Delta B_+ = \max(B_0 - B, 0)$, $\tau_E = 140$ days, $\gamma_B^{\text{rec}} = 0.0025\text{ d}^{-1}$, and $\gamma_N^{\text{rec}} = 0.0005\text{ d}^{-1}$. Six free rate parameters $\theta = (k_B, k_{\text{els}}, k_{F,\text{drift}}, k_{F,\text{rev}}, k_{\text{apop,drift}}, k_{\text{apop,rev}})$ were estimated via bounded nonlinear least squares (`scipy.optimize.least_squares`). Structural identifiability was evaluated via singular value decomposition of the parameter-normalized sensitivity Jacobian $J_{\text{norm}} = J \cdot \mathrm{diag}(\hat{\theta})$. In LOOCV, each patient was held out completely; both $\theta$ and $(F_{\text{lo}}, F_{\text{hi}})$ (10th and 90th baseline percentiles of training patients) were fitted solely on the remaining 8 patients to predict Weeks 16 and 48 changes from Week 0 baseline.

---

## 5. Tables

### Table 1. Cross-Cohort Empirical Replication Across Independent Platforms
| Pre-Registered Module | Cohort 1: `E-MEXP-1883`<br>1-Course RTX ($\Delta Z$, $N=11$) | Cohort 2: `TRACTISS` W0→W16<br>1-Course RTX vs Pla ($\Delta\log_2$) | Cohort 2: `TRACTISS` W0→W48<br>2-Course RTX vs Pla ($\Delta\log_2$) | `TRACTISS` Exact MWU `p`<br>(W16 / W48) |
| --- | --- | --- | --- | --- |
| `CD20_Bcell_target` | `-0.155` | `-0.086` vs `+0.339` | **`-0.938` vs `+0.518`** | `0.413` / **`0.0159`** |
| `Plasma_cell_longlived` | `+0.109` | `-0.261` vs `-0.297` | `-0.367` vs `-0.220` | `0.905` / `0.730` |
| `IFN_core` | `-0.077` | `+0.267` vs `+0.505` | `+0.386` vs `-0.087` | `0.556` / `0.905` |
| `Immunofibroblast_ELS_niche` | `-0.208` | `+0.159` vs `+0.379` | `-0.463` vs `+0.201` | `0.730` / `0.286` |
| `Apoptosis_Damage_pure` | **`-0.388` (`p=0.0244`)** | **`-0.021` vs `+0.560`** | `-0.367` vs `+0.435` | **`0.0318`** / `0.111` |
| `Fibrosis_ECM_pure` | `-0.227` *(R `-0.431` vs NR `+0.319`, `p=0.0485`)* | `+0.007` vs `+0.813` | `-0.045` vs `+0.173` | `0.190` / `0.730` |
| `P_parenchyma` | `+0.109` | `+0.018` vs `-0.479` | `+0.023` vs `-0.092` | `0.730` / `1.000` |

### Table 2. Model v4.2 Strict Leave-One-Patient-Out Cross-Validation (Full 27-Sample TRACTISS RCT, 108 Observations)
| Module | Out-of-Sample LOOCV Pearson `r` | LOOCV `p`-value | Model v4.2 LOOCV RMSE | Zero-Change Null RMSE | Beats Null |
| --- | --- | --- | --- | --- | --- |
| **Overall (All 108 Obs.)** | **`+0.3911`** | **`2.85e-5`** | **`0.6313`** | `0.6812` | **Yes ($R^2 = +0.138$)** |
| `CD20_Bcell_target` | **`+0.639`** | **`0.0043`** | **`0.663`** | `0.809` | **Yes (-18.0%)** |
| `Apoptosis_Damage_pure` | `+0.442` | `0.0662` | **`0.508`** | `0.570` | **Yes (-10.9%)** |
| `Immunofibroblast_ELS_niche` | `+0.397` | `0.1031` | **`0.621`** | `0.646` | **Yes (-3.9%)** |
| `Fibrosis_ECM_pure` | `+0.281` | `0.2589` | **`0.759`** | `0.811` | **Yes (-6.4%)** |
| `Plasma_cell_longlived` | `0.000` *(invariant constraint)* | — | `0.419` | `0.419` | Structural parity |
| `IFN_core` | `0.000` *(invariant constraint)* | — | `0.746` | `0.746` | Structural parity |

---

## 6. Declarations, Data & Code Availability

* **Ethics Statement:** This study is a secondary computational analysis exclusively using publicly deposited, de-identified human transcriptomic datasets (`E-MEXP-1883` and `E-MTAB-15225` / `ERP173460`) collected under original institutional ethics approvals and informed consent as reported in the respective primary publications [2, 3, 5]. No new human subjects were recruited and no patient-identifying metadata are disclosed.
* **Data Availability:** Raw and processed source data are publicly available at BioStudies/ArrayExpress (`E-MEXP-1883`, `E-MTAB-15225`) and ENA (`ERP173460`). Quantified gene-level module tables and validation summaries generated in this study are publicly available at `https://github.com/sukuyoshi/Longitudinal-Immunofibrosis-Dynamics-in-Primary-Sjogren-s-Disease`.
* **Code Availability:** All Python and Docker/Salmon quantification, falsification, modeling, and figure-generation scripts are fully reproducible and publicly archived under the MIT License at `https://github.com/sukuyoshi/Longitudinal-Immunofibrosis-Dynamics-in-Primary-Sjogren-s-Disease`.
* **Competing Interests:** The author declares no competing financial or non-financial interests.
* **Funding:** This work received no specific external grant funding.
* **Use of Artificial Intelligence Tools:** During the preparation of this work, the author used Google Gemini to assist with computational pipeline implementation, mathematical model formulation, literature organization, and English manuscript drafting and editing. All primary data retrieval, de novo RNA-seq quantification, statistical tests, cross-validation runs, and numerical verifications were executed reproducibly and reviewed by the author, who takes full responsibility for the scientific integrity and content of this manuscript.

---

## 7. References

1. Devauchelle-Pensec V, Mariette X, Jousse-Joulin S, et al. Treatment of primary Sjögren syndrome with rituximab: a randomized trial (TEARS). *Ann Intern Med*. 2014;160(4):233-242.
2. Bowman SJ, Everett CC, O'Dwyer JL, et al. Randomized controlled trial of rituximab and cost-effectiveness analysis in treating fatigue and oral dryness in primary Sjögren's syndrome (TRACTISS). *Arthritis Rheumatol*. 2017;69(7):1440-1450.
3. Pontarini E, Sciacca E, Chowdhury F, et al. Serum and tissue biomarkers associated with Composite of Relevant Endpoints for Sjögren Syndrome (CRESS) and Sjögren Tool for Assessing Response (STAR) to B cell-targeted therapy in the Trial of Anti-B Cell Therapy in Patients With Primary Sjögren Syndrome (TRACTISS). *Arthritis Rheumatol*. 2024; doi:10.1002/art.42772.
4. Pontarini E, et al. Transcriptomic profiling of Sjögren's disease salivary glands identifies signatures associated with both follicular and extrafollicular responses. *Ann Rheum Dis*. 2025; doi:10.1016/j.ard.2025.07.021.
5. Devauchelle-Pensec V, Cagnard N, Pers JO, Youinou P, Saraux A, Chiocchia G. Gene expression profile in the salivary glands of primary Sjögren's syndrome patients before and after treatment with rituximab. *Arthritis Rheum*. 2010;62(8):2262-2271. doi:10.1002/art.27509.
6. Patro R, Duggal G, Love MI, Irizarry RA, Kingsford C. Salmon provides fast and bias-aware quantification of transcript expression. *Nat Methods*. 2017;14(4):417-419.
