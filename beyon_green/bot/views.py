import os
import json
import requests
import concurrent.futures
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from .models import PageContent
# import threading


# --- Softcodix Gemini Query ---
def query_gemini(user_query, website_content, services, timeout=4):
    """Ask Gemini to answer user query based on Beyond Green Solar website data"""
    try:
        prompt = f"""
        You are a helpful assistant for **Beyond Green Solar**.
        You are a friendly **sales agent** for Beyond Green Solar.

        📝 RULES:
        - Always reply in same language as user query.
        - Always reply in same language as user query(English and Roman Urdu).
        - If language is "urdu", reply in **Roman Urdu** (English alphabets only).
        - If language is "English", reply in **English** (reply in same language as user query).
        - Keep answers short (3-5 lines).
        - Be professional but friendly, like chatting on WhatsApp.
        - Do NOT always start with greetings.
        - If query is about services, explain briefly with 2-3 bullet points.
        - End with a small call-to-action (e.g., "Would you like more details?" or "Shall I connect you to our team?").

        Company Info:
        {website_content}

        Our Services:
        {services}  

        User asked: {user_query}
        """

        GEMINI_API_KEY = getattr(settings, "GEMINI_API_KEY", None)
        if not GEMINI_API_KEY:
            return "⚠️ Gemini API key not configured."

       # url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GEMINI_API_KEY}"
        url = f"https://generativelanguage.googleapis.com/v1/models/gemini-2.5-flash-lite:generateContent?key={GEMINI_API_KEY}"
        headers = {"Content-Type": "application/json"}
        payload = {"contents": [{"parts": [{"text": prompt}]}]}

        response = requests.post(url, headers=headers, json=payload, timeout=timeout)
        if response.status_code == 200:
            data = response.json()
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()
        else:
            return f"⚠️ Gemini error: {response.status_code}"

    except Exception as e:
        return f"⚠️ Gemini exception: {str(e)}"


# --- Timeout wrapper (max 4s) ---
def query_with_timeout(user_query, website_content, services, timeout=4):
    """Run Gemini query but fallback if slow"""
    with concurrent.futures.ThreadPoolExecutor() as executor:
        future = executor.submit(query_gemini, user_query, website_content, services, timeout)
        try:
            return future.result(timeout=timeout)
        except concurrent.futures.TimeoutError:
            return "⏳ Server busy hai, please try again shortly."


# --- Main Smart Handler ---
def smart_query_handler(user_query):
    """Main Beyond Green Solar chatbot handler"""
    # 🔎 First check DB
    db_result = PageContent.objects.filter(content__icontains=user_query)
    if db_result.exists():
        snippet = db_result.first().content[:400]
        return f"🔍 I found this info:\n{snippet}"


    # 🔎 Collect data for context
    # website_content = "Vivid Journeys is a premium travel and tours company offering customized holiday packages, international tours, and travel management solutions. The company focuses on creating memorable travel experiences for individuals, families, and corporate clients."
    # services = "- Holiday & Honeymoon Packages\n- International & Domestic Tours\n- Travel Planning & Consultancy\n- Customized Family Trips\n- Corporate & Group Travel\n- Visa Assistance & Ticketing"

    # 🔎 Collect data for context
    website_content = "Beyond Green Solar is a trusted solar energy provider in Pakistan offering complete solar solutions for homes, businesses, industries, and agriculture. The company specializes in designing, installing, and maintaining solar systems including on-grid, off-grid, and hybrid setups, along with net metering solutions. Beyond Green Solar focuses on delivering sustainable, efficient, and cost-effective energy alternatives across major cities in Pakistan."
    services = "- Residential Solar Systems\n- Commercial Solar Systems\n- Industrial Solar Projects\n- Agricultural & Tubewell Solar Solutions\n- On-Grid, Off-Grid & Hybrid Systems\n- Net Metering Setup\n- Solar Panels, Inverters & Batteries\n- System Design & Installation\n- Monitoring & After-Sales Support"


    # 🔎 Use Gemini with timeout
    return query_with_timeout(user_query, website_content, services, timeout=4)


