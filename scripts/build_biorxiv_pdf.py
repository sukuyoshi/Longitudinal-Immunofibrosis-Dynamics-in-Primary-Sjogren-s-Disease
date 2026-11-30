import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG_DIR = os.path.join(BASE_DIR, "figures")
DOCS_DIR = os.path.join(BASE_DIR, "docs")
EQ_DIR = os.path.join(BASE_DIR, "figures", "equations")
os.makedirs(EQ_DIR, exist_ok=True)
OUT_PDF = os.path.join(DOCS_DIR, "Preprint_bioRxiv_Submission_Yoshikai.pdf")


def render_equation(tex_lines, out_path, fontsize=11.5):
    fig = plt.figure(figsize=(6.8, 0.36 * len(tex_lines) + 0.14), dpi=300)
    fig.patch.set_facecolor("white")
    n = len(tex_lines)
    for i, line in enumerate(tex_lines):
        y = 1.0 - (i + 0.5) / n
        fig.text(0.5, y, line, ha="center", va="center", fontsize=fontsize, usetex=False, math_fontfamily="cm")
    fig.savefig(out_path, dpi=300, bbox_inches="tight", pad_inches=0.05, facecolor="white")
    plt.close(fig)
    with PILImage.open(out_path) as im:
        w_px, h_px = im.size
    return w_px / 300.0, h_px / 300.0


def scaled_image(path, max_w_inch, max_h_inch=7.2):
    with PILImage.open(path) as im:
        w_px, h_px = im.size
    aspect = h_px / float(w_px)
    w = max_w_inch
    h = w * aspect
    if h > max_h_inch:
        h = max_h_inch
        w = h / aspect
    return Image(path, width=w * inch, height=h * inch)


def header_footer(canvas, doc):
    canvas.saveState()
    w, h = letter
    if doc.page > 1:
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#555555"))
        canvas.drawString(0.85 * inch, h - 0.55 * inch, "Yoshikai | Longitudinal Immunofibrosis Dynamics in Primary Sjögren's Disease")
        canvas.drawRightString(w - 0.85 * inch, h - 0.55 * inch, "bioRxiv Preprint")
        canvas.setStrokeColor(colors.HexColor("#CCCCCC"))
        canvas.setLineWidth(0.5)
        canvas.line(0.85 * inch, h - 0.62 * inch, w - 0.85 * inch, h - 0.62 * inch)
    canvas.setFont("Helvetica", 8.5)
    canvas.setFillColor(colors.HexColor("#555555"))
    canvas.drawCentredString(w / 2.0, 0.50 * inch, f"Page {doc.page}")
    canvas.restoreState()


def build_styles():
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("TitleCustom", parent=base["Title"], fontName="Helvetica-Bold", fontSize=15.5, leading=20, alignment=TA_LEFT, textColor=colors.HexColor("#111111"), spaceAfter=10),
        "author": ParagraphStyle("Author", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=11, leading=15, textColor=colors.HexColor("#222222"), spaceAfter=2),
        "affil": ParagraphStyle("Affil", parent=base["Normal"], fontName="Helvetica", fontSize=9.2, leading=13, textColor=colors.HexColor("#444444"), spaceAfter=4),
        "meta": ParagraphStyle("Meta", parent=base["Normal"], fontName="Helvetica", fontSize=8.5, leading=12, textColor=colors.HexColor("#555555"), spaceAfter=8),
        "h1": ParagraphStyle("H1", parent=base["Heading1"], fontName="Helvetica-Bold", fontSize=12, leading=15, textColor=colors.HexColor("#0B3C5D"), spaceBefore=12, spaceAfter=5, keepWithNext=True),
        "h2": ParagraphStyle("H2", parent=base["Heading2"], fontName="Helvetica-Bold", fontSize=10.3, leading=13.5, textColor=colors.HexColor("#1D4E89"), spaceBefore=9, spaceAfter=4, keepWithNext=True),
        "body": ParagraphStyle("Body", parent=base["Normal"], fontName="Times-Roman", fontSize=10.2, leading=14.2, alignment=TA_JUSTIFY, textColor=colors.HexColor("#1A1A1A"), spaceAfter=6),
        "bullet": ParagraphStyle("Bullet", parent=base["Normal"], fontName="Times-Roman", fontSize=10.0, leading=13.8, leftIndent=14, firstLineIndent=-8, alignment=TA_JUSTIFY, textColor=colors.HexColor("#1A1A1A"), spaceAfter=4),
        "abstract": ParagraphStyle("Abstract", parent=base["Normal"], fontName="Times-Roman", fontSize=9.6, leading=13.4, alignment=TA_JUSTIFY, textColor=colors.HexColor("#1A1A1A"), spaceAfter=5),
        "caption": ParagraphStyle("Caption", parent=base["Normal"], fontName="Helvetica", fontSize=8.6, leading=12.0, alignment=TA_JUSTIFY, textColor=colors.HexColor("#222222"), spaceBefore=4, spaceAfter=10),
        "table_hdr": ParagraphStyle("TblHdr", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=8.0, leading=10.2, alignment=TA_LEFT, textColor=colors.white),
        "table_cell": ParagraphStyle("TblCell", parent=base["Normal"], fontName="Helvetica", fontSize=7.8, leading=10.0, alignment=TA_LEFT, textColor=colors.HexColor("#1A1A1A")),
        "ref": ParagraphStyle("Ref", parent=base["Normal"], fontName="Times-Roman", fontSize=9.0, leading=12.5, leftIndent=16, firstLineIndent=-16, alignment=TA_JUSTIFY, spaceAfter=3.5),
    }


