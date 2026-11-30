# Two-Course Tissue B-Cell Depletion Threshold, Persistent IFN and Plasma-Cell Niches, and Identifiable Immunofibrosis Dynamics in Primary Sjögren's Disease

**Author:** Reiji Yoshikai
**Affiliation:** Independent Researcher
**Correspondence:** sukuyoshi.256@gmail.com
**ORCID:** https://orcid.org/0009-0005-9097-5454
**Target Server:** bioRxiv (Subject Area: Immunology / Systems Biology)
**Article Type:** New Results (Secondary Mechanistic Analysis of Publicly Deposited Transcriptomic Cohorts & Mathematical Modeling)

---

## Abstract

**Background:** Anti-CD20 B-cell depletion therapy (rituximab) in primary Sjögren's disease (pSS) produces heterogeneous target-organ and clinical outcomes. Mechanistic dynamical models calibrated directly on longitudinal human salivary gland trajectories—rather than cross-sectional interpolations—remain scarce.

**Methods:** We performed an a priori specified, falsification-oriented secondary analysis of two independent longitudinal human salivary gland cohorts treated with rituximab: (1) a French corticosteroid-free open-label cohort (`E-MEXP-1883`; 13 baseline V0 samples with EVA/SF-36 clinical outcomes and 11 paired V0-to-V5 biopsies) and (2) the UK double-blind, placebo-controlled TRACTISS randomized clinical trial (`E-MTAB-15225` / ENA `ERP173460`), from which we quantified all 27 complete 3-timepoint RNA-seq samples (Weeks 0, 16, and 48; 5 rituximab and 4 placebo patients; 31.2–77.9 million read pairs per sample) de novo against Ensembl GRCh38 using Salmon v2.12.0 (Rust rewrite, official Docker image `combinelab/salmon:latest`). Guided by empirical falsification of legacy static-fibrosis assumptions, we formulated a parsimonious 6-parameter cumulative-depletion and mass-action immunofibrosis ordinary differential equation (ODE) model (v4.2) and evaluated generalization via strict leave-one-patient-out cross-validation (LOOCV) and Jacobian / Fisher Information Matrix (FIM) identifiability analysis.

**Results:** In `E-MEXP-1883`, the legacy hypothesis that high baseline fibrotic/damage expression predicts non-response was falsified (SF-36 AUROC = 0.476, exact Mann-Whitney U `p = 0.945`). Instead, baseline type I interferon (`IFN_core`) strongly separated SF-36 clinical responders from non-responders (AUROC = 0.952, exact `p = 0.0047`, 10,000-permutation `p = 0.0026`), tissue apoptosis/damage (`CASP3, BAX, MMP9, VIM`) declined significantly post-treatment (Wilcoxon `p = 0.0244`), and extracellular matrix (ECM) fibrosis diverged oppositely in any-response clinical responders (-0.431 SD) versus non-responders (+0.319 SD; exact `p = 0.0485`). In the independent TRACTISS RCT, single-course rituximab failed to separate tissue `CD20_Bcell_target` from placebo at Week 16 (RTX -0.086 vs placebo +0.339 log2 TPM; `p = 0.413`), whereas a second course achieved complete arm separation at Week 48 (RTX -0.938 vs placebo +0.518; exact `p = 0.0159`, AUROC = 1.00). Despite deep tissue B-cell depletion at Week 48, long-lived plasma cells (`p = 0.730`) and type I IFN signatures (`p = 0.905`) remained persistently unchanged relative to placebo. Consistent with `E-MEXP-1883`, tissue apoptosis/damage was significantly suppressed versus placebo progression already at Week 16 (RTX -0.021 vs placebo +0.560; exact `p = 0.0318`), while ectopic lymphoid structure (ELS) immunofibroblasts exhibited a non-significant delayed downward trend between Weeks 16 and 48 (RTX -0.622 vs placebo -0.178; exact `p = 0.905`). Model v4.2 was structurally well-conditioned (normalized Jacobian condition number = 5.57; Gauss-Newton FIM condition number = 31.0) and outperformed the zero-change null benchmark in strict LOOCV both across the four dynamic modules alone (72 unseen observations: `r = 0.463`, observation-level nominal `p = 4.29e-5`, exact patient-block permutation `p = 0.0173`, $R^2 = +0.184$, RMSE 0.644 vs null 0.716) and across all six modules combined (108 observations: `r = 0.391`, nominal `p = 2.85e-5`, exact patient-block permutation `p = 0.0173`, $R^2 = +0.138$, RMSE 0.631 vs null 0.681), beating the null in every dynamic module (`CD20_Bcell` `r = 0.639`, nominal `p = 0.0043`; `Apoptosis_Damage` `r = 0.442`; `Immunofibroblast_ELS` `r = 0.397`; `Fibrosis_ECM` `r = 0.281`).

**Conclusions:** Human salivary gland immunopathology under anti-CD20 therapy behaves as a three-tier coupled dynamical system: (i) a cumulative two-course threshold governing tissue B-cell depletion and delayed ELS stromal remodeling, (ii) CD20-refractory long-lived plasma-cell and type I IFN axes that persist autonomously, and (iii) dynamic ECM remodeling governed by mass-action reversibility in active disease versus progression in low-IFN/low-baseline states. This identifiable framework provides a falsifiable preclinical rationale for testing time-synchronized multi-target pulse regimens aimed at durable off-drug remission in experimental animal models.

