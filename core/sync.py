# ==============================================================================
# Designed, Planned & Developed by Ejaj Mahmud
# Portfolio Image Generator - Enterprise Web & Asset Automation Pipeline
# Copyright (c) 2026 Shinjiru Technology Sdn. Bhd. All rights reserved.
# ==============================================================================

import os
import json
import base64
import urllib.request
import urllib.parse
import ssl
from typing import Dict, Any, Optional

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXPORTS_DIR = os.path.join(BASE_DIR, "exports")
SYNC_CONFIG_FILE = os.path.join(EXPORTS_DIR, "sync_settings.json")

# Official 22 industries recognized on Shinjiru Web Design Portfolio page
SHINJIRU_INDUSTRIES = [
    "Argiculture & Animals",
    "Automotive & Transportation",
    "Business & Services",
    "Creative & Design",
    "Consultancy",
    "Community",
    "Education",
    "Engineering",
    "Events & Entertainment",
    "Factory & Machinery",
    "Fashion & Beauty",
    "Film & TV",
    "Finance & Law",
    "Food & Drinks",
    "Health & Medical",
    "Logistics",
    "Music & Bands",
    "Oils & Gas & Marine",
    "Printing",
    "Real Estate & Construction",
    "Sport & Fitness",
    "Technology & Apps"
]

SHINJIRU_WEBSITE_TYPES = [
    "Business",
    "E-commerce",
    "Consultancy"
]

INDUSTRY_NORMALIZATION = {
    "food & baverage": "Food & Drinks",
    "food & beverage": "Food & Drinks",
    "food and beverage": "Food & Drinks",
    "food & drinks": "Food & Drinks",
    "food": "Food & Drinks",
    "logistic": "Logistics",
    "logistics": "Logistics",
    "argiculture & animals": "Argiculture & Animals",
    "agriculture & animals": "Argiculture & Animals",
    "agriculture": "Argiculture & Animals",
    "argiculture": "Argiculture & Animals",
    "automotive & transportation": "Automotive & Transportation",
    "automotive": "Automotive & Transportation",
    "transportation": "Automotive & Transportation",
    "business & services": "Business & Services",
    "creative & design": "Creative & Design",
    "creative": "Creative & Design",
    "design": "Creative & Design",
    "consultancy": "Consultancy",
    "community": "Community",
    "education": "Education",
    "engineering": "Engineering",
    "events & entertainment": "Events & Entertainment",
    "events": "Events & Entertainment",
    "entertainment": "Events & Entertainment",
    "factory & machinery": "Factory & Machinery",
    "factory": "Factory & Machinery",
    "machinery": "Factory & Machinery",
    "fashion & beauty": "Fashion & Beauty",
    "fashion": "Fashion & Beauty",
    "beauty": "Fashion & Beauty",
    "film & tv": "Film & TV",
    "film": "Film & TV",
    "finance & law": "Finance & Law",
    "finance": "Finance & Law",
    "law": "Finance & Law",
    "health & medical": "Health & Medical",
    "health": "Health & Medical",
    "medical": "Health & Medical",
    "music & bands": "Music & Bands",
    "music": "Music & Bands",
    "oils & gas & marine": "Oils & Gas & Marine",
    "oil & gas": "Oils & Gas & Marine",
    "oils & gas": "Oils & Gas & Marine",
    "printing": "Printing",
    "real estate & construction": "Real Estate & Construction",
    "real estate": "Real Estate & Construction",
    "construction": "Real Estate & Construction",
    "sport & fitness": "Sport & Fitness",
    "sports": "Sport & Fitness",
    "fitness": "Sport & Fitness",
    "technology & apps": "Technology & Apps",
    "technology": "Technology & Apps",
    "tech": "Technology & Apps"
}

