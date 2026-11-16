# field-robot-mission-planner
음성 기반 필드 로봇 작업 플래너 (Voice-Assisted Field Robot Mission Planner)


# Voice-Assisted Field Robot Mission Planner

## Overview
음성 기반 필드 로봇 작업 플래너는 야외 자율주행 로봇이나 스마트팜 로봇의 안전한 작업 환경을 사전에 판단하기 위한 음성 인터페이스 에이전트 시스템입니다. 
사용자가 자연어로 질문하면, LLM과 FastMCP를 통해 실시간 기상 데이터를 수집하고 로봇의 야외 작업 가능 여부를 판단하여 음성으로 피드백합니다.

## Features
- Voice-to-Text (STT): 사용자의 음성 명령을 텍스트로 변환 (OpenAI Whisper)
- Environment Data Fetching: FastMCP 기반의 실시간 날씨 데이터 수집 (Open-Meteo API)
- LLM Agent: 수집된 환경 데이터를 바탕으로 로봇의 주행 및 작업 안전성 판단 (OpenAI GPT-4o)
- Text-to-Voice (TTS): 판단 결과를 작업자에게 자연스러운 음성으로 안내 (OpenAI TTS)

## Architecture & Tech Stack
- Language: Python 3.10+
- AI / LLM: OpenAI API (STT, TTS, GPT-4o)
- Agent Framework: FastMCP
- OS Environment: Ubuntu (WSL2) or Windows 11

## Getting Started

### Prerequisites
- Python 3.10 이상
- OpenAI API Key
- 마이크 및 스피커 (STT/TTS 테스트용)

### Installation
1. 저장소 클론
git clone https://github.com/sssrobotics/field-robot-mission-planner.git
cd field-robot-mission-planner

2. 의존성 패키지 설치
pip install -r requirements.txt

3. 환경 변수 설정
.env 파일을 생성하고 API 키를 입력합니다.
OPENAI_API_KEY="your_api_key_here"

### Usage
python main.py

프로그램 실행 후 마이크에 대고 "오늘 비가 오는데 로봇 주행 테스트를 해도 될까?" 라고 질문하면 시스템이 날씨 데이터를 분석하여 음성으로 답변합니다.

## Roadmap (Future Works)
현재는 외부 기상 API에만 의존하여 환경을 판단하지만, 향후 아래 기능을 추가하여 시스템을 고도화할 예정입니다.
- [ ] ROS 2 브릿지 연동: 로봇 내부 배터리 및 하드웨어 상태 데이터 결합
- [ ] Vision AI 통합: 로봇 카메라 기반의 주변 환경 인식 데이터 추가
- [ ] Isaac Sim 연동: 수집된 날씨 및 환경 데이터를 기반으로 한 물리 시뮬레이션 디지털 트윈 동기화

## Author
- GitHub: https://github.com/sssrobotics