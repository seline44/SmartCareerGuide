# ============================================================
#   KNOWLEDGE-BASED CAREER GUIDANCE SYSTEM — WEB APP
#   Upgraded with: Auth (Register/Login), User Sessions,
#   Personal History, Dashboard, Cloud-ready MongoDB
#   Original AI: Week 1 (Forward Chaining) + Week 2 (Decision Tree)
#                + Week 3 (Knowledge Graph + Conflict Resolution)
# ============================================================

from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_bcrypt import Bcrypt
from pymongo import MongoClient
from bson import ObjectId
from datetime import datetime
import csv, os, pickle, re

app = Flask(__name__)

# ── Secret key for sessions (change this to a strong random string in production) ──
app.secret_key = os.environ.get("SECRET_KEY", "career-kbs-secret-key-change-in-prod")

# ── Extensions ─────────────────────────────────────────────────
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message = "Please log in to access the Career Guidance System."

# ── MongoDB ──────────────────────────────────────────────────
# For deployment: set MONGO_URI env variable to your MongoDB Atlas connection string
# e.g. mongodb+srv://user:password@cluster.mongodb.net/careerpath
MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")
client        = MongoClient(MONGO_URI)
db            = client["careerpath"]
students_col  = db["students"]
profiles_col  = db["profiles"]
recommend_col = db["recommendations"]
users_col     = db["users"]          # NEW: stores registered users

# ── Load trained Decision Tree (Week 2) ──────────────────────
MODEL_PATH = os.path.join(os.path.dirname(__file__), "career_model.pkl")
DT_MODEL = None
DT_ENCODER = None
FEATURE_COLS = None


def load_decision_tree_assets():
    global DT_MODEL, DT_ENCODER, FEATURE_COLS
    if DT_MODEL is None:
        with open(MODEL_PATH, "rb") as f:
            saved = pickle.load(f)
        DT_MODEL = saved["model"]
        DT_ENCODER = saved["encoder"]
        FEATURE_COLS = saved["feature_cols"]
    return DT_MODEL, DT_ENCODER, FEATURE_COLS


# ============================================================
# USER MODEL (Flask-Login)
# ============================================================
class User(UserMixin):
    def __init__(self, user_doc):
        self.id       = str(user_doc["_id"])
        self.email    = user_doc["email"]
        self.name     = user_doc["name"]
        self.role     = user_doc.get("role", "student")  # "student" or "admin"
        self.created  = user_doc.get("created_at", datetime.utcnow())

@login_manager.user_loader
def load_user(user_id):
    try:
        doc = users_col.find_one({"_id": ObjectId(user_id)})
        return User(doc) if doc else None
    except Exception:
        return None


