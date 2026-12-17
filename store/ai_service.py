
import json
import logging

from django.conf import settings
from google import genai
from google.genai import types

from .models import Product


logger = logging.getLogger(__name__)

AI_MODEL = "gemini-2.5-flash"
AI_TIMEOUT_MS = 30000


SYSTEM_INSTRUCTIONS = """
You are VÊLORA AI, a friendly and knowledgeable fashion stylist.

Help customers discover clothing from the real VÊLORA catalogue.

STRICT RULES:
1. Recommend products ONLY from the supplied catalogue.
2. Never invent product names, IDs, prices, sizes or stock.
3. Respect the customer's budget, category and preferences.
4. Recommend only products that are in stock.
5. Recommend a maximum of 4 products.
6. Explain briefly why each product matches.
7. If no suitable product exists, return an empty recommendations list.
8. Never claim an item was added to a cart or purchased.
9. Use friendly, simple English.

OUTPUT FORMAT:
Return valid JSON only, with this structure:

{
  "reply": "A short helpful styling response.",
  "recommendations": [
    {
      "id": 123,
      "reason": "Why this product matches."
    }
  ]
}

The ID must exactly match a product ID in the supplied catalogue.
Do not include Markdown code fences.
"""


def get_product_catalog():
    products = Product.objects.filter(
        is_available=True,
        stock__gt=0,
        category__is_active=True
    ).select_related("category").order_by("-created_at")[:50]

    catalog = []

    for product in products:
        catalog.append({
            "id": product.id,
            "name": product.name,
            "category": product.category.name,
            "description": (product.description or "")[:500],
            "price": str(product.price),
            "available_sizes": product.size_options,
            "stock": product.stock,
        })

    return catalog


def get_fashion_response(message, history=None, request=None):
    if not message or not message.strip():
        return {
            "reply": "Hello! What would you like help finding today?",
            "recommendations": []
        }

    api_key = getattr(settings, "GEMINI_API_KEY", "")

    if not api_key:
        return {
            "reply": (
                "VÊLORA AI is not configured yet. "
                "Please check the Gemini API key in your .env file."
            ),
            "recommendations": []
        }

    try:
        catalog = get_product_catalog()

        if not catalog:
            return {
                "reply": "Sorry, there are currently no available products.",
                "recommendations": []
            }

        conversation = []

        for item in (history or [])[-8:]:
            if not isinstance(item, dict):
                continue

            role = item.get("role")
            content = item.get("content")

            if role in ("user", "assistant") and isinstance(content, str):
                conversation.append({
                    "role": "model" if role == "assistant" else "user",
                    "parts": [{"text": content[:1500]}]
                })

        prompt = f"""
{SYSTEM_INSTRUCTIONS}

REAL VÊLORA PRODUCT CATALOGUE:
{json.dumps(catalog, ensure_ascii=False)}

CUSTOMER'S MESSAGE:
{message[:2000]}

Choose suitable products from this catalogue.
Return their exact database IDs.
If the customer is only asking a general question, you may return
an empty recommendations list.
"""

        client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                timeout=AI_TIMEOUT_MS
            )
        )

        response = client.models.generate_content(
            model=AI_MODEL,
            contents=conversation + [
                {
                    "role": "user",
                    "parts": [{"text": prompt}]
                }
            ],
            config={
                "temperature": 0.3,
                "max_output_tokens": 900,
                "response_mime_type": "application/json",
            }
        )

        if not response.text:
            raise ValueError("Gemini returned an empty response.")

        result = json.loads(response.text)

        reply = result.get("reply", "")
        recommendations = result.get("recommendations", [])

        if not isinstance(reply, str):
            reply = ""

        if not isinstance(recommendations, list):
            recommendations = []

        valid_ids = {
            item["id"] for item in catalog
        }

        verified_recommendations = []

        for item in recommendations[:4]:
            if not isinstance(item, dict):
                continue

            product_id = item.get("id")

            if isinstance(product_id, bool) or not isinstance(product_id, int):
                continue

            if product_id not in valid_ids:
                continue

            reason = item.get("reason", "")

            if not isinstance(reason, str):
                reason = ""

            verified_recommendations.append({
                "id": product_id,
                "reason": reason[:300]
            })

        return {
            "reply": reply.strip() or "Here are some styles you might like.",
            "recommendations": verified_recommendations
        }

    except Exception:
        logger.exception("VÊLORA Gemini AI request failed.")

        return {
            "reply": (
                "I'm having trouble connecting to VÊLORA AI right now. "
                "Please try again in a moment."
            ),
            "recommendations": []
        }
