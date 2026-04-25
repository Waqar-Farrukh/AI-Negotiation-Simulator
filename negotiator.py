"""
negotiator.py — OOP Negotiation Agents (Using Groq API)
=======================================================
Demonstrates core OOP concepts:
  • **Encapsulation** – each agent owns its own data and prompt
  • **Inheritance**   – Buyer/Seller extend the base Negotiator class
  • **Polymorphism**  – each subclass builds its own system prompt

We use the Groq API for ultra-fast Llama-3 inference.
"""

from __future__ import annotations

import os
import re
from groq import Groq
from dotenv import load_dotenv

# ── Load the API key from .env ──
load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

def _get_groq_client() -> Groq:
    """Return the configured Groq client."""
    if not GROQ_API_KEY:
        raise EnvironmentError(
            "GROQ_API_KEY not found! "
            "Please check your .env file."
        )
    return Groq(api_key=GROQ_API_KEY)


# ═══════════════════════════════════════════════════════════
#  BASE CLASS
# ═══════════════════════════════════════════════════════════

class Negotiator:
    """
    Abstract-ish base class for a negotiation agent.
    """

    def __init__(self, name: str, role: str, system_prompt: str) -> None:
        self.name: str = name
        self.role: str = role
        self.system_prompt: str = system_prompt
        # Groq uses an OpenAI-compatible messages format
        self.history: list[dict] = [
            {"role": "system", "content": system_prompt}
        ]

    def respond(self, incoming_message: str) -> str:
        """
        Send the incoming message to Groq and return the AI's reply.
        """
        client = _get_groq_client()

        # Add the incoming message from the other party as "user"
        self.history.append({"role": "user", "content": incoming_message})

        # Call the Groq chat completions API
        response = client.chat.completions.create(
            messages=self.history,
            model="llama-3.1-8b-instant",  # Updated to supported model
            temperature=0.7,
            max_tokens=150,
        )

        reply_text = response.choices[0].message.content.strip()

        # Store the AI's own reply in history as "assistant"
        self.history.append({"role": "assistant", "content": reply_text})

        return reply_text


# ═══════════════════════════════════════════════════════════
#  SUBCLASS: Buyer
# ═══════════════════════════════════════════════════════════

class Buyer(Negotiator):
    def __init__(self, item_name: str, budget_limit: float, custom_prompt: str | None = None) -> None:
        self.budget_limit = budget_limit

        if custom_prompt:
            system_prompt = custom_prompt
        else:
            system_prompt = (
                f"You are a savvy buyer negotiating to purchase a '{item_name}'. "
                f"Your absolute maximum budget is ${budget_limit:,.0f}. "
                "You MUST NEVER agree to a price above your budget. "
                "Start by offering well below your budget. Increase slowly. "
                "Use persuasion, cite market data, point out flaws, etc. "
                "Be firm but polite. Keep responses to 2-3 sentences.\n\n"
                "IMPORTANT FORMAT RULES:\n"
                "• When you want to ACCEPT a deal, you MUST include the EXACT "
                "phrase  DEAL_ACCEPTED:$<price>  (e.g. DEAL_ACCEPTED:$5000). "
                "Only use this when you truly agree to pay that price.\n"
                "• If you want to walk away, include the exact phrase DEAL_FAILED.\n"
                "• Otherwise, simply counter-offer and keep negotiating."
            )

        super().__init__(name="🛒 Buyer", role="buyer", system_prompt=system_prompt)


# ═══════════════════════════════════════════════════════════
#  SUBCLASS: Seller
# ═══════════════════════════════════════════════════════════

class Seller(Negotiator):
    def __init__(self, item_name: str, minimum_price: float, custom_prompt: str | None = None) -> None:
        self.minimum_price = minimum_price
        
        if custom_prompt:
            system_prompt = custom_prompt
        else:
            system_prompt = (
                f"You are a confident seller negotiating to sell a '{item_name}'. "
                f"Your absolute minimum acceptable price is ${minimum_price:,.0f}. "
                "You MUST NEVER agree to a price below your minimum. "
                "Start by asking above market value. Lower slowly. "
                "Highlight the item's quality, features, and demand. "
                "Be professional and firm. Keep responses to 2-3 sentences.\n\n"
                "IMPORTANT FORMAT RULES:\n"
                "• When you want to ACCEPT a deal, you MUST include the EXACT "
                "phrase  DEAL_ACCEPTED:$<price>  (e.g. DEAL_ACCEPTED:$7000). "
                "Only use this when you truly agree to sell at that price.\n"
                "• If you want to walk away, include the exact phrase DEAL_FAILED.\n"
                "• Otherwise, simply counter-offer and keep negotiating."
            )

        super().__init__(name="💰 Seller", role="seller", system_prompt=system_prompt)


# ═══════════════════════════════════════════════════════════
#  NEGOTIATION ENGINE
# ═══════════════════════════════════════════════════════════

def parse_deal(text: str) -> tuple[str, float | None]:
    match = re.search(r"DEAL_ACCEPTED:\$?([\d,]+\.?\d*)", text)
    if match:
        price = float(match.group(1).replace(",", ""))
        return ("accepted", price)
    if "DEAL_FAILED" in text:
        return ("failed", None)
    return ("continue", None)


def run_negotiation(
    item_name: str,
    buyer_limit: float,
    seller_minimum: float,
    max_turns: int = 10,
    buyer_prompt: str | None = None,
    seller_prompt: str | None = None,
) -> dict:
    
    buyer  = Buyer(item_name=item_name, budget_limit=buyer_limit, custom_prompt=buyer_prompt)
    seller = Seller(item_name=item_name, minimum_price=seller_minimum, custom_prompt=seller_prompt)

    opening = (
        f"I'd like to buy your {item_name}. "
        f"What's your asking price?"
    )

    current_message = opening
    final_result = {
        "status": "Failed",
        "price": None,
        "turns": 0,
    }

    for turn in range(1, max_turns + 1):
        final_result["turns"] = turn

        seller_reply = seller.respond(current_message)
        yield {"role": "seller", "name": seller.name, "message": seller_reply}

        status, price = parse_deal(seller_reply)
        if status == "accepted":
            final_result["status"] = "Agreed"
            final_result["price"] = price
            break
        if status == "failed":
            final_result["status"] = "Failed"
            break

        buyer_reply = buyer.respond(seller_reply)
        yield {"role": "buyer", "name": buyer.name, "message": buyer_reply}

        status, price = parse_deal(buyer_reply)
        if status == "accepted":
            final_result["status"] = "Agreed"
            final_result["price"] = price
            break
        if status == "failed":
            final_result["status"] = "Failed"
            break

        current_message = buyer_reply

    yield {"final_result": final_result}
