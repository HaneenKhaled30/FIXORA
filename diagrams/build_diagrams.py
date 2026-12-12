"""Build the diagrams.

  star_schema.mmd / etl_workflow.mmd   Mermaid source (star schema generated from etl/schema_spec.py)
  star_schema.png/.pdf, etl_workflow.png/.pdf   rendered with Graphviz ("dot" must be installed)

Run:  python diagrams/build_diagrams.py
(Mermaid source can also be rendered with mermaid.live or the Mermaid CLI.)
"""
import shutil
import subprocess
import sys
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "etl"))
import schema_spec as S  # noqa: E402

MERMAID_TYPE = {"VARCHAR": "varchar", "DECIMAL": "decimal", "INT": "int", "SMALLINT": "smallint",
                "DATE": "date", "TIMESTAMP": "timestamp"}


def mtype(t):
    return MERMAID_TYPE[t.split("(")[0]]


def star_mermaid():
    L = ["erDiagram"]
    for col, dim, _ in S.FACT_FKS:
        role = {"Report_Date_Key": "report date", "Resolution_Date_Key": "resolution date"}.get(col, "")
        label = {"Dim_Date": role, "Dim_Location": "occurs at", "Dim_Issue_Category": "classified as",
                 "Dim_Status": "has status", "Dim_Department": "handled by"}[dim]
        L.append(f'    {dim.upper()} ||--o{{ {S.FACT.upper()} : "{label}"')
    L.append("")
    for t in S.CREATE_ORDER[::-1][:1] + S.CREATE_ORDER[:-1]:
        L.append(f"    {t.upper()} {{")
        for name, dtype, key, _, _ in S.TABLES[t]["columns"]:
            tag = "PK" if key == "PK" else ("FK" if key.startswith("FK:") else ("UK" if key == "UK" else ""))
            L.append(f"        {mtype(dtype)} {name}{(' ' + tag) if tag else ''}")
        L.append("    }")
    return "\n".join(L) + "\n"


ETL_MERMAID = """flowchart LR
    subgraph SRC[Sources - real data]
        A1[nyc311_erm2-nwe9_2025-01_raw.csv<br/>NYC Open Data, 348,241 records]
        A3[reference CSV files<br/>category scope map, status, borough]
    end
    subgraph EXT[Extract - extract.py, profile_source.py]
        B1[Verify 12 columns, record count,<br/>keys, date coverage]
        B2[Read all values as text]
    end
    subgraph TRF[Transform - transform.py]
        C1[Standardize text<br/>drop duplicate keys]
        C2[Scope filter: complaint type<br/>to FIXORA category]
        C3[Validate dates, coordinates,<br/>borough, ZIP, status, agency]
        C4[Status / closed_date rules<br/>resolution duration]
        C5[Grid cell, recurrence flag,<br/>outlier flags]
        C1 --> C2 --> C3 --> C4 --> C5
    end
    subgraph OUT[Outputs]
        D1[(fixora_issues_cleaned.csv)]
        D2[(reject_log.csv)]
        D3[(transform_audit_log.csv)]
        D4[(out_of_scope_summary.csv)]
    end
    subgraph LD[Load - load.py]
        E1[1. DDL: create tables]
        E2[2. Seed Dim_Status, Dim_Date row 0]
        E3[3. Dim_Date calendar]
        E4[4. Dim_Location, Dim_Issue_Category,<br/>Dim_Department]
        E5[5. Fact_Urban_Issues<br/>surrogate key lookup]
        E1 --> E2 --> E3 --> E4 --> E5
    end
    F[(Data warehouse<br/>star schema)]
    G[Validation and reports<br/>integrity checks, KPI queries,<br/>data quality, sufficiency, ETL execution]
    A1 --> B1 --> B2
    A3 --> C2
    B2 --> C1
    C5 --> D1
    C5 --> D2
    C5 --> D3
    C2 --> D4
    D1 --> E1
    E5 --> F
    F --> G
"""

PALETTE = {"fact": ("#1F4E79", "#DCE9F5"), "dim": ("#2E7D32", "#E6F2E6")}


def table_node(name, ident):
    spec = S.TABLES[name]
    head, body = PALETTE["fact" if spec["kind"] == "fact" else "dim"]
    rows = [f'<TR><TD BGCOLOR="{head}" COLSPAN="3"><FONT COLOR="white"><B>{name}</B></FONT></TD></TR>']
    for cname, dtype, key, _, _ in spec["columns"]:
        tag = "PK" if key == "PK" else ("FK" if key.startswith("FK:") else ("UK" if key == "UK" else ""))
        rows.append(f'<TR><TD ALIGN="LEFT" BGCOLOR="{body}" PORT="{cname}_l">{escape(cname)}</TD>'
                    f'<TD ALIGN="LEFT" BGCOLOR="{body}"><FONT COLOR="#555555">{escape(dtype)}</FONT></TD>'
                    f'<TD BGCOLOR="{body}" PORT="{cname}_r"><B>{tag or "&nbsp;"}</B></TD></TR>')
    return (f'{ident} [shape=plaintext label=<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" '
            f'CELLPADDING="3">{"".join(rows)}</TABLE>>];')