def normalize_industry(cat: Optional[str]) -> str:
    """
    Normalizes any user-typed or imported category to match Shinjiru's exact 22 filter options.
    """
    if not cat:
        return "Business & Services"
    raw = cat.strip()
    cleaned = raw.lower()
    if raw in SHINJIRU_INDUSTRIES:
        return raw
    for pattern, target in INDUSTRY_NORMALIZATION.items():
        if cleaned == pattern or cleaned.startswith(pattern) or pattern in cleaned:
            return target
    return raw

def normalize_website_type(wt: Optional[str]) -> str:
    """
    Normalizes website type to match Shinjiru's filter options (Business, E-commerce, Consultancy).
    """
    if not wt:
        return "Business"
    cleaned = wt.strip().lower()
    if "e-comm" in cleaned or "ecommerce" in cleaned or "shop" in cleaned or "store" in cleaned:
        return "E-commerce"
    if "consult" in cleaned:
        return "Consultancy"
    return "Business"

DEFAULT_SETTINGS = {
    "target_site": "https://www.shinjiru.com.my",
    "portfolio_page_url": "https://www.shinjiru.com.my/web-design/web-design-portfolio/",
    "sync_endpoint": "https://www.shinjiru.com.my/wp-json/shinjiru-portfolio/v1/sync",
    "rollback_endpoint": "https://www.shinjiru.com.my/wp-json/shinjiru-portfolio/v1/rollback",
    "health_endpoint": "https://www.shinjiru.com.my/wp-json/shinjiru-portfolio/v1/health",
    "secret_token": "shj_b56790ebd7765d6c1a33b59ed6f5e32c596813cbd6fb42db",
    "auto_publish_on_approve": True
}

def get_sync_settings() -> Dict[str, Any]:
    os.makedirs(EXPORTS_DIR, exist_ok=True)
    if os.path.exists(SYNC_CONFIG_FILE):
        try:
            with open(SYNC_CONFIG_FILE, "r", encoding="utf-8") as f:
                saved = json.load(f)
                settings = dict(DEFAULT_SETTINGS)
                settings.update(saved)
                # Auto-heal legacy wwwdev endpoints if target is production
                target = settings.get("target_site", "").rstrip("/")
                if "shinjiru.com.my" in target and "wwwdev" not in target:
                    if "wwwdev" in settings.get("rollback_endpoint", ""):
                        settings["rollback_endpoint"] = f"{target}/wp-json/shinjiru-portfolio/v1/rollback"
                    if "wwwdev" in settings.get("health_endpoint", ""):
                        settings["health_endpoint"] = f"{target}/wp-json/shinjiru-portfolio/v1/health"
                    if "wwwdev" in settings.get("sync_endpoint", ""):
                        settings["sync_endpoint"] = f"{target}/wp-json/shinjiru-portfolio/v1/sync"
                return settings
        except Exception:
            return dict(DEFAULT_SETTINGS)
    return dict(DEFAULT_SETTINGS)

