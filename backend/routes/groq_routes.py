from flask import Blueprint, jsonify, request
import os
from groq import Groq

groq_bp = Blueprint('groq_bp', __name__)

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
        
        methane = float(mine_data.get('methane_ppm') or 0)
        co = float(mine_data.get('co_ppm') or 0)
        temp = float(mine_data.get('temperature_c') or 0)
        humidity = float(mine_data.get('humidity_percent') or 0)
        smoke = float(mine_data.get('smoke_ppm') or 0)

        def label(val, warn, danger):
            if val >= danger:
                return "DANGER"
            if val >= warn:
                return "WARNING (above safe limit)"
            return "SAFE"

        ch4_state = label(methane, 3800, 4500)
        co_state = label(co, 400, 500)
        temp_state = label(temp, 38, 45)
        hum_state = label(humidity, 90, 95)
        smoke_state = label(smoke, 3500, 4200)
        overall = mine_data.get('status') or "SAFE"

        prompt = f"""
        You are a coal mine safety expert AI assistant for BCCL (Bharat Coking Coal Limited), India.

        Analyze this sensor snapshot from {mine_data.get('mine_name')} ({mine_data.get('location')}):
        - Methane (CH4): {methane} PPM -> {ch4_state} (safe < 3800, warning >= 3800, danger >= 4500)
        - Carbon Monoxide (CO): {co} PPM -> {co_state} (safe < 400, warning >= 400, danger >= 500)
        - Temperature: {temp}°C -> {temp_state} (safe < 38, warning >= 38, danger >= 45)
        - Humidity: {humidity}% -> {hum_state} (safe < 90, warning >= 90, danger >= 95)
        - Smoke: {smoke} PPM -> {smoke_state} (safe < 3500, warning >= 3500, danger >= 4200)
        - Overall Status: {overall}
        - Active Workers Underground: {mine_data.get('active_workers')}

        Write a simple safety insight in 3-4 sentences (60-80 words, plain English, respectful tone, no bullet points).
        State the exact Overall Status accurately. Mention specifically which gas(es) are in WARNING or DANGER (if any) and never call a WARNING/DANGER reading safe or below threshold. If all readings are SAFE, state clearly that gas levels are normal and safe. Give one practical recommendation.
        """
        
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
