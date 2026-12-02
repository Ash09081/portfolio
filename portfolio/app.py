import os, sqlite3, uuid, hmac, json
from datetime import datetime
from functools import wraps
from flask import (Flask, render_template, request, redirect, url_for,
                   session, flash, g, abort)
from werkzeug.utils import secure_filename
from urllib.parse import urlsplit

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret")
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")
BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "portfolio.db")
UPLOADS = os.path.join(BASE, "static", "uploads")
ALLOWED = {"png", "jpg", "jpeg", "pdf"}
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

# table -> (text fields, file column)
T = {"projects": (["title", "description", "tools", "website_url"], "image"),
     "certificates": (["title", "issuer", "date_received"], "file")}

SOCIAL_LINKS = [
    {"name": "GitHub", "url": "https://github.com/Ash09081"},
    {"name": "Instagram", "url": "https://www.instagram.com/ashhh._.ash/?hl=en"},
    {"name": "Facebook", "url": "https://www.facebook.com/ashley.reyes.896294"},
]

RESUME = {
    "name": "Ashley T. Reyes",
    "role": "Information Technology Student",
    "location": "Silang, Cavite",
    "email": "reyesash27@gmail.com",
    "phone": "+63 9360544909",
    "summary": (
        "Information Technology student with foundational experience in "
        "computer operations, troubleshooting, graphic design, and software "
        "applications. A careful, dependable learner seeking opportunities to "
        "grow through hands-on work and collaborative projects."
    ),
    "education": [
        ("2024 – Present", "College", "Far Eastern University – Cavite"),
        ("2022 – 2024", "Senior High School", "Far Eastern University – Cavite"),
        ("2018 – 2022", "Junior High School", "Living Lamp Academy"),
        ("2012 – 2018", "Elementary", "Living Lamp Academy"),
    ],
    "experience": [
        {
            "title": "Order Verification Clerk",
            "type": "Part-time / Informal Experience",
            "points": [
                "Reviewed receipts and matched customer orders with prepared items.",
                "Checked item details and quantities for accuracy before release.",
                "Followed established procedures with care and attention to detail.",
            ],
        },
        {
            "title": "Online Community Administrator",
            "type": "Freelance / Paid Experience",
            "points": [
                "Managed and moderated an online Discord community.",
                "Posted content and responded to inquiries through a community Facebook page.",
                "Screened applicants and helped maintain community guidelines.",
            ],
        },
    ],
    "technical_skills": [
        "HTML, CSS, C#",
        "Computer troubleshooting and maintenance",
        "Microsoft Word, Excel, and PowerPoint",
        "Basic graphic design",
        "Social media and online community management",
    ],
    "soft_skills": [
        "Communication and teamwork",
        "Attention to detail",
        "Time management",
        "Adaptability",
        "Responsibility and reliability",
    ],
    "achievements": [
        "Champion and runner-up placements in local Mobile Legends tournaments.",
        "Recognized as Best Gold Lane player at a Mobile Legends tournament.",
        "Champion of the HCE Valorant Tournament, 2022.",
        "Completed work immersion at FEU Cavite and SBCOM Information Technology Solutions.",
    ],
}

