"""
School API routes
"""

from fastapi import APIRouter, HTTPException
from typing import List, Optional
from app.services.neis_api import NeisApiService

router = APIRouter()


@router.get("/search")
async def search_schools(query: str, limit: int = 10):
    """Search for schools by name"""
    try:
        neis_service = NeisApiService()
        schools = await neis_service.search_schools(query, limit)
        return {"schools": schools}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{school_code}/info")
async def get_school_info(school_code: str):
    """Get detailed school information"""
    try:
        neis_service = NeisApiService()
        info = await neis_service.get_school_info(school_code)
        return {"school": info}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{school_code}/schedule")
async def get_school_schedule(
    school_code: str,
    office_code: str,
    year: Optional[int] = None,
    month: Optional[int] = None
):
    """Get school schedule"""
    try:
        neis_service = NeisApiService()
        schedule = await neis_service.get_school_schedule(
            school_code, office_code, year, month
        )
        return {"schedule": schedule}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))