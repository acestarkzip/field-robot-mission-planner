# Voice-Assisted Field Robot Mission Planner

An educational AI-agent prototype for assessing outdoor robot mission conditions through voice or text.

## Overview

The system combines live weather observations from Open-Meteo with simulated robot telemetry to generate spoken mission-readiness briefings. It explores a natural-language interface for field operators and robotics test engineers.

## Features

| Feature | Description |
| --- | --- |
| Voice and text interface | OpenAI speech-to-text and text-to-speech |
| Agent orchestration | LLM function calling selects weather and telemetry tools |
| Weather assessment | Temperature, wind speed, and precipitation via Open-Meteo |
| Simulated telemetry | Battery level, motor temperature, IP54 rating, and wind tolerance |
| Dashboard | Gradio interface for diagnostic logs and briefings |

## Architecture

```text
Voice / Text → AI Agent → Weather API + Simulated Telemetry
                       → Assessment → Text / Speech + Gradio UI
```

## Technology stack

Python 3.10+, OpenAI API (whisper-1, gpt-4o-mini, gpt-4o-mini-tts), FastMCP, httpx, Gradio.

## Getting started

```bash
git clone https://github.com/acestarkzip/field-robot-mission-planner.git
cd field-robot-mission-planner
pip install -r requirements.txt
```

Create a local `.env` file:

```env
OPENAI_API_KEY=your_api_key_here
```

Never commit API credentials.

```bash
python main.py
```

Open the local Gradio URL (typically http://127.0.0.1:7860) and submit a voice or text query.

## Limitations and roadmap

- Current telemetry is simulated; no live ROS 2 hardware bridge is implemented.
- Current assessments use basic weather and specification comparisons.
- Future work: ROS 2 telemetry subscriptions, camera-based perception, Isaac Sim weather synchronization, and fleet-management integration.

This prototype is not a validated safety system and must not be used as the sole basis for real-world robot deployment decisions.

## Author

[Ace on GitHub](https://github.com/acestarkzip) · [SSS Robotics](https://www.sssrobotics.com/)