PAGE_DEFAULTS = {
    "home": {
        "eyebrow": "WELCOME TO MY PORTFOLIO",
        "name": "Ashley T. Reyes",
        "headline": "A curious mind building for tomorrow.",
        "intro": "I'm an IT student passionate about technology, learning new skills, and exploring the world of software development.",
        "button_text": "A little about me",
    },
    "about": {
        "intro": "Hi! I'm Ashley T. Reyes, an IT student passionate about technology and learning new skills.",
        "career_goals": "Become a skilled IT professional, Improve my programming skills, Create user-friendly apps and websites, Gain experience through real IT projects, Continuously learn new technologies, Build a successful career in the IT industry",
        "education": "2012 – 2018 | Elementary | Living Lamp Academy\n2018 – 2022 | Junior High | Living Lamp Academy\n2022 – 2024 | Senior High | FEU Cavite\n2024 – Present | College | FEU Cavite",
        "interests": "Software Development, Web Design, UI/UX Design, Online Gaming, Exploring New Technologies, Learning New Languages, Computer Hardware",
    },
    "skills": {
        "intro": "Tools, languages and strengths I use to bring ideas to life.",
        "groups": [
            {"title": "Software & Tools", "items": "VS Code, Visual Studio, Figma, Canva, GitHub"},
            {"title": "Programming & Web", "items": "HTML, CSS, JavaScript, Python, Java, SQL"},
            {"title": "Soft Skills", "items": "Communication, Teamwork, Problem Solving, Time Management, Adaptability, Creativity"},
        ],
    },
    "contact": {
        "title": "Get In Touch",
        "intro": "Have a project or opportunity in mind? Let's talk.",
        "email": "reyesash27@gmail.com",
        "location": "Silang, Cavite",
        "phone": "+63 9360544909",
        "github_url": SOCIAL_LINKS[0]["url"],
        "instagram_url": SOCIAL_LINKS[1]["url"],
        "facebook_url": SOCIAL_LINKS[2]["url"],
    },
}

CONTACT_SOCIAL_FIELDS = ("github_url", "instagram_url", "facebook_url")

SCHEMA = """
CREATE TABLE IF NOT EXISTS projects(id INTEGER PRIMARY KEY, title TEXT, description TEXT, tools TEXT, image TEXT, website_url TEXT);
CREATE TABLE IF NOT EXISTS certificates(id INTEGER PRIMARY KEY, title TEXT, issuer TEXT, date_received TEXT, file TEXT);
CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY, name TEXT, email TEXT, message TEXT, is_read INTEGER DEFAULT 0, created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS page_settings(key TEXT PRIMARY KEY, value TEXT);
"""

def ensure_project_website_column(connection):
    columns = {row[1] for row in connection.execute("PRAGMA table_info(projects)")}
    if "website_url" not in columns:
        connection.execute("ALTER TABLE projects ADD COLUMN website_url TEXT")

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(_):
    d = g.pop("db", None)
    if d:
        d.close()

def init_db():
    os.makedirs(UPLOADS, exist_ok=True)
    c = sqlite3.connect(DB)
    c.executescript(SCHEMA)
    ensure_project_website_column(c)
    if not c.execute("SELECT 1 FROM projects").fetchone():
        c.executemany("INSERT INTO projects(title,description,tools) VALUES(?,?,?)", [
            ("Personal Portfolio Website", "UI/UX design of a responsive website.", "Figma, Canva"),
            ("Student Task Tracker App", "Proposed app that helps students organize deadlines and class tasks.", "Figma, HTML/CSS"),
            ("PC Build & Repair Guide", "Step-by-step guide on assembling and troubleshooting computer parts.", "Hardware, Canva")])
        c.executemany("INSERT INTO certificates(title,issuer,date_received) VALUES(?,?,?)", [
            ("Certificate of Completion", "FEU Cavite", ""),
            ("Dean's List Award", "FEU Cavite", ""),
            ("IT Seminar Participant", "FEU Cavite", "")])
    profile_image = "ashley-profile.jpg"
    resume_preview = "img/resume-preview.svg"
    if os.path.isfile(os.path.join(UPLOADS, profile_image)):
        c.executemany(
            "INSERT OR IGNORE INTO page_settings(key, value) VALUES(?, ?)",
            [("home_image", profile_image), ("about_image", profile_image)],
        )
    if not c.execute(
        "SELECT 1 FROM projects WHERE title='Online Resume Website'"
    ).fetchone():
        c.execute(
            "INSERT INTO projects(title, description, tools, image, website_url) "
            "VALUES(?, ?, ?, ?, ?)",
            (
                "Online Resume Website",
                "A responsive online resume presenting my background, experience, "
                "skills, and achievements with a print-ready resume view.",
                "HTML, CSS",
                resume_preview,
                "/resume",
            ),
        )
    if os.path.isfile(os.path.join(BASE, "static", resume_preview)):
        c.execute(
            "UPDATE projects SET image=? WHERE title='Online Resume Website' "
            "AND (image IS NULL OR image=?)",
            (resume_preview, profile_image),
        )
    c.commit(); c.close()

