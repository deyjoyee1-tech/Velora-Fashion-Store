
import json

from django.http import JsonResponse
from django.urls import reverse
from django.views.decorators.http import require_POST

from .ai_service import get_fashion_response
from .models import Product


@require_POST
def ai_chat(request):
    """
    VÊLORA AI chat endpoint.
    Returns the AI reply and verified product recommendations.
    """

    try:
        data = json.loads(request.body or "{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"error": "Invalid message format."},
            status=400
        )

    message = data.get("message", "")

    if not isinstance(message, str):
        return JsonResponse(
            {"error": "Please enter a valid message."},
            status=400
        )

    message = message.strip()

    if not message:
        return JsonResponse(
            {"error": "Please type a message first."},
            status=400
        )

    if len(message) > 2000:
        return JsonResponse(
            {"error": "Your message is too long. Please use fewer than 2000 characters."},
            status=400
        )

    history = request.session.get("velora_ai_history", [])

    if not isinstance(history, list):
        history = []

    result = get_fashion_response(
        message=message,
        history=history,
        request=request
    )

    if not isinstance(result, dict):
        return JsonResponse(
            {"error": "VÊLORA AI returned an invalid response."},
            status=500
        )

    reply = result.get("reply", "")
    recommendations = result.get("recommendations", [])

    if not isinstance(reply, str):
        reply = "Here are some styles you might like."

    if not isinstance(recommendations, list):
        recommendations = []

    # Collect only valid product IDs.
    product_ids = []

    for item in recommendations[:4]:
        if not isinstance(item, dict):
            continue

        product_id = item.get("id")

        if isinstance(product_id, int) and not isinstance(product_id, bool):
            product_ids.append(product_id)

    # Fetch real, available products from the database.
    products = Product.objects.filter(
        pk__in=product_ids,
        is_available=True,
        stock__gt=0,
        category__is_active=True
    ).select_related("category")

    product_lookup = {
        product.id: product
        for product in products
    }

    # Preserve the recommendation order returned by the AI.
    product_cards = []

    for item in recommendations[:4]:
        if not isinstance(item, dict):
            continue

        product_id = item.get("id")
        product = product_lookup.get(product_id)

        if not product:
            continue

        image = product.display_image

        reason = item.get("reason", "")

        if not isinstance(reason, str):
            reason = ""

        product_cards.append({
            "id": product.id,
            "name": product.name,
            "category": product.category.name,
            "price": str(product.price),
            "image": image,
            "sizes": product.size_options,
            "stock": product.stock,
            "reason": reason,
            "product_url": reverse(
                "product_detail",
                args=[product.id]
            ),
            "add_url": reverse(
                "cart_add",
                args=[product.id]
            ),
        })

    # Save only text in the conversation history.
    history.append({
        "role": "user",
        "content": message
    })

    history.append({
        "role": "assistant",
        "content": reply
    })

    request.session["velora_ai_history"] = history[-16:]

    return JsonResponse({
        "reply": reply,
        "products": product_cards
    })