def save_sync_settings(new_settings: Dict[str, Any]) -> Dict[str, Any]:
    current = get_sync_settings()
    current.update(new_settings)

    # Automatically synchronize rollback and health endpoints
    target = current.get("target_site", "").rstrip("/")
    if target:
        if not current.get("rollback_endpoint") or ("wwwdev" in current.get("rollback_endpoint", "") and "wwwdev" not in target):
            current["rollback_endpoint"] = f"{target}/wp-json/shinjiru-portfolio/v1/rollback"
        if not current.get("health_endpoint") or ("wwwdev" in current.get("health_endpoint", "") and "wwwdev" not in target):
            current["health_endpoint"] = f"{target}/wp-json/shinjiru-portfolio/v1/health"
        if not current.get("sync_endpoint") or ("wwwdev" in current.get("sync_endpoint", "") and "wwwdev" not in target):
            current["sync_endpoint"] = f"{target}/wp-json/shinjiru-portfolio/v1/sync"
    elif current.get("sync_endpoint"):
        base_endpoint = current["sync_endpoint"].rsplit("/", 1)[0]
        current["rollback_endpoint"] = f"{base_endpoint}/rollback"
        current["health_endpoint"] = f"{base_endpoint}/health"

    os.makedirs(EXPORTS_DIR, exist_ok=True)
    with open(SYNC_CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(current, f, indent=2)
    return current

def _get_ssl_context():
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx

def check_sync_health() -> Dict[str, Any]:
    settings = get_sync_settings()
    endpoint = settings.get("health_endpoint")
    token = settings.get("secret_token")
    
    try:
        req = urllib.request.Request(
            endpoint,
            headers={
                "User-Agent": "PortfolioStudio/1.0",
                "X-Shinjiru-Sync-Token": token
            }
        )
        with urllib.request.urlopen(req, context=_get_ssl_context(), timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return {
                "success": True,
                "status_code": resp.status,
                "data": data,
                "target_site": settings.get("target_site"),
                "portfolio_page_url": settings.get("portfolio_page_url")
            }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "target_site": settings.get("target_site")
        }

def sync_showcase_to_shinjiru(
    slug: str,
    title: str,
    url: str,
    industry: str,
    website_type: str,
    webp_path: str
) -> Dict[str, Any]:
    """
    Uploads and syncs an approved showcase to Shinjiru Web Design Portfolio.
    """
    settings = get_sync_settings()
    sync_url = settings.get("sync_endpoint")
    token = settings.get("secret_token")

    if not os.path.exists(webp_path):
        raise FileNotFoundError(f"Portfolio WebP asset not found at: {webp_path}")

    with open(webp_path, "rb") as img_f:
        webp_bytes = img_f.read()
        b64_str = base64.b64encode(webp_bytes).decode("utf-8")

    norm_industry = normalize_industry(industry)
    norm_type = normalize_website_type(website_type)

    payload = {
        "title": title.strip(),
        "url": url.strip(),
        "industry": norm_industry,
        "website_type": norm_type,
        "slug": slug.strip(),
        "image_base64": b64_str
    }

    req = urllib.request.Request(
        sync_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "X-Shinjiru-Sync-Token": token,
            "User-Agent": "PortfolioStudio/1.0"
        }
    )

    with urllib.request.urlopen(req, context=_get_ssl_context(), timeout=30) as resp:
        res = json.loads(resp.read().decode("utf-8"))
        res["portfolio_page_url"] = settings.get("portfolio_page_url")
        return res

def rollback_showcase_from_shinjiru(slug: str, remote_url: Optional[str] = None) -> Dict[str, Any]:
    """
    Rolls back and unpublishes a showcase from Shinjiru Web Design Portfolio.
    Auto-detects 404 (already deleted) and handles host discrepancies gracefully.
    """
    settings = get_sync_settings()
    rb_url = settings.get("rollback_endpoint")
    token = settings.get("secret_token")

    # If the showcase was originally synced to another site, prefer the proper rollback endpoint
    if remote_url and "shinjiru.com.my" in remote_url:
        parsed = urllib.parse.urlparse(remote_url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        rb_url = f"{origin}/wp-json/shinjiru-portfolio/v1/rollback"

    payload = {"slug": slug.strip(), "sync_token": token}

    req = urllib.request.Request(
        rb_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "X-Shinjiru-Sync-Token": token,
            "Authorization": f"Bearer {token}",
            "User-Agent": "PortfolioStudio/1.0"
        }
    )

    try:
        with urllib.request.urlopen(req, context=_get_ssl_context(), timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        # If remote site returns 404 (not found), item is already unlinked/absent on WordPress
        if e.code == 404:
            return {
                "success": True,
                "message": f"Showcase '{slug}' was already unlinked or not present on remote site. Status reset to draft.",
                "already_unlinked": True
            }
        # If obsolete dev site or 401 Unauthorized on a legacy endpoint
        body = ""
        try:
            body = e.read().decode("utf-8")
        except Exception:
            pass
        raise RuntimeError(f"Remote rollback error ({e.code}): {body or e.reason}")