def save_file(field, allowed=ALLOWED):
    f = request.files.get(field)
    if not f or not f.filename:
        return None
    ext = f.filename.rsplit(".", 1)[-1].lower()
    if ext not in allowed:
        flash(
            "Only PNG and JPG image files are allowed."
            if allowed == {"png", "jpg", "jpeg"}
            else "Only PNG, JPG or PDF files are allowed.",
            "error",
        )
        return None
    name = f"{uuid.uuid4().hex}_{secure_filename(f.filename)}"
    f.save(os.path.join(UPLOADS, name))
    return name

def get_page_settings():
    return {row["key"]: row["value"] for row in db().execute(
        "SELECT key, value FROM page_settings"
    ).fetchall()}

def get_page_content(page):
    stored = get_page_settings().get(page + "_content")
    if not stored:
        content = PAGE_DEFAULTS[page].copy()
        if page == "skills":
            content["groups"] = [group.copy() for group in content["groups"]]
        return content
    try:
        stored_content = json.loads(stored)
    except (TypeError, ValueError):
        app.logger.exception("Unable to read saved %s page content", page)
        content = PAGE_DEFAULTS[page].copy()
        if page == "skills":
            content["groups"] = [group.copy() for group in content["groups"]]
        return content
    content = {**PAGE_DEFAULTS[page], **stored_content}
    if page == "skills":
        saved_groups = stored_content.get("groups")
        if isinstance(saved_groups, list):
            content["groups"] = [
                {"title": str(group.get("title", "")), "items": str(group.get("items", ""))}
                for group in saved_groups
                if isinstance(group, dict)
            ]
        elif any(key.startswith("group") for key in stored_content):
            legacy_groups = []
            index = 1
            while (f"group{index}_title" in stored_content
                   or f"group{index}_items" in stored_content):
                title = stored_content.get(f"group{index}_title", "")
                items = stored_content.get(f"group{index}_items", "")
                if title or items:
                    legacy_groups.append({"title": title, "items": items})
                index += 1
            content["groups"] = legacy_groups
        else:
            content["groups"] = [group.copy() for group in PAGE_DEFAULTS["skills"]["groups"]]
    return content

def get_contact_social_links():
    content = get_page_content("contact")
    return [
        {"name": link["name"], "url": content[field]}
        for link, field in zip(SOCIAL_LINKS, CONTACT_SOCIAL_FIELDS)
        if content.get(field)
    ]

def save_page_content(page):
    if page == "skills":
        content = {
            "intro": request.form.get("intro", "").strip(),
            "groups": [
                {"title": title.strip(), "items": items.strip()}
                for title, items in zip(
                    request.form.getlist("skill_group_title"),
                    request.form.getlist("skill_group_items"),
                )
            ],
        }
    else:
        content = {field: request.form.get(field, "").strip()
                   for field in PAGE_DEFAULTS[page]}
    db().execute(
        "INSERT INTO page_settings(key, value) VALUES(?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (page + "_content", json.dumps(content)),
    )
    image_field = page + "_image" if page in {"home", "about"} else None
    image_saved = save_page_setting(page + "_image", image_field) if image_field else False
    db().commit()
    return image_saved

def save_page_setting(key, field):
    image = save_file(field, {"png", "jpg", "jpeg"})
    if not image:
        return False
    old = db().execute("SELECT value FROM page_settings WHERE key=?", (key,)).fetchone()
    db().execute(
        "INSERT INTO page_settings(key, value) VALUES(?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (key, image),
    )
    if old and old["value"] and not old["value"].startswith("img/"):
        try:
            os.remove(os.path.join(UPLOADS, old["value"]))
        except OSError:
            pass
    return True

def login_required(fn):
    @wraps(fn)
    def w(*a, **k):
        if not session.get("admin"):
            return redirect(url_for("login"))
        return fn(*a, **k)
    return w

