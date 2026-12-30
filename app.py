
import streamlit as st # type: ignore
import json
import os
import hashlib
from html import escape
import time
from textwrap import shorten
from PIL import Image # type: ignore
import fitz  # PyMuPDF for PDFs
import google.generativeai as genai
import google.api_core.exceptions as google_exceptions
import sqlite3
from datetime import datetime
# Load environment variables from .env
from dotenv import load_dotenv
load_dotenv(override=True)


# ---------- PAGE CONFIG ----------
st.set_page_config(page_title="StudyBuddy AI", page_icon="🧠", layout="wide")

# ---------- CREATIVE DESIGN SYSTEM ----------
if "appearance" not in st.session_state:
    st.session_state.appearance = "Light"
st.sidebar.markdown('<div class="brand">✳ studybuddy<span>.</span></div><div class="eyebrow">A LITTLE BETTER EVERY DAY</div>', unsafe_allow_html=True)
theme = st.sidebar.radio("Appearance", ["Light", "Dark"], horizontal=True, key="appearance")
light = theme == "Light"
c = dict(bg="#faf7ef", panel="#fffdf8", text="#28283a", muted="#666579", border="#e5dfd5", accent="#6246b5", lilac="#e3d9ff", mint="#d7efdf", peach="#ffdfcb", yellow="#f8edb1", blue="#dce8ff") if light else dict(bg="#191922", panel="#242431", text="#f7f2ff", muted="#bdb9ce", border="#414151", accent="#c4b1ff", lilac="#3b3058", mint="#24483e", peach="#563a34", yellow="#494326", blue="#293e60")
css = """
<style>
.stApp,[data-testid="stHeader"] {background:BG;color:TEXT;}
[data-testid="stSidebar"] {background:PANEL;border-right:1px solid BORDER;}
.stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp p,.stApp label,.stApp li,.stApp summary {color:TEXT!important;}
.stApp h1 {font-size:clamp(32px,4vw,56px);letter-spacing:-2px;line-height:1.05;}
.stApp h2,.stApp h3 {letter-spacing:-.8px;}
[data-testid="stCaptionContainer"] p {color:MUTED!important;}
.block-container {max-width:1250px;padding-top:2rem;padding-bottom:4rem;}
.brand {font-size:25px;font-weight:900;letter-spacing:-1.6px;color:TEXT;}
.brand span {color:ACCENT;}
.eyebrow {font-size:11px;font-weight:800;letter-spacing:1.5px;color:MUTED;margin:8px 0;}
.hero {background:LILAC;border-radius:28px;padding:32px;position:relative;overflow:hidden;min-height:245px;display:flex;align-items:center;gap:12px;}
.hero-copy {flex:1;min-width:0;z-index:1;}
.hero h2 {font-size:clamp(28px,4vw,46px);line-height:1.08;margin:12px 0;letter-spacing:-1.8px;}
.hero p {font-size:15px;max-width:380px;}
.hero-art {width:39%;max-width:220px;flex-shrink:0;}
.tile {border-radius:24px;padding:24px;min-height:160px;position:relative;overflow:hidden;color:TEXT;}
.tile h3 {font-size:25px;margin:12px 0 5px;line-height:1.1;}
.tile p {font-size:14px;margin:0;max-width:85%;}
.tile .symbol {font-size:36px;line-height:1;display:block;}
.tile:after {content:"✳";position:absolute;right:-12px;bottom:-42px;font-size:145px;opacity:.10;pointer-events:none;}
.tile:hover {transform:translateY(-2px);transition:transform .2s;}
.mint {background:MINT;} .peach {background:PEACH;} .yellow {background:YELLOW;} .blue {background:BLUE;} .lilac {background:LILAC;}
.stApp input,.stApp textarea,[data-baseweb="input"],[data-baseweb="textarea"],[data-baseweb="select"]>div,[data-testid="stFileUploaderDropzone"],details {background:PANEL!important;color:TEXT!important;border-color:BORDER!important;}
.stApp input::placeholder,.stApp textarea::placeholder {color:MUTED;}
.stButton button,.stDownloadButton button {background:PANEL;border:1px solid BORDER;color:TEXT;border-radius:14px;min-height:44px;font-weight:700;}
.stButton button:hover,.stDownloadButton button:hover {border-color:ACCENT;color:ACCENT;transform:translateY(-1px);}
[data-testid="stVerticalBlockBorderWrapper"] {border-color:BORDER!important;border-radius:22px!important;background:PANEL;}
[data-testid="stSidebar"] [role="radiogroup"] label {padding:9px 6px;}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {background:LILAC;border-radius:12px;}
[data-testid="stMetric"] {background:PANEL;border:1px solid BORDER;border-radius:22px;padding:18px;}
[data-testid="stMetricValue"],[data-testid="stMetricLabel"] {color:TEXT;}
@media(max-width:700px){.hero {padding:22px;min-height:190px;}.hero-art{width:30%;}.tile{min-height:135px;}}
</style>
"""
for token,key in [("BG","bg"),("PANEL","panel"),("TEXT","text"),("MUTED","muted"),("BORDER","border"),("ACCENT","accent"),("LILAC","lilac"),("MINT","mint"),("PEACH","peach"),("YELLOW","yellow"),("BLUE","blue")]:
    css=css.replace(token,c[key])
