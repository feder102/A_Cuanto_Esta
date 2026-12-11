"""
Router principal de la API v1.
Agrupa todos los routers de endpoints.
"""
from fastapi import APIRouter

from app.api.v1.endpoints import analysis, economic, indec, portfolio, prices, products, push, supermarkets

api_router = APIRouter()
api_router.include_router(products.router, prefix="/products", tags=["products"])
api_router.include_router(push.router, prefix="/push", tags=["push"])
api_router.include_router(prices.router, tags=["prices"])
api_router.include_router(economic.router, prefix="/economic", tags=["economic"])
api_router.include_router(analysis.router, prefix="/analysis", tags=["analysis"])
api_router.include_router(indec.router, prefix="/indec", tags=["indec"])
api_router.include_router(supermarkets.router, tags=["supermarkets"])
api_router.include_router(portfolio.router, prefix="/portfolio", tags=["portfolio"])
