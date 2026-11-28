from flask import (
    Flask, render_template, request, jsonify,
    send_file, redirect, url_for, flash, session
)
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer,
    Table, TableStyle
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from xml.sax.saxutils import escape
from docx import Document
from docx.shared import Inches, Pt
import requests
import re
import os


# =====================================================
# APPLICATION CONFIGURATION
# =====================================================

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "citenexa-development-key-change-before-deployment"
)

database_url = os.environ.get("DATABASE_URL")

if database_url:
    database_url = database_url.replace(
        "postgres://", "postgresql+psycopg://", 1
    )
    database_url = database_url.replace(
        "postgresql://", "postgresql+psycopg://", 1
    )

app.config["SQLALCHEMY_DATABASE_URI"] = database_url or "sqlite:///citenexa.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=30)

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

app.config["SESSION_COOKIE_SECURE"] = (
    os.environ.get("FLASK_ENV") == "production"
)

db = SQLAlchemy(app)


# =====================================================
# DATABASE MODELS
# =====================================================

class User(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    username = db.Column(
        db.String(80),
        unique=True,
        nullable=False
    )

    email = db.Column(
        db.String(120),
        unique=True,
        nullable=False
    )

    password_hash = db.Column(
        db.String(255),
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )


class Reference(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=True
    )

    source_type = db.Column(db.String(50))
    citation_style = db.Column(db.String(20))
    author = db.Column(db.String(200))
    title = db.Column(db.String(300))
    citation = db.Column(db.Text)

    publication_year = db.Column(db.String(20), default="")
    publisher = db.Column(db.String(200), default="")
    doi = db.Column(db.String(200), default="")
    url = db.Column(db.Text, default="")
    journal = db.Column(db.String(300), default="")
    volume = db.Column(db.String(50), default="")
    issue = db.Column(db.String(50), default="")
    pages = db.Column(db.String(50), default="")

    notes = db.Column(db.Text, default="")

    is_favorite = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )


# =====================================================
# LOGIN REQUIRED DECORATOR
# =====================================================

def login_required(function):

    @wraps(function)
    def decorated_function(*args, **kwargs):

        user_id = session.get("user_id")

        if not user_id or not db.session.get(User, user_id):

            session.clear()

            flash(
                "Please log in to access CiteNexa.",
                "error"
            )

            return redirect(url_for("login"))

        return function(*args, **kwargs)

    return decorated_function


# =====================================================
# HELPER: CURRENT USER'S REFERENCES
# =====================================================

def current_user_references():

    return Reference.query.filter_by(
        user_id=session["user_id"]
    )


# =====================================================
# BIBTEX PARSER
# =====================================================

def parse_bibtex(content):

    references = []

    entries = re.findall(
        r"@(\w+)\s*\{\s*([^,]+)\s*,(.*?)(?=\n\s*@|\Z)",
        content,
        re.DOTALL
    )

    for entry_type, citation_key, fields_text in entries:

        fields = {}

        field_pattern = (
            r'(\w+)\s*=\s*'
            r'(\{(?:[^{}]|\{[^{}]*\})*\}|"[^"]*"|\d+)'
        )

        for match in re.finditer(
            field_pattern,
            fields_text,
            re.DOTALL
        ):

            key = match.group(1).lower()
            value = match.group(2).strip()
            value = value.strip("{}\"").strip()

            fields[key] = value

        title = fields.get("title", "")
        author = fields.get("author", "")
        year = fields.get("year", "")

        if not title:
            continue

        if entry_type.lower() == "book":
            source_type = "book"

        elif entry_type.lower() in ["article", "article-journal"]:
            source_type = "journal"

        elif entry_type.lower() == "inproceedings":
            source_type = "conference"

        else:
            source_type = "website"

        citation = f"{author or 'Unknown'}, \"{title}\""

        if year:
            citation += f", {year}"

        references.append({
            "source_type": source_type,
            "citation_style": "IEEE",
            "author": author or "Unknown",
            "title": title,
            "citation": citation,
            "publication_year": year,
            "publisher": fields.get("publisher", ""),
            "doi": fields.get("doi", ""),
            "url": fields.get("url", ""),
            "journal": fields.get("journal", ""),
            "volume": fields.get("volume", ""),
            "issue": fields.get("number", ""),
            "pages": fields.get("pages", "")
        })

    return references


# =====================================================
# RIS PARSER
# =====================================================