# ============================================================
# WEEK 1: CAREER KNOWLEDGE BASE
# ============================================================
CAREER_KNOWLEDGE_BASE = {
    "Software Engineer": {
        "required_interests": ["computers", "technology", "problem_solving"],
        "required_skills":    ["math", "logic", "programming"],
        "ideal_traits":       ["analytical", "detail_oriented", "patient"],
        "description":        "Designs and builds software applications and systems.",
        "related_careers":    ["Game Developer", "Accountant", "Stock Investor"]
    },
    "Doctor": {
        "required_interests": ["biology", "health", "helping_people"],
        "required_skills":    ["science", "communication", "critical_thinking"],
        "ideal_traits":       ["empathetic", "patient", "detail_oriented"],
        "description":        "Diagnoses and treats illnesses to improve patient health.",
        "related_careers":    ["Scientist", "Teacher", "Government Officer"]
    },
    "Lawyer": {
        "required_interests": ["law", "communication", "helping_people"],
        "required_skills":    ["communication", "writing", "critical_thinking"],
        "ideal_traits":       ["analytical", "expressive", "persistent"],
        "description":        "Advises clients and represents them in legal matters.",
        "related_careers":    ["Government Officer", "Writer", "Business Owner"]
    },
    "Teacher": {
        "required_interests": ["education", "helping_people", "communication"],
        "required_skills":    ["communication", "patience", "organization"],
        "ideal_traits":       ["empathetic", "patient", "expressive"],
        "description":        "Educates and mentors students in academic subjects.",
        "related_careers":    ["Government Officer", "Doctor", "Social Network Studies"]
    },
    "Scientist": {
        "required_interests": ["research", "biology", "math"],
        "required_skills":    ["science", "math", "critical_thinking"],
        "ideal_traits":       ["curious", "analytical", "detail_oriented"],
        "description":        "Conducts research and experiments to advance knowledge.",
        "related_careers":    ["Doctor", "Construction Engineer", "Stock Investor"]
    },
    "Business Owner": {
        "required_interests": ["communication", "problem_solving", "law"],
        "required_skills":    ["math", "communication", "critical_thinking"],
        "ideal_traits":       ["analytical", "expressive", "persistent"],
        "description":        "Starts and manages a business enterprise.",
        "related_careers":    ["Real Estate Developer", "Stock Investor", "Banker"]
    },
    "Accountant": {
        "required_interests": ["math", "problem_solving"],
        "required_skills":    ["math", "logic", "organization"],
        "ideal_traits":       ["detail_oriented", "analytical", "patient"],
        "description":        "Manages financial records and ensures compliance.",
        "related_careers":    ["Stock Investor", "Banker", "Business Owner"]
    },
    "Banker": {
        "required_interests": ["math", "communication", "problem_solving"],
        "required_skills":    ["math", "communication", "critical_thinking"],
        "ideal_traits":       ["analytical", "detail_oriented", "expressive"],
        "description":        "Manages financial services and banking operations.",
        "related_careers":    ["Accountant", "Lawyer", "Stock Investor"]
    },
    "Designer": {
        "required_interests": ["art", "technology", "problem_solving"],
        "required_skills":    ["creativity", "visual_thinking", "communication"],
        "ideal_traits":       ["creative", "detail_oriented", "expressive"],
        "description":        "Creates visual concepts and user experiences.",
        "related_careers":    ["Artist", "Game Developer", "Software Engineer"]
    },
    "Artist": {
        "required_interests": ["art", "education", "communication"],
        "required_skills":    ["creativity", "visual_thinking", "writing"],
        "ideal_traits":       ["creative", "expressive", "curious"],
        "description":        "Creates original artwork and creative expressions.",
        "related_careers":    ["Designer", "Writer", "Teacher"]
    },
    "Writer": {
        "required_interests": ["communication", "education", "art"],
        "required_skills":    ["writing", "communication", "research"],
        "ideal_traits":       ["expressive", "curious", "persistent"],
        "description":        "Creates written content for various media.",
        "related_careers":    ["Lawyer", "Teacher", "Journalist"]
    },
    "Game Developer": {
        "required_interests": ["computers", "technology", "art", "problem_solving"],
        "required_skills":    ["math", "logic", "programming"],
        "ideal_traits":       ["analytical", "creative", "detail_oriented"],
        "description":        "Designs and builds interactive video games.",
        "related_careers":    ["Software Engineer", "Designer", "Construction Engineer"]
    },
    "Construction Engineer": {
        "required_interests": ["problem_solving", "math", "technology"],
        "required_skills":    ["math", "science", "critical_thinking"],
        "ideal_traits":       ["analytical", "detail_oriented", "patient"],
        "description":        "Plans and oversees construction and infrastructure projects.",
        "related_careers":    ["Game Developer", "Scientist", "Real Estate Developer"]
    },
    "Stock Investor": {
        "required_interests": ["math", "problem_solving", "research"],
        "required_skills":    ["math", "critical_thinking", "communication"],
        "ideal_traits":       ["analytical", "curious", "persistent"],
        "description":        "Analyses markets and manages investment portfolios.",
        "related_careers":    ["Accountant", "Banker", "Business Owner"]
    },
    "Real Estate Developer": {
        "required_interests": ["law", "math", "communication"],
        "required_skills":    ["math", "communication", "critical_thinking"],
        "ideal_traits":       ["analytical", "expressive", "persistent"],
        "description":        "Develops and manages property and real estate.",
        "related_careers":    ["Business Owner", "Government Officer", "Construction Engineer"]
    },
    "Government Officer": {
        "required_interests": ["law", "communication", "helping_people", "education"],
        "required_skills":    ["communication", "writing", "organization"],
        "ideal_traits":       ["empathetic", "expressive", "patient"],
        "description":        "Works in public service and policy implementation.",
        "related_careers":    ["Lawyer", "Teacher", "Social Network Studies"]
    },
    "Social Network Studies": {
        "required_interests": ["communication", "technology", "education", "helping_people"],
        "required_skills":    ["communication", "writing", "research"],
        "ideal_traits":       ["expressive", "curious", "empathetic"],
        "description":        "Studies and manages social media and digital communities.",
        "related_careers":    ["Teacher", "Government Officer", "Designer"]
    },
}

RIASEC_MAP = {
    "Construction Engineer": "R", "Software Engineer": "R", "Game Developer":  "R",
    "Doctor":                "I", "Scientist":         "I", "Stock Investor":  "I",
    "Artist":                "A", "Writer":            "A", "Designer":        "A",
    "Teacher":               "S", "Government Officer":"S", "Social Network Studies": "S",
    "Lawyer":                "E", "Business Owner":    "E", "Real Estate Developer":  "E",
    "Accountant":            "C", "Banker":            "C",
}

