"""
Uploads API Endpoints
=============================================
Author: Agent
Create date: 24/01/2026
Description: Handle file uploads to Cloudinary
=============================================
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from pydantic import BaseModel
from typing import Optional
import cloudinary
import cloudinary.uploader

from app.config import settings
from app.core.auth import require_auth
from app.models import User

router = APIRouter()


# Configure Cloudinary
def configure_cloudinary():
    """Configure Cloudinary with settings"""
    if not settings.CLOUDINARY_CLOUD_NAME:
        raise HTTPException(
            status_code=500,
            detail="Cloudinary is not configured. Please set CLOUDINARY_* environment variables."
        )
    
    cloudinary.config(
        cloud_name=settings.CLOUDINARY_CLOUD_NAME,
        api_key=settings.CLOUDINARY_API_KEY,
        api_secret=settings.CLOUDINARY_API_SECRET,
        secure=True
    )


# =============================================
# Response Schemas
# =============================================

class ImageUploadResponse(BaseModel):
    """Image upload response"""
    url: str
    public_id: str
    width: Optional[int] = None
    height: Optional[int] = None
    format: Optional[str] = None
    size: Optional[int] = None


# =============================================
# Endpoints
# =============================================

@router.post("/image", response_model=ImageUploadResponse)
async def upload_image(
    file: UploadFile = File(...),
    current_user: User = Depends(require_auth),
):
    """
    Upload image to Cloudinary
    
    - Accepts: jpg, jpeg, png, gif, webp
    - Max size: 10MB
    - Returns: Cloudinary URL and metadata
    """
    # Validate file type
    allowed_types = ["image/jpeg", "image/png", "image/gif", "image/webp"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {', '.join(allowed_types)}"
        )
    
    # Validate file size (10MB max)
    max_size = 10 * 1024 * 1024  # 10MB
    content = await file.read()
    if len(content) > max_size:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Max size: 10MB"
        )
    
    # Configure and upload to Cloudinary
    configure_cloudinary()
    
    try:
        # Upload to Cloudinary
        result = cloudinary.uploader.upload(
            content,
            folder=settings.CLOUDINARY_FOLDER,
            resource_type="image",
            # Optimize for web
            transformation=[
                {"quality": "auto:good"},
                {"fetch_format": "auto"}
            ]
        )
        
        return ImageUploadResponse(
            url=result["secure_url"],
            public_id=result["public_id"],
            width=result.get("width"),
            height=result.get("height"),
            format=result.get("format"),
            size=result.get("bytes"),
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to upload image: {str(e)}"
        )


@router.delete("/image/{public_id:path}")
async def delete_image(
    public_id: str,
    current_user: User = Depends(require_auth),
):
    """
    Delete image from Cloudinary
    
    - Requires the public_id from upload response
    """
    configure_cloudinary()
    
    try:
        result = cloudinary.uploader.destroy(public_id)
        
        if result.get("result") == "ok":
            return {"message": "Image deleted successfully"}
        else:
            raise HTTPException(
                status_code=400,
                detail="Failed to delete image"
            )
            
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete image: {str(e)}"
        )
