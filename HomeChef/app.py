from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse
import sqlite3
import hashlib
import os
import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "homechef.db")
TEMPLATE_DIR = os.path.join(BASE_DIR, "templates")
STATIC_DIR = os.path.join(BASE_DIR, "static")


def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def db_connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = db_connect()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            account_type TEXT NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS recipes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            chef TEXT NOT NULL,
            difficulty TEXT NOT NULL,
            duration TEXT NOT NULL,
            technique TEXT NOT NULL,
            ingredient TEXT NOT NULL,
            quantities TEXT NOT NULL,
            ratios TEXT NOT NULL,
            explanation TEXT NOT NULL,
            access_level INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'approved'
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS techniques (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            category TEXT NOT NULL,
            explanation TEXT NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS masterclasses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            chef TEXT NOT NULL,
            difficulty TEXT NOT NULL,
            price REAL NOT NULL,
            description TEXT NOT NULL,
            access_level INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'approved'
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recipe_id INTEGER NOT NULL,
            username TEXT NOT NULL,
            rating INTEGER NOT NULL,
            text TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS purchases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            set_name TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS progress (
            user_id INTEGER PRIMARY KEY,
            techniques_learned INTEGER NOT NULL DEFAULT 0,
            recipes_completed INTEGER NOT NULL DEFAULT 0,
            courses_watched INTEGER NOT NULL DEFAULT 0
        )
    """)

    cur.execute("SELECT COUNT(*) FROM users WHERE username='admin'")
    if cur.fetchone()[0] == 0:
        cur.execute(
            "INSERT INTO users (username, password_hash, account_type) VALUES (?, ?, ?)",
            ("admin", sha256("admin123"), "admin"),
        )
    sample_users = [
        ("gratuit", "gratuit123", "gratuit"),
        ("premium", "premium123", "premium"),
        ("partener", "partener123", "bucatar_partener"),
    ]
    for username, password, account_type in sample_users:
        cur.execute("SELECT COUNT(*) FROM users WHERE username=?", (username,))
        if cur.fetchone()[0] == 0:
            cur.execute(
                "INSERT INTO users (username, password_hash, account_type) VALUES (?, ?, ?)",
                (username, sha256(password), account_type),
            )

    cur.execute("SELECT COUNT(*) FROM recipes")
    if cur.fetchone()[0] == 0:
        recipes = [
            ("Risotto cu ciuperci si parmezan", "Chef Andrei", "avansat", "45 min", "emulsificare", "orez arborio", "orez 320 g, supa 1.2 l, unt 80 g, parmezan 90 g", "lichid:orez = 3.75:1; grasime:branza = 0.9:1", "Amidonul din orez leaga lichidul, iar untul si parmezanul formeaza o emulsie stabila la final.", 0, "approved"),
            ("Paine cu maia hidratata 75%", "Chef Ioana", "avansat", "24 h", "fermentare", "faina", "faina 500 g, apa 375 g, maia 100 g, sare 10 g", "hidratare 75%; sare 2% din faina", "Fermentarea produce acizi organici si gaze care dezvolta aroma, elasticitatea si volumul aluatului.", 1, "approved"),
            ("Piept de rata inabusit lent", "Chef Radu", "intermediar", "90 min", "inabusire", "rata", "rata 600 g, fond 300 ml, vin 100 ml, legume 250 g", "lichid:carne = 0.67:1", "Inabusirea combina caldura umeda si temperatura moderata pentru a fragezi fibrele si tesutul conjunctiv.", 1, "approved"),
            ("Sorbet de zmeura stabil", "Chef Mara", "avansat", "6 h", "congelare", "zmeura", "zmeura 500 g, zahar 140 g, apa 120 g, zeama lamaie 20 g", "zahar:fruct = 28%; acid:fruct = 4%", "Zaharul scade punctul de inghet si limiteaza cristalele mari de gheata, pastrand textura fina.", 2, "approved"),
            ("Ou sous-vide cu crema de mazare", "Chef Victor", "intermediar", "70 min", "sous-vide", "ou", "oua 4 buc, mazare 300 g, unt 40 g, sare 5 g", "temperatura ou = 63 C; unt:mazare = 13%", "Controlul temperaturii coaguleaza proteinele treptat si produce o textura constanta.", 2, "approved"),
        ]
        cur.executemany("""
            INSERT INTO recipes
            (title, chef, difficulty, duration, technique, ingredient, quantities, ratios, explanation, access_level, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, recipes)

    cur.execute("SELECT COUNT(*) FROM techniques")
    if cur.fetchone()[0] == 0:
        techniques = [
            ("Fermentare", "fermentare", "Microorganismele transforma zaharurile in acizi, alcool si gaze, dezvoltand aroma si conservarea."),
            ("Emulsificare", "emulsificare", "Doua faze care nu se amesteca natural, apa si grasimea, sunt stabilizate prin agitare si emulsifianti."),
            ("Sous-vide", "sous-vide", "Prepararea in vid foloseste temperatura controlata pentru gatire uniforma si pierderi mici de umiditate."),
            ("Congelare", "congelare", "Racirea rapida si proportia de zahar sau sare controleaza dimensiunea cristalelor de gheata."),
            ("Inabusire", "inabusire", "Alimentele se gatesc lent intr-o cantitate mica de lichid, ceea ce fragezeste fibrele dure."),
        ]
        cur.executemany("INSERT INTO techniques (name, category, explanation) VALUES (?, ?, ?)", techniques)

    cur.execute("SELECT COUNT(*) FROM masterclasses")
    if cur.fetchone()[0] == 0:
        courses = [
            ("Fermentare pentru aluaturi complexe", "Chef Ioana", "avansat", 60, "Controlul hidratarii, temperaturii si timpului pentru paine cu maia.", 1, "approved"),
            ("Emulsii calde si reci", "Chef Andrei", "intermediar", 45, "Sosuri stabile, risotto si creme cu raporturi precise.", 1, "approved"),
            ("Congelare si deserturi fine", "Chef Mara", "avansat", 70, "Textura sorbeturilor si controlul cristalizarii.", 2, "approved"),
        ]
        cur.executemany("""
            INSERT INTO masterclasses
            (title, chef, difficulty, price, description, access_level, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, courses)

    conn.commit()
    conn.close()


def read_template(name):
    with open(os.path.join(TEMPLATE_DIR, name), "r", encoding="utf-8") as f:
        return f.read()


def html_escape(value):
    return str(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def render_page(template_name, context=None, user=None, message=""):
    context = context or {}
    body = read_template(template_name)
    for key, value in context.items():
        body = body.replace("{{" + key + "}}", str(value))

    menu_auth = '<a href="/login">Login</a><a href="/register">Register</a>'
    user_text = "Vizitator"
    if user:
        user_text = html_escape(user["username"]) + " (" + html_escape(user["account_type"]) + ")"
        menu_auth = '<a href="/logout">Logout</a>'

    layout = read_template("layout.html")
    layout = layout.replace("{{content}}", body)
    layout = layout.replace("{{message}}", message)
    layout = layout.replace("{{user_text}}", user_text)
    layout = layout.replace("{{auth_links}}", menu_auth)
    return layout.encode("utf-8")


def parse_cookies(header):
    cookies = {}
    if not header:
        return cookies
    for item in header.split(";"):
        if "=" in item:
            key, value = item.strip().split("=", 1)
            cookies[key] = value
    return cookies


def get_user(handler):
    cookies = parse_cookies(handler.headers.get("Cookie"))
    token = cookies.get("session")
    if not token:
        return None
    conn = db_connect()
    cur = conn.cursor()
    cur.execute("""
        SELECT users.* FROM users
        JOIN sessions ON users.id = sessions.user_id
        WHERE sessions.token = ?
    """, (token,))
    user = cur.fetchone()
    conn.close()
    return user


def access_limit(user):
    if not user:
        return 0
    if user["account_type"] in ("premium", "bucatar_partener", "admin"):
        return 2
    return 1


def send_redirect(handler, location, cookie=None):
    handler.send_response(302)
    handler.send_header("Location", location)
    if cookie:
        handler.send_header("Set-Cookie", cookie)
    handler.end_headers()


def require_user(handler, user):
    if not user:
        send_redirect(handler, "/login")
        return False
    return True


class HomeChefHandler(BaseHTTPRequestHandler):
    def send_html(self, content, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(content)

    def get_post_data(self):
        length = int(self.headers.get("Content-Length", 0))
        data = self.rfile.read(length).decode("utf-8")
        return parse_qs(data)

    def do_GET(self):
        init_db()
        path = urlparse(self.path).path
        query = parse_qs(urlparse(self.path).query)
        user = get_user(self)

        if path.startswith("/static/"):
            self.serve_static(path)
        elif path == "/":
            self.send_html(render_page("index.html", user=user))
        elif path == "/register":
            self.send_html(render_page("register.html", user=user))
        elif path == "/login":
            self.send_html(render_page("login.html", user=user))
        elif path == "/logout":
            self.logout()
        elif path == "/recipes":
            self.recipes(user, query)
        elif path == "/recipe":
            self.recipe_detail(user, query)
        elif path == "/techniques":
            self.techniques(user)
        elif path == "/masterclasses":
            self.masterclasses(user)
        elif path == "/progress":
            self.progress(user)
        elif path == "/buy":
            self.buy(user, "")
        elif path == "/partner_upload":
            self.partner_upload(user, "")
        elif path == "/admin":
            self.admin(user, "")
        else:
            self.send_html(render_page("index.html", user=user, message="Pagina nu exista."), 404)

    def do_POST(self):
        init_db()
        path = urlparse(self.path).path
        user = get_user(self)
        data = self.get_post_data()

        if path == "/register":
            self.register(data)
        elif path == "/login":
            self.login(data)
        elif path == "/comment":
            self.add_comment(user, data)
        elif path == "/buy":
            self.process_buy(user, data)
        elif path == "/partner_upload":
            self.process_upload(user, data)
        elif path == "/admin":
            self.process_admin(user, data)
        else:
            self.send_html(render_page("index.html", user=user, message="Actiune necunoscuta."))

    def serve_static(self, path):
        filename = path.replace("/static/", "", 1)
        full_path = os.path.join(STATIC_DIR, filename)
        if os.path.exists(full_path):
            self.send_response(200)
            self.send_header("Content-Type", "text/css; charset=utf-8")
            self.end_headers()
            with open(full_path, "rb") as f:
                self.wfile.write(f.read())
        else:
            self.send_response(404)
            self.end_headers()

    def register(self, data):
        username = data.get("username", [""])[0].strip()
        password = data.get("password", [""])[0]
        account_type = data.get("account_type", ["gratuit"])[0]
        allowed = ("gratuit", "premium", "bucatar_partener")
        if not username or not password or account_type not in allowed:
            self.send_html(render_page("register.html", message="Completeaza corect formularul."))
            return
        try:
            conn = db_connect()
            conn.execute(
                "INSERT INTO users (username, password_hash, account_type) VALUES (?, ?, ?)",
                (username, sha256(password), account_type),
            )
            conn.commit()
            conn.close()
            send_redirect(self, "/login")
        except sqlite3.IntegrityError:
            self.send_html(render_page("register.html", message="Username deja folosit."))

    def login(self, data):
        username = data.get("username", [""])[0].strip()
        password = data.get("password", [""])[0]
        conn = db_connect()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE username=? AND password_hash=?", (username, sha256(password)))
        user = cur.fetchone()
        if user:
            token = sha256(username + password + datetime.datetime.now().isoformat())
            conn.execute(
                "INSERT INTO sessions (token, user_id, created_at) VALUES (?, ?, ?)",
                (token, user["id"], datetime.datetime.now().isoformat()),
            )
            conn.commit()
            conn.close()
            send_redirect(self, "/", "session=" + token + "; Path=/")
        else:
            conn.close()
            self.send_html(render_page("login.html", message="Username sau parola incorecta."))

    def logout(self):
        cookies = parse_cookies(self.headers.get("Cookie"))
        token = cookies.get("session")
        if token:
            conn = db_connect()
            conn.execute("DELETE FROM sessions WHERE token=?", (token,))
            conn.commit()
            conn.close()
        send_redirect(self, "/", "session=; Path=/; Max-Age=0")

    def recipes(self, user, query):
        technique = query.get("technique", [""])[0].strip()
        ingredient = query.get("ingredient", [""])[0].strip()
        chef = query.get("chef", [""])[0].strip()
        limit = access_limit(user)

        sql = "SELECT * FROM recipes WHERE status='approved' AND access_level<=?"
        params = [limit]
        if technique:
            sql += " AND technique LIKE ?"
            params.append("%" + technique + "%")
        if ingredient:
            sql += " AND ingredient LIKE ?"
            params.append("%" + ingredient + "%")
        if chef:
            sql += " AND chef LIKE ?"
            params.append("%" + chef + "%")
        sql += " ORDER BY access_level, title"

        conn = db_connect()
        rows = conn.execute(sql, params).fetchall()
        conn.close()

        cards = ""
        for r in rows:
            cards += f"""
            <div class="card">
                <h3>{html_escape(r['title'])}</h3>
                <p><b>Bucatar:</b> {html_escape(r['chef'])}</p>
                <p><b>Dificultate:</b> {html_escape(r['difficulty'])} | <b>Durata:</b> {html_escape(r['duration'])}</p>
                <p><b>Tehnica:</b> {html_escape(r['technique'])} | <b>Ingredient:</b> {html_escape(r['ingredient'])}</p>
                <a class="button" href="/recipe?id={r['id']}">Vezi detalii</a>
            </div>
            """
        if not cards:
            cards = "<p>Nu exista retete pentru filtrele alese.</p>"

        note = "Vizitatorii vad doar cateva retete."
        if user and user["account_type"] == "gratuit":
            note = "Contul gratuit vede retetele de baza si intermediare."
        if user and user["account_type"] in ("premium", "bucatar_partener", "admin"):
            note = "Ai acces complet la retete."

        self.send_html(render_page("recipes.html", {
            "recipes": cards,
            "note": note,
            "technique": html_escape(technique),
            "ingredient": html_escape(ingredient),
            "chef": html_escape(chef),
        }, user=user))

    def recipe_detail(self, user, query):
        recipe_id = query.get("id", [""])[0]
        conn = db_connect()
        recipe = conn.execute("SELECT * FROM recipes WHERE id=? AND status='approved'", (recipe_id,)).fetchone()
        if not recipe or recipe["access_level"] > access_limit(user):
            conn.close()
            self.send_html(render_page("recipes.html", {"recipes": "", "note": "Nu ai acces la aceasta reteta."}, user=user))
            return
        comments = conn.execute("SELECT * FROM comments WHERE recipe_id=? ORDER BY id DESC", (recipe_id,)).fetchall()
        conn.close()

        comment_html = ""
        for c in comments:
            comment_html += f"<div class='comment'><b>{html_escape(c['username'])}</b> - rating {c['rating']}/5<p>{html_escape(c['text'])}</p></div>"
        if not comment_html:
            comment_html = "<p>Nu exista comentarii inca.</p>"
        form = "<p>Autentifica-te pentru a adauga comentariu.</p>"
        if user:
            form = f"""
            <form method="post" action="/comment">
                <input type="hidden" name="recipe_id" value="{recipe['id']}">
                <label>Rating</label>
                <select name="rating">
                    <option value="5">5</option><option value="4">4</option><option value="3">3</option>
                    <option value="2">2</option><option value="1">1</option>
                </select>
                <label>Comentariu</label>
                <textarea name="text" required></textarea>
                <button type="submit">Adauga</button>
            </form>
            """

        self.send_html(render_page("recipe_detail.html", {
            "title": html_escape(recipe["title"]),
            "chef": html_escape(recipe["chef"]),
            "difficulty": html_escape(recipe["difficulty"]),
            "duration": html_escape(recipe["duration"]),
            "technique": html_escape(recipe["technique"]),
            "ingredient": html_escape(recipe["ingredient"]),
            "quantities": html_escape(recipe["quantities"]),
            "ratios": html_escape(recipe["ratios"]),
            "explanation": html_escape(recipe["explanation"]),
            "comments": comment_html,
            "comment_form": form,
        }, user=user))

    def add_comment(self, user, data):
        if not require_user(self, user):
            return
        recipe_id = data.get("recipe_id", [""])[0]
        rating = int(data.get("rating", ["5"])[0])
        text = data.get("text", [""])[0].strip()
        if text:
            conn = db_connect()
            conn.execute(
                "INSERT INTO comments (recipe_id, username, rating, text, created_at) VALUES (?, ?, ?, ?, ?)",
                (recipe_id, user["username"], rating, text, datetime.datetime.now().isoformat()),
            )
            conn.commit()
            conn.close()
        send_redirect(self, "/recipe?id=" + recipe_id)

    def techniques(self, user):
        conn = db_connect()
        rows = conn.execute("SELECT * FROM techniques ORDER BY name").fetchall()
        conn.close()
        html = ""
        for t in rows:
            html += f"<div class='card'><h3>{html_escape(t['name'])}</h3><p><b>Subcategorie:</b> {html_escape(t['category'])}</p><p>{html_escape(t['explanation'])}</p></div>"
        self.send_html(render_page("techniques.html", {"techniques": html}, user=user))

    def masterclasses(self, user):
        conn = db_connect()
        rows = conn.execute(
            "SELECT * FROM masterclasses WHERE status='approved' AND access_level<=? ORDER BY access_level, title",
            (access_limit(user),),
        ).fetchall()
        conn.close()
        html = ""
        for c in rows:
            html += f"""
            <div class="card">
                <h3>{html_escape(c['title'])}</h3>
                <p><b>Bucatar:</b> {html_escape(c['chef'])}</p>
                <p><b>Dificultate:</b> {html_escape(c['difficulty'])} | <b>Pret:</b> {c['price']} lei</p>
                <p>{html_escape(c['description'])}</p>
                <video controls width="320">Video placeholder</video>
            </div>
            """
        if not html:
            html = "<p>Nu ai acces la masterclass-uri. Poti folosi pagina de cumparare pentru seturi individuale.</p>"
        self.send_html(render_page("masterclasses.html", {"courses": html}, user=user))

    def progress(self, user):
        if not require_user(self, user):
            return
        conn = db_connect()
        row = conn.execute("SELECT * FROM progress WHERE user_id=?", (user["id"],)).fetchone()
        if not row:
            conn.execute("INSERT INTO progress (user_id, techniques_learned, recipes_completed, courses_watched) VALUES (?, 1, 1, 0)", (user["id"],))
            conn.commit()
            row = conn.execute("SELECT * FROM progress WHERE user_id=?", (user["id"],)).fetchone()
        conn.close()
        percent = min(100, (row["techniques_learned"] + row["recipes_completed"] + row["courses_watched"]) * 15)
        self.send_html(render_page("progress.html", {
            "techniques_learned": row["techniques_learned"],
            "recipes_completed": row["recipes_completed"],
            "courses_watched": row["courses_watched"],
            "percent": percent,
        }, user=user))

    def buy(self, user, message):
        if not require_user(self, user):
            return
        self.send_html(render_page("buy.html", user=user, message=message))

    def process_buy(self, user, data):
        if not require_user(self, user):
            return
        set_name = data.get("set_name", [""])[0]
        if user["account_type"] != "gratuit":
            self.buy(user, "Doar utilizatorii de baza cumpara seturi individuale; premium are acces complet.")
            return
        conn = db_connect()
        conn.execute(
            "INSERT INTO purchases (user_id, set_name, created_at) VALUES (?, ?, ?)",
            (user["id"], set_name, datetime.datetime.now().isoformat()),
        )
        conn.commit()
        conn.close()
        self.buy(user, "Achizitie simulata confirmata pentru: " + html_escape(set_name))

    def partner_upload(self, user, message):
        if not require_user(self, user):
            return
        if user["account_type"] != "bucatar_partener":
            self.send_html(render_page("partner_upload.html", {"form": "<p>Pagina este doar pentru bucatari parteneri.</p>"}, user=user))
            return
        form = """
        <form method="post" action="/partner_upload">
            <label>Tip continut</label>
            <select name="content_type">
                <option value="recipe">Reteta</option>
                <option value="masterclass">Masterclass</option>
            </select>
            <label>Titlu</label>
            <input type="text" name="title" required>
            <label>Dificultate</label>
            <select name="difficulty">
                <option value="intermediar">intermediar</option>
                <option value="avansat">avansat</option>
            </select>
            <label>Descriere / explicatie</label>
            <textarea name="description" required></textarea>
            <button type="submit">Trimite spre verificare</button>
        </form>
        <p>Continutul incarcat primeste status pending si devine vizibil doar dupa aprobare admin.</p>
        """
        self.send_html(render_page("partner_upload.html", {"form": form}, user=user, message=message))

    def process_upload(self, user, data):
        if not require_user(self, user):
            return
        if user["account_type"] != "bucatar_partener":
            self.partner_upload(user, "Nu ai rol de bucatar partener.")
            return
        content_type = data.get("content_type", ["recipe"])[0]
        title = data.get("title", [""])[0].strip()
        difficulty = data.get("difficulty", ["intermediar"])[0]
        description = data.get("description", [""])[0].strip()
        if not title:
            self.partner_upload(user, "Titlul este obligatoriu.")
            return
        conn = db_connect()
        if content_type == "masterclass":
            conn.execute("""
                INSERT INTO masterclasses (title, chef, difficulty, price, description, access_level, status)
                VALUES (?, ?, ?, ?, ?, ?, 'pending')
            """, (title, user["username"], difficulty, 50, description, 2))
        else:
            conn.execute("""
                INSERT INTO recipes
                (title, chef, difficulty, duration, technique, ingredient, quantities, ratios, explanation, access_level, status)
                VALUES (?, ?, ?, '60 min', 'emulsificare', 'ingredient principal', 'cantitati introduse de partener', 'raport introdus de partener', ?, 2, 'pending')
            """, (title, user["username"], difficulty, description or "Explicatie adaugata de bucatarul partener."))
        conn.commit()
        conn.close()
        self.partner_upload(user, "Continut trimis spre verificare admin.")

    def admin(self, user, message):
        if not require_user(self, user):
            return
        if user["account_type"] != "admin":
            self.send_html(render_page("admin.html", {"pending": "<p>Pagina este doar pentru admin.</p>"}, user=user))
            return
        conn = db_connect()
        recipes = conn.execute("SELECT id, title, chef FROM recipes WHERE status='pending'").fetchall()
        courses = conn.execute("SELECT id, title, chef FROM masterclasses WHERE status='pending'").fetchall()
        conn.close()
        html = ""
        for r in recipes:
            html += self.pending_form("recipe", r["id"], r["title"], r["chef"])
        for c in courses:
            html += self.pending_form("masterclass", c["id"], c["title"], c["chef"])
        if not html:
            html = "<p>Nu exista continut pending.</p>"
        self.send_html(render_page("admin.html", {"pending": html}, user=user, message=message))

    def pending_form(self, kind, item_id, title, chef):
        return f"""
        <div class="card">
            <h3>{html_escape(title)}</h3>
            <p><b>Tip:</b> {kind} | <b>Bucatar:</b> {html_escape(chef)}</p>
            <form method="post" action="/admin" class="inline-form">
                <input type="hidden" name="kind" value="{kind}">
                <input type="hidden" name="id" value="{item_id}">
                <button name="action" value="approve">Aproba</button>
                <button name="action" value="reject">Respinge</button>
            </form>
        </div>
        """

    def process_admin(self, user, data):
        if not require_user(self, user):
            return
        if user["account_type"] != "admin":
            self.admin(user, "Nu ai acces admin.")
            return
        kind = data.get("kind", [""])[0]
        item_id = data.get("id", [""])[0]
        action = data.get("action", [""])[0]
        table = "recipes" if kind == "recipe" else "masterclasses"
        status = "approved" if action == "approve" else "rejected"
        conn = db_connect()
        conn.execute(f"UPDATE {table} SET status=? WHERE id=?", (status, item_id))
        conn.commit()
        conn.close()
        self.admin(user, "Continut actualizat.")


def run():
    init_db()
    server = HTTPServer(("localhost", 8000), HomeChefHandler)
    print("HomeChef ruleaza la http://localhost:8000")
    server.serve_forever()


if __name__ == "__main__":
    run()
