import os
import uuid
import re
import mimetypes

from flask import (
    Flask, render_template, request, jsonify, send_from_directory,
    abort, session, redirect, url_for,
)
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash

from config import (
    SECRET_KEY, UPLOAD_FOLDER, THUMBNAIL_FOLDER, IMAGE_FOLDER, VIDEO_FOLDER,
    ENCYCLOPEDIA_DIR,
    ALLOWED_IMAGE_EXTENSIONS, ALLOWED_VIDEO_EXTENSIONS, ALLOWED_EXTENSIONS,
    MAX_CONTENT_LENGTH, THUMBNAIL_SIZE,
)
from models import (
    init_db, get_all_flowers, get_flower, insert_flower, update_flower,
    insert_upload, get_uploads, get_uploads_for_flower, delete_upload,
    flower_count, create_user, get_user_by_username, get_user_by_id,
    get_user_uploads, count_user_uploads, toggle_like, get_user_likes,
    increment_view, add_comment, get_comments, search_uploads,
    get_upload_by_id, count_uploads,
)
from seed_data import seed
from wikipedia import search_or_lookup

app = Flask(__name__)
app.secret_key = SECRET_KEY
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH

USERNAME_RE = re.compile(r"^[a-zA-Z0-9_一-鿿]{2,20}$")


# ── Auth helpers ──

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            if request.is_json or request.path.startswith("/api/"):
                return jsonify({"error": "请先登录"}), 401
            return redirect(url_for("login_page"))
        return f(*args, **kwargs)
    return decorated


def current_user():
    if "user_id" in session:
        return get_user_by_id(session["user_id"])
    return None


@app.context_processor
def inject_user():
    return {"current_user": current_user()}

os.makedirs(THUMBNAIL_FOLDER, exist_ok=True)
os.makedirs(IMAGE_FOLDER, exist_ok=True)
os.makedirs(VIDEO_FOLDER, exist_ok=True)
os.makedirs(ENCYCLOPEDIA_DIR, exist_ok=True)


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def is_image(filename):
    ext = filename.rsplit(".", 1)[1].lower() if "." in filename else ""
    return ext in ALLOWED_IMAGE_EXTENSIONS


def make_thumbnail(source_path, thumb_name):
    try:
        from PIL import Image
        img = Image.open(source_path)
        img.thumbnail(THUMBNAIL_SIZE, Image.LANCZOS)
        img.save(os.path.join(THUMBNAIL_FOLDER, thumb_name))
    except Exception:
        pass


# ── Page routes ──

