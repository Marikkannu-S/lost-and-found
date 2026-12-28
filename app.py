import os

from flask import Flask, redirect, url_for

from config import Config
from database import create_database
from routes import register_blueprints


app = Flask(__name__)
app.config.from_object(Config)

UPLOAD_FOLDER = os.path.join(app.root_path, "static", "uploads")
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@app.route("/")
def home():
    return redirect(url_for("auth.login"))


register_blueprints(app)
create_database()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)

