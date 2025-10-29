from flask import Blueprint, request, jsonify, url_for
from twilio.rest import Client
import os

initiate_call_bp = Blueprint('initiate_call', __name__, url_prefix='/call')

@initiate_call_bp.route('/initiate', methods=['POST'])
def initiate_call():
    data = request.get_json()
    to_number = data.get("to")
    if not to_number:
        return jsonify({"error": "missing 'to' number"}), 400

    client = Client(os.getenv('TWILIO_ACCOUNT_SID'), os.getenv('TWILIO_AUTH_TOKEN'))
    from_number = os.getenv("TWILIO_PHONE_NUMBER")

    # VS Code tunnel passes the correct host in X-Forwarded-Host or Host header
    host = request.headers.get('X-Forwarded-Host')
    scheme = request.headers.get('X-Forwarded-Proto')
    print(scheme)
    

    # Build the voice URL manually
    voice_url = f"{scheme}://{host}/voicebot/voice"
    
    try:
        call = client.calls.create(
            to=to_number,
            from_=from_number,
            url=voice_url
        )
        
        return jsonify({
            "message": "Call initiated", 
            "call_sid": call.sid,
            "voice_url": voice_url
        }), 200
    except Exception as e:
        return jsonify({
            "error": str(e),
            "voice_url_attempted": voice_url,
            "host_detected": host,
            "scheme_detected": scheme
        }), 500