from __future__ import annotations

from fastapi import APIRouter

from yak.api.routers.v1.drug_tabs import router as drug_tabs_router
from yak.api.routers.v1.drugs import router as drugs_router
from yak.api.routers.v1.meta import router as meta_router

api_v1_router = APIRouter()
api_v1_router.include_router(meta_router)
api_v1_router.include_router(drugs_router)
api_v1_router.include_router(drug_tabs_router)
