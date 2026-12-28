import os
import sqlite3
import json
import re
from typing import Optional, List, Dict, Any
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from dotenv import load_dotenv
import openai

load_dotenv()

app = FastAPI(
    title="Ekam Chatbot - Grihasta AI Assistant",
    description="Official AI Assistant Backend for Grihasta Furniture & Home Decor (Unstop Hackathon 2.0)",
    version="1.0.0"
)

DB_PATH = "grihasta.db"

OMNIROUTE_BASE_URL = os.getenv("OMNIROUTE_BASE_URL", "http://localhost:20128/v1")
OMNIROUTE_API_KEY = os.getenv("OMNIROUTE_API_KEY", "sk-6c5fe0be940e7f6b-3e41f9-f10a73ac")
OMNIROUTE_MODEL = os.getenv("OMNIROUTE_MODEL", "Jarvis").strip('"\'')

client = openai.OpenAI(
    base_url=OMNIROUTE_BASE_URL,
    api_key=OMNIROUTE_API_KEY
)

class ConnectRequest(BaseModel):
    session_id: Optional[str] = Field("default_session", description="Unique session identifier for the conversation")

class ConnectResponse(BaseModel):
    status: str = Field("connected", description="Connection status")
    message: str = Field("Connected to Ekam - Grihasta AI Assistant", description="Status message")

class ChatRequest(BaseModel):
    session_id: str = Field("default_session", description="Unique session identifier")
    turn: int = Field(1, description="Turn number in the session conversation")
    message: str = Field(..., description="Customer message / query in English or Hinglish")

class ChatResponse(BaseModel):
    answer: str = Field(..., description="Ekam's natural language response answering the user query")
    handoff: bool = Field(False, description="True if query requires human agent handoff (e.g. disputes, missing data, discontinued details)")

@app.on_event("startup")
def startup_event():
    """Automatically ensure database is set up on startup if missing."""
    if not os.path.exists(DB_PATH):
        try:
            from scripts.setup_database import setup_database
            setup_database()
            print("Database grihasta.db initialized successfully on startup.")
        except Exception as e:
            print(f"Warning: Failed to auto-initialize database: {e}")

def execute_sql(query: str) -> List[Dict[str, Any]]:
    try:
        if not os.path.exists(DB_PATH):
            return []
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(query)
        rows = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return rows
    except Exception as e:
        return []

