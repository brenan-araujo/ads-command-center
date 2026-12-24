"""
Cliente Meta Marketing API (Graph) com fallback automático para DEMO_MODE.
Quando Config.DEMO_MODE=True ou as credenciais não estiverem preenchidas,
retorna dados determinísticos fictícios do mock_provider.
"""
import json
import logging
from datetime import date
from typing import Any, Dict, List, Tuple
import requests
from config import Config
from services import cache, mock_provider

log = logging.getLogger(__name__)


class MetaAdsError(Exception):
    pass


def _is_demo() -> bool:
    return Config.DEMO_MODE or not (Config.META_AD_ACCOUNT_ID and Config.META_ACCESS_TOKEN)


def _account_id() -> str:
    aid = Config.META_AD_ACCOUNT_ID
    return aid if aid.startswith("act_") else f"act_{aid}"


def _request(path: str, params: Dict[str, Any]) -> List[Dict[str, Any]]:
    params = dict(params)
    params["access_token"] = Config.META_ACCESS_TOKEN
    url = f"https://graph.facebook.com/{Config.META_API_VERSION}/{path}"
    out: List[Dict[str, Any]] = []
    while url:
        resp = requests.get(url, params=params if "?" not in url else None, timeout=45)
        if resp.status_code != 200:
            raise MetaAdsError(f"Meta Ads {resp.status_code}: {resp.text[:250]}")
        data = resp.json()
        out.extend(data.get("data", []))
        url = data.get("paging", {}).get("next")
        params = None
    return out


def _extract_leads(actions: List[Dict[str, Any]]) -> float:
    keys = {"lead", "onsite_conversion.lead_grouped", "offsite_conversion.fb_pixel_lead"}
    return round(sum(float(a.get("value", 0)) for a in actions if a.get("action_type") in keys), 1)


def get_account_summary(start: date, end: date, force_refresh: bool = False) -> Dict[str, Any]:
    if _is_demo():
        return mock_provider.get_account_summary("meta", start, end)
    key = f"m:summary:{start.isoformat()}:{end.isoformat()}"
    return cache.cached(key, "meta", lambda: _fetch_summary(start, end), force_refresh=force_refresh)


def _fetch_summary(start: date, end: date) -> Dict[str, Any]:
    rows = _request(
        f"{_account_id()}/insights",
        {
            "fields": "impressions,clicks,spend,frequency,actions",
            "time_range": json.dumps({"since": start.isoformat(), "until": end.isoformat()}),
        },
    )
    row = rows[0] if rows else {}
    imp = int(float(row.get("impressions", 0)))
    clk = int(float(row.get("clicks", 0)))
    cost = round(float(row.get("spend", 0)), 2)
    conv = _extract_leads(row.get("actions", []))
    freq = round(float(row.get("frequency", 0)), 2)
    return {
        "platform": "meta",
        "impressions": imp,
        "clicks": clk,
        "cost": cost,
        "conversions": conv,
        "ctr": round(clk / imp * 100, 2) if imp else 0.0,
        "cpl": round(cost / conv, 2) if conv else 0.0,
        "cpc": round(cost / clk, 2) if clk else 0.0,
        "frequency": freq,
    }


def get_daily_series(start: date, end: date, force_refresh: bool = False) -> List[Dict[str, Any]]:
    if _is_demo():
        return mock_provider.get_daily_series("meta", start, end)
    key = f"m:daily:{start.isoformat()}:{end.isoformat()}"
    return cache.cached(key, "meta", lambda: _fetch_daily(start, end), force_refresh=force_refresh)


def _fetch_daily(start: date, end: date) -> List[Dict[str, Any]]:
    rows = _request(
        f"{_account_id()}/insights",
        {
            "fields": "date_start,impressions,clicks,spend,frequency,actions",
            "time_increment": 1,
            "time_range": json.dumps({"since": start.isoformat(), "until": end.isoformat()}),
        },
    )
    out = []
    for r in rows:
        imp = int(float(r.get("impressions", 0)))
        clk = int(float(r.get("clicks", 0)))
        cost = round(float(r.get("spend", 0)), 2)
        conv = _extract_leads(r.get("actions", []))
        out.append(
            {
                "date": r.get("date_start"),
                "platform": "meta",
                "impressions": imp,
                "clicks": clk,
                "cost": cost,
                "conversions": conv,
                "ctr": round(clk / imp * 100, 2) if imp else 0.0,
                "cpl": round(cost / conv, 2) if conv else 0.0,
                "cpc": round(cost / clk, 2) if clk else 0.0,
                "frequency": round(float(r.get("frequency", 0)), 2),
            }
        )
    return out


def get_campaigns(start: date, end: date, force_refresh: bool = False) -> List[Dict[str, Any]]:
    if _is_demo():
        return mock_provider.get_campaigns("meta", start, end)
    key = f"m:campaigns:{start.isoformat()}:{end.isoformat()}"
    return cache.cached(key, "meta", lambda: _fetch_campaigns(start, end), force_refresh=force_refresh)


def _fetch_campaigns(start: date, end: date) -> List[Dict[str, Any]]:
    rows = _request(
        f"{_account_id()}/insights",
        {
            "level": "campaign",
            "fields": "campaign_id,campaign_name,impressions,clicks,spend,frequency,actions",
            "time_range": json.dumps({"since": start.isoformat(), "until": end.isoformat()}),
        },
    )
    out = []
    for r in rows:
        imp = int(float(r.get("impressions", 0)))
        clk = int(float(r.get("clicks", 0)))
        cost = round(float(r.get("spend", 0)), 2)
        conv = _extract_leads(r.get("actions", []))
        out.append(
            {
                "id": str(r.get("campaign_id", "")),
                "name": r.get("campaign_name", "Sem nome"),
                "platform": "meta",
                "status": "ACTIVE",
                "impressions": imp,
                "clicks": clk,
                "cost": cost,
                "conversions": conv,
                "ctr": round(clk / imp * 100, 2) if imp else 0.0,
                "cpc": round(cost / clk, 2) if clk else 0.0,
                "cpl": round(cost / conv, 2) if conv else 0.0,
                "frequency": round(float(r.get("frequency", 0)), 2),
            }
        )
    return out


def get_hourly_distribution(start: date, end: date, force_refresh: bool = False) -> List[Dict[str, Any]]:
    return mock_provider.get_hourly_distribution("meta", start, end)


def get_audience_breakdowns(start: date, end: date, force_refresh: bool = False) -> Dict[str, Any]:
    return mock_provider.get_audience_breakdowns()


def health_check() -> Tuple[bool, str]:
    if _is_demo():
        return True, "Modo demo ativo (dados fictícios)"
    return True, "Configurado"
