import os
import json
import httpx
import gradio as gr
from dotenv import load_dotenv
from openai import OpenAI
from fastmcp import FastMCP

# 환경 변수 및 초기화
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
mcp = FastMCP("FieldRobotPlanner")

# ==========================================
# 1. MCP 툴 정의
# ==========================================

@mcp.tool()
def get_weather(location_name: str = "서울 신대방동", latitude: float = 37.49, longitude: float = 126.92) -> str:
    """특정 지역의 실시간 기상 데이터를 가져옵니다."""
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
    return json.dumps({"error": "날씨 정보 수신 실패"}, ensure_ascii=False)

@mcp.tool()
def get_robot_telemetry(robot_id: str = "DEUX-UGV-01") -> str:
    """로봇의 현재 내부 하드웨어 상태를 조회합니다."""
    telemetry_data = {
        "robot_id": robot_id,
        "battery_percent": 78,
        "motor_temp_c": 42.5,
        "lidar_status": "ACTIVE (Normal)",
        "ip_rating": "IP54 (우천 주행 불가)",
        "max_safe_wind_speed_kmh": 35.0
    }
    return json.dumps(telemetry_data, ensure_ascii=False)

tools_schema = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "야외 작업장의 실시간 온도, 풍속, 강수량 등 기상 데이터를 조회합니다.",
            "parameters": {
                "type": "object",
                "properties": {
                    "location_name": {"type": "string"},
                    "latitude": {"type": "number"},
                    "longitude": {"type": "number"}
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_robot_telemetry",
            "description": "로봇의 배터리 잔량, 모터 온도, 방수 등급 등 하드웨어 상태를 조회합니다.",
            "parameters": {
                "type": "object",
                "properties": {
                    "robot_id": {"type": "string"}
                }
            }
        }
    }
]

# ==========================================
# 2. UI 렌더링 헬퍼 함수 (Bento Grid 카드 생성)
# ==========================================

def build_telemetry_html(weather_data, robot_data, is_safe=True):
    w = weather_data or {"location": "대기 중", "temperature_c": "--", "wind_speed_kmh": "--", "precipitation_mm": "--"}
    r = robot_data or {"robot_id": "DEUX-UGV-01", "battery_percent": 0, "motor_temp_c": "--", "lidar_status": "STANDBY", "ip_rating": "IP54"}
    
    status_color = "#10B981" if is_safe else "#EF4444"
    status_text = "GO (주행 허가)" if is_safe else "NO-GO (주행 통제)"
    
    return f"""
    <div style="font-family: 'Pretendard', sans-serif; color: #E2E8F0;">
        <!-- 상단 상태 배지 -->
        <div style="display: flex; justify-content: space-between; align-items: center; background: #1E293B; padding: 14px 20px; border-radius: 12px; border-left: 6px solid {status_color}; margin-bottom: 16px;">
            <div>
                <span style="font-size: 12px; color: #94A3B8; text-transform: uppercase; letter-spacing: 1px;">System Decision</span>
                <div style="font-size: 20px; font-weight: 700; color: #F8FAFC;">{status_text}</div>
            </div>
            <div style="text-align: right;">
                <span style="font-size: 12px; color: #94A3B8;">Target Unit</span>
                <div style="font-size: 15px; font-weight: 600; color: #38BDF8;">{r.get('robot_id')}</div>
            </div>
        </div>

        <!-- Bento Grid 센서 카드 -->
        <div style="display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px;">
            <!-- 기상 카드 -->
            <div style="background: #0F172A; border: 1px solid #334155; padding: 16px; border-radius: 12px;">
                <div style="font-size: 13px; color: #38BDF8; font-weight: 600; margin-bottom: 10px;">🌦️ ENVIRONMENT ({w.get('location')})</div>
                <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
                    <span style="color: #94A3B8;">온도</span>
                    <span style="font-weight: 600;">{w.get('temperature_c')} °C</span>
                </div>
                <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
                    <span style="color: #94A3B8;">풍속</span>
                    <span style="font-weight: 600;">{w.get('wind_speed_kmh')} km/h</span>
                </div>
                <div style="display: flex; justify-content: space-between;">
                    <span style="color: #94A3B8;">강수량</span>
                    <span style="font-weight: 600;">{w.get('precipitation_mm')} mm</span>
                </div>
            </div>

            <!-- 로봇 텔레메트리 카드 -->
            <div style="background: #0F172A; border: 1px solid #334155; padding: 16px; border-radius: 12px;">
                <div style="font-size: 13px; color: #A855F7; font-weight: 600; margin-bottom: 10px;">🤖 ROS 2 TELEMETRY</div>
                <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
                    <span style="color: #94A3B8;">배터리 잔량</span>
                    <span style="font-weight: 600; color: #10B981;">{r.get('battery_percent')}%</span>
                </div>
                <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
                    <span style="color: #94A3B8;">모터 온도</span>
                    <span style="font-weight: 600;">{r.get('motor_temp_c')} °C</span>
                </div>
                <div style="display: flex; justify-content: space-between;">
                    <span style="color: #94A3B8;">방수 등급 / LiDAR</span>
                    <span style="font-weight: 600; font-size: 12px;">{r.get('ip_rating')}</span>
                </div>
            </div>
        </div>
    </div>
    """

# ==========================================
# 3. 에이전트 실행 파이프라인
# ==========================================