@app.template_filter("tags")
def tags(s):
    return [x.strip() for x in (s or "").split(",") if x.strip()]

@app.template_filter("csv_items")
def csv_items(value):
    return [item.strip() for item in (value or "").split(",") if item.strip()]

@app.template_filter("education_rows")
def education_rows(value):
    rows = []
    for line in (value or "").splitlines():
        parts = [part.strip() for part in line.split("|")]
        if any(parts):
            rows.append((parts + ["", "", ""])[:3])
    return rows

@app.context_processor
def inject_footer_context():
    return {"social_links": get_contact_social_links(), "current_year": datetime.now().year}

# ---------- public pages ----------
@app.route("/")
def home():
    settings = get_page_settings()
    return render_template("home.html", home_image=settings.get("home_image"),
                           content=get_page_content("home"),
                           social_links=get_contact_social_links())

@app.route("/about")
def about():
    settings = get_page_settings()
    return render_template("about.html", about_image=settings.get("about_image"),
                           content=get_page_content("about"))

@app.route("/skills")
def skills():
    return render_template("skills.html", content=get_page_content("skills"))

@app.route("/resume")
def resume():
    return render_template(
        "resume.html", resume=RESUME, social_links=get_contact_social_links()
    )

@app.route("/portfolio")
def portfolio():
    return render_template("portfolio.html",
        projects=db().execute("SELECT * FROM projects ORDER BY id DESC").fetchall(),
        certs=db().execute("SELECT * FROM certificates ORDER BY id DESC").fetchall())

@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        n, e, m = (request.form.get(k, "").strip() for k in ("name", "email", "message"))
        if n and e and m:
            db().execute("INSERT INTO messages(name,email,message) VALUES(?,?,?)", (n, e, m))
            db().commit()
            flash("Thanks! Your message has been sent.", "success")
        else:
            flash("Please fill in every field.", "error")
        return redirect(url_for("contact"))
    return render_template(
        "contact.html",
        content=get_page_content("contact"),
        social_links=get_contact_social_links(),
    )

# ---------- admin ----------
@app.route("/admin/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if (hmac.compare_digest(username, ADMIN_USERNAME)
                and hmac.compare_digest(password, ADMIN_PASSWORD)):
            session["admin"] = True
            return redirect(url_for("admin"))
        flash("Invalid username or password.", "error")
    return render_template("admin_login.html")

