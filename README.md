# Longitudinal Immunofibrosis Dynamics in Primary Sjögren's Disease

**Author:** Reiji Yoshikai (Independent Researcher, Japan)
**ORCID:** https://orcid.org/0009-0005-9097-5454
**Contact:** sukuyoshi.256@gmail.com
**Repository:** https://github.com/sukuyoshi/Longitudinal-Immunofibrosis-Dynamics-in-Primary-Sjogren-s-Disease

## Overview
This repository archives the fully reproducible code, de-identified gene-module summaries, model calibration and leave-one-patient-out cross-validation (LOOCV) outputs, publication-quality figures, and manuscript files accompanying the preprint:

> *Two-Course Tissue B-Cell Depletion Threshold, Persistent IFN and Plasma-Cell Niches, and Identifiable Immunofibrosis Dynamics in Primary Sjögren's Disease*

## Public Data Sources
1. **Cohort 1 (`E-MEXP-1883`):** ArrayExpress / BioStudies salivary gland microarray cohort (corticosteroid-free rituximab; 13 V0 baseline samples, 11 paired V0-to-V5 biopsies; Devauchelle-Pensec et al., *Arthritis Rheum.* 2010).
2. **Cohort 2 (`E-MTAB-15225` / ENA `ERP173460`):** TRACTISS double-blind, placebo-controlled RCT minor salivary gland RNA-seq cohort (all 27 complete 3-timepoint samples across Weeks 0, 16, and 48; 5 rituximab, 4 placebo; Pontarini, Sciacca et al., *Arthritis Rheumatol.* 2024).

## Key Quantitative Findings
- **Cohort 1 (`E-MEXP-1883`):** Baseline `IFN_core` predicts SF-36 improvement with AUROC = 0.952 (exact MWU `p = 0.0047`, 10,000-permutation `p = 0.0026`), whereas legacy baseline fibrosis (`D_damage_fibrosis`, `Fibrosis_ECM_pure`) fails (`AUROC = 0.476`, `p = 0.945`). Post-treatment `Apoptosis_Damage_pure` declines significantly (`p = 0.0244`), and `Fibrosis_ECM_pure` diverges between responders (`-0.431 SD`) and non-responders (`+0.319 SD`, `p = 0.0485`).
- **Cohort 2 (`TRACTISS` RCT, 27/27 complete samples):** Tissue `CD20_Bcell_target` shows no separation from placebo after Course 1 at Week 16 (`p = 0.413`) but achieves complete separation after Course 2 at Week 48 (`p = 0.0159`, AUROC = 1.00). Both `Plasma_cell_longlived` (`p = 0.730`) and `IFN_core` (`p = 0.905`) remain persistently refractory. `Apoptosis_Damage_pure` is suppressed versus placebo progression already at Week 16 (`p = 0.0318`).
- **Identifiable First-Principles Model (v4.2):** 6 free parameters with full-rank sensitivity Jacobian (`Jacobian condition number = 5.57`, equivalent Gauss-Newton FIM `condition number = 31.0`), beating the zero-change null model in strict LOOCV both across the 4 dynamic modules alone (72 unseen observations: `r = 0.463`, observation-level nominal `p = 4.29e-5`, exact patient-block permutation `p = 0.0173` across all `9! = 362,880` permutations, `R^2 = +0.184`, RMSE `0.644` vs `0.716`) and across all 6 modules combined (108 observations: `r = 0.391`, nominal `p = 2.85e-5`, patient-block permutation `p = 0.0173`, `R^2 = +0.138`, RMSE `0.631` vs `0.681`), and robust across a 15-point fixed-parameter sensitivity grid (15/15 beating null).

## Directory Structure
- `manuscript/`: Submission-ready preprint PDF (`Preprint_Submission_Yoshikai.pdf`) and full Markdown manuscript (`Preprint_Manuscript_Full.md`).
- `figures/`: Publication-quality Figures 1-5 (300 DPI PNG and vector PDF).
- `results/`: A priori specified falsification results, Salmon QC, de-identified module scores, strict LOOCV summaries, and 15-point sensitivity analysis.
- `scripts/`: End-to-end Python and Docker/Salmon reproducibility scripts (portable relative paths).

## Reproduction Workflow
1. **Cohort 1 (`E-MEXP-1883`):**
   - `python scripts/download_emexp1883.py`
   - `python scripts/analyze_emexp1883_falsification.py`
2. **Cohort 2 (`E-MTAB-15225` / TRACTISS):**
   - `python scripts/build_tractiss_manifest.py`
   - `python scripts/setup_salmon_reference.py` (Docker `combinelab/salmon:latest`, Salmon v2.12.0 Rust rewrite, digest `sha256:d76cd273f29c8dd1`, Ensembl GRCh38 r113)
   - `python scripts/run_tractiss_docker_salmon.py full3 3 3.5 6` (Docker `ncbi/sra-tools:latest` + `combinelab/salmon:latest`)
   - `python scripts/analyze_tractiss_emtab15225.py`
3. **Model v4.2 Identifiability, LOOCV, and Figures:**
   - `python scripts/model_v4_first_principles.py`
   - `python scripts/fit_model_v4_2_mass_action.py`
   - `python scripts/generate_preprint_figures.py`
   - `python scripts/build_biorxiv_pdf.py`

## Use of Artificial Intelligence Tools
During the preparation of this study, the author used Google Gemini to assist with computational pipeline implementation, mathematical model formulation, literature organization, and English manuscript drafting and editing. All analyses and results were reproducibly executed and reviewed by the author, who assumes full responsibility for the content.

## License
- Code (`scripts/`): MIT License.
- Manuscript, figures, and derived summary tables: CC-BY 4.0.