def star_dot():
    ids = {t: t.lower() for t in S.TABLES}
    L = ['digraph star {', 'rankdir=LR; nodesep=0.5; ranksep=3.2; splines=true;',
         'fontname="Helvetica"; node [fontname="Helvetica" fontsize=11]; edge [fontname="Helvetica" fontsize=11];',
         'labelloc=t; fontsize=20; label="FIXORA Star Schema (grain: one 311 service request in FIXORA scope)";']
    L += [table_node(t, ids[t]) for t in S.TABLES]
    left = {"Dim_Date", "Dim_Status"}
    for col, dim, dkey in S.FACT_FKS:
        label = {"Report_Date_Key": "report date", "Resolution_Date_Key": "resolution date (role-playing)"}.get(col, col)
        if dim in left:
            L.append(f'{ids[dim]}:{dkey}_r:e -> {ids[S.FACT]}:{col}_l:w [arrowtail=none arrowhead=crow dir=both '
                     f'label="1 : N  {label}" color="#444444"];')
        else:
            L.append(f'{ids[S.FACT]}:{col}_r:e -> {ids[dim]}:{dkey}_l:w [arrowtail=crow arrowhead=none dir=both '
                     f'label="N : 1  {label}" color="#444444"];')
    L.append("}")
    return "\n".join(L)


def etl_dot():
    return '''digraph etl {
rankdir=LR; nodesep=0.35; ranksep=0.6; fontname="Helvetica";
node [shape=box style="rounded,filled" fontname="Helvetica" fontsize=11 fillcolor="#F4F4F4"];
edge [fontname="Helvetica" fontsize=10];
labelloc=t; fontsize=20; label="FIXORA ETL Workflow (Stage 2, real NYC 311 data)";
subgraph cluster_src { label="Sources (real data)"; style="rounded,filled"; fillcolor="#FFF8E1"; color="#999999";
  a1 [label="nyc311_erm2-nwe9_2025-01_raw.csv\\nNYC Open Data, 348,241 records"];
  a3 [label="reference CSV files\\n(category scope map, status, borough)"]; }
subgraph cluster_ext { label="Extract  (extract.py, profile_source.py)"; style="rounded,filled"; fillcolor="#E3F2FD"; color="#999999";
  b1 [label="Verify 12 columns, record count,\\nkeys and date coverage"]; b2 [label="Read all values as text"]; b1 -> b2; }
subgraph cluster_trf { label="Transform  (transform.py)"; style="rounded,filled"; fillcolor="#E8F5E9"; color="#999999";
  c1 [label="Standardize text\\ndrop duplicate keys"]; c2 [label="Scope filter:\\ncomplaint type -> FIXORA category"];
  c3 [label="Validate dates, coordinates, borough,\\nZIP, status, agency"]; c4 [label="Status / closed_date rules\\nresolution duration"];
  c5 [label="Grid cell, recurrence flag,\\noutlier flags"]; c1 -> c2 -> c3 -> c4 -> c5; }
subgraph cluster_out { label="Outputs"; style="rounded,filled"; fillcolor="#F3E5F5"; color="#999999";
  d1 [label="fixora_issues_cleaned.csv" shape=cylinder]; d2 [label="reject_log.csv" shape=cylinder];
  d3 [label="transform_audit_log.csv" shape=cylinder]; d4 [label="out_of_scope_summary.csv" shape=cylinder]; }
subgraph cluster_ld { label="Load  (load.py)"; style="rounded,filled"; fillcolor="#FFEBEE"; color="#999999";
  e1 [label="1 DDL: create tables"]; e2 [label="2 Seed Dim_Status,\\nDim_Date row 0"]; e3 [label="3 Dim_Date calendar"];
  e4 [label="4 Dim_Location, Dim_Issue_Category,\\nDim_Department"]; e5 [label="5 Fact_Urban_Issues\\n(surrogate key lookup)"]; e1 -> e2 -> e3 -> e4 -> e5; }
f [label="Data warehouse\\n(star schema)" shape=cylinder fillcolor="#C8E6C9"];
g [label="Validation and reports\\nintegrity checks, KPI queries,\\ndata quality, sufficiency, ETL execution" fillcolor="#FFE0B2"];
a1 -> b1; b2 -> c1; a3 -> c2; c5 -> d1; c5 -> d2; c5 -> d3; c2 -> d4; d1 -> e1; e5 -> f; f -> g;
}
'''


def render(dot_text, stem):
    (HERE / f"{stem}.dot").write_text(dot_text, encoding="utf-8")
    for fmt, extra in (("png", ["-Gdpi=170"]), ("pdf", [])):
        subprocess.run(["dot", f"-T{fmt}", *extra, str(HERE / f"{stem}.dot"), "-o", str(HERE / f"{stem}.{fmt}")], check=True)


def main():
    (HERE / "star_schema.mmd").write_text(star_mermaid(), encoding="utf-8")
    (HERE / "etl_workflow.mmd").write_text(ETL_MERMAID, encoding="utf-8")
    if shutil.which("dot") is None:
        print("Graphviz 'dot' not found: wrote Mermaid sources only (install Graphviz for PNG/PDF).")
        return
    render(star_dot(), "star_schema")
    render(etl_dot(), "etl_workflow")
    print("Wrote star_schema.{mmd,dot,png,pdf} and etl_workflow.{mmd,dot,png,pdf}")


if __name__ == "__main__":
    main()