---

## 1. Introduction

Primary Sjögren's disease (pSS) is a systemic autoimmune epithelitis characterized by lymphocytic infiltration of exocrine glands, ectopic lymphoid structure (ELS) formation driven by specialized immunofibroblasts [8], survival niches for long-lived plasma cells [9], type I interferon (IFN) activation, progressive fibrotic remodeling, and salivary dysfunction. Although B-cell hyperactivity is a central hallmark of pSS, large randomized controlled trials (RCTs) of the anti-CD20 monoclonal antibody rituximab—including TEARS and TRACTISS—yielded mixed or negative primary clinical endpoints despite profound peripheral B-cell depletion [1, 2]. Recent translational studies of TRACTISS salivary gland biopsies have underscored marked heterogeneity across follicular, extrafollicular, and stromal transcriptional signatures [3, 4].

A persistent obstacle to rational therapeutic regimen design in chronic autoimmunity is reliance on either cross-sectional omics associations or over-parameterized simulations lacking longitudinal target-organ validation and structural identifiability. Two mechanistic questions remain quantitatively unresolved in human pSS target tissue: (1) why single-course B-cell depletion fails to reset glandular pathology and which compartments persist across repeated courses, and (2) whether glandular ECM fibrosis acts as a static irreversible barrier prior to therapy or as a dynamic state variable capable of reversible attenuation in defined endotypes.

Here we perform an a priori specified, falsification-first secondary analysis across two independent longitudinal human salivary gland cohorts: a corticosteroid-free French rituximab microarray cohort (`E-MEXP-1883`) [5] and the UK double-blind placebo-controlled TRACTISS RCT (`E-MTAB-15225` / `ERP173460`), for which we quantified all 27 complete 3-timepoint RNA-seq samples directly from raw sequencing reads. We show how empirical falsification of legacy static-fibrosis assumptions directly motivated an identifiable 6-parameter dynamical model (v4.2) validated by strict leave-one-patient-out cross-validation (LOOCV) and fixed-parameter sensitivity analysis, yielding falsifiable preclinical hypotheses for animal testing.

---

## 2. Results

### 2.1 Empirical Falsification in Corticosteroid-Free Cohort (`E-MEXP-1883`)

To prevent post-hoc gene selection bias, four biological state modules locked a priori from our prior unpublished cross-sectional workflow (locked gene lists archived in the study repository: `P_parenchyma`, `D_damage_fibrosis`, `I_cyt_effector`, `I_reg_tolerance`) together with orthogonal mechanistic benchmark modules (`IFN_core`, `B_cell_core`, `Fibrosis_ECM_pure`, `Apoptosis_Damage_pure`, `T_cell_core`) were applied unaltered to `E-MEXP-1883` (13 baseline V0 biopsies: SF-36 response 7 responders [R] vs 6 non-responders [NR], EVA response 8 R vs 5 NR, any-response [EVA or SF-36] 10 R vs 3 NR, dual EVA+SF-36 5 R vs 8 NR; 11 complete V0-to-V5 paired biopsies: any-response 8 R vs 3 NR, SF-36 5 R vs 6 NR, EVA 6 R vs 5 NR, dual EVA+SF-36 3 R vs 8 NR; following two infusions of rituximab 375 mg/m² spaced 15 days apart without corticosteroid pre-medication; zero-leak V0-referenced Z-scoring on log2 GC-RMA intensities). Three decisive findings emerged (**Figure 1**, **Table 1**):

1. **Falsification of the Static Baseline Fibrosis Hypothesis:** Neither composite `D_damage_fibrosis` nor `Fibrosis_ECM_pure` predicted clinical failure prior to therapy across any endpoint (SF-36 AUROC = 0.476, exact Mann-Whitney U `p = 0.945` for both; any-response non-responder prediction AUROC = 0.300 and 0.367, respectively).
2. **Dominant Baseline Predictive Role of Type I IFN (`IFN_core`):** Decomposing effector inflammation revealed that baseline `IFN_core` strongly separated SF-36 clinical responders (+0.685 SD) from non-responders (-0.799 SD) with **AUROC = 0.952** (exact MWU `p = 0.0047`; 10,000-permutation `p = 0.0026`; identical AUROC = 0.952 on raw-scale sensitivity analysis), whereas `B_cell_core` alone showed no separation (AUROC = 0.405, `p = 0.628`).
3. **Significant Apoptosis Suppression and Bifurcating Fibrosis Trajectories:** Across all 11 paired biopsies, `Apoptosis_Damage_pure` (`CASP3, BAX, MMP9, VIM`) was the sole module exhibiting cohort-wide significant decline (mean $\Delta Z = -0.388$, two-sided Wilcoxon `p = 0.0244`, paired t-test `p = 0.0214`). Crucially, `Fibrosis_ECM_pure` behaved as a dynamic bifurcating variable: it decreased in clinical any-responders (mean -0.431 SD; dual EVA+SF-36 responders -0.932 SD) but increased in every non-responder (mean +0.319 SD; between-group exact MWU `p = 0.0485`). The patient with the highest baseline ECM fibrosis (+1.697 SD) and highest `IFN_core` (+1.441 SD) exhibited profound reversible fibrosis collapse (-2.039 SD) with parenchymal recovery (+0.995 SD), whereas low-IFN non-responders exhibited progressive fibrotic elevation (**Figure 1C**). Exploratory niche decomposition confirmed that after a single course, glandular `CD20_Bcell_target` fell minimally (-0.155 SD, `p = 0.966`) and `Plasma_cell_longlived` remained completely intact (+0.109 SD, `p = 0.520`).

