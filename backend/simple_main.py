"""
Simple FastAPI backend without heavy dependencies
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import datetime
import aiohttp
import asyncio
from datetime import date
import json
import os

app = FastAPI(
    title="SchoolInfoBot API",
    description="Simple school information chatbot API",
    version="1.0.0"
)

# CORS 설정 - 모든 도메인 허용 (개발용)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 모든 도메인 허용
    allow_credentials=False,  # 크리덴셜 비활성화
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatMessage(BaseModel):
    message: str
    user_id: Optional[str] = None
    school_code: Optional[str] = None

class ChatResponse(BaseModel):
    response: str
    timestamp: str

# NEIS API 설정
NEIS_API_KEY = "da029a6797ca4f61947db9923940caaa"
NEIS_BASE_URL = "https://open.neis.go.kr/hub"
OFFICE_CODE = "M10"  # 시도교육청코드
SCHOOL_CODE = "8000078"  # 행정표준코드

async def get_meal_info(meal_date: str = None):
    """NEIS API에서 급식 정보 가져오기"""
    if not meal_date:
        meal_date = datetime.datetime.now().strftime("%Y%m%d")
    
    url = f"{NEIS_BASE_URL}/mealServiceDietInfo"
    params = {
        "KEY": NEIS_API_KEY,
        "Type": "json",
        "ATPT_OFCDC_SC_CODE": OFFICE_CODE,
        "SD_SCHUL_CODE": SCHOOL_CODE,
        "MLSV_YMD": meal_date
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    if "mealServiceDietInfo" in data and data["mealServiceDietInfo"]:
                        meals = data["mealServiceDietInfo"][1]["row"]
                        result = []
                        for meal in meals:
                            meal_type_code = meal.get("MMEAL_SC_CODE", "2")
                            meal_type = {"1": "조식", "2": "중식", "3": "석식"}.get(meal_type_code, "중식")
                            
                            # 메뉴에서 알레르기 정보 제거
                            menu = meal.get("DDISH_NM", "")
                            import re
                            clean_menu = re.sub(r'\([0-9.,\s]+\)', '', menu)
                            clean_menu = clean_menu.replace('<br/>', ', ')
                            
                            result.append(f"{meal_type}: {clean_menu}")
                        
                        return "\\n".join(result) if result else "급식 정보가 없습니다."
                    else:
                        return "급식 정보가 없습니다."
                else:
                    return "급식 정보를 가져올 수 없습니다."
    except Exception as e:
        return f"급식 정보 조회 중 오류가 발생했습니다: {str(e)}"

def load_school_data():
    """JSON 파일에서 학교 데이터 로드"""
    try:
        with open("data/school_data.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {"schedules": [], "exam_schedules": []}

def save_school_data(data):
    """JSON 파일에 학교 데이터 저장"""
    try:
        os.makedirs("data", exist_ok=True)
        with open("data/school_data.json", "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except:
        return False

async def get_school_schedule():
    """학사일정 가져오기 (JSON + NEIS API 조합)"""
    result = []
    
    # 1. JSON 파일에서 로컬 일정 조회
    school_data = load_school_data()
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    
    # 최근 7일 내 일정 조회
    for i in range(7):
        check_date = (datetime.datetime.now() + datetime.timedelta(days=i)).strftime("%Y-%m-%d")
        for schedule in school_data.get("schedules", []):
            if schedule["date"] == check_date:
                event_info = f"📅 {schedule['event']}"
                if 'grade' in schedule:
                    event_info += f"\\n👥 {schedule['grade']}"
                if 'location' in schedule:
                    event_info += f"\\n📍 {schedule['location']}"
                if 'time' in schedule:
                    event_info += f"\\n⏰ {schedule['time']}"
                result.append(f"\\n\\n{check_date}:\\n{event_info}")
    
    # 2. NEIS API에서도 조회 (기존 방식)
    try:
        today_api = datetime.datetime.now()
        start_date = today_api.strftime("%Y%m%d")
        end_date = (today_api.replace(day=1) + datetime.timedelta(days=32)).replace(day=1).strftime("%Y%m%d")
        
        url = f"{NEIS_BASE_URL}/SchoolSchedule"
        params = {
            "KEY": NEIS_API_KEY,
            "Type": "json",
            "ATPT_OFCDC_SC_CODE": OFFICE_CODE,
            "SD_SCHUL_CODE": SCHOOL_CODE,
            "AA_FROM_YMD": start_date,
            "AA_TO_YMD": end_date
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    if "SchoolSchedule" in data and data["SchoolSchedule"]:
                        schedules = data["SchoolSchedule"][1]["row"]
                        for schedule in schedules[:3]:  # 최근 3개만
                            event_date = schedule.get("AA_YMD", "")
                            event_name = schedule.get("EVENT_NM", "")
                            if event_date and event_name:
                                formatted_date = f"{event_date[:4]}-{event_date[4:6]}-{event_date[6:8]}"
                                schedule_line = f"\\n\\n{formatted_date}: {event_name}"
                                if schedule_line not in result:  # 중복 제거
                                    result.append(schedule_line)
    except:
        pass
    
    return "\\n".join(result) if result else "학사일정이 없습니다."

@app.get("/")
async def root():
    return {
        "message": "SchoolInfoBot API",
        "version": "1.0.0",
        "status": "running"
    }

@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.post("/api/chat/message", response_model=ChatResponse)
async def chat_message(message: ChatMessage):
    response_text = ""
    
    if "급식" in message.message or "메뉴" in message.message:
        # 날짜 파싱
        meal_date = None
        if "내일" in message.message:
            tomorrow = datetime.datetime.now() + datetime.timedelta(days=1)
            meal_date = tomorrow.strftime("%Y%m%d")
        elif "어제" in message.message:
            yesterday = datetime.datetime.now() - datetime.timedelta(days=1)
            meal_date = yesterday.strftime("%Y%m%d")
        elif "오늘" in message.message:
            meal_date = datetime.datetime.now().strftime("%Y%m%d")
        # 숫자로 날짜 지정 (예: "20일", "25일")
        import re
        date_match = re.search(r'(\d{1,2})일', message.message)
        if date_match:
            day = int(date_match.group(1))
            try:
                target_date = datetime.datetime.now().replace(day=day)
                meal_date = target_date.strftime("%Y%m%d")
            except:
                pass
        
        response_text = await get_meal_info(meal_date)
        if not response_text or "급식 정보가 없습니다" in response_text:
            if "내일" in message.message:
                response_text = "내일 급식 정보가 없습니다. 주말이거나 휴일일 수 있습니다."
            elif "어제" in message.message:
                response_text = "어제 급식 정보가 없습니다."
            else:
                response_text = "해당 날짜의 급식 정보가 없습니다. 주말이거나 휴일일 수 있습니다."
        elif "오류" in response_text:
            response_text = "급식 정보를 가져올 수 없습니다. 잠시 후 다시 시도해주세요."
    elif "시험" in message.message:
        # JSON에서 시험 일정 조회
        school_data = load_school_data()
        exam_schedules = []
        today = datetime.datetime.now()
        
        for exam in school_data.get("exam_schedules", []):
            exam_date = datetime.datetime.strptime(exam["date"], "%Y-%m-%d")
            if exam_date >= today:  # 오늘 이후 시험만
                exam_schedules.append(f"{exam['date']}: {exam['exam_name']}")
        
        if exam_schedules:
            response_text = "\\n".join(exam_schedules)
        else:
            response_text = "현재 예정된 시험일정이 없습니다."
    elif "일정" in message.message or "시간표" in message.message or "학사" in message.message:
        response_text = await get_school_schedule()
        if not response_text or "오류" in response_text:
            response_text = "학사일정 정보를 가져올 수 없습니다. 잠시 후 다시 시도해주세요."
    else:
        response_text = f"안녕하세요! '{message.message}'에 대한 답변입니다. 급식이나 학사일정에 대해 문의해주세요."
    
    return ChatResponse(
        response=response_text,
        timestamp=datetime.datetime.now().isoformat()
    )

@app.get("/api/chat/history/{user_id}")
async def get_history(user_id: str):
    return {"history": []}

@app.get("/api/today/info")
async def get_today_info():
    """오늘의 학교 정보 (급식, 일정) 카드용 API"""
    today = datetime.datetime.now().strftime("%Y%m%d")
    
    # 급식 정보 조회
    meals = []
    try:
        meal_data = await get_meal_info(today)
        if meal_data and "급식 정보가 없습니다" not in meal_data and "오류" not in meal_data:
            # 급식별로 분리
            meal_lines = meal_data.split("\\n")
            for line in meal_lines:
                if ":" in line:
                    meal_type, menu = line.split(":", 1)
                    meals.append({
                        "type": meal_type.strip(),
                        "menu": menu.strip()
                    })
    except:
        pass
    
    # 오늘 일정 조회 (JSON 파일에서)
    today_schedule = []
    try:
        school_data = load_school_data()
        today_str = datetime.datetime.now().strftime("%Y-%m-%d")
        
        for schedule in school_data.get("schedules", []):
            if schedule["date"] == today_str:
                today_schedule.append({
                    "date": schedule["date"],
                    "event": schedule.get("event", ""),
                    "grade": schedule.get("grade", ""),
                    "location": schedule.get("location", ""),
                    "time": schedule.get("time", "")
                })
    except:
        pass
    
    return {
        "date": datetime.datetime.now().strftime("%Y년 %m월 %d일"),
        "meals": meals,
        "schedule": today_schedule
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)