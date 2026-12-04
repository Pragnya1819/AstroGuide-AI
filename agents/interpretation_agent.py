
import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()


class AstrologyInterpretationAgent:

    def __init__(self):
        self.name = "Astrology Interpretation Agent"

        self.llm = ChatGroq(
            model="openai/gpt-oss-120b",
            temperature=0.2,
            max_retries=3
        )

    def run(self, birth_chart):

        prompt = f"""
        You are an expert Vedic Astrology Interpretation Assistant.

        Analyze the following birth chart:

        {birth_chart}

        Explain the following in simple English:
        1. Janma Nakshatra and its traditional meaning
        2. Nakshatra Pada
        3. Chandra Rasi
        4. Lagna
        5. Planetary positions and their traditional interpretations
        6. General personality characteristics

        Important rules:
        - Use only the birth chart information provided.
        - Never invent planetary positions or missing details.
        - Explain based on traditional Vedic astrology beliefs.
        - Do not present astrology as scientifically proven facts.
        - Use clear headings and simple language.
        """

        response = self.llm.invoke(prompt)

        return response.content


interpretation_agent = AstrologyInterpretationAgent()
