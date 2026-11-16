# 음성 기반 필드 로봇 작업 플래너 (Voice-Assisted Field Robot Mission Planner)

## Overview
음성 기반 필드 로봇 작업 플래너는 야외 자율주행 로봇이나 스마트팜 로봇의 안전한 작업 환경을 사전에 판단하기 위한 음성 인터페이스 에이전트 시스템입니다. 
사용자가 음성이나 텍스트로 질문하면, LLM 에이전트가 스스로 판단하여 실시간 기상 데이터(Open-Meteo API)와 로봇 내부 하드웨어 상태(가상 ROS 2 Telemetry)를 수집하고, 교차 검증을 통해 야외 작업 가능 여부를 음성으로 브리핑합니다.

## Planning Intent & Audience (기획 의도 및 타겟 독자)
- 무엇을 위함인가: 현장에서 로봇을 운용하는 작업자나 테스트 엔지니어가 직관적인 자연어(음성)만으로 기상 악화나 하드웨어 이상에 따른 안전사고를 예방할 수 있도록 돕기 위해 기획했습니다.
- 기획 의도: 로봇 하드웨어의 제어만큼 중요한 것이 '작업 환경의 안전성을 판단하는 인지(Cognition) 및 의사결정 파이프라인'입니다. 현재 다룰 수 있는 STT/TTS, LLM Function Calling, FastMCP 기술을 조합해 현장 친화적인 안전 진단 인터페이스부터 직접 구현해 보았습니다.

## Features
- Multi-Modal Interface: OpenAI Whisper(STT) 및 TTS를 활용한 음성 입출력 지원
- Autonomous Agent (Function Calling): 사용자 질문을 분석해 필요한 툴(기상 조회, 로봇 상태 조회)을 LLM이 자율적으로 선택 및 호출
- Environment & Hardware Cross-Check: 
  - get_weather: 실시간 온도, 풍속, 강수량 수집 (Open-Meteo API)
  - get_robot_telemetry: 배터리 잔량, 모터 온도, 방수 등급(IP54), 허용 풍속 등 내부 상태 조회 (ROS 2 브릿지 시뮬레이션)
- Web Dashboard: Gradio 기반의 실시간 진단 로그 확인 및 브리핑 컨트롤 패널 제공

## Architecture & Tech Stack
- Language: Python 3.10+
- AI / LLM: OpenAI API (whisper-1, gpt-4o-mini, gpt-4o-mini-tts)
- Agent & Tools: FastMCP, OpenAI Function Calling, httpx
- Web UI: Gradio

## Getting Started

### Prerequisites
- Python 3.10 이상
- OpenAI API Key

### Installation
1. 저장소 클론
git clone https://github.com/acestarkzip/field-robot-mission-planner.git
cd field-robot-mission-planner

2. 의존성 패키지 설치
pip install -r requirements.txt

3. 환경 변수 설정
프로젝트 루트 경로에 .env 파일을 생성하고 API 키를 입력합니다.
OPENAI_API_KEY="your_api_key_here"

### Usage
python main.py

실행 후 출력되는 로컬 URL(http://127.0.0.1:7860)로 접속하여 마이크로 질문하거나 텍스트를 입력해 안전 진단을 실행합니다.

## Limitations & Future Roadmap (한계점 및 향후 발전 방향)
- 현재의 한계점 (A): 현재 버전의 로봇 하드웨어 상태 조회(get_robot_telemetry)는 시뮬레이션된 더미 데이터를 반환하며, 정적인 기상 데이터와 기본적인 스펙 대조만 수행합니다.
- 추가할 기술 (B): 향후 이 파이프라인에 실제 ROS 2 통신 브릿지(rclpy)를 연동하여 실시간 센서 토픽(/battery_state, /diagnostics)을 구독하게 만들고, 로봇 카메라 기반의 Vision AI 데이터를 결합한다면,
- 궁극적인 목표 서비스 (C & D): 작업 중 기상 악화나 배터리 부족 감지 시 로봇이 스스로 복귀 노드를 실행하는 '능동형 필드 로봇 관제 시스템(Fleet Management System)'이나, 수집된 현실 기상 데이터를 NVIDIA Isaac Sim 환경에 실시간으로 동기화하여 사전 주행 테스트를 수행하는 '디지털 트윈 안전 검증 플랫폼'으로 발전시킬 수 있습니다.

## Author
- GitHub: https://github.com/acestarkzip
