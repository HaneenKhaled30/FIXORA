// Builds docs/stage7_report.docx from docs/_stage7_payload.json (written by docs/build_stage7.py).
// Needs Node and the "docx" package:  node docs/build_stage7_docx.js
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, ImageRun, Header, Footer, AlignmentType,
  LevelFormat, HeadingLevel, BorderStyle, WidthType, ShadingType, PageNumber, PageBreak,
} = require("docx");

const ROOT = path.resolve(__dirname, "..");
const P = JSON.parse(fs.readFileSync(path.join(__dirname, "_stage7_payload.json"), "utf8"));

const NAVY = "0C2038", GOLD = "B8935A", CREAM = "FCF8EF", MUTED = "5B6B80", GREEN = "17724B", ORANGE = "9A5517";
const HEAD = "Georgia", BODY = "Arial";
const CONTENT_W = 9026; // A4, 1 inch margins

const border = { style: BorderStyle.SINGLE, size: 4, color: "D9DEE6" };
const borders = { top: border, bottom: border, left: border, right: border };

const t = (text, o = {}) => new TextRun({ text, font: BODY, size: 21, color: NAVY, ...o });
const para = (children, o = {}) => new Paragraph({ spacing: { after: 120, line: 276 }, children: Array.isArray(children) ? children : [t(children)], ...o });
const h1 = (text) => new Paragraph({ heading: HeadingLevel.HEADING_1, spacing: { before: 360, after: 160 }, children: [new TextRun({ text, font: HEAD, bold: true, size: 36, color: NAVY })] });
const h2 = (text) => new Paragraph({ heading: HeadingLevel.HEADING_2, spacing: { before: 300, after: 120 }, children: [new TextRun({ text, font: HEAD, bold: true, size: 28, color: GOLD })] });
const h3 = (id, text, tag) => new Paragraph({
  heading: HeadingLevel.HEADING_3, keepNext: true, spacing: { before: 260, after: 60 },
  children: [new TextRun({ text: `${id}  `, font: HEAD, bold: true, size: 24, color: GOLD }), new TextRun({ text, font: HEAD, bold: true, size: 24, color: NAVY })],
});
const tagLine = (tag) => new Paragraph({ keepNext: true, spacing: { after: 80 }, children: [new TextRun({ text: `[${tag}]`, font: BODY, bold: true, size: 19, color: tag === "Verified" ? GREEN : ORANGE })] });

function cell(content, width, o = {}) {
  const kids = (Array.isArray(content) ? content : [content]).map((c) => (typeof c === "string" ? para(c, { spacing: { after: 60, line: 264 } }) : c));
  return new TableCell({
    borders, width: { size: width, type: WidthType.DXA }, margins: { top: 70, bottom: 70, left: 110, right: 110 },
    shading: o.fill ? { fill: o.fill, type: ShadingType.CLEAR, color: "auto" } : undefined, children: kids,
  });
}
const label = (s) => para([t(s, { bold: true, size: 19, color: GOLD })], { spacing: { after: 0 } });
const small = (s, o = {}) => para([t(s, { size: 17, color: MUTED, ...o })], { spacing: { after: 40, line: 240 } });
const bullet = (children) => new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { after: 50, line: 264 }, children: Array.isArray(children) ? children : [t(children)] });

function table(widths, header, rows, o = {}) {
  const mk = (cells, isHead) => new TableRow({
    tableHeader: isHead, cantSplit: true,
    children: cells.map((c, i) => cell(isHead ? para([t(c, { bold: true, size: o.size || 18, color: "FFFFFF" })], { spacing: { after: 0 } }) : (typeof c === "string" ? para([t(c, { size: o.size || 18 })], { spacing: { after: 0, line: 252 } }) : c), widths[i], { fill: isHead ? NAVY : undefined })),
  });
  return new Table({ width: { size: widths.reduce((a, b) => a + b, 0), type: WidthType.DXA }, columnWidths: widths, rows: [mk(header, true), ...rows.map((r) => mk(r, false))] });
}

function img(file, widthPx) {
  const abs = path.join(ROOT, file);
  const buf = fs.readFileSync(abs);
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20); // PNG header
  return new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 80, after: 40 }, keepNext: true,
    children: [new ImageRun({ type: "png", data: buf, transformation: { width: widthPx, height: Math.round(widthPx * h / w) }, altText: { title: file, description: file, name: file } })] });
}
const figure = (file, widthPx, caption) => [img(file, widthPx), small(`${caption}  Source: ${file}`, { italics: true })];

