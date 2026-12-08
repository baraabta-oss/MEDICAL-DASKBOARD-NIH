
from flask import Flask, send_from_directory
from pathlib import Path

app = Flask(__name__)

ROOT = Path(__file__).resolve().parent
IMAGE_DIR = ROOT / "nih"

@app.route("/")
def home():
    return "NIH Chest X-Ray Image Server is running."

@app.route("/images/<path:filename>")
def serve_image(filename):
    return send_from_directory(IMAGE_DIR, filename)

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
