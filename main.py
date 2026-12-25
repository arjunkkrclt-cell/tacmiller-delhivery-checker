

import os
import re
import json
import urllib.parse
import urllib.request
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="TACMILLER Delivery Checker")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://tacmiller.com",
        "https://www.tacmiller.com"
    ],
    allow_methods=["GET"],
    allow_headers=["*"]
)

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/api/delhivery/serviceability")
def check_delivery(pin: str):
    if not re.fullmatch(r"\d{6}", pin):
        raise HTTPException(400, "Enter a valid 6-digit PIN code.")

    token = os.getenv("DELHIVERY_API_TOKEN")
    if not token:
        raise HTTPException(503, "Delivery checker is not configured.")

    url = (
        "https://track.delhivery.com/c/api/pin-codes/json/?"
        + urllib.parse.urlencode({"filter_codes": pin})
    )

    request = urllib.request.Request(
        url,
        headers={
            "Authorization": "Token " + token,
            "Accept": "application/json"
        }
    )

    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            data = json.loads(response.read().decode())
    except Exception:
        raise HTTPException(502, "Delhivery service temporarily unavailable.")

    codes = data.get("delivery_codes", [])

    if not codes:
        return {
            "pin": pin,
            "serviceable": False,
            "message": "Delivery unavailable for this PIN code."
        }

    postal = codes[0].get("postal_code", {})
    prepaid = str(postal.get("pre_paid", "")).upper() == "Y"
    cod = str(postal.get("cash", "")).upper() == "Y"
    serviceable = (prepaid or cod) and postal.get("remarks", "").lower() != "embargo"

    return {
        "pin": pin,
        "serviceable": serviceable,
        "prepaid": prepaid,
        "cod": cod,
        "city": postal.get("city", ""),
        "message": (
            "Delivery available!"
            if serviceable else
            "Delivery unavailable for this PIN code."
        ),
        "estimated_delivery": None
    }
