

from flask import Flask, render_template, request, redirect, session
import pymysql
import boto3
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "jobportal123"

# ---------------- RDS ----------------
def get_db():

    return pymysql.connect(
        host="database-rds.cx0akmoawv7u.ap-south-1.rds.amazonaws.com",
        user="manjunadh",
        password="12345678",
        database="jobportal",
        autocommit=True
    )



# ---------------- S3 ----------------
s3 = boto3.client(
    "s3",
    aws_access_key_id='MY_ACCESS_KEY',
    aws_secret_access_key='MY_SECRET_ACCESS_KEY',
    region_name="ap-south-1"
)

BUCKET_NAME = "database-portal"


# ---------------- Home Redirect ----------------
@app.route("/")
def index():
    return redirect("/register")


# ---------------- Registration ----------------
@app.route("/register", methods=["GET", "POST"])
def register():

    db = get_db()
    cursor = db.cursor()

    if request.method == "POST":

        fullname = request.form["fullname"]
        email = request.form["email"]
        mobile = request.form["mobile"]
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        if password != confirm_password:
            return "Passwords do not match"

        cursor.execute(
            "SELECT * FROM users WHERE email=%s",
            (email,)
        )

        existing_user = cursor.fetchone()

        if existing_user:
            return "Email already registered"

        cursor.execute(
            """
            INSERT INTO users
            (fullname,email,mobile,password)
            VALUES(%s,%s,%s,%s)
            """,
            (fullname,email,mobile,password)
        )

        return redirect("/login")

    return render_template("register.html")

# ---------------- Login ----------------
@app.route("/login", methods=["GET", "POST"])
def login():

    db = get_db()
    cursor = db.cursor()

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        cursor.execute(
            """
            SELECT *
            FROM users
            WHERE email=%s AND password=%s
            """,
            (email,password)
        )

        user = cursor.fetchone()

        if user:
            session["user"] = email
            return redirect("/home")

        return "Invalid Email or Password"

    return render_template("login.html")

# ---------------- Home ----------------
@app.route("/home")
def home():

    if "user" not in session:
        return redirect("/login")

    return render_template("home.html")


# ---------------- Apply ----------------
@app.route("/apply", methods=["GET", "POST"])
def apply():
    db = get_db()
    cursor = db.cursor()
    if "user" not in session:
        return redirect("/login")

    if request.method == "POST":

        try:

            fullname = request.form.get("fullname")
            email = request.form.get("email")
            mobile = request.form.get("mobile")
            qualification = request.form.get("qualification")
            skills = request.form.get("skills")
            experience = request.form.get("experience")

            resume = request.files.get("resume")

            if not resume:
                return "Please upload a resume"

            filename = secure_filename(resume.filename)

            if filename == "":
                return "Invalid file"

            s3.upload_fileobj(
                resume,
                BUCKET_NAME,
                filename
            )

            resume_url = (
                f"https://{BUCKET_NAME}.s3.ap-south-1.amazonaws.com/{filename}"
            )

            cursor.execute(
                """
                INSERT INTO job_applications
                (
                    fullname,
                    email,
                    mobile,
                    qualification,
                    skills,
                    experience,
                    resume_url
                )
                VALUES (%s,%s,%s,%s,%s,%s,%s)
                """,
                (
                    fullname,
                    email,
                    mobile,
                    qualification,
                    skills,
                    experience,
                    resume_url
                )
            )

            return render_template("success.html")

        except Exception as e:
            return f"Application Error: {str(e)}"

    return render_template("apply.html")


# ---------------- Logout ----------------
@app.route("/logout")
def logout():

    session.clear()
    return redirect("/login")


if __name__ == "__main__":
    app.run(debug=True)