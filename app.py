
import os
import uuid
from datetime import datetime

from flask import Flask, render_template, request, jsonify, session
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv(
    "FLASK_SECRET_KEY",
    "astroguide-local-secret-key"
)

from agents.coordinator import coordinator

# Store each website user's session separately
user_sessions = {}


def get_user_data():

    if "user_id" not in session:
        session["user_id"] = str(uuid.uuid4())

    user_id = session["user_id"]

    if user_id not in user_sessions:
        user_sessions[user_id] = {
            "step": None,
            "birth_report": None,
            "dob": None,
            "birth_time": None,
            "place": None
        }

    return user_sessions[user_id]


# Home page
@app.route("/")
def home():
    return render_template("index.html")


# Reset chat and user data
@app.route("/reset", methods=["POST"])
def reset_chat():

    user_data = get_user_data()

    user_data["step"] = None
    user_data["birth_report"] = None
    user_data["dob"] = None
    user_data["birth_time"] = None
    user_data["place"] = None

    return jsonify({
        "response": "New chat started successfully!"
    })


# Chat API
@app.route("/chat", methods=["POST"])
def chat():

    try:
        data = request.get_json(silent=True) or {}
        message = data.get("message", "").strip()

        if not message:
            return jsonify({
                "response": "Please enter a message."
            }), 400

        user_data = get_user_data()
        step = user_data["step"]

        # Step 1: Date of birth
        if step == "date":

            try:
                datetime.strptime(message, "%d-%m-%Y")

                user_data["dob"] = message
                user_data["step"] = "time"

                return jsonify({
                    "response": (
                        "Great! ✨ Now enter your exact birth time.\n\n"
                        "Example: 07:30 AM or 19:30"
                    )
                })

            except ValueError:

                return jsonify({
                    "response": "Invalid date. Please use DD-MM-YYYY format."
                })

        # Step 2: Birth time
        if step == "time":

            from tools import parse_birth_datetime

            try:
                parse_birth_datetime(user_data["dob"], message)

                user_data["birth_time"] = message
                user_data["step"] = "place"

                return jsonify({
                    "response": (
                        "Thank you! 🌟 Now enter your birthplace.\n\n"
                        "Example: Kakinada, Andhra Pradesh, India"
                    )
                })

            except ValueError:

                return jsonify({
                    "response": "Invalid time. Please enter 07:30 AM or 19:30."
                })

        # Step 3: Birthplace and chart calculation
        if step == "place":

            user_data["place"] = message
            user_data["step"] = "processing"

            result = coordinator.generate_birth_chart(
                user_data["dob"],
                user_data["birth_time"],
                user_data["place"]
            )

            if isinstance(result, str):
                user_data["step"] = None

                return jsonify({
                    "response": result
                })

            if not isinstance(result, dict):
                user_data["step"] = None

                return jsonify({
                    "response": "Unable to generate the birth chart. Please try again."
                }), 500

            birth_report = result.get("birth_chart")
            explanation = result.get("interpretation")

            if not birth_report or not explanation:
                user_data["step"] = None

                return jsonify({
                    "response": "Birth chart information is incomplete. Please try again."
                }), 500

            user_data["birth_report"] = birth_report
            user_data["step"] = None

            return jsonify({
                "response": (
                    "Your birth chart is ready! ✨\n\n"
                    + str(explanation)
                    + "\n\nYou can now ask follow-up questions about your birth chart."
                )
            })

        # Normal chat and intent detection
        result = coordinator.process_message(
            user_data["birth_report"],
            message
        )

        action = result.get("action")
        response = result.get(
            "response",
            "Sorry, I couldn't generate a response."
        )

        if action == "START_CHART":
            user_data["step"] = "date"

        return jsonify({
            "response": response
        })

    except Exception as error:

        print("Website Chat Error:", error)

        user_data = get_user_data()

        if user_data["step"] == "processing":
            user_data["step"] = None

        return jsonify({
            "response": "Sorry! Something went wrong. Please try again."
        }), 500


# Start website
if __name__ == "__main__":

    print("AstroGuide AI Website is running...")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