---

### 2.2 Independent Replication in the Double-Blind TRACTISS RCT (`E-MTAB-15225`)

We next tested whether these mechanisms replicate in the UK double-blind placebo-controlled TRACTISS RCT on an independent RNA-seq platform. All 27 samples from patients with complete 3-timepoint minor salivary gland biopsies (Weeks 0, 16, and 48; 5 rituximab patients receiving courses at Weeks 0/2 and 24/26, and 4 placebo patients; 31.2–77.9 million paired reads per sample; Salmon selective-alignment mapping rate 53.75%–71.82%) were quantified de novo against Ensembl GRCh38. Applying the identical locked modules revealed four consistent signatures (**Figure 2**, **Figure 3**, **Table 1**):

1. **Cumulative Two-Course Threshold for Tissue CD20+ B-Cell Depletion:** At Week 16 (after Course 1), tissue `CD20_Bcell_target` did not separate rituximab from placebo (RTX -0.086 vs placebo +0.339 log2 TPM; exact MWU `p = 0.413`), replicating incomplete single-course tissue clearance in `E-MEXP-1883`. After Course 2 (Weeks 24/26), however, all 5 rituximab patients declined (mean -0.938) while all 4 placebo patients increased (mean +0.518), achieving complete separation at Week 48 (**exact MWU `p = 0.0159`, AUROC = 1.00**).
2. **Persistence of Long-Lived Plasma Cells and Autonomous Type I IFN:** Despite complete tissue CD20+ B-cell separation at Week 48, `Plasma_cell_longlived` showed no significant difference from placebo at Week 16 (`p = 0.905`) or Week 48 (RTX -0.367 vs placebo -0.220, `p = 0.730`). Likewise, `IFN_core` remained completely refractory to two courses of rituximab (Week 48 RTX +0.386 vs placebo -0.087, `p = 0.905`).
3. **Early Apoptosis Suppression and Descriptive Delayed ELS Stromal Trend:** Replicating `E-MEXP-1883`, `Apoptosis_Damage_pure` was significantly suppressed relative to placebo progression already at Week 16 (RTX -0.021 vs placebo +0.560; **exact MWU `p = 0.0318`**), with sustained divergence at Week 48 (RTX -0.367 vs placebo +0.435, `p = 0.111`). `Immunofibroblast_ELS_niche` remained stable during Course 1 (W0–W16 RTX +0.159 vs placebo +0.379, `p = 0.730`) and exhibited a descriptive delayed downward trend between Weeks 16 and 48 (RTX -0.622 vs placebo -0.178; exact MWU `p = 0.905`, W0–W48 `p = 0.286`, not statistically significant at $N = 9$).
4. **Individual Fibrosis Bifurcation:** Placebo patients exhibited natural fibrotic progression (W0–W16 +0.813; W0–W48 +0.173). Among rituximab patients, high-baseline-fibrosis active-IFN patients (`RTX-2` and `RTX-4`) displayed marked Week 48 fibrotic regression (-1.010 and -0.595 log2 TPM), whereas the lowest-baseline-IFN, parenchymally depleted patient (`RTX-3`) progressed sharply (+0.870 log2 TPM) alongside rising plasma-cell and immunofibroblast scores.

---

### 2.3 Falsification-Driven Construction, Strict LOOCV, and Sensitivity Analysis of Model v4.2

Unconstrained fixed-constant ODE formulations (v4.0) and naive two-compartment washout formulations (v4.1) were decisively falsified against real TRACTISS trajectories (v4.0 arm-level $R^2 = -8.04$, Jacobian condition number $4.29 \times 10^5$; v4.1 LOOCV $R^2 = -1.93$) because they violated three empirical constraints: (i) chronic placebo baselines sit near a quasi-steady state with slow fibrotic drift rather than undergoing explosive growth, (ii) glandular B-cell collapse exhibits cumulative multi-course lag, and (iii) ECM regression obeys mass-action dependence on excess active fibrosis above basal levels.

Embedding strictly these three empirical principles produced a parsimonious 6-parameter ODE model (v4.2) evaluated via strict leave-one-patient-out cross-validation (LOOCV) across all 27 TRACTISS samples (9 patients), with all 6 rate parameters and mass-action fibrosis bounds re-estimated exclusively on the 8 training patients per fold (**Figure 4**, **Table 2**). Model v4.2 achieved full-rank structural identifiability (parameter-normalized Jacobian condition number = 5.57; equivalent Gauss-Newton FIM condition number = 31.0; fitted rates $k_B = 0.01360$, $k_{\text{els}} = 0.00145$, $k_{F,\text{drift}} = 0.00173$, $k_{F,\text{rev}} = 0.00846$, $k_{\text{apop,drift}} = 0.00153$, $k_{\text{apop,rev}} = 0.00691$).

