"""
Entry point for the overtime recall application.
Run with:  python recall_app.py
Or via:    flask --app recall_app run --port 5001
"""

import logging
import os
from flask import Flask

from recall.models import init_db
from recall.routes import bp
from recall import scheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

app = Flask(__name__)
app.register_blueprint(bp)


@app.teardown_appcontext
def _shutdown_scheduler(exc=None):
    pass  # scheduler lives for the process lifetime


if __name__ == "__main__":
    init_db()
    scheduler.start()
    port = int(os.environ.get("RECALL_PORT", 5001))
    app.run(host="0.0.0.0", port=port, debug=False)
