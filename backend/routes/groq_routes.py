from flask import Blueprint, jsonify, request
import os
from groq import Groq
from utils.thresholds import THRESHOLDS, get_overall_status

groq_bp = Blueprint('groq_bp', __name__)


def label_reading(sensor_key, value):
    t = THRESHOLDS[sensor_key]
    if value >= t["danger"]:
        return "DANGER"
    if value >= t["warning"]:
        return "WARNING (above safe limit)"
    return "SAFE"


def build_safety_prompt(mine_data):
    methane = float(mine_data.get('methane_ppm') or 0)
    co = float(mine_data.get('co_ppm') or 0)
    temp = float(mine_data.get('temperature_c') or 0)
    humidity = float(mine_data.get('humidity_percent') or 0)
    smoke = float(mine_data.get('smoke_ppm') or 0)
    fire_detected = bool(mine_data.get('fire_detected', False))

    ch4_t = THRESHOLDS["methane_ppm"]
    co_t = THRESHOLDS["co_ppm"]
    temp_t = THRESHOLDS["temperature_c"]
    hum_t = THRESHOLDS["humidity_percent"]
    smoke_t = THRESHOLDS["smoke_ppm"]

    ch4_state = label_reading("methane_ppm", methane)
    co_state = label_reading("co_ppm", co)
    temp_state = label_reading("temperature_c", temp)
    hum_state = label_reading("humidity_percent", humidity)
    smoke_state = label_reading("smoke_ppm", smoke)
    computed = get_overall_status(methane, co, temp, humidity, smoke, fire_detected)
    overall = mine_data.get('status') or computed

    return f"""
        You are a coal mine safety expert AI assistant for BCCL (Bharat Coking Coal Limited), India.

        Analyze this sensor snapshot from {mine_data.get('mine_name')} ({mine_data.get('location')}):
        - Methane (CH4): {methane} PPM -> {ch4_state} (safe < {ch4_t['warning']}, warning >= {ch4_t['warning']}, danger >= {ch4_t['danger']})
        - Carbon Monoxide (CO): {co} PPM -> {co_state} (safe < {co_t['warning']}, warning >= {co_t['warning']}, danger >= {co_t['danger']})
        - Temperature: {temp}°C -> {temp_state} (safe < {temp_t['warning']}, warning >= {temp_t['warning']}, danger >= {temp_t['danger']})
        - Humidity: {humidity}% -> {hum_state} (safe < {hum_t['warning']}, warning >= {hum_t['warning']}, danger >= {hum_t['danger']})
        - Smoke: {smoke} PPM -> {smoke_state} (safe < {smoke_t['warning']}, warning >= {smoke_t['warning']}, danger >= {smoke_t['danger']})
        - Overall Status: {overall}
        - Active Workers Underground: {mine_data.get('active_workers')}

        Write a simple safety insight in 3-4 sentences (60-80 words, plain English, respectful tone, no bullet points).
        State the exact Overall Status accurately. Mention specifically which gas(es) are in WARNING or DANGER (if any) and never call a WARNING/DANGER reading safe or below threshold. If all readings are SAFE, state clearly that gas levels are normal and safe. Give one practical recommendation.
        """


# Initialize Groq client
client = None
try:
    groq_api_key = os.environ.get("GROQ_API_KEY")
    if groq_api_key:
        client = Groq(api_key=groq_api_key, timeout=8.0)
except Exception as e:
    print(f"Error initializing Groq: {e}")

@groq_bp.route('/api/groq/insight', methods=['POST'])
def get_insight():
    if not client:
        return jsonify({"error": "Groq API key not configured properly"}), 500
        
    try:
        mine_data = request.json
        prompt = build_safety_prompt(mine_data)
        
        chat_completion = client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model="qwen/qwen3.8-27b",
            max_tokens=250,
            temperature=0.1
        )
        
        insight = chat_completion.choices[0].message.content
        return jsonify({"insight": insight})
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500
