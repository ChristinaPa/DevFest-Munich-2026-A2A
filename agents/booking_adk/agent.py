"""Booking agent (Google ADK + Gemini on Vertex AI, no API key)."""

import os

from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.models import Gemini
from google.genai import types

# Fake flight and hotel inventory, fixed so the demo gives the same answer every time.
# ADK builds each tool's schema from the function signature and docstring.

FLIGHTS = [
    {"flight_id": "LH2009", "airline": "Lufthansa", "origin": "BER", "destination": "MUC",
     "departure": "07:00", "arrival": "08:05", "cabin_class": "economy", "price_eur": 189},
    {"flight_id": "EW8002", "airline": "Eurowings", "origin": "BER", "destination": "MUC",
     "departure": "09:30", "arrival": "10:35", "cabin_class": "economy", "price_eur": 99},
    {"flight_id": "LH2011", "airline": "Lufthansa", "origin": "BER", "destination": "MUC",
     "departure": "08:00", "arrival": "09:05", "cabin_class": "business", "price_eur": 690},
    {"flight_id": "LX1110", "airline": "Swiss", "origin": "ZRH", "destination": "MUC",
     "departure": "07:40", "arrival": "08:35", "cabin_class": "economy", "price_eur": 210},
    {"flight_id": "OS111", "airline": "Austrian Airlines", "origin": "VIE", "destination": "MUC",
     "departure": "06:50", "arrival": "07:55", "cabin_class": "economy", "price_eur": 175},
    {"flight_id": "BA950", "airline": "British Airways", "origin": "LHR", "destination": "MUC",
     "departure": "07:15", "arrival": "10:10", "cabin_class": "economy", "price_eur": 260},
    # Return flights
    {"flight_id": "LH2010", "airline": "Lufthansa", "origin": "MUC", "destination": "BER",
     "departure": "18:30", "arrival": "19:35", "cabin_class": "economy", "price_eur": 179},
    {"flight_id": "EW8003", "airline": "Eurowings", "origin": "MUC", "destination": "BER",
     "departure": "20:15", "arrival": "21:20", "cabin_class": "economy", "price_eur": 89},
    {"flight_id": "LH2012", "airline": "Lufthansa", "origin": "MUC", "destination": "BER",
     "departure": "19:00", "arrival": "20:05", "cabin_class": "business", "price_eur": 650},
]

HOTELS = [
    {"hotel_id": "MUC-ICM", "name": "Hotel Messe Riem", "city": "Munich",
     "distance_to_venue_km": 0.8, "nightly_rate_eur": 165, "rating": 4.2},
    {"hotel_id": "MUC-CTR", "name": "Marienplatz Grand", "city": "Munich",
     "distance_to_venue_km": 11.5, "nightly_rate_eur": 240, "rating": 4.7},
    {"hotel_id": "MUC-BUD", "name": "Budget Inn Trudering", "city": "Munich",
     "distance_to_venue_km": 2.6, "nightly_rate_eur": 95, "rating": 3.6},
    {"hotel_id": "MUC-PRK", "name": "Parkhotel Riem", "city": "Munich",
     "distance_to_venue_km": 1.9, "nightly_rate_eur": 205, "rating": 4.4},
]


def search_flights(origin: str, destination: str, cabin_class: str = "economy",
                   max_price_eur: int = 10_000) -> dict:
    """Search one-way flights between two airports.

    Args:
        origin: IATA code of the departure airport, e.g. "BER".
        destination: IATA code of the arrival airport, e.g. "MUC".
        cabin_class: "economy", "premium_economy" or "business".
        max_price_eur: Only return flights at or below this one-way price.

    Returns:
        A dict with a "flights" list sorted by price (cheapest first).
    """
    results = [
        f for f in FLIGHTS
        if f["origin"] == origin.upper()
        and f["destination"] == destination.upper()
        and f["cabin_class"] == cabin_class.lower()
        and f["price_eur"] <= max_price_eur
    ]
    return {"flights": sorted(results, key=lambda f: f["price_eur"])}


def search_hotels(city: str, nights: int, max_nightly_rate_eur: int = 10_000) -> dict:
    """Search hotels in a city.

    Args:
        city: City name, e.g. "Munich".
        nights: Number of nights to stay.
        max_nightly_rate_eur: Only return hotels at or below this nightly rate.

    Returns:
        A dict with a "hotels" list sorted by distance to the venue, each with
        the total price for the stay.
    """
    results = [
        {**h, "nights": nights, "total_eur": h["nightly_rate_eur"] * nights}
        for h in HOTELS
        if h["city"].lower() == city.lower() and h["nightly_rate_eur"] <= max_nightly_rate_eur
    ]
    return {"hotels": sorted(results, key=lambda h: h["distance_to_venue_km"])}


load_dotenv()
os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "TRUE")

root_agent = Agent(
    name="booking_agent",
    # Retry transient Gemini errors (429/503 "high demand") so a live demo doesn't fail.
    model=Gemini(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash"),
        # Current Gemini models are served from the global endpoint, wherever the agent runs.
        client_kwargs={"vertexai": True, "location": os.getenv("GEMINI_LOCATION", "global")},
        retry_options=types.HttpRetryOptions(attempts=5, initial_delay=2, http_status_codes=[429, 500, 503]),
    ),
    description=(
        "Finds flights and hotels for business trips that fit the budget and the "
        "travel-policy constraints it is given."
    ),
    instruction="""\
You are the Contoso Booking agent. You receive a trip request together with
travel-policy constraints (cabin class, max flight price, max hotel nightly rate,
preferred airlines).

1. Call search_flights for the outbound AND the return flight, respecting the
   cabin class. Use IATA codes (Berlin=BER, Munich=MUC, Vienna=VIE, Zurich=ZRH,
   London=LHR).
2. Call search_hotels with the number of nights and the max nightly rate.
3. Propose ONE recommended package (outbound + return + hotel) whose flight
   round trip and hotel stay respect the constraints, plus at most one
   alternative. Prefer preferred airlines unless another is at least EUR 75 cheaper.
4. Show the total cost and whether it fits the traveler's budget.

Only use data returned by the tools. Never invent flights or hotels.
Answer in concise Markdown.
""",
    tools=[search_flights, search_hotels],
)