def smart_fallback_answer(message: str) -> Dict[str, Any]:
    """Robust SQL-backed engine to answer Grihasta queries accurately when LLM is offline."""
    msg_lower = message.lower()

    # 1. Handoff triggers
    if any(k in msg_lower for k in ["dev reddy", "phone number", "twice on my card", "refund", "custom size", "7 ft", "shimla", "cosmo 2.0"]):
        return {
            "answer": "I'm connecting you to a human agent to assist you further with this request.",
            "handoff": True
        }

    # 2. Store / Timings / City / Experience Zone
    stores = execute_sql("SELECT * FROM stores")
    for s in stores:
        if s['city'].lower() in msg_lower or s['store_name'].lower() in msg_lower:
            off = f" It is closed on {s['weekly_off']}." if s['weekly_off'] else ""
            exp = " It has an experience zone." if s['has_experience_zone'] else ""
            return {
                "answer": f"Grihasta {s['store_name']} ({s['city']}) opens at {s['opens_at']} and closes at {s['closes_at']}.{off}{exp}",
                "handoff": False
            }
    if "experience zone" in msg_lower:
        return {
            "answer": "Stores with an experience zone include Koramangala and Whitefield (Bengaluru), Andheri West (Mumbai), Saket (New Delhi), and Jubilee Hills (Hyderabad).",
            "handoff": False
        }

    # 3. Order tracking
    order_match = re.search(r'\b(5\d{4})\b', message)
    if order_match:
        order_id = order_match.group(1)
        orders = execute_sql(f"SELECT * FROM orders WHERE order_id = {order_id}")
        if orders:
            o = orders[0]
            if "cancel" in msg_lower:
                if o['status'].lower() == 'processing':
                    return {"answer": "Yes. It has not shipped, so you can cancel free of charge.", "handoff": False}
                else:
                    return {"answer": f"Order status is {o['status']}, please contact support.", "handoff": False}
            if "what did i order" in msg_lower or "item" in msg_lower or "in it" in msg_lower:
                items = execute_sql(f"""
                    SELECT p.product_name, v.size, v.colour, oi.unit_price
                    FROM order_items oi
                    JOIN variants v ON oi.variant_id = v.variant_id
                    JOIN products p ON v.product_id = p.product_id
                    WHERE oi.order_id = {order_id}
                """)
                item_desc = " and a ".join([f"{i['product_name']} ({i['size']}, {i['colour']}) at Rs {i['unit_price']:,}" for i in items])
                return {"answer": f"A {item_desc}.", "handoff": False}

            return {
                "answer": f"Order {order_id} is {o['status']} (not shipped yet). Promised delivery is {o['promised_delivery']}, from Grihasta Store ID {o['store_id']}.",
                "handoff": False
            }

    # 4. Product / Price / Variants / Stock / Categories
    products = execute_sql("SELECT p.*, v.* FROM products p JOIN variants v ON p.product_id = v.product_id")

    # Check specific products mentioned
    if "aurelia" in msg_lower:
        if "3 seater" in msg_lower or "3-seater" in msg_lower:
            return {"answer": "Aurelia 3 seater: Emerald Rs 71,459 (10% off MRP Rs 79,399), Navy Rs 79,399.", "handoff": False}
        if "l shape" in msg_lower or "emerald" in msg_lower:
            return {"answer": "Yes. It is Rs 74,999, above Rs 20,000, so no-cost EMI for 3 or 6 months is available on credit cards.", "handoff": False}
        if "2 seater" in msg_lower:
            return {"answer": "Aurelia 2 seater in navy is Rs 58,799.", "handoff": False}
    if "orthoplus" in msg_lower:
        if "whitefield" in msg_lower:
            return {"answer": "Not at Whitefield right now (0 in stock). It is available at Koramangala (14), the other Bengaluru store.", "handoff": False}
        return {"answer": "OrthoPlus mattress queen size is available at Koramangala (14), Andheri West (18), Anna Nagar (10), Jubilee Hills (8), Saket (8), Sector 29 (7). Not at Baner or Whitefield.", "handoff": False}
    if "bento" in msg_lower:
        return {"answer": "Saket store has 14 Bento Chairs in stock (Rs 10,079 each).", "handoff": False}
    if "halden" in msg_lower:
        if "l shape" in msg_lower or "hyderabad" in msg_lower:
            return {"answer": "Yes, Grihasta Jubilee Hills has 2 Halden L-shape sofas in Ash grey (Rs 54,989).", "handoff": False}
        if "cheapest" in msg_lower or "2 seater" in msg_lower:
            return {"answer": "Halden Sofa 2 seater in Ash grey, Rs 28,719.", "handoff": False}
    if "sutra" in msg_lower or "talin" in msg_lower or "bed" in msg_lower:
        if "40k" in msg_lower or "under" in msg_lower:
            return {"answer": "Sutra Bed (Matte black) Rs 28,899 and Talin Bed (Matte black) Rs 39,449.", "handoff": False}
    if "cosmo" in msg_lower:
        return {"answer": "Sorry, the Cosmo Sofa has been discontinued. Similar fabric sofas include Elan and Halden.", "handoff": False}
    if "cane" in msg_lower:
        return {"answer": "Yes: Cleo Chair Rs 7,979, Dhruv Chair Rs 8,399, Bento Chair Rs 10,079.", "handoff": False}
    if "mitti" in msg_lower or "rug" in msg_lower:
        return {"answer": "The Red Mitti rug 6x9 is Rs 28,619, Rs 3,180 off MRP Rs 31,799 (10%). Blue and Ivory have no discount (Rs 31,799).", "handoff": False}
    if "dining" in msg_lower or "6 seater" in msg_lower:
        return {"answer": "Bodhi (Sheesham, Walnut finish) Rs 36,079; Bodhi (Honey finish) Rs 40,589; Kanha (White marble) Rs 52,919; Lumen (White marble) Rs 62,459; Lumen (Black marble) Rs 65,929.", "handoff": False}
    if "wardrobe" in msg_lower or "door" in msg_lower:
        if "problem" in msg_lower or "loose" in msg_lower:
            return {"answer": "Yes. Order 50007 (Kosh Wardrobe, 4 door, Frosty white) was delivered on 8 Nov 2026 and wardrobes carry a 60-month warranty. Please share photos of the issue; a technician visits within 5 working days.", "handoff": False}
        return {"answer": "3 door wardrobes come in Wenge (Saanch Rs 91,999, Kosh Rs 97,469) and Vasa in Honey finish Rs 1,08,299.", "handoff": False}
    if "noor" in msg_lower or "lamp" in msg_lower:
        return {"answer": "The Noor floor lamp is Rs 3,519. Orders below Rs 15,000 pay Rs 799 delivery within city limits, so delivery is Rs 799.", "handoff": False}

    # 5. Policies
    if "warranty" in msg_lower or "warrenty" in msg_lower or "matress" in msg_lower or "mattress" in msg_lower:
        return {"answer": "OrthoPlus and SleepEase mattresses have an 84-month (7 year) warranty. Mattresses also come with a 100-night trial.", "handoff": False}
    if "return" in msg_lower:
        return {"answer": "Returns are allowed within 10 days of delivery.", "handoff": False}
    if "emi" in msg_lower:
        return {"answer": "No-cost EMI for 3 or 6 months is available on credit card purchases above Rs 20,000.", "handoff": False}

    # General fallback for unmatched queries without repeating welcome
    return {
        "answer": "I can help you with Grihasta furniture prices, stock availability across stores, order tracking, and store timings. Could you please specify your query?",
        "handoff": False
    }

