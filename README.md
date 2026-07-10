# Study Buddy 🎓

> AI-powered notes summarizer and quiz generator for students — built with FastAPI + Google Gemini + vanilla HTML/CSS/JS.

---

## Features

| # | Feature | Details |
|---|---------|---------|
| 1 | **User Auth** | Signup / login with bcrypt passwords + JWT tokens |
| 2 | **Notes Summarizer** | Paste notes → AI bullet-point summary |
| 3 | **File Upload** | Upload PDF or DOCX — text extracted automatically |
| 4 | **Quiz Generator** | 3–15 MCQs with Easy / Medium / Hard difficulty |
| 5 | **Difficulty Levels** | Easy (recall) · Medium (reasoning) · Hard (analysis) |
| 6 | **PDF Export** | Download your quiz as a branded PDF with answer key |
| 7 | **Urdu Support** | Notes in Urdu → summary & quiz in English or Urdu |
| 8 | **History** | All past notes and quizzes saved per user |
| 9 | **Dark Mode** | Toggle with localStorage persistence |

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.11+, FastAPI |
| Database | SQLite via SQLAlchemy |
| AI | Google Gemini API (`gemini-2.0-flash`) |
| Auth | passlib (bcrypt) + python-jose (JWT) |
| PDF parsing | pypdf, python-docx |
| PDF export | fpdf2 |
| Frontend | HTML5, CSS3 (vanilla), JavaScript (ES2020) |

---

## Project Structure

```
study-buddy/
├── main.py                          # FastAPI app entry point
├── database.py                      # SQLAlchemy engine + ORM models
├── routers/
│   ├── auth.py                      # /auth/signup, /auth/login, /auth/me
│   ├── notes.py                     # /notes/upload, /notes/summarize, /notes/history
│   └── quiz.py                      # /quiz/generate, /quiz/history, /quiz/{id}/download
├── services/
│   ├── ai_service.py                # Gemini API: summarize + quiz generation
│   ├── file_extract_service.py      # PDF / DOCX text extraction
│   ├── pdf_service.py               # Quiz → PDF export via fpdf2
│   └── db_service.py                # CRUD helpers
├── models/
│   └── schemas.py                   # Pydantic v2 request/response schemas
├── static/
│   ├── login.html                   # Login page
│   ├── signup.html                  # Signup page
│   ├── dashboard.html               # Main app page
│   ├── style.css                    # Global design system
│   └── app.js                       # Dashboard JS logic
├── .env.example                     # Environment variable template
├── requirements.txt                 # Pinned Python dependencies
└── README.md
```

---

## Setup & Run Locally

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/study-buddy.git
cd study-buddy
```

### 2. Create a Virtual Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Set Up Environment Variables

```bash
# Copy the example file
cp .env.example .env
```

Open `.env` and fill in:

```env
GEMINI_API_KEY=your_gemini_api_key_here
JWT_SECRET_KEY=your_super_secret_jwt_key_here
```

**Getting your Gemini API key:**
1. Visit [Google AI Studio](https://aistudio.google.com/app/apikey)
2. Click **Create API Key**
3. Copy it into `.env`

**Generating a secure JWT secret:**
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

### 5. Run the Server

```bash
uvicorn main:app --reload
```

The server starts at **http://localhost:8000**

- 🌐 App → http://localhost:8000
- 📖 API Docs → http://localhost:8000/api/docs

---

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `GEMINI_API_KEY` | ✅ Yes | — | Google Gemini API key |
| `JWT_SECRET_KEY` | ✅ Yes | `change-me-in-production` | JWT signing secret |
| `JWT_ALGORITHM` | No | `HS256` | JWT algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | `60` | Token TTL in minutes |
| `DATABASE_URL` | No | `sqlite:///./study_buddy.db` | SQLAlchemy database URL |
| `MAX_UPLOAD_SIZE` | No | `10485760` | Max file upload size (bytes) |

---

## API Reference

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/signup` | Register — body: `{name, email, password}` |
| POST | `/auth/login` | Login — body: `{email, password}` → returns JWT |
| GET | `/auth/me` | Get current user profile |

### Notes
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/notes/upload` | Upload PDF/DOCX → returns extracted text |
| POST | `/notes/summarize` | Summarize notes → saves Note to DB |
| GET | `/notes/history` | Paginated list of user's past notes |

### Quiz
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/quiz/generate` | Generate MCQ quiz → saves Quiz to DB |
| GET | `/quiz/history` | Paginated list of user's past quizzes |
| GET | `/quiz/{quiz_id}/download` | Download quiz as PDF |

---

## Deploying on Render.com

### 1. Push to GitHub
```bash
git init && git add . && git commit -m "Initial commit"
git remote add origin https://github.com/yourusername/study-buddy.git
git push -u origin main
```

### 2. Create a New Web Service on Render
1. Go to [render.com](https://render.com) → **New → Web Service**
2. Connect your GitHub repository
3. Configure the service:

| Setting | Value |
|---------|-------|
| **Name** | `study-buddy` |
| **Environment** | `Python 3` |
| **Build Command** | `pip install -r requirements.txt` |
| **Start Command** | `uvicorn main:app --host 0.0.0.0 --port $PORT` |

### 3. Add Environment Variables
In the Render dashboard → **Environment** tab, add:
- `GEMINI_API_KEY` = your key
- `JWT_SECRET_KEY` = your secret

### 4. Deploy
Click **Deploy**. Render will build and serve your app at `https://study-buddy.onrender.com`.

> **Note:** The SQLite file is stored on the ephemeral disk on Render's free plan and will reset on each deploy. For persistent storage, upgrade to a paid plan and use a persistent disk, or switch to PostgreSQL.

---

## Urdu Support

Study Buddy supports Urdu notes natively:
1. Switch the language toggle to **اردو** on the dashboard
2. Paste or upload Urdu notes
3. The AI will summarize and quiz in Urdu (or English if you keep EN selected)

---

## License

MIT — see [LICENSE](LICENSE) for details.

---

*Built with ❤️ by Areej Fatima*
