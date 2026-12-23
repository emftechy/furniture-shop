import io
import logging

import cloudinary.uploader
from fastapi import APIRouter, HTTPException, UploadFile, status
from fastapi.concurrency import run_in_threadpool

from ..config import get_settings
from ..deps import AdminUser
from ..schemas import UploadOut

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin/uploads", tags=["admin"])

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_BYTES = 5 * 1024 * 1024  # 5 MB


def _looks_like_an_image(data: bytes) -> bool:
    """Check the file's first bytes, because the declared content type can be faked."""
    return (
        data.startswith(b"\xff\xd8\xff")  # JPEG
        or data.startswith(b"\x89PNG\r\n\x1a\n")  # PNG
        or (data[:4] == b"RIFF" and data[8:12] == b"WEBP")  # WebP
    )


@router.post("", response_model=UploadOut, status_code=status.HTTP_201_CREATED)
async def upload_image(file: UploadFile, admin: AdminUser):
    """Upload a product image to Cloudinary and return its web address."""
    settings = get_settings()
    if not (settings.cloudinary_cloud_name and settings.cloudinary_api_key and settings.cloudinary_api_secret):
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Image uploads are not configured")
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Use a JPEG, PNG or WebP image")

    data = await file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Image must be under 5 MB")
    if not _looks_like_an_image(data):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="That file is not a valid image")

    try:
        result = await run_in_threadpool(
            cloudinary.uploader.upload,
            io.BytesIO(data),
            folder="furniture",
            resource_type="image",
            cloud_name=settings.cloudinary_cloud_name,
            api_key=settings.cloudinary_api_key,
            api_secret=settings.cloudinary_api_secret,
            secure=True,
        )
    except Exception:
        logger.exception("Cloudinary upload failed")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="The image service is unavailable")
    return UploadOut(url=result["secure_url"])
