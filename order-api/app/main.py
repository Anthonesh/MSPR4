from __future__ import annotations

import logging
import os
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from sqlalchemy import text

from app.core.config import settings
from app.core.database import engine
from app.rabbitmq.config import rabbitmq
from app.db.init_db import init_db  # 👈 création des tables + seed

# --- Logging (comme Product/Customer) ---
try:
    from app.core.logging import setup_logging, access_log_middleware  # type: ignore
    setup_logging()
except Exception:
    logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)

# --- Métriques Prometheus ---
REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total des requêtes HTTP",
    ["method", "path", "status"],
)
REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "Latence des requêtes HTTP",
    ["method", "path"],
)

# --- Cycle de vie (startup/shutdown) ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Vérif connectivité DB
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("database connection OK")
    except Exception:
        logger.exception("database connectivity check failed")

    # Création des tables + seed si base vide
    try:
        init_db()
        logger.info("init_db() exécuté (tables garanties, seed si nécessaire)")
    except Exception:
        logger.exception("init_db() a échoué")

    # Connexion RabbitMQ
    try:
        await rabbitmq.connect()
        logger.info("rabbitmq connected")
    except Exception:
        logger.exception("rabbitmq connect failed; on continue sans MQ")

    yield

    # Arrêt RabbitMQ
    try:
        await rabbitmq.disconnect()
        logger.info("rabbitmq disconnected")
    except Exception:
        logger.exception("rabbitmq disconnect failed")

# --- Application FastAPI ---
app = FastAPI(
    title=settings.APP_TITLE,
    description=settings.APP_DESCRIPTION,
    version=settings.APP_VERSION,
    lifespan=lifespan,
    root_path=os.getenv("ROOT_PATH", ""),
    docs_url="/docs" if settings.ENV != "prod" else None,
    redoc_url="/redoc" if settings.ENV != "prod" else None,
    openapi_url="/openapi.json" if settings.ENV != "prod" else None,
)

# Access log tôt dans la chaîne
try:
    app.middleware("http")(access_log_middleware)  # type: ignore
except Exception:
    pass

# Middleware métriques
@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    start = time.time()
    response: Response = await call_next(request)
    duration = time.time() - start

    path = request.url.path
    # Normalisation pour limiter la cardinalité (ex: /orders/{id})
    if path.startswith("/orders/") and len(path.split("/")) == 3:
        path = "/orders/{id}"

    REQUEST_COUNT.labels(request.method, path, str(response.status_code)).inc()
    REQUEST_LATENCY.labels(request.method, path).observe(duration)
    return response

# --- CORS ---
allow_methods = (
    ["*"]
    if settings.CORS_ALLOW_METHODS == "*"
    else [m.strip() for m in settings.CORS_ALLOW_METHODS.split(",") if m.strip()]
)
allow_headers = (
    ["*"]
    if settings.CORS_ALLOW_HEADERS == "*"
    else [h.strip() for h in settings.CORS_ALLOW_HEADERS.split(",") if h.strip()]
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ALLOW_ORIGINS,
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
    allow_methods=allow_methods,
    allow_headers=allow_headers,
)

# --- Endpoints techniques ---
@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.get("/health", tags=["health"])
def health():
    return {"status": "ok"}

# --- Routes de l’API ---
from app.api.routes import router as order_router  # noqa: E402

# Le router a un prefix="/orders"
app.include_router(order_router)
