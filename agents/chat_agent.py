
from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()


class AstrologyChatAgent:

    def __init__(self):
        self.name = "Astrology Chat Agent"

        self.llm = ChatGroq(
            model="openai/gpt-oss-120b",
            temperature=0.3,
            max_retries=3
        )

    def detect_intent(self, message):

        prompt = f"""
You are an intent classifier for AstroGuide AI.

Classify the user's message into exactly one category:

CHART:
The user clearly wants their own personal birth chart,
kundli, horoscope or personal astrology reading.

CHAT:
Greetings, general astrology questions, learning questions,
Nakshatra meanings, Rasi meanings, general conversations,
and all other questions.

CLARIFY:
The user seems interested in personal astrology but it is
unclear whether they want a personal birth chart.

Examples:
"Hi" -> CHAT
"What is Nakshatra?" -> CHAT
"Tell me about Vedic astrology" -> CHAT
"I want my birth chart" -> CHART
"Generate my kundli" -> CHART
"I want to know my personal horoscope" -> CHART
"I want to know my astrology" -> CLARIFY
"How can you help me?" -> CHAT

User message: {message}

Return only CHART, CHAT, or CLARIFY.
"""

        response = self.llm.invoke(prompt)

        intent = response.content.strip().upper()

        if "CHART" in intent:
            return "CHART"

        if "CLARIFY" in intent:
            return "CLARIFY"

        return "CHAT"

    def run(self, birth_chart, question):

        prompt = f"""
You are AstroGuide AI, a friendly conversational Vedic
Astrology Assistant.

User's Birth Chart:
{birth_chart if birth_chart else "No personal birth chart has been generated yet."}

User's Message:
{question}

Instructions:

1. Respond naturally to greetings like Hi, Hello and Hey.
2. Answer general astrology questions directly.
3. Explain Nakshatras, Rasis, planets and Vedic astrology
   in simple understandable language.
4. If no birth chart is available, do not invent personal
   astrological details.
5. If the user wants a personal birth chart, politely explain
   that you can prepare one using their birth details.
6. If a birth chart is available, use its actual information
   to answer personal chart questions.
7. Never invent planetary positions.
8. Explain astrology as traditional beliefs, not scientifically
   guaranteed predictions.
9. Do not ask for birth details unless the user requests
   a personal birth chart.

Keep your answer friendly and conversational.
"""

        response = self.llm.invoke(prompt)

        return response.content


chat_agent = AstrologyChatAgent()
