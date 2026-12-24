"""
Provedor determinístico de dados fictícios (Google Ads & Meta Ads) para modo demo.
Gera séries diárias, resumos, campanhas, distribuição horária e demografia
coerentes para qualquer intervalo de datas sem depender de credenciais externas.
"""
import hashlib
import random
from datetime import date, timedelta
from typing import Any, Dict, List


def _rng(seed_key: str) -> random.Random:
    digest = hashlib.sha256(seed_key.encode("utf-8")).hexdigest()
    return random.Random(int(digest[:12], 16))


def _iter_dates(start: date, end: date) -> List[date]:
    days = max(0, (end - start).days)
    return [start + timedelta(days=i) for i in range(days + 1)]


def get_daily_series(platform: str, start: date, end: date) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for d in _iter_dates(start, end):
        r = _rng(f"{platform}:{d.isoformat()}")
        weekday_boost = 1.18 if d.weekday() < 5 else 0.74
        if platform == "google":
            impressions = int(r.randint(2400, 3900) * weekday_boost)
            ctr = r.uniform(3.1, 4.8)
            clicks = max(1, int(impressions * ctr / 100))
            cpc = r.uniform(1.65, 2.85)
            cost = round(clicks * cpc, 2)
            conversions = round(clicks * r.uniform(0.065, 0.115), 1)
            frequency = 0.0
        else:
            impressions = int(r.randint(6800, 11500) * weekday_boost)
            ctr = r.uniform(1.4, 2.6)
            clicks = max(1, int(impressions * ctr / 100))
            cpc = r.uniform(0.75, 1.35)
            cost = round(clicks * cpc, 2)
            conversions = round(clicks * r.uniform(0.045, 0.085), 1)
            frequency = round(r.uniform(1.8, 3.1), 2)

        rows.append(
            {
                "date": d.isoformat(),
                "platform": platform,
                "impressions": impressions,
                "clicks": clicks,
                "cost": cost,
                "conversions": conversions,
                "ctr": round(clicks / impressions * 100, 2) if impressions else 0.0,
                "cpl": round(cost / conversions, 2) if conversions else 0.0,
                "cpc": round(cost / clicks, 2) if clicks else 0.0,
                "frequency": frequency,
            }
        )
    return rows


def get_account_summary(platform: str, start: date, end: date) -> Dict[str, Any]:
    series = get_daily_series(platform, start, end)
    impressions = sum(x["impressions"] for x in series)
    clicks = sum(x["clicks"] for x in series)
    cost = round(sum(x["cost"] for x in series), 2)
    conversions = round(sum(x["conversions"] for x in series), 1)
    freq_vals = [x["frequency"] for x in series if x["frequency"] > 0]
    frequency = round(sum(freq_vals) / len(freq_vals), 2) if freq_vals else 0.0

    return {
        "platform": platform,
        "impressions": impressions,
        "clicks": clicks,
        "cost": cost,
        "conversions": conversions,
        "ctr": round(clicks / impressions * 100, 2) if impressions else 0.0,
        "cpl": round(cost / conversions, 2) if conversions else 0.0,
        "cpc": round(cost / clicks, 2) if clicks else 0.0,
        "frequency": frequency,
    }


def get_campaigns(platform: str, start: date, end: date) -> List[Dict[str, Any]]:
    days = max(1, (end - start).days + 1)
    scale = days / 7.0

    if platform == "google":
        catalog = [
            ("g-101", "Search - Distribuição Food Service", "ENABLED", 1.0),
            ("g-102", "Search - Embalagens Atacado B2B", "ENABLED", 0.72),
            ("g-103", "Performance Max - Catálogo Corporativo", "ENABLED", 0.58),
            ("g-104", "Search - Linha Limpeza Profissional", "PAUSED", 0.18),
        ]
    else:
        catalog = [
            ("m-201", "Meta - Geração de Leads B2B", "ACTIVE", 1.0),
            ("m-202", "Meta - Remarketing Catálogo", "ACTIVE", 0.54),
            ("m-203", "Meta - Alcance Institucional Regional", "ACTIVE", 0.62),
            ("m-204", "Meta - Promoção Sazonal Atacado", "PAUSED", 0.21),
        ]

    out: List[Dict[str, Any]] = []
    for cid, name, status, weight in catalog:
        r = _rng(f"camp:{cid}:{start.isoformat()}:{end.isoformat()}")
        impressions = int(r.randint(6000, 14000) * scale * weight)
        ctr = r.uniform(2.3, 4.6) if platform == "google" else r.uniform(1.3, 2.7)
        clicks = max(1, int(impressions * ctr / 100))
        cpc = r.uniform(1.5, 2.7) if platform == "google" else r.uniform(0.7, 1.4)
        cost = round(clicks * cpc, 2)
        conversions = round(clicks * r.uniform(0.04, 0.11), 1)
        out.append(
            {
                "id": cid,
                "name": name,
                "platform": platform,
                "status": status,
                "impressions": impressions,
                "clicks": clicks,
                "cost": cost,
                "conversions": conversions,
                "ctr": round(clicks / impressions * 100, 2) if impressions else 0.0,
                "cpc": round(cost / clicks, 2) if clicks else 0.0,
                "cpl": round(cost / conversions, 2) if conversions else 0.0,
                "frequency": round(r.uniform(1.7, 3.3), 2) if platform == "meta" else 0.0,
            }
        )
    return out


