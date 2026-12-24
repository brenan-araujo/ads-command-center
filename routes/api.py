"""
API JSON do Ads Command Center (totalmente desacoplada de ERP/WhatsApp internos).
"""
import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from typing import Tuple
from flask import Blueprint, jsonify, request

from config import Config
from services import google_ads, meta_ads, analytics, funnel, cache

api_bp = Blueprint("api", __name__, url_prefix="/api")
log = logging.getLogger(__name__)


def _parse_period() -> Tuple[date, date, str]:
    preset = request.args.get("preset", "7d")
    start_q = request.args.get("start")
    end_q = request.args.get("end")
    today = date.today()
    if start_q and end_q:
        try:
            start = datetime.strptime(start_q, "%Y-%m-%d").date()
            end = datetime.strptime(end_q, "%Y-%m-%d").date()
            return start, end, "custom"
        except ValueError:
            pass
    presets = {
        "today": (today, today),
        "yesterday": (today - timedelta(days=1), today - timedelta(days=1)),
        "7d": (today - timedelta(days=6), today),
        "15d": (today - timedelta(days=14), today),
        "30d": (today - timedelta(days=29), today),
    }
    start, end = presets.get(preset, presets["7d"])
    return start, end, preset


def _safe(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs), None
    except Exception as e:
        log.warning("API error %s: %s", fn.__name__, e)
        return None, str(e)


def _empty_summary(platform: str):
    return {
        "platform": platform,
        "impressions": 0,
        "clicks": 0,
        "cost": 0.0,
        "conversions": 0.0,
        "ctr": 0.0,
        "cpl": 0.0,
        "cpc": 0.0,
        "frequency": 0.0,
    }


@api_bp.get("/overview")
def overview():
    start, end, preset = _parse_period()
    force = request.args.get("refresh") == "1"
    prev_start, prev_end = analytics.previous_period(start, end)

    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {
            "g": ex.submit(_safe, google_ads.get_account_summary, start, end, force_refresh=force),
            "m": ex.submit(_safe, meta_ads.get_account_summary, start, end, force_refresh=force),
            "g_prev": ex.submit(_safe, google_ads.get_account_summary, prev_start, prev_end, force_refresh=force),
            "m_prev": ex.submit(_safe, meta_ads.get_account_summary, prev_start, prev_end, force_refresh=force),
        }
    g_summary, g_err = futs["g"].result()
    m_summary, m_err = futs["m"].result()
    g_prev, _ = futs["g_prev"].result()
    m_prev, _ = futs["m_prev"].result()

    g_summary = g_summary or _empty_summary("google")
    m_summary = m_summary or _empty_summary("meta")
    g_prev = g_prev or _empty_summary("google")
    m_prev = m_prev or _empty_summary("meta")

    combined = {
        "platform": "all",
        "impressions": g_summary["impressions"] + m_summary["impressions"],
        "clicks": g_summary["clicks"] + m_summary["clicks"],
        "cost": round(g_summary["cost"] + m_summary["cost"], 2),
        "conversions": round(g_summary["conversions"] + m_summary["conversions"], 2),
    }
    combined["ctr"] = round(combined["clicks"] / combined["impressions"] * 100, 2) if combined["impressions"] else 0
    combined["cpl"] = round(combined["cost"] / combined["conversions"], 2) if combined["conversions"] else 0
    combined["cpc"] = round(combined["cost"] / combined["clicks"], 2) if combined["clicks"] else 0
    combined["frequency"] = m_summary.get("frequency", 0)

    combined_prev = {
        "impressions": g_prev["impressions"] + m_prev["impressions"],
        "clicks": g_prev["clicks"] + m_prev["clicks"],
        "cost": g_prev["cost"] + m_prev["cost"],
        "conversions": g_prev["conversions"] + m_prev["conversions"],
    }
    combined_prev["ctr"] = (combined_prev["clicks"] / combined_prev["impressions"] * 100) if combined_prev["impressions"] else 0
    combined_prev["cpl"] = (combined_prev["cost"] / combined_prev["conversions"]) if combined_prev["conversions"] else 0

    health = analytics.compute_health_score(combined)
    comparison = analytics.build_comparison(combined, combined_prev)
    alerts = analytics.detect_alerts(g_summary, g_prev, "Google Ads") + analytics.detect_alerts(m_summary, m_prev, "Meta Ads")
    summary_sentence = analytics.build_summary_sentence(g_summary, m_summary)
    bottom = funnel.aggregate_bottom_funnel(start, end)
    funnel_data = analytics.build_funnel(start, end, combined["impressions"], combined["clicks"], combined["conversions"])

    return jsonify(
        {
            "demo_mode": Config.DEMO_MODE,
            "period": {
                "start": start.isoformat(),
                "end": end.isoformat(),
                "preset": preset,
                "previous_start": prev_start.isoformat(),
                "previous_end": prev_end.isoformat(),
            },
            "combined": combined,
            "combined_prev": combined_prev,
            "google": g_summary,
            "google_prev": g_prev,
            "meta": m_summary,
            "meta_prev": m_prev,
            "comparison": comparison,
            "health": health,
            "alerts": alerts,
            "summary_sentence": summary_sentence,
            "funnel": funnel_data,
            "bottom_funnel": bottom,
            "errors": {"google": g_err, "meta": m_err},
        }
    )


