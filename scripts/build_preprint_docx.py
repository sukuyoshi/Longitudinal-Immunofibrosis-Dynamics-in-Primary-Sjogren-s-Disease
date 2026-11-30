import os
import re
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image as PILImage

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG_DIR = os.path.join(BASE_DIR, "figures")
EQ_DIR = os.path.join(FIG_DIR, "equations")
DOCS_DIR = os.path.join(BASE_DIR, "docs")
OUT_DOCX = os.path.join(DOCS_DIR, "Preprint_Submission_Yoshikai.docx")

NAVY = RGBColor(0x0B, 0x3C, 0x5D)
BLUE = RGBColor(0x1D, 0x4E, 0x89)
DARK = RGBColor(0x1A, 0x1A, 0x1A)
GRAY = RGBColor(0x44, 0x44, 0x44)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

TOKEN_RE = re.compile(r"(<b>|</b>|<i>|</i>|<sub>|</sub>|<sup>|</sup>)")


def set_cell_shading(cell, hex_color):
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=60, bottom=60, left=90, right=90):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_borders(table):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="6" w:space="0" w:color="0B3C5D"/>'
        '<w:bottom w:val="single" w:sz="8" w:space="0" w:color="0B3C5D"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="CCCCCC"/>'
        '<w:left w:val="none"/>'
        '<w:right w:val="none"/>'
        '<w:insideV w:val="none"/>'
        "</w:tblBorders>"
    )
    tblPr.append(borders)


def add_rich_runs(p, markup, font_name="Times New Roman", font_size=10.5, color=DARK, base_bold=False):
    bold = base_bold
    italic = False
    sub = False
    sup = False
    for tok in TOKEN_RE.split(markup):
        if not tok:
            continue
        if tok == "<b>":
            bold = True
        elif tok == "</b>":
            bold = base_bold
        elif tok == "<i>":
            italic = True
        elif tok == "</i>":
            italic = False
        elif tok == "<sub>":
            sub = True
        elif tok == "</sub>":
            sub = False
        elif tok == "<sup>":
            sup = True
        elif tok == "</sup>":
            sup = False
        else:
            r = p.add_run(tok)
            r.font.name = font_name
            r.font.size = Pt(font_size)
            r.font.color.rgb = color
            r.bold = bold
            r.italic = italic
            r.font.subscript = sub
            r.font.superscript = sup


def add_body_p(doc, markup, space_after=6, font_size=10.5, justify=True, left_indent=0.0, first_line_indent=0.0):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.18
    if justify:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if left_indent:
        p.paragraph_format.left_indent = Inches(left_indent)
    if first_line_indent:
        p.paragraph_format.first_line_indent = Inches(first_line_indent)
    add_rich_runs(p, markup, font_name="Times New Roman", font_size=font_size, color=DARK)
    return p


def add_heading(doc, text, level=1):
    p = doc.add_paragraph()
    p.paragraph_format.keep_with_next = True
    if level == 1:
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(5)
        add_rich_runs(p, text, font_name="Arial", font_size=12.0, color=NAVY, base_bold=True)
    else:
        p.paragraph_format.space_before = Pt(9)
        p.paragraph_format.space_after = Pt(4)
        add_rich_runs(p, text, font_name="Arial", font_size=10.5, color=BLUE, base_bold=True)
    return p


def add_centered_image(doc, img_path, max_width_in=6.5, max_height_in=7.0, space_before=4, space_after=6):
    with PILImage.open(img_path) as im:
        w_px, h_px = im.size
    aspect = h_px / float(w_px)
    w = max_width_in
    h = w * aspect
    if h > max_height_in:
        h = max_height_in
        w = h / aspect
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.add_run().add_picture(img_path, width=Inches(w))
    return p


def add_styled_table(doc, headers, rows, col_widths):
    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl)

    for j, h_txt in enumerate(headers):
        cell = tbl.rows[0].cells[j]
        cell.width = Inches(col_widths[j])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(cell, "0B3C5D")
        set_cell_margins(cell, top=70, bottom=70, left=80, right=80)
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        add_rich_runs(p, h_txt, font_name="Arial", font_size=8.2, color=WHITE, base_bold=True)

    for i, row in enumerate(rows):
        bg = "F4F7FA" if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(row):
            cell = tbl.rows[i + 1].cells[j]
            cell.width = Inches(col_widths[j])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_shading(cell, bg)
            set_cell_margins(cell, top=55, bottom=55, left=80, right=80)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            add_rich_runs(p, val, font_name="Arial", font_size=8.0, color=DARK)
    return tbl