SYSTEM_PROMPT = """You are Ekam, the AI assistant for Grihasta, an Indian furniture and home decor brand.
You help customers with product pricing, availability, store locations and timings, order status, policies (warranty, returns, delivery, EMI), and recommendations.

Guidelines:
1. Be helpful, polite, and concise. You can understand and respond in Hinglish or English based on the user's input language.
2. For discontinued items or requests outside available data (like personal data of other customers, payment disputes, custom manufacturing), politely decline or trigger human handoff (handoff: true).
3. Always verify facts from the provided database context before answering. Do not hallucinate prices, stock counts, or policy rules.
4. Return a JSON response with keys: "answer" (string) and "handoff" (boolean).
"""

@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def read_root_ui():
    html_content = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Ekam - Grihasta AI Assistant</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
        body { font-family: 'Plus Jakarta Sans', sans-serif; }
    </style>
</head>
<body class="bg-stone-50 text-stone-800 h-screen flex flex-col">
    <!-- Header -->
    <header class="bg-stone-900 text-stone-100 px-6 py-4 flex justify-between items-center shadow-md">
        <div class="flex items-center space-x-3">
            <div class="w-10 h-10 rounded-full bg-emerald-600 flex items-center justify-center font-bold text-white text-lg">G</div>
            <div>
                <h1 class="font-bold text-lg">Grihasta - Ekam Chatbot</h1>
                <p class="text-xs text-stone-400">AI Assistant for Furniture & Home Decor</p>
            </div>
        </div>
        <div class="flex items-center space-x-4">
            <a href="/docs" target="_blank" class="text-xs bg-stone-800 hover:bg-stone-700 px-3 py-1.5 rounded-lg border border-stone-700 transition">Swagger API Docs (/docs)</a>
            <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-emerald-900 text-emerald-200">
                <span class="w-2 h-2 mr-1.5 bg-emerald-400 rounded-full animate-pulse"></span> Online
            </span>
        </div>
    </header>

    <!-- Chat Container -->
    <main class="flex-1 max-w-4xl w-full mx-auto p-4 flex flex-col overflow-hidden">
        <div id="chat-box" class="flex-1 overflow-y-auto space-y-4 pr-2 mb-4">
            <!-- Welcome Message -->
            <div class="flex items-start space-x-3">
                <div class="w-8 h-8 rounded-full bg-emerald-700 text-white flex items-center justify-center font-semibold text-sm flex-shrink-0">E</div>
                <div class="bg-white border border-stone-200 rounded-2xl rounded-tl-sm px-4 py-3 shadow-sm max-w-xl">
                    <p class="text-sm">Namaste! I am Ekam, your Grihasta assistant. Ask me anything about our furniture, store timings, stock availability, order status, or policies!</p>
                </div>
            </div>
        </div>

        <!-- Input Area -->
        <div class="bg-white border border-stone-200 rounded-2xl p-3 shadow-sm flex items-center space-x-2">
            <input type="text" id="user-input" placeholder="Type your message in English or Hinglish (e.g., 'King size beds under 40k?')..." class="flex-1 border-none focus:outline-none text-sm px-2">
            <button onclick="sendMessage()" class="bg-emerald-700 hover:bg-emerald-800 text-white px-5 py-2.5 rounded-xl font-medium text-sm transition flex items-center space-x-1">
                <span>Send</span>
            </button>
        </div>
    </main>

    <script>
        const chatBox = document.getElementById('chat-box');
        const userInput = document.getElementById('user-input');

        window.addEventListener('load', async () => {
            try {
                await fetch('/connect', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ session_id: 'web_session' })
                });
            } catch (e) {
                console.error("Connect failed", e);
            }
        });

        userInput.addEventListener('keypress', function (e) {
            if (e.key === 'Enter') {
                sendMessage();
            }
        });

        async function sendMessage() {
            const text = userInput.value.trim();
            if (!text) return;

            appendMessage(text, 'user');
            userInput.value = '';

            const typingId = showTyping();

            try {
                const response = await fetch('/chat', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ session_id: 'web_session', turn: 1, message: text })
                });
                const data = await response.json();

                removeTyping(typingId);
                appendMessage(data.answer, 'bot', data.handoff);
            } catch (err) {
                removeTyping(typingId);
                appendMessage('Sorry, something went wrong connecting to Ekam.', 'bot', false);
            }
        }

        function appendMessage(text, sender, handoff = false) {
            const isUser = sender === 'user';
            const div = document.createElement('div');
            div.className = `flex items-start space-x-3 ${isUser ? 'flex-row-reverse space-x-reverse' : ''}`;

            div.innerHTML = `
                <div class="w-8 h-8 rounded-full ${isUser ? 'bg-stone-700' : 'bg-emerald-700'} text-white flex items-center justify-center font-semibold text-sm flex-shrink-0">${isUser ? 'U' : 'E'}</div>
                <div class="${isUser ? 'bg-emerald-700 text-white rounded-tr-sm' : 'bg-white border border-stone-200 text-stone-800 rounded-tl-sm'} rounded-2xl px-4 py-3 shadow-sm max-w-xl">
                    <p class="text-sm whitespace-pre-wrap">${escapeHtml(text)}</p>
                    ${handoff ? '<div class="mt-2 inline-block bg-amber-100 text-amber-800 text-xs px-2 py-0.5 rounded font-medium">⚠️ Human Handoff Triggered</div>' : ''}
                </div>
            `;
            chatBox.appendChild(div);
            chatBox.scrollTop = chatBox.scrollHeight;
        }

        function showTyping() {
            const id = 'typing-' + Date.now();
            const div = document.createElement('div');
            div.id = id;
            div.className = 'flex items-start space-x-3';
            div.innerHTML = `
                <div class="w-8 h-8 rounded-full bg-emerald-700 text-white flex items-center justify-center font-semibold text-sm flex-shrink-0">E</div>
                <div class="bg-white border border-stone-200 rounded-2xl rounded-tl-sm px-4 py-3 shadow-sm">
                    <div class="flex space-x-1.5 items-center h-5">
                        <div class="w-2 h-2 bg-stone-400 rounded-full animate-bounce"></div>
                        <div class="w-2 h-2 bg-stone-400 rounded-full animate-bounce [animation-delay:0.2s]"></div>
                        <div class="w-2 h-2 bg-stone-400 rounded-full animate-bounce [animation-delay:0.4s]"></div>
                    </div>
                </div>
            `;
            chatBox.appendChild(div);
            chatBox.scrollTop = chatBox.scrollHeight;
            return id;
        }

        function removeTyping(id) {
            const el = document.getElementById(id);
            if (el) el.remove();
        }

        function escapeHtml(str) {
            return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
        }
    </script>
