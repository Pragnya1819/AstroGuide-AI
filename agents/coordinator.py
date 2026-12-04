
from agents.birth_chart_agent import birth_chart_agent
from agents.interpretation_agent import interpretation_agent
from agents.chat_agent import chat_agent


class AstroGuideCoordinator:

    def __init__(self):
        self.name = "AstroGuide Multi-Agent Coordinator"

    def generate_birth_chart(self, dob, birth_time, place):

        chart = birth_chart_agent.run(
            dob,
            birth_time,
            place
        )

        if isinstance(chart, str) and chart.startswith("CALCULATION_ERROR:"):
            return chart

        interpretation = interpretation_agent.run(chart)

        return {
            "birth_chart": chart,
            "interpretation": interpretation
        }

    def process_message(self, birth_chart, message):

        # Decide which workflow is needed
        intent = chat_agent.detect_intent(message)

        if intent == "CHART":
            return {
                "action": "START_CHART",
                "response": (
                    "Wonderful! ✨ Let's prepare your personal "
                    "Vedic birth chart.\n\n"
                    "STEP 1: Please enter your Date of Birth.\n\n"
                    "Format: DD-MM-YYYY\n"
                    "Example: 15-08-2005"
                )
            }

        if intent == "CLARIFY":
            return {
                "action": "CHAT",
                "response": (
                    "I'd be happy to help! 🔮\n\n"
                    "Would you like to:\n"
                    "1. Learn about astrology in general?\n"
                    "2. Generate your personal birth chart?\n\n"
                    "If you want your personal birth chart, "
                    "just tell me and we can get started."
                )
            }

        # General conversation or astrology question
        answer = chat_agent.run(
            birth_chart,
            message
        )

        return {
            "action": "CHAT",
            "response": answer
        }

    def answer_question(self, birth_chart, question):

        return chat_agent.run(
            birth_chart,
            question
        )


coordinator = AstroGuideCoordinator()
