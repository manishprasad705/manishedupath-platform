import os
import threading
import webbrowser
from flask import Flask, render_template, jsonify, send_from_directory
from config import Config
from database import init_db, close_db
from modules import register_all_modules, REGISTERED_MODULES
from utils.local_check import (
    collect_local_check_details,
    find_available_port,
    get_lan_ip,
)

ACTIVE_PORT = int(os.getenv("PORT", "5000"))

def create_app():
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object(Config)
    app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB per upload request

    # Initialize relational SQLite schema & default seed data
    init_db()

    # Register all modular blueprints dynamically
    register_all_modules(app)

    app.teardown_appcontext(close_db)

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/local-check")
    def local_check_page():
        return render_template("local_check.html")

    @app.route("/api/local-check")
    def local_check_api():
        route_count = len(list(app.url_map.iter_rules()))
        return jsonify(collect_local_check_details(active_port=ACTIVE_PORT, route_count=route_count))

    @app.route("/uploads/<path:filename>")
    def serve_uploads(filename):
        return send_from_directory(Config.UPLOAD_FOLDER, filename)

    @app.route("/api/health")
    def health():
        return jsonify({
            "status": "ok",
            "platform": Config.PLATFORM_NAME,
            "copyright": f"© {Config.COPYRIGHT_YEARS} {Config.PLATFORM_NAME}. All Rights Reserved.",
            "modules_loaded": len(REGISTERED_MODULES),
        })

    return app

app = create_app()

if __name__ == "__main__":
    preferred_port = int(os.getenv("PORT", "5000"))
    debug = os.getenv("FLASK_ENV", "development") == "development"
    auto_open = os.getenv("AUTO_OPEN_BROWSER", "true").lower() == "true"

    # Only choose a fresh port & open the browser in the parent launcher process (avoid duplicate tabs in reloader)
    is_reloader_child = os.environ.get("WERKZEUG_RUN_MAIN") == "true"
    if not is_reloader_child:
        ACTIVE_PORT = find_available_port(preferred_port)
        os.environ["MANISH_ACTIVE_PORT"] = str(ACTIVE_PORT)
    else:
        ACTIVE_PORT = int(os.environ.get("MANISH_ACTIVE_PORT", str(preferred_port)))

    lan_ip = get_lan_ip()
    local_url = f"http://127.0.0.1:{ACTIVE_PORT}"
    lan_url = f"http://{lan_ip}:{ACTIVE_PORT}"
    check_url = f"{local_url}/local-check"

    if not is_reloader_child:
        print("================================================================")
        print(f" {Config.PLATFORM_NAME} — Local HTTP Server Started")
        print("----------------------------------------------------------------")
        print(f" PC Browser (Local)   : {local_url}")
        print(f" Localhost Alias      : http://localhost:{ACTIVE_PORT}")
        print(f" Wi-Fi / Mobile (LAN) : {lan_url}")
        print(f" Local Check Details  : {check_url}")
        print("----------------------------------------------------------------")
        print(f" Owner                : {Config.OWNER_NAME}")
        print(f" Rights Reserved      : © {Config.COPYRIGHT_YEARS} {Config.PLATFORM_NAME}")
        print(" Default Admin Login  : admin / Manishprasad705")
        print(" Demo Student Login   : student1 / student123")
        print(" Demo Employer Login  : employer1 / employer123")
        print("================================================================")

        if auto_open:
            threading.Timer(1.2, lambda: webbrowser.open(local_url)).start()

    app.run(host="0.0.0.0", port=ACTIVE_PORT, debug=debug)
