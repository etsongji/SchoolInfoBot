"""
NEIS (National Education Information System) API Integration
Handles school schedule and meal information retrieval
"""
import asyncio
import json
import logging
from datetime import datetime, date, timedelta
from typing import List, Dict, Optional, Any
import aiohttp
from aiohttp import ClientTimeout, ClientError
import redis.asyncio as redis
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import get_settings
from app.core.database import get_async_db
from app.models.school import Schedule, School
from app.models.meal import Meal

settings = get_settings()
logger = logging.getLogger(__name__)


class NEISAPIClient:
    """
    NEIS Open API client for school information retrieval
    """
    
    def __init__(self):
        self.base_url = settings.NEIS_BASE_URL
        self.api_key = settings.NEIS_API_KEY
        self.timeout = ClientTimeout(total=settings.NEIS_TIMEOUT)
        self.redis_client = None
        
    async def __aenter__(self):
        """Async context manager entry"""
        self.session = aiohttp.ClientSession(timeout=self.timeout)
        self.redis_client = redis.from_url(settings.REDIS_URL)
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
        if self.redis_client:
            await self.redis_client.close()
    
    @retry(
        stop=stop_after_attempt(settings.NEIS_RETRY_COUNT),
        wait=wait_exponential(multiplier=1, min=1, max=10)
    )
    async def _make_request(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Make HTTP request to NEIS API with retry logic
        """
        url = f"{self.base_url}/{endpoint}"
        
        # Add API key and common parameters
        params.update({
            "KEY": self.api_key,
            "Type": "json",
            "pIndex": 1,
            "pSize": 100
        })
        
        try:
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    logger.info(f"NEIS API request successful: {endpoint}")
                    return data
                else:
                    error_msg = f"NEIS API error: {response.status} - {await response.text()}"
                    logger.error(error_msg)
                    raise ClientError(error_msg)
                    
        except asyncio.TimeoutError:
            logger.error(f"NEIS API timeout: {endpoint}")
            raise
        except Exception as e:
            logger.error(f"NEIS API request failed: {endpoint} - {str(e)}")
            raise
    
    async def get_school_schedule(
        self, 
        school_code: str, 
        office_code: str, 
        start_date: date, 
        end_date: date
    ) -> List[Dict[str, Any]]:
        """
        Get school schedule from NEIS API
        
        Args:
            school_code: School code (SD_SCHUL_CODE)
            office_code: Education office code (ATPT_OFCDC_SC_CODE)
            start_date: Start date for schedule
            end_date: End date for schedule
        
        Returns:
            List of schedule events
        """
        cache_key = f"schedule:{school_code}:{start_date}:{end_date}"
        
        # Try to get from cache first
        if self.redis_client:
            cached_data = await self.redis_client.get(cache_key)
            if cached_data:
                logger.info(f"Retrieved schedule from cache: {cache_key}")
                return json.loads(cached_data)
        
        params = {
            "ATPT_OFCDC_SC_CODE": office_code,
            "SD_SCHUL_CODE": school_code,
            "AA_FROM_YMD": start_date.strftime("%Y%m%d"),
            "AA_TO_YMD": end_date.strftime("%Y%m%d")
        }
        
        try:
            response = await self._make_request("SchoolSchedule", params)
            
            schedules = []
            if "SchoolSchedule" in response and response["SchoolSchedule"]:
                for item in response["SchoolSchedule"][1]["row"]:
                    schedule_data = {
                        "school_code": item.get("SD_SCHUL_CODE"),
                        "event_name": item.get("EVENT_NM", "").strip(),
                        "event_date": datetime.strptime(item.get("AA_YMD"), "%Y%m%d").date(),
                        "event_content": item.get("EVENT_CNTNT", "").strip(),
                        "neis_event_id": item.get("AA_YMD") + "_" + item.get("EVENT_NM", "").replace(" ", ""),
                        "is_holiday": "휴업일" in item.get("EVENT_NM", "") or "방학" in item.get("EVENT_NM", ""),
                        "neis_sync_date": datetime.now()
                    }
                    schedules.append(schedule_data)
            
            # Cache the result
            if self.redis_client and schedules:
                await self.redis_client.setex(
                    cache_key, 
                    settings.REDIS_EXPIRE_TIME, 
                    json.dumps(schedules, default=str)
                )
            
            return schedules
            
        except Exception as e:
            logger.error(f"Failed to get school schedule: {str(e)}")
            # Try to return cached data if available
            if self.redis_client:
                cached_data = await self.redis_client.get(cache_key)
                if cached_data:
                    logger.info("Returning cached schedule data due to API error")
                    return json.loads(cached_data)
            return []
    
    async def get_meal_info(
        self, 
        school_code: str, 
        office_code: str, 
        meal_date: date
    ) -> List[Dict[str, Any]]:
        """
        Get meal information from NEIS API
        
        Args:
            school_code: School code
            office_code: Education office code
            meal_date: Date for meal information
        
        Returns:
            List of meal information
        """
        cache_key = f"meal:{school_code}:{meal_date}"
        
        # Try cache first
        if self.redis_client:
            cached_data = await self.redis_client.get(cache_key)
            if cached_data:
                logger.info(f"Retrieved meal info from cache: {cache_key}")
                return json.loads(cached_data)
        
        params = {
            "ATPT_OFCDC_SC_CODE": office_code,
            "SD_SCHUL_CODE": school_code,
            "MLSV_YMD": meal_date.strftime("%Y%m%d")
        }
        
        try:
            response = await self._make_request("mealServiceDietInfo", params)
            
            meals = []
            if "mealServiceDietInfo" in response and response["mealServiceDietInfo"]:
                for item in response["mealServiceDietInfo"][1]["row"]:
                    # Parse meal menu and remove allergen numbers
                    menu_raw = item.get("DDISH_NM", "")
                    menu_clean = self._clean_meal_menu(menu_raw)
                    
                    meal_data = {
                        "school_code": item.get("SD_SCHUL_CODE"),
                        "meal_date": datetime.strptime(item.get("MLSV_YMD"), "%Y%m%d").date(),
                        "meal_type": self._get_meal_type(item.get("MMEAL_SC_CODE")),
                        "menu": menu_clean,
                        "calories": item.get("CAL_INFO", ""),
                        "nutrition": item.get("NTR_INFO", ""),
                        "allergens": self._extract_allergens(menu_raw),
                        "meal_cost": item.get("MLSV_AMT", ""),
                        "neis_sync_date": datetime.now()
                    }
                    meals.append(meal_data)
            
            # Cache the result
            if self.redis_client and meals:
                await self.redis_client.setex(
                    cache_key, 
                    settings.REDIS_EXPIRE_TIME, 
                    json.dumps(meals, default=str)
                )
            
            return meals
            
        except Exception as e:
            logger.error(f"Failed to get meal info: {str(e)}")
            # Try to return cached data
            if self.redis_client:
                cached_data = await self.redis_client.get(cache_key)
                if cached_data:
                    logger.info("Returning cached meal data due to API error")
                    return json.loads(cached_data)
            return []
    
    def _get_meal_type(self, meal_code: str) -> str:
        """Convert NEIS meal code to readable type"""
        meal_types = {
            "1": "조식",
            "2": "중식", 
            "3": "석식"
        }
        return meal_types.get(meal_code, "중식")
    
    def _clean_meal_menu(self, menu_raw: str) -> str:
        """Clean meal menu by removing allergen numbers and formatting"""
        if not menu_raw:
            return ""
        
        # Remove allergen numbers in parentheses
        import re
        menu_clean = re.sub(r'\([0-9.,\s]+\)', '', menu_raw)
        
        # Clean up extra spaces and line breaks
        menu_clean = re.sub(r'\s+', ' ', menu_clean.strip())
        
        # Replace line breaks with commas for better display
        menu_clean = menu_clean.replace('<br/>', ', ')
        
        return menu_clean
    
    def _extract_allergens(self, menu_raw: str) -> List[str]:
        """Extract allergen information from menu"""
        import re
        allergen_numbers = re.findall(r'\(([0-9.,\s]+)\)', menu_raw)
        
        allergen_map = {
            "1": "난류", "2": "우유", "3": "메밀", "4": "땅콩", "5": "대두",
            "6": "밀", "7": "고등어", "8": "게", "9": "새우", "10": "돼지고기",
            "11": "복숭아", "12": "토마토", "13": "아황산류", "14": "호두",
            "15": "닭고기", "16": "쇠고기", "17": "오징어", "18": "조개류", "19": "잣"
        }
        
        allergens = []
        for numbers in allergen_numbers:
            for num in numbers.replace(" ", "").split(","):
                if num.strip() in allergen_map:
                    allergen_name = allergen_map[num.strip()]
                    if allergen_name not in allergens:
                        allergens.append(allergen_name)
        
        return allergens


class NeisApiService:
    """Simplified NEIS API service for easier integration"""
    
    def __init__(self):
        self.client = None
    
    async def __aenter__(self):
        self.client = NEISAPIClient()
        await self.client.__aenter__()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.client:
            await self.client.__aexit__(exc_type, exc_val, exc_tb)
    
    async def search_schools(self, query: str, limit: int = 10):
        """Search for schools - mock implementation"""
        return [
            {
                "school_name": "예시 고등학교",
                "school_code": "7091234",
                "office_code": "B10",
                "address": "서울특별시"
            }
        ]
    
    async def get_school_info(self, school_code: str):
        """Get school information - mock implementation"""
        return {
            "school_name": "예시 고등학교",
            "school_code": school_code,
            "address": "서울특별시",
            "phone": "02-1234-5678"
        }
    
    async def get_school_schedule(self, school_code: str, office_code: str, year: int = None, month: int = None):
        """Get school schedule"""
        if not year:
            year = datetime.now().year
        if not month:
            month = datetime.now().month
        
        start_date = date(year, month, 1)
        if month == 12:
            end_date = date(year + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = date(year, month + 1, 1) - timedelta(days=1)
        
        return await self.client.get_school_schedule(school_code, office_code, start_date, end_date)
    
    async def get_meal_info(self, school_code: str, office_code: str, meal_date: date):
        """Get meal information"""
        return await self.client.get_meal_info(school_code, office_code, meal_date)
    
    async def get_weekly_meals(self, school_code: str, office_code: str, start_date: str = None):
        """Get weekly meal information"""
        if start_date:
            start = datetime.strptime(start_date, "%Y-%m-%d").date()
        else:
            start = date.today()
        
        meals = []
        for i in range(7):
            meal_date = start + timedelta(days=i)
            daily_meals = await self.client.get_meal_info(school_code, office_code, meal_date)
            if daily_meals:
                meals.extend(daily_meals)
        
        return meals


# Service functions for easy access
async def sync_school_schedule(school_code: str, office_code: str, days_ahead: int = 30):
    """
    Synchronize school schedule data from NEIS API
    """
    start_date = date.today()
    end_date = start_date + timedelta(days=days_ahead)
    
    async with NEISAPIClient() as client:
        schedules = await client.get_school_schedule(school_code, office_code, start_date, end_date)
        
        if schedules:
            logger.info(f"Synced {len(schedules)} schedule items for school {school_code}")
        else:
            logger.warning(f"No schedule data received for school {school_code}")
    
    return schedules


async def sync_meal_info(school_code: str, office_code: str, days_ahead: int = 7):
    """
    Synchronize meal information from NEIS API
    """
    meals_synced = 0
    
    async with NEISAPIClient() as client:
        for i in range(days_ahead):
            meal_date = date.today() + timedelta(days=i)
            meals = await client.get_meal_info(school_code, office_code, meal_date)
            if meals:
                meals_synced += len(meals)
    
    logger.info(f"Synced {meals_synced} meal items for school {school_code}")
    return meals_synced