ARTISTIC_CAREERS   = {"Artist", "Writer", "Designer"}
KG_BOOST_THRESHOLD = 0.50

CAREER_COLORS = {
    "Software Engineer": "#4f46e5", "Doctor": "#dc2626",
    "Lawyer": "#b45309",            "Teacher": "#0369a1",
    "Scientist": "#0891b2",         "Business Owner": "#7c3aed",
    "Accountant": "#065f46",        "Banker": "#1e3a5f",
    "Designer": "#be185d",          "Artist": "#9d174d",
    "Writer": "#92400e",            "Game Developer": "#6d28d9",
    "Construction Engineer": "#d97706", "Stock Investor": "#15803d",
    "Real Estate Developer": "#7e22ce", "Government Officer": "#1d4ed8",
    "Social Network Studies": "#0e7490",
}


# ============================================================
# AI ENGINE FUNCTIONS (unchanged from original)
# ============================================================
def forward_chaining_score(interests, skills, traits):
    scores = {}
    for career_name, career in CAREER_KNOWLEDGE_BASE.items():
        score = 0
        max_score = 0
        for i, interest in enumerate(career["required_interests"]):
            weight = 5 if i == 0 else 3
            max_score += weight
            if interest in interests:
                score += weight
        for i, skill in enumerate(career["required_skills"]):
            weight = 5 if i == 0 else 3
            max_score += weight
            if skill in skills:
                score += weight
        for i, trait in enumerate(career["ideal_traits"]):
            weight = 4 if i == 0 else 2
            max_score += weight
            if trait in traits:
                score += weight
        scores[career_name] = score / max_score if max_score > 0 else 0
    return scores


def decision_tree_predict(gender, part_time, absence, extracurricular,
                           study_hours, math, history, physics,
                           chemistry, biology, english, geography):
    model, encoder, feature_cols = load_decision_tree_assets()
    values = {
        "gender": gender,
        "part_time_job": part_time,
        "absence_days": absence,
        "extracurricular_activities": extracurricular,
        "weekly_self_study_hours": study_hours,
        "math_score": math,
        "history_score": history,
        "physics_score": physics,
        "chemistry_score": chemistry,
        "biology_score": biology,
        "english_score": english,
        "geography_score": geography,
    }
    row = [[values.get(col, 0) for col in feature_cols]]
    probs = model.predict_proba(row)[0]
    classes = encoder.classes_
    return dict(zip(classes, probs))


def knowledge_graph_boost(dt_probs, fc_scores):
    top_dt_career = max(dt_probs, key=dt_probs.get)
    top_dt_conf   = dt_probs[top_dt_career]
    top_fc_career = max(fc_scores, key=fc_scores.get) if fc_scores else top_dt_career
    kg_boost_applied = False
    conflict_note    = None

    if top_dt_career != top_fc_career:
        fc_conf = fc_scores.get(top_fc_career, 0)
        if fc_conf >= 0.70:
            conflict_note = f"Rules engine preferred {top_fc_career} with high confidence — used as tiebreaker."
        elif top_dt_conf < KG_BOOST_THRESHOLD:
            conflict_note = f"Low DT confidence ({top_dt_conf*100:.0f}%) — Knowledge Graph applied."
            kg_boost_applied = True
        else:
            conflict_note = f"Decision Tree preferred {top_dt_career} over rules suggestion {top_fc_career}."

    if kg_boost_applied:
        dt_weight, fc_weight = 0.40, 0.60
    elif top_dt_conf >= 0.70:
        dt_weight, fc_weight = 0.80, 0.20
    elif top_dt_conf >= 0.50:
        dt_weight, fc_weight = 0.60, 0.40
    else:
        dt_weight, fc_weight = 0.40, 0.60

    final = {}
    for career in CAREER_KNOWLEDGE_BASE.keys():
        dt_p = dt_probs.get(career, 0)
        fc_p = fc_scores.get(career, 0) if fc_scores else 0
        final[career] = dt_p * dt_weight + fc_p * fc_weight

    return final, conflict_note, kg_boost_applied, dt_weight, fc_weight


