import os
import sqlite3
import json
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
            return [{"error": "Database grihasta.db not found."}]
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(query)
        rows = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return rows
    except Exception as e:
        return [{"error": str(e)}]

def get_db_context(message: str) -> str:
    """Gather relevant context from database based on keywords in message."""
    context_parts = []

    policies = execute_sql("SELECT policy_key, policy_text FROM policies")
    context_parts.append(f"Policies: {json.dumps(policies)}")

    stores = execute_sql("SELECT store_id, store_name, city, state, opens_at, closes_at, weekly_off, has_experience_zone FROM stores")
    context_parts.append(f"Stores: {json.dumps(stores)}")

    import re
    order_match = re.search(r'\b(5\d{4})\b', message)
    if order_match:
        order_id = order_match.group(1)
        orders = execute_sql(f"SELECT * FROM orders WHERE order_id = {order_id}")
        items = execute_sql(f"""
            SELECT oi.*, p.product_name, v.sku, v.size, v.colour
            FROM order_items oi
            JOIN variants v ON oi.variant_id = v.variant_id
            JOIN products p ON v.product_id = p.product_id
            WHERE oi.order_id = {order_id}
        """)
        context_parts.append(f"Order {order_id} details: {json.dumps(orders)}")
        context_parts.append(f"Order {order_id} items: {json.dumps(items)}")

    products = execute_sql("SELECT p.product_id, p.product_name, p.category, p.material, p.status, v.variant_id, v.sku, v.size, v.colour, v.mrp, v.sale_price, v.is_sellable FROM products p JOIN variants v ON p.product_id = v.product_id")
    context_parts.append(f"All Products & Variants: {json.dumps(products)}")

    stock = execute_sql("SELECT s.store_id, st.store_name, st.city, s.variant_id, s.qty_available FROM stock s JOIN stores st ON s.store_id = st.store_id")
    context_parts.append(f"Stock Info: {json.dumps(stock)}")

    return "\n".join(context_parts)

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
        db_context = get_db_context(req.message)

        prompt = f"""
User Message: "{req.message}"
Session ID: {req.session_id}, Turn: {req.turn}

Database Context:
{db_context}

Answer the user accurately as Ekam, the Grihasta chatbot based on the database context. If this query requires a human handoff (e.g. discontinued launch dates, other customer info, payment disputes, custom sizes, or information not present in the database), set handoff to true and state that you are connecting them to a human agent.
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
        return ChatResponse(
            answer=f"Namaste! I am Ekam, your Grihasta assistant. I received your message: '{req.message}'. (Error: {str(e)})",
            handoff=False
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
