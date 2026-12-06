from io import BytesIO
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pypdf import PdfReader
from docx import Document
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


def extract_resume_text(uploaded_file):
    file_name = uploaded_file.name.lower()
    file_bytes = uploaded_file.getvalue()

    try:
        if file_name.endswith(".pdf"):
            pdf = PdfReader(BytesIO(file_bytes))
            text = ""
            for page in pdf.pages:
                text += page.extract_text() or ""
            return text

        elif file_name.endswith(".docx"):
            document = Document(BytesIO(file_bytes))
            text = "\n".join(
                paragraph.text
                for paragraph in document.paragraphs
            )
            return text

        elif file_name.endswith(".txt"):
            return file_bytes.decode(
                "utf-8",
                errors="ignore"
            )

        else:
            return ""

    except Exception as e:
        print(f"Resume extraction error: {e}")
        return ""


def create_screening_charts(report: dict) -> BytesIO:
    """Generates a two-panel matplotlib figure (Score Breakdown + Skill Coverage) from report data."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.5, 3.8), dpi=200)
    fig.patch.set_facecolor("#ffffff")

    # Panel 1: Horizontal Score Breakdown Bar Chart
    categories = ["Overall ATS", "Skills Match", "Experience", "Education"]
    scores = [
        report.get("overall_score", 0),
        report.get("skills_score", 0),
        report.get("experience_score", 0),
        report.get("education_score", 0),
    ]
    bar_colors = ["#2563eb", "#16a34a", "#0284c7", "#7c3aed"]

    bars = ax1.barh(categories[::-1], scores[::-1], color=bar_colors[::-1], height=0.55)
    ax1.set_xlim(0, 108)
    ax1.set_title("ATS & Competency Score Breakdown (%)", fontsize=11, fontweight="bold", pad=10)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.grid(axis="x", linestyle="--", alpha=0.4)

    for bar in bars:
        width = bar.get_width()
        ax1.text(
            width + 2,
            bar.get_y() + bar.get_height() / 2,
            f"{int(width)}%",
            va="center",
            fontsize=9.5,
            fontweight="bold",
            color="#1e293b",
        )

    # Panel 2: Matched vs. Missing Skills Donut Chart
    matched_cnt = len(report.get("matched_skills", []))
    missing_cnt = len(report.get("missing_skills", []))
    if matched_cnt == 0 and missing_cnt == 0:
        matched_cnt = 1

    wedges, texts, autotexts = ax2.pie(
        [matched_cnt, missing_cnt],
        labels=[f"Matched ({matched_cnt})", f"Missing ({missing_cnt})"],
        colors=["#16a34a", "#ef4444"],
        autopct="%1.0f%%",
        startangle=140,
        pctdistance=0.75,
        wedgeprops=dict(width=0.42, edgecolor="white", linewidth=2),
        textprops=dict(fontsize=9.5, fontweight="bold"),
    )
    for autotext in autotexts:
        autotext.set_color("white")
    ax2.set_title("Skill Coverage Ratio", fontsize=11, fontweight="bold", pad=10)

    plt.tight_layout(pad=1.8)
    img_buf = BytesIO()
    plt.savefig(img_buf, format="png", dpi=200, bbox_inches="tight")
    plt.close(fig)
    img_buf.seek(0)
    return img_buf


def generate_screening_report_pdf(report: dict) -> bytes:
    """Builds a full multi-section PDF screening report with embedded charts and structured tables."""
    pdf_buf = BytesIO()
    doc = SimpleDocTemplate(
        pdf_buf,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontSize=20,
        textColor=colors.HexColor("#1e3a8a"),
        spaceAfter=6,
    )
    h2_style = ParagraphStyle(
        "SectionHeader",
        parent=styles["Heading2"],
        fontSize=13,
        textColor=colors.HexColor("#1d4ed8"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "BodyTextCustom",
        parent=styles["BodyText"],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#1e293b"),
    )

    elements = []

    # 1. Header & Verdict
    candidate = report.get("candidate_name", "Candidate")
    role = report.get("target_role", "Target Role")
    verdict = report.get("verdict", "Borderline")
    timestamp = report.get("timestamp", "")

    elements.append(Paragraph("AI Resume Intelligence — Candidate Screening Report", title_style))
    elements.append(
        Paragraph(
            f"<b>Candidate:</b> {candidate}  |  "
            f"<b>Target Role:</b> {role}  |  "
            f"<b>Verdict:</b> <font color='#16a34a'>{verdict}</font>  |  "
            f"<b>Date:</b> {timestamp}",
            body_style,
        )
    )
    elements.append(Spacer(1, 12))

    # 2. Embedded Data Visualizations (Charts)
    chart_buf = create_screening_charts(report)
    elements.append(Image(chart_buf, width=6.8 * inch, height=2.7 * inch))
    elements.append(Spacer(1, 10))

    # 3. AI Visual Insight & Executive Summary
    elements.append(Paragraph("Executive Summary & AI Visual Synthesis", h2_style))
    elements.append(Paragraph(report.get("executive_summary", ""), body_style))
    if report.get("visual_insight"):
        elements.append(Spacer(1, 6))
        elements.append(
            Paragraph(f"<b>AI Visual Analysis:</b> {report['visual_insight']}", body_style)
        )

    # 4. Skills Breakdown
    elements.append(Paragraph("Skills & Keyword Alignment", h2_style))
    matched_str = ", ".join(report.get("matched_skills", [])) or "None detected"
    missing_str = ", ".join(report.get("missing_skills", [])) or "None detected"
    elements.append(Paragraph(f"<b>Matched Skills:</b> {matched_str}", body_style))
    elements.append(Spacer(1, 4))
    elements.append(Paragraph(f"<b>Missing / Gap Skills:</b> {missing_str}", body_style))

    # 5. JD Requirement Alignment Table
    matrix = report.get("requirement_matrix", [])
    if matrix:
        elements.append(Paragraph("JD Requirement Alignment Matrix", h2_style))
        table_data = [["Requirement", "Resume Evidence", "Status"]]
        for row in matrix:
            table_data.append([
                Paragraph(str(row.get("requirement", "")), body_style),
                Paragraph(str(row.get("evidence", "")), body_style),
                Paragraph(f"<b>{row.get('status', '')}</b>", body_style),
            ])

        tbl = Table(table_data, colWidths=[2.1 * inch, 3.6 * inch, 1.0 * inch])
        tbl.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 10),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 6),
            ])
        )
        elements.append(tbl)

    # 6. Strengths & Red Flags
    elements.append(Paragraph("Key Strengths", h2_style))
    for s in report.get("strengths", []):
        elements.append(Paragraph(f"• {s}", body_style))

    elements.append(Paragraph("Risks & Red Flags", h2_style))
    for r in report.get("red_flags", []):
        elements.append(Paragraph(f"• {r}", body_style))

    # 7. Recommended Interview Questions
    questions = report.get("interview_questions", [])
    if questions:
        elements.append(Paragraph("Recommended Interview Questions", h2_style))
        for idx, q in enumerate(questions, start=1):
            elements.append(Paragraph(f"<b>{idx}.</b> {q}", body_style))
            elements.append(Spacer(1, 3))

    doc.build(elements)
    pdf_bytes = pdf_buf.getvalue()
    pdf_buf.close()
    return pdf_bytes

def generate_df_screening_pdf(export_df) -> tuple[bytes, BytesIO]:
    """Builds charts + AI data insights + a multi-section PDF directly from export_df."""
    df = export_df.copy()

    name_col = next(
        (c for c in df.columns if any(k in c.lower() for k in ["name", "candidate", "file"])),
        df.columns[0],
    )
    score_col = next(
        (c for c in df.columns if any(k in c.lower() for k in ["score", "match", "ats", "%"])),
        df.columns[1] if len(df.columns) > 1 else df.columns[0],
    )

    names = df[name_col].astype(str).tolist()
    scores = []
    for val in df[score_col]:
        cleaned = str(val).replace("%", "").strip()
        try:
            scores.append(float(cleaned))
        except ValueError:
            scores.append(0.0)

    # 1. Generate Charts (Candidate Match Score Bar Chart + Tier Donut)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.5, 3.8), dpi=200)
    fig.patch.set_facecolor("#ffffff")

    bar_colors = ["#16a34a" if s >= 75 else "#2563eb" if s >= 50 else "#dc2626" for s in scores]
    bars = ax1.barh(names[::-1], scores[::-1], color=bar_colors[::-1], height=0.55)
    ax1.set_xlim(0, 108)
    ax1.set_title("Candidate ATS Match Scores (%)", fontsize=11, fontweight="bold", pad=10)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.grid(axis="x", linestyle="--", alpha=0.4)
    for bar in bars:
        w = bar.get_width()
        ax1.text(w + 2, bar.get_y() + bar.get_height() / 2, f"{w:.0f}%", va="center", fontsize=9, fontweight="bold")

    strong = sum(1 for s in scores if s >= 75)
    moderate = sum(1 for s in scores if 50 <= s < 75)
    low = sum(1 for s in scores if s < 50)
    tier_vals = [strong, moderate, low]
    tier_labels = [f"Strong Fit >=75% ({strong})", f"Moderate 50-74% ({moderate})", f"Low <50% ({low})"]
    tier_colors = ["#16a34a", "#f59e0b", "#ef4444"]
    non_zero = [(v, l, c) for v, l, c in zip(tier_vals, tier_labels, tier_colors) if v > 0]
    if not non_zero:
        non_zero = [(1, "Screened (1)", "#2563eb")]

    wedges, texts, autotexts = ax2.pie(
        [x[0] for x in non_zero],
        labels=[x[1] for x in non_zero],
        colors=[x[2] for x in non_zero],
        autopct="%1.0f%%",
        startangle=140,
        pctdistance=0.75,
        wedgeprops=dict(width=0.42, edgecolor="white", linewidth=2),
        textprops=dict(fontsize=9, fontweight="bold"),
    )
    for at in autotexts:
        at.set_color("white")
    ax2.set_title("Candidate Fit Distribution", fontsize=11, fontweight="bold", pad=10)

    plt.tight_layout(pad=1.8)
    chart_buf = BytesIO()
    plt.savefig(chart_buf, format="png", dpi=200, bbox_inches="tight")
    plt.close(fig)
    chart_buf.seek(0)

    # 2. Build PDF Report
    pdf_buf = BytesIO()
    doc = SimpleDocTemplate(pdf_buf, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleCustom", parent=styles["Heading1"], fontSize=18, textColor=colors.HexColor("#1e3a8a"), spaceAfter=6)
    h2_style = ParagraphStyle("H2Custom", parent=styles["Heading2"], fontSize=12.5, textColor=colors.HexColor("#1d4ed8"), spaceBefore=12, spaceAfter=6)
    body_style = ParagraphStyle("BodyCustom", parent=styles["BodyText"], fontSize=9.5, leading=13, textColor=colors.HexColor("#1e293b"))

    elements = []
    elements.append(Paragraph("AI Resume Intelligence — Screening Report & Visual Analytics", title_style))

    avg_score = sum(scores) / len(scores) if scores else 0
    top_idx = scores.index(max(scores)) if scores else 0
    top_candidate = names[top_idx] if names else "N/A"
    top_score = scores[top_idx] if scores else 0

    elements.append(
        Paragraph(
            f"<b>Total Candidates Screened:</b> {len(names)}  |  "
            f"<b>Average Match Score:</b> {avg_score:.1f}%  |  "
            f"<b>Top Candidate:</b> {top_candidate} ({top_score:.0f}%)",
            body_style,
        )
    )
    elements.append(Spacer(1, 10))
    elements.append(Image(chart_buf, width=6.9 * inch, height=2.75 * inch))
    elements.append(Spacer(1, 8))

    elements.append(Paragraph("AI Visual Data Synthesis", h2_style))
    elements.append(
        Paragraph(
            f"Out of <b>{len(names)}</b> screened resume(s), <b>{strong}</b> achieved a Strong Fit score (>=75%), "
            f"<b>{moderate}</b> fell into the Moderate Fit tier (50-74%), and <b>{low}</b> scored below 50%. "
            f"<b>{top_candidate}</b> leads the candidate pool with an ATS match score of <b>{top_score:.0f}%</b>.",
            body_style,
        )
    )

    elements.append(Paragraph("Detailed Candidate Screening Breakdown", h2_style))
    headers = [Paragraph(f"<b>{col}</b>", body_style) for col in df.columns]
    table_data = [headers]
    for _, row in df.iterrows():
        table_data.append([Paragraph(str(val), body_style) for val in row])

    col_width = (6.9 * inch) / max(len(df.columns), 1)
    tbl = Table(table_data, colWidths=[col_width] * len(df.columns), repeatRows=1)
    tbl.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("PADDING", (0, 0), (-1, -1), 5),
        ])
    )
    elements.append(tbl)

    doc.build(elements)
    pdf_bytes = pdf_buf.getvalue()
    pdf_buf.close()
    chart_buf.seek(0)
    return pdf_bytes, chart_buf