def parse_ris(content):

    references = []

    entries = re.split(r'\nER\s*-\s*', content)

    for entry in entries:

        if not entry.strip():
            continue

        fields = {}

        for line in entry.splitlines():

            match = re.match(
                r'([A-Z0-9]{2})\s*-\s*(.*)',
                line
            )

            if match:

                key = match.group(1)
                value = match.group(2).strip()

                fields.setdefault(key, []).append(value)

        title = fields.get("TI", []) or fields.get("T1", [])

        if not title:
            continue

        authors = fields.get("AU", []) or fields.get("A1", [])

        author = "; ".join(authors) if authors else "Unknown"

        year = fields.get("PY", []) or fields.get("Y1", [])

        year_text = year[0][:4] if year else ""

        source_code = fields.get("TY", ["GEN"])[0].upper()

        if source_code in ["BOOK", "CHAP"]:
            source_type = "book"

        elif source_code in ["JOUR", "JFULL"]:
            source_type = "journal"

        elif source_code in ["CONF", "CPAPER"]:
            source_type = "conference"

        else:
            source_type = "website"

        citation = f"{author}, \"{title[0]}\""

        if year_text:
            citation += f", {year_text}"

        references.append({
            "source_type": source_type,
            "citation_style": "IEEE",
            "author": author,
            "title": title[0],
            "citation": citation,
            "publication_year": year_text,
            "publisher": fields.get("PB", [""])[0],
            "doi": fields.get("DO", [""])[0],
            "url": fields.get("UR", [""])[0],
            "journal": fields.get("JO", fields.get("JF", [""]))[0],
            "volume": fields.get("VL", [""])[0],
            "issue": fields.get("IS", [""])[0],
            "pages": fields.get("SP", [""])[0]
        })

    return references


# =====================================================
# USER REGISTRATION
# =====================================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not username or not email or not password:
            flash("All fields are required.", "error")
            return redirect(url_for("register"))

        if len(username) > 80 or len(email) > 120:
            flash("Username or email is too long.", "error")
            return redirect(url_for("register"))

        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
            flash("Please enter a valid email address.", "error")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash(
                "Password must contain at least 8 characters.",
                "error"
            )
            return redirect(url_for("register"))

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return redirect(url_for("register"))

        existing_user = User.query.filter(
            db.or_(
                db.func.lower(User.username) == username.lower(),
                db.func.lower(User.email) == email
            )
        ).first()

        if existing_user:
            flash(
                "Username or email already exists.",
                "error"
            )
            return redirect(url_for("register"))

        user = User(
            username=username,
            email=email,
            password_hash=generate_password_hash(password)
        )

        try:

            db.session.add(user)
            db.session.flush()

            # Assign existing unowned references to
            # the first registered user.

            Reference.query.filter_by(
                user_id=None
            ).update({
                "user_id": user.id
            })

            db.session.commit()

        except Exception:

            db.session.rollback()

            app.logger.exception("Registration failed")

            flash(
                "Unable to complete registration.",
                "error"
            )

            return redirect(url_for("register"))

        flash(
            "Registration successful! Please log in.",
            "success"
        )

        return redirect(url_for("login"))

    return render_template("register.html")


# =====================================================
# USER LOGIN
# =====================================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username_or_email = request.form.get(
            "username", ""
        ).strip()

        password = request.form.get("password", "")

        remember = request.form.get("remember") == "on"

        if not username_or_email or not password:

            flash(
                "Please enter your username and password.",
                "error"
            )

            return redirect(url_for("login"))

        user = User.query.filter(
            db.or_(
                db.func.lower(User.username) == username_or_email.lower(),
                db.func.lower(User.email) == username_or_email.lower()
            )
        ).first()

        if not user or not check_password_hash(
            user.password_hash,
            password
        ):

            flash(
                "Invalid username or password.",
                "error"
            )

            return redirect(url_for("login"))

        session.clear()

        session["user_id"] = user.id
        session["username"] = user.username

        session.permanent = remember

        flash(
            "Welcome back, " + user.username + "!",
            "success"
        )

        return redirect(url_for("home"))

    return render_template("login.html")


# =====================================================
# USER LOGOUT
# =====================================================

@app.route("/logout")
def logout():

    session.clear()

    flash(
        "You have been logged out successfully.",
        "success"
    )

    return redirect(url_for("login"))

# =====================================================
# USER SETTINGS
# =====================================================