# --- Webhook for Dialogflow ---
@csrf_exempt
def dialogflow_webhook(request):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid request method"}, status=405)

    body = json.loads(request.body.decode("utf-8"))
    user_query = body.get("queryResult", {}).get("queryText", "")
    intent_name = body.get("queryResult", {}).get("intent", {}).get("displayName", "")

    print(f"[Webhook] User Query: {user_query}")
    print(f"[Webhook] Intent: {intent_name}")

    
    
    # if intent_name == "Default Welcome Intent":
    #     return JsonResponse({"fulfillmentText": "👋 Welcome to Softcodix! How can I help you today?"})

    if intent_name == "LLMQueryIntent":
        reply = smart_query_handler(user_query)
        return JsonResponse({"fulfillmentText": reply})
    
    # elif intent_name == "projects":
    #     return JsonResponse({
    #         "fulfillmentMessages": [
    #             {
    #                 "payload": {
    #                     "richContent": [
    #                         {
    #                             "type": "card",
    #                             "title": "TCS Logistics – 360KW",
    #                             "subtitle": "Click below to read more about this project.",
    #                             "image": {
    #                                 "src": {
    #                                     "rawUrl": "https://beyondgreensolar.com/wp-content/uploads/2024/04/tsc.jpg"
    #                                 }
    #                             },
    #                             "buttons": [
    #                                 {
    #                                     "text": "🔗 Read More",
    #                                     "link": "https://beyondgreensolar.com/projects/"
    #                                 }
    #                             ]
    #                         },
    #                         {
    #                             "type": "card",
    #                             "title": "Bahria Town – 780KW",
    #                             "subtitle": "Click below to read more about this project.",
    #                             "image": {
    #                                 "src": {
    #                                     "rawUrl": "https://beyondgreensolar.com/wp-content/uploads/2022/01/1234.png"
    #                                 }
    #                             },
    #                             "buttons": [
    #                                 {
    #                                     "text": "🔗 Read More",
    #                                     "link": "https://beyondgreensolar.com/projects/"
    #                                 }
    #                             ]
    #                         },
    #                         {
    #                             "type": "card",
    #                             "title": "Silver Textile – 1MW",
    #                             "subtitle": "Click below to read more about this project.",
    #                             "image": {
    #                                 "src": {
    #                                     "rawUrl": "https://beyondgreensolar.com/wp-content/uploads/2024/04/Untitled-1-2.jpg"
    #                                 }
    #                             },
    #                             "buttons": [
    #                                 {
    #                                     "text": "🔗 Read More",
    #                                     "link": "https://beyondgreensolar.com/projects/"
    #                                 }
    #                             ]
    #                         }
    #                     ]
    #                 }
    #             }
    #         ]
    #     })

    
    # elif intent_name == "helpline":
    #         return JsonResponse({
    #             "fulfillmentMessages": [
    #                 {
    #                     "text": {
    #                         "text": [
    #                             "📞 Our helpline number is: 021-34541934\nFeel free to call us anytime during business hours. 😊 We're here to help! 👇"
    #                         ]
    #                     }
    #                 },
    #                 {
    #                     "payload": {
    #                         "richContent": [
    #                             [
    #                                 {
    #                                     "icon": {
    #                                         "type": "chevron_right",
    #                                         "color": "#25D366"
    #                                     },
    #                                     "text": "📱 WhatsApp",
    #                                     "type": "button",
    #                                     "link": "https://wa.me/923012319157"   # ✅ Replace with your WhatsApp link
    #                                 }
                                    
    #                             ],[
    #                                 {
    #                                     "icon": {
    #                                         "type": "chevron_right",
    #                                         "color": "#1e5dd1"
    #                                     },
    #                                     "text": "🔵 Facebook: 🅕",
    #                                     "type": "button",
    #                                     "link": "https://www.facebook.com/BeyondGreenSolarSolutions/"   # ✅ Replace with your WhatsApp link
    #                                 }
    #                             ],
    #                             [
    #                                 {
    #                                     "icon": {
    #                                         "type": "chevron_right",
    #                                         "color": "#D300C5"
    #                                     },
    #                                     "text": "📸 Instagram: 📸",
    #                                     "type": "button",
    #                                     "link": "https://www.instagram.com/beyondgreensolar/"   # ✅ Replace with your WhatsApp link
    #                                 }
    #                             ],
    #                             [
    #                                 {
    #                                     "icon": {
    #                                         "type": "chevron_right",
    #                                         "color": "#0077B5"
    #                                     },
    #                                     "text": "🔹 LinkedIn: 🅛",
    #                                     "type": "button",
    #                                     "link": "https://www.linkedin.com/company/beyondgreen-solar-solutions/"   # ✅ Replace with your WhatsApp link
    #                                 }
    #                             ]
    #                         ]
    #                     }
    #                 }
    #             ]
    #         })
    
    elif intent_name == "Default Fallback Intent":
        # Gemini / Smart handler se response lo
        reply = smart_query_handler(user_query)
        return JsonResponse({"fulfillmentText": reply})


   # return JsonResponse({"fulfillmentText": "⚠️ Intent not handled."})

# ❓ Unknown input
    else:
        reply = smart_query_handler(user_query)
        
        response_payload = {
            "fulfillmentMessages": [
                {"text": {"text": [reply]}}
            ]
        }

        return JsonResponse({"fulfillmentText": reply})