@app.route("/admin/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

@app.route("/admin")
@login_required
def admin():
    return render_template("admin.html",
        projects_count=db().execute("SELECT COUNT(*) FROM projects").fetchone()[0],
        certs_count=db().execute("SELECT COUNT(*) FROM certificates").fetchone()[0],
        new_msgs=db().execute("SELECT COUNT(*) FROM messages WHERE is_read=0").fetchone()[0],
        site_name=get_page_content("home")["name"])

@app.route("/admin/<section>")
@login_required
def admin_section(section):
    sections = {"home", "about", "skills", "contact", "projects", "certificates", "messages"}
    if section not in sections:
        abort(404)
    if section in PAGE_DEFAULTS:
        settings = get_page_settings()
        return render_template(
            "admin_page.html", section=section,
            content=get_page_content(section), page_settings=settings,
            new_msgs=db().execute("SELECT COUNT(*) FROM messages WHERE is_read=0").fetchone()[0],
        )
    context = {
        "section": section,
        "new_msgs": db().execute("SELECT COUNT(*) FROM messages WHERE is_read=0").fetchone()[0],
    }
    if section == "projects":
        edit_id = request.args.get("edit")
        context.update(
            items=db().execute("SELECT * FROM projects ORDER BY id DESC").fetchall(),
            item=db().execute("SELECT * FROM projects WHERE id=?", (edit_id,)).fetchone() if edit_id else None,
        )
    elif section == "certificates":
        edit_id = request.args.get("edit")
        context.update(
            items=db().execute("SELECT * FROM certificates ORDER BY id DESC").fetchall(),
            item=db().execute("SELECT * FROM certificates WHERE id=?", (edit_id,)).fetchone() if edit_id else None,
        )
    else:
        context.update(
            items=db().execute("SELECT * FROM messages ORDER BY id DESC").fetchall(),
        )
    return render_template("admin_manage.html", **context)

@app.post("/admin/<section>/save-content")
@login_required
def save_content(section):
    if section not in PAGE_DEFAULTS:
        abort(404)
    if section == "skills":
        titles = request.form.getlist("skill_group_title")
        items = request.form.getlist("skill_group_items")
        if (not titles or len(titles) != len(items)
                or any(not title.strip() or not any(
                    skill.strip() for skill in group_items.split(",")
                ) for title, group_items in zip(titles, items))):
            flash("Each skills group needs a title and at least one skill.", "error")
            return redirect(url_for("admin_section", section=section))
    elif section == "contact":
        required_fields = ("title", "intro", "email")
        if any(not request.form.get(field, "").strip() for field in required_fields):
            flash("Contact page title, introduction, and email are required.", "error")
            return redirect(url_for("admin_section", section=section))
        for field in CONTACT_SOCIAL_FIELDS:
            value = request.form.get(field, "").strip()
            if not value:
                continue
            try:
                parsed_url = urlsplit(value)
                if (parsed_url.scheme not in {"http", "https"} or not parsed_url.hostname
                        or parsed_url.username or parsed_url.password):
                    raise ValueError
                parsed_url.port
            except ValueError:
                flash("Social links must be valid http:// or https:// URLs.", "error")
                return redirect(url_for("admin_section", section=section))
    save_page_content(section)
    flash(section.capitalize() + " page saved.", "success")
    return redirect(url_for("admin_section", section=section))

@app.post("/admin/<t>/save")
@login_required
def save(t):
    if t not in T: abort(404)
    if t == "projects":
        ensure_project_website_column(db())
    fields, filecol = T[t]
    vals = [request.form.get(f, "").strip() for f in fields]
    if t == "projects":
        vals[-1] = vals[-1] or None
    if t == "projects" and vals[-1]:
        try:
            parsed_url = urlsplit(vals[-1])
            if vals[-1].startswith("/"):
                if vals[-1].startswith("//") or "\\" in vals[-1] or parsed_url.netloc:
                    raise ValueError
            else:
                if (parsed_url.scheme not in {"http", "https"} or not parsed_url.hostname
                        or parsed_url.username or parsed_url.password):
                    raise ValueError
                parsed_url.port
        except ValueError:
            flash(
                "Enter a valid http:// or https:// website URL, or a safe local path such as /resume.",
                "error",
            )
            return redirect(url_for("admin_section", section=t))
    f, i = save_file(filecol), request.form.get("id")
    if i:
        sets, params = ", ".join(f"{k}=?" for k in fields), vals
        if f:
            sets += f", {filecol}=?"; params = params + [f]
        db().execute(f"UPDATE {t} SET {sets} WHERE id=?", params + [i])
    else:
        cols = fields + [filecol]
        db().execute(f"INSERT INTO {t}({','.join(cols)}) VALUES({','.join('?' * len(cols))})", vals + [f])
    db().commit()
    flash("Saved!", "success")
    return redirect(url_for("admin_section", section=t))

@app.post("/admin/<t>/<int:i>/delete")
@login_required
def delete(t, i):
    if t not in (*T, "messages"): abort(404)
    row = db().execute(f"SELECT * FROM {t} WHERE id=?", (i,)).fetchone()
    if row and t in T and row[T[t][1]]:
        try: os.remove(os.path.join(UPLOADS, row[T[t][1]]))
        except OSError: pass
    db().execute(f"DELETE FROM {t} WHERE id=?", (i,))
    db().commit()
    flash("Deleted.", "success")
    return redirect(url_for("admin_section", section=t))

@app.post("/admin/messages/read")
@login_required
def read_all():
    db().execute("UPDATE messages SET is_read=1"); db().commit()
    return redirect(url_for("admin_section", section="messages"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