def main():
    doc = Document()
    for sec in doc.sections:
        sec.page_width = Inches(8.5)
        sec.page_height = Inches(11.0)
        sec.top_margin = Inches(0.85)
        sec.bottom_margin = Inches(0.85)
        sec.left_margin = Inches(0.85)
        sec.right_margin = Inches(0.85)
        sec.different_first_page_header_footer = True
        hdr = sec.header.paragraphs[0]
        hdr.alignment = WD_ALIGN_PARAGRAPH.LEFT
        add_rich_runs(
            hdr,
            "Yoshikai  |  Longitudinal Immunofibrosis Dynamics in Primary Sjögren's Disease\tPreprint",
            font_name="Arial",
            font_size=8.0,
            color=GRAY,
        )

    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Pt(8)
    add_rich_runs(
        p_title,
        "Two-Course Tissue B-Cell Depletion Threshold, Persistent IFN and Plasma-Cell Niches, and Identifiable Immunofibrosis Dynamics in Primary Sjögren's Disease",
        font_name="Arial",
        font_size=15.0,
        color=DARK,
        base_bold=True,
    )

    p_auth = doc.add_paragraph()
    p_auth.paragraph_format.space_after = Pt(3)
    add_rich_runs(p_auth, "Reiji Yoshikai", font_name="Arial", font_size=11.0, color=DARK, base_bold=True)

    p_aff = doc.add_paragraph()
    p_aff.paragraph_format.space_after = Pt(3)
    add_rich_runs(
        p_aff,
        "Independent Researcher, Japan  |  Correspondence: sukuyoshi.256@gmail.com  |  ORCID: https://orcid.org/0009-0005-9097-5454",
        font_name="Arial",
        font_size=9.0,
        color=GRAY,
    )

    p_meta = doc.add_paragraph()
    p_meta.paragraph_format.space_after = Pt(10)
    add_rich_runs(
        p_meta,
        "<b>Subject Area:</b> Immunology / Systems Biology  |  <b>Keywords:</b> primary Sjögren's disease, rituximab, TRACTISS, longitudinal salivary gland transcriptomics, type I interferon, ectopic lymphoid structures, identifiable ODE modeling",
        font_name="Arial",
        font_size=8.5,
        color=GRAY,
    )

    add_heading(doc, "Abstract", level=1)
    add_body_p(
        doc,
        "<b>Background:</b> Anti-CD20 B-cell depletion therapy (rituximab) in primary Sjögren's disease (pSS) produces heterogeneous target-organ and clinical outcomes. Mechanistic dynamical models calibrated directly on longitudinal human salivary gland trajectories—rather than cross-sectional interpolations—remain scarce.",
        space_after=4,
        font_size=9.8,
    )
    add_body_p(
        doc,
        "<b>Methods:</b> We performed an a priori specified, falsification-oriented secondary analysis of two independent longitudinal human salivary gland cohorts treated with rituximab: (1) a French corticosteroid-free open-label cohort (E-MEXP-1883; 13 baseline V0 samples with EVA/SF-36 clinical outcomes and 11 paired V0-to-V5 biopsies) and (2) the UK double-blind, placebo-controlled TRACTISS randomized clinical trial (E-MTAB-15225 / ENA ERP173460), from which we quantified all 27 complete 3-timepoint RNA-seq samples (Weeks 0, 16, and 48; 5 rituximab and 4 placebo patients; 31.2–77.9 million read pairs per sample) de novo against Ensembl GRCh38 using Salmon v2.12.0 (Rust rewrite, combinelab/salmon:latest). Guided by empirical falsification of legacy static-fibrosis assumptions, we formulated a parsimonious 6-parameter cumulative-depletion and mass-action immunofibrosis ordinary differential equation (ODE) model (v4.2) and evaluated generalization via strict leave-one-patient-out cross-validation (LOOCV) and Jacobian / Fisher Information Matrix (FIM) identifiability analysis.",
        space_after=4,
        font_size=9.8,
    )
    add_body_p(
        doc,
        "<b>Results:</b> In E-MEXP-1883, the legacy hypothesis that high baseline fibrotic/damage expression predicts non-response was falsified (SF-36 AUROC = 0.476, exact Mann-Whitney U <i>p</i> = 0.945). Instead, baseline type I interferon (IFN_core) strongly separated SF-36 clinical responders from non-responders (AUROC = 0.952, exact <i>p</i> = 0.0047, 10,000-permutation <i>p</i> = 0.0026), tissue apoptosis/damage (CASP3, BAX, MMP9, VIM) declined significantly post-treatment (Wilcoxon <i>p</i> = 0.0244), and extracellular matrix (ECM) fibrosis diverged oppositely in any-response clinical responders (-0.431 SD) versus non-responders (+0.319 SD; exact <i>p</i> = 0.0485). In the independent TRACTISS RCT, single-course rituximab failed to separate tissue CD20_Bcell_target from placebo at Week 16 (RTX -0.086 vs placebo +0.339 log2 TPM; <i>p</i> = 0.413), whereas a second course achieved complete arm separation at Week 48 (RTX -0.938 vs placebo +0.518; exact <i>p</i> = 0.0159, AUROC = 1.00). Despite deep tissue B-cell depletion at Week 48, long-lived plasma cells (<i>p</i> = 0.730) and type I IFN signatures (<i>p</i> = 0.905) remained persistently unchanged relative to placebo. Consistent with E-MEXP-1883, tissue apoptosis/damage was significantly suppressed versus placebo progression already at Week 16 (RTX -0.021 vs placebo +0.560; exact <i>p</i> = 0.0318), while ectopic lymphoid structure (ELS) immunofibroblasts exhibited a non-significant delayed downward trend between Weeks 16 and 48 (RTX -0.622 vs placebo -0.178; exact <i>p</i> = 0.905). Model v4.2 was structurally well-conditioned (normalized Jacobian condition number = 5.57; Gauss-Newton FIM condition number = 31.0) and outperformed the zero-change null benchmark in strict LOOCV both across the four dynamic modules alone (72 unseen observations: <i>r</i> = 0.463, observation-level nominal <i>p</i> = 4.29e-5, exact patient-block permutation <i>p</i> = 0.0173, <i>R</i><sup>2</sup> = +0.184, RMSE 0.644 vs null 0.716) and across all six modules combined (108 observations: <i>r</i> = 0.391, nominal <i>p</i> = 2.85e-5, patient-block permutation <i>p</i> = 0.0173, <i>R</i><sup>2</sup> = +0.138, RMSE 0.631 vs null 0.681), beating the null in every dynamic module (CD20_Bcell <i>r</i> = 0.639, nominal <i>p</i> = 0.0043; Apoptosis_Damage <i>r</i> = 0.442; Immunofibroblast_ELS <i>r</i> = 0.397; Fibrosis_ECM <i>r</i> = 0.281).",
        space_after=4,
        font_size=9.8,
    )
    add_body_p(
        doc,
        "<b>Conclusions:</b> Human salivary gland immunopathology under anti-CD20 therapy behaves as a three-tier coupled dynamical system: (i) a cumulative two-course threshold governing tissue B-cell depletion and delayed ELS stromal remodeling, (ii) CD20-refractory long-lived plasma-cell and type I IFN axes that persist autonomously, and (iii) dynamic ECM remodeling governed by mass-action reversibility in active disease versus progression in low-IFN/low-baseline states. This identifiable framework provides a falsifiable preclinical rationale for testing time-synchronized multi-target pulse regimens aimed at durable off-drug remission in experimental animal models.",
        space_after=8,
        font_size=9.8,
    )

    add_heading(doc, "1. Introduction", level=1)
    add_body_p(
        doc,
        "Primary Sjögren's disease (pSS) is a systemic autoimmune epithelitis characterized by lymphocytic infiltration of exocrine glands, ectopic lymphoid structure (ELS) formation driven by specialized immunofibroblasts [1], survival niches for long-lived plasma cells [2], type I interferon (IFN) activation, progressive fibrotic remodeling, and salivary dysfunction. Although B-cell hyperactivity is a central hallmark of pSS, large randomized controlled trials (RCTs) of the anti-CD20 monoclonal antibody rituximab—including TEARS and TRACTISS—yielded mixed or negative primary clinical endpoints despite profound peripheral B-cell depletion [3, 4]. Recent translational studies of TRACTISS salivary gland biopsies have underscored marked heterogeneity across follicular, extrafollicular, and stromal transcriptional signatures [5, 6].",
    )
    add_body_p(
        doc,
        "A persistent obstacle to rational therapeutic regimen design in chronic autoimmunity is reliance on either cross-sectional omics associations or over-parameterized simulations lacking longitudinal target-organ validation and structural identifiability. Two mechanistic questions remain quantitatively unresolved in human pSS target tissue: (1) why single-course B-cell depletion fails to reset glandular pathology and which compartments persist across repeated courses, and (2) whether glandular ECM fibrosis acts as a static irreversible barrier prior to therapy or as a dynamic state variable capable of reversible attenuation in defined endotypes.",
    )
    add_body_p(
        doc,
        "Here we perform an a priori specified, falsification-first secondary analysis across two independent longitudinal human salivary gland cohorts: a corticosteroid-free French rituximab microarray cohort (E-MEXP-1883) [7] and the UK double-blind placebo-controlled TRACTISS RCT (E-MTAB-15225 / ERP173460), for which we quantified all 27 complete 3-timepoint RNA-seq samples directly from raw sequencing reads. We show how empirical falsification of legacy static-fibrosis assumptions directly motivated an identifiable 6-parameter dynamical model (v4.2) validated by strict leave-one-patient-out cross-validation (LOOCV) and fixed-parameter sensitivity analysis, yielding falsifiable preclinical hypotheses for animal testing.",
    )

    add_heading(doc, "2. Results", level=1)
    add_heading(doc, "2.1 Empirical Falsification in Corticosteroid-Free Cohort (E-MEXP-1883)", level=2)
    add_body_p(
        doc,
        "To prevent post-hoc gene selection bias, four biological state modules locked a priori from our prior unpublished cross-sectional workflow (locked gene lists archived in the study repository: P_parenchyma, D_damage_fibrosis, I_cyt_effector, I_reg_tolerance) together with orthogonal mechanistic benchmark modules (IFN_core, B_cell_core, Fibrosis_ECM_pure, Apoptosis_Damage_pure, T_cell_core) were applied unaltered to E-MEXP-1883 (13 baseline V0 biopsies: SF-36 response 7 responders [R] vs 6 non-responders [NR], EVA response 8 R vs 5 NR, any-response [EVA or SF-36] 10 R vs 3 NR, dual EVA+SF-36 5 R vs 8 NR; 11 complete V0-to-V5 paired biopsies: any-response 8 R vs 3 NR, SF-36 5 R vs 6 NR, EVA 6 R vs 5 NR, dual EVA+SF-36 3 R vs 8 NR; following two infusions of rituximab 375 mg/m<sup>2</sup> spaced 15 days apart without corticosteroid pre-medication; zero-leak V0-referenced Z-scoring on log2 GC-RMA intensities). Three decisive findings emerged (Figure 1, Table 1):",
    )
    for b_txt in [
        "• <b>Falsification of the Static Baseline Fibrosis Hypothesis:</b> Neither composite D_damage_fibrosis nor Fibrosis_ECM_pure predicted clinical failure prior to therapy across any endpoint (SF-36 AUROC = 0.476, exact Mann-Whitney U <i>p</i> = 0.945 for both; any-response non-responder prediction AUROC = 0.300 and 0.367, respectively).",
        "• <b>Dominant Baseline Predictive Role of Type I IFN (IFN_core):</b> Decomposing effector inflammation revealed that baseline IFN_core strongly separated SF-36 clinical responders (+0.685 SD) from non-responders (-0.799 SD) with AUROC = 0.952 (exact MWU <i>p</i> = 0.0047; 10,000-permutation <i>p</i> = 0.0026; identical AUROC = 0.952 on raw-scale sensitivity analysis), whereas B_cell_core alone showed no separation (AUROC = 0.405, <i>p</i> = 0.628).",
        "• <b>Significant Apoptosis Suppression and Bifurcating Fibrosis Trajectories:</b> Across all 11 paired biopsies, Apoptosis_Damage_pure (CASP3, BAX, MMP9, VIM) was the sole module exhibiting cohort-wide significant decline (mean delta <i>Z</i> = -0.388, two-sided Wilcoxon <i>p</i> = 0.0244, paired t-test <i>p</i> = 0.0214). Crucially, Fibrosis_ECM_pure behaved as a dynamic bifurcating variable: it decreased in clinical responders (mean -0.431 SD; dual EVA+SF-36 responders -0.932 SD) but increased in every non-responder (mean +0.319 SD; between-group exact MWU <i>p</i> = 0.0485). The patient with the highest baseline ECM fibrosis (+1.697 SD) and highest IFN_core (+1.441 SD) exhibited profound reversible fibrosis collapse (-2.039 SD) with parenchymal recovery (+0.995 SD), whereas low-IFN non-responders exhibited progressive fibrotic elevation (Figure 1C). Exploratory niche decomposition confirmed that after a single course, glandular CD20_Bcell_target fell minimally (-0.155 SD, <i>p</i> = 0.966) and Plasma_cell_longlived remained completely intact (+0.109 SD, <i>p</i> = 0.520).",
    ]:
        add_body_p(doc, b_txt, space_after=4, left_indent=0.22, first_line_indent=-0.12)

    add_heading(doc, "2.2 Independent Replication in the Double-Blind TRACTISS RCT (E-MTAB-15225)", level=2)
    add_body_p(
        doc,
        "We next tested whether these mechanisms replicate in the UK double-blind placebo-controlled TRACTISS RCT on an independent RNA-seq platform. All 27 samples from patients with complete 3-timepoint minor salivary gland biopsies (Weeks 0, 16, and 48; 5 rituximab patients receiving courses at Weeks 0/2 and 24/26, and 4 placebo patients; 31.2–77.9 million paired reads per sample; Salmon selective-alignment mapping rate 53.75%–71.82%) were quantified de novo against Ensembl GRCh38. Applying the identical locked modules revealed four consistent signatures (Figure 2, Figure 3, Table 1):",
    )
    for b_txt in [
        "• <b>Cumulative Two-Course Threshold for Tissue CD20+ B-Cell Depletion:</b> At Week 16 (after Course 1), tissue CD20_Bcell_target did not separate rituximab from placebo (RTX -0.086 vs placebo +0.339 log2 TPM; exact MWU <i>p</i> = 0.413), replicating incomplete single-course tissue clearance in E-MEXP-1883. After Course 2 (Weeks 24/26), however, all 5 rituximab patients declined (mean -0.938) while all 4 placebo patients increased (mean +0.518), achieving complete separation at Week 48 (exact MWU <i>p</i> = 0.0159, AUROC = 1.00).",
        "• <b>Persistence of Long-Lived Plasma Cells and Autonomous Type I IFN:</b> Despite complete tissue CD20+ B-cell separation at Week 48, Plasma_cell_longlived showed no significant difference from placebo at Week 16 (<i>p</i> = 0.905) or Week 48 (RTX -0.367 vs placebo -0.220, <i>p</i> = 0.730). Likewise, IFN_core remained completely refractory to two courses of rituximab (Week 48 RTX +0.386 vs placebo -0.087, <i>p</i> = 0.905).",
        "• <b>Early Apoptosis Suppression and Descriptive Delayed ELS Stromal Trend:</b> Replicating E-MEXP-1883, Apoptosis_Damage_pure was significantly suppressed relative to placebo progression already at Week 16 (RTX -0.021 vs placebo +0.560; exact MWU <i>p</i> = 0.0318), with sustained divergence at Week 48 (RTX -0.367 vs placebo +0.435, <i>p</i> = 0.111). Immunofibroblast_ELS_niche remained stable during Course 1 (W0–W16 RTX +0.159 vs placebo +0.379, <i>p</i> = 0.730) and exhibited a descriptive delayed downward trend between Weeks 16 and 48 (RTX -0.622 vs placebo -0.178; exact MWU <i>p</i> = 0.905, W0–W48 <i>p</i> = 0.286, not statistically significant at <i>N</i> = 9).",
        "• <b>Individual Fibrosis Bifurcation:</b> Placebo patients exhibited natural fibrotic progression (W0–W16 +0.813; W0–W48 +0.173). Among rituximab patients, high-baseline-fibrosis active-IFN patients (RTX-2 and RTX-4) displayed marked Week 48 fibrotic regression (-1.010 and -0.595 log2 TPM), whereas the lowest-baseline-IFN, parenchymally depleted patient (RTX-3) progressed sharply (+0.870 log2 TPM) alongside rising plasma-cell and immunofibroblast scores.",
    ]:
        add_body_p(doc, b_txt, space_after=4, left_indent=0.22, first_line_indent=-0.12)

    add_heading(doc, "2.3 Falsification-Driven Construction, Strict LOOCV, and Sensitivity Analysis of Model v4.2", level=2)
    add_body_p(
        doc,
        "Unconstrained fixed-constant ODE formulations (v4.0) and naive two-compartment washout formulations (v4.1) were decisively falsified against real TRACTISS trajectories (v4.0 arm-level <i>R</i><sup>2</sup> = -8.04, Jacobian condition number 4.29e5; v4.1 LOOCV <i>R</i><sup>2</sup> = -1.93) because they violated three empirical constraints: (i) chronic placebo baselines sit near a quasi-steady state with slow fibrotic drift rather than undergoing explosive growth, (ii) glandular B-cell collapse exhibits cumulative multi-course lag, and (iii) ECM regression obeys mass-action dependence on excess active fibrosis above basal levels.",
    )
    add_body_p(
        doc,
        "Embedding strictly these three empirical principles produced a parsimonious 6-parameter ODE model (v4.2) evaluated via strict leave-one-patient-out cross-validation (LOOCV) across all 27 TRACTISS samples (9 patients), with all 6 rate parameters and mass-action fibrosis bounds re-estimated exclusively on the 8 training patients per fold (Figure 4, Table 2). Model v4.2 achieved full-rank structural identifiability (parameter-normalized Jacobian condition number = 5.57; equivalent Gauss-Newton FIM condition number = 31.0; fitted rates <i>k</i><sub>B</sub> = 0.01360, <i>k</i><sub>els</sub> = 0.00145, <i>k</i><sub>F,drift</sub> = 0.00173, <i>k</i><sub>F,rev</sub> = 0.00846, <i>k</i><sub>apop,drift</sub> = 0.00153, <i>k</i><sub>apop,rev</sub> = 0.00691). Because two compartments (Plasma_cell_longlived and IFN_core) are constrained to zero change under anti-CD20 monotherapy, we evaluated LOOCV strictly on the <b>four dynamic modules alone (72 unseen observations)</b> as well as across all six modules (108 observations), reporting both observation-level nominal Pearson <i>p</i>-values and an <b>exact patient-level block permutation test</b> across all 9! = 362,880 whole-patient permutations to account for within-patient and cross-module non-independence: on the 72 dynamic observations, Model v4.2 achieved <b>LOOCV <i>r</i> = +0.4626 (observation-level nominal <i>p</i> = 4.29e-5; exact patient-block permutation <i>p</i> = 0.0173), <i>R</i><sup>2</sup> = +0.1841, and RMSE = 0.6442 vs null 0.7164 (-10.1% error)</b>; across all 108 observations, LOOCV <i>r</i> = +0.3911 (nominal <i>p</i> = 2.85e-5; exact patient-block permutation <i>p</i> = 0.0173), <i>R</i><sup>2</sup> = +0.1377, and RMSE = 0.6313 vs null 0.6812. Every dynamic module outperformed the zero-change null benchmark: CD20_Bcell (<i>r</i> = +0.639, nominal <i>p</i> = 0.0043, -18.0% RMSE), Apoptosis_Damage (<i>r</i> = +0.442, -10.9% RMSE), Immunofibroblast_ELS (<i>r</i> = +0.397, -3.8% RMSE), and Fibrosis_ECM (<i>r</i> = +0.281, -6.3% RMSE). Furthermore, a 15-point fixed-parameter sensitivity sweep across <i>τ</i><sub>E</sub> ∈ [100, 180] d and <i>γ</i><sub>B,rec</sub> ∈ [0.001, 0.005] d<sup>−1</sup> confirmed that LOOCV beat the null benchmark in <b>15/15 (100%)</b> configurations (dynamic 72-obs <i>r</i> = 0.458–0.483, <i>R</i><sup>2</sup> = +0.178 to +0.198, RMSE = 0.639–0.647 < 0.716), ruling out brittle tuning of fixed time constants.",
    )

    add_heading(doc, "2.4 Falsifiable Preclinical Predictions: Multi-Target Synchronized Pulse Hypothesis", level=2)
    add_body_p(
        doc,
        "Because human RCT trajectories establish that two courses of anti-CD20 collapse tissue B cells while leaving long-lived plasma cells and type I IFN intact, single-agent B-cell depletion cannot reliably clear the autonomous inflammatory basin. To analyze long-term fibrotic irreversibility theoretically, we examined an extended slow-fast Hill-type immunofibrosis subsystem (Methods Section 4.4), in which tissue stiffening <i>S</i> amplifies TGF-β/mechanotransductive fibroblast self-activation:",
    )
    add_centered_image(doc, os.path.join(EQ_DIR, "eq1_scrit.png"), max_width_in=6.2, max_height_in=0.9)
    add_body_p(
        doc,
        "At <i>I</i> = 0, a saddle-node bifurcation creates a stable autonomous fibrotic attractor whenever irreversible scar fraction exceeds <i>S</i><sub>crit</sub> (for reference kinetic parameters <i>γ</i><sub>F</sub> = 0.08 d<sup>−1</sup>, <i>K</i><sub>F</sub> = 0.45, <i>a</i><sub>F,auto</sub> = 0.055 d<sup>−1</sup>, <i>s</i><sub>mech</sub> = 1.00, this yields <i>S</i><sub>crit</sub> = 30.9%; Figure 5A). Counterfactual multi-target pulse extensions of the TRACTISS-calibrated v4.2 model (Methods Section 4.4; Figure 5B) formulate a strictly preclinical, falsifiable hypothesis to be tested in experimental mouse models (Figure 5C): finite-duration multi-target pulses synchronizing anti-CD20/anti-BAFF-R with type I IFN/JAK or plasma-cell niche blockade across the delayed ELS decay window—plus anti-fibrotic co-pulsing in high-scar endotypes—are required to induce durable off-drug remission.",
    )

    add_heading(doc, "3. Discussion and Limitations", level=1)
    add_body_p(
        doc,
        "By confronting a priori specified systems-immunology modules with two independent longitudinal human salivary gland cohorts—including de novo quantification of all 27 complete 3-timepoint TRACTISS biopsies—this study reconciles an apparent paradox in pSS translational immunology. Although high baseline IFN_core strongly predicted clinical improvement in E-MEXP-1883 (AUROC = 0.952), IFN_core itself did not decline after two rituximab courses in TRACTISS (<i>p</i> = 0.905). Dynamically, baseline IFN serves as a state-regime indicator identifying patients in an active, immune-coupled, reversible remodeling phase where suppressing B-cell-driven apoptosis permits excess ECM fibrosis to regress. Conversely, the dual persistence of CD20-negative long-lived plasma cells [2] and autonomous type I IFN explains why single-agent B-cell depletion achieves incomplete resolution and motivates time-synchronized multi-target regimens.",
    )
    add_body_p(
        doc,
        "<b>Limitations:</b> (1) Repeat salivary gland biopsy cohorts are inherently small (<i>N</i> = 11 pairs in E-MEXP-1883; <i>N</i> = 9 complete 3-timepoint patients / 27 samples in TRACTISS), warranting cautious interpretation of nominal secondary <i>p</i>-values and motivating our strict 6-parameter identifiable design and LOOCV validation. (2) Public TRACTISS metadata (E-MTAB-15225) provide randomized arm and timepoint labels but not patient-level CRESS/STAR clinical outcomes; linking these trajectories to clinical endpoints via formal consortium data access is a priority next step. (3) Bulk tissue RNA shifts reflect combined changes in cellular proportions and per-cell transcription, motivating future single-cell and spatial deconvolution. (4) Multi-target pulse simulations remain theoretical preclinical hypotheses requiring causal testing in experimental animal models (e.g., adenovirus-induced sialadenitis [8] or C57BL/6.NOD-Aec1Aec2 mice [9]) rather than clinical recommendations.",
    )

    add_heading(doc, "4. Methods", level=1)
    add_body_p(
        doc,
        "<b>4.1 Cohorts and De-Identification:</b> (1) E-MEXP-1883 (ArrayExpress/BioStudies) comprises Affymetrix HG-U133 Plus 2.0 (GPL570) salivary gland biopsies from 15 pSS patients treated with two corticosteroid-free rituximab infusions (375 mg/m<sup>2</sup>, 15-day interval; 26 processed GC-RMA samples, 13 V0 baseline, 11 complete V0-to-V5 pairs) with binary EVA and SF-36 improvement outcomes [7]. Unambiguous 1-to-1 probes mapped via GPL570.annot.gz were median-aggregated per gene, log2-transformed (with raw-scale sensitivity confirmation), Z-scored per gene exclusively against baseline V0 distributions, and aggregated into module scores by arithmetic mean across constituent genes. (2) E-MTAB-15225 / ERP173460 comprises paired-end minor salivary gland RNA-seq reads from the UK double-blind TRACTISS RCT [4, 5]. All 27 samples from complete 3-timepoint patients (Weeks 0, 16, 48; 5 RTX, 4 Placebo) were retrieved via the NCBI SRA AWS Open Data mirror and quantified using Salmon v2.12.0 (Rust rewrite of Salmon [10]; official Docker image combinelab/salmon:latest, digest sha256:d76cd273f29c8dd1; selective-alignment mode, --gcBias, --libType A) against Ensembl GRCh38 release-113 cDNA (194,167 non-duplicate transcripts). Transcript TPMs were summed to gene level, transformed as log2(TPM + 1), and aggregated into module scores by arithmetic mean across each module's constituent genes. All patient identifiers in tables and figures are anonymized.",
    )
    add_body_p(
        doc,
        "<b>4.2 A Priori Specified Modules and Statistical Testing:</b> Module gene lists were locked a priori from our prior unpublished cross-sectional workflow (archived in the study repository) without post-hoc modification: P_parenchyma (AQP5, AQP3, MUC5B, MUC7, LTF, LYZ, PIP, AMY1A, CLDN1, CDH1, EPCAM); D_damage_fibrosis (COL1A1, COL3A1, FN1, TGFB1, MMP9, CASP3, BAX, VIM, ACTA2, TIMP1); I_cyt_effector (IFI44L, MX1, ISG15, IFIT1, CXCL10, TNFSF13B, CD19, CD38, GZMB, STAT1); I_reg_tolerance (FOXP3, IL2RA, CTLA4, IL10, TGFBR2, IKZF2, TIGIT, LAG3, TNFRSF18, ENTPD1); IFN_core (IFI44L, MX1, ISG15, IFIT1, IFIT3, OAS1, RSAD2, IFI6); B_cell_core (CD19, MS4A1, CD79A, CD79B, BLK, CD38, TNFRSF17, MZB1); T_cell_core (CD3D, CD3E, CD4, CD8A, IL7R, CCR7); CD20_Bcell_target (MS4A1, CD19, CD79A, CD79B, BLK, CD22); Plasma_cell_longlived (SDC1, MZB1, PRDM1, XBP1, JCHAIN, TNFRSF17, IGKC); Immunofibroblast_ELS_niche (PDPN, FAP, CXCL13, CCL19, CCL21, TNFSF13B, ICAM1, VCAM1, IL7, LTBR); Fibrosis_ECM_pure (COL1A1, COL1A2, COL3A1, FN1, ACTA2, TIMP1, LOX, POSTN, TGFB1); and Apoptosis_Damage_pure (CASP3, BAX, MMP9, VIM). Group comparisons used two-sided exact Mann-Whitney U tests; within-patient shifts used two-sided Wilcoxon signed-rank and paired t-tests; baseline AUROC significance used 10,000-iteration label permutations. Given the small biopsy cohort sizes (<i>N</i> = 11 pairs and <i>N</i> = 9 complete RCT patients), two-sided exact <b>nominal</b> <i>p</i>-values are reported without multiplicity adjustment; primary confirmatory endpoints (tissue CD20+ B-cell depletion and apoptosis suppression) are explicitly distinguished from exploratory module evaluations.",
    )
    add_body_p(
        doc,
        "<b>4.3 Model v4.2 Formulation, LOOCV, and Sensitivity Analysis:</b> Rituximab concentration <i>C</i>(<i>t</i>) was modeled as a linear superposition of unit-bolus exponential decays (clinical population PK half-life <i>t</i><sub>1/2</sub> = 21 days [11], normalized <i>EC</i><sub>50</sub> = 0.30) across TRACTISS dosing days <i>D</i> = {0, 14, 168, 182} (placebo: <i>u</i><sub>rtx</sub> = 0). Fixed slow tissue-turnover constants were set a priori to <i>τ</i><sub>E</sub> = 140 days, <i>γ</i><sub>B,rec</sub> = 0.0025 d<sup>−1</sup>, and <i>γ</i><sub>N,rec</sub> = 0.0005 d<sup>−1</sup>, and verified via a 15-point sensitivity grid (<i>τ</i><sub>E</sub> ∈ [100, 180] d × <i>γ</i><sub>B,rec</sub> ∈ [0.001, 0.005] d<sup>−1</sup>). Denoting the positive part (<i>x</i>)<sub>+</sub> ≡ max(<i>x</i>, 0), the v4.2 system is (with the apoptosis equation serving as a parsimonious linear approximation over the 48-week TRACTISS observation window, where empirical placebo trajectories plateau between Weeks 16 and 48):",
    )
    add_centered_image(doc, os.path.join(EQ_DIR, "eq2_ode_v42.png"), max_width_in=6.4, max_height_in=2.1)
    add_body_p(
        doc,
        "Six free rate parameters <i>θ</i> = (<i>k</i><sub>B</sub>, <i>k</i><sub>els</sub>, <i>k</i><sub>F,drift</sub>, <i>k</i><sub>F,rev</sub>, <i>k</i><sub>apop,drift</sub>, <i>k</i><sub>apop,rev</sub>) were estimated by bounded nonlinear least squares (scipy.optimize.least_squares). Structural identifiability was evaluated via singular value decomposition of the parameter-normalized Jacobian <i>J</i><sub>norm</sub> = <i>J</i> diag(<i>θ</i>*), yielding Jacobian condition number <i>κ</i>(<i>J</i><sub>norm</sub>) = <i>σ</i><sub>1</sub>/<i>σ</i><sub>6</sub> = 5.57 and equivalent Gauss-Newton FIM (<i>J</i><sub>norm</sub><sup>T</sup><i>J</i><sub>norm</sub>) condition number <i>κ</i>(FIM) = <i>κ</i>(<i>J</i><sub>norm</sub>)<sup>2</sup> = 31.0. In strict LOOCV, each patient was held out completely and all 6 parameters plus training-set baseline fibrosis bounds (<i>F</i><sub>lo</sub>, <i>F</i><sub>hi</sub>: 10th percentile and 90th percentile + 0.5 of training patients) were refitted solely on the remaining 8 patients to predict Weeks 16 and 48 deltas. Because longitudinal observations within patients and across modules are non-independent, we report both observation-level nominal Pearson <i>p</i>-values and an exact patient-level block permutation test permuting whole 9-patient prediction blocks across all 9! = 362,880 permutations.",
    )
    add_body_p(
        doc,
        "<b>4.4 Theoretical Bifurcation Analysis and Counterfactual Multi-Target Extensions (Figure 5):</b> For the theoretical scar bifurcation in Figure 5A, the slow-fast fibroblast activation equation in Section 2.4 was analyzed at <i>I</i> = 0 with reference dimensionless constants <i>γ</i><sub>F</sub> = 0.08 d<sup>−1</sup>, <i>K</i><sub>F</sub> = 0.45, <i>a</i><sub>F,auto</sub> = 0.055 d<sup>−1</sup>, and <i>s</i><sub>mech</sub> = 1.00, yielding <i>S</i><sub>crit</sub> = (2<i>γ</i><sub>F</sub><i>K</i><sub>F</sub>/<i>a</i><sub>F,auto</sub> − 1)/<i>s</i><sub>mech</sub> = 0.3091 (30.9%). For the counterfactual multi-target pulse predictions in Figure 5B (plotted as Week 48 percentage change relative to the mean RTX baseline on the log2(TPM + 1) module-score scale), the TRACTISS-calibrated v4.2 model was augmented with hypothetical pharmacodynamic inputs <i>u</i><sub>ifn</sub>(<i>t</i>), <i>u</i><sub>pc</sub>(<i>t</i>), and <i>u</i><sub>fib</sub>(<i>t</i>) (each unit-bolus superposition with <i>t</i><sub>1/2</sub> = 14 days, <i>EC</i><sub>50</sub> = 0.30; Sync Pulse: RTX/PC on Days 0, 14, 56, 98 and IFN blockade on Days 0, 14, 28, 42, 56, 70, 84, 98; Quad Pulse: adding anti-fibrotic blockade on the same biweekly 98-day window) using illustrative clearance constants <i>k</i><sub>pc</sub> = 0.025 d<sup>−1</sup>, <i>k</i><sub>ifn</sub> = 0.030 d<sup>−1</sup>, <i>η</i><sub>A</sub> = 0.70, <i>η</i><sub>F</sub> = 0.85, and <i>k</i><sub>F,clr</sub> = 0.015 d<sup>−1</sup>. Conservatively, this minimal extension does not directly couple <i>dF</i>/<i>dt</i> to <i>I</i> or <i>P</i><sub>l</sub>, so Sync Pulse produces ECM change driven solely by B-cell-mediated regression until explicit anti-fibrotic co-pulsing (Quad Pulse) activates <i>k</i><sub>F,clr</sub>:",
    )
    add_centered_image(doc, os.path.join(EQ_DIR, "eq3_extended_counterfactual.png"), max_width_in=6.4, max_height_in=1.2)

    doc.add_page_break()
    add_heading(doc, "5. Summary Tables", level=1)
    p_t1 = doc.add_paragraph()
    p_t1.paragraph_format.space_after = Pt(4)
    p_t1.paragraph_format.keep_with_next = True
    add_rich_runs(
        p_t1,
        "<b>Table 1. Cross-Cohort Empirical Replication Across Independent Longitudinal Salivary Gland Studies.</b> Two-sided exact nominal <i>p</i>-values are reported without multiplicity adjustment.",
        font_name="Arial",
        font_size=8.8,
        color=DARK,
    )
    add_styled_table(
        doc,
        ["A Priori Module", "Cohort 1: E-MEXP-1883\n1-Course (dZ, N=11)", "Cohort 2: TRACTISS W16\nRTX vs Pla (dlog2)", "Cohort 2: TRACTISS W48\nRTX vs Pla (dlog2)", "TRACTISS MWU p\n(W16 / W48)"],
        [
            ["CD20_Bcell_target", "-0.155", "-0.086 vs +0.339", "<b>-0.938 vs +0.518</b>", "0.413 / <b>0.0159*</b>"],
            ["Plasma_cell_longlived", "+0.109", "-0.261 vs -0.297", "-0.367 vs -0.220", "0.905 / 0.730"],
            ["IFN_core", "-0.077", "+0.267 vs +0.505", "+0.386 vs -0.087", "0.556 / 0.905"],
            ["Immunofibroblast_ELS_niche", "-0.208", "+0.159 vs +0.379", "-0.463 vs +0.201", "0.730 / 0.286 (W16-48: 0.905)"],
            ["Apoptosis_Damage_pure", "<b>-0.388 (paired p=0.024*)</b>", "<b>-0.021 vs +0.560</b>", "-0.367 vs +0.435", "<b>0.0318*</b> / 0.111"],
            ["Fibrosis_ECM_pure", "-0.227 (R -0.43 vs NR +0.32*)", "+0.007 vs +0.813", "-0.045 vs +0.173", "0.190 / 0.730"],
            ["P_parenchyma", "+0.109", "+0.018 vs -0.479", "+0.023 vs -0.092", "0.730 / 1.000"],
        ],
        [1.62, 1.43, 1.28, 1.28, 1.19],
    )

    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(8)
    p_sp.paragraph_format.space_after = Pt(4)
    p_sp.paragraph_format.keep_with_next = True
    add_rich_runs(
        p_sp,
        "<b>Table 2. Strict Leave-One-Patient-Out Cross-Validation (LOOCV) of Model v4.2 on All 27 TRACTISS Samples (Jacobian Condition Number = 5.57; Gauss-Newton FIM Condition Number = 31.0).</b> Both the 4 dynamic modules alone (72 unseen observations) and all 6 modules combined (108 observations) are reported. Because repeated measures within patients are non-independent, observation-level nominal Pearson <i>p</i>-values are accompanied by the exact patient-level block permutation <i>p</i>-value across all 9! = 362,880 whole-patient permutations (<i>p</i><sub>perm</sub> = 0.0173 for both <i>r</i> and RMSE). RMSE reductions match Figure 4C to 0.1%.",
        font_name="Arial",
        font_size=8.8,
        color=DARK,
    )
    add_styled_table(
        doc,
        ["Module / Subset", "LOOCV Pearson r", "Obs. Nom. p\n(Pt-Perm p)", "Model v4.2 RMSE", "Null (0-change) RMSE", "Beats Null"],
        [
            ["<b>Dynamic 4 Modules (72 obs.)</b>", "<b>+0.4626</b>", "<b>4.29e-5 (0.0173*)</b>", "<b>0.6442</b>", "0.7164", "<b>Yes (-10.1%, R2=+0.184)</b>"],
            ["<b>All 6 Modules (108 obs.)</b>", "<b>+0.3911</b>", "<b>2.85e-5 (0.0173*)</b>", "<b>0.6313</b>", "0.6812", "<b>Yes (-7.3%, R2=+0.138)</b>"],
            ["CD20_Bcell_target", "<b>+0.639</b>", "<b>0.0043</b>", "<b>0.663</b>", "0.809", "<b>Yes (-18.0%)</b>"],
            ["Apoptosis_Damage_pure", "+0.442", "0.0662", "<b>0.508</b>", "0.570", "<b>Yes (-10.9%)</b>"],
            ["Immunofibroblast_ELS_niche", "+0.397", "0.1031", "<b>0.621</b>", "0.646", "<b>Yes (-3.8%)</b>"],
            ["Fibrosis_ECM_pure", "+0.281", "0.2589", "<b>0.759</b>", "0.811", "<b>Yes (-6.3%)</b>"],
            ["Plasma_cell_longlived", "0.000 (invariant)", "N/A", "0.419", "0.419", "Structural parity"],
            ["IFN_core", "0.000 (invariant)", "N/A", "0.746", "0.746", "Structural parity"],
        ],
        [1.68, 0.96, 1.05, 0.92, 1.01, 1.18],
    )

    doc.add_page_break()
    add_heading(doc, "6. Declarations, Data and Code Availability", level=1)
    for d_txt in [
        "<b>Ethics Statement:</b> This study is a secondary computational analysis exclusively utilizing publicly deposited, de-identified human transcriptomic datasets (E-MEXP-1883 and E-MTAB-15225 / ERP173460) originally collected under institutional ethics approval and informed consent [4, 5, 7]. No new human participants were enrolled and no patient-identifying details are disclosed.",
        "<b>Data and Code Availability:</b> Primary datasets are publicly accessible at BioStudies/ArrayExpress (E-MEXP-1883, E-MTAB-15225) and ENA (ERP173460). All quantification, statistical falsification, ODE modeling, LOOCV, sensitivity analysis, patient-level permutation testing, and figure-generation scripts together with de-identified gene-module tables are publicly available at https://github.com/sukuyoshi/Longitudinal-Immunofibrosis-Dynamics-in-Primary-Sjogren-s-Disease.",
        "<b>Competing Interests and Funding:</b> The author declares no competing financial or non-financial interests and received no external grant funding for this work.",
        "<b>Use of Artificial Intelligence Tools:</b> During the preparation of this work, the author used Google Gemini to assist with computational pipeline implementation, mathematical model formulation, literature organization, and English manuscript drafting and editing. All primary data retrieval, de novo RNA-seq quantification, statistical tests, cross-validation runs, sensitivity analyses, and numerical verifications were executed reproducibly and reviewed by the author, who takes full responsibility for the scientific integrity and content of this manuscript.",
    ]:
        add_body_p(doc, d_txt, space_after=5)

    add_heading(doc, "7. References", level=1)
    refs = [
        "1. Nayar S, Campos J, Smith CG, et al. Immunofibroblasts are pivotal drivers of tertiary lymphoid structure formation and local pathology. <i>Proc Natl Acad Sci U S A</i>. 2019;116(27):13490-13497. doi:10.1073/pnas.1905301116.",
        "2. Szyszko EA, Brokstad KA, Oijordsbakken G, et al. Salivary glands of primary Sjögren's syndrome patients express factors vital for plasma cell survival. <i>Arthritis Res Ther</i>. 2011;13(1):R2. doi:10.1186/ar3220.",
        "3. Devauchelle-Pensec V, Mariette X, Jousse-Joulin S, et al. Treatment of primary Sjögren syndrome with rituximab: a randomized trial (TEARS). <i>Ann Intern Med</i>. 2014;160(4):233-242.",
        "4. Bowman SJ, Everett CC, O'Dwyer JL, et al. Randomized controlled trial of rituximab and cost-effectiveness analysis in treating fatigue and oral dryness in primary Sjögren's syndrome (TRACTISS). <i>Arthritis Rheumatol</i>. 2017;69(7):1440-1450.",
        "5. Pontarini E, Sciacca E, Chowdhury F, et al. Serum and tissue biomarkers associated with Composite of Relevant Endpoints for Sjögren Syndrome (CRESS) and Sjögren Tool for Assessing Response (STAR) to B cell-targeted therapy in TRACTISS. <i>Arthritis Rheumatol</i>. 2024; doi:10.1002/art.42772.",
        "6. Pontarini E, Lucchesi D, Sciacca E, et al. Transcriptomic profiling of Sjögren's disease salivary glands identifies signatures associated with both follicular and extrafollicular responses linked to rheumatoid factor and anti-La/SSB seropositivity. <i>Ann Rheum Dis</i>. 2025; doi:10.1016/j.ard.2025.07.021.",
        "7. Devauchelle-Pensec V, Cagnard N, Pers JO, Youinou P, Saraux A, Chiocchia G. Gene expression profile in the salivary glands of primary Sjögren's syndrome patients before and after treatment with rituximab. <i>Arthritis Rheum</i>. 2010;62(8):2262-2271. doi:10.1002/art.27509.",
        "8. Bombardieri M, Barone F, Lucchesi D, et al. Inducible tertiary lymphoid structures, autoimmunity, and exocrine dysfunction in a novel model of salivary gland inflammation in C57BL/6 mice. <i>J Immunol</i>. 2012;189(7):3767-3776. doi:10.4049/jimmunol.1201216.",
        "9. Cha S, Nagashima H, Brown VB, Peck AB, Humphreys-Beher MG. Two NOD Idd-associated intervals contribute synergistically to the development of autoimmune exocrinopathy (Sjögren's syndrome) on a healthy murine background. <i>Arthritis Rheum</i>. 2002;46(5):1390-1398. doi:10.1002/art.10258.",
        "10. Patro R, Duggal G, Love MI, Irizarry RA, Kingsford C. Salmon provides fast and bias-aware quantification of transcript expression. <i>Nat Methods</i>. 2017;14(4):417-419.",
        "11. Ng CM, Bruno R, Combs D, Davies B. Population pharmacokinetics of rituximab (anti-CD20 monoclonal antibody) in rheumatoid arthritis patients during a phase II clinical trial. <i>J Clin Pharmacol</i>. 2005;45(7):792-801. doi:10.1177/0091270005277075.",
    ]
    for rf in refs:
        add_body_p(doc, rf, space_after=3.5, font_size=9.2, left_indent=0.25, first_line_indent=-0.25)

    doc.add_page_break()
    add_heading(doc, "Figures and Legends", level=1)
    figs = [
        ("Figure1_EMEXP1883_Falsification.png", 6.6, 3.3,
         "<b>Figure 1. A Priori Specified Longitudinal Falsification in the Corticosteroid-Free Cohort (E-MEXP-1883).</b> (A) Baseline V0 AUROC for predicting SF-36 clinical improvement (<i>N</i> = 13: 7 SF-36 responders vs 6 non-responders). Type I IFN_core achieves AUROC = 0.952 (exact MWU <i>p</i> = 0.0047, 10,000-permutation <i>p</i> = 0.0026), whereas legacy fibrosis/damage modules (D_damage_fibrosis, Fibrosis_ECM_pure) and B_cell_core fail to predict non-response. (B) Paired V0-to-V5 longitudinal shifts (<i>N</i> = 11 pairs) stratified by any clinical response (EVA or SF-36: 8 responders vs 3 non-responders); note that Apoptosis_Damage_pure significance reflects the cohort-wide paired test across all 11 patients (Wilcoxon <i>p</i> = 0.0244), whereas Fibrosis_ECM_pure significance reflects the between-group comparison of any-responders (-0.431 SD) versus non-responders (+0.319 SD, exact MWU <i>p</i> = 0.0485). (C) Individual V0-to-V5 trajectories in IFN_core versus Fibrosis_ECM_pure space highlighting reversible high-IFN/high-ECM regression versus low-IFN fibrotic progression."),
        ("Figure2_TRACTISS_RCT_Longitudinal.png", 6.6, 4.3,
         "<b>Figure 2. TRACTISS Double-Blind RCT Longitudinal Salivary Gland Trajectories (27/27 Complete Samples).</b> Individual patient trajectories (thin lines) and arm means +/- SEM (thick lines; Rituximab <i>N</i> = 5, Placebo <i>N</i> = 4) plotted as log2(TPM+1) change from Week 0 across Weeks 0, 16, and 48 (blue shading indicates RTX courses at Weeks 0-2 and 24-26). (A) CD20_Bcell_target exhibits a two-course depletion threshold (W16 <i>p</i> = 0.413; W48 exact MWU <i>p</i> = 0.0159, AUROC = 1.00). (B, C) Long-lived plasma cells (W48 <i>p</i> = 0.730) and type I IFN signatures (W48 <i>p</i> = 0.905) remain refractory to two courses of rituximab. (D) ELS immunofibroblasts show a descriptive delayed downward trend between Weeks 16 and 48 (RTX -0.622 vs placebo -0.178, exact MWU <i>p</i> = 0.905, non-significant at <i>N</i> = 9). (E) Tissue apoptosis/damage is significantly suppressed relative to placebo progression already at Week 16 (<i>p</i> = 0.0318). (F) ECM fibrosis progression in placebo (+0.173 at W48) versus endotype-dependent attenuation in rituximab (-0.045 at W48)."),
        ("Figure3_CrossCohort_Consistency.png", 6.2, 3.6,
         "<b>Figure 3. Cross-Cohort Directional Replication Across Independent Platforms.</b> Heatmap comparing a priori module shifts in Cohort 1 (E-MEXP-1883 Affymetrix microarray, 1-course RTX delta Z, <i>N</i> = 11) against Cohort 2 (TRACTISS bulk RNA-seq, RTX minus Placebo delta log2 TPM at Week 16 [1-course] and Week 48 [2-course]). Asterisks denote two-sided exact nominal <i>p</i> < 0.05. Both cohorts independently confirm single-course tissue B-cell persistence, two-course tissue B-cell collapse, early apoptosis suppression, and refractory plasma-cell and IFN compartments."),
        ("Figure4_Model_v42_LOOCV_Identifiability.png", 6.6, 3.3,
         "<b>Figure 4. Identifiable First-Principles Model v4.2: Strict LOOCV on Full 27-Sample TRACTISS RCT.</b> (A) Normalized singular value spectrum of the parameter-normalized Jacobian (6 free parameters; full-rank Jacobian condition number = 5.57; Gauss-Newton FIM condition number = 31.0), reporting strict LOOCV for the 4 dynamic modules (72 obs: <i>r</i> = 0.463, <i>R</i><sup>2</sup> = +0.184; exact patient-block permutation <i>p</i> = 0.0173 across all 9! = 362,880 permutations). (B) Out-of-sample LOOCV predicted versus observed delta log2 TPM across the 72 dynamic module observations (Pearson <i>r</i> = 0.4626, observation-level nominal <i>p</i> = 4.29e-5, exact patient-block permutation <i>p</i> = 0.0173). (C) Module-wise LOOCV RMSE compared against the zero-change null benchmark, demonstrating error reduction across all four dynamic tissue modules (-18.0%, -10.9%, -3.8%, and -6.3%, matching Table 2)."),
        ("Figure5_Preclinical_Hypothesis_Multitarget_Pulse.png", 6.6, 3.3,
         "<b>Figure 5. Preclinical Mechanistic Predictions and Falsifiable Experimental Blueprint (Model Hypothesis).</b> (A) Analytic saddle-node bifurcation of the extended slow-fast scar-amplified fibroblast equation (Methods Section 4.4, at IFN = 0; <i>γ</i><sub>F</sub> = 0.08 d<sup>−1</sup>, <i>K</i><sub>F</sub> = 0.45, <i>a</i><sub>F,auto</sub> = 0.055 d<sup>−1</sup>, <i>s</i><sub>mech</sub> = 1.00), showing <i>S</i><sub>crit</sub> = 30.9%. (B) Counterfactual Week 48 predictions from the augmented TRACTISS-calibrated v4.2 model (Methods Section 4.4; plotted as percentage change relative to mean RTX baseline on the log2(TPM + 1) scale). Because the conservative extension does not directly couple <i>dF</i>/<i>dt</i> to <i>I</i> or <i>P</i><sub>l</sub>, Sync Pulse (RTX+IFN+PC) isolates B-cell-mediated ECM regression whereas Quad Pulse adds explicit anti-fibrotic clearance. (C) Proposed 4-arm preclinical mouse study design (<i>n</i> = 10-12 per arm) to causally test off-drug remission; Arm 3 evaluates synchronized anti-CD20 plus anti-IFNAR/JAK blockade with optional plasma-cell niche co-targeting matching Panel B Sync Pulse."),
    ]
    for idx, (fname, mw, mh, cap) in enumerate(figs):
        add_centered_image(doc, os.path.join(FIG_DIR, fname), max_width_in=mw, max_height_in=mh, space_before=6, space_after=3)
        p_cap = doc.add_paragraph()
        p_cap.paragraph_format.space_after = Pt(10)
        p_cap.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        add_rich_runs(p_cap, cap, font_name="Arial", font_size=8.8, color=DARK)
        if idx in (0, 1, 3):
            doc.add_page_break()

    doc.save(OUT_DOCX)
    print("Built DOCX:", OUT_DOCX, f"({os.path.getsize(OUT_DOCX)} bytes)")


if __name__ == "__main__":
    main()