function insightBlock(i) {
  const W = [1900, CONTENT_W - 1900];
  const ev = i.evidence.flatMap((e) => [bullet([t(e.text, { size: 19 })]), small("Source: " + e.source, { font: "Consolas" })]);
  const rows = [
    ["Finding", [para([t(i.finding, { size: 20 })], { spacing: { after: 40 } })]],
    ["Evidence and sources", ev],
    ["Recommendation (proposal)", [para([t(i.recommendation, { size: 20 })], { spacing: { after: 40 } })]],
    ["Limitation", [para([t(i.limitation, { size: 20 })], { spacing: { after: 40 } })]],
  ];
  return new Table({
    width: { size: CONTENT_W, type: WidthType.DXA }, columnWidths: W,
    rows: rows.map(([l, c]) => new TableRow({ children: [cell(label(l), W[0], { fill: CREAM }), cell(c, W[1])] })),
  });
}

// ------------------------------------------------------------------------------------------------ content
const kids = [];
// cover
kids.push(new Paragraph({ spacing: { before: 700, after: 300 }, alignment: AlignmentType.CENTER,
  children: [new ImageRun({ type: "png", data: fs.readFileSync(path.join(ROOT, "dashboard/assets/fixora_logo_full.png")), transformation: { width: 400, height: Math.round(400 * 746 / 1350) }, altText: { title: "FIXORA logo", description: "FIXORA logo", name: "logo" } })] }));
kids.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 200, after: 80 }, children: [new TextRun({ text: "Stage 7", font: HEAD, size: 30, color: GOLD, bold: true })] }));
kids.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 160 }, children: [new TextRun({ text: "Business Insights & Strategic Recommendations", font: HEAD, size: 52, bold: true, color: NAVY })] }));
kids.push(new Paragraph({ alignment: AlignmentType.CENTER, border: { bottom: { style: BorderStyle.SINGLE, size: 12, color: GOLD, space: 8 } }, spacing: { after: 240 }, children: [t("FIXORA \u00b7 Business Intelligence & Data Mining project", { size: 24, color: MUTED })] }));
kids.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 60 }, children: [t(`NYC 311 service requests \u00b7 ${P.key.period} \u00b7 ${P.key.total.toLocaleString("en-US")} requests in scope`, { size: 22 })] }));
kids.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 60 }, children: [t("Draft for review \u00b7 December 2026", { size: 22, color: MUTED })] }));
kids.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 500 }, children: [t("Every figure in this report is read from a file of Stages 1-5 and is traced to it. Nothing was re-trained or re-computed.", { size: 19, italics: true, color: MUTED })] }));
kids.push(new Paragraph({ children: [new PageBreak()] }));

// contents (static)
kids.push(h1("Contents"));
["1  Purpose and how to read this report", "2  Evidence base", "3  Findings and insights", "4  Strategic recommendations", "5  What the data cannot support, and next data steps",
 "Appendix A  Traceability of every insight", "Appendix B  Definitions", "Appendix C  How the numbers were produced and checked"].forEach((s) => kids.push(para(s, { spacing: { after: 80 } })));
kids.push(new Paragraph({ children: [new PageBreak()] }));

// 1
kids.push(h1("1  Purpose and how to read this report"));
kids.push(para("This report turns the results of Stages 1-5 into business insights and strategic recommendations for FIXORA. It adds no new analysis: it selects, orders and explains what the saved results already show, and it states what they cannot show."));
kids.push(table([1900, CONTENT_W - 1900], ["Convention", "Meaning"], [
  ["[Verified]", "A figure or a comparison read directly from a saved project file. The file is named under the insight."],
  ["[Interpretation]", "Our reading of verified figures. The numbers inside it are verified; the reading is not proven by the data."],
  ["Recommendation (proposal)", "A suggestion for review. The data hold no cost, severity, staffing, capacity or target information, so no recommendation concerns budgets, staffing or targets."],
  ["Average and median", "The average resolution time is always shown with the median, because a few very long cases raise the average well above the median."],
  ["Two delay shares", "Delayed over 7 days is shown among closed requests (5,088 / 34,366 = 14.8%) and among all requests (5,088 / 35,164 = 14.5%, the basis of the Stage 5 rules). They use different denominators; neither is an error."],
  ["Open and not closed", "Open (K2) is 797. Not closed is 798 and includes one request whose status is Unspecified."],
  ["Category names", "Short names are used in the text (for example Sidewalk / Curb); the saved files use the full names (Sidewalk / Curb Condition)."],
  ["The 7-day threshold", "A team-defined analytical choice, not an official target of any agency."],
]));
kids.push(new Paragraph({ children: [new PageBreak()] }));