Because two compartments (`Plasma_cell_longlived` and `IFN_core`) are constrained to zero change under anti-CD20 monotherapy, we evaluated LOOCV strictly on the **four dynamic modules alone (72 unseen observations)** as well as across all six modules (108 observations), reporting both observation-level nominal Pearson `p`-values and an **exact patient-level block permutation test** across all $9! = 362{,}880$ whole-patient permutations to account for within-patient and cross-module non-independence:

* **Dynamic 4 Modules Only (72 unseen observations):** **LOOCV `r = +0.4626` (observation-level nominal `p = 4.29e-5`; exact patient-block permutation `p = 0.0173`), $R^2 = +0.1841$, and RMSE = 0.6442 vs null 0.7164 (-10.1% error).**
* **All 6 Modules Combined (108 observations):** LOOCV `r = +0.3911` (nominal `p = 2.85e-5`; exact patient-block permutation `p = 0.0173`), $R^2 = +0.1377$, and RMSE = 0.6313 vs null 0.6812 (-7.3% error).
* **Universal Beat-the-Null Across All Four Dynamic Modules:** `CD20_Bcell` (`r = +0.639`, nominal `p = 0.0043`, -18.0% RMSE), `Apoptosis_Damage` (`r = +0.442`, nominal `p = 0.0662`, -10.9% RMSE), `Immunofibroblast_ELS` (`r = +0.397`, nominal `p = 0.1031`, -3.8% RMSE), and `Fibrosis_ECM` (`r = +0.281`, nominal `p = 0.2589`, -6.3% RMSE).
* **Fixed-Parameter Sensitivity Analysis (15-Point Grid):** Sweeping $\tau_E \in \{100, 120, 140, 160, 180\}\text{ d}$ and $\gamma_{B,\text{rec}} \in \{0.001, 0.0025, 0.005\}\text{ d}^{-1}$ confirmed that LOOCV beat the null benchmark in **15/15 (100%)** configurations (dynamic 72-obs `r = 0.458–0.483`, $R^2 = +0.178\text{ to }+0.198$, RMSE = 0.639–0.647 < 0.716), ruling out brittle tuning of fixed time constants.

---

### 2.4 Falsifiable Preclinical Predictions: Multi-Target Synchronized Pulse Hypothesis

Because human RCT trajectories establish that two courses of anti-CD20 collapse tissue B cells while leaving long-lived plasma cells and type I IFN intact, single-agent B-cell depletion cannot reliably clear the autonomous inflammatory basin. To analyze long-term fibrotic irreversibility theoretically, we examined an extended slow-fast Hill-type immunofibrosis subsystem (Methods Section 4.4), in which tissue stiffening $S$ amplifies TGF-$\beta$/mechanotransductive fibroblast self-activation:

$$\dot{F} = a_{F,\text{ifn}}\,\frac{I^2}{K_I^2 + I^2} + a_{F,\text{auto}}(1 + s_{\text{mech}} S)\,\frac{F^2}{K_F^2 + F^2} - \gamma_F F, \qquad S_{\text{crit}} = \frac{2\,\gamma_F\,K_F / a_{F,\text{auto}} - 1}{s_{\text{mech}}}$$

At $I = 0$, a saddle-node bifurcation creates a stable autonomous fibrotic attractor whenever irreversible scar fraction exceeds $S_{\text{crit}}$ (for reference kinetic parameters $\gamma_F = 0.08\text{ d}^{-1}$, $K_F = 0.45$, $a_{F,\text{auto}} = 0.055\text{ d}^{-1}$, $s_{\text{mech}} = 1.00$, this yields $S_{\text{crit}} = 30.9\%$; **Figure 5A**). Counterfactual multi-target pulse extensions of the TRACTISS-calibrated v4.2 model (Methods Section 4.4; **Figure 5B**) formulate a strictly preclinical, falsifiable hypothesis to be tested in experimental mouse models (**Figure 5C**): finite-duration multi-target pulses synchronizing anti-CD20/anti-BAFF-R with type I IFN/JAK or plasma-cell niche blockade across the delayed ELS decay window—plus anti-fibrotic co-pulsing in high-scar endotypes—are required to induce durable off-drug remission.

---

## 3. Discussion and Limitations

By confronting a priori specified systems-immunology modules with two independent longitudinal human salivary gland cohorts—including de novo quantification of all 27 complete 3-timepoint TRACTISS biopsies—this study reconciles an apparent paradox in pSS translational immunology. Although high baseline `IFN_core` strongly predicted clinical improvement in `E-MEXP-1883` (AUROC = 0.952), `IFN_core` itself did not decline after two rituximab courses in TRACTISS (`p = 0.905`). Dynamically, baseline IFN serves as a state-regime indicator identifying patients in an active, immune-coupled, reversible remodeling phase where suppressing B-cell-driven apoptosis permits excess ECM fibrosis to regress. Conversely, the dual persistence of CD20-negative long-lived plasma cells [9] and autonomous type I IFN explains why single-agent B-cell depletion achieves incomplete resolution and motivates time-synchronized multi-target regimens.

