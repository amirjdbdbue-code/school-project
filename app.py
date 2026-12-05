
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

# تنظیمات محرمانه از محیط Render
app.secret_key = os.environ["SECRET_KEY"]
ADMIN_PASSWORD = os.environ["ADMIN_PASSWORD"]
DATABASE_URL = os.environ["DATABASE_URL"]

if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace(
        "postgres://",
        "postgresql://",
        1
    )


# اتصال به پایگاه داده
def get_db():
    return psycopg.connect(DATABASE_URL)


# ساخت جدول در صورت نیاز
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


# ظاهر صفحات
STYLE = """
<style>
body {
    font-family: Tahoma, Arial;
    direction: rtl;
    background: #f1f4f9;
    margin: 0;
    padding: 20px;
}
.container {
    background: white;
    max-width: 850px;
    margin: 30px auto;
    padding: 25px;
    border-radius: 12px;
    box-shadow: 0 2px 12px #0002;
}
h2 {
    color: #2457a6;
}
input, textarea {
    width: 100%;
    box-sizing: border-box;
    padding: 12px;
    margin: 8px 0 15px;
    border: 1px solid #ccc;
    border-radius: 7px;
    font-family: Tahoma;
}
button {
    background: #2457a6;
    color: white;
    border: 0;
    padding: 12px 22px;
    border-radius: 7px;
    cursor: pointer;
}
a {
    color: #2457a6;
}
table {
    width: 100%;
    border-collapse: collapse;
    min-width: 650px;
}
th, td {
    border: 1px solid #ddd;
    padding: 10px;
    text-align: right;
}
th {
    background: #e8eef8;
}
.scroll {
    overflow-x: auto;
}
</style>
"""


# صفحه اصلی و فرم ثبت اطلاعات آزمایشی
@app.route("/", methods=["GET", "POST"])
def home():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        class_name = request.form.get("className", "").strip()
        message = request.form.get("message", "").strip()
        demo_code = request.form.get("demoCode", "").strip()

        if not all([name, class_name, message, demo_code]):
            return "لطفاً همه قسمت‌ها را تکمیل کنید.", 400

        with get_db() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO records
                    (name, class_name, message, demo_code)
                    VALUES (%s, %s, %s, %s)
                """, (name, class_name, message, demo_code))

        return """
        <html lang="fa">
        <meta charset="UTF-8">
        <body style="font-family:Tahoma;direction:rtl;text-align:center;padding:40px">
            <h2>اطلاعات آزمایشی با موفقیت ثبت شد.</h2>
            <a href="/">بازگشت</a>
        </body>
        </html>
        """

    return render_template_string("""
    <!DOCTYPE html>
    <html lang="fa">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>فرم آزمایشی مدرسه</title>
        {{ style|safe }}
    </head>
    <body>
        <div class="container">
            <h2>فرم آزمایشی مدرسه</h2>
            <p>این فرم فقط برای ثبت اطلاعات ساختگی و آزمایشی است.</p>

            <form method="POST">
                <label>نام آزمایشی:</label>
                <input name="name" required>

                <label>کلاس آزمایشی:</label>
                <input name="className" required>

                <label>پیام:</label>
                <textarea name="message" rows="4" required></textarea>

                <label>کد آزمایشی:</label>
                <input name="demoCode" required>

                <button type="submit">ثبت اطلاعات</button>
            </form>
        </div>
    </body>
    </html>
    """, style=STYLE)


# صفحه ورود مدیریت
@app.route("/admin", methods=["GET", "POST"])
def admin():
    if not session.get("logged_in"):
        error = ""

        if request.method == "POST":
            password = request.form.get("password", "")

            if hmac.compare_digest(password, ADMIN_PASSWORD):
                session["logged_in"] = True
                return redirect("/admin")

            error = "رمز عبور اشتباه است."

        return render_template_string("""
        <!DOCTYPE html>
        <html lang="fa">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <title>ورود مدیریت</title>
            {{ style|safe }}
        </head>
        <body>
            <div class="container">
                <h2>ورود به پنل مدیریت</h2>
                <form method="POST">
                    <label>رمز مدیریت:</label>
                    <input type="password" name="password" required>
                    <button type="submit">ورود</button>
                </form>
                <p style="color:red">{{ error }}</p>
            </div>
        </body>
        </html>
        """, style=STYLE, error=error)

    # دریافت اطلاعات ثبت‌شده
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
    <html lang="fa">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>پنل مدیریت</title>
        {{ style|safe }}
    </head>
    <body>
        <div class="container">
            <h2>پنل مدیریت</h2>
            <p>تعداد اطلاعات ثبت‌شده: {{ records|length }}</p>

            <div class="scroll">
                <table>
                    <tr>
                        <th>شماره</th>
                        <th>تاریخ</th>
                        <th>نام</th>
                        <th>کلاس</th>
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


# خروج از پنل مدیریت
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/admin")


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000))
    )