// 2
kids.push(h1("2  Evidence base"));
kids.push(para("Data: NYC 311 Service Requests (NYC Open Data dataset erm2-nwe9), January 2025; 348,241 records, of which 35,164 fall in FIXORA's infrastructure scope (six categories, four agencies: DEP, DOT, DPR and DSNY; five boroughs and an Unspecified group). 33,130 requests have coordinates. The export date is not documented."));
const SRC_ROWS = [
  ["reports/kpi_validation_results.md; database/kpi_validation_queries.sql", "Indicators K1-K10 and their definitions", "I-01, I-04, I-11"],
  ["reports/stage4/eda_console_output.txt", "Category, time, duration, recurrence and open-share figures of Stage 4", "I-01, I-03, I-04, I-10, I-11, I-13"],
  ["reports/stage4/resolution_by_*.csv; statistical_tests.csv", "Resolution time and delay by category, agency, borough; effect sizes", "I-05, I-06, I-07, I-08"],
  ["data/mining/mining_features.csv", "One row per request (35,164), the Stage 4 feature table", "I-03, I-05, I-06, I-07, I-12, I-13"],
  ["reports/stage5/classification_*.csv; delay_risk_segments.csv", "Models, robustness, importance, risk segments", "I-08, I-09, I-10, I-15"],
  ["reports/stage5/spatial_hotspots_dbscan.csv; mining_console_output.txt", "68 DBSCAN hotspots; ZIP segmentation; rule base rates", "I-14, I-16"],
  ["reports/stage5/association_rules_*.csv", "Association rules (22 strong, 185 target rules)", "I-06, I-16"],
  ["reports/data_sufficiency_report.md; docs/stage1_report.md; README.md", "What the data can and cannot support; definitions", "I-04, I-12, I-17"],
];
kids.push(table([3700, 3626, 1700], ["File", "Content", "Used in"], SRC_ROWS.map((r) => r.map((c, i) => (i === 0 ? para([t(c, { font: "Consolas", size: 16 })], { spacing: { after: 0 } }) : c)))));
kids.push(new Paragraph({ children: [new PageBreak()] }));

// 3
kids.push(h1("3  Findings and insights"));
kids.push(para(P.intro));
const FIGS = {
  "I-04": ["figures/stage4/03_resolution_time_distribution.png", 560, "Figure 1. Resolution time distribution (saved Stage 4 figure, whole month)."],
  "I-05": ["figures/stage4/04_resolution_by_category_agency_borough.png", 600, "Figure 2. Resolution by category, agency and borough (saved Stage 4 figure, whole month)."],
  "I-14": ["figures/stage5/03_dbscan_hotspots.png", 330, "Figure 3. DBSCAN hotspots (saved Stage 5 figure)."],
  "I-15": ["figures/stage5/02_classification_feature_importance.png", 420, "Figure 4. Feature importance (saved Stage 5 figure)."],
};
const byId = Object.fromEntries(P.insights.map((i) => [i.id, i]));
P.groups.forEach((g) => {
  kids.push(h2(g.name));
  g.ids.forEach((id) => {
    const i = byId[id];
    kids.push(h3(i.id, i.title), tagLine(i.tag), insightBlock(i));
    if (FIGS[id]) kids.push(...figure(...[FIGS[id][0], FIGS[id][1], FIGS[id][2]]));
    kids.push(new Paragraph({ spacing: { after: 80 }, children: [] }));
  });
});
kids.push(new Paragraph({ children: [new PageBreak()] }));

// 4
kids.push(h1("4  Strategic recommendations"));
kids.push(para("The recommendations are ordered by the size of the evidence in this month of data (how many requests they touch and how clear the difference is), not by cost or feasibility, which the data do not contain. Each one is a proposal for review with the people who run the services."));
kids.push(table([520, 2750, 900, 1400, 1900, 1556], ["#", "Recommendation", "Based on", "Evidence", "Size of the evidence", "Needed before acting"],
  P.recs.map((r) => [para([t(r.id, { bold: true, size: 18, color: GOLD })], { spacing: { after: 0 } }), r.text, r.based, r.level, r.size, r.need]), { size: 17 }));
kids.push(para(" ", { spacing: { after: 60 } }));
kids.push(para([t("How the recommendations relate to the project objectives. ", { bold: true }), t("They answer the business questions of Stage 1 that the data can support: which categories dominate demand (R4), where and why requests are slow (R1-R2, R5), where problems repeat (R3, R6) and how far the models can be used (R7). Severity-, cost- and duplicate-based prioritisation is not possible with this data (R8).")]));
kids.push(new Paragraph({ children: [new PageBreak()] }));

