import os

from datetime import datetime
from typing import Literal, Annotated, List

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain_core.messages import BaseMessage, AnyMessage
from langgraph.constants import START, END
from langgraph.graph import StateGraph, add_messages
from langgraph.types import Command
from pydantic import BaseModel, Field, field_validator, json, ConfigDict
from langchain_core.tools import tool

from configure_llm import llm, llm_output

load_dotenv()


class UserInfo(BaseModel):
    """ user info """
    name: str = Field(min_length=1, max_length=100, description="user's name")
    email: str | None = Field(None, description="user's email")
    age: int | None = Field(None, description="user's age")
    phone: str | None = Field(None, description="user's phone")

    @field_validator('email')
    def validate_email(cls, v):
        if v and '@' not in v:
            raise ValueError('Email không hợp lệ')
        return v

    @field_validator('name')
    def validate_name(cls, v):
        if not v.strip():
            raise ValueError('Tên không được để trống')
        return v.strip()


class TravelPreferences(BaseModel):
    """ travel preferences """
    budget: Literal['low', 'medium', 'high'] = Field(
        default='medium',
        description='Ngân sách ',
    )
    interests: list[str] = Field(
        default_factory=list,  # , Pydantic sẽ tạo Một list hoàn toàn mới, không dùng chung với field của instance khác.
        description="sở thích du lịch"
    )
    diet: Literal['none', 'vegetarian', 'vegan'] = Field(
        default='none',
        description="chế độ "
    )
    travel_style: Literal['luxury', 'backpacker', 'family', 'solo'] = Field(
        default='family',
        description="phong cách du lịch  "
    )


class Recommendation(BaseModel):
    """ recomendation """
    type: Literal['weather', 'food', 'attaction', 'general']
    location: str | None = Field()
    title: str | None = Field(description='tiêu đề gợi ý ')
    description: str | None = Field(description=" mô tả chi tiết ")
    data: dict = Field(
        default_factory=dict,
        description=" du lieu bo xung"
    )
    confidence: float = Field(ge=0.0, le=1.0, description="confidence")
    timestamp: datetime = Field(default_factory=datetime.now)

    # @field_validator('location')
    # def validate_location(cls, v):
    #     allowed = ['hà nội', 'đà nẵng', 'hồ chí minh', 'sapa', 'nha trang', 'phú quốc', 'hội an']
    #     if v.lower() not in allowed:
    #         raise ValueError(f'Địa điểm phải là một trong: {allowed}')
    #     return v.lower()


class State(BaseModel):
    """ state """
    messages: Annotated[List[AnyMessage], add_messages] = Field(default=list)


class AgentState(State):
    """ agent state """
    # messages: list[str] = Field(default_factory=list, description="lich su hoi thoai")
    user_info: UserInfo | None = Field(
        None,
        description="Thông tin người dùng đã validate"
    )
    preferences: TravelPreferences = Field(
        default_factory=TravelPreferences,
        description="Sở thích du lịch của người dùng"
    )
    current_location: str = Field(
        default="",
        description="Địa điểm đang được tư vấn"
    )
    recommendations: list[Recommendation] = Field(
        default_factory=list,
        description="Danh sách gợi ý đã tạo"
    )
    session_id: str = Field(
        default_factory=lambda: f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
        description="ID phiên làm việc"
    )
    conversation_stage: Literal['greeting', 'gathering_info', 'providing_recommendations', 'closing'] = Field(
        default='greeting',
        description="Giai đoạn hội thoại"
    )
    tools_used: list[str] = Field(
        default_factory=list,
        description="Danh sách tools đã sử dụng"
    )

    # Next action to take
    next_action: str = Field(
        default="",
        description="Hành động tiếp theo"
    )

    # Config cho Pydantic
    # class Config:
    #     arbitrary_types_allowed = True  # Cho phép BaseMessage
    #     validate_assignment = True  # Validate khi assign value mới
    #     json_encoders = {
    #         datetime: lambda v: v.isoformat(),
    #         BaseMessage: lambda v: {"type": type(v).__name__, "content": v.content}
    #     }
    model_config = ConfigDict(
        arbitrary_types_allowed=True,
        validate_assignment=True,
        json_encoders={
            datetime: lambda v: v.isoformat(),
            BaseMessage: lambda v: {"type": type(v).__name__, "content": v.content}
        }
    )

    # Validators
    @field_validator('current_location')
    def validate_location(cls, v):
        if not v:
            return v
        allowed = ['hà nội', 'đà nẵng', 'hồ chí minh', 'sapa', 'nha trang', 'phú quốc', 'hội an']
        if v.lower() not in allowed:
            raise ValueError(f'Địa điểm không hợp lệ. Chọn từ: {allowed}')
        return v.lower()
        # Custom methods

    def add_message(self, message: BaseMessage) -> None:
        """Thêm message vào state"""
        self.messages += [message]  # Immutable pattern

    def add_recommendation(self, rec: Recommendation) -> None:
        """Thêm recommendation vào state"""
        self.recommendations += [rec]

    def add_tool_usage(self, tool_name: str) -> None:
        """Track tool usage"""
        self.tools_used += [tool_name]

    def to_dict(self) -> dict:
        """Export state as dict"""
        return self.model_dump(mode='json')


