
import os
import asyncio
from datetime import datetime

from dotenv import load_dotenv

from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)
from telegram.request import HTTPXRequest

load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not TELEGRAM_TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN is missing in .env")

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is missing in .env")

from agents.coordinator import coordinator


# Send long responses in smaller messages
async def send_long_message(update, message):

    message = str(message).strip()

    if not message:
        message = "Sorry, I couldn't generate a response. Please try again."

    for start in range(0, len(message), 4000):
        await update.message.reply_text(
            message[start:start + 4000]
        )


# Welcome message
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    context.user_data.clear()

    await update.message.reply_text(
        "Hey! 👋 Welcome to AstroGuide AI. 🔮\n\n"
        "I'm your friendly Vedic Astrology Assistant.\n\n"
        "You can chat with me and ask questions about:\n"
        "• Astrology\n"
        "• Nakshatras and Rasis\n"
        "• Planets and their meanings\n"
        "• Birth Charts\n"
        "• General questions too!\n\n"
        "How can I help you today? 😊"
    )


# Start personal birth chart
async def chart(update: Update, context: ContextTypes.DEFAULT_TYPE):

    context.user_data["step"] = "date"

    await update.message.reply_text(
        "Let's prepare your personal birth chart! ✨\n\n"
        "STEP 1: Enter your Date of Birth.\n\n"
        "Format: DD-MM-YYYY\n"
        "Example: 15-08-2005"
    )


# Cancel birth chart process
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):

    context.user_data.pop("step", None)

    await update.message.reply_text(
        "Your birth chart process has been cancelled. 😊\n\n"
        "You can continue chatting with me.\n"
        "Use /chart whenever you want your personal birth chart."
    )


# Collect birth details
async def collect_details(update, context):

    user_input = update.message.text.strip()
    step = context.user_data.get("step")

    if step == "date":

        try:
            datetime.strptime(user_input, "%d-%m-%Y")

            context.user_data["dob"] = user_input
            context.user_data["step"] = "time"

            await update.message.reply_text(
                "STEP 2: Enter your exact birth time.\n\n"
                "Examples: 07:30 AM or 19:30\n\n"
                "Please enter your local birth time."
            )

        except ValueError:

            await update.message.reply_text(
                "Invalid date format.\n"
                "Please enter your date in DD-MM-YYYY format."
            )

    elif step == "time":

        from tools import parse_birth_datetime

        try:
            parse_birth_datetime(
                context.user_data["dob"],
                user_input
            )

            context.user_data["birth_time"] = user_input
            context.user_data["step"] = "place"

            await update.message.reply_text(
                "STEP 3: Enter your birthplace.\n\n"
                "Example: Kakinada, Andhra Pradesh, India\n\n"
                "You don't need to enter your timezone."
            )

        except ValueError:

            await update.message.reply_text(
                "Invalid time format.\n"
                "Please enter a time like 07:30 AM or 19:30."
            )

    elif step == "place":

        if not user_input:
            await update.message.reply_text(
                "Please enter a valid birthplace."
            )
            return

        context.user_data["place"] = user_input
        context.user_data["step"] = "processing"

        await update.message.reply_text(
            "Thank you! 🌟\n\n"
            "Agent 1 is calculating your birth chart.\n"
            "Agent 2 is preparing your interpretation.\n\n"
            "Please wait..."
        )

        await generate_birth_chart(update, context)


# Generate birth chart using coordinator
async def generate_birth_chart(update, context):

    dob = context.user_data["dob"]
    birth_time = context.user_data["birth_time"]
    place = context.user_data["place"]

    try:

        result = await asyncio.to_thread(
            coordinator.generate_birth_chart,
            dob,
            birth_time,
            place
        )

        if isinstance(result, str):

            if result.startswith("CALCULATION_ERROR:"):
                context.user_data.pop("step", None)
                await send_long_message(update, result)
                return

            raise ValueError(result)

        if not isinstance(result, dict):
            raise ValueError("Invalid Coordinator response.")

        birth_report = result.get("birth_chart")
        explanation = result.get("interpretation")

        if not birth_report or not explanation:
            raise ValueError(
                "Birth chart or interpretation is missing."
            )

        # Save chart for future questions
        context.user_data["birth_report"] = birth_report
        context.user_data["step"] = "completed"

        await update.message.reply_text(
            "Your birth chart is ready! ✨\n\n"
            "Birth Chart Agent: Completed ✅\n"
            "Interpretation Agent: Completed ✅"
        )

        await send_long_message(update, explanation)

        await update.message.reply_text(
            "You can now ask me questions about your birth chart. 🔮"
        )

    except Exception as error:

        context.user_data.pop("step", None)

        await update.message.reply_text(
            "Sorry! Something went wrong.\n\n"
            f"{str(error)}\n\n"
            "Please try again using /chart."
        )


# Handle normal messages and questions
async def ask_question(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user_message = update.message.text.strip()

    if not user_message:
        return

    step = context.user_data.get("step")

    # Continue birth detail collection
    if step in ["date", "time", "place"]:
        await collect_details(update, context)
        return

    # Chart is currently being generated
    if step == "processing":

        await update.message.reply_text(
            "Your birth chart is being prepared. Please wait. ⏳"
        )
        return

    # Send the user's actual question to the coordinator
    birth_chart = context.user_data.get("birth_report")

    try:

        result = await asyncio.to_thread(
            coordinator.process_message,
            birth_chart,
            user_message
        )

        if not isinstance(result, dict):
            raise ValueError("Invalid response from coordinator.")

        action = result.get("action")
        response = result.get("response")

        if action == "START_CHART":

            context.user_data["step"] = "date"

        await send_long_message(update, response)

    except Exception as error:

        print("Chat Error:", error)

        await update.message.reply_text(
            "Sorry! I couldn't process your question right now.\n"
            "Please try again."
        )


# Main Telegram bot
def main():

    request = HTTPXRequest(
        connection_pool_size=8,
        connect_timeout=60,
        read_timeout=60,
        write_timeout=60,
        pool_timeout=60
    )

    app = (
        ApplicationBuilder()
        .token(TELEGRAM_TOKEN)
        .request(request)
        .build()
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("chart", chart))
    app.add_handler(CommandHandler("cancel", cancel))

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            ask_question
        )
    )

    print("AstroGuide AI Conversational Multi-Agent Bot is running...")

    app.run_polling()


if __name__ == "__main__":
    main()
