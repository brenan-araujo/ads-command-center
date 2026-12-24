"""
Camada de analytics derivada — health score, comparativos, funil e insights
em linguagem natural. Recebe agregados das duas plataformas.
"""
from datetime import date, timedelta
from typing import Any, Dict, List, Tuple

from services import funnel


# ---------- Health score ----------

# Benchmarks (ajustáveis): valores de referência para um anunciante PME no Brasil.
BENCHMARKS = {
    "ctr_good": 2.5,        # CTR ≥ 2.5% é excelente
    "ctr_ok": 1.0,          # CTR ≥ 1.0% é aceitável
    "cpl_good": 25.0,       # CPL ≤ R$25 é excelente para B2B PME
    "cpl_ok": 60.0,         # CPL ≤ R$60 é aceitável
    "freq_warn": 3.5,       # frequência > 3.5 começa a saturar (Meta)
    "freq_max": 5.0,
}


def _score_ctr(ctr: float) -> float:
    if ctr <= 0:
        return 0
    if ctr >= BENCHMARKS["ctr_good"]:
        return 100
    if ctr >= BENCHMARKS["ctr_ok"]:
        return 60 + (ctr - BENCHMARKS["ctr_ok"]) * (40 / (BENCHMARKS["ctr_good"] - BENCHMARKS["ctr_ok"]))
    return ctr * (60 / BENCHMARKS["ctr_ok"])


def _score_cpl(cpl: float) -> float:
    if cpl <= 0:
        return 30  # sem leads, mas não zero
    if cpl <= BENCHMARKS["cpl_good"]:
        return 100
    if cpl <= BENCHMARKS["cpl_ok"]:
        return 100 - (cpl - BENCHMARKS["cpl_good"]) * (40 / (BENCHMARKS["cpl_ok"] - BENCHMARKS["cpl_good"]))
    excess = cpl - BENCHMARKS["cpl_ok"]
    return max(0, 60 - excess * 1.5)


def _score_frequency(freq: float) -> float:
    if freq <= 0:
        return 80  # sem dados de freq (Google) — neutro alto
    if freq <= BENCHMARKS["freq_warn"]:
        return 100
    if freq >= BENCHMARKS["freq_max"]:
        return 30
    return 100 - (freq - BENCHMARKS["freq_warn"]) * (70 / (BENCHMARKS["freq_max"] - BENCHMARKS["freq_warn"]))


def compute_health_score(summary: Dict[str, Any]) -> Dict[str, Any]:
    ctr = summary.get("ctr", 0) or 0
    cpl = summary.get("cpl", 0) or 0
    freq = summary.get("frequency", 0) or 0
    s_ctr = _score_ctr(ctr)
    s_cpl = _score_cpl(cpl)
    s_freq = _score_frequency(freq)
    # Pesos: CPL é o que mais importa (50%), CTR (30%), Frequência (20%)
    score = round(s_cpl * 0.5 + s_ctr * 0.3 + s_freq * 0.2)
    score = max(0, min(100, score))
    if score >= 75:
        status = "saudavel"
    elif score >= 50:
        status = "atencao"
    else:
        status = "critico"
    return {
        "score": score,
        "status": status,
        "components": {
            "ctr": round(s_ctr),
            "cpl": round(s_cpl),
            "frequency": round(s_freq),
        },
    }


# ---------- Comparativo de períodos ----------

def previous_period(start: date, end: date) -> Tuple[date, date]:
    days = (end - start).days + 1
    prev_end = start - timedelta(days=1)
    prev_start = prev_end - timedelta(days=days - 1)
    return prev_start, prev_end


def pct_change(current: float, previous: float) -> float:
    if previous == 0:
        return 0.0 if current == 0 else 100.0
    return round((current - previous) / previous * 100, 1)


def build_comparison(curr: Dict[str, Any], prev: Dict[str, Any]) -> Dict[str, float]:
    keys = ["impressions", "clicks", "cost", "conversions", "ctr", "cpl"]
    return {k: pct_change(curr.get(k, 0) or 0, prev.get(k, 0) or 0) for k in keys}


# ---------- Funil completo ----------