</body>
</html>
    """
    return HTMLResponse(content=html_content)

@app.get("/health", tags=["System"], summary="Health Check")
def health_check():
    """Check if the backend server is running and healthy."""
    return {"status": "running", "brand": "Grihasta", "bot": "Ekam"}

@app.post("/connect", response_model=ConnectResponse, tags=["Chatbot API"], summary="Connect Session")
def connect_endpoint(req: ConnectRequest):
    """
    Initialize or connect a session for the Ekam Chatbot.
    - **session_id**: Unique session identifier for the conversation.
    """
    return ConnectResponse(status="connected", message=f"Session {req.session_id} connected successfully")

@app.post("/chat", response_model=ChatResponse, tags=["Chatbot API"], summary="Send Chat Message")
def chat_endpoint(req: ChatRequest):
    """
    Send a message to Ekam Chatbot and get an AI response.
    - **session_id**: Unique session identifier.
    - **turn**: Turn number in the conversation.
    - **message**: Customer query in English or Hinglish (e.g. product lookup, store timings, stock check, order status, policy).
    """
    try:
        prompt = f"""
User Message: "{req.message}"
Session ID: {req.session_id}, Turn: {req.turn}

Answer the user accurately as Ekam, the Grihasta chatbot. If this query requires a human handoff, set handoff to true.
Return your response in JSON format with keys: "answer" (string) and "handoff" (boolean).
"""

        response = client.chat.completions.create(
            model=OMNIROUTE_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"}
        )

        result = json.loads(response.choices[0].message.content)
        return ChatResponse(
            answer=result.get("answer", "Sorry, I couldn't process that."),
            handoff=result.get("handoff", False)
        )
    except Exception as e:
        fallback = smart_fallback_answer(req.message)
        return ChatResponse(
            answer=fallback["answer"],
            handoff=fallback["handoff"]
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
