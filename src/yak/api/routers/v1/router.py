from __future__ import annotations

from fastapi import APIRouter

from yak.api.routers.v1.companies import router as companies_router
from yak.api.routers.v1.diseases import router as diseases_router
from yak.api.routers.v1.drug_tabs import router as drug_tabs_router
from yak.api.routers.v1.drugs import router as drugs_router
from yak.api.routers.v1.dur import router as dur_router
from yak.api.routers.v1.ident import router as ident_router
from yak.api.routers.v1.meta import router as meta_router
from yak.api.routers.v1.recalls import router as recalls_router
from yak.api.routers.v1.safety_letters import router as safety_letters_router
from yak.api.routers.v1.supply_admin import router as supply_admin_router
from yak.api.routers.v1.updates import router as updates_router
from yak.api.routers.v1.watchlist import router as watchlist_router

api_v1_router = APIRouter()
api_v1_router.include_router(meta_router)
api_v1_router.include_router(drugs_router)
api_v1_router.include_router(drug_tabs_router)
api_v1_router.include_router(ident_router)
api_v1_router.include_router(diseases_router)
api_v1_router.include_router(dur_router)
api_v1_router.include_router(recalls_router)
api_v1_router.include_router(safety_letters_router)
api_v1_router.include_router(supply_admin_router)
api_v1_router.include_router(updates_router)
api_v1_router.include_router(companies_router)
api_v1_router.include_router(watchlist_router)