@app.route("/settings", methods=["GET", "POST"])
@login_required
def settings():

    user = db.session.get(User, session["user_id"])

    if not user:
        session.clear()
        flash("Please log in again.", "error")
        return redirect(url_for("login"))

    if request.method == "POST":

        current_password = request.form.get(
            "current_password", ""
        )

        new_password = request.form.get(
            "new_password", ""
        )

        confirm_password = request.form.get(
            "confirm_password", ""
        )

        # Verify current password
        if not check_password_hash(
            user.password_hash,
            current_password
        ):
            flash(
                "Your current password is incorrect.",
                "error"
            )
            return redirect(url_for("settings"))

        # Validate new password
        if len(new_password) < 8:
            flash(
                "New password must contain at least 8 characters.",
                "error"
            )
            return redirect(url_for("settings"))

        # Check password confirmation
        if new_password != confirm_password:
            flash(
                "New password and confirmation do not match.",
                "error"
            )
            return redirect(url_for("settings"))

        # Prevent reusing the same password
        if check_password_hash(
            user.password_hash,
            new_password
        ):
            flash(
                "Your new password must be different from your current password.",
                "error"
            )
            return redirect(url_for("settings"))

        try:

            user.password_hash = generate_password_hash(
                new_password
            )

            db.session.commit()

            flash(
                "Your password has been updated successfully!",
                "success"
            )

        except Exception:

            db.session.rollback()

            app.logger.exception(
                "Password update failed"
            )

            flash(
                "Unable to update your password. Please try again.",
                "error"
            )

        return redirect(url_for("settings"))

    return render_template(
        "settings.html",
        user=user
    )

# =====================================================
# DASHBOARD
# =====================================================

@app.route("/")
@login_required
def home():

    user_id = session["user_id"]

    total_references = current_user_references().count()

    recent_references = current_user_references().order_by(
        Reference.created_at.desc()
    ).limit(5).all()

    citation_styles = db.session.query(
        Reference.citation_style
    ).filter(
        Reference.user_id == user_id
    ).distinct().count()

    style_results = db.session.query(
        Reference.citation_style,
        db.func.count(Reference.id)
    ).filter(
        Reference.user_id == user_id
    ).group_by(
        Reference.citation_style
    ).all()

    style_stats = dict(style_results)

    source_results = db.session.query(
        Reference.source_type,
        db.func.count(Reference.id)
    ).filter(
        Reference.user_id == user_id
    ).group_by(
        Reference.source_type
    ).all()

    source_stats = dict(source_results)

    return render_template(
        "index.html",
        total_references=total_references,
        citations_generated=total_references,
        citation_styles=citation_styles,
        recent_references=recent_references,
        style_stats=style_stats,
        source_stats=source_stats
    )


# =====================================================
# GENERATE CITATION
# =====================================================

@app.route("/generate")
@login_required
def generate():

    return render_template("generate.html")


# =====================================================
# SAVE REFERENCE
# =====================================================

@app.route("/api/references", methods=["POST"])
@login_required
def save_reference():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "message": "Invalid request data."
        }), 400

    required_fields = [
        "source_type",
        "citation_style",
        "author",
        "title",
        "citation"
    ]

    for field in required_fields:

        if not str(data.get(field) or "").strip():

            return jsonify({
                "message": f"{field.replace('_', ' ').title()} is required."
            }), 400

    source_type = str(data["source_type"]).strip().lower()
    author = str(data["author"]).strip()
    title = str(data["title"]).strip()
    citation_style = str(data["citation_style"]).strip()

    allowed_sources = [
        "book",
        "journal",
        "website",
        "conference"
    ]

    if source_type not in allowed_sources:
        return jsonify({
            "message": "Invalid source type."
        }), 400

    if len(title) > 300 or len(author) > 200:
        return jsonify({
            "message": "Title or author exceeds the allowed length."
        }), 400

    user_id = session["user_id"]

    existing_reference = Reference.query.filter(
        Reference.user_id == user_id,
        db.func.lower(Reference.title) == title.lower(),
        db.func.lower(Reference.author) == author.lower(),
        db.func.lower(Reference.source_type) == source_type
    ).first()

    if existing_reference:
        return jsonify({
            "message": "This reference already exists!"
        }), 409

    reference = Reference(
        user_id=user_id,
        source_type=source_type,
        citation_style=citation_style,
        author=author,
        title=title,
        citation=str(data["citation"]).strip(),
        publication_year=str(data.get("publication_year") or "").strip(),
        publisher=str(data.get("publisher") or "").strip(),
        doi=str(data.get("doi") or "").strip(),
        url=str(data.get("url") or "").strip(),
        journal=str(data.get("journal") or "").strip(),
        volume=str(data.get("volume") or "").strip(),
        issue=str(data.get("issue") or "").strip(),
        pages=str(data.get("pages") or "").strip()
    )

    db.session.add(reference)
    db.session.commit()

    return jsonify({
        "message": "Reference saved successfully!",
        "id": reference.id
    }), 201


# =====================================================
# MY REFERENCES
# =====================================================

@app.route("/references")
@login_required
def references():

    return render_template("references.html")


