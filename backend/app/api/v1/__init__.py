from fastapi import APIRouter

from app.api.v1 import analyses, auth, files, payment, resources, sentences

v1_router = APIRouter()
v1_router.include_router(auth.router)
v1_router.include_router(resources.router)
v1_router.include_router(files.router)
v1_router.include_router(analyses.router)
v1_router.include_router(sentences.router)
v1_router.include_router(payment.router)