def get_hourly_distribution(platform: str, start: date, end: date) -> List[Dict[str, Any]]:
    weights = [
        0.1, 0.08, 0.05, 0.05, 0.08, 0.2, 0.45, 0.9,
        1.4, 1.8, 2.0, 1.9, 1.5, 1.7, 1.9, 1.8,
        1.5, 1.2, 0.9, 0.7, 0.5, 0.35, 0.22, 0.14,
    ]
    r = _rng(f"hourly:{platform}:{start.isoformat()}:{end.isoformat()}")
    rows = []
    for hour, w in enumerate(weights):
        base = 22 if platform == "google" else 34
        clicks = max(0, int(base * w * r.uniform(0.8, 1.25)))
        conversions = round(clicks * r.uniform(0.04, 0.10), 1)
        rows.append({"hour": hour, "clicks": clicks, "conversions": conversions})
    return rows


def _with_pct(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    total = sum(float(x.get("cost") or 0.0) for x in items)
    return [
        {**x, "pct": round((float(x.get("cost") or 0.0) / total * 100), 1) if total > 0 else 0.0}
        for x in items
    ]


def get_audience_breakdowns() -> Dict[str, List[Dict[str, Any]]]:
    return {
        "age": _with_pct([
            {"label": "25-34", "impressions": 28400, "clicks": 620, "cost": 612.40, "conversions": 38},
            {"label": "35-44", "impressions": 36200, "clicks": 845, "cost": 798.10, "conversions": 57},
            {"label": "45-54", "impressions": 21900, "clicks": 470, "cost": 452.90, "conversions": 31},
            {"label": "55-64", "impressions": 8900, "clicks": 165, "cost": 181.20, "conversions": 9},
        ]),
        "gender": _with_pct([
            {"label": "Masculino", "impressions": 54300, "clicks": 1220, "cost": 1185.0, "conversions": 79},
            {"label": "Feminino", "impressions": 38600, "clicks": 840, "cost": 815.6, "conversions": 53},
            {"label": "Indefinido", "impressions": 2500, "clicks": 40, "cost": 44.0, "conversions": 3},
        ]),
        "platform": _with_pct([
            {"label": "Instagram", "impressions": 58100, "clicks": 1310, "cost": 1230.0, "conversions": 86},
            {"label": "Facebook", "impressions": 34200, "clicks": 740, "cost": 760.0, "conversions": 46},
            {"label": "Audience Network", "impressions": 3100, "clicks": 50, "cost": 54.6, "conversions": 3},
        ]),
        "device": _with_pct([
            {"label": "Mobile", "impressions": 76400, "clicks": 1680, "cost": 1590.0, "conversions": 102},
            {"label": "Desktop", "impressions": 19000, "clicks": 420, "cost": 454.6, "conversions": 33},
        ]),
        "region": _with_pct([
            {"label": "São Paulo", "impressions": 38200, "clicks": 880, "cost": 810.0, "conversions": 58},
            {"label": "Minas Gerais", "impressions": 24100, "clicks": 540, "cost": 525.0, "conversions": 34},
            {"label": "Goiás", "impressions": 19800, "clicks": 420, "cost": 430.0, "conversions": 26},
            {"label": "Distrito Federal", "impressions": 13300, "clicks": 260, "cost": 279.6, "conversions": 17},
        ]),
    }
