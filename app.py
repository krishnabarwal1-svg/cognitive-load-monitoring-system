
import logging
import re
import math
from pathlib import Path
from html import escape

import bleach
import firebase_admin
import markdown

from firebase_admin import credentials, db
from flask import Flask, render_template
from google import genai

import config


# ============================================
# APPLICATION SETUP
# ============================================

BASE_DIR = Path(__file__).resolve().parent

app = Flask(__name__)
app.logger.setLevel(logging.INFO)


# ============================================
# FIREBASE INITIALIZATION
# ============================================

def initialize_firebase():
    if (
        not config.FIREBASE_DATABASE_URL
        or "YOUR_FIREBASE_DATABASE_URL" in config.FIREBASE_DATABASE_URL
    ):
        raise RuntimeError(
            "Enter your Firebase URL in config.py."
        )

    credentials_path = BASE_DIR / config.FIREBASE_CREDENTIALS_FILE

    if not credentials_path.is_file():
        raise FileNotFoundError(
            f"Firebase credentials not found: {credentials_path}"
        )

    if not firebase_admin._apps:
        firebase_credential = credentials.Certificate(
            str(credentials_path)
        )

        firebase_admin.initialize_app(
            firebase_credential,
            {"databaseURL": config.FIREBASE_DATABASE_URL}
        )


# ============================================
# GEMINI INITIALIZATION
# ============================================

def initialize_gemini():
    if (
        not config.GEMINI_API_KEY
        or "YOUR_GEMINI_API_KEY" in config.GEMINI_API_KEY
    ):
        raise RuntimeError(
            "Enter your Gemini API key in config.py."
        )

    return genai.Client(
        api_key=config.GEMINI_API_KEY
    )


initialize_firebase()
gemini_client = initialize_gemini()


# ============================================
# FETCH SENSOR READINGS
# ============================================

def get_sensor_data():
    raw_data = db.reference(
        config.FIREBASE_DATA_PATH
    ).get()

    if not isinstance(raw_data, dict):
        return None

    return {
        "gsr": raw_data.get(
            "gsr", raw_data.get("GSR")
        ),

        "temperature": raw_data.get(
            "temperature",
            raw_data.get(
                "temperature",
                raw_data.get("temp")
            )
        ),

        "bpm": raw_data.get(
            "bpm",
            raw_data.get(
                "bpm",
                raw_data.get(
                    "heart_rate",
                    raw_data.get("heartbeat")
                )
            )
        ),

        "timestamp": raw_data.get("timestamp")
    }


def valid_readings(data):
    if not isinstance(data, dict):
        return False

    for field in (
        "gsr",
        "temperature",
        "bpm"
    ):
        value = data.get(field)

        if value is None or isinstance(value, bool):
            return False

        try:
            number = float(value)
        except (ValueError, TypeError):
            return False

        if not math.isfinite(number):
            return False

    return True


# ============================================
# GEMINI ANALYSIS
# ============================================

def get_stress_analysis(data):
    prompt = f"""
You are assisting with an educational Cognitive Load
Monitoring System.

Sensor readings:
- GSR: {data['gsr']}
- Temperature: {data['temperature']} degrees Celsius
- Heart rate: {data['bpm']} BPM

Return exactly one first-line category in this format:

STRESS_LEVEL: Normal

Replace Normal with exactly one of:
Normal, Moderate, High, or Inconclusive.

Category guidance:
- Normal: The readings do not establish a clear pattern of
  elevated physiological arousal.
- Moderate: The readings may suggest increased physiological
  arousal, but other explanations are possible.
- High: The readings may suggest stronger physiological arousal.
- Inconclusive: The units, calibration, context or readings are
  insufficient to support even a cautious category.

Do not invent universal GSR thresholds or a clinical score.
Do not claim these readings prove mental stress.
Consider physical activity, environment, sensor accuracy and
individual baseline.

After the first line, write a Markdown report with these headings:

## Sensor Interpretation
Explain the possible meaning and limitations of each reading.

## Possible Contributing Factors
Explain other possible influences on the readings.

## Recommendations
Suggest safe, practical options such as slow breathing,
a short break, relaxation and reducing distractions.

## Important Note
Explain that this is an experimental estimate, not a medical
diagnosis or validated measurement of cognitive load.
Recommend professional advice for persistent or concerning symptoms.
"""

    # Official Gemini Interactions API
    interaction = gemini_client.interactions.create(
        model=config.GEMINI_MODEL,
        input=prompt
    )

    report_text = getattr(
        interaction, "output_text", None
    )

    if not report_text:
        raise ValueError(
            "Gemini returned an empty analysis."
        )

    # Read the category returned by Gemini.
    match = re.search(
        r"^\s*STRESS_LEVEL\s*:\s*"
        r"(Normal|Moderate|High|Inconclusive)\s*$",
        report_text,
        re.IGNORECASE | re.MULTILINE
    )

    if match:
        stress_level = match.group(1).capitalize()
        report_text = (
            report_text[:match.start()]
            + report_text[match.end():]
        ).strip()
    else:
        stress_level = "Unavailable"

    # Escape generated HTML before Markdown rendering.
    safe_source = escape(report_text)

    rendered_report = markdown.markdown(
        safe_source,
        extensions=["extra"]
    )

    allowed_tags = [
        "p", "h2", "h3", "h4",
        "ul", "ol", "li", "strong",
        "em", "blockquote", "code",
        "pre", "hr", "br"
    ]

    safe_report = bleach.clean(
        rendered_report,
        tags=allowed_tags,
        attributes={},
        strip=True
    )

    return {
        "stress_level": stress_level,
        "report": safe_report
    }


# ============================================
# DASHBOARD
# ============================================

@app.route("/")
def index():
    try:
        data = get_sensor_data()

        return render_template(
            "index.html",
            data=data,
            readings_available=valid_readings(data),
            error=None
        )

    except Exception:
        app.logger.exception(
            "Failed to retrieve Firebase sensor data"
        )

        return render_template(
            "index.html",
            data=None,
            readings_available=False,
            error=(
                "Unable to retrieve sensor readings. "
                "Check Firebase configuration and connectivity."
            )
        ), 500


# ============================================
# RESULT PAGE
# ============================================

@app.route("/result")
def result():
    try:
        data = get_sensor_data()

    except Exception:
        app.logger.exception(
            "Failed to retrieve Firebase sensor data"
        )

        return render_template(
            "result.html",
            data=None,
            stress_level=None,
            suggestion=None,
            error="Unable to retrieve sensor data from Firebase."
        ), 500

    if not valid_readings(data):
        return render_template(
            "result.html",
            data=data,
            stress_level=None,
            suggestion=None,
            error=(
                "Sensor readings are missing or invalid. "
                "Check your Firebase node and field names."
            )
        ), 400

    try:
        analysis = get_stress_analysis(data)

        return render_template(
            "result.html",
            data=data,
            stress_level=analysis["stress_level"],
            suggestion=analysis["report"],
            error=None
        )

    except Exception:
        app.logger.exception(
            "Gemini stress analysis failed"
        )

        return render_template(
            "result.html",
            data=data,
            stress_level=None,
            suggestion=None,
            error=(
                "AI analysis failed. Check your Gemini API key, "
                "model availability, SDK version and connection."
            )
        ), 502


# ============================================
# START FLASK
# ============================================

if __name__ == "__main__":
    app.run(debug=True)
