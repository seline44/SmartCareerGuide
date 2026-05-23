# 🧠 Knowledge-Based Career Guidance System — Web App

A senior-year project upgraded from a local website to a full web application with user authentication, personal dashboards, and cloud deployment support.

---

## ✨ What's New (Web App Upgrade)

| Feature | Before | After |
|---|---|---|
| User accounts | ❌ | ✅ Register & Login with email/password |
| Personal data | ❌ | ✅ Recommendations saved per user |
| Session security | ❌ | ✅ Hashed passwords, Flask-Login sessions |
| Dashboard | ❌ | ✅ Personal history, stats, top career |
| Cloud-ready DB | ❌ | ✅ MongoDB Atlas support via env variable |
| Protected routes | ❌ | ✅ All pages require login |

---

## 🗂️ Project Structure

```
career-webapp/
├── app.py                  ← Main Flask app (auth + AI engine)
├── career_model.pkl        ← Trained Decision Tree model
├── requirements.txt        ← Python dependencies
├── .env.example            ← Environment variable template
├── data/
│   └── student-scores-6k.csv
├── templates/
│   ├── login.html          ← Sign in page (NEW)
│   ├── register.html       ← Create account page (NEW)
│   ├── dashboard.html      ← Personal history dashboard (NEW)
│   ├── index.html          ← Main guidance UI (updated)
│   └── students.html       ← Student database view
└── static/
    ├── main.js
    └── style.css
```

---

## ⚙️ Setup & Installation

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env with your values
```

### 3. Run locally

```bash
python app.py
```

Open: http://127.0.0.1:5000

---

## 🌐 Deployment (Go Live)

### Step 1 — MongoDB Atlas (Cloud Database)

1. Go to https://www.mongodb.com/cloud/atlas and create a free account
2. Create a free cluster (M0 tier)
3. Click **Connect → Drivers** and copy the connection string
4. In your `.env`, set:
   ```
   MONGO_URI=mongodb+srv://user:password@cluster.xxxxx.mongodb.net/careerpath
   ```

### Step 2 — Deploy to Render.com (Free hosting)

1. Push your project to GitHub
2. Go to https://render.com → New Web Service → Connect GitHub repo
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:app`
5. Add environment variables: `MONGO_URI`, `SECRET_KEY`

> Add `gunicorn` to requirements.txt before deploying:
> ```
> gunicorn>=21.0.0
> ```

---

## 🏗️ System Architecture

```
User Browser
     │
     ▼
Flask Web App (app.py)
     │
     ├── Auth Routes (/login, /register, /logout)
     │        └── Flask-Login + Flask-Bcrypt
     │
     ├── Protected Routes (require login)
     │        ├── / → Main guidance UI
     │        ├── /dashboard → Personal history
     │        └── /students → Student database
     │
     ├── AI Engine
     │        ├── Week 1: Forward Chaining (rules-based)
     │        ├── Week 2: Decision Tree (ML model)
     │        └── Week 3: Knowledge Graph + Conflict Resolution
     │
     └── MongoDB
              ├── users          ← registered accounts
              ├── profiles       ← per-user form submissions
              ├── recommendations ← per-user AI results
              └── students       ← 6k CSV dataset
```

---

## 🔐 Security Notes

- Passwords are **bcrypt-hashed** — never stored as plain text
- Sessions use a **secret key** (set in `.env`)
- All routes are **protected** with `@login_required`
- The `SECRET_KEY` must be a long random string in production

Generate a secure key:
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.10+ |
| Web Framework | Flask 3.0 |
| Authentication | Flask-Login + Flask-Bcrypt |
| Database | MongoDB (local) / MongoDB Atlas (cloud) |
| ML Model | Scikit-learn Decision Tree (.pkl) |
| AI Engine | Custom Forward Chaining + Knowledge Graph |
| Frontend | HTML5, CSS3, Vanilla JavaScript |

---

## 👩‍💻 Author

Seline Atieno Ochieng and team  
Software Engineering — Senior Year Project
