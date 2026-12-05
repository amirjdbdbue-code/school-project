
import os
import hmac
import psycopg
from flask import Flask, request, session, redirect, render_template_string

app = Flask(__name__)

app.secret_key = os.environ["SECRET_KEY"]
ADMIN_PASSWORD = os.environ["ADMIN_PASSWORD"]
DATABASE_URL = os.environ["DATABASE_URL"]

if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace(
        "postgres://", "postgresql://", 1
    )

def db():
    return psycopg.connect(DATABASE_URL)

def init_db():
    with db() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS records (
                id SERIAL PRIMARY KEY,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                name TEXT NOT NULL,
                class_name TEXT,
                message TEXT NOT NULL,
                demo_code TEXT
            )
        """)

init_db()

STYLE = """
<style>
body {
    background:#101116;
    color:white;
    font-family:Tahoma,Arial;
    padding:20px;
    direction:rtl;
}
.container {
    max-width:600px;
    margin:30px auto;
    background:#1b1d25;
    padding:22px;
    border-radius:15px;
}
input,textarea,button {
    box-sizing:border-box;
    width:100%;
    padding:14px;
    margin:8px 0;
    border-radius:8px;
    font-family:Tahoma;
}
input,textarea {
    background:#292c36;
    color:white;
    border:1px solid #505462;
}
button {
    background:#168cff;
    color:white;
    border:0;
    font-weight:bold;
}
table {
    width:100%;
    border-collapse:collapse;
    min-width:500px;
}
td,th {
    border:1px solid #505462;
    padding:10px;
    text-align:right;
}
.scroll {overflow-x:auto}
a {color:#58adff}
</style>
"""

@app.route("/", methods=["GET", "POST"])
def home():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        cls = request.form.get("className", "").strip()
        message = request.form.get("message", "").strip()
        code = request.form.get("demoCode", "").strip()

        if not name or not message:
            return "نام و پیام الزامی است", 400

        if len(name) > 100 or len(cls) > 100:
            return "اطلاعات بیش از حد طولانی است", 400

        if len(message) > 2000 or len(code) > 100:
            return "اطلاعات بیش از حد طولانی است", 400

        with db() as con:
            con.execute("""
                INSERT INTO records
                (name, class_name, message, demo_code)
                VALUES (%s, %s, %s, %s)
            """, (name, cls, message, code))

        return redirect("/?sent=1")

    success = (
        "<p style='color:lightgreen'>اطلاعات ثبت شد!</p>"
        if request.args.get("sent") == "1" else ""
    )

    return render_template_string("""
    <!DOCTYPE html>
    <html lang="fa" dir="rtl">
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>پروژه مدرسه</title>
    """ + STYLE + """
    <div class="container">
      <h2>فرم آزمایشی پروژه مدرسه</h2>
      """ + success + """
      <form method="POST">
        <input name="name" placeholder="نام شما" required maxlength="100">
        <input name="className" placeholder="کلاس شما" maxlength="100">
        <textarea name="message" placeholder="پیام شما" required maxlength="2000"></textarea>
        <input name="demoCode" placeholder="کد آزمایشی (نه رمز واقعی)" maxlength="100">
        <button type="submit">ثبت اطلاعات آزمایشی</button>
      </form>
      <p>این فرم فقط برای اطلاعات آزمایشی است.</p>
    </div>
    </html>
    """)

@app.route("/admin", methods=["GET", "POST"])
def admin():
    if request.method == "POST":
        password = request.form.get("password", "")

        if hmac.compare_digest(password, ADMIN_PASSWORD):
            session["admin"] = True
            return redirect("/admin")

        return "رمز اشتباه است. <a href='/admin'>تلاش دوباره</a>"

    if not session.get("admin"):
        return render_template_string("""
        <html lang="fa" dir="rtl"><meta charset="UTF-8">
        """ + STYLE + """
        <div class="container">
          <h2>ورود مدیر</h2>
          <form method="POST">
            <input type="password" name="password"
                   placeholder="رمز مدیریت" required>
            <button>ورود</button>
          </form>
        </div></html>
        """)

    with db() as con:
        records = con.execute("""
            SELECT id, created_at, name, class_name,
                   message, demo_code
            FROM records
            ORDER BY id DESC
        """).fetchall()

    return render_template_string("""
    <html lang="fa" dir="rtl"><meta charset="UTF-8">
    """ + STYLE + """
    <div class="container">
      <h2>پنل مدیریت</h2>
      <p>تعداد اطلاعات ثبت‌شده: {{ records|length }}</p>
      <div class="scroll">
      <table>
        <tr>
          <th>شماره</th><th>تاریخ</th><th>نام</th>
          <th>کلاس</th><th>پیام</th><th>کد آزمایشی</th>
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
    </html>
    """, records=records)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/admin")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
