"""
Ads Command Center — entrypoint Flask.
Inicializa o schema SQLite, popula dados fictícios automaticamente quando
DEMO_MODE=true e o banco estiver vazio, e inicia o scheduler de cache.
"""
import atexit
import logging
from flask import Flask
from apscheduler.schedulers.background import BackgroundScheduler

from config import Config
from services.db import init_schema, close_db
from services import cache
from routes.api import api_bp
from routes.views import views_bp
from seed_demo import seed_demo_data

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("ads-command-center")


def _refresh_job():
    log.info("Scheduler: invalidando cache para revalidação.")
    cache.invalidate_all()


def create_app() -> Flask:
    app = Flask(__name__, static_folder="static", template_folder="templates")
    app.config["SECRET_KEY"] = Config.SECRET_KEY
    app.config["JSON_AS_ASCII"] = False

    app.register_blueprint(views_bp)
    app.register_blueprint(api_bp)
    app.teardown_appcontext(close_db)

    init_schema()
    if Config.DEMO_MODE:
        inserted = seed_demo_data(force=False)
        if inserted:
            log.info("DEMO_MODE ativo: %s registros fictícios criados no funil.", inserted)
    return app


def _start_scheduler():
    scheduler = BackgroundScheduler(daemon=True)
    scheduler.add_job(
        _refresh_job,
        "interval",
        hours=max(1, Config.CACHE_TTL_HOURS),
        id="cache_refresh",
        replace_existing=True,
    )
    scheduler.start()
    atexit.register(lambda: scheduler.shutdown(wait=False))
    return scheduler


app = create_app()

if __name__ == "__main__":
    _start_scheduler()
    log.info("Ads Command Center rodando em http://%s:%s (DEMO_MODE=%s)", Config.HOST, Config.PORT, Config.DEMO_MODE)
    app.run(host=Config.HOST, port=Config.PORT, debug=Config.DEBUG, use_reloader=False)
