from tools import calculate_vedic_birth_details


class BirthChartAgent:

    def __init__(self):
        self.name = "Birth Chart Agent"

    def run(self, date_of_birth, time_of_birth, place_of_birth):

        print(f"{self.name} is calculating the birth chart...")

        result = calculate_vedic_birth_details.invoke({
            "date_of_birth": date_of_birth,
            "time_of_birth": time_of_birth,
            "place_of_birth": place_of_birth
        })

        if isinstance(result, str) and result.startswith("CALCULATION_ERROR:"):
            return result

        return result


birth_chart_agent = BirthChartAgent()