### Limitations
1. **Sample Size Constraints:** Repeat salivary gland biopsy cohorts are inherently small ($N = 11$ pairs in `E-MEXP-1883`; $N = 9$ complete 3-timepoint patients / 27 samples in TRACTISS), warranting cautious interpretation of nominal secondary `p`-values and motivating our strict 6-parameter identifiable design and LOOCV validation.
2. **Unlinked Clinical Endpoints in Public TRACTISS Metadata:** Public TRACTISS metadata (`E-MTAB-15225`) provide randomized arm and timepoint labels but not patient-level CRESS/STAR clinical outcomes; linking these trajectories to clinical endpoints via formal consortium data access is a priority next step.
3. **Bulk Tissue Compositional Effects:** Bulk tissue RNA shifts reflect combined changes in cellular proportions and per-cell transcription, motivating future single-cell and spatial deconvolution.
4. **Preclinical Status of Multi-Target Pulse Simulations:** Multi-target pulse simulations remain theoretical preclinical hypotheses requiring causal testing in experimental animal models (e.g., adenovirus-induced sialadenitis [10] or C57BL/6.NOD-Aec1Aec2 mice [11]) rather than clinical recommendations.

---

## 4. Methods

### 4.1 Cohorts and De-Identification
1. **`E-MEXP-1883` (ArrayExpress / BioStudies):** Affymetrix HG-U133 Plus 2.0 (`GPL570`) salivary gland biopsies from 15 pSS patients treated with two corticosteroid-free rituximab infusions (375 mg/m², 15-day interval; 26 processed GC-RMA samples, 13 V0 baseline, 11 complete V0-to-V5 pairs) with binary EVA and SF-36 improvement outcomes [5]. Unambiguous 1-to-1 probes mapped via `GPL570.annot.gz` were median-aggregated per gene, log2-transformed (with raw-scale sensitivity confirmation), Z-scored per gene exclusively against baseline V0 distributions, and aggregated into module scores by arithmetic mean across constituent genes.
2. **`E-MTAB-15225` / `ERP173460` (TRACTISS RCT):** Paired-end minor salivary gland RNA-seq reads from the UK double-blind TRACTISS RCT [2, 3]. All 27 samples from complete 3-timepoint patients (Weeks 0, 16, 48; 5 RTX, 4 Placebo) were retrieved via the NCBI SRA AWS Open Data mirror and quantified using Salmon v2.12.0 (Rust rewrite of Salmon [6]; official Docker image `combinelab/salmon:latest`, digest `sha256:d76cd273f29c8dd1`; selective-alignment mode, `--gcBias`, `--libType A`) against Ensembl GRCh38 release-113 cDNA (194,167 non-duplicate transcripts). Transcript TPMs were summed to gene level, transformed as $\log_2(\text{TPM} + 1)$, and aggregated into module scores by arithmetic mean across each module's constituent genes. All patient identifiers in tables and figures are anonymized (`RTX-1`–`RTX-5`, `PLA-1`–`PLA-4`).

### 4.2 A Priori Specified Modules and Statistical Testing
Module gene lists were locked a priori from our prior unpublished cross-sectional workflow (archived in the study repository) without post-hoc modification:
- `P_parenchyma`: `AQP5, AQP3, MUC5B, MUC7, LTF, LYZ, PIP, AMY1A, CLDN1, CDH1, EPCAM`
- `D_damage_fibrosis`: `COL1A1, COL3A1, FN1, TGFB1, MMP9, CASP3, BAX, VIM, ACTA2, TIMP1`
- `I_cyt_effector`: `IFI44L, MX1, ISG15, IFIT1, CXCL10, TNFSF13B, CD19, CD38, GZMB, STAT1`
- `I_reg_tolerance`: `FOXP3, IL2RA, CTLA4, IL10, TGFBR2, IKZF2, TIGIT, LAG3, TNFRSF18, ENTPD1`
- `IFN_core`: `IFI44L, MX1, ISG15, IFIT1, IFIT3, OAS1, RSAD2, IFI6`
- `B_cell_core`: `CD19, MS4A1, CD79A, CD79B, BLK, CD38, TNFRSF17, MZB1`
- `T_cell_core`: `CD3D, CD3E, CD4, CD8A, IL7R, CCR7`
- `CD20_Bcell_target`: `MS4A1, CD19, CD79A, CD79B, BLK, CD22`
- `Plasma_cell_longlived`: `SDC1, MZB1, PRDM1, XBP1, JCHAIN, TNFRSF17, IGKC`
- `Immunofibroblast_ELS_niche`: `PDPN, FAP, CXCL13, CCL19, CCL21, TNFSF13B, ICAM1, VCAM1, IL7, LTBR`
- `Fibrosis_ECM_pure`: `COL1A1, COL1A2, COL3A1, FN1, ACTA2, TIMP1, LOX, POSTN, TGFB1`
- `Apoptosis_Damage_pure`: `CASP3, BAX, MMP9, VIM`

Group comparisons used two-sided exact Mann-Whitney U tests; within-patient shifts used two-sided Wilcoxon signed-rank and paired t-tests; baseline AUROC significance used 10,000-iteration label permutations. Given the small biopsy cohort sizes ($N = 11$ pairs and $N = 9$ complete RCT patients), two-sided exact **nominal** `p`-values are reported without multiplicity adjustment; primary confirmatory endpoints (tissue CD20+ B-cell depletion and apoptosis suppression) are explicitly distinguished from exploratory module evaluations.

