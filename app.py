import os, sqlite3, secrets, hashlib, hmac
from functools import wraps
from datetime import datetime, timedelta
from flask import Flask, g, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-only-change-this-secret")
DB_PATH = os.getenv("DATABASE_PATH", "loyalty.db")
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "owner@example.com")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "ChangeMe123!")

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

@app.teardown_appcontext
def close_db(error=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()

def hash_code(code):
    return hashlib.sha256(code.strip().upper().encode()).hexdigest()

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS users(
      id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
      email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL,
      points INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS purchase_codes(
      id INTEGER PRIMARY KEY AUTOINCREMENT, code_hash TEXT UNIQUE NOT NULL,
      points INTEGER NOT NULL, used_by INTEGER REFERENCES users(id),
      used_at TEXT, created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS rewards(
      id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
      description TEXT NOT NULL, points_cost INTEGER NOT NULL,
      active INTEGER NOT NULL DEFAULT 1
    );
    CREATE TABLE IF NOT EXISTS redemptions(
      id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id),
      reward_id INTEGER NOT NULL REFERENCES rewards(id), points_spent INTEGER NOT NULL,
      created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS attempts(
      id INTEGER PRIMARY KEY AUTOINCREMENT, ip TEXT NOT NULL, created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS point_transactions(
      id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id),
      kind TEXT NOT NULL, points INTEGER NOT NULL, note TEXT NOT NULL, created_at TEXT NOT NULL
    );
    """)
    # Demo rewards are inserted only when the table is empty.
    count = conn.execute("SELECT COUNT(*) FROM rewards").fetchone()[0]
    if count == 0:
        conn.executemany("INSERT INTO rewards(name,description,points_cost) VALUES(?,?,?)", [
            ("₹100 Discount Voucher", "Use this voucher on your next eligible purchase.", 100),
            ("Free Product", "Redeem points for one selected factory product.", 250),
            ("Premium Gift Box", "A special gift box from our factory.", 500)
        ])
    conn.commit()
    conn.close()

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("is_admin"):
            flash("Owner login is required.", "warning")
            return redirect(url_for("admin_login"))
        return fn(*args, **kwargs)
    return wrapper

@app.before_request
def csrf_setup():
    session.setdefault("_csrf", secrets.token_urlsafe(24))

@app.context_processor
def inject_csrf():
    return {"csrf_token": session.get("_csrf", "")}

def valid_csrf():
    token = request.form.get("_csrf", "")
    return hmac.compare_digest(token, session.get("_csrf", ""))

@app.route("/")
def home():
    rewards = db().execute("SELECT * FROM rewards WHERE active=1 ORDER BY points_cost").fetchall()
    return render_template("home.html", rewards=rewards)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        if not valid_csrf():
            flash("Invalid form token. Please try again.", "danger")
            return redirect(url_for("register"))
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or len(name) > 80 or "@" not in email or len(password) < 8:
            flash("Enter a name, valid email and password of at least 8 characters.", "danger")
            return redirect(url_for("register"))
        try:
            cur = db().execute("INSERT INTO users(name,email,password_hash,created_at) VALUES(?,?,?,?)",
                (name, email, generate_password_hash(password), datetime.utcnow().isoformat()))
            db().commit()
            session.clear()
            session["user_id"] = cur.lastrowid
            flash("Account created successfully.", "success")
            return redirect(url_for("dashboard"))
        except sqlite3.IntegrityError:
            flash("That email is already registered. Please log in.", "warning")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if not valid_csrf():
            flash("Invalid form token.", "danger")
            return redirect(url_for("login"))
        email = request.form.get("email", "").strip().lower()
        user = db().execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and check_password_hash(user["password_hash"], request.form.get("password", "")):
            session.clear()
            session["user_id"] = user["id"]
            flash("Welcome back!", "success")
            return redirect(url_for("dashboard"))
        flash("Incorrect email or password.", "danger")
    return render_template("login.html")

@app.route("/logout", methods=["POST"])
def logout():
    if valid_csrf():
        session.clear()
    return redirect(url_for("home"))

@app.route("/dashboard")
@login_required
def dashboard():
    user = db().execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()
    history = db().execute("SELECT * FROM point_transactions WHERE user_id=? ORDER BY id DESC LIMIT 10",
                           (session["user_id"],)).fetchall()
    rewards = db().execute("SELECT * FROM rewards WHERE active=1 ORDER BY points_cost",).fetchall()
    return render_template("dashboard.html", user=user, history=history, rewards=rewards)

@app.route("/verify-code", methods=["POST"])
@login_required
def verify_code():
    if not valid_csrf():
        flash("Invalid form token.", "danger")
        return redirect(url_for("dashboard"))
    code = request.form.get("code", "").strip().upper()
    ip = request.remote_addr or "unknown"
    conn = db()
    # Limit to 5 code submissions per IP in a rolling 10-minute window.
    conn.execute("DELETE FROM attempts WHERE created_at < ?", ((datetime.utcnow()-timedelta(minutes=10)).isoformat(),))
    attempts = conn.execute("SELECT COUNT(*) FROM attempts WHERE ip=?", (ip,)).fetchone()[0]
    if attempts >= 5:
        flash("Too many attempts. Please wait 10 minutes before trying again.", "danger")
        return redirect(url_for("dashboard"))
    conn.execute("INSERT INTO attempts(ip,created_at) VALUES(?,?)", (ip, datetime.utcnow().isoformat()))
    row = conn.execute("SELECT * FROM purchase_codes WHERE code_hash=?", (hash_code(code),)).fetchone()
    if not row:
        conn.commit()
        flash("Invalid purchase code.", "danger")
        return redirect(url_for("dashboard"))
    if row["used_by"] is not None:
        conn.commit()
        flash("This purchase code has already been used.", "danger")
        return redirect(url_for("dashboard"))
    update_result = conn.execute("UPDATE purchase_codes SET used_by=?, used_at=? WHERE id=? AND used_by IS NULL",
                                 (session["user_id"], datetime.utcnow().isoformat(), row["id"]))
    if update_result.rowcount != 1:
        conn.rollback()
        flash("This code could not be redeemed. Please try again.", "danger")
        return redirect(url_for("dashboard"))
    conn.execute("UPDATE users SET points=points+? WHERE id=?", (row["points"], session["user_id"]))
    conn.execute("INSERT INTO point_transactions(user_id,kind,points,note,created_at) VALUES(?,?,?,?,?)",
                 (session["user_id"], "Earned", row["points"], "Verified product purchase", datetime.utcnow().isoformat()))
    conn.commit()
    flash(f"Success! {row['points']} points have been added.", "success")
    return redirect(url_for("dashboard"))

@app.route("/redeem/<int:reward_id>", methods=["POST"])
@login_required
def redeem(reward_id):
    if not valid_csrf():
        flash("Invalid form token.", "danger")
        return redirect(url_for("dashboard"))
    conn = db()
    reward = conn.execute("SELECT * FROM rewards WHERE id=? AND active=1", (reward_id,)).fetchone()
    user = conn.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()
    if not reward:
        flash("Reward is not available.", "danger")
    elif user["points"] < reward["points_cost"]:
        flash("You do not have enough points for this reward.", "warning")
    else:
        update_result = conn.execute("UPDATE users SET points=points-? WHERE id=? AND points>=?",
                                     (reward["points_cost"], user["id"], reward["points_cost"]))
        if update_result.rowcount == 1:
            now = datetime.utcnow().isoformat()
            conn.execute("INSERT INTO redemptions(user_id,reward_id,points_spent,created_at) VALUES(?,?,?,?)",
                         (user["id"], reward_id, reward["points_cost"], now))
            conn.execute("INSERT INTO point_transactions(user_id,kind,points,note,created_at) VALUES(?,?,?,?,?)",
                         (user["id"], "Redeemed", -reward["points_cost"], reward["name"], now))
            conn.commit()
            flash("Reward redeemed successfully. The factory will confirm fulfilment.", "success")
        else:
            conn.rollback()
            flash("Redemption could not be completed.", "danger")
    return redirect(url_for("dashboard"))

@app.route("/owner/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        if valid_csrf() and request.form.get("email", "").strip().lower() == ADMIN_EMAIL.lower() and \
           hmac.compare_digest(request.form.get("password", ""), ADMIN_PASSWORD):
            session.clear()
            session["is_admin"] = True
            return redirect(url_for("admin"))
        flash("Invalid owner credentials.", "danger")
    return render_template("admin_login.html")

@app.route("/owner")
@admin_required
def admin():
    conn = db()
    stats = {
      "customers": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
      "codes": conn.execute("SELECT COUNT(*) FROM purchase_codes").fetchone()[0],
      "used": conn.execute("SELECT COUNT(*) FROM purchase_codes WHERE used_by IS NOT NULL").fetchone()[0],
      "redemptions": conn.execute("SELECT COUNT(*) FROM redemptions").fetchone()[0]
    }
    users = conn.execute("SELECT id,name,email,points,created_at FROM users ORDER BY id DESC LIMIT 30").fetchall()
    redemptions = conn.execute("""SELECT r.created_at,u.name,u.email,w.name reward,r.points_spent
                                  FROM redemptions r JOIN users u ON u.id=r.user_id
                                  JOIN rewards w ON w.id=r.reward_id ORDER BY r.id DESC LIMIT 30""").fetchall()
    rewards = conn.execute("SELECT * FROM rewards ORDER BY id DESC").fetchall()
    return render_template("admin.html", stats=stats, users=users, redemptions=redemptions, rewards=rewards)

@app.route("/owner/codes", methods=["POST"])
@admin_required
def create_codes():
    if not valid_csrf():
        flash("Invalid form token.", "danger")
        return redirect(url_for("admin"))
    try:
        quantity = int(request.form.get("quantity", "0"))
        points = int(request.form.get("points", "0"))
        if not 1 <= quantity <= 100 or not 1 <= points <= 10000:
            raise ValueError()
    except ValueError:
        flash("Quantity must be 1–100 and points 1–10,000.", "danger")
        return redirect(url_for("admin"))
    generated = []
    conn = db()
    for _ in range(quantity):
        code = secrets.token_urlsafe(9).replace("-", "").replace("_", "").upper()[:12]
        conn.execute("INSERT INTO purchase_codes(code_hash,points,created_at) VALUES(?,?,?)",
                     (hash_code(code), points, datetime.utcnow().isoformat()))
        generated.append(code)
    conn.commit()
    session["new_codes"] = generated
    flash(f"{quantity} purchase code(s) created. Copy them now; only hashes are stored.", "success")
    return redirect(url_for("admin"))

@app.route("/owner/rewards", methods=["POST"])
@admin_required
def add_reward():
    if not valid_csrf():
        flash("Invalid form token.", "danger")
        return redirect(url_for("admin"))
    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()
    try:
        cost = int(request.form.get("points_cost", "0"))
    except ValueError:
        cost = 0
    if not name or not description or not 1 <= cost <= 100000:
        flash("Enter reward name, description and a valid points cost.", "danger")
    else:
        db().execute("INSERT INTO rewards(name,description,points_cost) VALUES(?,?,?)",
                     (name[:80], description[:250], cost))
        db().commit()
        flash("Reward added.", "success")
    return redirect(url_for("admin"))

@app.route("/owner/rewards/<int:reward_id>/toggle", methods=["POST"])
@admin_required
def toggle_reward(reward_id):
    if valid_csrf():
        db().execute("UPDATE rewards SET active=CASE active WHEN 1 THEN 0 ELSE 1 END WHERE id=?", (reward_id,))
        db().commit()
        flash("Reward availability updated.", "success")
    return redirect(url_for("admin"))

@app.route("/owner/logout", methods=["POST"])
def admin_logout():
    if valid_csrf():
        session.clear()
    return redirect(url_for("home"))

@app.errorhandler(404)
def not_found(error):
    return render_template("error.html", message="Page not found."), 404

if __name__ == "__main__":
    init_db()
    app.run(debug=os.getenv("FLASK_DEBUG", "false").lower() == "true")