st.markdown(css,unsafe_allow_html=True)
ART = """<svg class="hero-art" viewBox="0 0 220 200" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><circle cx="110" cy="100" r="87" fill="#f9edbd"/><path d="M35 58 Q75 38 110 66 Q145 38 185 58 L185 151 Q145 132 110 158 Q75 132 35 151Z" fill="#fffaf0" stroke="#302b48" stroke-width="4" stroke-linejoin="round"/><path d="M110 66V158 M49 80Q76 69 96 82 M49 98Q76 87 96 100 M124 82Q145 69 171 80 M124 100Q145 87 171 98" fill="none" stroke="#302b48" stroke-width="3" stroke-linecap="round"/><path d="M158 15l6 17 17 6-17 6-6 17-6-17-17-6 17-6z" fill="#f39b80" stroke="#302b48" stroke-width="2"/><circle cx="35" cy="37" r="8" fill="#a6d9b9" stroke="#302b48" stroke-width="2"/><path d="M30 172l7 12 12 5-12 5-7 12-5-12-12-5 12-5z" fill="#ad95ee"/></svg>"""
def tile(label,desc,symbol,colour):
    st.markdown(f'<div class="tile {colour}"><span class="symbol">{symbol}</span><h3>{escape(label)}</h3><p>{escape(desc)}</p></div>',unsafe_allow_html=True)

# ---------- GOOGLE API CONFIG ----------
api_key = os.getenv("GEMINI_API_KEY")
if api_key:
    genai.configure(api_key=api_key)  # Loaded from .env

# ---------- UTILITIES ----------

