from flask import Flask, render_template, request
from flask import send_from_directory
import google.generativeai as genai
from dotenv import load_dotenv
import os
import sqlite3
import PyPDF2
from docx import Document
import smtplib
from email.mime.text import MIMEText
from sheaware_service import get_sheaware_response

#---------------------------------Email escalation inside the Admin page-----------------------------

def send_email(to_email, subject, body):
    try:
        msg = MIMEText(body)
        msg["Subject"] = subject
        msg["From"] = os.getenv("EMAIL_USER")
        msg["To"] = to_email

        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(os.getenv("EMAIL_USER"), os.getenv("EMAIL_PASS"))
            server.sendmail(msg["From"], [to_email], msg.as_string())

        return True
    except Exception as e:
        print("Email error:", e)
        return False



# ------------------------------ CONFIG, data from .env file------------------------------

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# ------------------------------Database connection, now simply SQLITE3------------------------------

def db_connection():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn

# ------------------------------ File extraction, now pdf,word and txt file ------------------------------

def extract_text_from_pdf(path):
    text = ""
    try:
        with open(path, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                text += page.extract_text() or ""
    except Exception as e:
        text = f"[PDF Error: {str(e)}]"
    return text[:2000]

def extract_text_from_docx(path):
    try:
        doc = Document(path)
        return '\n'.join([p.text for p in doc.paragraphs])[:2000]
    except Exception as e:
        return f"[DOCX Error: {str(e)}]"

def extract_text_from_txt(path):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return f.read()[:2000]
    except Exception as e:
        return f"[TXT Error: {str(e)}]"

# ------------------------------ GEMINI FUNCTIONS, API from .env file ------------------------------

def generate_gemini_summary(text):
    try:
        model = genai.GenerativeModel("gemini-2.5-flash")

        prompt = f"""
        Summarize this legal document in very simple English.
        Include:
        - What the case is about
        - Important dates (if any)
        - Key points
        - What the citizen should know

        Keep it short.

        TEXT:
        {text}
        """

        response = model.generate_content(prompt)
        return response.text

    except Exception as e:
        return f"[Gemini Error: {str(e)}]"

def translate_text(text, language):
    try:
        model = genai.GenerativeModel("gemini-2.5-flash")
        prompt = f"Translate this into {language} in simple common words:\n{text}"
        return model.generate_content(prompt).text
    except Exception as e:
        return f"[Translation Error: {str(e)}]"

#---------------------------Home page, wrapped with base.html-------------------------------

@app.route('/')
def home():
    return render_template("home.html")

@app.route('/mission')
def mission():
    return render_template("mission.html")

@app.route('/vision')
def vision():
    return render_template("vision.html")


# ------------------------------ CITIZEn, wrapped with base.html------------------------------

@app.route('/citizen', methods=['GET', 'POST'])
def index():
    summary = None
    translated = None

    if request.method == 'POST':
        file = request.files.get('document')
        language = request.form.get("language", "English")

        if file and file.filename:

            filename = file.filename
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)

            # Extract the text from file uploaded by user
            if filename.lower().endswith('.pdf'):
                text = extract_text_from_pdf(filepath)
            elif filename.lower().endswith('.docx'):
                text = extract_text_from_docx(filepath)
            elif filename.lower().endswith('.txt'):
                text = extract_text_from_txt(filepath)
            else:
                text = "[Unsupported file type]"

            # Summary will be generated after user clicks the get_summary button using gemini API
            summary = generate_gemini_summary(text)

            # Translation now support 4 languages
            translated = translate_text(summary, language) if language != "English" else summary

            # Save the data to the database
            conn = db_connection()
            cur = conn.cursor()
            # Save to database with status,date
            cur.execute("""
                INSERT INTO cases (filename, filepath, extracted_text, summary, translated_summary, status)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (filename, filepath, text, summary, translated, "Pending"))
            conn.commit()
            conn.close()

    return render_template('index.html', translated=translated)

# ------------------------------ CHATBOT for Q/A on file uploaded ------------------------------

@app.route('/chat', methods=['POST'])
def chat():
    user_question = request.form.get('question')
    case_summary = request.form.get('case_summary')

    try:
        model = genai.GenerativeModel("gemini-2.5-flash")

        language = request.form.get("language", "English")

        prompt = f"""
        You are a helpful legal assistant.

        The user selected language: {language}.
        Always reply ONLY in {language}. Do not use English unless English is selected.

        Case Summary:
        {case_summary}

        Question:
        {user_question}

        Give a simple, beginner-friendly answer in {language}.
        """


        response = model.generate_content(prompt)
        answer = response.text

        # Save chat, refer database.db for Chats
        conn = db_connection()
        cur = conn.cursor()

        cur.execute("""
            INSERT INTO chat (case_id, question, answer)
            VALUES (?, ?, ?)
        """, (1, user_question, answer))  # Using case_id = 1 for now

        conn.commit()
        conn.close()

        return answer

    except Exception as e:
        return f"[Chat Error: {str(e)}]"

# ------------------------------ ADMIN page also under base.html and temp password ------------------------------

@app.route('/admin')
def admin():
    conn = db_connection()
    cur = conn.cursor()

    cur.execute("SELECT * FROM cases ORDER BY created_at DESC")
    cases = cur.fetchall()

    cur.execute("SELECT * FROM escalation ORDER BY created_at DESC")
    escalations = cur.fetchall()

    conn.close()
    return render_template('admin.html', cases=cases, escalations=escalations)


# ------------------------------ Admin case view, Inside the admin dashboard------------------------------

@app.route('/admin/case/<int:case_id>', methods=['GET', 'POST'])
def admin_case_view(case_id):

    conn = db_connection()
    cur = conn.cursor()

    # Fetch case initially
    cur.execute("SELECT * FROM cases WHERE id = ?", (case_id,))
    case = cur.fetchone()

    if not case:
        conn.close()
        return "Case not found"

    message = None

    #Status update handling, admin update it
    if request.method == "POST" and request.form.get("status"):
        new_status = request.form.get("status")

        cur.execute("UPDATE cases SET status = ? WHERE id = ?", (new_status, case_id))
        conn.commit()

        message = "Status updated successfully!"

        #REFRESH CASE DATA AFTER UPDATE
        cur.execute("SELECT * FROM cases WHERE id = ?", (case_id,))
        case = cur.fetchone()

    #ESCALATION CREATION inside admin case view page
    if request.method == "POST" and request.form.get("citizen_email"):
        citizen_email = request.form.get("citizen_email")
        reason = request.form.get("reason")

        cur.execute("""
            INSERT INTO escalation (case_id, citizen_email, reason)
            VALUES (?, ?, ?)
        """, (case_id, citizen_email, reason))

        conn.commit()

        email_sent = send_email(
            citizen_email,
            "Case Escalation Update",
            f"Dear Citizen,\n\nYour case has been escalated.\n\nReason:\n{reason}\n\nRegards,\nAdmin Team"
        )

        if email_sent:
            message = "Escalation submitted & Email sent!"
        else:
            message = "Escalation saved, but email failed."


    conn.close()

    return render_template("admin_case_view.html", case=case, message=message)

# ------------------------------ Delete case inside admin page ------------------------------

@app.route('/admin/delete/<int:case_id>', methods=['POST'])
def delete_case(case_id):
    conn = db_connection()
    cur = conn.cursor()

    #fetch file path first
    cur.execute("SELECT filepath FROM cases WHERE id = ?", (case_id,))
    row = cur.fetchone()

    if row:
        file_path = row["filepath"]

        # delete file physically
        if os.path.exists(file_path):
            os.remove(file_path)

        # delete from database
        cur.execute("DELETE FROM cases WHERE id = ?", (case_id,))
        conn.commit()

    conn.close()
    return "<script>alert('Case deleted successfully'); window.location='/admin';</script>"

# ------------------------------ Delete escalation records on admin dashboard ------------------------------

@app.route('/admin/escalation/delete/<int:escalation_id>', methods=['POST'])
def delete_escalation(escalation_id):
    conn = db_connection()
    cur = conn.cursor()

    try:
        #delete the escalation record
        cur.execute("DELETE FROM escalation WHERE id = ?", (escalation_id,))
        conn.commit()

    except Exception as e:
        print("Escalation delete error:", e)

    finally:
        conn.close()

    #redirect back to admin page
    return "<script>alert('Escalation deleted successfully'); window.location='/admin';</script>"

#-----------------------------Download file inside, admin_cas_view.html, this will use uploads folder-------------------------------
@app.route('/download/<filename>')
def download(filename):
    uploads_dir = os.path.join(os.getcwd(), 'uploads')
    return send_from_directory(uploads_dir, filename, as_attachment=True)

#-----------------------map for police station, court used openstreetmap and leaflet.js-------------------------------------------
@app.route("/map")
def map_page():
    return render_template("map.html")

#----------------SheAware Page,for woman-----------------------
@app.route("/sheaware", methods=["GET", "POST"])
def sheaware():
    result = None

    if request.method == "POST":
        user_input = request.form.get("user_input")
        if user_input:
            result = get_sheaware_response(user_input)

    return render_template("sheaware.html", result=result)
#------------------------Home page redirect added to base.html on the navbar--------------
@app.route("/home")
def home_page():
    return render_template("home.html")



# ------------------------------ main function and 5001 chosen has localHost ------------------------------

if __name__ == '__main__':
    app.run(debug=True, port=5001)