@app.route("/api/references", methods=["GET"])
@login_required
def get_references():

    references = current_user_references().order_by(
        Reference.created_at.desc()
    ).all()

    return jsonify([
        {
            "id": ref.id,
            "source_type": ref.source_type,
            "citation_style": ref.citation_style,
            "author": ref.author,
            "title": ref.title,
            "citation": ref.citation,
            "created_at": ref.created_at.isoformat(),

            "publication_year": ref.publication_year or "",
            "publisher": ref.publisher or "",
            "doi": ref.doi or "",
            "url": ref.url or "",
            "journal": ref.journal or "",
            "volume": ref.volume or "",
            "issue": ref.issue or "",
            "pages": ref.pages or "",

            "notes": ref.notes or "",
            "is_favorite": ref.is_favorite
        }
        for ref in references
    ])


# =====================================================
# DELETE REFERENCE
# =====================================================

@app.route("/api/references/<int:reference_id>", methods=["DELETE"])
@login_required
def delete_reference(reference_id):

    reference = current_user_references().filter_by(
        id=reference_id
    ).first()

    if not reference:
        return jsonify({
            "message": "Reference not found."
        }), 404

    db.session.delete(reference)
    db.session.commit()

    return jsonify({
        "message": "Reference deleted successfully!"
    })


# =====================================================
# UPDATE REFERENCE
# =====================================================

@app.route("/api/references/<int:reference_id>", methods=["PUT"])
@login_required
def update_reference(reference_id):

    reference = current_user_references().filter_by(
        id=reference_id
    ).first()

    if not reference:
        return jsonify({
            "message": "Reference not found."
        }), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "message": "Invalid request data."
        }), 400

    updated_title = str(
        data.get("title", reference.title) or ""
    ).strip()

    updated_author = str(
        data.get("author", reference.author) or ""
    ).strip()

    updated_source = str(
        data.get("source_type", reference.source_type) or ""
    ).strip().lower()

    if not updated_title or not updated_author:
        return jsonify({
            "message": "Title and author are required."
        }), 400

    if len(updated_title) > 300 or len(updated_author) > 200:
        return jsonify({
            "message": "Title or author exceeds the allowed length."
        }), 400

    allowed_sources = [
        "book",
        "journal",
        "website",
        "conference"
    ]

    if updated_source not in allowed_sources:
        return jsonify({
            "message": "Invalid source type."
        }), 400

    existing_reference = Reference.query.filter(
        Reference.user_id == session["user_id"],
        Reference.id != reference_id,
        db.func.lower(Reference.title) == updated_title.lower(),
        db.func.lower(Reference.author) == updated_author.lower(),
        db.func.lower(Reference.source_type) == updated_source
    ).first()

    if existing_reference:
        return jsonify({
            "message": "Another reference with these details already exists."
        }), 409

    reference.source_type = updated_source
    reference.title = updated_title
    reference.author = updated_author

    editable_fields = [
        "citation_style",
        "citation",
        "notes",
        "publication_year",
        "publisher",
        "doi",
        "url",
        "journal",
        "volume",
        "issue",
        "pages"
    ]

    for field in editable_fields:

        if field in data:
            setattr(reference, field, data[field] or "")

    if "is_favorite" in data:
        reference.is_favorite = bool(data["is_favorite"])

    db.session.commit()

    return jsonify({
        "message": "Reference updated successfully!"
    }), 200


# =====================================================
# IMPORT REFERENCES
# =====================================================

