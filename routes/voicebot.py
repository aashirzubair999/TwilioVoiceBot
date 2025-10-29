from flask import Blueprint, request, Response, session
from twilio.twiml.voice_response import VoiceResponse, Gather
from twilio.rest import Client
from openai import OpenAI
import os

voicebot_bp = Blueprint("voicebot", __name__, url_prefix="/voicebot")

# Configure OpenAI (new way for openai>=1.0.0)
client_openai = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# In-memory conversation store
conversations = {}

GOODBYE_KEYWORDS = ["goodbye", "bye", "hangup", "exit", "end", "take care"]

@voicebot_bp.route("/voice", methods=["GET", "POST"])
def voice():
    call_sid = request.values.get("CallSid")
    speech = request.values.get("SpeechResult", "")
    from_number = request.values.get("From")

    # Each call gets a unique session based on CallSid
    if call_sid not in conversations:
        conversations[call_sid] = []

    resp = VoiceResponse()

    # First connection (no speech yet)
    if not speech:
        welcome = "Hello! I am your AI voice assistant. How can I help you today?"
        conversations[call_sid].append({"role": "assistant", "text": welcome})

        gather = Gather(input="speech", action="/voicebot/voice", method="POST", timeout=5)
        gather.say(welcome)
        resp.append(gather)

        resp.say("I didn't hear anything. Goodbye!")
        resp.hangup()
        return Response(str(resp), mimetype="application/xml")

    # Add user message
    conversations[call_sid].append({"role": "user", "text": speech})

    # Goodbye check
    if any(word in speech.lower() for word in GOODBYE_KEYWORDS):
        goodbye = "Goodbye! Thank you for talking to me. I'll now end this call."
        conversations[call_sid].append({"role": "assistant", "text": goodbye})
        resp.say(goodbye)
        resp.hangup()

        # Send SMS to confirm call ended
        try:
            client_twilio = Client(os.getenv["TWILIO_ACCOUNT_SID"], os.environ["TWILIO_AUTH_TOKEN"])
            client_twilio.messages.create(
                to=os.environ["MY_PHONE_NUMBER"],
                from_=os.environ["TWILIO_PHONE_NUMBER"],
                body=f"Call with {from_number} has ended (Session: {call_sid})"
            )
        except Exception as e:
            print("Error sending SMS:", e)

        return Response(str(resp), mimetype="application/xml")

    # Otherwise, chat with OpenAI (new API)
    history = conversations[call_sid]
    try:
        # Build messages from history
        messages = []
        for m in history:
            messages.append({
                "role": m["role"],
                "content": m["text"]
            })

        
        response = client_openai.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            max_tokens=150,
            temperature=0.6
        )
        reply = response.choices[0].message.content.strip()
    except Exception as e:
        reply = "Sorry, I am having trouble responding right now."
        print("OpenAI Error:", e)

    conversations[call_sid].append({"role": "assistant", "text": reply})

    # Respond with TwiML
    gather = Gather(input="speech", action="/voicebot/voice", method="POST", timeout=5)
    gather.say(reply)
    resp.append(gather)

    resp.say("If you want to end the call, say goodbye.")
    return Response(str(resp), mimetype="application/xml")