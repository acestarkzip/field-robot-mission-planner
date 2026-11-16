import os
import json
import uuid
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
# 1. 코어 데이터 조회 함수 & MCP 툴 등록
# ==========================================

def fetch_weather_data(location_name: str = "서울 신대방동", latitude: float = 37.49, longitude: float = 126.92, scenario: str = "실시간 정상 (Live)") -> dict:
    if scenario == "악천후 시뮬레이션 (폭우/강풍)":
        return {
            "location": f"{location_name} (Sim: Storm)",
            "temperature_c": 12.5,
            "wind_speed_kmh": 45.2,
            "precipitation_mm": 18.5
        }
    try:
        url = (
            f"https://api.open-meteo.com/v1/forecast?"
            f"latitude={latitude}&longitude={longitude}"
            f"&current=temperature_2m,precipitation,wind_speed_10m"
        )
        response = httpx.get(url, timeout=5.0)
        if response.status_code == 200:
            current = response.json().get("current", {})
            return {
                "location": location_name,
                "temperature_c": current.get("temperature_2m", 16.0),
                "wind_speed_kmh": current.get("wind_speed_10m", 7.0),
                "precipitation_mm": current.get("precipitation", 0.0)
            }
    except Exception:
        pass
    return {"location": location_name, "temperature_c": 16.0, "wind_speed_kmh": 7.4, "precipitation_mm": 0.0}

def fetch_robot_telemetry_data(robot_id: str = "DEUX-UGV-01", scenario: str = "실시간 정상 (Live)") -> dict:
    if scenario == "하드웨어 이상 (배터리 부족/과열)":
        return {
            "robot_id": "DEUX-UGV-01",
            "battery_percent": 15,
            "motor_temp_c": 78.5,
            "lidar_status": "WARNING (Overheat)",
            "ip_rating": "IP54",
            "max_safe_wind_speed_kmh": 35.0
        }
    return {
        "robot_id": "DEUX-UGV-01",
        "battery_percent": 78,
        "motor_temp_c": 42.5,
        "lidar_status": "ACTIVE (Normal)",
        "ip_rating": "IP54",
        "max_safe_wind_speed_kmh": 35.0
    }

# FastMCP 서버용 툴 래퍼
@mcp.tool()
def get_weather(location_name: str = "서울 신대방동", latitude: float = 37.49, longitude: float = 126.92) -> str:
    """특정 지역의 기상 데이터를 가져옵니다."""
    return json.dumps(fetch_weather_data(location_name, latitude, longitude), ensure_ascii=False)

@mcp.tool()
def get_robot_telemetry(robot_id: str = "DEUX-UGV-01") -> str:
    """로봇의 내부 하드웨어 상태를 조회합니다."""
    return json.dumps(fetch_robot_telemetry_data(robot_id), ensure_ascii=False)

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
# 2. UI 렌더링 헬퍼 함수
# ==========================================

