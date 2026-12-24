"""
Seed de demonstração — popula data/dashboard.db com 25 registros fictícios
de fundo de funil (contatos, reuniões, vendas e receita) nos últimos 30 dias.
"""
import random
from datetime import date, timedelta
from services.db import init_schema, standalone_connection

FICTITIOUS_LEADS = [
    ("Padaria Horizonte", "google"),
    ("Bistrô Central", "meta"),
    ("Hotel Solar", "google"),
    ("Mercado São Lucas", "meta"),
    ("Confeitaria Dulce", "google"),
    ("Restaurante Verde Folha", "meta"),
    ("Café do Parque", "google"),
    ("Cantina Bella Vista", "meta"),
    ("Empório da Serra", "google"),
    ("Lanchonete Expressa", "meta"),
]


def seed_demo_data(force: bool = False) -> int:
    init_schema()
    with standalone_connection() as conn:
        count = conn.execute("SELECT COUNT(*) FROM funnel_records").fetchone()[0]
        if count > 0 and not force:
            return 0
        if force:
            conn.execute("DELETE FROM funnel_records")

        rng = random.Random(42)
        today = date.today()
        inserted = 0
        for i in range(25):
            name, source = FICTITIOUS_LEADS[i % len(FICTITIOUS_LEADS)]
            rec_date = (today - timedelta(days=rng.randint(0, 29))).isoformat()
            contact_made = 1 if rng.random() < 0.85 else 0
            meeting_scheduled = 1 if (contact_made and rng.random() < 0.55) else 0
            sale_closed = 1 if (meeting_scheduled and rng.random() < 0.50) else 0
            sale_value = round(rng.uniform(1800, 9500), 2) if sale_closed else 0.0
            conn.execute(
                """
                INSERT INTO funnel_records
                  (record_date, lead_source, lead_name, contact_made,
                   meeting_scheduled, sale_closed, sale_value, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rec_date,
                    source,
                    f"{name} #{i + 1}",
                    contact_made,
                    meeting_scheduled,
                    sale_closed,
                    sale_value,
                    "Registro fictício gerado para demonstração do funil e ROAS real.",
                ),
            )
            inserted += 1
        return inserted


if __name__ == "__main__":
    total = seed_demo_data(force=True)
    print(f"Seed concluído: {total} registros fictícios inseridos em data/dashboard.db.")