@app.route("/api/import-references", methods=["POST"])
@login_required
def import_references():

    if "file" not in request.files:
        return jsonify({
            "message": "Please select a file."
        }), 400

    file = request.files["file"]

    if not file.filename:
        return jsonify({
            "message": "No file selected."
        }), 400

    extension = file.filename.rsplit(".", 1)[-1].lower()

    if extension not in ["bib", "ris"]:
        return jsonify({
            "message": "Only BibTeX (.bib) and RIS (.ris) files are supported."
        }), 400

    try:

        file_content = file.read(5 * 1024 * 1024 + 1)

        if len(file_content) > 5 * 1024 * 1024:
            return jsonify({
                "message": "File size cannot exceed 5 MB."
            }), 400

        if not file_content.strip():
            return jsonify({
                "message": "The selected file is empty."
            }), 400

        content = file_content.decode("utf-8-sig")

        if extension == "bib":
            imported_references = parse_bibtex(content)
        else:
            imported_references = parse_ris(content)

        if not imported_references:
            return jsonify({
                "message": "No valid references found in the file."
            }), 400

        imported_count = 0
        skipped_count = 0

        user_id = session["user_id"]

        for item in imported_references:

            title = item["title"].strip()
            author = item["author"].strip()
            source_type = item["source_type"].lower()

            existing = Reference.query.filter(
                Reference.user_id == user_id,
                db.func.lower(Reference.title) == title.lower(),
                db.func.lower(Reference.author) == author.lower(),
                db.func.lower(Reference.source_type) == source_type
            ).first()

            if existing:
                skipped_count += 1
                continue

            reference = Reference(
                user_id=user_id,
                source_type=source_type,
                citation_style=item["citation_style"],
                author=author,
                title=title,
                citation=item["citation"],
                publication_year=item.get("publication_year", ""),
                publisher=item.get("publisher", ""),
                doi=item.get("doi", ""),
                url=item.get("url", ""),
                journal=item.get("journal", ""),
                volume=item.get("volume", ""),
                issue=item.get("issue", ""),
                pages=item.get("pages", "")
            )

            db.session.add(reference)
            imported_count += 1

        db.session.commit()

        return jsonify({
            "message": "Import completed successfully!",
            "imported": imported_count,
            "skipped": skipped_count
        }), 200

    except UnicodeDecodeError:

        db.session.rollback()

        return jsonify({
            "message": "Unable to read the file. Please use UTF-8 encoding."
        }), 400

    except Exception:

        db.session.rollback()

        app.logger.exception("Reference import failed")

        return jsonify({
            "message": "An unexpected error occurred while importing references."
        }), 500


# =====================================================
# PDF EXPORT
# =====================================================

