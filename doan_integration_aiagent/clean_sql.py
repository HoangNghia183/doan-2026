"""
Produce docs/clean_schema.sql (PostgreSQL DDL subset) and docs/clean_schema.dbml (DBML).

dbdiagram.io expects DBML (Table { ... }), not CREATE TABLE — pasting clean_schema.sql there
causes errors like "Expect an opening brace '{'". Use clean_schema.dbml in dbdiagram.

Exported .dbml: no Enum { } blocks; PG ENUM columns use json (DBML_PG_ENUM_AS_TYPE) for
report diagrams only — real DB schema unchanged (see clean_schema.sql / migrations).

Cast stripping: PostgreSQL multi-token casts must be removed in full.

Staff tables: when VITE_FEATURE_STAFF_MODULE is not 'true', omit staff-module tables.

Tables without dashboard UI / redirect / background-only per docs/erd-ui-scope.md are omitted
from default export (unless CLEAN_SQL_FULL=true).

See EXCLUDED_FROM_UI_ERD + STAFF_MODULE_TABLES below.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCHEMA_SQL = ROOT / "docs" / "database_schema.sql"
OUT_SQL = ROOT / "docs" / "clean_schema.sql"
OUT_DBML = ROOT / "docs" / "clean_schema.dbml"
OUT_DBML_GROUPS_DIR = ROOT / "docs" / "dbml"

# DBML cho báo cáo: không vẽ khối Enum; cột kiểu PG ENUM → kiểu này (dbdiagram chấp nhận json).
DBML_PG_ENUM_AS_TYPE = "json"

STAFF_MODULE_TABLES = frozenset(
    {
        "attendance_logs",
        "holidays",
        "leave_requests",
        "shift_swap_requests",
        "staff_online_sessions",
        "staff_schedules",
        "work_shifts",
    }
)

# docs/erd-ui-scope.md — không vẽ trong ERD phạm vi UI mặc định (đã ẩn / không có màn / redirect / nền)
EXCLUDED_FROM_UI_ERD = frozenset(
    {
        "auto_replies",
        "business_hours",
        "external_user_identities",
        "identity_suggestions",
        "tax_events",
    }
)

# Bảng chỉ meta — có thể bỏ khỏi ERD cho gọn
SKIP_DBML_TABLES = frozenset({"alembic_version"})

# Thứ tự bảng trong mỗi nhóm = thứ tự xuất DBML + TableGroup trên dbdiagram.io
DBML_TABLE_GROUPS: list[tuple[str, str, list[str]]] = [
    ("org_access", "#2980B9", ["organizations", "users", "global_config"]),
    ("ai_config", "#8E44AD", ["api_keys", "api_usage", "prompt_templates", "system_logs"]),
    ("knowledge", "#27AE60", ["knowledge_bases", "kb_documents"]),
    ("channels_crm", "#16A085", ["channel_connections", "customers", "contacts"]),
    ("chat", "#E67E22", ["conversations", "messages"]),
    (
        "catalog",
        "#C0392B",
        [
            "product_categories",
            "products",
            "product_variants",
            "product_field_definitions",
            "product_field_values",
        ],
    ),
    ("orders", "#D35400", ["orders"]),
    ("canned", "#7F8C8D", ["canned_responses"]),
]

DBML_STAFF_GROUP = ("staff_module", "#1ABC9C", sorted(STAFF_MODULE_TABLES))


def staff_module_enabled() -> bool:
    return os.environ.get("VITE_FEATURE_STAFF_MODULE", "").strip().lower() == "true"


def full_schema_export() -> bool:
    """Mọi bảng (ghi đè loại trừ UI + staff)."""
    return os.environ.get("CLEAN_SQL_FULL", "").strip().lower() in ("1", "true", "yes")


def omitted_tables_for_export(include_staff: bool) -> frozenset[str]:
    """Set of table names excluded from SQL/DBML output."""
    if full_schema_export():
        return frozenset()
    out = set(EXCLUDED_FROM_UI_ERD)
    if not include_staff:
        out |= STAFF_MODULE_TABLES
    return frozenset(out)


def alter_references_omitted_table(stmt: str, include_staff: bool) -> bool:
    """True if this FK ALTER references a table we omit (e.g. conversations → identity_suggestions)."""
    if full_schema_export():
        return False
    if "REFERENCES" not in stmt.upper():
        return False
    omit = omitted_tables_for_export(include_staff)
    for m in re.finditer(r"REFERENCES\s+(?:public\.)?(\w+)\s*\(", stmt, re.I):
        if m.group(1).lower() in omit:
            return True
    return False


def table_from_statement(stmt: str) -> str | None:
    stmt = stmt.strip()
    m = re.match(r"CREATE TABLE\s+(?:public\.)?(\w+)", stmt, re.IGNORECASE)
    if m:
        return m.group(1).lower()
    m = re.match(r"ALTER TABLE\s+ONLY\s+(?:public\.)?(\w+)", stmt, re.IGNORECASE)
    if m:
        return m.group(1).lower()
    return None


def should_keep_statement(stmt: str, include_staff: bool) -> bool:
    if full_schema_export():
        return True
    name = table_from_statement(stmt)
    if name is None:
        return True
    omit = omitted_tables_for_export(include_staff)
    return name not in omit


def strip_pg_casts(sql: str) -> str:
    patterns = [
        r"::character\s+varying(?:\(\s*\d+\s*\))?",
        r"::timestamp\s+with\s+time\s+zone",
        r"::time\s+without\s+time\s+zone",
        r"::double\s+precision",
        r"::[a-zA-Z_][a-zA-Z0-9_]*(?:\.[a-zA-Z_][a-zA-Z0-9_]*)*",
    ]
    out = sql
    for p in patterns:
        out = re.sub(p, "", out, flags=re.IGNORECASE)
    return out


def parse_enums_from_dump(sql: str) -> dict[str, list[str]]:
    """CREATE TYPE public.foo AS ENUM ('A', 'B')."""
    enums: dict[str, list[str]] = {}
    for m in re.finditer(
        r"CREATE TYPE\s+(?:public\.)?(\w+)\s+AS\s+ENUM\s*\((.*?)\)\s*;",
        sql,
        re.DOTALL | re.IGNORECASE,
    ):
        vals = re.findall(r"'([^']*)'", m.group(2))
        enums[m.group(1).lower()] = vals
    return enums


def normalize_type_for_dbml(
    sql_type: str,
    pg_enum_names: frozenset[str] | set[str] | None = None,
) -> str:
    t = sql_type.strip()
    t = re.sub(r"^public\.", "", t, flags=re.I)
    t = re.sub(r"^character\s+varying", "varchar", t, flags=re.I)
    t = re.sub(
        r"^timestamp\s+with\s+time\s+zone(\s|$)",
        "timestamptz ",
        t,
        flags=re.I,
    )
    t = re.sub(
        r"^timestamp\s+with\s+time\s+zone$",
        "timestamptz",
        t,
        flags=re.I,
    )
    t = re.sub(r"^time\s+without\s+time\s+zone$", "time", t, flags=re.I)
    t = re.sub(r"^double\s+precision$", "double", t, flags=re.I)
    t = t.strip()
    if pg_enum_names:
        first = t.split()[0] if t else ""
        if re.match(r"^[a-zA-Z_][a-zA-Z0-9_]*$", first) and first.lower() in pg_enum_names:
            return DBML_PG_ENUM_AS_TYPE
    return t


def parse_create_table_body(stmt: str) -> tuple[str, list[str]] | None:
    stmt = stmt.strip().rstrip(";")
    m = re.match(
        r"CREATE TABLE\s+(?:public\.)?(\w+)\s*\(\s*(.*)\s*\)\s*$",
        stmt,
        re.DOTALL | re.IGNORECASE,
    )
    if not m:
        return None
    table = m.group(1).lower()
    inner = m.group(2)
    lines: list[str] = []
    for raw in inner.splitlines():
        ln = raw.strip().rstrip(",")
        if not ln:
            continue
        ul = ln.upper()
        if ul.startswith(
            (
                "CONSTRAINT ",
                "PRIMARY KEY",
                "UNIQUE ",
                "FOREIGN KEY",
                "CHECK ",
            )
        ):
            continue
        if re.match(r"^\w+\s+", ln):
            lines.append(ln)
    return table, lines


def column_line_to_dbml(
    line: str,
    pg_enum_names: frozenset[str] | set[str] | None = None,
) -> str | None:
    m = re.match(r"^(\w+)\s+(.+)$", line)
    if not m:
        return None
    name, rest = m.group(1), m.group(2).strip()
    not_null = bool(re.search(r"\bNOT\s+NULL\b", rest, re.I))
    r = re.sub(r"\s+NOT\s+NULL\s*$", "", rest, flags=re.I)
    r = re.sub(r"\s+NULL\s*$", "", r, flags=re.I)
    default_m = re.search(r"\s+DEFAULT\s+", r, re.I)
    if default_m:
        r = r[: default_m.start()].strip()
    sql_type = r.strip()
    dbml_type = normalize_type_for_dbml(sql_type, pg_enum_names)
    attrs: list[str] = []
    if not_null:
        attrs.append("not null")
    attr = f" [{', '.join(attrs)}]" if attrs else ""
    return f"  {name} {dbml_type}{attr}"


def extract_pk_map(alters: list[str]) -> dict[str, str]:
    """table -> single pk column name."""
    pk: dict[str, str] = {}
    for stmt in alters:
        if "PRIMARY KEY" not in stmt:
            continue
        tm = re.search(r"ALTER TABLE ONLY\s+(?:public\.)?(\w+)", stmt, re.I)
        pm = re.search(r"PRIMARY KEY\s*\(([^)]+)\)", stmt, re.I)
        if not tm or not pm:
            continue
        cols = pm.group(1).strip()
        if "," not in cols:
            pk[tm.group(1).lower()] = cols.strip()
    return pk


def extract_fk_refs(alters: list[str]) -> list[tuple[str, str, str, str]]:
    """(from_table, from_col, to_table, to_col)"""
    refs: list[tuple[str, str, str, str]] = []
    for stmt in alters:
        if "FOREIGN KEY" not in stmt or "REFERENCES" not in stmt:
            continue
        tm = re.search(r"ALTER TABLE ONLY\s+(?:public\.)?(\w+)", stmt, re.I)
        fm = re.search(
            r"FOREIGN KEY\s*\((\w+)\)\s+REFERENCES\s+(?:public\.)?(\w+)\s*\((\w+)\)",
            stmt,
            re.I,
        )
        if tm and fm:
            refs.append(
                (
                    tm.group(1).lower(),
                    fm.group(1).lower(),
                    fm.group(2).lower(),
                    fm.group(3).lower(),
                )
            )
    return refs


def resolve_dbml_groups(kept_tables: set[str]) -> list[tuple[str, str, list[str]]]:
    """Thứ tự nhóm + bảng cho TableGroup; bảng không khai báo trong DBML_TABLE_GROUPS → nhóm other."""
    groups: list[tuple[str, str, list[str]]] = []
    for gid, color, names in DBML_TABLE_GROUPS:
        tabs = [t for t in names if t in kept_tables]
        if tabs:
            groups.append((gid, color, tabs))
    staff_tabs = sorted(kept_tables & STAFF_MODULE_TABLES)
    if staff_tabs:
        groups.append((DBML_STAFF_GROUP[0], DBML_STAFF_GROUP[1], staff_tabs))
    assigned: set[str] = set()
    for _, _, tabs in groups:
        assigned.update(tabs)
    orphans = sorted(kept_tables - assigned - SKIP_DBML_TABLES)
    if orphans:
        groups.append(("other", "#95A5A6", orphans))
    return groups


def format_table_dbml(
    stmt: str,
    pk_map: dict[str, str],
    pg_enum_names: frozenset[str] | set[str] | None = None,
) -> str:
    """Một khối Table { ... } từ CREATE TABLE."""
    parsed = parse_create_table_body(stmt)
    if not parsed:
        return ""
    table, col_lines = parsed
    if table in SKIP_DBML_TABLES:
        return ""
    pk_col = pk_map.get(table)
    lines_out = [f"Table {table} {{"]
    for cl in col_lines:
        dbml_col = column_line_to_dbml(cl, pg_enum_names)
        if not dbml_col:
            continue
        col_name = dbml_col.strip().split()[0]
        if pk_col and col_name == pk_col and "[pk" not in dbml_col:
            dbml_col = re.sub(r" \[not null\]$", "", dbml_col).rstrip() + " [pk]"
        lines_out.append(dbml_col)
    lines_out.append("}")
    return "\n".join(lines_out)


def format_dbml_document(
    header_lines: list[str],
    ordered_table_stmts: list[str],
    pk_map: dict[str, str],
    fk_refs: list[tuple[str, str, str, str]],
    table_groups: list[tuple[str, str, list[str]]] | None,
    pg_enum_names: frozenset[str],
) -> str:
    """Ghép Table (+ optional TableGroup) + Ref. Không khối Enum (báo cáo: enum PG → json)."""
    blocks: list[str] = list(header_lines)
    if blocks and blocks[-1] != "":
        blocks.append("")

    for stmt in ordered_table_stmts:
        blk = format_table_dbml(stmt, pk_map, pg_enum_names)
        if blk:
            blocks.append(blk)
            blocks.append("")

    if table_groups:
        for gid, color, tabs in table_groups:
            lines_tg = [f"TableGroup {gid} [color: {color}] {{"] + [f"  {t}" for t in tabs] + ["}"]
            blocks.append("\n".join(lines_tg))
            blocks.append("")

    for src_tbl, src_col, tgt_tbl, tgt_col in fk_refs:
        if src_tbl in SKIP_DBML_TABLES or tgt_tbl in SKIP_DBML_TABLES:
            continue
        blocks.append(f"Ref: {src_tbl}.{src_col} > {tgt_tbl}.{tgt_col}")

    return "\n".join(blocks).rstrip() + "\n"


def filter_fk_refs(
    fk_refs: list[tuple[str, str, str, str]],
    allowed_tables: set[str],
) -> list[tuple[str, str, str, str]]:
    out: list[tuple[str, str, str, str]] = []
    for src_tbl, src_col, tgt_tbl, tgt_col in fk_refs:
        if (
            src_tbl in SKIP_DBML_TABLES
            or tgt_tbl in SKIP_DBML_TABLES
            or src_tbl not in allowed_tables
            or tgt_tbl not in allowed_tables
        ):
            continue
        out.append((src_tbl, src_col, tgt_tbl, tgt_col))
    return out


def write_group_dbml_files(
    table_to_stmt: dict[str, str],
    groups: list[tuple[str, str, list[str]]],
    pk_map: dict[str, str],
    fk_refs: list[tuple[str, str, str, str]],
    pg_enum_names: frozenset[str],
) -> list[Path]:
    """Một file .dbml / nhóm — chỉ Ref nội bộ nhóm; import riêng trên dbdiagram.io."""
    OUT_DBML_GROUPS_DIR.mkdir(parents=True, exist_ok=True)
    for p in OUT_DBML_GROUPS_DIR.glob("*.dbml"):
        p.unlink()
    written: list[Path] = []
    for gid, color, tabs in groups:
        tab_order = [t for t in tabs if t in table_to_stmt]
        if not tab_order:
            continue
        subset_stmts = [table_to_stmt[t] for t in tab_order]
        tabset = set(tab_order)
        fk_sub = filter_fk_refs(fk_refs, tabset)
        header = [
            f"// Group: {gid} (color {color} on full diagram)",
            "// Import this file alone into https://dbdiagram.io — Refs only inside this group.",
            "// PG enums in DB → column type json in this file (report diagram only).",
            f"// Tables: {', '.join(tab_order)}",
        ]
        body = format_dbml_document(
            header,
            subset_stmts,
            pk_map,
            fk_sub,
            None,
            pg_enum_names,
        )
        path = OUT_DBML_GROUPS_DIR / f"{gid}.dbml"
        path.write_text(body, encoding="utf-8")
        written.append(path)
    return written


def build_dbml(
    create_stmts: list[str],
    alter_stmts: list[str],
    pg_enum_names: frozenset[str],
) -> str:
    pk_map = extract_pk_map(alter_stmts)
    fk_refs = extract_fk_refs(alter_stmts)

    kept_tables: set[str] = set()
    table_to_stmt: dict[str, str] = {}
    for stmt in create_stmts:
        p = parse_create_table_body(stmt)
        if p and p[0] not in SKIP_DBML_TABLES:
            kept_tables.add(p[0])
            table_to_stmt[p[0]] = stmt

    groups = resolve_dbml_groups(kept_tables)
    ordered_stmts: list[str] = []
    for _gid, _color, tabs in groups:
        for tname in tabs:
            if tname in table_to_stmt:
                ordered_stmts.append(table_to_stmt[tname])

    fk_kept = filter_fk_refs(fk_refs, kept_tables)
    header = [
        "// Generated by clean_sql.py — open in https://dbdiagram.io",
        "// Full ERD + TableGroup. Per-group files: docs/dbml/<group>.dbml",
        "// PG ENUM types omitted; columns use json here (diagram/report only, not DB DDL).",
        "// TableGroup: chỉnh trong DBML_TABLE_GROUPS.",
    ]
    return format_dbml_document(
        header,
        ordered_stmts,
        pk_map,
        fk_kept,
        groups,
        pg_enum_names,
    )


def main() -> None:
    include_staff = staff_module_enabled()

    with open(SCHEMA_SQL, "r", encoding="utf-8") as f:
        raw = f.read()

    enums_full = parse_enums_from_dump(raw)

    sql = re.sub(r"--.*", "", raw)
    statements = sql.split(";")
    cleaned: list[str] = []

    for stmt in statements:
        stmt_strip = stmt.strip()
        if not stmt_strip:
            continue
        if stmt_strip.startswith("CREATE TABLE"):
            if not should_keep_statement(stmt_strip, include_staff):
                continue
            cleaned.append(stmt_strip + ";")
        elif stmt_strip.startswith("ALTER TABLE") and (
            "FOREIGN KEY" in stmt_strip or "PRIMARY KEY" in stmt_strip
        ):
            if not should_keep_statement(stmt_strip, include_staff):
                continue
            if alter_references_omitted_table(stmt_strip, include_staff):
                continue
            cleaned.append(stmt_strip + ";")

    create_stmts = [s for s in cleaned if s.strip().upper().startswith("CREATE TABLE")]
    alter_stmts = [s for s in cleaned if s.strip().upper().startswith("ALTER TABLE")]

    final_sql = "\n\n".join(cleaned)
    final_sql = strip_pg_casts(final_sql)
    final_sql = re.sub(
        r"DEFAULT ARRAY\[\]", "DEFAULT '[]'", final_sql, flags=re.IGNORECASE
    )

    with open(OUT_SQL, "w", encoding="utf-8") as f:
        f.write(final_sql)

    pg_enum_names = frozenset(enums_full.keys())
    dbml = build_dbml(create_stmts, alter_stmts, pg_enum_names)
    with open(OUT_DBML, "w", encoding="utf-8") as f:
        f.write(dbml)

    pk_map = extract_pk_map(alter_stmts)
    fk_refs = extract_fk_refs(alter_stmts)
    table_to_stmt: dict[str, str] = {}
    kept_tables: set[str] = set()
    for stmt in create_stmts:
        p = parse_create_table_body(stmt)
        if p and p[0] not in SKIP_DBML_TABLES:
            kept_tables.add(p[0])
            table_to_stmt[p[0]] = stmt
    groups = resolve_dbml_groups(kept_tables)
    group_paths = write_group_dbml_files(
        table_to_stmt,
        groups,
        pk_map,
        fk_refs,
        pg_enum_names,
    )

    if full_schema_export():
        mode = "FULL (CLEAN_SQL_FULL) — all tables"
    elif include_staff:
        mode = "UI scope + staff tables"
    else:
        mode = "UI scope (erd-ui-scope.md; excludes hidden staff + non-UI tables)"
    print(f"Wrote {OUT_SQL} ({mode})")
    print(f"Wrote {OUT_DBML} for dbdiagram.io (DBML)")
    print(f"Wrote {len(group_paths)} group file(s) under {OUT_DBML_GROUPS_DIR}:")
    for gp in group_paths:
        print(f"  - {gp.relative_to(ROOT)}")
    print(f"  VITE_FEATURE_STAFF_MODULE={os.environ.get('VITE_FEATURE_STAFF_MODULE', '')!r}")
    print(f"  CLEAN_SQL_FULL={os.environ.get('CLEAN_SQL_FULL', '')!r}")


if __name__ == "__main__":
    main()
