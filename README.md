# 🌸 AuroraMind – AI-Powered Mind Wellness & Digital Journal

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.59-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![Google Gemini](https://img.shields.io/badge/Google-Gemini_AI-4285F4?style=for-the-badge&logo=google&logoColor=white)
![Google OAuth](https://img.shields.io/badge/Auth-Google_OAuth-4285F4?style=for-the-badge&logo=google&logoColor=white)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Plotly](https://img.shields.io/badge/Charts-Plotly-3F4F75?style=for-the-badge&logo=plotly&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Active-success?style=for-the-badge)
![AI Powered](https://img.shields.io/badge/AI-Powered-purple?style=for-the-badge)

### *Empowering Mental Wellness Through AI, Intelligent Journaling & Personalized Insights*

An AI-powered mental wellness platform that combines conversational AI, secure journaling, mood tracking, personalized wellness analytics, and interactive visualizations to help users better understand and improve their emotional well-being.

Built using **FastAPI**, **Streamlit**, **Google Gemini AI**, **Google OAuth**, **SQLite**, and **Plotly**.


# 🌟 Overview

AuroraMind is a full-stack AI wellness application designed to provide users with a secure and intelligent environment for emotional reflection and mental wellness tracking.

The platform combines modern Artificial Intelligence with personalized journaling, mood analytics, conversational assistance, and secure authentication to create a private digital wellness companion.

Unlike traditional journaling applications, AuroraMind provides context-aware AI conversations, wellness insights, historical trend analysis, and interactive dashboards to help users monitor their emotional growth over time.

---

# ✨ Features

## 🔐 Secure Authentication

- Google OAuth 2.0 Login
- Secure user verification
- Session-based authentication
- Protected user data

---

## 🤖 AI Wellness Assistant

- Context-aware conversations
- Real-time streaming AI responses
- Personalized emotional support
- Intelligent wellness guidance
- Conversation history awareness

---

## 📖 Smart Digital Journal

- Daily journal entries
- Personal reflections
- Mood-aware journaling
- Historical journal management

---

## 😊 Mood Tracking

- Daily emotional logging
- Mood trend analysis
- Wellness score calculation
- Emotional behavior tracking

---

## 📊 Wellness Analytics Dashboard

- Interactive Plotly charts
- Mood history visualization
- Weekly wellness reports
- AI-generated insights
- Exit wellness analysis

---

## 📥 Data Export

- Export wellness reports
- Download JSON data
- Secure local storage

---

## 🎨 Modern User Interface

- Beautiful Glassmorphism design
- Pastel themed dashboard
- Responsive layout
- Interactive analytics
- Smooth streaming chat experience

---

# 🏗 System Architecture

```
                    Google OAuth
                          │
                          ▼
                Secure Authentication
                          │
                          ▼
                  FastAPI Backend API
        ┌──────────────┼──────────────┐
        ▼              ▼              ▼
   Gemini AI      SQLite Database   Analytics Engine
        │              │              │
        └──────────────┼──────────────┘
                       ▼
               Streamlit Frontend
```


# 📦 Requirements

AuroraMind requires **Python 3.10+** (Python 3.11 recommended) and the following core libraries:

| Package | Purpose |
|---------|----------|
| FastAPI | Backend REST API framework |
| Uvicorn | ASGI server for FastAPI |
| Streamlit | Interactive frontend interface |
| Google Gemini AI | AI-powered wellness assistant |
| Google Auth | Google OAuth authentication |
| HTTPX | Backend API communication |
| Requests | HTTP client support |
| Plotly | Interactive analytics & charts |
| SQLite | Local data storage |
| Python Dotenv | Environment variable management |
| Pydantic | Data validation and request models |

### Core Dependencies

```text
fastapi>=0.115.0
uvicorn[standard]>=0.30.0
streamlit>=1.59.0
google-genai>=1.0.0
google-auth>=2.35.0
httpx>=0.28.0
requests>=2.32.0
plotly>=5.24.0
python-dotenv>=1.0.1
pydantic>=2.10.0
pydantic-settings>=2.6.0
```

### Optional Dependencies (Future Enhancements)

If enabling Retrieval-Augmented Generation (RAG):

```text
scikit-learn>=1.5.0
sentence-transformers>=3.0.0
chromadb>=0.5.0
langchain>=0.3.0
langchain-core>=0.3.0
```

> **Tip:** For an exact environment matching your development setup, generate a pinned dependency file using:

```bash
pip freeze > requirements.txt
```

or automatically infer dependencies from your project:

```bash
pip install pipreqs
pipreqs . --force
```

---

# 📂 Project Structure

```
AuroraMind/
│
├── app.py                 # Streamlit Frontend
├── main.py                # FastAPI Backend
├── prompts.py             # AI Prompt Templates
├── test_client.py         # CLI Test Client
├── assets/
│     └── background.png
├── Screenshots/
├── requirements.txt
├── README.md
└── .gitignore
```

---

# 🚀 Installation

Clone the repository

```bash
git clone https://github.com/priyanshi17112007/Smart_Domain_Assistant--Aurora-Mind-Mind-Wellness-Journal.git

cd Smart_Domain_Assistant--Aurora-Mind-Mind-Wellness-Journal
```

Create a virtual environment

```bash
python -m venv .venv
```

Windows

```bash
.venv\Scripts\activate
```

Linux/macOS

```bash
source .venv/bin/activate
```

Install dependencies

```bash
pip install -r requirements.txt
```

---

# 🔑 Environment Variables

Create a `.env` file.

```env
APP_NAME=AuroraMind

GEMINI_API_KEY=YOUR_GEMINI_API_KEY

GOOGLE_CLIENT_ID=YOUR_GOOGLE_CLIENT_ID

GOOGLE_CLIENT_SECRET=YOUR_GOOGLE_CLIENT_SECRET

ENVIRONMENT=development
```

> **Never commit your `.env` file or API credentials to GitHub.**

---

# ▶ Running the Project

### Start FastAPI Backend

```bash
uvicorn main:app --reload
```

---

### Start Streamlit Frontend

```bash
streamlit run app.py
```

---

### Optional CLI Test Client

```bash
python test_client.py
```

---

# 🔌 API Overview

| Endpoint | Method | Description |
|-----------|--------|-------------|
| `/auth/login` | GET | Google OAuth Login |
| `/auth/callback` | GET | Authentication Callback |
| `/auth/login` | POST | User Verification |
| `/assistant/stream` | POST | Streaming AI Assistant |
| `/analytics/exit-report/{email}` | GET | Weekly Wellness Report |

---

# 🧠 AI Workflow

AuroraMind follows a structured AI pipeline:

1. User Authentication
2. Conversation Processing
3. Context Collection
4. Journal Retrieval
5. Dynamic Prompt Construction
6. Gemini AI Response Generation
7. Streaming Response Delivery
8. Analytics Update

---

# 🚀 Future Enhancements

- Semantic Memory Search
- Vector Database Integration
- Voice-based AI Assistant
- PDF Wellness Reports
- Email Wellness Summaries
- Cloud Database Support
- Docker Deployment
- CI/CD Pipeline
- Multi-language Support

---

# 🔒 Security

- Google OAuth Authentication
- Secure Session Tokens
- Environment Variable Protection
- Local SQLite Storage
- API Key Isolation
- Sensitive Data Excluded via `.gitignore`

---

# 👩‍💻 Developer

**Priyanshi Sharma**

Python • FastAPI • Streamlit • Artificial Intelligence • Agentic AI • Backend Development 

---

# 📄 License

This project is licensed under the **MIT License**.

---