@app.route("/")
def index():
    page = request.args.get("page", 1, type=int)
    per_page = 15
    offset = (page - 1) * per_page
    flowers = get_all_flowers(limit=per_page, offset=offset)
    total = flower_count()
    total_pages = max(1, (total + per_page - 1) // per_page)
    return render_template("index.html",
                           flowers=flowers,
                           page=page,
                           total_pages=total_pages,
                           total=total)


@app.route("/flower/<int:flower_id>")
def flower_detail(flower_id):
    flower = get_flower(flower_id)
    if not flower:
        abort(404)
    uploads = get_uploads_for_flower(flower["name"])
    return render_template("flower.html", flower=flower, uploads=uploads)


@app.route("/flower/new", methods=["GET", "POST"])
@login_required
def flower_new():
    if request.method == "POST":
        return _save_flower(None)
    return render_template("flower_form.html", flower=None)


@app.route("/flower/<int:flower_id>/edit", methods=["GET", "POST"])
@login_required
def flower_edit(flower_id):
    flower = get_flower(flower_id)
    if not flower:
        abort(404)
    if request.method == "POST":
        return _save_flower(flower_id)
    return render_template("flower_form.html", flower=flower)


def _save_flower(flower_id):
    name = request.form.get("name", "").strip()
    if not name:
        return render_template("flower_form.html",
                               flower=get_flower(flower_id) if flower_id else None,
                               error="请输入花名")

    name_en = request.form.get("name_en", "").strip()
    flang = request.form.get("flower_language", "").strip()
    sci = request.form.get("scientific_name", "").strip()
    desc = request.form.get("description", "").strip()
    img = request.form.get("image_url", "").strip()
    family = request.form.get("family", "").strip()
    origin = request.form.get("origin", "").strip()
    season = request.form.get("blooming_season", "").strip()
    wiki = request.form.get("wikipedia_url", "").strip()

    # Handle uploaded image file
    file = request.files.get("image_file")
    if file and file.filename:
        ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
        if ext in ALLOWED_IMAGE_EXTENSIONS:
            ency_dir = os.path.join(UPLOAD_FOLDER, "encyclopedia")
            os.makedirs(ency_dir, exist_ok=True)
            unique_name = "ency_" + uuid.uuid4().hex + (f".{ext}" if ext else "")
            file.save(os.path.join(ency_dir, unique_name))
            img = f"/uploads/encyclopedia/{unique_name}"

    if flower_id:
        update_flower(flower_id, name, sci, desc, img, family, origin, season, wiki, name_en, flang)
    else:
        flower_id = insert_flower(name, sci, desc, img, family, origin, season, wiki, name_en, flang)

    return redirect(url_for("flower_detail", flower_id=flower_id))


@app.route("/login", methods=["GET", "POST"])
def login_page():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            return render_template("login.html", error="请填写用户名和密码")

        user = get_user_by_username(username)
        if not user or not check_password_hash(user["password_hash"], password):
            return render_template("login.html", error="用户名或密码错误")

        session["user_id"] = user["id"]
        session["username"] = user["username"]
        return redirect(url_for("index"))

    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register_page():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")

        if not username or not email or not password:
            return render_template("register.html", error="请填写所有字段")

        if not USERNAME_RE.match(username):
            return render_template("register.html", error="用户名需 2-20 个字符，仅支持字母、数字、下划线及中文")

        if len(password) < 6:
            return render_template("register.html", error="密码至少 6 个字符")

        if password != confirm:
            return render_template("register.html", error="两次密码不一致")

        user_id = create_user(username, email, generate_password_hash(password))
        if user_id is None:
            return render_template("register.html", error="用户名或邮箱已被注册")

        session["user_id"] = user_id
        session["username"] = username
        return redirect(url_for("index"))

    return render_template("register.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/profile")
@login_required
def profile_page():
    user = current_user()
    uploads = get_user_uploads(user["id"], limit=50)
    total = count_user_uploads(user["id"])
    return render_template("profile.html", user=user, uploads=uploads, total=total)


@app.route("/upload")
@login_required
def upload_page():
    return render_template("upload.html")


@app.route("/gallery")
def gallery_page():
    return render_template("gallery.html")


# ── API routes ──

@app.route("/api/flowers")
def api_flowers():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 24, type=int)
    offset = (page - 1) * per_page
    flowers = get_all_flowers(limit=per_page, offset=offset)
    total = flower_count()
    return jsonify({
        "results": flowers,
        "page": page,
        "per_page": per_page,
        "total": total,
        "has_more": offset + per_page < total,
    })


@app.route("/api/flowers/search")
def api_flowers_search():
    q = request.args.get("q", "").strip()
    if not q:
        return jsonify({"results": [], "uploads": [], "message": "请输入花名"})

    flowers = search_or_lookup(q)
    uploads = search_uploads(q, limit=8)

    # Tag uploads with liked status for current user
    if "user_id" in session and uploads:
        liked_ids = get_user_likes(session["user_id"], [u["id"] for u in uploads])
        for u in uploads:
            u["is_liked"] = u["id"] in liked_ids

    if not flowers and not uploads:
        return jsonify({
            "results": [],
            "uploads": [],
            "message": f'未找到"{q}"的相关花卉。试试其他关键词，或者上传你自己的花卉照片。',
        })
    return jsonify({"results": flowers, "uploads": uploads, "message": ""})


@app.route("/api/flowers/<int:flower_id>")
def api_flower_detail(flower_id):
    flower = get_flower(flower_id)
    if not flower:
        abort(404)
    return jsonify(flower)


@app.route("/api/uploads", methods=["GET", "POST"])
def api_uploads():
    if request.method == "POST":
        return handle_upload()

    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    file_type = request.args.get("type", "")
    flower_name = request.args.get("flower_name", "")
    uid = request.args.get("user_id", type=int) or None

    offset = (page - 1) * per_page
    uploads = get_uploads(
        limit=per_page, offset=offset,
        file_type=file_type or None,
        flower_name=flower_name or None,
        user_id=uid,
    )

    # Tag with is_liked for current user
    if "user_id" in session and uploads:
        liked_ids = get_user_likes(session["user_id"], [u["id"] for u in uploads])
        for u in uploads:
            u["is_liked"] = u["id"] in liked_ids

    total = count_uploads(
        file_type=file_type or None,
        flower_name=flower_name or None,
        user_id=uid,
    )

    return jsonify({
        "results": uploads,
        "page": page,
        "per_page": per_page,
        "total": total,
        "has_more": offset + per_page < total,
    })


