# 🌾 MandiMitra AI
**Autonomous Vernacular Mandi & Harvest Decision Agent for Smallholder Farmers**

Built on Theme: Agentic AI & Automation.

---

## 💡 What This Project Does
Smallholder farmers lose income due to fragmented mandi prices, sudden weather spoilage, and middleman commissions. **MandiMitra AI** listens to a farmer's voice query in regional languages (Telugu, Hindi, English), automatically checks live mandi prices and 7-day weather forecasts, calculates net profit after transport and spoilage costs, and recommends the best action (*Sell Locally*, *Reroute to Nearby Mandi*, or *Cold Storage*) with a one-tap buyer alert.

---

## 🛠️ Tech Stack
* **Backend & AI Agent:** Python, FastAPI, LangGraph, Groq API (Llama 3.3 & Whisper)
* **Vernacular Voice:** Sarvam AI / Bhashini
* **Data APIs:** Agmarknet (data.gov.in), Open-Meteo Weather API
* **Frontend:** React / Next.js, Tailwind CSS
* **Notifications:** Telegram Bot / Twilio WhatsApp API

---

## 🚀 How to Run Locally

### 1. Start the Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```
The backend will run at `http://127.0.0.1:8000` (API docs at `http://127.0.0`).

### 2. Start the Frontend
```bash
cd frontend
npm install
npm run dev
```
The website will open at `http://localhost:3000`.
