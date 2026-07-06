import os
from typing import TypedDict, Annotated #used to create state
import operator

import psycopg
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres import PostgresSaver
from langchain_core.messages import (
    AnyMessage,
    HumanMessage,
    AIMessage,
    SystemMessage,
)

from langchain_groq import ChatGroq

from tools.tavily_tool import tavily_search
from tools.flight_tool import search_flights

from dotenv import load_dotenv
load_dotenv()

llm=ChatGroq(model='llama-3.3-70b-versatile')

DATABASE_URL = os.getenv("DATABASE_URL")

#state- shared memory for all agents

class TravelState(TypedDict):
    messages: Annotated[list[AnyMessage],operator.add]
    user_query: str
    flight_results: str
    hotel_results: str
    itinerary: str
    llm_calls: int


def flight_agent(state: TravelState):
    query=state["user_query"]
    flight_data=search_flights(query)
    return {
        "flight_results": flight_data,
        "messages":[
            AIMessage(content=f"Flight results fetched successfully")
        ],
        "llm_calls":state.get("llm_calls",0)+1
    }
    
CITY_TO_IATA = {
    "dubai": "DXB", "mumbai": "BOM", "delhi": "DEL", "bangalore": "BLR",
    "pune": "PNQ", "chennai": "MAA", "kolkata": "CCU", "hyderabad": "HYD",
    "tokyo": "NRT", "paris": "CDG", "bangkok": "BKK", "rome": "FCO",
    "london": "LHR", "new york": "JFK", "singapore": "SIN", "bali": "DPS",
    "sydney": "SYD", "los angeles": "LAX", "san francisco": "SFO",
    "hong kong": "HKG", "amsterdam": "AMS", "istanbul": "IST",
    "doha": "DOH", "abu dhabi": "AUH", "goa": "GOI", "maldives": "MLE",
    "phuket": "HKT", "santorini": "JTR", "thailand": "BKK",
}

def _extract_city_names(query: str):
    """Find known city names mentioned in the raw query text.
    Longer names are checked first so 'new york' matches before any
    shorter overlapping substring would."""
    q = query.lower()
    found = []
    for city in sorted(CITY_TO_IATA, key=len, reverse=True):
        if city in q and city.title() not in found:
            found.append(city.title())
    return found

def hotel_agent(state: TravelState):
    query=state["user_query"]
    cities = _extract_city_names(query)

    if not cities:
        # Nothing recognizable in the query -> be honest instead of
        # running a generic, irrelevant search.
        hotel_data = ""

    else:
        sections = []
        for city in cities:
            result = tavily_search(f"best hotels to stay in {city}")
            if result and result.strip():
                sections.append(f"### Hotels in {city}\n\n{result}")
            else:
                sections.append(f"### Hotels in {city}\n\nSorry, couldn't find any hotels for {city}.")
        hotel_data = "\n\n---\n\n".join(sections)

    return {
        "hotel_results": hotel_data,
        "messages":[
            AIMessage(content=f"Hotel Information successfully")
        ],
        "llm_calls":state.get("llm_calls",0)+1
    }

def itinerary_agent(state: TravelState):
    prompt=f"""
    Create a travel itinerary.
    User query:
    {state['user_query']}

    Flight Results:
    {state['flight_results']}

    Hotel Results:
    {state['hotel_results']}
    """

    response=llm.invoke([
        SystemMessage(
            content="You are an  expert travel planner"
        ),
        HumanMessage(content=prompt)
    ])

    return {
        "itinerary":response.content,
        "messages":[response],
        "llm_calls":state.get("llm_calls",0)+1
    }

def final_agent(state: TravelState):
    final_prompt=f"""
    generate final travel response.
    Flights:
    {state['flight_results']}

    Hotels:
    {state['hotel_results']}

    Itinerary:
    {state['itinerary']}
    """

    response=llm.invoke([
        HumanMessage(content=final_prompt)
    ])

    return {
        "messages":[response],
        "llm_calls":state.get("llm_calls",0)+1
    }


graph=StateGraph(TravelState)

graph.add_node("flight_agent",flight_agent)
graph.add_node("hotel_agent",hotel_agent)
graph.add_node("itinerary_agent",itinerary_agent)
graph.add_node("final_agent",final_agent)

graph.add_edge(START,"flight_agent")
graph.add_edge("flight_agent","hotel_agent")
graph.add_edge("hotel_agent","itinerary_agent")
graph.add_edge("itinerary_agent","final_agent")
graph.add_edge("final_agent",END)

print("Graph compiled successfully")

# _conn=psycopg.connect(DATABASE_URL)
# checkpointer = PostgresSaver(_conn) # connect langgraph to db
# checkpointer.setup()

app=graph.compile()

if __name__=="__main__":
    config={
        "configurable":{
            "thread_id":"user_ayush"
        }
    } 

    user_input=input("Enter your travel query ")

    result=app.invoke(
        {
            "messages":[
                HumanMessage(content=user_input)
            ],
            "user_query":user_input,
            "flight_results":"",
            "hotel_results":"",
            "itinerary":"",
            "llm_calls":0
        },
        config=config
    )

    print("\nFINAL RESPONSE:\n")

    for msg in result["messages"]:
        print(msg.content)


