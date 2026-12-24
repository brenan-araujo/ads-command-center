# Ads Command Center

> **Demo Sanitizada de Portfólio** — Cockpit executivo de tráfego pago (**Google Ads + Meta Ads**) construído em **Python 3 + Flask 3 + SQLite + Chart.js**, com **Modo Demo** ativado por padrão para rodar localmente em segundos com dados 100% fictícios.

---

## O Que Este Projeto Demonstra

- **Consolidação Multi-Canal:** Métricas combinadas de Google Ads e Meta Ads lado a lado (impressões, cliques, CTR, CPC, CPL, frequência e investimento).
- **Health Score Automático (0–100):** Nota ponderada de saúde da conta (CPL 50%, CTR 30%, Frequência 20%) com classificação `saudavel` / `atencao` / `critico`.
- **Funil Completo (Mídia → Vendas):** Cruza dados de campanha com registros de fundo de funil (contatos, reuniões, vendas e receita) armazenados em **SQLite** para calcular **ROAS real**.
- **Comparativo de Períodos & Alertas:** Variação percentual automática contra o período anterior e insights em linguagem natural.
- **Modo Demo Nativo (`DEMO_MODE=true`):** Provedor determinístico de dados fictícios (`services/mock_provider.py`) + seed automático (`seed_demo.py`). Basta preencher as credenciais no `.env` e definir `DEMO_MODE=false` para operar com as APIs reais.

```mermaid
flowchart LR
  G["Google Ads API / Mock"] --> C["Cache SQLite (TTL)"]
  M["Meta Graph API / Mock"] --> C
  F["Fundo de Funil (SQLite)"] --> A["Analytics Engine (Health Score + Insights)"]
  C --> A
  A --> API["Flask REST API (/api/*)"]
  API --> UI["Dashboard Web (Chart.js + Light/Dark)"]
```

---

## Como Rodar Localmente

```bash
# 1. Instalar dependências
pip install -r requirements.txt

# 2. Iniciar o servidor (DEMO_MODE=true por padrão — faz seed automático)
python app.py
```

Acesse: **`http://127.0.0.1:5000`**

---

## Testes Automatizados

```bash
python -m unittest discover -s tests -v
```

Testa carregamento da interface, `/api/overview`, `/api/campaigns`, CRUD completo de `/api/funnel` e cálculo do Health Score.

---

## Nota sobre Privacidade

Versão white-label sanitizada para portfólio público. Integrações internas (ERP/WhatsApp corporativo) foram removidas e substituídas por persistência local SQLite e dados fictícios.
