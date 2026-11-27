from pathlib import Path
from secrets import token_hex

from flask import Flask, g
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from .api import api

SQLITE_FILE_PATH = f"sqlite:///{Path(__file__).with_name('app.db')}"

app = Flask(__name__)

app.secret_key = token_hex()
app.config.setdefault("DATABASE_URL", SQLITE_FILE_PATH)
app.extensions["cinema_engine"] = create_engine(app.config["DATABASE_URL"])
app.extensions["cinema_session_factory"] = sessionmaker(bind=app.extensions["cinema_engine"])

@app.before_request
def open_database_session():
    session_factory = app.extensions["cinema_session_factory"]
    g.db_session = session_factory()

@app.teardown_appcontext
def close_database_session(error):
    db_session = g.pop("db_session", None)
    if db_session is not None:
        db_session.close()

app.register_blueprint(api)
