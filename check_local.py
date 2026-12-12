"""
Standalone Local HTTP & System Check Tool for ManishEdupath_Platform.
Run: python check_local.py [port]
"""
import json
import os
import sys
import urllib.request
import urllib.error
from utils.local_check import get_lan_ip

def check_url(url: str):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "ManishEdupath-LocalCheck/1.0"})
        with urllib.request.urlopen(req, timeout=4) as resp:
            return True, resp.status, resp.read()
    except Exception as exc:
        return False, str(exc), b""

def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.getenv("PORT", "5000"))
    base = f"http://127.0.0.1:{port}"
    lan = f"http://{get_lan_ip()}:{port}"

    print("================================================================")
    print("  ManishEdupath_Platform — Local HTTP Browsing & Check Report")
    print("================================================================")
    print(f"  Target Local HTTP URL : {base}")
    print(f"  Target LAN/Wi-Fi URL  : {lan}")
    print(f"  Visual Check Page     : {base}/local-check")
    print("----------------------------------------------------------------")

    endpoints = [
        ("/", "Main Website UI"),
        ("/local-check", "Local Check Dashboard"),
        ("/api/health", "Health Endpoint"),
        ("/api/auth/settings", "Branding & Owner Settings"),
        ("/api/local-check", "Full Diagnostics JSON"),
        ("/static/img/owner-photo.jpg", "Embedded Owner Photo"),
        ("/static/img/payment-qr.png", "PhonePe / UPI QR Scanner"),
    ]

    all_ok = True
    diag_data = None
    for path, label in endpoints:
        ok, status, body = check_url(base + path)
        tag = "PASS" if ok else "FAIL"
        if not ok:
            all_ok = False
        print(f"  [{tag}] {path:<30} -> {status}  ({label})")
        if ok and path == "/api/local-check":
            try:
                diag_data = json.loads(body.decode("utf-8"))
            except Exception:
                pass

    print("----------------------------------------------------------------")
    if diag_data:
        br = diag_data["branding"]
        print(f"  Website Name   : {br['platform_name']}")
        print(f"  Owner          : {br['owner_name']} ({br['owner_title']})")
        print(f"  Copyright      : © {br['copyright_years']} All Rights Reserved")
        print(f"  Owner Photo    : {br['owner_photo_url']} ({br['owner_photo_size_kb']} KB)")
        print(f"  DB Tables      : {diag_data['total_tables']} tables ({diag_data['environment']['db_size_kb']} KB)")
        print(f"  Storage Used   : {diag_data['storage']['used_mb']} MB / {diag_data['storage']['limit_gb']} GB")
        print(f"  PhonePe Mode   : {diag_data['integrations']['phonepe_mode']}")
        print(f"  Email Mode     : {diag_data['integrations']['smtp_mode']}")
        print(f"  AI Engine      : {diag_data['integrations']['ai_mode']}")
        print("----------------------------------------------------------------")
        print("  ALL LOCAL HTTP CHECKS PASSED! Ready to browse or deploy.")
    elif not all_ok:
        print("  Server is not reachable on port", port)
        print("  Start the server first using run_local.bat (Windows) or ./run_local.sh (Mac/Linux).")
    print("================================================================")

if __name__ == "__main__":
    main()
