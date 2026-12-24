-- Cache bruto de respostas das APIs (chaveado por endpoint + período)
CREATE TABLE IF NOT EXISTS api_cache (
    cache_key TEXT PRIMARY KEY,
    platform TEXT NOT NULL,
    payload TEXT NOT NULL,
    fetched_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_api_cache_fetched ON api_cache(fetched_at);

-- Registro de fundo de funil (contatos, reuniões, vendas fechadas e receita)
CREATE TABLE IF NOT EXISTS funnel_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    record_date TEXT NOT NULL,
    lead_source TEXT NOT NULL,
    lead_name TEXT,
    contact_made INTEGER NOT NULL DEFAULT 0,
    meeting_scheduled INTEGER NOT NULL DEFAULT 0,
    sale_closed INTEGER NOT NULL DEFAULT 0,
    sale_value REAL DEFAULT 0,
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_funnel_date ON funnel_records(record_date);
CREATE INDEX IF NOT EXISTS idx_funnel_source ON funnel_records(lead_source);

-- Snapshots históricos para comparativos semanais
CREATE TABLE IF NOT EXISTS daily_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    snapshot_date TEXT NOT NULL,
    platform TEXT NOT NULL,
    impressions INTEGER DEFAULT 0,
    clicks INTEGER DEFAULT 0,
    cost REAL DEFAULT 0,
    leads INTEGER DEFAULT 0,
    ctr REAL DEFAULT 0,
    cpl REAL DEFAULT 0,
    frequency REAL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(snapshot_date, platform)
);

CREATE INDEX IF NOT EXISTS idx_snapshot_date ON daily_snapshots(snapshot_date);
