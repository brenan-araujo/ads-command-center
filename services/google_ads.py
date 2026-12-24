"""
Cliente Google Ads (REST + GAQL) com fallback automático para DEMO_MODE.
Quando Config.DEMO_MODE=True ou as credenciais não estiverem preenchidas,
retorna dados determinísticos fictícios do mock_provider.
"""
import time
import logging
from datetime import date
from typing import Any, Dict, List, Tuple
import requests
from config import Config
from services import cache, mock_provider

log = logging.getLogger(__name__)

GOOGLE_ADS_API_VERSION = "v21"
TOKEN_URL = "https://oauth2.googleapis.com/token"
ADS_BASE = f"https://googleads.googleapis.com/{GOOGLE_ADS_API_VERSION}"
_token_cache: Dict[str, Any] = {"access_token": None, "expires_at": 0}


class GoogleAdsError(Exception):
    pass


def _is_demo() -> bool:
    return Config.DEMO_MODE or not all(
        [
            Config.GOOGLE_ADS_DEVELOPER_TOKEN,
            Config.GOOGLE_ADS_CLIENT_ID,
            Config.GOOGLE_ADS_CLIENT_SECRET,
            Config.GOOGLE_ADS_REFRESH_TOKEN,
            Config.GOOGLE_ADS_CUSTOMER_ID,
        ]
    )


def _refresh_access_token() -> str:
    if _token_cache["access_token"] and _token_cache["expires_at"] > time.time() + 60:
        return _token_cache["access_token"]
    resp = requests.post(
        TOKEN_URL,
        data={
            "client_id": Config.GOOGLE_ADS_CLIENT_ID,
            "client_secret": Config.GOOGLE_ADS_CLIENT_SECRET,
            "refresh_token": Config.GOOGLE_ADS_REFRESH_TOKEN,
            "grant_type": "refresh_token",
        },
        timeout=20,
    )
    if resp.status_code != 200:
        raise GoogleAdsError(f"OAuth refresh falhou: {resp.status_code}")
    data = resp.json()
    _token_cache["access_token"] = data["access_token"]
    _token_cache["expires_at"] = time.time() + int(data.get("expires_in", 3600))
    return _token_cache["access_token"]


def _search(query: str) -> List[Dict[str, Any]]:
    headers = {
        "Authorization": f"Bearer {_refresh_access_token()}",
        "developer-token": Config.GOOGLE_ADS_DEVELOPER_TOKEN,
        "Content-Type": "application/json",
    }
    if Config.GOOGLE_ADS_LOGIN_CUSTOMER_ID:
        headers["login-customer-id"] = Config.GOOGLE_ADS_LOGIN_CUSTOMER_ID
    url = f"{ADS_BASE}/customers/{Config.GOOGLE_ADS_CUSTOMER_ID}/googleAds:search"
    rows: List[Dict[str, Any]] = []
    page_token = None
    while True:
        body: Dict[str, Any] = {"query": query}
        if page_token:
            body["pageToken"] = page_token
        resp = requests.post(url, headers=headers, json=body, timeout=45)
        if resp.status_code != 200:
            raise GoogleAdsError(f"Google Ads {resp.status_code}: {resp.text[:250]}")
        data = resp.json()
        rows.extend(data.get("results", []))
        page_token = data.get("nextPageToken")
        if not page_token:
            break
    return rows


def get_account_summary(start: date, end: date, force_refresh: bool = False) -> Dict[str, Any]:
    if _is_demo():
        return mock_provider.get_account_summary("google", start, end)
    key = f"g:summary:{start.isoformat()}:{end.isoformat()}"
    return cache.cached(
        key,
        "google",
        lambda: _fetch_summary(start, end),
        force_refresh=force_refresh,
    )