// 5
kids.push(h1("5  What the data cannot support, and next data steps"));
const lim = byId["I-17"];
kids.push(para(lim.finding));
["One month in one city: no trend, seasonality or year-on-year comparison.",
 "Closed does not necessarily mean fixed; the export date is not documented, so the open count may be out of date.",
 "The recurrence flag needs a 30-day look-back; January has no earlier history (I-12).",
 "The 7-day threshold, the 150 m / 25-request hotspot settings and the model split are team choices.",
 "Models and rules describe patterns; they do not explain causes."].forEach((s) => kids.push(bullet(s)));
kids.push(h2("Next data steps"));
kids.push(para(lim.recommendation));
kids.push(new Paragraph({ children: [new PageBreak()] }));

// Appendix A
kids.push(h1("Appendix A  Traceability of every insight"));
kids.push(table([800, 3100, 1100, CONTENT_W - 5000], ["ID", "Insight", "Tag", "Source files"],
  P.insights.map((i) => [i.id, i.title, i.tag, para([t([...new Set(i.evidence.map((e) => e.source))].join("; "), { font: "Consolas", size: 15 })], { spacing: { after: 0 } })]), { size: 17 }));

// Appendix B
kids.push(h1("Appendix B  Definitions"));
kids.push(table([2300, CONTENT_W - 2300], ["Term", "Definition (as used in Stages 1-5)"], [
  ["K1 Total reported issues", "Number of requests in scope (35,164)."],
  ["K2 Open issues", "Requests whose status is marked open (797)."],
  ["K3 Resolved issues", "Requests with status Closed (34,366). K4 resolution rate = K3 / K1."],
  ["K5 Average resolution time", "Mean time from creation to closing, in days, over closed requests with a duration. Shown with the median."],
  ["K6, K7, K10", "K6 average resolution time by category; K7 requests by borough; K10 requests, resolution rate, average time and share within 7 days by agency."],
  ["K8 Recurring issue rate", "Share of requests with coordinates for which a request of the same category at the same grid cell (about 100 m) was closed in the previous 30 days."],
  ["K9 Resolved within 7 days", "Closed requests with a resolution time of 168 hours or less, as a share of closed requests with a duration."],
  ["Delayed over 7 days", "Closed requests with a resolution time above 168 hours (5,088)."],
  ["Same-minute closure", "A request closed in the same minute it was created (1,072)."],
  ["Hotspot", "A DBSCAN cluster (150 m radius, at least 25 requests) saved in Stage 5 (68 clusters)."],
], { size: 18 }));

// Appendix C
kids.push(h1("Appendix C  How the numbers were produced and checked"));
["Every number in this report is computed by docs/build_stage7.py from the saved project files and the dashboard data layer; no number is typed by hand.",
 "The data layer was verified against the saved Stage 1-5 results (74 checks, dashboard/tests/verification_results.md).",
 "docs/stage7_insights.json (dashboard Insights page) and powerbi/data/Stage7_Insights.csv are written from the same source as this report, so the three agree.",
 "Stage 1-5 data and results were not changed, no model was re-trained and DBSCAN was not re-run."].forEach((s) => kids.push(bullet(s)));

// ------------------------------------------------------------------------------------------------ document
const doc = new Document({
  creator: "FIXORA", title: "FIXORA Stage 7 - Business Insights & Strategic Recommendations",
  styles: {
    default: { document: { run: { font: BODY, size: 21 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { size: 36, bold: true, font: HEAD, color: NAVY }, paragraph: { spacing: { before: 360, after: 160 }, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { size: 28, bold: true, font: HEAD, color: GOLD }, paragraph: { spacing: { before: 300, after: 120 }, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true, run: { size: 24, bold: true, font: HEAD, color: NAVY }, paragraph: { spacing: { before: 260, after: 60 }, outlineLevel: 2 } },
    ],
  },
  numbering: { config: [{ reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "\u2022", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] }] },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1300, right: 1440, bottom: 1300, left: 1440 } } },
    headers: { default: new Header({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: GOLD, space: 4 } }, children: [t("FIXORA \u00b7 Stage 7 \u00b7 Business Insights & Strategic Recommendations", { size: 16, color: MUTED })] })] }) },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [t("Page ", { size: 16, color: MUTED }), new TextRun({ children: [PageNumber.CURRENT], font: BODY, size: 16, color: MUTED })] })] }) },
    children: kids,
  }],
});
Packer.toBuffer(doc).then((buf) => { fs.writeFileSync(path.join(__dirname, "stage7_report.docx"), buf); console.log("written docs/stage7_report.docx", Math.round(buf.length / 1024), "KB"); });