def make_table(headers, rows, col_widths, st):
    data = [[Paragraph(h, st["table_hdr"]) for h in headers]]
    for r in rows:
        data.append([Paragraph(c, st["table_cell"]) for c in r])
    tbl = Table(data, colWidths=[w * inch for w in col_widths], repeatRows=1)
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0B3C5D")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F7FA")]),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CCCCCC")),
        ("LINEBELOW", (0, -1), (-1, -1), 1.0, colors.HexColor("#0B3C5D")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return tbl


def main():
    st = build_styles()
    eq1_path = os.path.join(EQ_DIR, "eq1_scrit.png")
    eq2_path = os.path.join(EQ_DIR, "eq2_ode_v42.png")
    eq1_w, eq1_h = render_equation([r"$S_{\mathrm{crit}} = \frac{2\,\gamma_F\,K_F / a_{F,\mathrm{auto}} - 1}{s_{\mathrm{mech}}}$"], eq1_path, fontsize=12)
    eq2_w, eq2_h = render_equation([
        r"$\dot{E} = \frac{u_{\mathrm{rtx}}(t) - E}{\tau_E},\quad \dot{B} = -k_B E^2 B + \gamma_B^{\mathrm{rec}}(B_0 - B),\quad \dot{N}_{\mathrm{els}} = -k_{\mathrm{els}}\Delta B_+ N_{\mathrm{els}} + \gamma_N^{\mathrm{rec}}(N_0 - N_{\mathrm{els}})$",
        r"$\dot{P}_l = 0,\quad \dot{I} = 0\ \ (\mathrm{anti\text{-}CD20\ monotherapy}),\quad \Delta B_+ = \max(B_0 - B,\, 0)$",
        r"$\dot{F} = k_{F,\mathrm{drift}}(F_{\mathrm{hi}} - F)_+ - k_{F,\mathrm{rev}}\Delta B_+(F - F_{\mathrm{lo}})_+,\quad \dot{A} = k_{\mathrm{apop,drift}} - k_{\mathrm{apop,rev}}\Delta B_+$",
    ], eq2_path, fontsize=10.2)

    doc = SimpleDocTemplate(
        OUT_PDF,
        pagesize=letter,
        leftMargin=0.85 * inch,
        rightMargin=0.85 * inch,
        topMargin=0.85 * inch,
        bottomMargin=0.80 * inch,
        title="Two-Course Tissue B-Cell Depletion Threshold, Persistent IFN and Plasma-Cell Niches, and Identifiable Immunofibrosis Dynamics in Primary Sjögren's Disease",
        author="Reiji Yoshikai",
    )

    story = []
    story.append(Paragraph(
        "Two-Course Tissue B-Cell Depletion Threshold, Persistent IFN and Plasma-Cell Niches, and Identifiable Immunofibrosis Dynamics in Primary Sjögren's Disease",
        st["title"],
    ))
    story.append(Paragraph("Reiji Yoshikai", st["author"]))
    story.append(Paragraph(
        "Independent Researcher &nbsp;|&nbsp; Correspondence: sukuyoshi.256@gmail.com &nbsp;|&nbsp; ORCID: https://orcid.org/0009-0005-9097-5454",
        st["affil"],
    ))
    story.append(Paragraph(
        "<b>Subject Area:</b> Immunology / Systems Biology &nbsp;|&nbsp; <b>Keywords:</b> primary Sjögren's disease, rituximab, TRACTISS, longitudinal salivary gland transcriptomics, type I interferon, ectopic lymphoid structures, identifiable ODE modeling",
        st["meta"],
    ))
    story.append(HRFlowable(width="100%", thickness=1.0, color=colors.HexColor("#0B3C5D"), spaceAfter=8))

    story.append(Paragraph("Abstract", st["h1"]))
    story.append(Paragraph(
        "<b>Background:</b> Anti-CD20 B-cell depletion therapy (rituximab) in primary Sjögren's disease (pSS) produces heterogeneous target-organ and clinical outcomes. Mechanistic dynamical models calibrated directly on longitudinal human salivary gland trajectories—rather than cross-sectional interpolations—remain scarce.",
        st["abstract"],
    ))
    story.append(Paragraph(
        "<b>Methods:</b> We performed a pre-registered, falsification-oriented secondary analysis of two independent longitudinal human salivary gland cohorts treated with rituximab: (1) a French corticosteroid-free open-label cohort (E-MEXP-1883; 13 baseline V0 samples with EVA/SF-36 clinical outcomes and 11 paired V0-to-V5 biopsies) and (2) the UK double-blind, placebo-controlled TRACTISS randomized clinical trial (E-MTAB-15225 / ENA ERP173460), from which we quantified all 27 complete 3-timepoint RNA-seq samples (Weeks 0, 16, and 48; 5 rituximab and 4 placebo patients; 31.2–77.9 million read pairs per sample) de novo against Ensembl GRCh38 using Salmon 2.12.0. Guided by empirical falsification of legacy static-fibrosis assumptions, we formulated a parsimonious 6-parameter cumulative-depletion and mass-action immunofibrosis ordinary differential equation (ODE) model (v4.2) and evaluated generalization via strict leave-one-patient-out cross-validation (LOOCV) and Fisher Information Matrix (FIM) identifiability analysis.",
        st["abstract"],
    ))
    story.append(Paragraph(
        "<b>Results:</b> In E-MEXP-1883, the legacy hypothesis that high baseline fibrotic/damage expression predicts non-response was falsified (SF-36 AUROC = 0.476, exact Mann-Whitney U p = 0.945). Instead, baseline type I interferon (IFN_core) strongly separated SF-36 clinical responders from non-responders (AUROC = 0.952, exact p = 0.0047, 10,000-permutation p = 0.0026), tissue apoptosis/damage (CASP3, BAX, MMP9, VIM) declined significantly post-treatment (Wilcoxon p = 0.0244), and extracellular matrix (ECM) fibrosis diverged oppositely in responders (-0.431 SD) versus non-responders (+0.319 SD; exact p = 0.0485). In the independent TRACTISS RCT, single-course rituximab failed to separate tissue CD20_Bcell_target from placebo at Week 16 (RTX -0.086 vs placebo +0.339 log2 TPM; p = 0.413), whereas a second course achieved complete arm separation at Week 48 (RTX -0.938 vs placebo +0.518; exact p = 0.0159, AUROC = 1.00). Despite deep tissue B-cell depletion at Week 48, long-lived plasma cells (p = 0.730) and type I IFN signatures (p = 0.905) remained persistently unchanged relative to placebo. Consistent with E-MEXP-1883, tissue apoptosis/damage was significantly suppressed versus placebo progression already at Week 16 (RTX -0.021 vs placebo +0.560; exact p = 0.0318), and ectopic lymphoid structure (ELS) immunofibroblasts showed delayed reduction between Weeks 16 and 48 (RTX -0.622 vs placebo -0.178). Model v4.2 was structurally well-conditioned (FIM condition number = 5.57) and outperformed the zero-change null benchmark in strict LOOCV across all 108 longitudinal delta observations (r = 0.391, p = 2.85e-5, R<super>2</super> = +0.138, RMSE 0.631 vs null 0.681), beating the null across all four dynamic modules (CD20_Bcell r = 0.639, p = 0.0043; Apoptosis_Damage r = 0.442; Immunofibroblast_ELS r = 0.397; Fibrosis_ECM r = 0.281).",
        st["abstract"],
    ))
    story.append(Paragraph(
        "<b>Conclusions:</b> Human salivary gland immunopathology under anti-CD20 therapy behaves as a three-tier coupled dynamical system: (i) a cumulative two-course threshold governing tissue B-cell and delayed ELS immunofibroblast collapse, (ii) CD20-refractory long-lived plasma-cell and type I IFN axes that persist autonomously, and (iii) dynamic ECM remodeling governed by mass-action reversibility in active disease versus progression in low-IFN/low-baseline states. This identifiable framework provides a falsifiable preclinical rationale for testing time-synchronized multi-target pulse regimens aimed at durable off-drug remission in experimental animal models.",
        st["abstract"],
    ))
    story.append(HRFlowable(width="100%", thickness=0.6, color=colors.HexColor("#CCCCCC"), spaceBefore=4, spaceAfter=8))

    story.append(Paragraph("1. Introduction", st["h1"]))
    story.append(Paragraph(
        "Primary Sjögren's disease (pSS) is a systemic autoimmune epithelitis characterized by lymphocytic infiltration of exocrine glands, ectopic lymphoid structure (ELS) formation, type I interferon (IFN) activation, progressive fibrotic remodeling, and salivary dysfunction. Although B-cell hyperactivity is a central hallmark of pSS, large randomized controlled trials (RCTs) of the anti-CD20 monoclonal antibody rituximab—including TEARS and TRACTISS—yielded mixed or negative primary clinical endpoints despite profound peripheral B-cell depletion [1, 2]. Recent translational studies of TRACTISS salivary gland biopsies have underscored marked heterogeneity across follicular, extrafollicular, and stromal transcriptional signatures [3, 4].",
        st["body"],
    ))
    story.append(Paragraph(
        "A persistent obstacle to rational therapeutic regimen design in chronic autoimmunity is reliance on either cross-sectional omics associations or over-parameterized simulations lacking longitudinal target-organ validation and structural identifiability. Two mechanistic questions remain quantitatively unresolved in human pSS target tissue: (1) why single-course B-cell depletion fails to reset glandular pathology and which compartments persist across repeated courses, and (2) whether glandular ECM fibrosis acts as a static irreversible barrier prior to therapy or as a dynamic state variable capable of reversible attenuation in defined endotypes.",
        st["body"],
    ))
    story.append(Paragraph(
        "Here we perform a strictly pre-registered, falsification-first secondary analysis across two independent longitudinal human salivary gland cohorts: a corticosteroid-free French rituximab microarray cohort (E-MEXP-1883) [5] and the UK double-blind placebo-controlled TRACTISS RCT (E-MTAB-15225 / ERP173460), for which we quantified all 27 complete 3-timepoint RNA-seq samples directly from raw sequencing reads. We show how empirical falsification of legacy static-fibrosis assumptions directly motivated an identifiable 6-parameter dynamical model (v4.2) validated by strict leave-one-patient-out cross-validation (LOOCV), yielding falsifiable preclinical hypotheses for animal testing.",
        st["body"],
    ))

    story.append(Paragraph("2. Results", st["h1"]))
    story.append(Paragraph("2.1 Empirical Falsification in Corticosteroid-Free Cohort (E-MEXP-1883)", st["h2"]))
    story.append(Paragraph(
        "To eliminate post-hoc gene selection bias, we locked four pre-registered biological state modules (P_parenchyma, D_damage_fibrosis, I_cyt_effector, I_reg_tolerance) alongside orthogonal benchmark modules (IFN_core, B_cell_core, Fibrosis_ECM_pure, Apoptosis_Damage_pure, T_cell_core) and applied them unaltered to E-MEXP-1883 (13 baseline V0 biopsies; 11 complete V0-to-V5 paired biopsies following two infusions of rituximab 375 mg/m<super>2</super> spaced 15 days apart without corticosteroid pre-medication; zero-leak V0-referenced Z-scoring on log2 GC-RMA intensities). Three decisive results emerged (Figure 1, Table 1):",
        st["body"],
    ))
    story.append(Paragraph(
        "&bull; <b>Falsification of the Static Baseline Fibrosis Hypothesis:</b> Neither composite D_damage_fibrosis nor Fibrosis_ECM_pure predicted clinical failure prior to therapy across any endpoint (SF-36 AUROC = 0.476, exact Mann-Whitney U p = 0.945 for both; any-response non-responder prediction AUROC = 0.300 and 0.367, respectively).",
        st["bullet"],
    ))
    story.append(Paragraph(
        "&bull; <b>Dominant Baseline Predictive Role of Type I IFN (IFN_core):</b> Decomposing effector inflammation revealed that baseline IFN_core strongly separated SF-36 clinical responders (+0.685 SD) from non-responders (-0.799 SD) with AUROC = 0.952 (exact MWU p = 0.0047; 10,000-permutation p = 0.0026; identical AUROC = 0.952 on raw-scale sensitivity analysis), whereas B_cell_core alone showed no separation (AUROC = 0.405, p = 0.628).",
        st["bullet"],
    ))
    story.append(Paragraph(
        "&bull; <b>Significant Apoptosis Suppression and Bifurcating Fibrosis Trajectories:</b> Across all 11 paired biopsies, Apoptosis_Damage_pure (CASP3, BAX, MMP9, VIM) was the sole module exhibiting cohort-wide significant decline (mean delta Z = -0.388, Wilcoxon p = 0.0244, paired t-test p = 0.0214). Crucially, Fibrosis_ECM_pure behaved as a dynamic bifurcating variable: it decreased in clinical responders (mean -0.431 SD; dual EVA+SF-36 responders -0.932 SD) but increased in every non-responder (mean +0.319 SD; exact MWU p = 0.0485). The patient with the highest baseline ECM fibrosis (+1.697 SD) and highest IFN_core (+1.441 SD) exhibited profound reversible fibrosis collapse (-2.039 SD) with parenchymal recovery (+0.995 SD), whereas low-IFN non-responders exhibited progressive fibrotic elevation (Figure 1C). Exploratory niche decomposition confirmed that after a single course, glandular CD20_Bcell_target fell minimally (-0.155 SD, p = 0.966) and Plasma_cell_longlived remained completely intact (+0.109 SD, p = 0.520).",
        st["bullet"],
    ))

    story.append(Paragraph("2.2 Independent Replication in the Double-Blind TRACTISS RCT (E-MTAB-15225)", st["h2"]))
    story.append(Paragraph(
        "We next tested whether these mechanisms replicate in the UK double-blind placebo-controlled TRACTISS RCT on an independent RNA-seq platform. All 27 samples from patients with complete 3-timepoint minor salivary gland biopsies (Weeks 0, 16, and 48; 5 rituximab patients receiving courses at Weeks 0/2 and 24/26, and 4 placebo patients; 31.2–77.9 million paired reads per sample; Salmon selective-alignment mapping rate 53.75%–71.82%) were quantified de novo against Ensembl GRCh38. Applying the identical locked modules revealed four consistent signatures (Figure 2, Figure 3, Table 1):",
        st["body"],
    ))
    story.append(Paragraph(
        "&bull; <b>Cumulative Two-Course Threshold for Tissue CD20+ B-Cell Depletion:</b> At Week 16 (after Course 1), tissue CD20_Bcell_target did not separate rituximab from placebo (RTX -0.086 vs placebo +0.339 log2 TPM; exact MWU p = 0.413), replicating incomplete single-course tissue clearance in E-MEXP-1883. After Course 2 (Weeks 24/26), however, all 5 rituximab patients declined (mean -0.938) while all 4 placebo patients increased (mean +0.518), achieving complete separation at Week 48 (exact MWU p = 0.0159, AUROC = 1.00).",
        st["bullet"],
    ))
    story.append(Paragraph(
        "&bull; <b>Persistence of Long-Lived Plasma Cells and Autonomous Type I IFN:</b> Despite complete tissue CD20+ B-cell separation at Week 48, Plasma_cell_longlived showed no significant difference from placebo at Week 16 (p = 0.905) or Week 48 (RTX -0.367 vs placebo -0.220, p = 0.730). Likewise, IFN_core remained completely refractory to two courses of rituximab (Week 48 RTX +0.386 vs placebo -0.087, p = 0.905).",
        st["bullet"],
    ))
    story.append(Paragraph(
        "&bull; <b>Early Apoptosis Suppression and Delayed ELS Immunofibroblast Collapse:</b> Replicating E-MEXP-1883, Apoptosis_Damage_pure was significantly suppressed relative to placebo progression already at Week 16 (RTX -0.021 vs placebo +0.560; exact MWU p = 0.0318), with sustained divergence at Week 48 (RTX -0.367 vs placebo +0.435, p = 0.111). Immunofibroblast_ELS_niche remained stable during Course 1 (W0-16 RTX +0.159 vs placebo +0.379, p = 0.730) and declined selectively between Weeks 16 and 48 after Course 2 (RTX -0.622 vs placebo -0.178).",
        st["bullet"],
    ))
    story.append(Paragraph(
        "&bull; <b>Individual Fibrosis Bifurcation:</b> Placebo patients exhibited natural fibrotic progression (W0-16 +0.813; W0-48 +0.173). Among rituximab patients, high-baseline-fibrosis active-IFN patients (RTX-2 and RTX-4) displayed marked Week 48 fibrotic regression (-1.010 and -0.595 log2 TPM), whereas the lowest-baseline-IFN, parenchymally depleted patient (RTX-3) progressed sharply (+0.870 log2 TPM) alongside rising plasma-cell and immunofibroblast scores.",
        st["bullet"],
    ))

    story.append(Paragraph("2.3 Falsification-Driven Construction and Strict LOOCV of Model v4.2", st["h2"]))
    story.append(Paragraph(
        "Unconstrained fixed-constant ODE formulations (v4.0) and naive two-compartment washout formulations (v4.1) were decisively falsified against real TRACTISS trajectories (v4.0 arm-level R<super>2</super> = -8.04, FIM condition number 4.29e5; v4.1 LOOCV R<super>2</super> = -1.93) because they violated three empirical constraints: (i) chronic placebo baselines sit near a quasi-steady state with slow fibrotic drift rather than undergoing explosive growth, (ii) glandular B-cell collapse exhibits cumulative multi-course lag, and (iii) ECM regression obeys mass-action dependence on excess active fibrosis above basal levels.",
        st["body"],
    ))
    story.append(Paragraph(
        "Embedding strictly these three empirical principles produced a parsimonious 6-parameter ODE model (v4.2) evaluated via strict leave-one-patient-out cross-validation (LOOCV) across all 27 TRACTISS samples (9 patients, 108 longitudinal delta observations), with both parameters and mass-action fibrosis bounds re-estimated exclusively on the 8 training patients per fold (Figure 4, Table 2). Model v4.2 achieved full-rank structural identifiability (normalized FIM condition number = 5.57; fitted rates k_B = 0.01360, k_els = 0.00145, k_F,drift = 0.00173, k_F,rev = 0.00846, k_apop,drift = 0.00153, k_apop,rev = 0.00691), significant out-of-sample accuracy across all 108 unseen observations (LOOCV Pearson r = 0.3911, p = 2.85e-5, R<super>2</super> = +0.1377, RMSE 0.6313 vs zero-change null 0.6812), and beat the zero-change null benchmark across all four dynamic modules: CD20_Bcell (r = +0.639, p = 0.0043, RMSE 0.663 vs 0.809), Apoptosis_Damage (r = +0.442, RMSE 0.508 vs 0.570), Immunofibroblast_ELS (r = +0.397, RMSE 0.621 vs 0.646), and Fibrosis_ECM (r = +0.281, RMSE 0.759 vs 0.811).",
        st["body"],
    ))

    story.append(Paragraph("2.4 Falsifiable Preclinical Predictions: Multi-Target Synchronized Pulse Hypothesis", st["h2"]))
    story.append(Paragraph(
        "Because human RCT trajectories demonstrate that two courses of anti-CD20 collapse tissue B cells and initiate delayed ELS contraction while leaving long-lived plasma cells and type I IFN intact, single-agent B-cell depletion cannot reliably clear the autonomous inflammatory basin. Extending the slow-fast immunofibrosis architecture analytically yields a closed-form saddle-node bifurcation threshold for scar-amplified autonomous fibrosis at IFN = 0:",
        st["body"],
    ))
    story.append(Image(eq1_path, width=min(eq1_w, 4.4) * inch, height=min(eq1_h, 0.75) * inch))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        "Below S_crit, active ECM remodeling remains immune-coupled and reversible; above S_crit, mechanotransductive self-amplification sustains a stable fibrotic attractor independent of B-cell or IFN signaling (Figure 5A). Counterfactual simulations on the TRACTISS-calibrated v4.2 parameters (Figure 5B) formulate a strictly preclinical, falsifiable hypothesis to be evaluated in experimental mouse models (Figure 5C): finite-duration multi-target pulses synchronizing anti-CD20/anti-BAFF-R with type I IFN/JAK or plasma-cell niche blockade across the delayed ELS decay window—plus anti-fibrotic co-pulsing in high-scar endotypes—are required to induce durable off-drug remission.",
        st["body"],
    ))

    story.append(Paragraph("3. Discussion and Limitations", st["h1"]))
    story.append(Paragraph(
        "By confronting pre-registered systems-immunology modules with two independent longitudinal human salivary gland cohorts—including de novo quantification of all 27 complete 3-timepoint TRACTISS biopsies—this study reconciles a central paradox in pSS translational immunology. Although high baseline IFN_core strongly predicted clinical improvement in E-MEXP-1883 (AUROC = 0.952), IFN_core itself did not decline after two rituximab courses in TRACTISS (p = 0.905). Dynamically, baseline IFN acts as a state-regime indicator identifying patients in an active, immune-coupled, reversible remodeling phase where suppressing B-cell-driven apoptosis and ELS maintenance allows excess ECM fibrosis to regress. Conversely, the dual persistence of CD20-negative long-lived plasma cells and autonomous type I IFN explains why single-agent B-cell depletion achieves incomplete resolution and motivates time-synchronized multi-target regimens.",
        st["body"],
    ))
    story.append(Paragraph(
        "<b>Limitations:</b> (1) Repeat salivary gland biopsy cohorts are inherently small (N = 11 pairs in E-MEXP-1883; N = 9 complete 3-timepoint patients / 27 samples in TRACTISS), warranting cautious interpretation of secondary p-values and motivating our strict 6-parameter identifiable design and LOOCV validation. (2) Public TRACTISS metadata (E-MTAB-15225) provide randomized arm and timepoint labels but not patient-level CRESS/STAR clinical outcomes; linking these trajectories to clinical endpoints via formal consortium data access is a priority next step. (3) Bulk tissue RNA changes combine shifts in cellular composition and per-cell transcription, requiring future deconvolution with single-cell and spatial salivary gland atlases. (4) Multi-target pulse simulations remain theoretical preclinical hypotheses requiring causal testing in animal models (e.g., adenovirus-induced sialadenitis or C57BL/6.NOD-Aec1Aec2 mice) rather than clinical recommendations.",
        st["body"],
    ))

    story.append(Paragraph("4. Methods", st["h1"]))
    story.append(Paragraph(
        "<b>Cohorts and De-Identification:</b> (1) E-MEXP-1883 (ArrayExpress/BioStudies) comprises Affymetrix HG-U133 Plus 2.0 (GPL570) salivary gland biopsies from 15 pSS patients treated with two corticosteroid-free rituximab infusions (375 mg/m<super>2</super>, 15-day interval; 26 processed GC-RMA samples, 13 V0 baseline, 11 complete V0-V5 pairs) with binary EVA and SF-36 improvement outcomes [5]. Unambiguous 1-to-1 probes mapped via GPL570.annot.gz were median-aggregated per gene, log2-transformed (with raw-scale sensitivity confirmation), and Z-scored exclusively against baseline V0 distributions. (2) E-MTAB-15225 / ERP173460 comprises paired-end minor salivary gland RNA-seq reads from the UK double-blind TRACTISS RCT [2, 3]. All 27 samples from complete 3-timepoint patients (Weeks 0, 16, 48; 5 RTX, 4 Placebo) were retrieved via the NCBI SRA AWS Open Data mirror and quantified using Salmon 2.12.0 (selective-alignment, --gcBias, -l A) [6] against Ensembl GRCh38 release-113 cDNA (194,167 non-duplicate transcripts). Transcript TPMs were summed to gene level and transformed as log2(TPM + 1). All patient identifiers in tables and figures are anonymized.",
        st["body"],
    ))
    story.append(Paragraph(
        "<b>Pre-Registered Modules and Statistics:</b> Locked gene sets were: P_parenchyma (AQP5, AQP3, MUC5B, MUC7, LTF, LYZ, PIP, AMY1A, CLDN1, CDH1, EPCAM); D_damage_fibrosis (COL1A1, COL3A1, FN1, TGFB1, MMP9, CASP3, BAX, VIM, ACTA2, TIMP1); I_cyt_effector (IFI44L, MX1, ISG15, IFIT1, CXCL10, TNFSF13B, CD19, CD38, GZMB, STAT1); I_reg_tolerance (FOXP3, IL2RA, CTLA4, IL10, TGFBR2, IKZF2, TIGIT, LAG3, TNFRSF18, ENTPD1); IFN_core (IFI44L, MX1, ISG15, IFIT1, IFIT3, OAS1, RSAD2, IFI6); CD20_Bcell_target (MS4A1, CD19, CD79A, CD79B, BLK, CD22); Plasma_cell_longlived (SDC1, MZB1, PRDM1, XBP1, JCHAIN, TNFRSF17, IGKC); Immunofibroblast_ELS_niche (PDPN, FAP, CXCL13, CCL19, CCL21, TNFSF13B, ICAM1, VCAM1, IL7, LTBR); Fibrosis_ECM_pure (COL1A1, COL1A2, COL3A1, FN1, ACTA2, TIMP1, LOX, POSTN, TGFB1); and Apoptosis_Damage_pure (CASP3, BAX, MMP9, VIM). Group comparisons used two-sided exact Mann-Whitney U tests; paired shifts used two-sided Wilcoxon signed-rank and paired t-tests; AUROC significance used 10,000-iteration label permutations.",
        st["body"],
    ))
    story.append(Paragraph(
        "<b>Model v4.2 Formulation and LOOCV:</b> Rituximab pharmacodynamic exposure u_rtx(t) = C(t)/(EC50 + C(t)) used clinical half-life t_1/2 = 21 days (EC50 = 0.30) dosed on TRACTISS Days 0, 14, 168, and 182 (placebo: u_rtx = 0), with fixed lag tau_E = 140 days, gamma_B,rec = 0.0025 d<super>-1</super>, and gamma_N,rec = 0.0005 d<super>-1</super>:",
        st["body"],
    ))
    story.append(Image(eq2_path, width=min(eq2_w, 6.7) * inch, height=min(eq2_h, 1.35) * inch))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        "Six free rate parameters were fitted via bounded nonlinear least squares (scipy.optimize.least_squares). Structural identifiability was quantified from the singular value spectrum of the parameter-normalized Jacobian J_norm = J diag(theta_hat). In strict LOOCV, each patient was held out completely and all 6 parameters plus training-set baseline fibrosis bounds (10th and 90th percentiles) were refitted solely on the remaining 8 patients to predict Weeks 16 and 48 trajectories.",
        st["body"],
    ))

    story.append(PageBreak())
    story.append(KeepTogether([
        Paragraph("5. Summary Tables", st["h1"]),
        Paragraph("<b>Table 1. Cross-Cohort Empirical Replication Across Independent Longitudinal Salivary Gland Studies.</b>", st["caption"]),
        make_table(
            ["Pre-Registered Module", "Cohort 1: E-MEXP-1883\n1-Course (dZ, N=11)", "Cohort 2: TRACTISS W16\nRTX vs Pla (dlog2)", "Cohort 2: TRACTISS W48\nRTX vs Pla (dlog2)", "TRACTISS MWU p\n(W16 / W48)"],
            [
                ["CD20_Bcell_target", "-0.155", "-0.086 vs +0.339", "<b>-0.938 vs +0.518</b>", "0.413 / <b>0.0159*</b>"],
                ["Plasma_cell_longlived", "+0.109", "-0.261 vs -0.297", "-0.367 vs -0.220", "0.905 / 0.730"],
                ["IFN_core", "-0.077", "+0.267 vs +0.505", "+0.386 vs -0.087", "0.556 / 0.905"],
                ["Immunofibroblast_ELS_niche", "-0.208", "+0.159 vs +0.379", "-0.463 vs +0.201", "0.730 / 0.286"],
                ["Apoptosis_Damage_pure", "<b>-0.388 (p=0.024*)</b>", "<b>-0.021 vs +0.560</b>", "-0.367 vs +0.435", "<b>0.0318*</b> / 0.111"],
                ["Fibrosis_ECM_pure", "-0.227 (R -0.43 vs NR +0.32*)", "+0.007 vs +0.813", "-0.045 vs +0.173", "0.190 / 0.730"],
                ["P_parenchyma", "+0.109", "+0.018 vs -0.479", "+0.023 vs -0.092", "0.730 / 1.000"],
            ],
            [1.65, 1.40, 1.35, 1.35, 1.05],
            st,
        ),
        Spacer(1, 10),
    ]))

    story.append(KeepTogether([
        Paragraph("<b>Table 2. Strict Leave-One-Patient-Out Cross-Validation (LOOCV) of Model v4.2 on All 27 TRACTISS Samples (108 Observations; FIM Condition Number = 5.57).</b>", st["caption"]),
        make_table(
            ["Module", "LOOCV Pearson r", "LOOCV p-value", "Model v4.2 RMSE", "Null (0-change) RMSE", "Beats Null"],
            [
                ["<b>Overall (All 108 obs.)</b>", "<b>+0.3911</b>", "<b>2.85e-5</b>", "<b>0.6313</b>", "0.6812", "<b>Yes (R2 = +0.138)</b>"],
                ["CD20_Bcell_target", "<b>+0.639</b>", "<b>0.0043</b>", "<b>0.663</b>", "0.809", "<b>Yes (-18.0%)</b>"],
                ["Apoptosis_Damage_pure", "+0.442", "0.0662", "<b>0.508</b>", "0.570", "<b>Yes (-10.9%)</b>"],
                ["Immunofibroblast_ELS_niche", "+0.397", "0.1031", "<b>0.621</b>", "0.646", "<b>Yes (-3.9%)</b>"],
                ["Fibrosis_ECM_pure", "+0.281", "0.2589", "<b>0.759</b>", "0.811", "<b>Yes (-6.4%)</b>"],
                ["Plasma_cell_longlived", "0.000 (invariant)", "—", "0.419", "0.419", "Structural parity"],
                ["IFN_core", "0.000 (invariant)", "—", "0.746", "0.746", "Structural parity"],
            ],
            [1.75, 1.05, 0.90, 1.00, 1.10, 1.00],
            st,
        ),
        Spacer(1, 8),
    ]))

    story.append(Paragraph("6. Declarations, Data and Code Availability", st["h1"]))
    story.append(Paragraph(
        "<b>Ethics Statement:</b> This study is a secondary computational analysis exclusively utilizing publicly deposited, de-identified human transcriptomic datasets (E-MEXP-1883 and E-MTAB-15225 / ERP173460) originally collected under institutional ethics approval and informed consent [2, 3, 5]. No new human participants were enrolled and no patient-identifying details are disclosed.<br/>"
        "<b>Data and Code Availability:</b> Primary datasets are publicly accessible at BioStudies/ArrayExpress (E-MEXP-1883, E-MTAB-15225) and ENA (ERP173460). All quantification, statistical falsification, ODE modeling, LOOCV, and figure-generation scripts together with de-identified gene-module tables are publicly available at https://github.com/sukuyoshi/Longitudinal-Immunofibrosis-Dynamics-in-Primary-Sjogren-s-Disease.<br/>"
        "<b>Competing Interests and Funding:</b> The author declares no competing financial or non-financial interests and received no external grant funding for this work.<br/>"
        "<b>Use of Artificial Intelligence Tools:</b> During the preparation of this work, the author used Google Gemini to assist with computational pipeline implementation, mathematical model formulation, literature organization, and English manuscript drafting and editing. All primary data retrieval, de novo RNA-seq quantification, statistical tests, cross-validation runs, and numerical verifications were executed reproducibly and reviewed by the author, who takes full responsibility for the scientific integrity and content of this manuscript.",
        st["body"],
    ))

    ref_block = [Paragraph("7. References", st["h1"])]
    refs = [
        "1. Devauchelle-Pensec V, Mariette X, Jousse-Joulin S, et al. Treatment of primary Sjögren syndrome with rituximab: a randomized trial (TEARS). <i>Ann Intern Med</i>. 2014;160(4):233-242.",
        "2. Bowman SJ, Everett CC, O'Dwyer JL, et al. Randomized controlled trial of rituximab and cost-effectiveness analysis in treating fatigue and oral dryness in primary Sjögren's syndrome (TRACTISS). <i>Arthritis Rheumatol</i>. 2017;69(7):1440-1450.",
        "3. Pontarini E, Sciacca E, Chowdhury F, et al. Serum and tissue biomarkers associated with Composite of Relevant Endpoints for Sjögren Syndrome (CRESS) and Sjögren Tool for Assessing Response (STAR) to B cell-targeted therapy in TRACTISS. <i>Arthritis Rheumatol</i>. 2024; doi:10.1002/art.42772.",
        "4. Pontarini E, et al. Transcriptomic profiling of Sjögren's disease salivary glands identifies signatures associated with both follicular and extrafollicular responses. <i>Ann Rheum Dis</i>. 2025; doi:10.1016/j.ard.2025.07.021.",
        "5. Devauchelle-Pensec V, Cagnard N, Pers JO, Youinou P, Saraux A, Chiocchia G. Gene expression profile in the salivary glands of primary Sjögren's syndrome patients before and after treatment with rituximab. <i>Arthritis Rheum</i>. 2010;62(8):2262-2271. doi:10.1002/art.27509.",
        "6. Patro R, Duggal G, Love MI, Irizarry RA, Kingsford C. Salmon provides fast and bias-aware quantification of transcript expression. <i>Nat Methods</i>. 2017;14(4):417-419.",
    ]
    for rf in refs:
        ref_block.append(Paragraph(rf, st["ref"]))
    story.append(KeepTogether(ref_block))

    story.append(PageBreak())
    story.append(Paragraph("Figures and Legends", st["h1"]))

    figs = [
        ("Figure1_EMEXP1883_Falsification.png",
         "<b>Figure 1. Pre-registered Longitudinal Falsification in the Corticosteroid-Free Cohort (E-MEXP-1883).</b> (A) Baseline V0 AUROC for predicting SF-36 clinical improvement (N = 13). Type I IFN_core achieves AUROC = 0.952 (exact MWU p = 0.0047, 10,000-permutation p = 0.0026), whereas legacy fibrosis/damage modules (D_damage_fibrosis, Fibrosis_ECM_pure) and B_cell_core fail to predict non-response. (B) Paired V0-to-V5 longitudinal shifts (N = 11 pairs) stratified by clinical response, showing significant cohort-wide suppression of Apoptosis_Damage_pure (Wilcoxon p = 0.0244) and opposite divergence of Fibrosis_ECM_pure between responders (-0.431 SD) and non-responders (+0.319 SD, exact MWU p = 0.0485). (C) Individual V0-to-V5 trajectories in IFN_core versus Fibrosis_ECM_pure space highlighting reversible high-IFN/high-ECM regression versus low-IFN fibrotic progression."),
        ("Figure2_TRACTISS_RCT_Longitudinal.png",
         "<b>Figure 2. TRACTISS Double-Blind RCT Longitudinal Salivary Gland Trajectories (27/27 Complete Samples).</b> Individual patient trajectories (thin lines) and arm means +/- SEM (thick lines; Rituximab N = 5, Placebo N = 4) plotted as log2(TPM+1) change from Week 0 across Weeks 0, 16, and 48 (blue shading indicates RTX courses at Weeks 0-2 and 24-26). (A) CD20_Bcell_target exhibits a two-course depletion threshold (W16 p = 0.413; W48 exact MWU p = 0.0159, AUROC = 1.00). (B, C) Long-lived plasma cells (W48 p = 0.730) and type I IFN signatures (W48 p = 0.905) remain refractory to two courses of rituximab. (D) ELS immunofibroblasts decline selectively between Weeks 16 and 48. (E) Tissue apoptosis/damage is significantly suppressed relative to placebo progression already at Week 16 (p = 0.0318). (F) ECM fibrosis progression in placebo versus endotype-dependent attenuation in rituximab."),
        ("Figure3_CrossCohort_Consistency.png",
         "<b>Figure 3. Cross-Cohort Directional Replication Across Independent Platforms.</b> Heatmap comparing pre-registered module shifts in Cohort 1 (E-MEXP-1883 Affymetrix microarray, 1-course RTX delta Z, N = 11) against Cohort 2 (TRACTISS bulk RNA-seq, RTX minus Placebo delta log2 TPM at Week 16 [1-course] and Week 48 [2-course]). Asterisks denote p < 0.05 (two-sided exact tests). Both cohorts independently confirm single-course tissue B-cell persistence, two-course tissue B-cell collapse, early apoptosis suppression, and refractory plasma-cell and IFN compartments."),
        ("Figure4_Model_v42_LOOCV_Identifiability.png",
         "<b>Figure 4. Identifiable First-Principles Model v4.2: Strict LOOCV on Full 27-Sample TRACTISS RCT.</b> (A) Normalized singular value spectrum of the parameter-normalized Fisher Information Matrix (6 free parameters; full-rank condition number = 5.57). (B) Out-of-sample LOOCV predicted versus observed delta log2 TPM across all 108 longitudinal observations from 9 complete patients (Pearson r = 0.3911, p = 2.85e-5, LOOCV R<super>2</super> = +0.1377). (C) Module-wise LOOCV RMSE compared against the zero-change null benchmark, demonstrating error reduction across all four dynamic tissue modules."),
        ("Figure5_Preclinical_Hypothesis_Multitarget_Pulse.png",
         "<b>Figure 5. Preclinical Mechanistic Predictions and Falsifiable Experimental Blueprint (Model Hypothesis).</b> (A) Analytic saddle-node bifurcation of scar-amplified autonomous fibrosis (at IFN = 0), showing the critical scar threshold S_crit separating reversible immune-coupled remodeling from autonomous fibrotic maintenance. (B) Counterfactual Week 48 predictions from the TRACTISS-calibrated v4.2 model comparing placebo, anti-CD20 monotherapy, and time-synchronized multi-target pulse regimens. (C) Proposed 4-arm preclinical mouse study design (n = 10-12 per arm) to causally test off-drug remission following finite-duration synchronized multi-target pulsing."),
    ]

    for idx, (fname, cap) in enumerate(figs):
        fpath = os.path.join(FIG_DIR, fname)
        max_h = 4.2 if idx == 1 else 3.2
        story.append(KeepTogether([
            scaled_image(fpath, 6.75, max_h_inch=max_h),
            Paragraph(cap, st["caption"]),
        ]))
        if idx in (1, 3):
            story.append(PageBreak())

    doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
    print("Built submission PDF:", OUT_PDF, f"({os.path.getsize(OUT_PDF)} bytes)")


if __name__ == "__main__":
    main()
