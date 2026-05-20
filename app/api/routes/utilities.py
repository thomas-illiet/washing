"""Utility routes for product metadata and operational helpers."""

import json
from pathlib import Path

from fastapi import APIRouter, HTTPException, status
from pydantic import ValidationError

from internal.contracts.http.resources import ProductVersionRead, ResourcePricesRead
from internal.infra.config.settings import get_settings


PRODUCT_VERSION_UNAVAILABLE_DETAIL = "product version metadata unavailable"
VERSION_FILE = Path(__file__).resolve().parents[3] / "version.json"

router = APIRouter(prefix="/utilities", tags=["Utilities"])


@router.get("/version", response_model=ProductVersionRead)
def product_version() -> ProductVersionRead:
    """Return the product version metadata generated at build time."""
    try:
        with VERSION_FILE.open("rb") as version_file:
            payload = json.load(version_file)
        return ProductVersionRead.model_validate(payload)
    except (OSError, json.JSONDecodeError, TypeError, ValidationError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=PRODUCT_VERSION_UNAVAILABLE_DETAIL,
        ) from exc


@router.get("/resource-prices", response_model=ResourcePricesRead)
def resource_prices() -> ResourcePricesRead:
    """Return configured unit prices for CPU, RAM, and disk resources."""
    settings = get_settings()
    return ResourcePricesRead(
        cpu_core_price=settings.resource_cpu_core_price,
        ram_gb_price=settings.resource_ram_gb_price,
        disk_gb_price=settings.resource_disk_gb_price,
    )
