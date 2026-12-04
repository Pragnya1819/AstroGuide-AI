
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import traceback

import swisseph as swe
from geopy.geocoders import Nominatim
from timezonefinder import timezone_at
from langchain.tools import tool


# -----------------------------------
# 1. ASTROLOGY DATA
# -----------------------------------

NAKSHATRAS = [
    "Ashwini", "Bharani", "Krittika", "Rohini",
    "Mrigashira", "Ardra", "Punarvasu", "Pushya",
    "Ashlesha", "Magha", "Purva Phalguni",
    "Uttara Phalguni", "Hasta", "Chitra",
    "Swati", "Vishakha", "Anuradha", "Jyeshtha",
    "Mula", "Purva Ashadha", "Uttara Ashadha",
    "Shravana", "Dhanishta", "Shatabhisha",
    "Purva Bhadrapada", "Uttara Bhadrapada",
    "Revati"
]

RASHIS = [
    "Mesha (Aries)",
    "Vrishabha (Taurus)",
    "Mithuna (Gemini)",
    "Karka (Cancer)",
    "Simha (Leo)",
    "Kanya (Virgo)",
    "Tula (Libra)",
    "Vrischika (Scorpio)",
    "Dhanu (Sagittarius)",
    "Makara (Capricorn)",
    "Kumbha (Aquarius)",
    "Meena (Pisces)"
]

WESTERN_SIGNS = [
    "Aries", "Taurus", "Gemini", "Cancer",
    "Leo", "Virgo", "Libra", "Scorpio",
    "Sagittarius", "Capricorn", "Aquarius",
    "Pisces"
]

PLACE_FALLBACKS = {
    "kakinada": (
        16.9891,
        82.2475,
        "Asia/Kolkata",
        "Kakinada, Andhra Pradesh, India"
    )
}


# -----------------------------------
# 2. FIND BIRTHPLACE AND TIMEZONE
# -----------------------------------

def get_location_details(place_name):

    cleaned_place = place_name.strip()

    if not cleaned_place:
        raise ValueError("Please enter your birthplace.")

    try:
        geolocator = Nominatim(
            user_agent="AstroGuideAI_BirthChart_App"
        )

        location = geolocator.geocode(
            cleaned_place,
            exactly_one=True,
            timeout=20,
            language="en"
        )

        if location is not None:

            latitude = float(location.latitude)
            longitude = float(location.longitude)

            tz_name = timezone_at(
                lat=latitude,
                lng=longitude
            )

            if tz_name:
                ZoneInfo(tz_name)

                return (
                    latitude,
                    longitude,
                    tz_name,
                    location.address
                )

    except Exception:
        pass

    # Known fallback locations
    lower_place = cleaned_place.lower()

    for city, details in PLACE_FALLBACKS.items():

        if city in lower_place:

            latitude, longitude, tz_name, address = details

            return (
                latitude,
                longitude,
                tz_name,
                address
            )

    raise ValueError(
        "Birthplace could not be identified. "
        "Enter city, state/province and country."
    )


# -----------------------------------
# 3. PARSE DATE AND TIME
# -----------------------------------

def parse_birth_datetime(date_text, time_text):

    birth_date = datetime.strptime(
        date_text.strip(),
        "%d-%m-%Y"
    ).date()

    time_text = time_text.strip().upper()

    formats = [
        "%I:%M %p",
        "%I:%M:%S %p",
        "%H:%M",
        "%H:%M:%S"
    ]

    for fmt in formats:

        try:
            birth_time = datetime.strptime(
                time_text,
                fmt
            ).time()

            return birth_date, birth_time

        except ValueError:
            continue

    raise ValueError(
        "Invalid time. Use 07:30 AM or 19:30."
    )


# -----------------------------------
# 4. PLANET CALCULATION
# -----------------------------------

def calculate_planet(planet_id, julian_day, flags):

    result = swe.calc_ut(
        julian_day,
        planet_id,
        flags
    )

    # Read the returned coordinates without unpacking
    data = result[0]

    longitude = float(data[0]) % 360

    return longitude


# -----------------------------------
# 5. CALCULATE ASCENDANT
# -----------------------------------

def calculate_ascendant(julian_day, latitude, longitude):

    errors = []

    for house_system in (b'P', b'W'):

        try:

            result = swe.houses_ex(
                julian_day,
                latitude,
                longitude,
                house_system,
                swe.FLG_SIDEREAL
            )

            # First item = house cusps
            # Second item = astronomical points
            if len(result) < 2:
                raise ValueError(
                    "Unexpected house calculation result."
                )

            ascmc = result[1]

            return float(ascmc[0]) % 360

        except Exception as error:
            errors.append(str(error))

    raise ValueError(
        "Ascendant calculation failed: "
        + " | ".join(errors)
    )


# -----------------------------------
# 6. FORMAT DEGREES
# -----------------------------------

def format_degrees(longitude):

    within_sign = longitude % 30

    degrees = int(within_sign)

    minutes_float = (within_sign - degrees) * 60

    minutes = int(minutes_float)

    seconds = int(
        (minutes_float - minutes) * 60
    )

    return f"{degrees}° {minutes}' {seconds}\""


# -----------------------------------
# 7. MAIN BIRTH CHART TOOL
# -----------------------------------