### 4.3 Model v4.2 Formulation, LOOCV, and Sensitivity Analysis
Rituximab concentration $C(t)$ was modeled as a linear superposition of unit-bolus exponential decays (clinical population PK half-life $t_{1/2} = 21$ days [7], normalized $EC_{50} = 0.30$) across TRACTISS dosing days $\mathcal{D} = \{0, 14, 168, 182\}$ (placebo: $u_{\text{rtx}} = 0$). Fixed slow tissue-turnover constants were set a priori to $\tau_E = 140$ days, $\gamma_{B,\text{rec}} = 0.0025\text{ d}^{-1}$, and $\gamma_{N,\text{rec}} = 0.0005\text{ d}^{-1}$, and verified via a 15-point sensitivity grid ($\tau_E \in [100, 180]\text{ d} \times \gamma_{B,\text{rec}} \in [0.001, 0.005]\text{ d}^{-1}$). Denoting the positive part $(x)_+ \equiv \max(x, 0)$, the v4.2 system is (with the apoptosis equation serving as a parsimonious linear approximation over the 48-week TRACTISS observation window, where empirical placebo trajectories plateau between Weeks 16 and 48):

$$C(t) = \sum_{d \in \mathcal{D},\, t \ge d} \exp\!\left(-\frac{\ln 2}{t_{1/2}}(t - d)\right), \qquad u_{\text{rtx}}(t) = \frac{C(t)}{EC_{50} + C(t)}, \qquad \dot{E} = \frac{u_{\text{rtx}}(t) - E}{\tau_E}$$
$$\dot{B} = -k_B E^2 B + \gamma_{B,\text{rec}}(B_0 - B), \qquad \dot{N}_{\text{els}} = -k_{\text{els}}\Delta B_+ N_{\text{els}} + \gamma_{N,\text{rec}}(N_0 - N_{\text{els}})$$
$$\dot{P}_l = 0, \qquad \dot{I} = 0 \quad (\text{anti-CD20 monotherapy}), \qquad \Delta B_+ = (B_0 - B)_+ \equiv \max(B_0 - B, 0)$$
$$\dot{F} = k_{F,\text{drift}}(F_{\text{hi}} - F)_+ - k_{F,\text{rev}}\Delta B_+(F - F_{\text{lo}})_+, \qquad \dot{A} = k_{\text{apop,drift}} - k_{\text{apop,rev}}\Delta B_+$$

Six free rate parameters $\theta = (k_B, k_{\text{els}}, k_{F,\text{drift}}, k_{F,\text{rev}}, k_{\text{apop,drift}}, k_{\text{apop,rev}})$ were estimated by bounded nonlinear least squares (`scipy.optimize.least_squares`). Structural identifiability was evaluated via singular value decomposition of the parameter-normalized Jacobian $J_{\text{norm}} = J\,\mathrm{diag}(\theta^*)$, yielding Jacobian condition number $\kappa(J_{\text{norm}}) = \sigma_1/\sigma_6 = 5.57$ and equivalent Gauss-Newton FIM ($J_{\text{norm}}^T J_{\text{norm}}$) condition number $\kappa(\text{FIM}) = \kappa(J_{\text{norm}})^2 = 31.0$. In strict LOOCV, each patient was held out completely and all 6 parameters plus training-set baseline fibrosis bounds ($F_{\text{lo}}, F_{\text{hi}}$: 10th percentile and 90th percentile + 0.5 of training patients) were refitted solely on the remaining 8 patients to predict Weeks 16 and 48 deltas. Because longitudinal observations within patients and across modules are non-independent, we report both observation-level nominal Pearson `p`-values and an exact patient-level block permutation test permuting whole 9-patient prediction blocks across all $9! = 362{,}880$ permutations.

### 4.4 Theoretical Bifurcation Analysis and Counterfactual Multi-Target Extensions (Figure 5)
For the theoretical scar bifurcation in **Figure 5A**, the slow-fast fibroblast activation equation in Section 2.4 was analyzed at $I = 0$ with reference dimensionless constants $\gamma_F = 0.08\text{ d}^{-1}$, $K_F = 0.45$, $a_{F,\text{auto}} = 0.055\text{ d}^{-1}$, and $s_{\text{mech}} = 1.00$, yielding $S_{\text{crit}} = (2\gamma_F K_F / a_{F,\text{auto}} - 1)/s_{\text{mech}} = 0.3091$ (30.9%).