# ---------- DATABASE SETUP ----------
def init_db():
    os.makedirs("data", exist_ok=True)
    conn = sqlite3.connect("data/activity_log.db")
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS user_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT,
            action TEXT,
            timestamp TEXT
        )
    """)
    conn.commit()
    conn.close()
def log_user_action(email, action):
    conn = sqlite3.connect("data/activity_log.db")
    c = conn.cursor()
    c.execute("INSERT INTO user_logs (email, action, timestamp) VALUES (?, ?, ?)",
              (email, action, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit()
    conn.close()


# Initialize DB on app start
init_db()

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

def save_user_data(user_info):
    if user_info.get("email") == "guest":
        return
    os.makedirs("data", exist_ok=True)
    with open("data/user_data.json", "w") as f:
        json.dump(user_info, f)

def load_user_data():
    if os.path.exists("data/user_data.json"):
        with open("data/user_data.json", "r") as f:
            return json.load(f)
    return None

def save_user_credentials(email, password, fav_place):
    os.makedirs("data", exist_ok=True)
    users_file = "data/users.json"
    users = {}
    if os.path.exists(users_file):
        with open(users_file, "r") as f:
            users = json.load(f)
    users[email] = {"password": hash_password(password), "fav_place": fav_place}
    with open(users_file, "w") as f:
        json.dump(users, f, indent=4)

def verify_credentials(email, password):
    users_file = "data/users.json"
    if not os.path.exists(users_file):
        return False
    with open(users_file, "r") as f:
        users = json.load(f)
    return email in users and users[email]["password"] == hash_password(password)

# ---------- AUTH ----------
user = st.session_state.get("user")

if not user:
    st.markdown(f'<div class="hero"><div class="hero-copy"><div class="eyebrow">WELCOME TO THE LEARNING CLUB</div><h2>Stay curious.<br>Keep growing.</h2><p>Your little corner of the world for big ideas.</p></div>{ART}</div>', unsafe_allow_html=True)

    tab_login, tab_signup = st.tabs(["🔑 Login", "🆕 Sign Up"])

    # ---- SIGN UP ----
    with tab_signup:
        st.markdown("### ✨ Create your account")
        email = st.text_input("📧 Email", key="signup_email")
        password = st.text_input("🔒 Password", type="password", key="signup_pass")
        fav_place = st.text_input("🏝 Favorite Place (for password recovery)", key="signup_fav")
        name = st.text_input("👤 Your Name", key="signup_name")
        college = st.text_input("🏫 College Name", key="signup_college")
        dept = st.text_input("📘 Department", key="signup_dept")
        subject = st.text_input("📖 Main Subject", key="signup_subject")

        if st.button("Sign Up 🚀"):
            if email and password and fav_place and name and college and dept and subject:
                save_user_credentials(email, password, fav_place)
                user = {
                    "email": email,
                    "name": name,
                    "college": college,
                    "dept": dept,
                    "subject": subject,
                    "score": 0
                }
                save_user_data(user)
                st.success("✅ Account created! Please switch to Login tab to continue.")
            else:
                st.warning("⚠ Please fill all fields before signing up.")

    # ---- LOGIN ----
    with tab_login:
        st.markdown("### 🔑 Login to your account")
        email = st.text_input("📧 Email", key="login_email")
        password = st.text_input("🔒 Password", type="password", key="login_pass")

        if st.button("Login ✅"):
            if verify_credentials(email, password):
                st.success("🎉 Login successful! Loading your dashboard...")
                log_user_action(email, "Login")

                if os.path.exists("data/user_data.json"):
                    with open("data/user_data.json", "r") as f:
                        user = json.load(f)
                    if user.get("email") != email:
                        user = {"email": email, "name": "", "college": "", "dept": "", "subject": "", "score": 0}
                else:
                    user = {
                        "email": email,
                        "name": "",
                        "college": "",
                        "dept": "",
                        "subject": "",
                        "score": 0
                    }
                    save_user_data(user)
                st.session_state.user = user
                st.rerun()
            else:
                st.error("❌ Invalid email or password!")

        st.markdown("---")
        st.markdown("### ❓ Forgot Password")
        with st.expander("🔑 Reset Password"):
            reset_email = st.text_input("📧 Registered Email")
            reset_place = st.text_input("🏝 Favorite Place")
            new_pass = st.text_input("🔒 New Password", type="password")
            if st.button("Reset Password 🔁"):
                users_file = "data/users.json"
                if os.path.exists(users_file):
                    with open(users_file, "r") as f:
                        users = json.load(f)
                    if (
                        reset_email in users
                        and users[reset_email]["fav_place"].lower().strip() == reset_place.lower().strip()
                    ):
                        users[reset_email]["password"] = hash_password(new_pass)
                        with open(users_file, "w") as f:
                            json.dump(users, f, indent=4)
                        st.success("✅ Password reset successful! Please login again.")
                    else:
                        st.error("❌ Incorrect email or favorite place.")
                else:
                    st.warning("⚠ No registered users found.")
    if st.button("Explore as a guest",use_container_width=True):
        st.session_state.user={"email":"guest","name":"Learner","score":0}
        st.rerun()
    st.stop()

# ---------- WORKSPACE ----------
PAGES = {"Overview": "Overview", "AI Tutor": "📚 Explain Topic", "Quiz Studio": "🧩 Quiz Me", "Documents": "🧠 Summarize Notes", "AI Chat": "💬 Ask Anything", "Study Planner": "🗓 Study Planner"}
if "workspace_page" not in st.session_state:
    st.session_state.workspace_page = "Overview"
def navigate(page):
    st.session_state.workspace_page = page
st.sidebar.divider()
page = st.sidebar.radio("Workspace", list(PAGES), key="workspace_page")
mode = PAGES[page]
st.sidebar.divider()
st.sidebar.caption("YOUR PROFILE")
st.sidebar.write(user.get("name") or "Student")
st.sidebar.caption(user.get("college") or "Personal workspace")
if page == "Overview":
    name = escape(str(user.get("name") or "student"))
    st.markdown(f'<div class="eyebrow">{datetime.now().strftime("%A, %d %B").upper()} · YOUR STUDY SPACE</div><h1>Hey, {name}! ✳</h1>',unsafe_allow_html=True)
    main, side = st.columns([2.1,1],gap="medium")
    with main:
        st.markdown(f'<div class="hero"><div class="hero-copy"><div class="eyebrow">THE DAILY LEARNING CLUB</div><h2>Big ideas.<br>Small steps.</h2><p>Make space for curiosity. Learn something new, one little win at a time.</p></div>{ART}</div>',unsafe_allow_html=True)
        st.button("Explore with AI →",on_click=navigate,args=("AI Tutor",),use_container_width=True)
    with side:
        tile("Your progress", "Latest quiz score", "✺", "yellow")
        st.metric("Points earned in latest quiz",user.get("score",0))
    st.markdown("### What are we learning today?")
    left,right=st.columns([1.25,1],gap="medium")
    with left:
        tile("AI Tutor","Make the complicated feel simple.","✦","mint")
        st.button("Explore a topic →",on_click=navigate,args=("AI Tutor",),use_container_width=True)
        tile("Documents","Less reading, more understanding.","▤","blue")
        st.button("Summarize notes →",on_click=navigate,args=("Documents",),use_container_width=True)
    with right:
        tile("Quiz Studio","Give your brain a little workout.","◉","peach")
        st.button("Take a quiz →",on_click=navigate,args=("Quiz Studio",),use_container_width=True)
        tile("Study Planner","Make a plan that works for you.","▦","yellow")
        st.button("Plan your day →",on_click=navigate,args=("Study Planner",),use_container_width=True)
    tile("AI Chat","A curious mind is always welcome here.","✳","lilac")
    st.button("Start a conversation →",on_click=navigate,args=("AI Chat",),use_container_width=True)

else:
    st.markdown('<div class="eyebrow">WORKSPACE / '+escape(page.upper())+'</div>', unsafe_allow_html=True)
    st.title(page)
    st.caption({"AI Tutor":"Master any concept at your own pace.", "Quiz Studio":"Build confidence through active recall.", "Documents":"Extract knowledge from your study materials.", "AI Chat":"Ask questions and explore new ideas.", "Study Planner":"Organize your learning journey."}[page])

# ---------- MODEL ----------
model_name = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
model = genai.GenerativeModel(model_name)
st.sidebar.caption(f"AI model: {model_name}")

# ---------- SAFE CALL ----------
def safe_generate_content(model, prompt):
    if not api_key:
        st.warning("Configure GEMINI_API_KEY before using AI tools.")
        return None
    try:
        response = model.generate_content(prompt, request_options={"retry": None, "timeout": 25})
        if not response.text.strip():
            st.warning("No usable answer was returned. Try a different question.")
            return None
        return response
    except google_exceptions.ResourceExhausted:
        st.error("AI quota unavailable. Check your model's available quota in Google AI Studio or select another permitted model.")
    except (google_exceptions.NotFound, google_exceptions.InvalidArgument):
        st.error("Model or request unavailable. Check GEMINI_MODEL and your input.")
    except (google_exceptions.PermissionDenied, google_exceptions.Unauthenticated):
        st.error("AI access denied. Check your API key and project permissions.")
    except google_exceptions.ServiceUnavailable:
        st.error("Gemini is temporarily overloaded. Please try again shortly.")
    except google_exceptions.DeadlineExceeded:
        st.error("The AI request timed out. Try a shorter question or document.")
    except Exception as exc:
        st.error(f"AI request failed ({type(exc).__name__}). Please try again.")
    return None

# ---------- EXPLAIN TOPIC ----------
if mode == "📚 Explain Topic":
    topic = st.text_input("Enter a topic:")
    if st.button("Generate explanation"):
        if topic:
            with st.spinner("AI is thinking..."):
                response = safe_generate_content(model, f"Explain {topic} for a student. Include an intuitive explanation, example, and key takeaways.")
                if response:
                    st.session_state["tutor_result"] = response.text
    if st.session_state.get("tutor_result"):
        with st.container(border=True):
            st.markdown(st.session_state["tutor_result"])

# ---------- SUMMARIZE NOTES ----------
def extract_text_from_pdf(file):
    text = ""
    with fitz.open(stream=file.read(), filetype="pdf") as pdf_doc:
        for page in pdf_doc:
            text += page.get_text()
    return text

def extract_text_from_image(file):
    image = Image.open(file)
    response = safe_generate_content(model, ["Summarize this study-related image:", image])
    return response.text if response else ""

if mode == "🧠 Summarize Notes":
    st.subheader("Summarize a document")
    uploaded = st.file_uploader("📁 Upload .txt, .pdf, .jpg, or .png (max 200 MB):", type=["txt", "pdf", "jpg", "jpeg", "png"])
    if uploaded and st.button("Generate summary"):
        if uploaded.size / (1024 * 1024) > 200:
            st.error("⚠ File exceeds 200MB limit.")
            st.stop()
        extracted_text = ""
        if "text" in uploaded.type:
            extracted_text = uploaded.read().decode("utf-8", errors="ignore")
        elif "pdf" in uploaded.type:
            extracted_text = extract_text_from_pdf(uploaded)
        elif any(ext in uploaded.type for ext in ["jpeg", "jpg", "png"]):
            extracted_text = extract_text_from_image(uploaded)
        if extracted_text.strip():
            with st.spinner("🤖 Summarizing..."):
                response = safe_generate_content(model, f"Summarize this document in student-friendly terms:\n{extracted_text[:60000]}")
                if response:
                    st.session_state["summary_result"] = response.text
        else:
            st.warning("⚠ No readable content found.")

    if st.session_state.get("summary_result"):
        st.markdown(st.session_state["summary_result"])
        st.download_button("Download summary", st.session_state["summary_result"], file_name="summary.txt")

# ---------- QUIZ ME ----------
elif mode == "🧩 Quiz Me":
    st.subheader("Create a quiz")

    topic = st.text_input("🎯 Enter a quiz topic:")
    num_questions = st.radio("Select number of questions:", [5, 10, 20], index=1)

    if st.button("Generate quiz"):
        if topic:
            with st.spinner("🤖 Generating quiz..."):
                prompt = f"""
                Create {num_questions} multiple-choice questions about "{topic}".
                Return valid JSON like:
                [
                  {{"question": "...", "options": ["A. ...","B. ...","C. ...","D. ..."], "answer": "A. ..."}}
                ]
                """
                response = safe_generate_content(model, prompt)
                if response:
                    try:
                        # Parse JSON safely
                        data = json.loads(response.text[response.text.find("["):response.text.rfind("]")+1])
                        assert isinstance(data, list) and len(data) == num_questions
                        assert all(isinstance(q["question"], str) and len(q["options"]) == 4 and q["answer"] in q["options"] for q in data)
                        for key in list(st.session_state):
                            if key.startswith("q_"):
                                del st.session_state[key]
                        st.session_state.quiz_data = data[:num_questions]
                        st.session_state.current_question = 0
                        st.session_state.user_answers = {}
                        st.session_state.show_results = False
                        st.session_state.num_questions = num_questions
                        st.success(f"✅ {num_questions} questions generated! Scroll down ⬇")
                    except:
                        st.error("❌ Invalid JSON from AI. Try again.")
        else:
            st.warning("⚠ Please enter a topic first!")

    # ---------- QUIZ RUNNING ----------
    if st.session_state.get("quiz_data") and not st.session_state.get("show_results"):
        quiz = st.session_state.quiz_data
        q_i = st.session_state.current_question
        q = quiz[q_i]

        st.progress((q_i+1)/len(quiz), text=f"Question {q_i+1} of {len(quiz)}")
        st.markdown(f"#### Q{q_i+1}. {q['question']}")
        selected = st.radio("Select your answer:", q["options"], index=q["options"].index(st.session_state.user_answers[q_i]) if st.session_state.user_answers.get(q_i) in q["options"] else None, key=f"q_{q_i}")

        col1, col2 = st.columns(2)
        with col1:
            if st.button("⬅ Prev", disabled=q_i == 0):
                st.session_state.user_answers[q_i] = selected
                st.session_state.current_question -= 1
                st.rerun()
        with col2:
            if st.button("➡ Next", disabled=q_i == len(quiz)-1):
                st.session_state.user_answers[q_i] = selected
                st.session_state.current_question += 1
                st.rerun()

        # Finish Button
        if q_i == len(quiz)-1 and st.button("🏁 Finish Quiz"):
            st.session_state.user_answers[q_i] = selected
            st.session_state.show_results = True
            st.rerun()

    # ---------- SHOW RESULTS ----------
    elif st.session_state.get("show_results"):
        quiz = st.session_state.quiz_data
        user_ans = st.session_state.user_answers
        score = 0
        num_questions = st.session_state.get("num_questions", len(quiz))

        st.markdown("## 🏁 Quiz Results")
        for i, q in enumerate(quiz):
            correct = q["answer"].strip().lower()
            chosen = (user_ans.get(i) or "").strip().lower()
            if chosen == correct:
                st.markdown(f"✅ Q{i+1}: {q['question']}")
                score += 10
            else:
                st.markdown(f"❌ Q{i+1}: {q['question']}")
                st.caption(f"Your answer: {user_ans.get(i) or 'Not answered'}")
                st.caption(f"Correct answer: {q['answer']}")

        # --- Update user's profile score ---
        st.success(f"🎯 Final Score: {score} / {num_questions * 10}")
        user["score"] = score
        save_user_data(user)

        st.balloons()
        if st.button("🔁 Try Again"):
            for key in ["quiz_data", "show_results", "user_answers", "current_question", "num_questions"]:
                if key in st.session_state:
                    del st.session_state[key]
            st.rerun()


# ---------- STUDY PLANNER ----------
if mode == "🗓 Study Planner":
    st.subheader("Your tasks")

    planner_file = "data/study_plan_" + hashlib.sha256(user["email"].encode()).hexdigest() + ".json"
    if user["email"] == "guest":
        plans = st.session_state.setdefault("guest_plans", [])
    elif os.path.exists(planner_file):
        with open(planner_file, "r") as f:
            plans = json.load(f)
    else:
        plans = []

    with st.expander("➕ Add Task"):
        task = st.text_input("📖 Study Task")
        subject = st.text_input("📘 Subject")
        deadline = st.date_input("📅 Deadline")
        if st.button("✅ Add Task"):
            if task and subject:
                plans.append({
                    "task": task,
                    "subject": subject,
                    "deadline": str(deadline),
                    "status": "Pending"
                })
                if user["email"] != "guest":
                    with open(planner_file, "w") as f:
                        json.dump(plans, f, indent=4)
                st.success("🎯 Task added!")
                st.rerun()
            else:
                st.warning("⚠ Please fill all fields!")
    st.markdown("---")
    if not plans:
        st.info("🕒 No tasks yet! Add one above.")
    else:
        for i, t in enumerate(plans):
            col1, col2, col3, col4 = st.columns([3, 2, 2, 1])
            col1.markdown(f"{t['task']}")
            col2.markdown(f"📘 {t['subject']}")
            col3.markdown(f"📅 {t['deadline']}")
            t["status"] = "Completed" if col4.checkbox("Done", value=t.get("status")=="Completed", key=f"task_{i}") else "Pending"
            if st.button("🗑 Delete", key=f"del_{i}"):
                plans.pop(i)
                if user["email"] != "guest":
                    with open(planner_file, "w") as f:
                        json.dump(plans, f, indent=4)
                st.success("🗑 Task deleted!")
                st.rerun()

        if user["email"] != "guest":
            with open(planner_file, "w") as f:
                json.dump(plans, f, indent=4)

# ---------- ASK ANYTHING ----------
elif mode == "💬 Ask Anything":
    query = st.text_input("💭 Ask me anything:")
    if st.button("Send question"):
        if query:
            with st.spinner("Thinking..."):
                response = safe_generate_content(model, query)
                if response:
                    st.session_state["chat_result"] = response.text
    if st.session_state.get("chat_result"):
        with st.container(border=True):
            st.markdown(st.session_state["chat_result"])





# ---------- LOGOUT ----------
if st.sidebar.button("Sign out"):
    if user.get("email") != "guest":
        log_user_action(user["email"], "Logout")
    selected_theme = st.session_state.get("appearance", "Dark")
    st.session_state.clear()
    st.session_state["appearance"] = selected_theme
    st.success("👋 Logged out successfully!")
    st.rerun()