def get_recommendations(interests, skills, traits,
                         math, history, physics, chemistry,
                         biology, english, geography, study_hours,
                         gender=0, part_time=0, absence=0, extracurricular=0):
    dt_probs  = decision_tree_predict(
        gender, part_time, absence, extracurricular, study_hours,
        math, history, physics, chemistry, biology, english, geography
    )
    fc_scores = forward_chaining_score(interests, skills, traits)
    final_scores, conflict_note, kg_boost, dt_weight, fc_weight = knowledge_graph_boost(dt_probs, fc_scores)

    sorted_careers = sorted(final_scores.items(), key=lambda x: x[1], reverse=True)[:5]
    dt_top3 = sorted(dt_probs.items(),  key=lambda x: x[1], reverse=True)[:3]
    fc_top3 = sorted(fc_scores.items(), key=lambda x: x[1], reverse=True)[:3]

    dt_top3_list = [{"name": c, "pct": round(p * 100), "riasec": RIASEC_MAP.get(c, "R")} for c, p in dt_top3]
    fc_top3_list = [{"name": c, "pct": round(p * 100)} for c, p in fc_top3]

    top_dt_career   = dt_top3[0][0] if dt_top3 else None
    top_fc_career   = fc_top3[0][0] if fc_top3 else None
    top_final_career = sorted_careers[0][0] if sorted_careers else None

    if top_dt_career == top_fc_career:   conflict_winner = "agree"
    elif top_final_career == top_fc_career: conflict_winner = "rules"
    elif kg_boost:                        conflict_winner = "kg"
    else:                                 conflict_winner = "dt"

    results = []
    for career, score in sorted_careers:
        pct    = min(round(score * 80 + 15), 95)
        riasec = RIASEC_MAP.get(career, "R")
        kb     = CAREER_KNOWLEDGE_BASE.get(career, {})
        pipeline_trace = None
        if career == top_final_career:
            pipeline_trace = {
                "dt_top": top_dt_career,
                "dt_confidence": round(dt_probs.get(career, 0) * 100),
                "fc_top": top_fc_career,
                "fc_confidence": round(fc_scores.get(career, 0) * 100),
                "blend_weights": f"DT {int(dt_weight*100)}% + FC {int(fc_weight*100)}%",
                "conflict_note": conflict_note or "Both systems agree on this career.",
                "conflict_winner": conflict_winner
            }
        results.append({
            "name":           career,
            "score":          pct,
            "riasec":         riasec,
            "color":          CAREER_COLORS.get(career, "#555"),
            "related":        kb.get("related_careers", []),
            "description":    kb.get("description", ""),
            "kg_boost":       kg_boost,
            "conflict_note":  conflict_note,
            "pipeline_trace": pipeline_trace,
            "dt_top3":        dt_top3_list,
            "fc_top3":        fc_top3_list
        })
    return results


# ============================================================
# AUTH ROUTES
# ============================================================

@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    if request.method == "POST":
        data     = request.get_json() if request.is_json else request.form
        name     = (data.get("name", "") or "").strip()
        email    = (data.get("email", "") or "").strip().lower()
        password = data.get("password", "") or ""

        # Validation
        errors = []
        if not name or len(name) < 2:
            errors.append("Full name must be at least 2 characters.")
        if not email or not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            errors.append("Please enter a valid email address.")
        if len(password) < 6:
            errors.append("Password must be at least 6 characters.")
        if users_col.find_one({"email": email}):
            errors.append("An account with this email already exists.")

        if errors:
            if request.is_json:
                return jsonify({"success": False, "errors": errors}), 400
            for e in errors:
                flash(e, "error")
            return render_template("register.html")

        hashed = bcrypt.generate_password_hash(password).decode("utf-8")
        result = users_col.insert_one({
            "name":       name,
            "email":      email,
            "password":   hashed,
            "role":       "student",
            "created_at": datetime.utcnow()
        })

        user_doc = users_col.find_one({"_id": result.inserted_id})
        login_user(User(user_doc))

        if request.is_json:
            return jsonify({"success": True, "redirect": url_for("index")})
        return redirect(url_for("index"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    if request.method == "POST":
        data     = request.get_json() if request.is_json else request.form
        email    = (data.get("email", "") or "").strip().lower()
        password = data.get("password", "") or ""
        remember = bool(data.get("remember", False))

        user_doc = users_col.find_one({"email": email})

        if not user_doc or not bcrypt.check_password_hash(user_doc["password"], password):
            err = "Invalid email or password."
            if request.is_json:
                return jsonify({"success": False, "error": err}), 401
            flash(err, "error")
            return render_template("login.html")

        login_user(User(user_doc), remember=remember)

        if request.is_json:
            next_page = request.args.get("next") or url_for("index")
            return jsonify({"success": True, "redirect": next_page})
        return redirect(request.args.get("next") or url_for("index"))

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))


# ============================================================
# DASHBOARD — personal history for logged-in user
# ============================================================

