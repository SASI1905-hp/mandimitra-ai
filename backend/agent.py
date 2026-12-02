import json
import os
import re
from pathlib import Path
from typing import TypedDict

import requests
from langgraph.graph import END, StateGraph
from dotenv import load_dotenv

from tools import calculate_profit, get_mandi_prices, get_weather, normalize_crop


load_dotenv(Path(__file__).with_name(".env"))


MAIN_MODEL = "google/gemma-4-31b-it:free"


class AgentState(TypedDict, total=False):
    text: str
    intent: str
    crop: str
    quantity_quintals: float
    village: str
    transport_cost: float
    spoilage_percent: float
    mandi: dict
    weather: dict
    profit: dict
    answer: str


def _openrouter_chat(messages: list[dict], temperature: float = 0.2) -> str:
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        return ""

    try:
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": os.getenv("APP_URL", "http://localhost:8000"),
                "X-Title": "MandiMitra AI",
            },
            json={
                "model": MAIN_MODEL,
                "messages": messages,
                "temperature": temperature,
            },
            timeout=30,
        )
        response.raise_for_status()
    except requests.RequestException:
        return ""
    choices = response.json().get("choices", [])
    if not choices:
        return ""
    return choices[0].get("message", {}).get("content", "").strip()


def understand(state: AgentState) -> AgentState:
    prompt = (
        "Extract the farmer's request as JSON only. "
        "Use keys: crop, quantity_quintals, village, intent, "
        "transport_cost, spoilage_percent. "
        "Infer values only when clearly present. "
        "Use intent 'price' for mandi price questions, "
        "'weather' for weather questions, 'profit' for sell/profit questions, "
        "and 'advice' for general advice. "
        "Numbers must be JSON numbers. "
        "Use null for unknown values."
    )
    raw = _openrouter_chat(
        [
            {"role": "system", "content": prompt},
            {"role": "user", "content": state["text"]},
        ]
    )

    extracted = {}
    if raw:
        try:
            start = raw.find("{")
            end = raw.rfind("}")
            if start >= 0 and end >= start:
                extracted = json.loads(raw[start : end + 1])
        except json.JSONDecodeError:
            extracted = {}

    crop = normalize_crop(str(extracted.get("crop") or ""))
    text = state["text"].lower()
    if not crop:
        for candidate in ("tomato", "chilli", "rice", "cotton", "maize"):
            if candidate in text:
                crop = candidate
                break

    quantity_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:quintals?|qtl|క్వింటా(?:ల్స్?|లు)?)", text)
    quantity = extracted.get("quantity_quintals")
    if quantity is None and quantity_match:
        quantity = quantity_match.group(1)

    village = extracted.get("village")
    if not village:
        for candidate in ("Guntur", "Vijayawada", "Hyderabad", "Warangal"):
            if candidate.lower() in text:
                village = candidate
                break

    intent = extracted.get("intent")
    if not intent:
        if any(word in text for word in ("weather", "rain", "వర్ష", "వాతావరణ")):
            intent = "weather"
        elif any(word in text for word in ("profit", "sell", "ammaka", "అమ్మ")):
            intent = "profit"
        else:
            intent = "advice"

    return {
        **state,
        "intent": str(intent),
        "crop": crop,
        "quantity_quintals": float(quantity or 1),
        "village": str(village or ""),
        "transport_cost": float(extracted.get("transport_cost") or 0),
        "spoilage_percent": float(extracted.get("spoilage_percent") or 0),
    }


def use_tools(state: AgentState) -> AgentState:
    crop = state.get("crop") or ""
    village = state.get("village") or ""

    mandi = get_mandi_prices(crop, village)
    weather = get_weather(village or "Guntur")
    price = 2500
    if mandi["prices"]:
        price = mandi["prices"][0]["price_per_quintal"]

    profit = calculate_profit(
        crop,
        state.get("quantity_quintals") or 1,
        price,
        state.get("transport_cost") or 0,
        state.get("spoilage_percent") or 0,
    )
    return {
        **state,
        "mandi": mandi,
        "weather": weather,
        "profit": profit,
    }


def compose_advice(state: AgentState) -> AgentState:
    crop = state.get("crop") or "crop"
    village = state.get("village") or "the nearby mandi area"
    mandi = state["mandi"]
    weather = state["weather"]
    profit = state["profit"]
    top_market = mandi["prices"][0]
    rain = weather["forecast"][0]["rain_probability"]

    facts = (
        f"Crop: {crop}. Quantity: {profit['quantity_quintals']} quintals. "
        f"Best mandi result: {top_market['market']} at "
        f"{top_market['price_per_quintal']} rupees per quintal. "
        f"Estimated net profit: {profit['net_profit']} rupees. "
        f"Rain probability: {rain} percent."
    )
    prompt = (
        "You are MandiMitra, a practical agricultural decision assistant. "
        "Use only the supplied facts. Reply in the farmer's language, "
        "preferably Telugu for Telugu/Hindi if unclear, and give a short "
        "sell, reroute, or cold-storage recommendation. "
        "Mention uncertainty and never invent buyer names or guaranteed prices."
    )
    answer = _openrouter_chat(
        [
            {"role": "system", "content": prompt},
            {"role": "user", "content": f"{state['text']}\nFacts: {facts}"},
        ],
        temperature=0.3,
    )
    if not answer:
        answer = (
            f"{crop} కోసం, {village} ప్రాంతంలో {top_market['market']} వద్ద "
            f"క్వింటాల్‌కు ₹{top_market['price_per_quintal']} దొరకవచ్చు. "
            f"అంచనా నికర లాభం ₹{profit['net_profit']}. "
            f"వర్ష అవకాశం {rain} శాతం ఉంది. "
            "మెరుగైన లాభం కోసం ధాన్యం రేటును నమోదు చేసి అమ్మకానికి సిద్ధం చేయండి."
        )

    return {**state, "answer": answer}


def build_agent():
    graph = StateGraph(AgentState)
    graph.add_node("understand", understand)
    graph.add_node("use_tools", use_tools)
    graph.add_node("compose_advice", compose_advice)
    graph.set_entry_point("understand")
    graph.add_edge("understand", "use_tools")
    graph.add_edge("use_tools", "compose_advice")
    graph.add_edge("compose_advice", END)
    return graph.compile()


_agent = build_agent()


def run_agent(text: str) -> dict:
    state = _agent.invoke({"text": text})
    return {
        "answer": state["answer"],
        "intent": state["intent"],
        "crop": state["crop"],
        "village": state["village"],
        "mandi": state["mandi"],
        "weather": state["weather"],
        "profit": state["profit"],
        "model": MAIN_MODEL,
    }