@app.route("/api/uploads/<int:upload_id>", methods=["DELETE"])
@login_required
def api_delete_upload(upload_id):
    # Fetch first to check ownership BEFORE deleting
    from models import get_db
    conn = get_db()
    row = conn.execute("SELECT * FROM user_uploads WHERE id = ?", (upload_id,)).fetchone()
    conn.close()

    if not row:
        abort(404)

    if row["user_id"] != session["user_id"]:
        return jsonify({"error": "无权删除此上传"}), 403

    # Now safe to delete
    delete_upload(upload_id)
    file_type = row["file_type"]
    folder = IMAGE_FOLDER if file_type == "image" else VIDEO_FOLDER
    filepath = os.path.join(folder, row["filename"])
    thumb_path = os.path.join(THUMBNAIL_FOLDER, row["filename"])

    try:
        os.remove(filepath)
    except OSError:
        pass
    try:
        os.remove(thumb_path)
    except OSError:
        pass

    return jsonify({"deleted": True})


# ── Social API ──

@app.route("/api/uploads/<int:upload_id>/like", methods=["POST"])
@login_required
def api_toggle_like(upload_id):
    upload = get_upload_by_id(upload_id)
    if not upload:
        abort(404)
    result = toggle_like(upload_id, session["user_id"])
    return jsonify(result)


@app.route("/api/uploads/<int:upload_id>/view", methods=["POST"])
def api_increment_view(upload_id):
    upload = get_upload_by_id(upload_id)
    if not upload:
        abort(404)
    count = increment_view(upload_id)
    return jsonify({"views_count": count})


@app.route("/api/uploads/<int:upload_id>/comments", methods=["GET", "POST"])
def api_comments(upload_id):
    if request.method == "POST":
        if "user_id" not in session:
            return jsonify({"error": "请先登录"}), 401

        data = request.get_json(silent=True) or {}
        content = (data.get("content") or "").strip()
        if not content:
            return jsonify({"error": "请输入评论内容"}), 400
        if len(content) > 500:
            return jsonify({"error": "评论不能超过 500 字"}), 400

        comment = add_comment(upload_id, session["user_id"], content)
        if not comment:
            abort(404)
        return jsonify(comment), 201

    comments = get_comments(upload_id)
    return jsonify({"comments": comments})


def handle_upload():
    if "user_id" not in session:
        return jsonify({"error": "请先登录"}), 401

    file = request.files.get("file")
    if not file or file.filename == "":
        return jsonify({"error": "请选择文件"}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": "不支持的文件格式"}), 400

    flower_name = request.form.get("flower_name", "").strip()
    if not flower_name:
        return jsonify({"error": "请输入花名"}), 400

    # Generate unique filename
    original = secure_filename(file.filename)
    ext = original.rsplit(".", 1)[1].lower() if "." in original else ""
    unique_name = uuid.uuid4().hex + (f".{ext}" if ext else "")

    ft = "image" if is_image(original) else "video"
    folder = IMAGE_FOLDER if ft == "image" else VIDEO_FOLDER

    file.save(os.path.join(folder, unique_name))

    file_size = os.path.getsize(os.path.join(folder, unique_name))
    mime_type, _ = mimetypes.guess_type(original)

    captured_at = request.form.get("captured_at", "").strip()
    location = request.form.get("location", "").strip()
    notes = request.form.get("notes", "").strip()

    if ft == "image":
        make_thumbnail(os.path.join(folder, unique_name), unique_name)

    insert_upload(
        flower_name=flower_name,
        filename=unique_name,
        original_filename=original,
        file_type=ft,
        mime_type=mime_type or "",
        file_size=file_size,
        captured_at=captured_at,
        location=location,
        notes=notes,
        user_id=session["user_id"],
    )

    return jsonify({"uploaded": True, "filename": unique_name}), 201


@app.route("/uploads/images/<filename>")
def serve_image(filename):
    return send_from_directory(IMAGE_FOLDER, filename)


@app.route("/uploads/videos/<filename>")
def serve_video(filename):
    return send_from_directory(VIDEO_FOLDER, filename)


@app.route("/uploads/encyclopedia/<filename>")
def serve_encyclopedia_img(filename):
    ency_dir = os.path.join(UPLOAD_FOLDER, "encyclopedia")
    return send_from_directory(ency_dir, filename)


@app.route("/uploads/thumbnails/<filename>")
def serve_thumbnail(filename):
    thumb_path = os.path.join(THUMBNAIL_FOLDER, filename)
    if not os.path.exists(thumb_path):
        # Return a placeholder or the original image
        img_path = os.path.join(IMAGE_FOLDER, filename)
        if os.path.exists(img_path):
            return send_from_directory(IMAGE_FOLDER, filename)
        # Return video placeholder
        return "", 404
    return send_from_directory(THUMBNAIL_FOLDER, filename)


# ── Startup ──

if __name__ == "__main__":
    init_db()
    n = seed()
    print(f"Database ready — {n} flowers seeded")
    app.run(debug=True, port=5000)
