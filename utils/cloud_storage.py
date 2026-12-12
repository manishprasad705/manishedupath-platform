import base64
import hashlib
import hmac
import json
import os
import re
from datetime import datetime
from urllib.parse import quote
import requests
from config import Config
from database import get_db

def get_cloud_storage_config(db=None) -> dict:
    db = db or get_db()
    rows = db.execute("SELECT key, value FROM system_settings").fetchall()
    s = {r["key"]: r["value"] for r in rows}

    provider = (s.get("cloud_storage_provider") or Config.CLOUD_STORAGE_PROVIDER or "local").strip().lower()
    bucket = (s.get("cloud_storage_bucket") or Config.CLOUD_STORAGE_BUCKET or "").strip()
    region = (s.get("cloud_storage_region") or Config.CLOUD_STORAGE_REGION or "auto").strip()
    endpoint = (s.get("cloud_storage_endpoint") or Config.CLOUD_STORAGE_ENDPOINT or "").strip().rstrip("/")
    public_base_url = (s.get("cloud_storage_public_url") or Config.CLOUD_STORAGE_PUBLIC_URL or "").strip().rstrip("/")
    access_key = Config.CLOUD_STORAGE_ACCESS_KEY
    secret_key = Config.CLOUD_STORAGE_SECRET_KEY

    if provider == "r2" and not endpoint and Config.CLOUDFLARE_ACCOUNT_ID:
        endpoint = f"https://{Config.CLOUDFLARE_ACCOUNT_ID}.r2.cloudflarestorage.com"
    elif provider == "b2" and not endpoint and region and region != "auto":
        endpoint = f"https://s3.{region}.backblazeb2.com"

    configured = bool(provider in ("r2", "b2") and bucket and endpoint and access_key and secret_key)

    return {
        "provider": provider,
        "provider_label": (
            "Cloudflare R2 (10 GB Free)"
            if provider == "r2"
            else ("Backblaze B2 (10 GB Free)" if provider == "b2" else "Local Disk / Telegram")
        ),
        "bucket": bucket,
        "region": region,
        "endpoint": endpoint,
        "public_base_url": public_base_url,
        "configured": configured,
        "free_quota_gb": 10.0,
    }

def _sign_s3_request(method: str, endpoint_url: str, bucket: str, key: str,
                     payload_bytes: bytes, content_type: str,
                     access_key: str, secret_key: str, region: str) -> dict:
    """Signs an S3-compatible PUT/GET/DELETE request using AWS Signature Version 4 (works with Cloudflare R2 & Backblaze B2 S3 API)."""
    now = datetime.utcnow()
    amz_date = now.strftime("%Y%m%dT%H%M%SZ")
    date_stamp = now.strftime("%Y%m%d")

    host = endpoint_url.replace("https://", "").replace("http://", "").split("/")[0]
    encoded_key = "/".join(quote(part, safe="-_.~") for part in key.lstrip("/").split("/"))
    canonical_uri = f"/{quote(bucket, safe='-_.~')}/{encoded_key}"

    payload_hash = hashlib.sha256(payload_bytes).hexdigest()

    canonical_headers = (
        f"content-type:{content_type}\n"
        f"host:{host}\n"
        f"x-amz-content-sha256:{payload_hash}\n"
        f"x-amz-date:{amz_date}\n"
    )
    signed_headers = "content-type;host;x-amz-content-sha256;x-amz-date"

    canonical_request = (
        f"{method}\n"
        f"{canonical_uri}\n"
        f"\n"
        f"{canonical_headers}\n"
        f"{signed_headers}\n"
        f"{payload_hash}"
    )

    algorithm = "AWS4-HMAC-SHA256"
    credential_scope = f"{date_stamp}/{region}/s3/aws4_request"
    string_to_sign = (
        f"{algorithm}\n"
        f"{amz_date}\n"
        f"{credential_scope}\n"
        f"{hashlib.sha256(canonical_request.encode('utf-8')).hexdigest()}"
    )

    def _hmac(key_bytes, msg):
        return hmac.new(key_bytes, msg.encode("utf-8"), hashlib.sha256).digest()

    k_date = _hmac(("AWS4" + secret_key).encode("utf-8"), date_stamp)
    k_region = _hmac(k_date, region)
    k_service = _hmac(k_region, "s3")
    k_signing = _hmac(k_service, "aws4_request")
    signature = hmac.new(k_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

    auth_header = (
        f"{algorithm} Credential={access_key}/{credential_scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}"
    )

    url = f"{endpoint_url}{canonical_uri}"
    return {
        "url": url,
        "headers": {
            "Authorization": auth_header,
            "Content-Type": content_type,
            "x-amz-content-sha256": payload_hash,
            "x-amz-date": amz_date,
        },
    }

def upload_bytes_to_cloud(object_key: str, data_bytes: bytes, content_type: str = "application/octet-stream", db=None) -> dict:
    """
    Uploads bytes to Cloudflare R2 or Backblaze B2 when configured.
    Returns {"ok": True, "url": ..., "key": ..., "provider": ...} or {"ok": False, "error": ...}.
    """
    cfg = get_cloud_storage_config(db=db)
    if not cfg["configured"]:
        return {"ok": False, "error": "Cloud storage (R2/B2) keys not configured."}

    clean_key = re.sub(r"[^A-Za-z0-9._/-]", "_", object_key.lstrip("/"))
    signed = _sign_s3_request(
        method="PUT",
        endpoint_url=cfg["endpoint"],
        bucket=cfg["bucket"],
        key=clean_key,
        payload_bytes=data_bytes,
        content_type=content_type,
        access_key=Config.CLOUD_STORAGE_ACCESS_KEY,
        secret_key=Config.CLOUD_STORAGE_SECRET_KEY,
        region=cfg["region"],
    )

    try:
        resp = requests.put(signed["url"], data=data_bytes, headers=signed["headers"], timeout=25)
        if resp.status_code in (200, 201, 204):
            if cfg["public_base_url"]:
                public_url = f"{cfg['public_base_url']}/{clean_key}"
            else:
                public_url = f"{cfg['endpoint']}/{cfg['bucket']}/{clean_key}"
            return {
                "ok": True,
                "url": public_url,
                "key": clean_key,
                "provider": cfg["provider"],
            }
        return {
            "ok": False,
            "error": f"{cfg['provider'].upper()} upload failed (HTTP {resp.status_code}): {resp.text[:180]}",
        }
    except Exception as exc:
        return {
            "ok": False,
            "error": f"{cfg['provider'].upper()} connection error: {exc}",
        }
