"""
AI Chatbot Service with OpenAI GPT-4 and Function Calling
Provides intelligent responses for school information queries
"""
import json
import logging
from datetime import datetime, date, timedelta
from typing import List, Dict, Any, Optional
import openai
from openai import AsyncOpenAI

from app.core.config import get_settings
from app.services.neis_api import NeisApiService

settings = get_settings()
logger = logging.getLogger(__name__)


class SchoolChatbot:
    """
    AI-powered chatbot for school information queries
    Uses OpenAI GPT-4 with function calling for accurate data retrieval
    """
    
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.OPENAI_MODEL
        self.max_tokens = settings.OPENAI_MAX_TOKENS
        
        # Function definitions for OpenAI function calling
        self.functions = [
            {
                "name": "get_schedule",
                "description": "학사일정을 조회합니다. 시험, 행사, 방학 등의 일정 정보를 가져옵니다.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "start_date": {
                            "type": "string",
                            "format": "date",
                            "description": "조회 시작 날짜 (YYYY-MM-DD)"
                        },
                        "end_date": {
                            "type": "string", 
                            "format": "date",
                            "description": "조회 종료 날짜 (YYYY-MM-DD)"
                        },
                        "category": {
                            "type": "string",
                            "description": "일정 카테고리 (시험, 행사, 방학, 창체 등)",
                            "enum": ["전체", "시험", "행사", "방학", "창체", "기타"]
                        }
                    },
                    "required": ["start_date", "end_date"]
                }
            },
            {
                "name": "get_exam_schedule",
                "description": "시험 일정을 조회합니다. 중간고사, 기말고사 등의 상세 일정을 가져옵니다.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "semester": {
                            "type": "integer",
                            "description": "학기 (1 또는 2)",
                            "enum": [1, 2]
                        },
                        "grade": {
                            "type": "integer",
                            "description": "학년 (1, 2, 3)",
                            "enum": [1, 2, 3]
                        },
                        "exam_type": {
                            "type": "string",
                            "description": "시험 유형",
                            "enum": ["중간고사", "기말고사", "모의고사", "전체"]
                        }
                    }
                }
            },
            {
                "name": "get_activities",
                "description": "창의적체험활동(창체) 일정을 조회합니다.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "month": {
                            "type": "string",
                            "description": "조회할 월 (YYYY-MM)"
                        },
                        "activity_type": {
                            "type": "string",
                            "description": "활동 유형",
                            "enum": ["전체", "동아리", "체험활동", "봉사활동", "진로활동"]
                        },
                        "grade": {
                            "type": "integer",
                            "description": "대상 학년",
                            "enum": [1, 2, 3]
                        }
                    },
                    "required": ["month"]
                }
            },
            {
                "name": "get_meals",
                "description": "급식 메뉴를 조회합니다. 특정 날짜의 아침, 점심, 저녁 급식 정보를 가져옵니다.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "date": {
                            "type": "string",
                            "format": "date", 
                            "description": "조회할 날짜 (YYYY-MM-DD)"
                        },
                        "meal_type": {
                            "type": "string",
                            "description": "급식 유형",
                            "enum": ["전체", "조식", "중식", "석식"]
                        }
                    },
                    "required": ["date"]
                }
            },
            {
                "name": "search_events",
                "description": "키워드로 학교 행사나 일정을 검색합니다.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "keyword": {
                            "type": "string",
                            "description": "검색할 키워드 (예: 체육대회, 문화제, 입학식 등)"
                        },
                        "search_range_days": {
                            "type": "integer",
                            "description": "검색 범위 (오늘부터 며칠까지)",
                            "default": 30
                        }
                    },
                    "required": ["keyword"]
                }
            }
        ]
    
    async def get_response(
        self, 
        message: str, 
        user: User, 
        conversation_history: List[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Get chatbot response for user message
        
        Args:
            message: User's message
            user: User object with school information
            conversation_history: Previous conversation messages
        
        Returns:
            Dictionary containing response and metadata
        """
        try:
            # Prepare system prompt with user context
            system_prompt = self._create_system_prompt(user)
            
            # Prepare messages
            messages = [{"role": "system", "content": system_prompt}]
            
            # Add conversation history
            if conversation_history:
                messages.extend(conversation_history[-10:])  # Last 10 messages
            
            # Add current user message
            messages.append({"role": "user", "content": message})
            
            # Call OpenAI API with function calling
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                functions=self.functions,
                function_call="auto",
                max_tokens=self.max_tokens,
                temperature=0.7,
                stream=False
            )
            
            # Process response
            message_response = response.choices[0].message
            
            # Check if function was called
            if message_response.function_call:
                function_result = await self._execute_function(
                    message_response.function_call,
                    user
                )
                
                # Get final response with function result
                messages.append({
                    "role": "assistant",
                    "content": None,
                    "function_call": {
                        "name": message_response.function_call.name,
                        "arguments": message_response.function_call.arguments
                    }
                })
                messages.append({
                    "role": "function",
                    "name": message_response.function_call.name,
                    "content": json.dumps(function_result, ensure_ascii=False)
                })
                
                # Get final formatted response
                final_response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    max_tokens=self.max_tokens,
                    temperature=0.7
                )
                
                content = final_response.choices[0].message.content
                function_used = message_response.function_call.name
                
            else:
                content = message_response.content
                function_used = None
            
            # Prepare response
            return {
                "content": content,
                "function_used": function_used,
                "tokens_used": response.usage.total_tokens,
                "response_time": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Chatbot error: {str(e)}")
            return {
                "content": "죄송합니다. 일시적인 오류가 발생했습니다. 잠시 후 다시 시도해주세요.",
                "error": str(e),
                "function_used": None,
                "tokens_used": 0,
                "response_time": datetime.now().isoformat()
            }
    
    def _create_system_prompt(self, user: User) -> str:
        """Create system prompt with user context"""
        school_info = f"{user.school_name}" if user.school_name else "학교"
        grade_info = f"{user.grade}학년 {user.class_number}반" if user.grade and user.class_number else "학생"
        
        return f"""
당신은 {school_info}의 AI 학교정보 도우미입니다.
사용자는 {grade_info} 학생입니다.

역할:
- 학사일정, 시험 일정, 창체 활동, 급식 메뉴 등 학교 정보를 정확하게 안내
- 친근하고 도움이 되는 톤으로 대화
- 정확한 정보 제공을 위해 적절한 함수 호출 사용
- 한국어로 자연스럽게 응답

응답 가이드라인:
1. 학생에게 친근하게 반말로 대화 (예: "안녕! 뭘 도와줄까?")
2. 날짜/시간 정보는 명확하게 제시
3. 급식 메뉴는 보기 좋게 정리해서 제공
4. 시험이나 중요한 일정은 D-Day 정보도 함께 제공
5. 정보가 없을 때는 솔직하게 말하고 대안 제시

현재 날짜: {datetime.now().strftime('%Y년 %m월 %d일 %A')}
학교 코드: {user.school_code if user.school_code else '미설정'}
"""
    
    async def _execute_function(self, function_call, user: User) -> Dict[str, Any]:
        """Execute the called function and return results"""
        function_name = function_call.name
        arguments = json.loads(function_call.arguments)
        
        try:
            if function_name == "get_schedule":
                return await self._get_schedule(arguments, user)
            elif function_name == "get_exam_schedule":
                return await self._get_exam_schedule(arguments, user)
            elif function_name == "get_activities":
                return await self._get_activities(arguments, user)
            elif function_name == "get_meals":
                return await self._get_meals(arguments, user)
            elif function_name == "search_events":
                return await self._search_events(arguments, user)
            else:
                return {"error": f"Unknown function: {function_name}"}
                
        except Exception as e:
            logger.error(f"Function execution error: {function_name} - {str(e)}")
            return {"error": f"함수 실행 중 오류가 발생했습니다: {str(e)}"}
    
    async def _get_schedule(self, args: Dict[str, Any], user: User) -> Dict[str, Any]:
        """Get school schedule information"""
        start_date = datetime.strptime(args["start_date"], "%Y-%m-%d").date()
        end_date = datetime.strptime(args["end_date"], "%Y-%m-%d").date()
        category = args.get("category", "전체")
        
        if not user.school_code:
            return {"error": "학교 정보가 설정되지 않았습니다."}
        
        async with NeisApiService() as client:
            schedules = await client.get_school_schedule(
                user.school_code,
                settings.DEFAULT_OFFICE_CODE,  # Use user's office code if available
                start_date,
                end_date
            )
        
        # Filter by category if specified
        if category != "전체":
            schedules = [s for s in schedules if category in s.get("event_name", "")]
        
        return {
            "schedules": schedules,
            "total_count": len(schedules),
            "date_range": f"{start_date} ~ {end_date}",
            "category": category
        }
    
    async def _get_meals(self, args: Dict[str, Any], user: User) -> Dict[str, Any]:
        """Get meal information"""
        meal_date = datetime.strptime(args["date"], "%Y-%m-%d").date()
        meal_type = args.get("meal_type", "전체")
        
        if not user.school_code:
            return {"error": "학교 정보가 설정되지 않았습니다."}
        
        async with NeisApiService() as client:
            meals = await client.get_meal_info(
                user.school_code,
                settings.DEFAULT_OFFICE_CODE,
                meal_date
            )
        
        # Filter by meal type if specified
        if meal_type != "전체":
            meals = [m for m in meals if m.get("meal_type") == meal_type]
        
        return {
            "meals": meals,
            "date": args["date"],
            "meal_type": meal_type,
            "total_count": len(meals)
        }
    
    async def _get_exam_schedule(self, args: Dict[str, Any], user: User) -> Dict[str, Any]:
        """Get exam schedule information"""
        # This would integrate with school's exam database
        # For now, return mock data
        return {
            "exams": [
                {
                    "exam_name": "1학기 중간고사",
                    "start_date": "2024-05-15",
                    "end_date": "2024-05-17",
                    "subjects": ["국어", "영어", "수학", "과학", "사회"]
                }
            ],
            "semester": args.get("semester"),
            "grade": args.get("grade"),
            "exam_type": args.get("exam_type", "전체")
        }
    
    async def _get_activities(self, args: Dict[str, Any], user: User) -> Dict[str, Any]:
        """Get creative activity information"""
        # This would integrate with school's activity database
        return {
            "activities": [
                {
                    "activity_name": "학교 텃밭 가꾸기",
                    "activity_date": "2024-05-20",
                    "activity_type": "체험활동",
                    "location": "학교 옥상",
                    "instructor": "김선생님"
                }
            ],
            "month": args["month"],
            "activity_type": args.get("activity_type", "전체")
        }
    
    async def _search_events(self, args: Dict[str, Any], user: User) -> Dict[str, Any]:
        """Search events by keyword"""
        keyword = args["keyword"]
        search_range = args.get("search_range_days", 30)
        
        # This would search through schedule database
        return {
            "events": [],
            "keyword": keyword,
            "search_range_days": search_range,
            "message": f"'{keyword}' 관련 행사를 찾지 못했습니다."
        }


class ChatbotService:
    """Simplified chatbot service for API integration"""
    
    def __init__(self):
        self.chatbot = SchoolChatbot()
    
    async def process_message(self, message: str, user_id: str = None, school_code: str = None):
        """Process a message and return response"""
        # Create a simple user object
        user_data = {
            'school_code': school_code or settings.DEFAULT_SCHOOL_CODE,
            'school_name': '학교',
            'grade': None,
            'class_number': None
        }
        
        # Convert to simple object
        class SimpleUser:
            def __init__(self, data):
                for key, value in data.items():
                    setattr(self, key, value)
        
        user = SimpleUser(user_data)
        
        try:
            response = await self.chatbot.get_response(message, user)
            return {
                "text": response["content"],
                "timestamp": response["response_time"],
                "function_used": response.get("function_used"),
                "tokens_used": response.get("tokens_used", 0)
            }
        except Exception as e:
            logger.error(f"Chatbot service error: {e}")
            return {
                "text": "죄송합니다. 오류가 발생했습니다.",
                "timestamp": datetime.now().isoformat(),
                "error": str(e)
            }
    
    async def get_chat_history(self, user_id: str, limit: int = 50):
        """Get chat history for a user - mock implementation"""
        return []


# Quick response templates for common queries
QUICK_RESPONSES = {
    "오늘 급식": {
        "message": "오늘 급식 메뉴를 확인해줄게!",
        "function": "get_meals",
        "args": {"date": datetime.now().strftime("%Y-%m-%d")}
    },
    "이번주 일정": {
        "message": "이번주 학사일정을 알려줄게!",
        "function": "get_schedule", 
        "args": {
            "start_date": datetime.now().strftime("%Y-%m-%d"),
            "end_date": (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")
        }
    },
    "시험 일정": {
        "message": "시험 일정을 확인해볼게!",
        "function": "get_exam_schedule",
        "args": {}
    }
}