For the counterfactual multi-target pulse predictions in **Figure 5B** (plotted as Week 48 percentage change relative to the mean RTX baseline on the $\log_2(\text{TPM} + 1)$ module-score scale), the TRACTISS-calibrated v4.2 model was augmented with hypothetical pharmacodynamic inputs $u_{\text{ifn}}(t)$, $u_{\text{pc}}(t)$, and $u_{\text{fib}}(t)$ (each unit-bolus superposition with $t_{1/2} = 14$ days, $EC_{50} = 0.30$; Sync Pulse: RTX/PC on Days 0, 14, 56, 98 and IFN blockade on Days 0, 14, 28, 42, 56, 70, 84, 98; Quad Pulse: adding anti-fibrotic blockade on the same biweekly 98-day window) using illustrative clearance constants $k_{\text{pc}} = 0.025\text{ d}^{-1}$, $k_{\text{ifn}} = 0.030\text{ d}^{-1}$, $\eta_A = 0.70$, $\eta_F = 0.85$, and $k_{F,\text{clr}} = 0.015\text{ d}^{-1}$. Conservatively, this minimal extension does not directly couple $\dot{F}$ to $I$ or $P_l$, so Sync Pulse produces ECM change driven solely by B-cell-mediated regression until explicit anti-fibrotic co-pulsing (`Quad Pulse`) activates $k_{F,\text{clr}}$:

$$\dot{P}_l = -k_{\text{pc}}\,u_{\text{pc}}(t)\,P_l, \qquad \dot{I} = -k_{\text{ifn}}\,u_{\text{ifn}}(t)\,I, \qquad \dot{A} = \left(k_{\text{apop,drift}} - k_{\text{apop,rev}}\Delta B_+\right)(1 - \eta_A u_{\text{ifn}}(t))$$
$$\dot{F} = \left[k_{F,\text{drift}}(F_{\text{hi}} - F)_+ - k_{F,\text{rev}}\Delta B_+(F - F_{\text{lo}})_+\right](1 - \eta_F u_{\text{fib}}(t)) - k_{F,\text{clr}}\,u_{\text{fib}}(t)(F - F_{\text{lo}})_+$$

---

## 5. Summary Tables

### Table 1. Cross-Cohort Empirical Replication Across Independent Longitudinal Salivary Gland Studies
Two-sided exact nominal `p`-values are reported without multiplicity adjustment.

| A Priori Module | Cohort 1: `E-MEXP-1883`<br>1-Course RTX ($\Delta Z$, $N=11$) | Cohort 2: `TRACTISS` W16<br>RTX vs Pla ($\Delta\log_2$) | Cohort 2: `TRACTISS` W48<br>RTX vs Pla ($\Delta\log_2$) | `TRACTISS` MWU `p`<br>(W16 / W48) |
| --- | --- | --- | --- | --- |
| `CD20_Bcell_target` | `-0.155` | `-0.086` vs `+0.339` | **`-0.938` vs `+0.518`** | `0.413` / **`0.0159*`** |
| `Plasma_cell_longlived` | `+0.109` | `-0.261` vs `-0.297` | `-0.367` vs `-0.220` | `0.905` / `0.730` |
| `IFN_core` | `-0.077` | `+0.267` vs `+0.505` | `+0.386` vs `-0.087` | `0.556` / `0.905` |
| `Immunofibroblast_ELS_niche` | `-0.208` | `+0.159` vs `+0.379` | `-0.463` vs `+0.201` | `0.730` / `0.286` (W16–48: `0.905`) |
| `Apoptosis_Damage_pure` | **`-0.388` (`paired p=0.024*`)** | **`-0.021` vs `+0.560`** | `-0.367` vs `+0.435` | **`0.0318*`** / `0.111` |
| `Fibrosis_ECM_pure` | `-0.227` (R `-0.43` vs NR `+0.32*`) | `+0.007` vs `+0.813` | `-0.045` vs `+0.173` | `0.190` / `0.730` |
| `P_parenchyma` | `+0.109` | `+0.018` vs `-0.479` | `+0.023` vs `-0.092` | `0.730` / `1.000` |

### Table 2. Strict Leave-One-Patient-Out Cross-Validation (LOOCV) of Model v4.2 on All 27 TRACTISS Samples (Jacobian Condition Number = 5.57; Gauss-Newton FIM Condition Number = 31.0)
Both the 4 dynamic modules alone (72 unseen observations) and all 6 modules combined (108 observations) are reported. Because repeated measures within patients are non-independent, observation-level nominal Pearson `p`-values are accompanied by the exact patient-level block permutation `p`-value across all $9! = 362{,}880$ whole-patient permutations ($p_{\text{perm}} = 0.0173$ for both `r` and RMSE). RMSE reductions match Figure 4C to 0.1%.

| Module / Subset | LOOCV Pearson `r` | Obs. Nom. `p` (Pt-Perm `p`) | Model v4.2 RMSE | Null (0-change) RMSE | Beats Null |
| --- | --- | --- | --- | --- | --- |
| **Dynamic 4 Modules (72 obs.)** | **`+0.4626`** | **`4.29e-5` (`0.0173*`)** | **`0.6442`** | `0.7164` | **Yes (-10.1%, $R^2 = +0.184$)** |
| **All 6 Modules (108 obs.)** | **`+0.3911`** | **`2.85e-5` (`0.0173*`)** | **`0.6313`** | `0.6812` | **Yes (-7.3%, $R^2 = +0.138$)** |
| `CD20_Bcell_target` | **`+0.639`** | **`0.0043`** | **`0.663`** | `0.809` | **Yes (-18.0%)** |
| `Apoptosis_Damage_pure` | `+0.442` | `0.0662` | **`0.508`** | `0.570` | **Yes (-10.9%)** |
| `Immunofibroblast_ELS_niche` | `+0.397` | `0.1031` | **`0.621`** | `0.646` | **Yes (-3.8%)** |
| `Fibrosis_ECM_pure` | `+0.281` | `0.2589` | **`0.759`** | `0.811` | **Yes (-6.3%)** |
| `Plasma_cell_longlived` | `0.000` (invariant) | `N/A` | `0.419` | `0.419` | Structural parity |
| `IFN_core` | `0.000` (invariant) | `N/A` | `0.746` | `0.746` | Structural parity |