def build_funnel(start: date, end: date, total_impressions: int, total_clicks: int, total_leads: float) -> Dict[str, Any]:
    """
    Combina dados de mídia (impressões/cliques/leads) com registros manuais
    de fundo de funil (contatos/reuniões/vendas).
    """
    bottom = funnel.aggregate_bottom_funnel(start, end)
    contacts = bottom["contacts"]
    meetings = bottom["meetings"]
    sales = bottom["sales"]
    revenue = bottom["revenue"]

    leads_int = round(total_leads or 0)

    def rate(num: float, den: float) -> float:
        if not den:
            return 0.0
        return round(num / den * 100, 1)

    stages = [
        {"key": "impressions", "label": "Impressões", "value": total_impressions, "rate_from_prev": None},
        {"key": "clicks", "label": "Cliques", "value": total_clicks, "rate_from_prev": rate(total_clicks, total_impressions)},
        {"key": "leads", "label": "Leads", "value": leads_int, "rate_from_prev": rate(leads_int, total_clicks)},
        {"key": "contacts", "label": "Contatos", "value": contacts, "rate_from_prev": rate(contacts, leads_int)},
        {"key": "meetings", "label": "Reuniões", "value": meetings, "rate_from_prev": rate(meetings, contacts)},
        {"key": "sales", "label": "Vendas", "value": sales, "rate_from_prev": rate(sales, meetings)},
    ]

    # gargalo = etapa cuja taxa de conversão é a menor (ignora None)
    valid = [s for s in stages if s["rate_from_prev"] is not None and s["value"] > 0]
    bottleneck = None
    if valid:
        bottleneck = min(valid, key=lambda s: s["rate_from_prev"])["key"]

    return {
        "stages": stages,
        "bottleneck": bottleneck,
        "revenue": revenue,
    }


# ---------- Alertas ----------

def detect_alerts(curr: Dict[str, Any], prev: Dict[str, Any], platform_label: str) -> List[Dict[str, Any]]:
    alerts: List[Dict[str, Any]] = []
    cpl_change = pct_change(curr.get("cpl", 0) or 0, prev.get("cpl", 0) or 0)
    ctr_change = pct_change(curr.get("ctr", 0) or 0, prev.get("ctr", 0) or 0)
    freq = curr.get("frequency", 0) or 0
    cost_change = pct_change(curr.get("cost", 0) or 0, prev.get("cost", 0) or 0)

    if cpl_change >= 20 and (curr.get("cpl", 0) or 0) > 0:
        alerts.append(
            {
                "level": "danger",
                "title": f"CPL subiu em {platform_label}",
                "message": f"CPL aumentou {cpl_change:.0f}% vs período anterior — investigue criativos e segmentação.",
            }
        )
    if ctr_change <= -20 and (prev.get("ctr", 0) or 0) > 0:
        alerts.append(
            {
                "level": "warning",
                "title": f"CTR caindo em {platform_label}",
                "message": f"CTR caiu {abs(ctr_change):.0f}%. Possível fadiga criativa.",
            }
        )
    if freq >= BENCHMARKS["freq_max"]:
        alerts.append(
            {
                "level": "warning",
                "title": f"Frequência alta em {platform_label}",
                "message": f"Frequência de {freq:.1f}× indica saturação de público — considere expandir ou trocar criativos.",
            }
        )
    if cost_change >= 50:
        alerts.append(
            {
                "level": "info",
                "title": f"Investimento subiu em {platform_label}",
                "message": f"Gasto cresceu {cost_change:.0f}% vs período anterior.",
            }
        )
    return alerts


# ---------- Insights em linguagem natural ----------

def _fmt_money(v: float) -> str:
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _fmt_int(v: int) -> str:
    return f"{int(v):,}".replace(",", ".")


def build_summary_sentence(google: Dict[str, Any], meta: Dict[str, Any]) -> str:
    total_cost = (google.get("cost", 0) or 0) + (meta.get("cost", 0) or 0)
    total_leads = (google.get("conversions", 0) or 0) + (meta.get("conversions", 0) or 0)
    if total_cost == 0:
        return "Nenhum investimento detectado no período selecionado."
    parts = [
        f"Você investiu {_fmt_money(total_cost)}",
        f"e gerou {int(total_leads)} leads."
        if total_leads
        else "e ainda não há leads computados.",
    ]
    g_cpl = google.get("cpl", 0) or 0
    m_cpl = meta.get("cpl", 0) or 0
    if g_cpl and m_cpl:
        if g_cpl < m_cpl:
            diff = (m_cpl - g_cpl) / m_cpl * 100
            parts.append(
                f"Google Ads lidera com CPL {diff:.0f}% menor que Meta ({_fmt_money(g_cpl)} vs {_fmt_money(m_cpl)})."
            )
        else:
            diff = (g_cpl - m_cpl) / g_cpl * 100
            parts.append(
                f"Meta Ads lidera com CPL {diff:.0f}% menor que Google ({_fmt_money(m_cpl)} vs {_fmt_money(g_cpl)})."
            )
    elif g_cpl:
        parts.append(f"CPL do Google Ads: {_fmt_money(g_cpl)}.")
    elif m_cpl:
        parts.append(f"CPL do Meta Ads: {_fmt_money(m_cpl)}.")
    return " ".join(parts)


