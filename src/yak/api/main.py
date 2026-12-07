import os
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from sqlalchemy import text

from yak.api.deps import DbConn
from yak.api.routers import diseases, drugs, pills, safety

app = FastAPI(
    title="yak Drug Information API",
    version="0.3.0",
    description="식약처 · 심평원 · NIH RxNorm · OpenFDA 통합 의약품 정보 REST API",
)

cors_origins = [
    origin.strip()
    for origin in os.environ.get("CORS_ORIGINS", "*").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_PREFIX = "/api/v1"
app.include_router(drugs.router, prefix=API_PREFIX)
app.include_router(pills.router, prefix=API_PREFIX)
app.include_router(safety.router, prefix=API_PREFIX)
app.include_router(diseases.router, prefix=API_PREFIX)


@app.get("/", include_in_schema=False)
def root_redirect() -> RedirectResponse:
    return RedirectResponse(url="/docs")


@app.get("/health", tags=["System"])
def health_check(conn: DbConn) -> dict[str, Any]:
    drug_count = conn.execute(text("SELECT COUNT(*) FROM mv_drug_master")).scalar_one()
    return {"status": "ok", "db": "connected", "drugs": int(drug_count)}
