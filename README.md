# LLM Evaluation Dashboard for RLHF

![LLM Eval Dashboard Preview](./client/src/assets/hero.png) *(Placeholder if you add a screenshot to assets)*

A production-grade, full-stack annotation workbench designed for Reinforcement Learning from Human Feedback (RLHF) and Supervised Fine-Tuning (SFT) pipelines. 

This platform allows AI practitioners to intuitively submit prompts, run parallel generations across multiple LLM providers, and collect structured human preference data (rankings and qualitative scores) which map directly to Direct Preference Optimization (DPO) datasets.

## 🚀 Features

- **Parallel LLM Generation**: Simultaneously queries OpenAI, Google Gemini, and Mock providers using asynchronous task execution to minimize latency.
- **Side-by-side Comparisons**: Clean, minimalist UI for directly comparing multi-model outputs.
- **Preference Data Collection**: Collects multi-dimensional scores (Accuracy, Clarity, Helpfulness) and rankings for Reward Model training.
- **Provider Adapter Pattern**: Highly extensible architecture allowing seamless integration of new LLM APIs.
- **Real-time Metrics Dashboard**: Visualizes Cohen's Kappa (inter-annotator agreement), model win-rates, and dimension breakdowns using Recharts.
- **Historical Audit Log**: Navigate past evaluations and read-only prompts in a dedicated History view.

## 🛠️ Tech Stack

- **Backend**: Python 3.14, FastAPI, Motor (Async MongoDB Driver), Pydantic
- **Frontend**: React 18, Vite, React Router, Recharts, Vanilla CSS
- **Database**: MongoDB Atlas
- **LLM Integrations**: `openai` (AsyncOpenAI), `google-generativeai`

## 🏃‍♂️ Getting Started

### 1. Database Setup
Register for a free tier [MongoDB Atlas](https://www.mongodb.com/cloud/atlas) cluster. Ensure your current IP is whitelisted under **Network Access** to avoid TLS handshake failures.

### 2. Backend (FastAPI)
```bash
cd server
python -m venv venv
source venv/Scripts/activate  # Or venv\Scripts\activate on Windows
pip install -r requirements.txt
```

Create a `server/.env` file with your credentials:
```env
MONGODB_URI=mongodb+srv://<user>:<password>@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority
DATABASE_NAME=LLM
CORS_ORIGINS=["http://localhost:5173", "http://localhost:3000"]
OPENAI_API_KEY=sk-...
GEMINI_API_KEY=AIzaSy...
```

Run the backend:
```bash
python -m uvicorn app.main:app --reload --port 8000
```
API Documentation will be available at `http://localhost:8000/docs`.

### 3. Frontend (React)
```bash
cd client
npm install
npm run dev
```
Access the application at `http://localhost:5173`.

## 🧠 Evaluation Metrics

We compute inter-annotator agreement using **Cohen's Kappa**. 
- Values `< 0.20`: Slight agreement (ambiguous prompt/models)
- Values `0.21 - 0.40`: Fair agreement
- Values `> 0.60`: Substantial agreement (high confidence pair for RLHF)

## 📁 Repository Structure
See `ARCHITECTURE.md` for a detailed breakdown of the system design.
