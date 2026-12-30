"""Local, consent-based Flask demonstration of Amazon Rekognition."""
import base64
import hmac
import io
import os
import re
import secrets
import warnings

from flask import Flask, abort, render_template, request, session
from PIL import Image, ImageOps, UnidentifiedImageError
from botocore.exceptions import BotoCoreError, ClientError

from utils.Create_Collection import create, delete, list_collections
from utils.Register_Faces import add_face_to_collection
from utils.Face_recognize import face_recognition_saving_image
from utils.demo_service import DemoCollections

mode = os.environ.get("FACE_LAB_MODE", "offline").strip().lower()
if mode not in {"offline", "aws"}:
    raise RuntimeError("FACE_LAB_MODE must be offline or aws.")

app = Flask(__name__)
app.extensions["demo_collections"] = DemoCollections()
app.config.update(
    SECRET_KEY=os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32),
    FACE_LAB_MODE=mode,
    MAX_CONTENT_LENGTH=8 * 1024 * 1024,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Strict",
    TRUSTED_HOSTS=["localhost", "127.0.0.1", "[::1]"],
)
Image.MAX_IMAGE_PIXELS = 12_000_000
IDENTIFIER = re.compile(r"[A-Za-z0-9_.-]{1,128}")
ALLOWED_FORMATS = {"JPEG", "PNG"}


@app.before_request
def protect_post():
    if request.method == "POST":
        expected = session.get("csrf_token", "")
        supplied = request.form.get("csrf_token", "")
        if not expected or not re.fullmatch(r"[0-9a-f]{64}", supplied) or not hmac.compare_digest(expected, supplied):
            abort(400, "Invalid form token. Refresh the page and try again.")


@app.context_processor
def form_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)
    return {"csrf_token": session["csrf_token"],
            "offline": app.config["FACE_LAB_MODE"] == "offline"}


@app.after_request
def add_headers(response):
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data:; style-src 'self'; "
        "frame-ancestors 'none'; form-action 'self'; base-uri 'none'"
    )
    return response


def identifier(field):
    value = request.form.get(field, "").strip()
    if not IDENTIFIER.fullmatch(value):
        raise ValueError("Use 1–128 letters, digits, underscores, dots or hyphens.")
    return value


def read_image():
    if request.form.get("consent") != "yes":
        raise ValueError("Confirm that everyone pictured has agreed to this use.")
    upload = request.files.get("file")
    if not upload or not upload.filename:
        raise ValueError("Please select a PNG or JPEG image.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(upload.stream) as original:
                if original.format not in ALLOWED_FORMATS:
                    raise ValueError("Only genuine JPEG and PNG images are accepted.")
                original.load()
                # Create a detached, RGB pixel buffer without original metadata.
                oriented = ImageOps.exif_transpose(original).convert("RGB")
                image = Image.new("RGB", oriented.size)
                image.paste(oriented)
                image.thumbnail((1800, 1800))
                return image
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError,
            Image.DecompressionBombWarning) as exc:
        raise ValueError("The image is invalid or exceeds the pixel limit.") from exc


def encoded_image(image):
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=88)
    return buffer.getvalue()


def preview_url(image):
    return "data:image/jpeg;base64," + base64.b64encode(encoded_image(image)).decode("ascii")


def offline_mode():
    return app.config["FACE_LAB_MODE"] == "offline"


def demo_collections():
    return app.extensions["demo_collections"]


def collection_context():
    try:
        count, collections = demo_collections().list() if offline_mode() else list_collections()
        return {"count": count, "collections": collections}
    except (BotoCoreError, ClientError):
        return {"count": 0, "collections": [],
                "notice": "AWS is unavailable. Check your region, credentials and permissions."}


def show_page(template, status=200, **extra):
    context = collection_context()
    context.update(extra)
    return render_template(template, **context), status


@app.get("/")
def start_page():
    return render_template("index.html")


@app.get("/collection_page")
def collection_page():
    return show_page("collection.html")


@app.post("/create_page")
def create_page():
    try:
        name = identifier("collection-name")
        message = demo_collections().create(name) if offline_mode() else create(name)
    except ValueError as exc:
        return show_page("collection.html", 400, statement=str(exc))
    except (BotoCoreError, ClientError):
        return show_page("collection.html", 503, statement="Could not create the collection.")
    return show_page("collection.html", statement=message)


@app.post("/delete_page")
def delete_page():
    try:
        name = identifier("name")
        if request.form.get("confirm") != "yes":
            raise ValueError("Confirm collection deletion first.")
        message = demo_collections().delete(name) if offline_mode() else delete(name)
    except ValueError as exc:
        return show_page("collection.html", 400, statement=str(exc))
    except (BotoCoreError, ClientError):
        return show_page("collection.html", 503, statement="Could not delete the collection.")
    return show_page("collection.html", statement=message)


@app.get("/register_page")
def register_page():
    return show_page("register.html")


@app.get("/recognize_page")
def recognize_page():
    return show_page("recognize.html")


@app.post("/register_faces")
def register_faces():
    try:
        collection = identifier("collection")
        name = identifier("person-name")
        image = read_image()
        if offline_mode():
            demo_collections().require(collection)
            result = ["Offline rehearsal: image validated. No face detection or enrollment performed."]
        else:
            result = add_face_to_collection(encoded_image(image), name, collection)
        return show_page("register.html", result=result, preview=preview_url(image))
    except ValueError as exc:
        return show_page("register.html", 400, statement=str(exc))
    except (BotoCoreError, ClientError):
        return show_page("register.html", 503, statement="Registration failed. Check AWS configuration.")


@app.post("/recognize_faces")
def recognize_faces():
    try:
        collection = identifier("collection")
        image = read_image()
        if offline_mode():
            demo_collections().require(collection)
            result_img = image
            result = ["Offline rehearsal: image validated. No matching or identity prediction performed."]
        else:
            result_img, result = face_recognition_saving_image(image, collection)
        return show_page("recognize.html", result=result, preview=preview_url(result_img))
    except ValueError as exc:
        return show_page("recognize.html", 400, statement=str(exc))
    except (BotoCoreError, ClientError):
        return show_page("recognize.html", 503, statement="Recognition failed. Check AWS configuration.")


@app.errorhandler(413)
def too_large(_error):
    return render_template("error.html", message="Upload exceeds 8 MB."), 413


if __name__ == "__main__":
    # This demonstration intentionally has no public-facing authentication system.
    app.run(host="127.0.0.1", port=5002, debug=False)