---

## 6. Declarations, Data and Code Availability

* **Ethics Statement:** This study is a secondary computational analysis exclusively utilizing publicly deposited, de-identified human transcriptomic datasets (`E-MEXP-1883` and `E-MTAB-15225` / `ERP173460`) originally collected under institutional ethics approval and informed consent [2, 3, 5]. No new human participants were enrolled and no patient-identifying details are disclosed.
* **Data and Code Availability:** Primary datasets are publicly accessible at BioStudies/ArrayExpress (`E-MEXP-1883`, `E-MTAB-15225`) and ENA (`ERP173460`). All quantification, statistical falsification, ODE modeling, LOOCV, sensitivity analysis, patient-level permutation testing, and figure-generation scripts together with de-identified gene-module tables are publicly available at `https://github.com/sukuyoshi/Longitudinal-Immunofibrosis-Dynamics-in-Primary-Sjogren-s-Disease`.
* **Competing Interests and Funding:** The author declares no competing financial or non-financial interests and received no external grant funding for this work.
* **Use of Artificial Intelligence Tools:** During the preparation of this work, the author used Google Gemini to assist with computational pipeline implementation, mathematical model formulation, literature organization, and English manuscript drafting and editing. All primary data retrieval, de novo RNA-seq quantification, statistical tests, cross-validation runs, sensitivity analyses, and numerical verifications were executed reproducibly and reviewed by the author, who takes full responsibility for the scientific integrity and content of this manuscript.

---

## 7. References

1. Devauchelle-Pensec V, Mariette X, Jousse-Joulin S, et al. Treatment of primary Sjögren syndrome with rituximab: a randomized trial (TEARS). *Ann Intern Med*. 2014;160(4):233-242.
2. Bowman SJ, Everett CC, O'Dwyer JL, et al. Randomized controlled trial of rituximab and cost-effectiveness analysis in treating fatigue and oral dryness in primary Sjögren's syndrome (TRACTISS). *Arthritis Rheumatol*. 2017;69(7):1440-1450.
3. Pontarini E, Sciacca E, Chowdhury F, et al. Serum and tissue biomarkers associated with Composite of Relevant Endpoints for Sjögren Syndrome (CRESS) and Sjögren Tool for Assessing Response (STAR) to B cell-targeted therapy in TRACTISS. *Arthritis Rheumatol*. 2024; doi:10.1002/art.42772.
4. Pontarini E, Lucchesi D, Sciacca E, et al. Transcriptomic profiling of Sjögren's disease salivary glands identifies signatures associated with both follicular and extrafollicular responses linked to rheumatoid factor and anti-La/SSB seropositivity. *Ann Rheum Dis*. 2025; doi:10.1016/j.ard.2025.07.021.
5. Devauchelle-Pensec V, Cagnard N, Pers JO, Youinou P, Saraux A, Chiocchia G. Gene expression profile in the salivary glands of primary Sjögren's syndrome patients before and after treatment with rituximab. *Arthritis Rheum*. 2010;62(8):2262-2271. doi:10.1002/art.27509.
6. Patro R, Duggal G, Love MI, Irizarry RA, Kingsford C. Salmon provides fast and bias-aware quantification of transcript expression. *Nat Methods*. 2017;14(4):417-419.
7. Ng CM, Bruno R, Combs D, Davies B. Population pharmacokinetics of rituximab (anti-CD20 monoclonal antibody) in rheumatoid arthritis patients during a phase II clinical trial. *J Clin Pharmacol*. 2005;45(7):792-801. doi:10.1177/0091270005277075.
8. Nayar S, Campos J, Smith CG, et al. Immunofibroblasts are pivotal drivers of tertiary lymphoid structure formation and local pathology. *Proc Natl Acad Sci U S A*. 2019;116(27):13490-13497. doi:10.1073/pnas.1905301116.
9. Szyszko EA, Brokstad KA, Oijordsbakken G, et al. Salivary glands of primary Sjögren's syndrome patients express factors vital for plasma cell survival. *Arthritis Res Ther*. 2011;13(1):R2. doi:10.1186/ar3220.
10. Bombardieri M, Barone F, Lucchesi D, et al. Inducible tertiary lymphoid structures, autoimmunity, and exocrine dysfunction in a novel model of salivary gland inflammation in C57BL/6 mice. *J Immunol*. 2012;189(7):3767-3776. doi:10.4049/jimmunol.1201216.
11. Cha S, Nagashima H, Brown VB, Peck AB, Humphreys-Beher MG. Two NOD Idd-associated intervals contribute synergistically to the development of autoimmune exocrinopathy (Sjögren's syndrome) on a healthy murine background. *Arthritis Rheum*. 2002;46(5):1390-1398. doi:10.1002/art.10258.
