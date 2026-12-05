
import os
import hmac
import psycopg

from flask import (
    Flask,
    request,
    session,
    redirect,
    render_template_string
)

app = Flask(__name__)

app.secret_key = os.environ["SECRET_KEY"]
ADMIN_PASSWORD = os.environ["ADMIN_PASSWORD"]
DATABASE_URL = os.environ["DATABASE_URL"]

if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace(
        "postgres://", "postgresql://", 1
    )


def get_db():
    return psycopg.connect(DATABASE_URL)


def init_db():
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS records (
                    id SERIAL PRIMARY KEY,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    name TEXT NOT NULL,
                    class_name TEXT NOT NULL,
                    message TEXT NOT NULL,
                    demo_code TEXT NOT NULL
                )
            """)


init_db()


STYLE = """
<style>
* { box-sizing: border-box; }

body {
    margin: 0;
    background: #101116;
    color: white;
    font-family: Tahoma, Arial;
    min-height: 100vh;
    display: flex;
    justify-content: center;
    align-items: center;
    padding: 20px;
}

.container {
    width: 100%;
    max-width: 850px;
    background: #1b1d25;
    border: 1px solid #343744;
    border-radius: 18px;
    padding: 25px;
    box-shadow: 0 10px 35px #0009;
}

.form-container {
    max-width: 390px;
}

.demo {
    text-align: center;
    color: #42a5ff;
    font-size: 13px;
    margin-bottom: 22px;
}

.logo {
    text-align: center;
    font-size: 29px;
    font-weight: bold;
    letter-spacing: 2px;
    margin-bottom: 12px;
}

.subtitle {
    text-align: center;
    color: #b9bbc5;
    margin-bottom: 28px;
    font-size: 14px;
}

input {
    width: 100%;
    background: #292c36;
    color: white;
    border: 1px solid #505462;
    border-radius: 9px;
    padding: 15px;
    margin-bottom: 15px;
    font-size: 15px;
    outline: none;
    font-family: Tahoma;
}

input:focus {
    border-color: #168cff;
}

button {
    width: 100%;
    padding: 15px;
    background: linear-gradient(90deg, #0877e9, #269fff);
    border: none;
    border-radius: 9px;
    color: white;
    font-size: 16px;
    font-weight: bold;
    cursor: pointer;
}

.notice {
    text-align: center;
    color: #aaa;
    font-size: 11px;
    margin-top: 22px;
    line-height: 2;
}

.success {
    background: #173c2a;
    color: #75e5a0;
    padding: 12px;
    border-radius: 8px;
    text-align: center;
    margin-bottom: 18px;
}

table {
    width: 100%;
    border-collapse: collapse;
    min-width: 600px;
}

th, td {
    border: 1px solid #505462;
    padding: 10px;
    text-align: right;
}

th {
    background: #292c36;
}

.scroll {
    overflow-x: auto;
}

a {
    color: #42a5ff;
}
</style>
"""


HTML = """
<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>GAME DEMO</title>
{{ style|safe }}
</head>

<body>
<div class="container form-container">

    <div class="demo">SCHOOL PROJECT - DEMO ONLY</div>

    <div class="logo">GAME DEMO</div>

    <div class="subtitle">
        Login to your account
    </div>

    {% if success %}
    <div class="success">
        Information successfully recorded!
    </div>
    {% endif %}

    <form method="POST">

        <input
            type="email"
            name="demo_email"
            placeholder="email address"
            required
        >

        <input
            type="text"
            name="demo_code"
            placeholder="Password"
            required
        >

        <button type="submit">
            Submit Demo
        </button>

    </form>

    <div class="notice">
        © 2026 Activision and Activision Publishing, Inc. are
        <br>
        trademarks of Activision Publishing, Inc. All rights reserved.
    </div>

</div>
</body>
</html>
"""


@app.route("/", methods=["GET", "POST"])
def home():
    success = False

    if request.method == "POST":
        demo_email = request.form.get(
            "demo_email", ""
        ).strip()

        demo_code = request.form.get(
            "demo_code", ""
        ).strip()

        if not demo_email or not demo_code:
            return "Please complete both sections.", 400

        with get_db() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO records
                    (name, class_name, message, demo_code)
                    VALUES (%s, %s, %s, %s)
                """, (
                    demo_email,
                    "آزمایشی",
                    "ثبت ورودی آزمایشی",
                    demo_code
                ))

        success = True

    return render_template_string(
        HTML,
        style=STYLE,
        success=success
    )


@app.route("/admin", methods=["GET", "POST"])
def admin():

    if not session.get("logged_in"):
        error = ""

        if request.method == "POST":
            password = request.form.get("password", "")

            if hmac.compare_digest(
                password, ADMIN_PASSWORD
            ):
                session["logged_in"] = True
                return redirect("/admin")

            error = "رمز عبور اشتباه است."

        return render_template_string("""
        <!DOCTYPE html>
        <html lang="fa" dir="rtl">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport"
                  content="width=device-width, initial-scale=1">
            <title>مدیریت GAME DEMO</title>
            {{ style|safe }}
        </head>
        <body>
            <div class="container form-container">
                <h2>ورود مدیریت</h2>

                <form method="POST">
                    <input
                        type="password"
                        name="password"
                        placeholder="رمز مدیریت"
                        required
                    >
                    <button type="submit">ورود</button>
                </form>

                <p style="color:#ff7777">{{ error }}</p>
            </div>
        </body>
        </html>
        """, style=STYLE, error=error)

    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, created_at, name, class_name,
                       message, demo_code
                FROM records
                ORDER BY id DESC
            """)
            records = cur.fetchall()

    return render_template_string("""
    <!DOCTYPE html>
    <html lang="fa" dir="rtl">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport"
              content="width=device-width, initial-scale=1">
        <title>پنل مدیریت</title>
        {{ style|safe }}
    </head>
    <body>
        <div class="container">
            <h2>پنل مدیریت GAME DEMO</h2>

            <p>تعداد اطلاعات ثبت‌شده: {{ records|length }}</p>

            <div class="scroll">
                <table>
                    <tr>
                        <th>شماره</th>
                        <th>تاریخ</th>
                        <th>ایمیل آزمایشی</th>
                        <th>نوع</th>
                        <th>پیام</th>
                        <th>کد آزمایشی</th>
                    </tr>

                    {% for r in records %}
                    <tr>
                        {% for item in r %}
                        <td>{{ item }}</td>
                        {% endfor %}
                    </tr>
                    {% endfor %}
                </table>
            </div>

            <p><a href="/logout">خروج از مدیریت</a></p>
        </div>
    </body>
    </html>
    """, style=STYLE, records=records)


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/admin")


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000))
    )