def build_telemetry_html(weather_data, robot_data, is_safe=True):
    w = weather_data or {"location": "대기 중", "temperature_c": "--", "wind_speed_kmh": "--", "precipitation_mm": "--"}
    r = robot_data or {"robot_id": "DEUX-UGV-01", "battery_percent": "--", "motor_temp_c": "--", "lidar_status": "STANDBY", "ip_rating": "IP54"}
    
    status_color = "#10B981" if is_safe else "#EF4444"
    status_text = "GO (주행 허가)" if is_safe else "NO-GO (주행 통제)"
    
    batt_val = r.get("battery_percent")
    batt_color = "#10B981" if (isinstance(batt_val, (int, float)) and batt_val > 30) else "#EF4444"
    
    temp_val = r.get("motor_temp_c")
    temp_color = "#EF4444" if (isinstance(temp_val, (int, float)) and temp_val >= 70.0) else "#F8FAFC"
    
    return f"""
    <div style="font-family: 'Pretendard', sans-serif; color: #E2E8F0;">
        <div style="display: flex; justify-content: space-between; align-items: center; background: #1E293B; padding: 14px 20px; border-radius: 12px; border-left: 6px solid {status_color}; margin-bottom: 16px;">
            <div>
                <span style="font-size: 12px; color: #94A3B8; text-transform: uppercase; letter-spacing: 1px;">System Decision</span>
                <div style="font-size: 20px; font-weight: 700; color: {status_color};">{status_text}</div>
            </div>
            <div style="text-align: right;">
                <span style="font-size: 12px; color: #94A3B8;">Target Unit</span>
                <div style="font-size: 15px; font-weight: 600; color: #38BDF8;">{r.get('robot_id')}</div>
            </div>
        </div>

        <div style="display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px;">
            <div style="background: #0F172A; border: 1px solid #334155; padding: 16px; border-radius: 12px;">
                <div style="font-size: 13px; color: #38BDF8; font-weight: 600; margin-bottom: 10px;">🌦️ ENVIRONMENT ({w.get('location')})</div>
                <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
                    <span style="color: #94A3B8;">온도</span>
                    <span style="font-weight: 600;">{w.get('temperature_c')} °C</span>
                </div>
                <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
                    <span style="color: #94A3B8;">풍속 (한계: 35km/h)</span>
                    <span style="font-weight: 600;">{w.get('wind_speed_kmh')} km/h</span>
                </div>
                <div style="display: flex; justify-content: space-between;">
                    <span style="color: #94A3B8;">강수량</span>
                    <span style="font-weight: 600;">{w.get('precipitation_mm')} mm</span>
                </div>
            </div>

            <div style="background: #0F172A; border: 1px solid #334155; padding: 16px; border-radius: 12px;">
                <div style="font-size: 13px; color: #A855F7; font-weight: 600; margin-bottom: 10px;">🤖 ROS 2 TELEMETRY</div>
                <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
                    <span style="color: #94A3B8;">배터리 잔량</span>
                    <span style="font-weight: 700; color: {batt_color};">{batt_val}%</span>
                </div>
                <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
                    <span style="color: #94A3B8;">모터 온도</span>
                    <span style="font-weight: 700; color: {temp_color};">{temp_val} °C</span>
                </div>
                <div style="display: flex; justify-content: space-between;">
                    <span style="color: #94A3B8;">방수 / 센서</span>
                    <span style="font-weight: 600; font-size: 12px;">{r.get('ip_rating')} | {r.get('lidar_status')}</span>
                </div>
            </div>
        </div>
    </div>
    """

# ==========================================
# 3. 에이전트 실행 파이프라인 (무결점 예외 처리)
# ==========================================