@tool
def get_weather(location: str) -> dict:
    """
    Lấy thông tin thời tiết tại địa điểm du lịch.

    Args:
        location: Tên địa điểm (ví dụ: "Hà Nội", "Đà Nẵng")

    Returns:
        dict: Thông tin thời tiết chi tiết
    """
    weather_db = {
        'hà nội': {
            'temperature': 28,
            'condition': 'Nắng nhẹ',
            'humidity': 65,
            'wind_speed': '10 km/h',
            'forecast': 'Thời tiết thuận lợi cho du lịch',
            'uv_index': 7
        },
        'đà nẵng': {
            'temperature': 32,
            'condition': 'Nắng gắt',
            'humidity': 70,
            'wind_speed': '15 km/h',
            'forecast': 'Nên mang kem chống nắng',
            'uv_index': 9
        },
        'sapa': {
            'temperature': 18,
            'condition': 'Mát mẻ',
            'humidity': 80,
            'wind_speed': '8 km/h',
            'forecast': 'Thời tiết lý tưởng cho trekking',
            'uv_index': 4
        },
        'hồ chí minh': {
            'temperature': 33,
            'condition': 'Nắng nóng',
            'humidity': 75,
            'wind_speed': '12 km/h',
            'forecast': 'Nên tránh ra ngoài giữa trưa',
            'uv_index': 10
        }
    }

    location_lower = location.lower()
    weather = weather_db.get(location_lower, weather_db['hà nội'])

    return {
        'location': location,
        'data': weather,
        'timestamp': datetime.now().isoformat()
    }


@tool
def get_local_foods(location: str, diet: str = "none") -> dict:
    """
    Gợi ý món ăn đặc sản địa phương.

    Args:
        location: Tên địa điểm
        diet: Chế độ ăn ("none", "vegetarian", "vegan", "halal")

    Returns:
        dict: Danh sách món ăn và mô tả
    """
    foods_db = {
        'hà nội': [
            {
                'name': 'Phở bò',
                'price': '50k-80k',
                'type': 'traditional',
                'diet_friendly': ['none', 'halal'],
                'description': 'Món ăn biểu tượng Hà Nội, nước dùng trong',
                'rating': 4.8
            },
            {
                'name': 'Bún chả',
                'price': '40k-60k',
                'type': 'traditional',
                'diet_friendly': ['none', 'halal'],
                'description': 'Obama đã ăn món này với Bourdain',
                'rating': 4.7
            },
            {
                'name': 'Bánh cuốn chay',
                'price': '30k-50k',
                'type': 'vegetarian',
                'diet_friendly': ['vegetarian', 'vegan'],
                'description': 'Bánh mỏng nhân nấm',
                'rating': 4.5
            }
        ],
        'đà nẵng': [
            {
                'name': 'Mì Quảng',
                'price': '30k-50k',
                'type': 'traditional',
                'diet_friendly': ['none', 'halal'],
                'description': 'Món mì đặc trưng miền Trung',
                'rating': 4.9
            },
            {
                'name': 'Bánh xèo',
                'price': '25k-40k',
                'type': 'traditional',
                'diet_friendly': ['none'],
                'description': 'Bánh giòn với tôm thịt',
                'rating': 4.6
            }
        ],
        'sapa': [
            {
                'name': 'Cá hồi nướng',
                'price': '150k-300k',
                'type': 'seafood',
                'diet_friendly': ['none', 'halal'],
                'description': 'Cá hồi tươi Sapa nướng than',
                'rating': 4.8
            },
            {
                'name': 'Rau rừng xào',
                'price': '40k-60k',
                'type': 'vegetarian',
                'diet_friendly': ['vegetarian', 'vegan'],
                'description': 'Các loại rau rừng tươi ngon',
                'rating': 4.5
            }
        ]
    }

    location_lower = location.lower()
    all_foods = foods_db.get(location_lower, foods_db['hà nội'])

    # Filter theo diet preference
    if diet != "none":
        filtered_foods = [f for f in all_foods if diet in f['diet_friendly']]
    else:
        filtered_foods = all_foods

    return {
        'location': location,
        'diet': diet,
        'foods': filtered_foods,
        'total': len(filtered_foods)
    }