@api_bp.get("/channels")
def channels():
    start, end, _ = _parse_period()
    force = request.args.get("refresh") == "1"
    with ThreadPoolExecutor(max_workers=2) as ex:
        fg = ex.submit(_safe, google_ads.get_daily_series, start, end, force_refresh=force)
        fm = ex.submit(_safe, meta_ads.get_daily_series, start, end, force_refresh=force)
    g_daily, g_err = fg.result()
    m_daily, m_err = fm.result()
    return jsonify({"google": g_daily or [], "meta": m_daily or [], "errors": {"google": g_err, "meta": m_err}})


@api_bp.get("/timeseries")
def timeseries():
    return channels()


@api_bp.get("/campaigns")
def campaigns():
    start, end, _ = _parse_period()
    force = request.args.get("refresh") == "1"
    with ThreadPoolExecutor(max_workers=2) as ex:
        fg = ex.submit(_safe, google_ads.get_campaigns, start, end, force_refresh=force)
        fm = ex.submit(_safe, meta_ads.get_campaigns, start, end, force_refresh=force)
    g_camps, g_err = fg.result()
    m_camps, m_err = fm.result()
    return jsonify({"campaigns": (g_camps or []) + (m_camps or []), "errors": {"google": g_err, "meta": m_err}})


@api_bp.get("/insights")
def insights():
    start, end, _ = _parse_period()
    force = request.args.get("refresh") == "1"
    g_summary, _ = _safe(google_ads.get_account_summary, start, end, force_refresh=force)
    m_summary, _ = _safe(meta_ads.get_account_summary, start, end, force_refresh=force)
    g_camps, _ = _safe(google_ads.get_campaigns, start, end, force_refresh=force)
    m_camps, _ = _safe(meta_ads.get_campaigns, start, end, force_refresh=force)
    g_hourly, _ = _safe(google_ads.get_hourly_distribution, start, end, force_refresh=force)
    m_hourly, _ = _safe(meta_ads.get_hourly_distribution, start, end, force_refresh=force)
    bottom = funnel.aggregate_bottom_funnel(start, end)
    items = analytics.build_insights(
        g_summary or _empty_summary("google"),
        m_summary or _empty_summary("meta"),
        g_camps or [],
        m_camps or [],
        g_hourly or [],
        m_hourly or [],
        bottom,
    )
    return jsonify({"insights": items})


@api_bp.get("/audience")
def audience():
    start, end, _ = _parse_period()
    data, err = _safe(meta_ads.get_audience_breakdowns, start, end)
    data = data or {"age": [], "gender": [], "platform": [], "device": [], "region": []}
    return jsonify({**data, "error": err})


@api_bp.get("/funnel")
def get_funnel_root():
    start, end, _ = _parse_period()
    return jsonify({"records": funnel.list_records(start=start, end=end), "summary": funnel.aggregate_bottom_funnel(start, end)})


@api_bp.get("/funnel/records")
def list_funnel():
    search = request.args.get("q") or None
    source = request.args.get("source") or None
    start = request.args.get("start")
    end = request.args.get("end")
    s = datetime.strptime(start, "%Y-%m-%d").date() if start else None
    e = datetime.strptime(end, "%Y-%m-%d").date() if end else None
    return jsonify({"records": funnel.list_records(start=s, end=e, search=search, source=source)})


@api_bp.post("/funnel")
@api_bp.post("/funnel/records")
def create_funnel():
    data = request.get_json(force=True, silent=True) or {}
    if not data.get("record_date") or not data.get("lead_source"):
        return jsonify({"error": "record_date e lead_source são obrigatórios"}), 400
    rid = funnel.add_record(data)
    return jsonify({"id": rid}), 201


@api_bp.put("/funnel/records/<int:rid>")
def update_funnel(rid: int):
    data = request.get_json(force=True, silent=True) or {}
    if not funnel.update_record(rid, data):
        return jsonify({"error": "registro não encontrado"}), 404
    return jsonify({"ok": True})


@api_bp.delete("/funnel/<int:rid>")
@api_bp.delete("/funnel/records/<int:rid>")
def delete_funnel(rid: int):
    if not funnel.delete_record(rid):
        return jsonify({"error": "registro não encontrado"}), 404
    return jsonify({"ok": True})


@api_bp.post("/refresh")
def force_refresh():
    cache.invalidate_all()
    return jsonify({"ok": True, "message": "Cache invalidado."})


@api_bp.get("/status")
@api_bp.get("/health")
def health():
    g_ok, g_msg = google_ads.health_check()
    m_ok, m_msg = meta_ads.health_check()
    return jsonify(
        {
            "demo_mode": Config.DEMO_MODE,
            "google_ads": {"ok": g_ok, "detail": g_msg},
            "meta_ads": {"ok": m_ok, "detail": m_msg},
        }
    )