@app.route("/export/pdf")
@login_required
def export_pdf():

    references = current_user_references().order_by(
        Reference.created_at.desc()
    ).all()

    buffer = BytesIO()

    navy = colors.HexColor("#14243A")
    teal = colors.HexColor("#13A89E")
    light_bg = colors.HexColor("#F3F7FA")
    text_color = colors.HexColor("#344054")
    muted = colors.HexColor("#718096")
    border = colors.HexColor("#DCE5EC")

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=45,
        leftMargin=45,
        topMargin=65,
        bottomMargin=55
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "CiteNexaTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=25,
        leading=30,
        textColor=navy,
        alignment=TA_CENTER,
        spaceAfter=8
    )

    subtitle_style = ParagraphStyle(
        "CiteNexaSubtitle",
        parent=styles["Normal"],
        fontSize=10,
        leading=15,
        textColor=muted,
        alignment=TA_CENTER
    )

    section_style = ParagraphStyle(
        "ReferenceHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=18,
        textColor=navy,
        spaceAfter=9
    )

    metadata_style = ParagraphStyle(
        "Metadata",
        parent=styles["Normal"],
        fontSize=9,
        leading=14,
        textColor=text_color,
        wordWrap="CJK"
    )

    citation_style = ParagraphStyle(
        "Citation",
        parent=styles["Normal"],
        fontSize=9,
        leading=14,
        textColor=navy,
        leftIndent=5,
        rightIndent=5,
        wordWrap="CJK"
    )

    small_style = ParagraphStyle(
        "Small",
        parent=styles["Normal"],
        fontSize=8,
        leading=11,
        textColor=muted
    )

    content = []

    content.append(Spacer(1, 0.2 * inch))

    content.append(Paragraph(
        "CiteNexa",
        title_style
    ))

    content.append(Paragraph(
        "RESEARCH REFERENCE COLLECTION",
        subtitle_style
    ))

    content.append(Spacer(1, 0.12 * inch))

    content.append(Table(
        [[""]],
        colWidths=[7.1 * inch],
        rowHeights=[3],
        style=TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), teal)
        ])
    ))

    content.append(Spacer(1, 0.25 * inch))

    generated_date = datetime.now().strftime("%d %B %Y")

    summary_data = [[
        Paragraph(
            f"<b>{len(references)}</b><br/>"
            "<font size='8'>TOTAL REFERENCES</font>",
            ParagraphStyle(
                "Summary",
                alignment=TA_CENTER,
                fontSize=17,
                leading=22,
                textColor=navy
            )
        ),
        Paragraph(
            f"<b>{generated_date}</b><br/>"
            "<font size='8'>GENERATED ON</font>",
            ParagraphStyle(
                "SummaryDate",
                alignment=TA_CENTER,
                fontSize=12,
                leading=22,
                textColor=navy
            )
        )
    ]]

    summary_table = Table(
        summary_data,
        colWidths=[3.55 * inch, 3.55 * inch],
        rowHeights=[0.65 * inch]
    )

    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), light_bg),
        ("BOX", (0, 0), (-1, -1), 0.6, border),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, border),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8)
    ]))

    content.append(summary_table)
    content.append(Spacer(1, 0.3 * inch))

    content.append(Paragraph(
        "Your Saved References",
        section_style
    ))

    if not references:

        content.append(Paragraph(
            "No references are currently available in your collection.",
            metadata_style
        ))

    for index, ref in enumerate(references, start=1):

        card_content = []

        card_content.append(Paragraph(
            f"{index:02d}. {escape(ref.title or 'Untitled Reference')}",
            section_style
        ))

        metadata = [
            ("Author", ref.author),
            ("Source Type", ref.source_type),
            ("Citation Style", ref.citation_style),
            ("Publication Year", ref.publication_year),
            ("Publisher", ref.publisher),
            ("Journal / Conference", ref.journal),
            ("Volume", ref.volume),
            ("Issue", ref.issue),
            ("Pages", ref.pages),
            ("DOI", ref.doi),
            ("URL", ref.url)
        ]

        metadata_rows = []

        for label, value in metadata:

            if value:

                metadata_rows.append([
                    Paragraph(
                        f"<b>{label}</b>",
                        metadata_style
                    ),
                    Paragraph(
                        escape(str(value)),
                        metadata_style
                    )
                ])

        if metadata_rows:

            metadata_table = Table(
                metadata_rows,
                colWidths=[1.55 * inch, 5.25 * inch]
            )

            metadata_table.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("LINEBELOW", (0, 0), (-1, -2), 0.3, border)
            ]))

            card_content.append(metadata_table)

        card_content.append(Spacer(1, 0.12 * inch))

        card_content.append(Paragraph(
            "<b>GENERATED CITATION</b>",
            small_style
        ))

        citation_table = Table(
            [[Paragraph(
                escape(ref.citation or "No citation available."),
                citation_style
            )]],
            colWidths=[6.75 * inch]
        )

        citation_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), light_bg),
            ("BOX", (0, 0), (-1, -1), 0.5, border),
            ("LEFTPADDING", (0, 0), (-1, -1), 9),
            ("RIGHTPADDING", (0, 0), (-1, -1), 9),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8)
        ]))

        card_content.append(citation_table)
        card_content.append(Spacer(1, 0.22 * inch))

        card = Table(
            [[card_content]],
            colWidths=[7.0 * inch]
        )

        card.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.white),
            ("BOX", (0, 0), (-1, -1), 0.7, border),
            ("LEFTPADDING", (0, 0), (-1, -1), 12),
            ("RIGHTPADDING", (0, 0), (-1, -1), 12),
            ("TOPPADDING", (0, 0), (-1, -1), 12),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("VALIGN", (0, 0), (-1, -1), "TOP")
        ]))

        content.append(card)
        content.append(Spacer(1, 0.12 * inch))

    def add_page_design(canvas, doc):

        canvas.saveState()

        width, height = A4

        canvas.setStrokeColor(teal)
        canvas.setLineWidth(3)

        canvas.line(
            45,
            height - 35,
            width - 45,
            height - 35
        )

        canvas.setStrokeColor(border)
        canvas.setLineWidth(0.5)

        canvas.line(
            45,
            40,
            width - 45,
            40
        )

        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(muted)

        canvas.drawString(
            45,
            27,
            "CiteNexa | Research Reference Management System"
        )

        canvas.drawRightString(
            width - 45,
            27,
            f"Page {doc.page}"
        )

        canvas.restoreState()

    document.build(
        content,
        onFirstPage=add_page_design,
        onLaterPages=add_page_design
    )

    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="CiteNexa_References.pdf",
        mimetype="application/pdf"
    )


# =====================================================
# EXPORT TXT
# =====================================================

@app.route("/export/txt")
@login_required
def export_txt():

    references = current_user_references().order_by(
        Reference.created_at.desc()
    ).all()

    output = "CITENEXA - RESEARCH REFERENCES\n"
    output += "=" * 55 + "\n\n"

    if not references:
        output += "No references available.\n"

    for index, ref in enumerate(references, start=1):

        output += f"{index}. {ref.title}\n"
        output += "-" * 55 + "\n"

        metadata = [
            ("Author", ref.author),
            ("Source Type", ref.source_type),
            ("Citation Style", ref.citation_style),
            ("Publication Year", ref.publication_year),
            ("Publisher", ref.publisher),
            ("Journal / Conference", ref.journal),
            ("Volume", ref.volume),
            ("Issue", ref.issue),
            ("Pages", ref.pages),
            ("DOI", ref.doi),
            ("URL", ref.url)
        ]

        for label, value in metadata:

            if value:
                output += f"{label}: {value}\n"

        output += "\nGenerated Citation:\n"
        output += f"{ref.citation or ''}\n"

        output += "\n" + "=" * 55 + "\n\n"

    buffer = BytesIO(output.encode("utf-8"))

    return send_file(
        buffer,
        as_attachment=True,
        download_name="CiteNexa_References.txt",
        mimetype="text/plain"
    )