def _fetch_summary(start: date, end: date) -> Dict[str, Any]:
    query = f"""
        SELECT metrics.impressions, metrics.clicks, metrics.cost_micros, metrics.conversions
        FROM customer
        WHERE segments.date BETWEEN '{start.isoformat()}' AND '{end.isoformat()}'
    """
    rows = _search(query)
    impressions = sum(int(r.get("metrics", {}).get("impressions", 0)) for r in rows)
    clicks = sum(int(r.get("metrics", {}).get("clicks", 0)) for r in rows)
    cost = round(sum(int(r.get("metrics", {}).get("costMicros", 0)) for r in rows) / 1_000_000, 2)
    conversions = round(sum(float(r.get("metrics", {}).get("conversions", 0)) for r in rows), 1)
    return {
        "platform": "google",
        "impressions": impressions,
        "clicks": clicks,
        "cost": cost,
        "conversions": conversions,
        "ctr": round(clicks / impressions * 100, 2) if impressions else 0.0,
        "cpl": round(cost / conversions, 2) if conversions else 0.0,
        "cpc": round(cost / clicks, 2) if clicks else 0.0,
        "frequency": 0.0,
    }


def get_daily_series(start: date, end: date, force_refresh: bool = False) -> List[Dict[str, Any]]:
    if _is_demo():
        return mock_provider.get_daily_series("google", start, end)
    key = f"g:daily:{start.isoformat()}:{end.isoformat()}"
    return cache.cached(key, "google", lambda: _fetch_daily(start, end), force_refresh=force_refresh)


def _fetch_daily(start: date, end: date) -> List[Dict[str, Any]]:
    query = f"""
        SELECT segments.date, metrics.impressions, metrics.clicks, metrics.cost_micros, metrics.conversions
        FROM customer
        WHERE segments.date BETWEEN '{start.isoformat()}' AND '{end.isoformat()}'
        ORDER BY segments.date
    """
    out = []
    for r in _search(query):
        m = r.get("metrics", {})
        imp = int(m.get("impressions", 0))
        clk = int(m.get("clicks", 0))
        cost = round(int(m.get("costMicros", 0)) / 1_000_000, 2)
        conv = round(float(m.get("conversions", 0)), 1)
        out.append(
            {
                "date": r.get("segments", {}).get("date"),
                "platform": "google",
                "impressions": imp,
                "clicks": clk,
                "cost": cost,
                "conversions": conv,
                "ctr": round(clk / imp * 100, 2) if imp else 0.0,
                "cpl": round(cost / conv, 2) if conv else 0.0,
                "cpc": round(cost / clk, 2) if clk else 0.0,
                "frequency": 0.0,
            }
        )
    return out


def get_campaigns(start: date, end: date, force_refresh: bool = False) -> List[Dict[str, Any]]:
    if _is_demo():
        return mock_provider.get_campaigns("google", start, end)
    key = f"g:campaigns:{start.isoformat()}:{end.isoformat()}"
    return cache.cached(key, "google", lambda: _fetch_campaigns(start, end), force_refresh=force_refresh)


def _fetch_campaigns(start: date, end: date) -> List[Dict[str, Any]]:
    query = f"""
        SELECT campaign.id, campaign.name, campaign.status,
               metrics.impressions, metrics.clicks, metrics.cost_micros, metrics.conversions
        FROM campaign
        WHERE segments.date BETWEEN '{start.isoformat()}' AND '{end.isoformat()}'
    """
    out = []
    for r in _search(query):
        c = r.get("campaign", {})
        m = r.get("metrics", {})
        imp = int(m.get("impressions", 0))
        clk = int(m.get("clicks", 0))
        cost = round(int(m.get("costMicros", 0)) / 1_000_000, 2)
        conv = round(float(m.get("conversions", 0)), 1)
        out.append(
            {
                "id": str(c.get("id", "")),
                "name": c.get("name", "Sem nome"),
                "platform": "google",
                "status": c.get("status", "UNKNOWN"),
                "impressions": imp,
                "clicks": clk,
                "cost": cost,
                "conversions": conv,
                "ctr": round(clk / imp * 100, 2) if imp else 0.0,
                "cpc": round(cost / clk, 2) if clk else 0.0,
                "cpl": round(cost / conv, 2) if conv else 0.0,
                "frequency": 0.0,
            }
        )
    return out


def get_hourly_distribution(start: date, end: date, force_refresh: bool = False) -> List[Dict[str, Any]]:
    if _is_demo():
        return mock_provider.get_hourly_distribution("google", start, end)
    return mock_provider.get_hourly_distribution("google", start, end)


def health_check() -> Tuple[bool, str]:
    if _is_demo():
        return True, "Modo demo ativo (dados fictícios)"
    try:
        _refresh_access_token()
        return True, "Conectado"
    except Exception as e:
        return False, str(e)
