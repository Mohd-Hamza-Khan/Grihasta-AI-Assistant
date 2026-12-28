# 🛋️ Grihasta AI Assistant — Ekam Chatbot

(Ekam AI Build Sprint | Unstop Hackathon)

Welcome to the official GitHub repository for Ekam, the intelligent conversational assistant built for Grihasta, an Indian furniture and home decor brand.

---

## 🌐 Live Deployment

Public FastAPI Application URL:
https://grihasta-ai-assistant.onrender.com/

- Web Chat Interface: https://grihasta-ai-assistant.onrender.com/
- API Health Check: https://grihasta-ai-assistant.onrender.com/health
- Swagger API Documentation: https://grihasta-ai-assistant.onrender.com/docs

The application is publicly accessible through Render and can be tested using the above endpoints.

---

## 🚀 Overview

Ekam is designed to seamlessly handle customer queries regarding:

- Furniture pricing and product details.
- Variant colors and sizes.
- Store locations and experience zones.
- Real-time store stock availability.
- Order tracking and itemized order details.
- Company policies, including warranty, returns, delivery charges, and no-cost EMI.

---

## 🛠️ Tech Stack

- Backend Framework: FastAPI (Python)
- Database: SQLite ("grihasta.db" relational schema)
- AI / LLM Integration: Open-source LLM running on a locally hosted inference server, accessed through an OpenAI-compatible API.
- Frontend UI: Tailwind CSS (Responsive Chat Interface)
- Deployment: Render (Render Blueprint "render.yaml")

---

## 🤖 LLM Infrastructure & Deployment Note

Note to the Ekam App Team:

The Ekam chatbot uses an open-source Large Language Model (LLM) served through our own local inference server. The application communicates with the model through an OpenAI-compatible API interface.

We are not dependent on a proprietary hosted LLM for inference. The LLM runs on our locally configured server, while the FastAPI application is publicly deployed on Render.

Please note that the public Render URL hosts the FastAPI application. The LLM inference server is configured separately on our side.

If the Ekam App Team requires any additional information regarding the LLM architecture, API integration, or deployment configuration, please feel free to reach out to us via email.

---

## 📡 API Endpoints (As per API Spec)

Endpoint| Method| Description
"/"| "GET"| Interactive Web UI Chat Interface
"/health"| "GET"| System health status check
"/connect"| "POST"| Initialize / connect chat session
"/chat"| "POST"| Send customer message and receive Ekam's AI response + handoff flag
"/docs"| "GET"| Interactive Swagger API Documentation

Example Request ("POST /chat")

{
  "session_id": "s01",
  "turn": 1,
  "message": "What is the price of the Aurelia sofa 3 seater?"
}

Example Response ("POST /chat")

{
  "answer": "Aurelia 3 seater: Emerald Rs 71,459 (10% off MRP Rs 79,399), Navy Rs 79,399.",
  "handoff": false
}

---

💻 Local Setup & Installation

1. Clone the repository:
   
   git clone https://github.com/your-username/ekam-chatbot.git
cd Ekam-Chatbot

2. Install dependencies:
   
   pip install -r requirements.txt

3. Set up environment variables (".env"):
   
   OMNIROUTE_BASE_URL=YOUR_SPECIFIC_LLM_BASE_URL
OMNIROUTE_API_KEY=YOUR_LLM_API_KEY
OMNIROUTE_MODEL=MODEL_NAME

4. Initialize Database & Run Server:
   
   python scripts/setup_database.py
python app.py

5. Access the Application:
   
   - Web Chat UI: "http://localhost:8000"
   - Swagger API Docs: "http://localhost:8000/docs"

---

☁️ Deployment on Render

This project is configured for deployment on Render using "render.yaml".

1. Push this repository to GitHub.
2. On the "Render Dashboard" (https://dashboard.render.com/), click New > Blueprint.
3. Select your repository. Render will automatically build and deploy the FastAPI server.

Live Application: https://grihasta-ai-assistant.onrender.com/

---

📩 Contact & Communication

For any technical queries, integration requirements, or clarification regarding the open-source LLM and its local inference server, please contact us via email.

Ekam App Team: Please note that our chatbot uses an open-source LLM hosted on our local inference server. The publicly accessible FastAPI application is deployed on Render.

Thank you!