def run_mission_planner(audio_filepath, text_input, scenario_mode):
    try:
        user_query = ""
        if audio_filepath is not None:
            with open(audio_filepath, "rb") as audio_file:
                transcript = client.audio.transcriptions.create(model="whisper-1", file=audio_file)
            user_query = transcript.text
        elif text_input and text_input.strip() != "":
            user_query = text_input.strip()
        else:
            return build_telemetry_html(None, None), "질문을 입력해 주세요.", "대기 중...", None

        system_prompt = """
        당신은 야외 필드 로봇의 안전을 총괄하는 AI 미션 플래너입니다.
        반드시 'get_weather'와 'get_robot_telemetry'를 모두 호출해 데이터를 교차 검증하세요.

        [엄격한 안전 판정 기준]
        1. 강수량(precipitation_mm)이 0.0이면 비가 오지 않는 맑은 상태이므로 IP54 등급이어도 주행이 가능합니다. 강수량이 0보다 클 때만 우천 주행 불가 판정을 내리세요.
        2. 풍속(wind_speed_kmh)이 35.0을 초과하면 주행 불가 판정을 내리세요.
        3. 배터리(battery_percent)가 30% 이하이거나 모터 온도(motor_temp_c)가 70도를 넘으면 하드웨어 위험으로 주행 불가 판정을 내리세요.
        4. 위 결격 사유가 없다면 주행 허가 판정을 내리세요.

        답변 맨 앞은 반드시 '[GO]' 또는 '[NO-GO]'로 시작하고, 현장 엔지니어에게 브리핑하듯 2~3문장으로 간결하게 작성하세요.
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
        raw_logs = [f"▶ Mode: {scenario_mode}", f"▶ Command: {user_query}"]

        if response_message.tool_calls:
            messages.append(response_message)
            for tool_call in response_message.tool_calls:
                func_name = tool_call.function.name
                try:
                    func_args = json.loads(tool_call.function.arguments or "{}")
                except Exception:
                    func_args = {}
                
                if func_name == "get_weather":
                    weather_dict = fetch_weather_data(
                        location_name=func_args.get("location_name", "서울 신대방동"),
                        latitude=func_args.get("latitude", 37.49),
                        longitude=func_args.get("longitude", 126.92),
                        scenario=scenario_mode
                    )
                    res_str = json.dumps(weather_dict, ensure_ascii=False)
                elif func_name == "get_robot_telemetry":
                    robot_dict = fetch_robot_telemetry_data(
                        robot_id="DEUX-UGV-01",
                        scenario=scenario_mode
                    )
                    res_str = json.dumps(robot_dict, ensure_ascii=False)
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

        # 혹시 LLM이 두 툴 중 하나라도 누락했을 경우 UI 표시를 위해 자동 보완
        if weather_dict is None:
            weather_dict = fetch_weather_data(scenario=scenario_mode)
        if robot_dict is None:
            robot_dict = fetch_robot_telemetry_data(scenario=scenario_mode)

        is_safe = not ("[NO-GO]" in answer_text)
        clean_answer = answer_text.replace("[GO]", "").replace("[NO-GO]", "").strip()

        # 파일 충돌 방지를 위해 고유 파일명으로 TTS 생성
        output_audio_path = f"output_{uuid.uuid4().hex[:6]}.mp3"
        with client.audio.speech.with_streaming_response.create(
            model="gpt-4o-mini-tts",
            voice="onyx",
            input=clean_answer
        ) as tts_response:
            tts_response.stream_to_file(output_audio_path)

        dashboard_html = build_telemetry_html(weather_dict, robot_dict, is_safe)
        return dashboard_html, clean_answer, "\n".join(raw_logs), output_audio_path

    except Exception as e:
        err_w = fetch_weather_data(scenario=scenario_mode)
        err_r = fetch_robot_telemetry_data(scenario=scenario_mode)
        return build_telemetry_html(err_w, err_r, False), f"시스템 처리 중 예외 발생: {str(e)}", f"Error: {str(e)}", None

# ==========================================
# 4. 모던 관제 센터 테마 UI
# ==========================================

custom_css = """
body, .gradio-container { background-color: #0B0F19 !important; color: #F8FAFC !important; }
.header-box { background: linear-gradient(90deg, #0F172A 0%, #1E293B 100%); padding: 20px 24px; border-radius: 14px; border: 1px solid #334155; margin-bottom: 16px; }
.primary-btn { background: linear-gradient(135deg, #0284C7 0%, #2563EB 100%) !important; color: white !important; border: none !important; font-weight: 600 !important; border-radius: 10px !important; }
"""

with gr.Blocks(theme=gr.themes.Base(primary_hue="sky", neutral_hue="slate"), css=custom_css, title="SSS Robotics Mission Planner") as demo:
    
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
        with gr.Column(scale=4):
            gr.Markdown("### 🎙️ Operator Command")
            scenario_radio = gr.Radio(
                choices=["실시간 정상 (Live)", "악천후 시뮬레이션 (폭우/강풍)", "하드웨어 이상 (배터리 부족/과열)"],
                value="실시간 정상 (Live)",
                label="🧪 테스트 시나리오 주입 (Sim Mode)"
            )
            text_input = gr.Textbox(
                label="Mission Query (Text)", 
                value="오늘 밖에 로봇 주행 테스트 가능한지 확인해줘",
                lines=2
            )
            audio_input = gr.Audio(sources=["microphone"], type="filepath", label="Voice Command (STT)")
            submit_btn = gr.Button("⚡ 안전 진단 및 미션 플래닝 실행", elem_classes="primary-btn", size="lg")
            
            with gr.Accordion("📡 Raw MCP & Tool Call Logs", open=True):
                raw_log_output = gr.Code(label="System Logs", language="shell", lines=5)

        with gr.Column(scale=6):
            gr.Markdown("### 📊 Telemetry & Safety Status")
            telemetry_html_output = gr.HTML(value=build_telemetry_html(None, None, True))
            briefing_output = gr.Textbox(label="AI Mission Planner Briefing", lines=3, interactive=False)
            audio_output = gr.Audio(label="Voice Briefing (TTS)", autoplay=True)

    submit_btn.click(
        fn=run_mission_planner,
        inputs=[audio_input, text_input, scenario_radio],
        outputs=[telemetry_html_output, briefing_output, raw_log_output, audio_output]
    )

if __name__ == "__main__":
    demo.launch()