# =====================================================
# EXPORT BIBTEX
# =====================================================

@app.route("/export/bibtex")
@login_required
def export_bibtex():

    references = current_user_references().order_by(
        Reference.created_at.desc()
    ).all()

    def escape_bibtex(value):

        if not value:
            return ""

        return (
            str(value)
            .replace("\\", r"\textbackslash ")
            .replace("&", r"\&")
            .replace("%", r"\%")
            .replace("$", r"\$")
            .replace("#", r"\#")
            .replace("_", r"\_")
        )

    output = ""

    for index, ref in enumerate(references, start=1):

        author_key = (
            ref.author.split(";")[0]
            .strip()
            .split(" ")[-1]
        )

        author_key = re.sub(
            r"[^A-Za-z0-9]",
            "",
            author_key
        )

        year = (
            ref.publication_year
            or ref.created_at.strftime("%Y")
        )

        citation_key = f"{author_key}{year}{index}"

        if ref.source_type == "book":
            entry_type = "book"

        elif ref.source_type == "journal":
            entry_type = "article"

        elif ref.source_type == "conference":
            entry_type = "inproceedings"

        else:
            entry_type = "misc"

        output += f"@{entry_type}{{{citation_key},\n"

        authors = (
            ref.author or "Unknown"
        ).replace(";", " and ")

        fields = {
            "author": authors,
            "title": ref.title,
            "year": year,
            "publisher": ref.publisher,
            "journal": ref.journal,
            "volume": ref.volume,
            "number": ref.issue,
            "pages": ref.pages,
            "doi": ref.doi,
            "url": ref.url
        }

        fields["note"] = (
            f"{ref.citation_style} citation style"
        )

        available_fields = [
            (key, value)
            for key, value in fields.items()
            if value
        ]

        for field_index, (key, value) in enumerate(
            available_fields
        ):

            escaped_value = escape_bibtex(value)

            comma = (
                ","
                if field_index < len(available_fields) - 1
                else ""
            )

            output += (
                f"    {key} = {{{escaped_value}}}{comma}\n"
            )

        output += "}\n\n"

    if not references:
        output = "% No references available.\n"

    buffer = BytesIO(output.encode("utf-8"))

    return send_file(
        buffer,
        as_attachment=True,
        download_name="CiteNexa_References.bib",
        mimetype="application/x-bibtex"
    )


# =====================================================
# DOI LOOKUP
# =====================================================

@app.route("/api/doi-lookup", methods=["POST"])
@login_required
def doi_lookup():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "message": "Invalid request data."
        }), 400

    doi = str(data.get("doi") or "").strip()

    if not doi:
        return jsonify({
            "message": "Please enter a DOI."
        }), 400

    doi = re.sub(
        r"^https?://(dx\.)?doi\.org/",
        "",
        doi,
        flags=re.IGNORECASE
    )

    doi = re.sub(
        r"^doi:\s*",
        "",
        doi,
        flags=re.IGNORECASE
    ).strip()

    if len(doi) > 200 or not re.match(
        r"^10\.\d{4,9}/\S+$",
        doi
    ):

        return jsonify({
            "message": "Invalid DOI format. Please enter a valid DOI."
        }), 400

    try:

        response = requests.get(
            f"https://api.crossref.org/works/"
            f"{requests.utils.quote(doi, safe='')}",
            headers={
                "User-Agent": "CiteNexa/1.0 (Academic Reference Manager)"
            },
            timeout=15
        )

        if response.status_code == 404:
            return jsonify({
                "message": "Publication not found. Please check the DOI."
            }), 404

        if response.status_code == 429:
            return jsonify({
                "message": "Too many requests. Please try again later."
            }), 429

        response.raise_for_status()

        item = response.json().get("message")

        if not isinstance(item, dict):
            return jsonify({
                "message": "Invalid response received from DOI service."
            }), 502

        authors = []

        for author in item.get("author", []):

            name = " ".join(
                part for part in [
                    author.get("given", ""),
                    author.get("family", "")
                ] if part
            )

            if name:
                authors.append(name)

        author_text = "; ".join(authors)

        title_list = item.get("title", [])

        title = title_list[0] if title_list else ""

        publisher = item.get("publisher", "")

        container_list = item.get("container-title", [])

        journal = (
            container_list[0]
            if container_list
            else ""
        )

        published = (
            item.get("published-print")
            or item.get("published-online")
            or item.get("issued")
            or {}
        )

        date_parts = published.get(
            "date-parts",
            [[]]
        )[0]

        year = str(date_parts[0]) if date_parts else ""

        volume = item.get("volume", "")
        issue = item.get("issue", "")
        pages = item.get("page", "")

        publication_doi = item.get("DOI", doi)
        url = item.get("URL", "")

        if not title:
            return jsonify({
                "message": "Publication details could not be retrieved."
            }), 404

        return jsonify({
            "message": "Publication details retrieved successfully!",
            "author": author_text,
            "title": title,
            "publisher": publisher,
            "year": year,
            "journal": journal,
            "volume": volume,
            "issue": issue,
            "pages": pages,
            "doi": publication_doi,
            "url": url
        }), 200

    except requests.Timeout:

        return jsonify({
            "message": "DOI service timed out. Please try again."
        }), 503

    except requests.RequestException:

        return jsonify({
            "message": "Unable to connect to the DOI service."
        }), 503

    except (
        ValueError,
        KeyError,
        TypeError,
        IndexError
    ):

        return jsonify({
            "message": "Unable to process publication details."
        }), 502


