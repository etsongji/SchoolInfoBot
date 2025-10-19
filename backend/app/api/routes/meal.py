"""
Meal API routes
"""

from fastapi import APIRouter, HTTPException
from typing import Optional
from datetime import date
from app.services.neis_api import NeisApiService

router = APIRouter()


@router.get("/{school_code}/today")
async def get_today_meal(school_code: str, office_code: str):
    """Get today's meal information"""
    try:
        neis_service = NeisApiService()
        meal = await neis_service.get_meal_info(
            school_code, office_code, date.today()
        )
        return {"meal": meal}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{school_code}/date")
async def get_meal_by_date(
    school_code: str,
    office_code: str,
    meal_date: str
):
    """Get meal information for a specific date"""
    try:
        neis_service = NeisApiService()
        meal_date_obj = date.fromisoformat(meal_date)
        meal = await neis_service.get_meal_info(
            school_code, office_code, meal_date_obj
        )
        return {"meal": meal}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{school_code}/week")
async def get_weekly_meals(
    school_code: str,
    office_code: str,
    start_date: Optional[str] = None
):
    """Get weekly meal information"""
    try:
        neis_service = NeisApiService()
        meals = await neis_service.get_weekly_meals(
            school_code, office_code, start_date
        )
        return {"meals": meals}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))