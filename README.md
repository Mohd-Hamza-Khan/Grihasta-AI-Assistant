# 🛋️ Grihasta AI Assistant — Ekam Chatbot
*(Ekam AI Build Sprint | Unstop Hackathon 2.0)*

Welcome to the official GitHub repository for **Ekam**, the intelligent conversational assistant built for **Grihasta**, an Indian furniture and home decor brand.

---

## 🚀 Overview
Ekam is designed to seamlessly handle customer queries regarding furniture pricing, variant colors/sizes, store locations & experience zones, real-time store stock availability, order tracking & itemized details, and company policies (warranty, returns, delivery charges, no-cost EMI).

---

## 🛠️ Tech Stack
- **Backend Framework:** FastAPI (Python)
- **Database:** SQLite (`grihasta.db` relational schema)
- **AI / LLM Integration:** OpenAI-compatible LLM client (OmniRoute / Jarvis)
- **Frontend UI:** Tailwind CSS (Responsive Chat Interface)
- **Deployment:** Render (Render Blueprint `render.yaml`)

---

## 📡 API Endpoints (As per API Spec)

| Endpoint | Method | Description |
| :--- | :--- | :--- |
| `/` | `GET` | Interactive Web UI Chat Interface |
| `/health` | `GET` | System health status check |
| `/connect` | `POST` | Initialize / connect chat session |
| `/chat` | `POST` | Send customer message and receive Ekam's AI response + handoff flag |
| `/docs` | `GET` | Interactive Swagger API Documentation |

### Example Request (`POST /chat`)
```json
{
  "session_id": "s01",
  "turn": 1,
  "message": "What is the price of the Aurelia sofa 3 seater?"
}
```

### Example Response (`POST /chat`)
```json
{
  "answer": "Aurelia 3 seater: Emerald Rs 71,459 (10% off MRP Rs 79,399), Navy Rs 79,399.",
  "handoff": false
}
```

---

## 💻 Local Setup & Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/your-username/ekam-chatbot.git
   cd Ekam-Chatbot
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables (`.env`):**
   ```env
   OMNIROUTE_BASE_URL=YOUR_SPECIFIC_LLM_BASE_URL
   OMNIROUTE_API_KEY=YOUR_LLM_API_KEY
   OMNIROUTE_MODEL=MODEL_NAME
   ```

4. **Initialize Database & Run Server:**
   ```bash
   python scripts/setup_database.py
   python app.py
   ```

5. **Access the Application:**
   - **Web Chat UI:** `http://localhost:8000`
   - **Swagger API Docs:** `http://localhost:8000/docs`

---

## ☁️ Deployment on Render

This project is configured for one-click deployment on Render using `render.yaml`.
1. Push this repository to GitHub.
2. On [Render Dashboard](https://dashboard.render.com/), click **New > Blueprint**.
3. Select your repository. Render will automatically build and deploy the FastAPI server.

---

## 🏆 Hackathon Submission Details
- **Team/Developer:** Ekam AI Build Sprint Participant
- **Submission Components:** GitHub Repo, Live API Base URL, and 2-3 minute Demo Video.
