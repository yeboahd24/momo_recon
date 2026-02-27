from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers.reconcile import router as reconcile_router

app = FastAPI(
    title="MoMo Reconciliation API",
    description="Reconcile MoMo transactions against sales records",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(reconcile_router)
