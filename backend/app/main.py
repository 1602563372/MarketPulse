import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import logs, prices, rules, watchlist
from app.core.config import settings
from app.db.database import init_database
from app.tasks.monitor_task import start_monitor_task


def ensure_runtime_paths() -> None:
    """启动时创建运行所需目录和 SQLite 数据库。"""
    settings.database_file.parent.mkdir(parents=True, exist_ok=True)
    settings.app_log_file.parent.mkdir(parents=True, exist_ok=True)
    init_database()


def setup_logging() -> None:
    """同时输出到控制台和 logs/app.log。"""
    settings.app_log_file.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(settings.app_log_file, encoding="utf-8"),
        ],
        force=True,
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    ensure_runtime_paths()
    logger = logging.getLogger(__name__)
    logger.info("服务启动: %s", settings.project_name)

    monitor_task = start_monitor_task(app)
    try:
        yield
    finally:
        monitor_task.cancel()
        try:
            await monitor_task
        except asyncio.CancelledError:
            logger.info("后台监控任务已优雅退出")


app = FastAPI(title=settings.project_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1):517[0-9]",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(rules.router)
app.include_router(prices.router)
app.include_router(logs.router)
app.include_router(watchlist.router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