def run_mission_planner(audio_filepath, text_input):
    user_query = ""
    if audio_filepath is not None:
        with open(audio_filepath, "rb") as audio_file:
            transcript = client.audio.transcriptions.create(model="whisper-1", file=audio_file)
        user_query = transcript.text
    elif text_input.strip() != "":
        user_query = text_input.strip()
    else:
        return build_telemetry_html(None, None), "명령 대기 중...", "질문을 입력해 주세요.", None

    system_prompt = """
    당신은 야외 필드 로봇의 안전을 총괄하는 AI 미션 플래너입니다.
    반드시 'get_weather'와 'get_robot_telemetry'를 모두 호출해 데이터를 교차 검증하세요.
    강수량이 0보다 크거나 풍속이 35km/h를 넘으면 주행 불가(NO-GO) 판정을 내리고, 그렇지 않으면 주행 가능(GO) 판정을 내리세요.
    답변은 현장 엔지니어에게 브리핑하듯 2~3문장으로 간결하고 전문적으로 작성하세요.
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
    weather_dict, robot_dict = None, None
    raw_logs = [f"▶ Command: {user_query}"]

    if response_message.tool_calls:
        messages.append(response_message)
        for tool_call in response_message.tool_calls:
            func_name = tool_call.function.name
            func_args = json.loads(tool_call.function.arguments)
            
            if func_name == "get_weather":
                res_str = get_weather(**func_args)
                weather_dict = json.loads(res_str)
            elif func_name == "get_robot_telemetry":
                res_str = get_robot_telemetry(**func_args)
                robot_dict = json.loads(res_str)
            else:
                res_str = "{}"
                
            raw_logs.append(f"✔ MCP Tool [{func_name}]: {res_str}")
            messages.append({
                "tool_call_id": tool_call.id,
                "role": "tool",
                "name": func_name,
                "content": res_str
            })
            
        final_response = client.chat.completions.create(model="gpt-4o-mini", messages=messages)
        answer_text = final_response.choices[0].message.content
    else:
        answer_text = response_message.content

    # 안전 여부 간단 판별 (강수량이 0 초과이거나 답변에 '불가'가 포함되면 False)
    is_safe = True
    if (weather_dict and weather_dict.get("precipitation_mm", 0) > 0) or ("불가" in answer_text):
        is_safe = False

    # TTS 생성
    output_audio_path = "output.mp3"
    with client.audio.speech.with_streaming_response.create(
        model="gpt-4o-mini-tts",
        voice="onyx",
        input=answer_text
    ) as tts_response:
        tts_response.stream_to_file(output_audio_path)

    dashboard_html = build_telemetry_html(weather_dict, robot_dict, is_safe)
    return dashboard_html, answer_text, "\n".join(raw_logs), output_audio_path

# ==========================================
# 4. 모던 관제 센터 테마 UI (Custom CSS + Blocks)
# ==========================================

custom_css = """
body, .gradio-container { background-color: #0B0F19 !important; color: #F8FAFC !important; }
.header-box { background: linear-gradient(90deg, #0F172A 0%, #1E293B 100%); padding: 20px 24px; border-radius: 14px; border: 1px solid #334155; margin-bottom: 16px; }
.primary-btn { background: linear-gradient(135deg, #0284C7 0%, #2563EB 100%) !important; color: white !important; border: none !important; font-weight: 600 !important; border-radius: 10px !important; }
.primary-btn:hover { opacity: 0.95; transform: translateY(-1px); }
"""

with gr.Blocks(theme=gr.themes.Base(primary_hue="sky", neutral_hue="slate"), css=custom_css, title="SSS Robotics Mission Planner") as demo:
    
    # 상단 헤더 영역
    gr.HTML("""
    <div class="header-box">
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <div>
                <span style="background: #0284C7; color: #E0F2FE; padding: 3px 8px; border-radius: 6px; font-size: 11px; font-weight: 700;">PHYSICAL AI AGENT</span>
                <h1 style="margin: 8px 0 4px 0; font-size: 24px; font-weight: 800; color: #F8FAFC;">Field Robot Mission Control</h1>
                <p style="margin: 0; font-size: 13px; color: #94A3B8;">FastMCP 기상 관측 및 ROS 2 하드웨어 텔레메트리 교차 검증 시스템</p>
            </div>
            <div style="text-align: right; font-family: monospace; font-size: 12px; color: #38BDF8;">
                ● ONLINE | MCP SERVER ACTIVE
            </div>
        </div>
    </div>
    """)

    with gr.Row():
        # 좌측: 오퍼레이터 입력 패널 (비율 4)
        with gr.Column(scale=4):
            gr.Markdown("### 🎙️ Operator Command")
            text_input = gr.Textbox(
                label="Mission Query (Text)", 
                placeholder="예: 오늘 밖에 로봇 주행 테스트 가능한지 확인해줘",
                lines=2
            )
            audio_input = gr.Audio(sources=["microphone"], type="filepath", label="Voice Command (STT)")
            submit_btn = gr.Button("⚡ 안전 진단 및 미션 플래닝 실행", elem_classes="primary-btn", size="lg")
            
            with gr.Accordion("📡 Raw MCP & Tool Call Logs", open=False):
                raw_log_output = gr.Code(label="System Logs", language="shell", lines=6)

        # 우측: 로봇 텔레메트리 & 브리핑 대시보드 (비율 6)
        with gr.Column(scale=6):
            gr.Markdown("### 📊 Telemetry & Safety Status")
            telemetry_html_output = gr.HTML(value=build_telemetry_html(None, None, True))
            
            briefing_output = gr.Textbox(label="AI Mission Planner Briefing", lines=3, interactive=False)
            audio_output = gr.Audio(label="Voice Briefing (TTS)", autoplay=True)

    submit_btn.click(
        fn=run_mission_planner,
        inputs=[audio_input, text_input],
        outputs=[telemetry_html_output, briefing_output, raw_log_output, audio_output]
    )

if __name__ == "__main__":
    demo.launch()