from flask import Flask
from dotenv import load_dotenv
import os

# Load .env variables
load_dotenv()

application = Flask(__name__)
application.config['SECRET_KEY'] = os.getenv('SECRET_KEY')  # default session secret

# Register routes
from routes.home import home_bp
from routes.initiate_call import initiate_call_bp
from routes.voicebot import voicebot_bp

application.register_blueprint(home_bp)
application.register_blueprint(initiate_call_bp)
application.register_blueprint(voicebot_bp)

if __name__ == "__main__":
    application.run(debug=True, port=5000)