# =====================================================
# EXPORT PAGE
# =====================================================

@app.route("/export")
@login_required
def export():

    return render_template("export.html")


# =====================================================
# EXPORT DOCX
# =====================================================

@app.route("/export/docx")
@login_required
def export_docx():

    references = current_user_references().order_by(
        Reference.created_at.desc()
    ).all()

    document = Document()

    document.add_heading(
        "CiteNexa - Research References",
        level=0
    )

    document.add_paragraph(
        "Generated using CiteNexa Research Reference Management System."
    )

    document.add_paragraph("")

    if not references:
        document.add_paragraph("No references available.")

    for index, ref in enumerate(references, start=1):

        document.add_heading(
            f"{index}. {ref.title}",
            level=2
        )

        metadata = [
            ("Author", ref.author),
            ("Source Type", ref.source_type),
            ("Citation Style", ref.citation_style),
            ("Publication Year", ref.publication_year),
            ("Publisher", ref.publisher),
            ("Journal / Conference", ref.journal),
            ("Volume", ref.volume),
            ("Issue", ref.issue),
            ("Pages", ref.pages),
            ("DOI", ref.doi),
            ("URL", ref.url)
        ]

        for label, value in metadata:

            if value:

                document.add_paragraph(
                    f"{label}: {value}"
                )

        citation_paragraph = document.add_paragraph()

        citation_label = citation_paragraph.add_run(
            "Generated Citation:\n"
        )

        citation_label.bold = True

        citation_run = citation_paragraph.add_run(
            ref.citation or ""
        )

        citation_run.font.size = Pt(11)

        document.add_paragraph("")

    for section in document.sections:

        section.top_margin = Inches(0.7)
        section.bottom_margin = Inches(0.7)
        section.left_margin = Inches(0.8)
        section.right_margin = Inches(0.8)

    buffer = BytesIO()

    document.save(buffer)

    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="CiteNexa_References.docx",
        mimetype=(
            "application/vnd.openxmlformats-officedocument."
            "wordprocessingml.document"
        )
    )


# =====================================================
# DATABASE INITIALIZATION AND MIGRATION
# =====================================================

def initialize_database():

    with app.app_context():

        db.create_all()

        columns = [
            column["name"]
            for column in db.inspect(db.engine).get_columns(
                "reference"
            )
        ]

        new_columns = {
            "notes": "TEXT DEFAULT ''",
            "is_favorite": "BOOLEAN NOT NULL DEFAULT 0",
            "publication_year": "VARCHAR(20) DEFAULT ''",
            "publisher": "VARCHAR(200) DEFAULT ''",
            "doi": "VARCHAR(200) DEFAULT ''",
            "url": "TEXT DEFAULT ''",
            "journal": "VARCHAR(300) DEFAULT ''",
            "volume": "VARCHAR(50) DEFAULT ''",
            "issue": "VARCHAR(50) DEFAULT ''",
            "pages": "VARCHAR(50) DEFAULT ''",
            "user_id": "INTEGER REFERENCES user(id)"
        }

        for column_name, column_type in new_columns.items():

            if column_name not in columns:

                db.session.execute(
                    db.text(
                        f"ALTER TABLE reference ADD COLUMN "
                        f"{column_name} {column_type}"
                    )
                )

        db.session.commit()


# Initialize database
initialize_database()


# =====================================================
# RUN APPLICATION
# =====================================================

if __name__ == "__main__":

    app.run(debug=True)