@app.route("/dashboard")
@login_required
def dashboard():
    history = list(
        recommend_col.find(
            {"user_id": current_user.id},
            {"_id": 0}
        ).sort("created_at", -1).limit(20)
    )
    return render_template("dashboard.html", history=history)


# ============================================================
# MAIN APP ROUTES
# ============================================================

@app.route("/")
@login_required
def index():
    return render_template("index.html")


@app.route("/students")
@login_required
def students_page():
    return render_template("students.html")


@app.route("/recommend", methods=["POST"])
@login_required
def recommend():
    data = request.json

    name        = data.get("name", current_user.name)
    interests   = data.get("interests", [])
    skills      = data.get("skills", [])
    traits      = data.get("traits", [])
    math        = int(data.get("math", 70))
    history     = int(data.get("history", 70))
    physics     = int(data.get("physics", 70))
    chemistry   = int(data.get("chemistry", 70))
    biology     = int(data.get("biology", 70))
    english     = int(data.get("english", 70))
    geography   = int(data.get("geography", 70))
    study_hours = int(data.get("study_hours", 10))
    gender      = int(data.get("gender", 0))
    part_time   = int(data.get("part_time", 0))
    absence     = int(data.get("absence", 2))
    extracurricular = int(data.get("extracurricular", 0))

    results = get_recommendations(
        interests, skills, traits,
        math, history, physics, chemistry,
        biology, english, geography, study_hours,
        gender, part_time, absence, extracurricular
    )

    # Save profile and recommendation linked to this user
    now = datetime.utcnow()

    profiles_col.insert_one({
        "user_id": current_user.id,
        "name": name, "interests": interests, "skills": skills, "traits": traits,
        "math": math, "history": history, "physics": physics,
        "chemistry": chemistry, "biology": biology,
        "english": english, "geography": geography,
        "study_hours": study_hours, "created_at": now
    })

    recommend_col.insert_one({
        "user_id": current_user.id,
        "user_name": current_user.name,
        "name": name,
        "top_career": results[0]["name"] if results else "Unknown",
        "top_score":  results[0]["score"] if results else 0,
        "recommendations": results,
        "created_at": now
    })

    return jsonify(results)


@app.route("/import-csv", methods=["POST"])
@login_required
def import_csv():
    csv_path = request.json.get("path", "data/student-scores-6k.csv")
    if not os.path.exists(csv_path):
        return jsonify({"error": f"File not found: {csv_path}"}), 404
    students_col.delete_many({})
    records = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            records.append({
                "id": int(row["id"]),
                "first_name": row["first_name"], "last_name": row["last_name"],
                "email": row["email"], "gender": row["gender"],
                "part_time_job":   row["part_time_job"] == "True",
                "absence_days":    int(row["absence_days"]),
                "extracurricular": row["extracurricular_activities"] == "True",
                "study_hours":     int(row["weekly_self_study_hours"]),
                "career_aspiration": row["career_aspiration"],
                "scores": {
                    "math":      int(row["math_score"]),
                    "history":   int(row["history_score"]),
                    "physics":   int(row["physics_score"]),
                    "chemistry": int(row["chemistry_score"]),
                    "biology":   int(row["biology_score"]),
                    "english":   int(row["english_score"]),
                    "geography": int(row["geography_score"])
                }
            })
    if records:
        students_col.insert_many(records)
    return jsonify({"imported": len(records), "message": "CSV imported successfully!"})


@app.route("/api/profiles")
@login_required
def get_profiles():
    # Only return this user's profiles
    profiles = list(
        profiles_col.find(
            {"user_id": current_user.id},
            {"_id": 0}
        ).sort("created_at", -1).limit(50)
    )
    return jsonify(profiles)


@app.route("/api/students")
@login_required
def get_students():
    page     = int(request.args.get("page", 1))
    per_page = int(request.args.get("per_page", 20))
    search   = request.args.get("search", "")
    query    = {}
    if search:
        query = {"$or": [
            {"first_name":        {"$regex": search, "$options": "i"}},
            {"last_name":         {"$regex": search, "$options": "i"}},
            {"career_aspiration": {"$regex": search, "$options": "i"}}
        ]}
    total    = students_col.count_documents(query)
    students = list(students_col.find(query, {"_id": 0})
                    .skip((page-1)*per_page).limit(per_page))
    return jsonify({"students": students, "total": total, "page": page})


# ── API: current user info (used by frontend) ──────────────
@app.route("/api/me")
@login_required
def me():
    return jsonify({
        "id":    current_user.id,
        "name":  current_user.name,
        "email": current_user.email,
        "role":  current_user.role
    })


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True, use_reloader=False)
