"""
Acesso a registros de fundo de funil (contatos, reuniões, vendas e receita) no SQLite local.
"""
from datetime import date
from typing import Any, Dict, List, Optional
from services.db import standalone_connection


def add_record(payload: Dict[str, Any]) -> int:
    with standalone_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO funnel_records
              (record_date, lead_source, lead_name, contact_made,
               meeting_scheduled, sale_closed, sale_value, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload["record_date"],
                payload["lead_source"],
                payload.get("lead_name"),
                1 if payload.get("contact_made") else 0,
                1 if payload.get("meeting_scheduled") else 0,
                1 if payload.get("sale_closed") else 0,
                float(payload.get("sale_value") or 0),
                payload.get("notes"),
            ),
        )
        return cur.lastrowid


def update_record(record_id: int, payload: Dict[str, Any]) -> bool:
    fields = []
    values: List[Any] = []
    mapping = {
        "record_date": "record_date",
        "lead_source": "lead_source",
        "lead_name": "lead_name",
        "contact_made": "contact_made",
        "meeting_scheduled": "meeting_scheduled",
        "sale_closed": "sale_closed",
        "sale_value": "sale_value",
        "notes": "notes",
    }
    for k, col in mapping.items():
        if k in payload:
            v = payload[k]
            if k in {"contact_made", "meeting_scheduled", "sale_closed"}:
                v = 1 if v else 0
            elif k == "sale_value":
                v = float(v or 0)
            fields.append(f"{col} = ?")
            values.append(v)
    if not fields:
        return False
    values.append(record_id)
    with standalone_connection() as conn:
        cur = conn.execute(
            f"UPDATE funnel_records SET {', '.join(fields)} WHERE id = ?", values
        )
        return cur.rowcount > 0


def delete_record(record_id: int) -> bool:
    with standalone_connection() as conn:
        cur = conn.execute("DELETE FROM funnel_records WHERE id = ?", (record_id,))
        return cur.rowcount > 0


def list_records(
    start: Optional[date] = None,
    end: Optional[date] = None,
    search: Optional[str] = None,
    source: Optional[str] = None,
    limit: int = 200,
) -> List[Dict[str, Any]]:
    sql = "SELECT * FROM funnel_records WHERE 1=1"
    args: List[Any] = []
    if start:
        sql += " AND record_date >= ?"
        args.append(start.isoformat())
    if end:
        sql += " AND record_date <= ?"
        args.append(end.isoformat())
    if source:
        sql += " AND lead_source = ?"
        args.append(source)
    if search:
        sql += " AND (lead_name LIKE ? OR notes LIKE ?)"
        args += [f"%{search}%", f"%{search}%"]
    sql += " ORDER BY record_date DESC, id DESC LIMIT ?"
    args.append(limit)
    with standalone_connection() as conn:
        rows = conn.execute(sql, args).fetchall()
    return [dict(r) for r in rows]


def aggregate_bottom_funnel(start: date, end: date) -> Dict[str, Any]:
    with standalone_connection() as conn:
        row = conn.execute(
            """
            SELECT
              COUNT(*)                            AS total,
              COALESCE(SUM(contact_made), 0)      AS contacts,
              COALESCE(SUM(meeting_scheduled), 0) AS meetings,
              COALESCE(SUM(sale_closed), 0)       AS sales,
              COALESCE(SUM(CASE WHEN sale_closed = 1 THEN sale_value ELSE 0 END), 0) AS revenue
            FROM funnel_records
            WHERE record_date BETWEEN ? AND ?
            """,
            (start.isoformat(), end.isoformat()),
        ).fetchone()

    return {
        "total": int(row["total"] or 0),
        "contacts": int(row["contacts"] or 0),
        "meetings": int(row["meetings"] or 0),
        "sales": int(row["sales"] or 0),
        "revenue": round(float(row["revenue"] or 0.0), 2),
    }
