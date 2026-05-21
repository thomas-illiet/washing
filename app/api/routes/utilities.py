"""Utility routes for product metadata and operational helpers."""

import json
from pathlib import Path

from fastapi import APIRouter, HTTPException, status
from pydantic import ValidationError

from internal.contracts.http.resources import ProductVersionRead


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
