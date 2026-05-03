import os

BASEDIR = os.path.abspath(os.path.dirname(__file__))

SECRET_KEY = os.environ.get("SECRET_KEY", os.urandom(24).hex())

DATABASE = os.path.join(BASEDIR, "data", "flowers.db")
UPLOAD_FOLDER = os.path.join(BASEDIR, "uploads")
THUMBNAIL_FOLDER = os.path.join(UPLOAD_FOLDER, "thumbnails")
IMAGE_FOLDER = os.path.join(UPLOAD_FOLDER, "images")
VIDEO_FOLDER = os.path.join(UPLOAD_FOLDER, "videos")
ENCYCLOPEDIA_DIR = os.path.join(UPLOAD_FOLDER, "encyclopedia")

MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50 MB
ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}
ALLOWED_VIDEO_EXTENSIONS = {"mp4", "webm", "mov"}
ALLOWED_EXTENSIONS = ALLOWED_IMAGE_EXTENSIONS | ALLOWED_VIDEO_EXTENSIONS

THUMBNAIL_SIZE = (400, 400)
