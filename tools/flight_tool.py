# import os
# import requests
# from dotenv import load_dotenv
# load_dotenv()

# API_KEY=os.getenv("AVIATIONSTACK_API_KEY")

# def search_flights(query):
#     url =  "http://api.aviationstack.com/v1/flights"

#     params = {
#         "access_key":API_KEY,
#         "limit":5,
#     }

#     response = requests.get(url,params=params)

#     data = response.json()

#     flights=[]

#     if "data" in data:

#         for flight in  data["data"][:5]:

#             airline = flight.get("airline",{}).get("name","Unknown")

#             departure = flight.get(
#                 "departure",{}
            
#             ).get("airport","Unknown")

#             arrival = flight.get(
#                 "arrival", {}
#             ).get("airport", "Unknown")

#             status = flight.get("flight_status", "Unknown")

#             flights.append(
#                 f"""
# Airline: {airline}
# Departure: {departure}
# Arrival: {arrival}
# Status: {status}
# """
#             )

#     return "\n".join(flights)


import os
import requests
from dotenv import load_dotenv
load_dotenv()
 
API_KEY = os.getenv("AVIATIONSTACK_API_KEY")
 
# Expand as needed. Better long-term: `pip install airportsdata` and look
# up by city/country instead of maintaining this dict by hand.
CITY_TO_IATA = {
    "dubai": "DXB", "mumbai": "BOM", "delhi": "DEL", "bangalore": "BLR",
    "pune": "PNQ", "chennai": "MAA", "kolkata": "CCU", "hyderabad": "HYD",
    "tokyo": "NRT", "paris": "CDG", "bangkok": "BKK", "rome": "FCO",
    "london": "LHR", "new york": "JFK", "singapore": "SIN", "bali": "DPS",
    "dubai international": "DXB", "sydney": "SYD", "los angeles": "LAX",
    "san francisco": "SFO", "hong kong": "HKG", "amsterdam": "AMS",
    "istanbul": "IST", "doha": "DOH", "abu dhabi": "AUH", "goa": "GOI", "kanpur":"KNU"
}
 
 
def extract_cities(query: str):
    """Basic substring match against known cities. Longer names first
    so 'new york' matches before a hypothetical shorter overlap."""
    q = query.lower()
    matches = []
    for city in sorted(CITY_TO_IATA, key=len, reverse=True):
        if city in q and CITY_TO_IATA[city] not in [m[1] for m in matches]:
            matches.append((city, CITY_TO_IATA[city]))
    origin = matches[0][1] if len(matches) >= 1 else None
    destination = matches[1][1] if len(matches) >= 2 else None
    return origin, destination
 
 
def search_flights(query: str) -> str:
    url = "http://api.aviationstack.com/v1/flights"
 
    dep_iata, arr_iata = extract_cities(query)
 
    # No destination resolved at all -> don't call the API blind.
    # This alone fixes the original bug (query was being ignored).
    if not arr_iata:
        return ""
 
    params = {
        "access_key": API_KEY,
        "limit": 20,          # pull more than you need so filtering below
        "arr_iata": arr_iata, # still leaves enough real matches
    }
    if dep_iata:
        params["dep_iata"] = dep_iata
 
    try:
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
    except (requests.RequestException, ValueError):
        return ""
 
    if "error" in data:
        # Bad key, rate-limited, or plan doesn't support this param.
        return ""
 
    raw = data.get("data", [])
    if not raw:
        return ""
 
    # SAFETY NET — this is the part that matters regardless of whether
    # AviationStack's own filtering works on your plan. We only ever keep
    # flights that actually match the requested airports. If the API is
    # ignoring arr_iata/dep_iata server-side, this is what stops random
    # unrelated flights from reaching the user instead of it.
    valid = [
        f for f in raw
        if (f.get("arrival", {}) or {}).get("iata") == arr_iata
        and (not dep_iata or (f.get("departure", {}) or {}).get("iata") == dep_iata)
    ]
 
    if not valid:
        # The API had data, but none of it actually matched the route.
        # This is the honest "no flights found" case, not a code bug.
        return ""
 
    lines = []
    for flight in valid[:5]:
        airline = (flight.get("airline") or {}).get("name", "Unknown")
        departure = (flight.get("departure") or {}).get("airport", "Unknown")
        arrival = (flight.get("arrival") or {}).get("airport", "Unknown")
        status = flight.get("flight_status", "Unknown")
        lines.append(f"Airline: {airline}\nDeparture: {departure}\nArrival: {arrival}\nStatus: {status}\n")
 
    return "\n".join(lines)