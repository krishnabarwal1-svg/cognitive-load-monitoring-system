# Wearable Sensor-Based Cognitive Load Monitoring System

A low-cost IoT system that reads three body signals (skin response, skin temperature and heart rate), shows them on a live web dashboard, and uses Google Gemini AI to explain in plain language whether the readings suggest **Normal**, **Moderate** or **High** stress.

> Capstone project, B.Tech Electronics and Communication Engineering, MIT World Peace University, Pune (2026–27).

![Dashboard](docs/dashboard.jpg)

---

## Why this project

When we study or work hard, the brain carries a "cognitive load". It is usually measured with surveys or by watching a person, which is slow and can't be done all the time. The body gives off signals under mental pressure: skin conductance changes, the heart beats faster and skin temperature shifts. These can be measured continuously.

The problem is that raw numbers like "GSR 1427" mean nothing to an ordinary user, and training a machine learning model needs a large labelled dataset that didn't exist for our sensors. This project solves that by sending the readings to a large language model, which returns a cautious stress category **and an explanation anyone can understand**, with no training data required.

## How it works

![System architecture](docs/architecture.jpg)

1. **Sensing:** a GSR sensor, an LM35 temperature sensor and a pulse (heart-rate) sensor are wired to an **ESP32** microcontroller.
2. **Cloud upload:** the ESP32 averages the GSR signal, converts the LM35 voltage to °C, calculates BPM, and uploads the values over Wi-Fi to a **Firebase Realtime Database** every 5 seconds.
3. **Dashboard:** a **Flask** web app reads the latest values and shows them as live cards with trend lines of the last 22 samples, refreshing every 5 seconds.
4. **AI analysis:** when the user clicks **Analyze Readings**, the app checks the data and sends it to **Google Gemini** with a carefully written prompt.
5. **Result:** Gemini returns a category (Normal / Moderate / High / Inconclusive) and a report with three parts: what each reading means, other possible causes, and simple recommendations (take a break, breathe slowly, drink water).

![Result page](docs/result.jpg)

## Features

- **Live dashboard** with GSR, temperature and heart-rate cards, trend charts and an optional 5-second live refresh
- **Explainable AI report** in plain language, not just a label
- **Safety-aware prompt:** the model is told not to invent thresholds or claim a diagnosis, and every report says it is an estimate, not medical advice
- **Input validation:** readings must be present, numeric and finite before any AI call is made; common field-name variations (`temp`, `heart_rate`, `heartbeat`) are accepted
- **Safe output:** the AI report is escaped, converted from Markdown to HTML and cleaned with **Bleach** to block cross-site scripting (XSS)
- **Clear error handling:** if Firebase or Gemini fails, the user sees a helpful message instead of a crash

## Results

The system was tested end to end with 10 readings: 6 taken while relaxed and 4 after a short stressful task.

| Condition | Normal | Moderate | High |
|---|---|---|---|
| Relaxed (6 readings) | 6 | 0 | 0 |
| Stressed (4 readings) | 0 | 2 | 2 |

- Every relaxed reading was classed **Normal**; every stressed reading was classed **Moderate or High**.
- Average time from clicking "Analyze" to seeing the report: **4.8 seconds** (range 4.2–5.3 s).

![Mean readings, relaxed vs stressed](docs/results_chart.jpg)

## Hardware

| Component | ESP32 pin | Purpose |
|---|---|---|
| ESP32 DevKit V1 | – | Reads sensors (12-bit ADC) and uploads over Wi-Fi |
| Grove GSR sensor | GPIO 34 | Galvanic skin response (skin conductance) |
| LM35 (via 10k/20k voltage divider) | GPIO 35 | Skin temperature (10 mV per °C) |
| Pulse sensor | GPIO 32 | Heart rate (BPM), using the PulseSensor Playground library |

## Tech stack

- **Hardware:** ESP32 (Arduino C++), GSR sensor, LM35, pulse sensor
- **Cloud:** Firebase Realtime Database
- **Backend:** Python, Flask, Firebase Admin SDK, Google Gen AI SDK (Gemini)
- **Frontend:** HTML5, CSS3, JavaScript (Jinja2 templates)
- **Security:** Markdown + Bleach sanitisation, secrets kept out of the repository

## Project structure

```
├── app.py               # Flask app: Firebase read, validation, Gemini analysis, routes
├── esp32/
│   └── cognitive_load_esp32/
│       ├── cognitive_load_esp32.ino   # ESP32 firmware: read sensors, upload to Firebase
│       └── secrets.example.h          # Template for Wi-Fi and Firebase settings
├── config.example.py    # Template for your own config.py (API key, database URL)
├── requirements.txt     # Python dependencies
├── templates/
│   ├── index.html       # Live dashboard
│   └── result.html      # Stress analysis result page
├── static/
│   └── style.css        # Styling
└── docs/                # Images used in this README
```

## Run it yourself

1. **Clone and install**
   ```bash
   git clone https://github.com/krishnabarwal1-svg/cognitive-load-monitoring-system.git
   cd cognitive-load-monitoring-system
   pip install -r requirements.txt
   ```
2. **Set up Firebase:** create a Firebase project with a Realtime Database, then download a service account key (Project settings → Service accounts) and save it as `firebase_config.json` in this folder.
3. **Get a Gemini API key** from [Google AI Studio](https://aistudio.google.com/apikey).
4. **Create your config:** copy `config.example.py` to `config.py` and fill in your API key and database URL.
5. **Run**
   ```bash
   python app.py
   ```
   Open http://127.0.0.1:5000 in your browser.

### ESP32

1. Open `esp32/cognitive_load_esp32/cognitive_load_esp32.ino` in the Arduino IDE (ESP32 board package installed).
2. Install the libraries **Firebase ESP32 Client** (by Mobizt) and **PulseSensor Playground**.
3. Copy `secrets.example.h` to `secrets.h` in the same folder and fill in your Wi-Fi name, password, Firebase host and database secret.
4. Upload to the ESP32. It writes readings to the `sensor_data` node like this:

```json
{ "gsr": 1427, "temperature": 32.5, "bpm": 74 }
```

## Limitations and future work

- This is an **experimental estimate, not a medical device**. It has not been clinically validated.
- GSR, temperature and heart rate show physical arousal but cannot tell mental stress apart from exercise, room temperature or caffeine.
- The GSR value is a raw, uncalibrated reading, and the system doesn't yet use each person's own baseline.
- It needs an internet connection for Firebase and Gemini.

**Next steps:** collect a labelled dataset and compare against stress questionnaires (NASA-TLX, PSS), train and compare classifiers (MLP, SVM, Random Forest, XGBoost), add alerts (email/SMS/push), and build a PCB with a wearable enclosure.