@tool
def calculate_vedic_birth_details(
    date_of_birth: str,
    time_of_birth: str,
    place_of_birth: str
) -> str:

    """
    Calculate Vedic astrology birth details.

    Date: DD-MM-YYYY
    Time: HH:MM AM/PM or HH:MM
    Place: City, State, Country

    Timezone is detected automatically.
    """

    try:

        # Step 1: Parse birth date and time

        birth_date, birth_time = parse_birth_datetime(
            date_of_birth,
            time_of_birth
        )

        # Step 2: Find location and timezone

        latitude, longitude, tz_name, address = (
            get_location_details(place_of_birth)
        )

        local_timezone = ZoneInfo(tz_name)

        # Step 3: Convert local birth time to UTC

        local_datetime = datetime.combine(
            birth_date,
            birth_time
        ).replace(tzinfo=local_timezone)

        utc_datetime = local_datetime.astimezone(
            timezone.utc
        )

        # Step 4: Calculate Julian Day

        decimal_hour = (
            utc_datetime.hour
            + utc_datetime.minute / 60
            + utc_datetime.second / 3600
            + utc_datetime.microsecond / 3600000000
        )

        julian_day = swe.julday(
            utc_datetime.year,
            utc_datetime.month,
            utc_datetime.day,
            decimal_hour
        )

        # Step 5: Set Lahiri Ayanamsa

        swe.set_sid_mode(
            swe.SIDM_LAHIRI,
            0,
            0
        )

        sidereal_flags = (
            swe.FLG_SWIEPH | swe.FLG_SIDEREAL
        )

        tropical_flags = swe.FLG_SWIEPH

        # Step 6: Calculate Moon longitude

        moon_longitude = calculate_planet(
            swe.MOON,
            julian_day,
            sidereal_flags
        )

        # Step 7: Calculate Nakshatra

        nakshatra_size = 360.0 / 27.0

        nakshatra_index = min(
            26,
            int(moon_longitude / nakshatra_size)
        )

        nakshatra = NAKSHATRAS[nakshatra_index]

        # Step 8: Calculate Pada

        pada_size = nakshatra_size / 4.0

        position_in_nakshatra = (
            moon_longitude % nakshatra_size
        )

        pada = min(
            4,
            int(position_in_nakshatra / pada_size) + 1
        )

        # Step 9: Calculate Moon Rasi

        moon_rasi = RASHIS[
            int(moon_longitude // 30)
        ]

        # Step 10: Calculate Vedic Sun Sign

        sun_longitude = calculate_planet(
            swe.SUN,
            julian_day,
            sidereal_flags
        )

        sun_rashi = RASHIS[
            int(sun_longitude // 30)
        ]

        # Step 11: Calculate Western Tropical Sun Sign

        western_sun_longitude = calculate_planet(
            swe.SUN,
            julian_day,
            tropical_flags
        )

        western_sun_sign = WESTERN_SIGNS[
            int(western_sun_longitude // 30)
        ]

        # Step 12: Calculate Lagna

        ascendant = calculate_ascendant(
            julian_day,
            latitude,
            longitude
        )

        lagna = RASHIS[
            int(ascendant // 30)
        ]

        # Step 13: Calculate planetary positions

        planets = {
            "Sun": swe.SUN,
            "Moon": swe.MOON,
            "Mars": swe.MARS,
            "Mercury": swe.MERCURY,
            "Jupiter": swe.JUPITER,
            "Venus": swe.VENUS,
            "Saturn": swe.SATURN,
            "Rahu (Mean Node)": swe.MEAN_NODE
        }

        planetary_results = []

        for planet_name, planet_id in planets.items():

            degree = calculate_planet(
                planet_id,
                julian_day,
                sidereal_flags
            )

            rashi = RASHIS[
                int(degree // 30)
            ]

            planetary_results.append(
                f"{planet_name}: {rashi}, "
                f"{format_degrees(degree)}"
            )

            # Ketu is opposite Rahu

            if planet_name == "Rahu (Mean Node)":

                ketu_degree = (
                    degree + 180
                ) % 360

                ketu_rashi = RASHIS[
                    int(ketu_degree // 30)
                ]

                planetary_results.append(
                    f"Ketu: {ketu_rashi}, "
                    f"{format_degrees(ketu_degree)}"
                )

        # Step 14: Create final report

        report = f"""
================================
   ASTROGUIDE AI
   VEDIC BIRTH CHART REPORT
================================

BIRTH DETAILS

Date of Birth: {date_of_birth}
Time of Birth: {time_of_birth}
Place of Birth: {address}

Latitude: {latitude}
Longitude: {longitude}
Timezone: {tz_name}

UTC Birth Time: {utc_datetime.isoformat()}

AYANAMSA: Lahiri

================================
ZODIAC AND JANMA DETAILS
================================

Western Sun Sign: {western_sun_sign}

Vedic Sun Sign: {sun_rashi}

Chandra Rasi: {moon_rasi}

Janma Nakshatra: {nakshatra}

Nakshatra Pada: {pada}

Lagna (Ascendant): {lagna}

================================
PLANETARY POSITIONS
================================

{chr(10).join(planetary_results)}

================================
CALCULATION DETAILS
================================

Calculation Engine: Swiss Ephemeris
Vedic System: Sidereal
Ayanamsa: Lahiri

NOTE:
Astrological interpretations are traditional beliefs.
They are not scientifically guaranteed predictions.
"""

        return report

    except Exception:

        return (
            "CALCULATION_ERROR:\n"
            + traceback.format_exc()
        )