def build_insights(
    google_summary: Dict[str, Any],
    meta_summary: Dict[str, Any],
    google_campaigns: List[Dict[str, Any]],
    meta_campaigns: List[Dict[str, Any]],
    google_hourly: List[Dict[str, Any]],
    meta_hourly: List[Dict[str, Any]],
    bottom_funnel: Dict[str, Any],
) -> List[Dict[str, Any]]:
    insights: List[Dict[str, Any]] = []

    # 1) melhor campanha por CPL
    all_campaigns = [c for c in (google_campaigns + meta_campaigns) if (c.get("conversions") or 0) > 0]
    if all_campaigns:
        best = min(all_campaigns, key=lambda c: c["cpl"])
        insights.append(
            {
                "icon": "trophy",
                "title": "Melhor CPL do período",
                "body": f'A campanha "{best["name"]}" ({best["platform"].title()}) entrega leads a {_fmt_money(best["cpl"])}, '
                f"o menor custo por lead da operação.",
            }
        )

    # 2) campanha que mais gasta sem converter
    no_conv = [c for c in (google_campaigns + meta_campaigns) if (c.get("cost", 0) or 0) > 50 and (c.get("conversions") or 0) == 0]
    if no_conv:
        worst = max(no_conv, key=lambda c: c["cost"])
        insights.append(
            {
                "icon": "alert",
                "title": "Investimento sem retorno",
                "body": f'"{worst["name"]}" ({worst["platform"].title()}) consumiu {_fmt_money(worst["cost"])} '
                f"e ainda não gerou conversões — revise oferta ou pause.",
            }
        )

    # 3) hora do dia com mais cliques (combina google + meta)
    hour_clicks: Dict[int, int] = {}
    for h in google_hourly + meta_hourly:
        try:
            hr = int(h.get("hour", 0))
        except Exception:
            hr = 0
        hour_clicks[hr] = hour_clicks.get(hr, 0) + int(h.get("clicks", 0))
    if hour_clicks:
        peak_hour = max(hour_clicks, key=hour_clicks.get)
        if hour_clicks[peak_hour] > 0:
            insights.append(
                {
                    "icon": "clock",
                    "title": "Horário de maior engajamento",
                    "body": f"Entre {peak_hour:02d}h e {peak_hour+1:02d}h sua audiência clica mais "
                    f"({_fmt_int(hour_clicks[peak_hour])} cliques no período). Considere intensificar lances nesse horário.",
                }
            )

    # 4) qual canal converte mais no fundo do funil
    g_cpl = google_summary.get("cpl", 0) or 0
    m_cpl = meta_summary.get("cpl", 0) or 0
    if g_cpl and m_cpl:
        winner = ("Google Ads", g_cpl) if g_cpl < m_cpl else ("Meta Ads", m_cpl)
        loser = ("Meta Ads", m_cpl) if winner[0] == "Google Ads" else ("Google Ads", g_cpl)
        diff = abs(g_cpl - m_cpl) / max(g_cpl, m_cpl) * 100
        insights.append(
            {
                "icon": "trending",
                "title": "Canal mais eficiente",
                "body": f"{winner[0]} está {diff:.0f}% mais barato em CPL que {loser[0]}. "
                f"Sugestão: realocar parte do orçamento de {loser[0]} para {winner[0]} e medir nos próximos 7 dias.",
            }
        )

    # 5) taxa de fechamento real
    sales = bottom_funnel.get("sales", 0)
    meetings = bottom_funnel.get("meetings", 0)
    revenue = bottom_funnel.get("revenue", 0)
    if meetings:
        close_rate = sales / meetings * 100 if meetings else 0
        insights.append(
            {
                "icon": "chart",
                "title": "Taxa de fechamento (reuniões → vendas)",
                "body": f"{close_rate:.1f}% das reuniões viraram venda. "
                f"Receita registrada manualmente: {_fmt_money(revenue)}.",
            }
        )

    # 6) sugestão de orçamento
    total_cost = (google_summary.get("cost", 0) or 0) + (meta_summary.get("cost", 0) or 0)
    if total_cost > 0 and g_cpl and m_cpl:
        winner = "Google Ads" if g_cpl < m_cpl else "Meta Ads"
        insights.append(
            {
                "icon": "lightbulb",
                "title": "Sugestão de orçamento",
                "body": f"Mover 15-20% do orçamento para {winner} no próximo ciclo pode reduzir o CPL combinado. "
                "Acompanhe semanalmente para validar o efeito.",
            }
        )

    return insights