@tool
def get_attractions(location: str, interest: str = "all") -> dict:
    """
    Tìm các địa điểm du lịch chính.

    Args:
        location: Tên địa điểm
        interest: Loại sở thích ("nature", "history", "culture", "adventure", "all")

    Returns:
        dict: Danh sách địa điểm du lịch
    """
    attractions_db = {
        'hà nội': [
            {
                'name': 'Hồ Hoàn Kiếm',
                'category': 'nature',
                'rating': 4.5,
                'duration': '1-2 giờ',
                'entry_fee': 'Miễn phí',
                'best_time': 'Sáng sớm hoặc chiều mát'
            },
            {
                'name': 'Văn Miếu Quốc Tử Giám',
                'category': 'history',
                'rating': 4.7,
                'duration': '2-3 giờ',
                'entry_fee': '30.000đ',
                'best_time': 'Buổi sáng'
            },
            {
                'name': 'Phố cổ Hà Nội',
                'category': 'culture',
                'rating': 4.6,
                'duration': '3-4 giờ',
                'entry_fee': 'Miễn phí',
                'best_time': 'Cuối tuần'
            }
        ],
        'đà nẵng': [
            {
                'name': 'Bà Nà Hills',
                'category': 'adventure',
                'rating': 4.8,
                'duration': 'Cả ngày',
                'entry_fee': '700.000đ - 850.000đ',
                'best_time': 'Cả tuần'
            },
            {
                'name': 'Cầu Vàng',
                'category': 'nature',
                'rating': 4.9,
                'duration': '1-2 giờ',
                'entry_fee': 'Bao gồm trong vé Bà Nà',
                'best_time': 'Buổi sáng'
            },
            {
                'name': 'Ngũ Hành Sơn',
                'category': 'history',
                'rating': 4.6,
                'duration': '2-3 giờ',
                'entry_fee': '40.000đ',
                'best_time': 'Sáng sớm'
            }
        ],
        'sapa': [
            {
                'name': 'Núi Fansipan',
                'category': 'adventure',
                'rating': 4.9,
                'duration': 'Cả ngày',
                'entry_fee': '700.000đ (cáp treo)',
                'best_time': 'Tháng 9-11'
            },
            {
                'name': 'Thung lũng Mường Hoa',
                'category': 'nature',
                'rating': 4.7,
                'duration': '3-4 giờ',
                'entry_fee': 'Miễn phí',
                'best_time': 'Mùa lúa chín'
            }
        ]
    }

    location_lower = location.lower()
    all_attractions = attractions_db.get(location_lower, attractions_db['hà nội'])

    # Filter theo interest
    if interest != "all":
        filtered = [a for a in all_attractions if a['category'] == interest]
    else:
        filtered = all_attractions

    return {
        'location': location,
        'interest': interest,
        'attractions': filtered,
        'total': len(filtered)
    }


@tool
def save_user_consultation(name: str, destination: str, preferences: dict) -> dict:
    """
    Lưu thông tin người dùng đã tư vấn.

    Args:
        name: Tên người dùng
        destination: Điểm đến
        preferences: Sở thích của người dùng (dict)

    Returns:
        dict: Kết quả lưu thông tin
    """
    consultation_data = {
        'name': name,
        'destination': destination,
        'preferences': preferences,
        'timestamp': datetime.now().isoformat(),
        'consultation_id': f"CONSULT_{datetime.now().strftime('%Y%m%d%H%M%S')}"
    }

    print(f"\n[💾 DATABASE] Saved consultation:")
    print(json.dumps(consultation_data, indent=2, ensure_ascii=False))

    return {
        'success': True,
        'consultation_id': consultation_data['consultation_id'],
        'message': f"✅ Đã lưu thông tin tư vấn cho {name}"
    }


# Danh sách tools
tools = [get_weather, get_local_foods, get_attractions, save_user_consultation]

system_prompt = """Bạn là AI Travel Agent chuyên nghiệp và thân thiện.

NHIỆM VỤ:
- Tư vấn du lịch Việt Nam chi tiết
- Sử dụng tools để lấy thông tin chính xác
- Cá nhân hóa theo sở thích người dùng
- Lưu thông tin khi được yêu cầu

TOOLS AVAILABLE:
- get_weather: Thông tin thời tiết
- get_local_foods: Món ăn đặc sản (có filter diet)
- get_attractions: Địa điểm du lịch (có filter interest)
- save_user_consultation: Lưu thông tin tư vấn

STYLE:
- Nhiệt tình, chi tiết nhưng ngắn gọn
- Sử dụng emoji phù hợp ☀️🍜🏛️
- Luôn hỏi thêm nhu cầu
- Đề xuất theo preferences của user"""

llm_with_tools = create_agent(
    model=llm,
    tools=tools,
    system_prompt=system_prompt
)

def call_model(state: AgentState):
    """Node chính: Gọi LLM với BaseModel state"""
    messages = state.messages
    input = {
        "messages": messages,
    }
    # full_messages = [
    #                     {"role": "system", "content": system_prompt}
    #                 ] + messages

    response = llm_with_tools.invoke(input=input)
    structured_output = llm_output.with_structured_output(UserInfo).invoke(messages)
    messages = response["messages"][-1]

    return Command(update={"messages": messages,
                           "user_info": structured_output})


workflow = StateGraph(AgentState, input_schema=State)
workflow.add_node('call_model', call_model)

workflow.add_edge(START, "call_model")
workflow.add_edge("call_model", END)
graph = workflow.compile()
