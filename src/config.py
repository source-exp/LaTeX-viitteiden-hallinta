from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from dotenv import load_dotenv
from os import getenv

load_dotenv()

test_env = getenv("TEST_ENV") == "true"
print(f"Test environment: {test_env}")

app = Flask(__name__)
app.secret_key = getenv("SECRET_KEY")
app.config["SQLALCHEMY_DATABASE_URI"] = getenv("DATABASE_URL")
db = SQLAlchemy(app)


def enable_sqlite_foreign_keys(connection, _):
    """Enable SQLite foreign-key constraints for each database connection."""
    cursor = connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


with app.app_context():
    if db.engine.dialect.name == "sqlite":
        event.listen(db.engine, "connect", enable_sqlite_foreign_keys)
