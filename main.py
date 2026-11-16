import os
import json
import httpx
import gradio as gr
from dotenv import load_dotenv
from openai import OpenAI
from fastmcp import FastMCP

# 환경 변수 및 OpenAI 클라이언트 초기화
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# FastMCP 인스턴스 생성
mcp = FastMCP("FieldRobotPlanner")

# ==========================================
# 1. MCP 툴 정의 (기상 데이터 & 가상 ROS 2 로봇 상태)
# ==========================================

@mcp.tool()
def get_weather(location_name: str = "서울 신대방동", latitude: float = 37.49, longitude: float = 126.92) -> str:
    """특정 지역의 실시간 기상 데이터(온도, 풍속, 강수량)를 가져옵니다."""
    url = (
        f"https://api.open-meteo.com/v1/forecast?"
        f"latitude={latitude}&longitude={longitude}"
        f"&current=temperature_2m,precipitation,wind_speed_10m"
    )
    response = httpx.get(url)
    if response.status_code == 200:
        current = response.json().get("current", {})
        return json.dumps({
            "location": location_name,
            "temperature_c": current.get("temperature_2m"),
            "wind_speed_kmh": current.get("wind_speed_10m"),
            "precipitation_mm": current.get("precipitation")
        }, ensure_ascii=False)
    return json.dumps({"error": "날씨 정보를 가져오는데 실패했습니다."}, ensure_ascii=False)

@mcp.tool()
def get_robot_telemetry(robot_id: str = "UGV-Alpha-01") -> str:
    """(ROS 2 브릿지 시뮬레이션) 로봇의 현재 배터리, 센서, 방수 등급 등 내부 하드웨어 상태를 조회합니다."""
    # 향후 실제 rclpy (ROS 2) 토픽 구독 데이터로 교체할 수 있는 더미 데이터 구조
    telemetry_data = {
        "robot_id": robot_id,
        "battery_percent": 78,
        "motor_temp_c": 42.5,
        "lidar_status": "NORMAL",
        "ip_rating": "IP54 (생활 방수만 가능, 우천 시 주행 불가)",
        "max_safe_wind_speed_kmh": 35.0
    }
    return json.dumps(telemetry_data, ensure_ascii=False)

# OpenAI Function Calling을 위한 툴 스키마 등록
tools_schema = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "야외 작업장의 실시간 온도, 풍속, 강수량 등 기상 데이터를 조회합니다.",
            "parameters": {
                "type": "object",
                "properties": {
                    "location_name": {"type": "string", "description": "지역 이름 (예: 서울, 성수동 등)"},
                    "latitude": {"type": "number", "description": "위도 (기본값: 37.49)"},
                    "longitude": {"type": "number", "description": "경도 (기본값: 126.92)"}
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_robot_telemetry",
            "description": "로봇의 배터리 잔량, 모터 온도, 방수 등급, 최대 허용 풍속 등 하드웨어 상태를 조회합니다.",
            "parameters": {
                "type": "object",
                "properties": {
                    "robot_id": {"type": "string", "description": "로봇 식별자 (기본값: UGV-Alpha-01)"}
                },
                "required": []
            }
        }
    }
]

# ==========================================
# 2. 핵심 에이전트 파이프라인 (STT -> Agent -> TTS)
# ==========================================

def run_mission_planner(audio_filepath, text_input):
    # 1. 입력 처리 (음성 파일이 있으면 STT 수행, 없으면 텍스트 입력 사용)
    user_query = ""
    if audio_filepath is not None:
        with open(audio_filepath, "rb") as audio_file:
            transcript = client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file
            )
        user_query = transcript.text
    elif text_input.strip() != "":
        user_query = text_input.strip()
    else:
        return "질문을 입력하거나 마이크로 말씀해 주세요.", "대기 중", None

    # 2. LLM 에이전트 설정 및 자율적 Tool 호출 판단
    system_prompt = """
    당신은 야외 필드 로봇의 안전을 총괄하는 시스템 아키텍트이자 미션 플래너입니다.
    사용자의 질문을 받으면 반드시 '기상 데이터(get_weather)'와 '로봇 하드웨어 상태(get_robot_telemetry)'를 확인하여 종합적으로 작업 가능 여부를 판단하세요.
    
    [안전 판단 기준]
    - 강수량(precipitation)이 0보다 크고 로봇이 IP54 등급이면 야외 주행 불가 판정을 내리세요.
    - 풍속이 로봇의 최대 허용 풍속을 넘으면 주행 불가 판정을 내리세요.
    - 배터리가 30% 이하이면 충전 권고를 하세요.
    
    답변은 현장 작업자에게 음성으로 브리핑하듯 3문장 이내로 명확하고 자연스럽게 작성하세요.
    """
    
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_query}
    ]

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        tools=tools_schema,
        tool_choice="auto"
    )
    
    response_message = response.choices[0].message
    tool_logs = []

    # 3. LLM이 툴 호출을 결정한 경우 실행
    if response_message.tool_calls:
        messages.append(response_message)
        for tool_call in response_message.tool_calls:
            func_name = tool_call.function.name
            func_args = json.loads(tool_call.function.arguments)
            
            if func_name == "get_weather":
                result = get_weather(**func_args)
            elif func_name == "get_robot_telemetry":
                result = get_robot_telemetry(**func_args)
            else:
                result = "{}"
                
            tool_logs.append(f"[{func_name} 호출 결과]\n{result}")
            messages.append({
                "tool_call_id": tool_call.id,
                "role": "tool",
                "name": func_name,
                "content": result
            })
            
        # 툴 결과를 바탕으로 최종 답변 생성
        final_response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages
        )
        answer_text = final_response.choices[0].message.content
    else:
        answer_text = response_message.content
        tool_logs.append("호출된 툴 없음")

    # 4. TTS 음성 파일 생성
    output_audio_path = "output.mp3"
    with client.audio.speech.with_streaming_response.create(
        model="gpt-4o-mini-tts",
        voice="onyx",
        input=answer_text
    ) as tts_response:
        tts_response.stream_to_file(output_audio_path)

    log_output = f"[인식된 질문]: {user_query}\n\n" + "\n\n".join(tool_logs)
    return log_output, answer_text, output_audio_path

# ==========================================
# 3. Gradio 웹 대시보드 UI 구성
# ==========================================

with gr.Blocks(title="Field Robot Mission Planner") as demo:
    gr.Markdown("# 🤖 Voice-Assisted Field Robot Mission Planner")
    gr.Markdown("음성 또는 텍스트로 야외 로봇 작업 가능 여부를 질문하면, 기상 데이터와 로봇 상태를 실시간으로 대조하여 브리핑합니다.")
    
    with gr.Row():
        with gr.Column():
            audio_input = gr.Audio(sources=["microphone"], type="filepath", label="1. 마이크로 질문하기")
            text_input = gr.Textbox(label="또는 텍스트로 질문 입력", placeholder="오늘 밖에서 로봇 주행 테스트해도 될까?")
            submit_btn = gr.Button("안전 진단 및 미션 플래닝 실행", variant="primary")
            
        with gr.Column():
            telemetry_output = gr.Textbox(label="시스템 진단 로그 (MCP & Telemetry)", lines=8)
            answer_output = gr.Textbox(label="AI 미션 플래너 브리핑 텍스트", lines=4)
            audio_output = gr.Audio(label="음성 브리핑 (TTS)", autoplay=True)

    submit_btn.click(
        fn=run_mission_planner,
        inputs=[audio_input, text_input],
        outputs=[telemetry_output, answer_output, audio_output]
    )

if __name__ == "__main__":
    demo.launch()