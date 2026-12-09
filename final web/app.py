from flask import Flask, render_template, request, redirect, session, url_for
import sqlite3
import joblib
import re
from datetime import datetime
import pytesseract
from PIL import Image
import fitz  # PyMuPDF
import os
import re
from flask import jsonify
import pdfkit
from flask import make_response
from datetime import datetime


app = Flask(__name__)
app.secret_key = "maternal_secret_key"
import pytesseract
import os

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

os.environ["TESSDATA_PREFIX"] = r"C:\Program Files\Tesseract-OCR\tessdata"

# ================= LOAD ML MODEL =================
# here we load the trained models
model = joblib.load("maternal_health_model.joblib")
label_encoder = joblib.load("label_encoder.joblib")

# ================= DATABASE =================
def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row 
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        email TEXT PRIMARY KEY,
        first_name TEXT,
        last_name TEXT,
        password TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS health_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT,
        timestamp TEXT,
        age REAL,
        gestational_week REAL,
        systolic REAL,
        diastolic REAL,
        sugar REAL,
        temp REAL,
        heart_rate REAL,
        height REAL,
        weight REAL,
        risk TEXT
    )
    """)

    conn.commit()
    conn.close()

init_db()
def has_any_vital(vitals: dict) -> bool:
    """
    Returns True if at least one vital is present.
    """
    return any(v is not None for v in vitals.values())

DIET_RULES = {

"First Trimester": {

"bmi_low": """Low BMI limits fetal nutrient supply, so calorie-dense and protein-rich foods are essential.
1. Eat small, frequent meals every 2–3 hours to manage nausea and ensure calorie intake.
2. Include dairy products like milk, yogurt, and cheese to support early fetal bone development.
3. Consume nuts and seeds for healthy fats and sustained energy.
4. Add bananas and whole grains to provide easy-to-digest carbohydrates and potassium.""",

"bmi_normal": """1. Eat balanced meals with carbohydrates, protein, and healthy fats.\n"
2. Avoid skipping meals to manage nausea and energy levels.
3. Include dairy or alternatives for calcium needs.
4. Prefer home-cooked meals over processed foods.""",

"bmi_high": """High BMI in early pregnancy increases future BP and diabetes risk, requiring calorie control and fiber-rich foods.
1. Focus on high-fiber foods like vegetables, fruits, and whole grains to improve digestion.
2. Choose lean protein sources such as lentils, eggs, fish, and chicken.
3. Avoid fried, sugary, and processed foods to prevent excessive weight gain.
4. Control portion sizes while maintaining balanced meals.""",

"bp_low": """Low blood pressure in early pregnancy can cause dizziness and reduced uterine blood flow, requiring hydration and balanced salt intake.
1. Increase fluid intake to maintain adequate blood volume.
2. Include light salty snacks like soups or crackers to support blood pressure.
3. Eat regular meals to avoid dizziness caused by sudden drops in BP.
4. Avoid long gaps between meals to stabilize circulation.""",

"bp_normal": """"1. Maintain a balanced salt intake using home-cooked meals.
2. Include potassium-rich foods like bananas and spinach.
3. Stay hydrated with water and natural fluids.
4. Eat regular meals to keep blood pressure stable.""",

"bp_high": """During the first trimester, high blood pressure stresses early placental development, so foods must reduce salt and inflammation naturally.
1. Reduce salt intake to prevent fluid retention and hypertension.
2. Avoid processed and packaged foods that are high in sodium.
3. Include potassium-rich foods like bananas, spinach, and sweet potatoes.
4. Stay well hydrated to support kidney function.""",

"sugar_low": """Low sugar reduces energy to the developing embryo and must be stabilized with frequent nutritious meals.
1. Eat frequent meals with a mix of carbohydrates and protein.
2. Include complex carbs like oats and brown rice for steady glucose release.
3. Avoid skipping meals to prevent hypoglycemia.
4. Carry healthy snacks such as fruits or nuts.""",

"sugar_normal": """"1. Choose complex carbohydrates like whole grains.
2. Include protein with every meal to stabilize glucose levels.
3. Limit sugary snacks and desserts.
4. Eat meals at consistent times each day""",

"sugar_high": """High sugar levels in early pregnancy increase miscarriage and fetal growth risks, requiring strict glucose-friendly food choices.
1. Choose low-glycemic index foods to avoid sugar spikes.
2. Avoid refined sugar, sweets, and sugary drinks.
3. Increase intake of vegetables and whole grains.
4. Pair carbohydrates with protein to slow glucose absorption.""",

"hr_low": """Low pulse reflects fatigue and weak circulation needing iron-rich foods.
1. Ensure adequate calorie intake to support metabolic needs.
2. Consume iron-rich foods like leafy greens and legumes to prevent anemia.
3. Include vitamin C to improve iron absorption.
4. Avoid excessive fatigue by eating regularly.""",

"hr_normal": """1. Eat nutrient-dense foods to meet increased metabolic demands.
2. Include iron-rich foods to support oxygen transport.
3. Avoid excessive caffeine intake.
4. Maintain regular meal patterns.""",

"hr_high": """High pulse rate early in pregnancy may indicate stress, dehydration, or anemia requiring mineral support.

1. Maintain proper hydration to reduce heart strain.
2. Avoid caffeine and stimulant beverages.
3. Eat light meals to prevent digestive stress.
4. Include magnesium-rich foods like nuts and seeds for heart regulation.""",

"temp_low": """Low body temperature suggests low metabolism or immunity requiring warming foods.
1. Drink warm fluids such as soups and herbal teas.
2. Eat balanced meals to maintain body heat.
3. Avoid cold and raw foods.
4. Include warming spices like ginger in moderation. """,

"temp_normal": """1. Eat freshly prepared, balanced meals.
2. Stay hydrated throughout the day.
3. Avoid extremely hot or cold foods.
4. Maintain regular eating times.""",

"temp_high": """Fever or heat stress in early pregnancy can affect embryo development and must be managed with cooling hydration.
1. Increase water intake to regulate body temperature.
2. Consume cooling foods like cucumber and watermelon.
3. Avoid spicy and oily foods.
4. Eat light meals to reduce metabolic heat."""
},
"Second Trimester": {

"bmi_low": """Low BMI during this growth phase can limit baby’s development, so nutrient-dense foods must be increased safely.
1. Increase protein intake to support fetal growth.Eating five to six balanced meals daily ensures steady calorie and protein supply.
2. Include healthy fats such as avocados and nuts.
3. Eat iron-rich foods to support increased blood volume.Milk, paneer, nuts, seeds, bananas, dates, and ghee help healthy weight gain and improve maternal strength.
4. Add calorie-dense but nutritious snacks.""",

"bmi_normal": """1. Increase protein intake to support fetal growth.
2. Include healthy fats like nuts, seeds, and avocados.
3. Balance calorie intake with activity levels.
4. Avoid excessive junk food consumption.""",

"bmi_high": """High BMI in the second trimester increases the risk of BP, diabetes, and delivery complications, so calorie control must be gentle but consistent.

1. Practice portion control while maintaining nutrition.Lean proteins such as paneer, curd, sprouts, and dals support fetal growth without excess fat gain.
2. Eat balanced meals with adequate fiber.
3. Avoid excess sugar and refined carbs. Avoid fried snacks, sweets, refined flour foods, and sugary beverages.
4. Choose healthy cooking methods like steaming or grilling.Fiber-rich foods like vegetables, soups, salads, fruits, and dal improve digestion and prevent overeating.""",

"bp_low": """
1. Increase water and electrolyte intake.
2. Eat frequent meals.
3. Include salt if advised.
4. Avoid sudden posture changes.""",

"bp_normal": """1. Continue moderate salt intake through home-cooked foods.
2. Eat potassium-rich fruits and vegetables.
3. Drink adequate fluids throughout the day.
4. Eat at regular intervals to maintain BP stability.""",

"bp_high": """During the second trimester, high blood pressure can affect placental blood flow and baby’s oxygen supply, so sodium and fat intake must be controlled carefully.
1. Follow a low-sodium diet.Vegetables such as bottle gourd, ridge gourd, pumpkin, and cucumber help reduce water retention and support healthy blood pressure regulation.
2. Include potassium-rich fruits and vegetables.Whole grains like oats, jowar, and brown rice provide slow-release energy without stressing the cardiovascular system.
3. Avoid processed foods. Avoid pickles, papad, packaged snacks, bakery items, and excess salt because they worsen hypertension during pregnancy.
4. Stay hydrated and monitor BP regularly.""",

"sugar_low": """Low sugar in the second trimester causes fatigue and poor concentration, which can affect daily functioning and baby’s energy supply.
1. Include protein with every meal.
2. Choose whole grains for sustained energy.
3. Eat small snacks between meals.Eating every two to three hours prevents sudden sugar drops. Avoid long fasting, skipping breakfast, and eating only light foods without carbohydrates.
"4. Avoid refined sugars.Bananas, jaggery water, sweet potatoes, and peanut chikki provide safe and quick glucose energy.""",

"sugar_normal": """1. Choose whole grains and fiber-rich foods.
"2. Pair carbohydrates with protein and healthy fats.
"3. Limit refined sugar intake.
"4. Maintain consistent meal timing.""",

"sugar_high": """High blood sugar in mid-pregnancy increases the risk of gestational diabetes and excessive fetal growth, so diet must control glucose absorption.
1. Consume low-GI carbohydrates.Bitter gourd, fenugreek seeds, and leafy vegetables improve insulin sensitivity naturally.
2. Avoid sweetened beverages. Avoid sweets, white rice, bakery items, sweetened drinks, and fruits like mango and chikoo that spike glucose rapidly.
3. Increase fiber intake.Whole wheat roti, oats, millets, and sprouts digest slowly and keep sugar levels stable after meals.
4. Monitor carbohydrate portions.""",

"hr_low": """Low pulse rate may reflect fatigue or low circulation and requires iron-rich and energy-supporting foods.
1. Ensure adequate iron and calorie intake.Dates, raisins, pomegranate, beetroot, and nuts improve blood flow and oxygen supply.
2. Eat nutrient-dense meals.Regular meals and hydration keep the heart functioning steadily.
3. Avoid skipping meals- Avoid extreme fasting, dehydration, and inactivity.
4. Include foods rich in B-vitamins.""",

"hr_normal": """1. Ensure adequate iron and calorie intake.
2. Eat balanced meals to support cardiovascular demand.
3. Avoid stimulants like caffeine.
4. Do not skip meals.""",

"hr_high": """High heart rate in mid-pregnancy often indicates stress, anemia, or dehydration and must be supported nutritionally.
"1. Drink enough fluids throughout the day.
"2. Avoid caffeine,cola, energy drinks, and excess chocolate that overstimulate the heart.
"3. Practice relaxation while eating.Proper hydration and breathing exercises reduce strain on the heart.
"4. Eat smaller meals to reduce cardiac load.Bananas, spinach, oats, coconut water, and dates support electrolyte balance and heart rhythm stability.""",

"temp_low": """Low body temperature suggests poor circulation or weak immunity and requires warming, nourishing foods.
1. Consume warm meals and beverages.Warm milk, ginger tea, vegetable soups, and pepper rasam improve internal warmth and metabolism.
2. Avoid cold drinks, ice cream, and refrigerated foods.
3. Eat regularly to maintain metabolism. Adequate protein intake supports immune strength and temperature regulation.
4. Include warming foods like lentils.""",

"temp_normal": """1. Consume well-balanced meals with adequate hydration.
2. Avoid excessive spicy or oily foods.\
3. Eat freshly cooked foods.
4. Maintain regular meal schedules""",

"temp_high": """High body temperature during the second trimester may indicate infection or dehydration and should be supported with cooling hydration.
1. Eat water-rich fruits.
2. Avoid spicy, oily, fried, and junk foods that increase internal heat.
3. Drink fluids frequently.Coconut water, buttermilk, watermelon, orange, and muskmelon help regulate body heat naturally.
4. Choose light, easy-to-digest meals.Light, easily digestible foods reduce stress on the immune system."""
},
"Third Trimester": {

"bmi_low": """Low BMI in the third trimester may result in low birth weight, so calorie-dense, nutritious foods are necessary.
1. Eat nutrient-dense foods to support rapid fetal growth.Milk, paneer, nuts, seeds, dates, bananas, and ghee help increase healthy weight.
2. Include smoothies for easy calorie intake.
3. Consume calcium-rich foods for bone health.
4. Eat frequent small meals to avoid fullness.""",

"bmi_normal": """1. Eat small, frequent balanced meals to avoid discomfort.
2. Include fiber-rich foods to reduce constipation.
3. Ensure adequate calcium and protein intake.
4. Avoid overeating.""",

"bmi_high": """High BMI in late pregnancy increases labor and delivery complications, so weight control must continue gently.
Eat small, frequent meals.
2. Increase fiber to reduce constipation.Vegetables, soups, fruits, dal, and curd support digestion and satiety.
3. Avoid fried foods, sweets, and refined flour items.
4. Focus on balanced nutrition.""",

"bp_low": """" Low BP late in pregnancy can cause weakness and reduced placental blood flow, so hydration and mineral intake are essential.
1. Increase fluid intake. Lemon water with rock salt and coconut water improve blood volume and circulation
2. Eat small meals regularly.Dates, figs, and raisins provide natural energy and iron support.
3. Include light salt if advised.
4. Avoid long periods of standing.Avoid skipping meals and dehydration.""",

"bp_normal": """1. Maintain moderate salt intake through fresh foods.
2. Stay well hydrated to reduce swelling.
3. Eat potassium-rich foods regularly.
4. Avoid processed and packaged foods.""",

"bp_high": """High blood pressure in the third trimester increases the risk of preeclampsia and preterm complications, requiring strict salt control.
1. Strictly limit salt intake.Whole grains and high-fiber foods prevent sudden pressure and sugar spikes.
2. Avoid salty snacks, pickles, papad, bakery foods, and fried items.
3. Increase intake of fresh vegetables.Vegetables like lauki, tori, cucumber, and pumpkin reduce fluid retention and help regulate pressure.
4. Drink adequate water.""",

"sugar_low": """Low sugar late in pregnancy causes fatigue and weakness and must be corrected with regular balanced meals.
1. Eat frequent healthy snacks.
2. Combine carbs with protein.Bananas, jaggery water, and sweet potatoes provide quick and safe glucose energy.
3. Avoid skipping meals. Eating small, frequent meals prevents sudden drops.
4. Keep quick healthy snacks handy.""",

"sugar_normal": """1. Distribute carbohydrate intake evenly across meals.
2. Choose low to moderate glycemic foods.
3. Avoid sugary drinks and desserts.
4. Include protein and fiber in meals.""",

"sugar_high": """High sugar in the third trimester increases the risk of large baby size and delivery difficulties, so glucose control is critical.
1.Control carbohydrate portions.Whole grains, sprouts, dal, and vegetables provide steady energy without sugar spikes.
2. Avoid refined sugars.Bitter gourd and fenugreek seeds support insulin sensitivity naturally.
3. Choose whole grains.
4. Spread carbs evenly across meals.""",

"hr_low": """Low heart rate late in pregnancy reflects fatigue and reduced circulation and requires iron-rich foods.
1. Ensure adequate healthy calorie intake.
2. Avoid exhaustion and long fasting periods.
3. Eat iron-rich foods. Pomegranate, beetroot, raisins, and nuts improve oxygen delivery.
4. Maintain regular meals.Avoid extreme fasting and dehydration.""",

"hr_normal": """1. Eat nutrient-rich meals to meet increased energy needs.
2. Avoid long fasting periods.
3. Limit caffeine intake.
4. Eat at consistent times daily.""",

"hr_high": """High pulse in the third trimester indicates stress or dehydration and must be stabilized nutritionally.
1. Stay well hydrated.
2. Avoid caffeine completely.
3. Eat smaller meals and ensure its rich in green leafy vegetables .
4. Include calming foods like bananas and oats.Bananas, spinach, coconut water, oats, and dates support heart rhythm and minerals.""",

"temp_low": """Low temperature suggests low metabolism or immunity and requires warming, nourishing meals.
1. Drink warm fluids.Warm milk, soups, ginger tea, and pepper rasam improve circulation.
2. Eat freshly cooked meals. Avoid having frozen food or any  kind of strret food such as samosa,banana fritters etc
3. Avoid cold beverages which includes desserts such as ice creams and puddings
4. Maintain regular meal timing.""",

"temp_normal": """1. Eat light, freshly cooked meals.
2. Drink water frequently.
3. Avoid heavy, oily, or spicy foods.
4. Maintain regular meal timing.""",

"temp_high": """High temperature late in pregnancy may indicate infection and must be supported with cooling fluids and light foods.
1. Eat cooling foods such as yogurt and fruits such as watermelon , musk melon, apples.
2. Drink plenty of water.Coconut water, buttermilk, and fruits help regulate heat and hydration.
3. Avoid heavy meals.
4. Reduce spicy and oily foods."""
}
}

NORMAL_RANGES = {
    "bmi": (18.5, 24.9),
    "systolic_bp": (90, 120),
    "diastolic_bp": (60, 80),
    "blood_sugar": (70, 99),
    "heart_rate": (60, 100),
    "temperature": (97, 100)  # Fahrenheit ONLY
}
def analyze_vital(name, value, low, high, unit=""):
    if value < low:
        status = "Low"
    elif value > high:
        status = "High"
    else:
        status = "Normal"

    return {
        "name": name,
        "value": value,
        "status": status,
        "range": f"{low}–{high}",
        "message": f"Your {name} is {value}{unit}, which is {status.lower()} compared to the normal range ({low}–{high})."
    }


def get_confidence(risk):
    return {
        "High": 92,
        "Medium": 78,
        "Low": 88
    }.get(risk, 75)


def get_trimester(week):
    if 1 <= week <= 13:
        return "First Trimester"
    elif 14 <= week <= 26:
        return "Second Trimester"
    elif 27 <= week <= 40:
        return "Third Trimester"
    else:
        return "Invalid Week"

def get_diet_recommendation(week, bmi, sys_bp, dia_bp, sugar, hr, temp):
    trimester = get_trimester(week)
    recommendations = []

    if trimester == "Invalid Week":
        return {
            "Trimester Diet": {},
            "Vital-based Recommendations": ["Invalid pregnancy week"]
        }
    rules = DIET_RULES[trimester]

    # BMI
    if bmi < NORMAL_RANGES["bmi"][0]:
        recommendations.append("[BMI – Low]\n" + rules["bmi_low"])
    elif bmi > NORMAL_RANGES["bmi"][1]:
        recommendations.append("[BMI – High]\n" + rules["bmi_high"])
    else:
        recommendations.append("[BMI – Normal]\n" + rules["bmi_normal"])

    # Blood Pressure
    if sys_bp < NORMAL_RANGES["systolic_bp"][0] or dia_bp < NORMAL_RANGES["diastolic_bp"][0]:
        recommendations.append("[Blood Pressure – Low]\n" + rules["bp_low"])
    elif sys_bp > NORMAL_RANGES["systolic_bp"][1] or dia_bp > NORMAL_RANGES["diastolic_bp"][1]:
        recommendations.append("[Blood Pressure – High]\n" + rules["bp_high"])
    else:
        recommendations.append("[Blood Pressure – Normal]\n" + rules["bp_normal"])

    # Blood Sugar
    if sugar < NORMAL_RANGES["blood_sugar"][0]:
        recommendations.append("[Blood Sugar – Low]\n" + rules["sugar_low"])
    elif sugar > NORMAL_RANGES["blood_sugar"][1]:
        recommendations.append("[Blood Sugar – High]\n" + rules["sugar_high"])
    else:
        recommendations.append("[Blood Sugar – Normal]\n" + rules["sugar_normal"])

    # Heart Rate
    if hr < NORMAL_RANGES["heart_rate"][0]:
        recommendations.append("[Heart Rate – Low]\n" + rules["hr_low"])
    elif hr > NORMAL_RANGES["heart_rate"][1]:
        recommendations.append("[Heart Rate – High]\n" + rules["hr_high"])
    else:
        recommendations.append("[Heart Rate – Normal]\n" + rules["hr_normal"])

    # Temperature
    if temp < NORMAL_RANGES["temperature"][0]:
        recommendations.append("[Body Temperature – Low]\n" + rules["temp_low"])
    elif temp > NORMAL_RANGES["temperature"][1]:
        recommendations.append("[Body Temperature – High]\n" + rules["temp_high"])
    else:
        recommendations.append("[Body Temperature – Normal]\n" + rules["temp_normal"])

    return {
        "Vital-based Recommendations": recommendations
    }


# ================= LOGIN =================
@app.route("/", methods=["GET", "POST"])
def login():
    error = ""
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE email=? AND password=?",
                    (email, password))
        user = cur.fetchone()
        conn.close()

        if user:
            session["user"] = email
            return redirect("/home")
        else:
            error = "Incorrect credentials"

    return render_template("landing.html", error=error)

# ================= REGISTER =================
@app.route("/register", methods=["GET", "POST"])
def register():
    error = ""
    if request.method == "POST":
        fname = request.form["first_name"]
        lname = request.form["last_name"]
        email = request.form["email"]
        password = request.form["password"]

        if not fname.isalpha() or not lname.isalpha():
            error = "Name must contain only letters"
        elif not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            error = "Invalid email format"
        else:
            conn = get_db()
            cur = conn.cursor()
            cur.execute("SELECT * FROM users WHERE email=?", (email,))
            if cur.fetchone():
                error = "User already exists"
            else:
                cur.execute(
                    "INSERT INTO users VALUES (?,?,?,?)",
                    (email, fname, lname, password)
                )
                conn.commit()
                conn.close()
                return redirect("/")

    return render_template("register.html", error=error)

# ================= HOME =================
@app.route("/home")
def home():
    if "user" not in session:
        return redirect("/")
    return render_template("home.html")

# ================= ASSESSMENT =================
@app.route("/assessment", methods=["GET", "POST"])
def assessment():
    if "user" not in session:
        return redirect("/")

    if request.method == "POST":

        age = float(request.form["age"])
        week = int(request.form["gestational_week"])
        systolic = float(request.form["systolic"])
        diastolic = float(request.form["diastolic"])
        sugar = float(request.form["sugar"])
        temp = float(request.form["temp"])
        hr = float(request.form["heart_rate"])
        height = float(request.form["height"])
        weight = float(request.form["weight"])

        # ---------------- ML Prediction ----------------
        data = [[age, systolic, diastolic, sugar, temp, hr]]
        pred = model.predict(data)
        raw_risk = label_encoder.inverse_transform(pred)[0].lower()

        if "high" in raw_risk:
            risk = "High"
        elif "mid" in raw_risk or "medium" in raw_risk:
            risk = "Medium"
        else:
            risk = "Low"


        # ---------------- Save to DB ----------------
        conn = get_db()
        cur = conn.cursor()
        cur.execute("""
        INSERT INTO health_records 
        (email, timestamp, age, gestational_week, systolic, diastolic,
         sugar, temp, heart_rate, height, weight, risk)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            session["user"],
            datetime.now().strftime("%Y-%m-%d %H:%M"),
            age, week, systolic, diastolic,
            sugar, temp, hr, height, weight, risk
        ))
        conn.commit()
        conn.close()

        # ---------------- SAVE DATA FOR DIET ----------------
        height_m = height / 100
        bmi = round(weight / (height_m * height_m), 2)

        session["diet_data"] = {
            "week": week,
            "bmi": bmi,
            "sys": systolic,
            "dia": diastolic,
            "sugar": sugar,
            "hr": hr,
            "temp": temp
        }

        session["predicted_risk"] = risk

        return redirect("/result")

    # GET request stays on assessment page
    return render_template("assessment.html")
@app.route("/diet")
def diet():
    if "user" not in session or "diet_data" not in session:
        return redirect("/assessment")

    d = session["diet_data"]

    diet_plan = get_diet_recommendation(
        d["week"],
        d["bmi"],
        d["sys"],
        d["dia"],
        d["sugar"],
        d["hr"],
        d["temp"]
    )

    return render_template(
        "diet.html",
        trimester=get_trimester(d["week"]),
        diet_plan=diet_plan
    )

# ================= RESULT =================
@app.route("/result")
def result():
    if "user" not in session or "diet_data" not in session:
        return redirect("/assessment")

    d = session["diet_data"]
    risk = session.get("predicted_risk")

    summary = [
        analyze_vital("systolic BP", d["sys"], *NORMAL_RANGES["systolic_bp"], " mmHg"),
        analyze_vital("diastolic BP", d["dia"], *NORMAL_RANGES["diastolic_bp"], " mmHg"),
        analyze_vital("blood sugar", d["sugar"], *NORMAL_RANGES["blood_sugar"], " mg/dL"),
        analyze_vital("heart rate", d["hr"], *NORMAL_RANGES["heart_rate"], " bpm"),
        analyze_vital("body temperature", d["temp"], *NORMAL_RANGES["temperature"], " °F"),
        analyze_vital("BMI", d["bmi"], *NORMAL_RANGES["bmi"])
    ]

    return render_template(
        "result.html",
        risk=risk,
        summary=summary,
        confidence=get_confidence(risk)
    )


# ================= HISTORY =================
@app.route("/history")
def history():
    if "user" not in session:
        return redirect("/")

    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT
            timestamp,
            age,
            gestational_week,
            height,
            weight,
            systolic,
            diastolic,
            sugar,
            temp,
            heart_rate,
            risk
        FROM health_records
        WHERE email=?
        ORDER BY timestamp DESC
    """, (session["user"],))
    
    records = [list(row) for row in cur.fetchall()]

    conn.close()

    return render_template("history.html", records=records)

@app.route("/download_report")
def download_report_pdf():
    if "user" not in session:
        return redirect("/")

    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        SELECT first_name, last_name, email
        FROM users WHERE email=?
    """, (session["user"],))
    u = cur.fetchone()

    cur.execute("""
        SELECT timestamp, age, gestational_week, height, weight,
               systolic, diastolic, sugar, temp, heart_rate, risk
        FROM health_records
        WHERE email=?
        ORDER BY timestamp
    """, (session["user"],))
    records = cur.fetchall()
    conn.close()

    user_data = {
        "first_name": u[0],
        "last_name": u[1],
        "email": u[2],
        "age": int(round(records[-1][1])) if records else "-"
    }

    html = render_template(
        "download_report.html",
        user=user_data,
        records=records,
        pdf=True,
        current_date=datetime.now().strftime("%d %B %Y")
    )

    config = pdfkit.configuration(
        wkhtmltopdf=r"C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe"
    )

    pdf = pdfkit.from_string(html, False, configuration=config)

    response = make_response(pdf)
    response.headers["Content-Type"] = "application/pdf"
    response.headers["Content-Disposition"] = "attachment; filename=MamaCare_Report.pdf"

    return response


@app.route("/upload_report", methods=["POST"])
def upload_report():
    try:
        if "user" not in session:
            return jsonify({"error": "Unauthorized"}), 401

        file = request.files.get("report")
        if not file:
            return jsonify({"error": "No file uploaded"}), 400
        filename = file.filename.lower()
        text = ""

        # ---------- HANDLE PDF ----------
        if filename.endswith(".pdf"):
            pdf = fitz.open(stream=file.read(), filetype="pdf")

            sample_text = pdf[0].get_text("text").strip()

            if len(sample_text) > 50:
                for page in pdf:
                    text += page.get_text("text")
            else:
                for page in pdf:
                    pix = page.get_pixmap(matrix=fitz.Matrix(3, 3))
                    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                    img = img.convert("L")
                    text += pytesseract.image_to_string(img, config="--oem 3 --psm 6")

        # ---------- HANDLE IMAGE ----------
        elif filename.endswith((".jpg", ".jpeg", ".png")):
            img = Image.open(file.stream)
            img = img.convert("L")
            text = pytesseract.image_to_string(img, config="--oem 3 --psm 6")

        # ---------- INVALID ----------
        else:
            return jsonify({
                "status": "error",
                "message": "Only PDF or Image files allowed"
            }), 400
        
        # ---------- NORMALIZE ----------
        text = text.upper()
        text = re.sub(r'\s+', ' ', text)
        print("EXTRACTED TEXT:", text)

        # ---------- AGE ----------
        age = None
        m = re.search(r'AGE[:\s]+(\d{1,2})', text)
        if m:
            age = int(m.group(1))

        # ---------- TRY TABLE FORMAT ----------
        rows = re.findall(
            r'(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2})\s+'
            r'(\d+\.?\d*)\s+(\d+\.?\d*)\s+(\d+\.?\d*)\s+'
            r'(\d+\.?\d*)\s+(\d+\.?\d*)\s+(\d+\.?\d*)\s+'
            r'(\d+\.?\d*)\s+(\d+\.?\d*)',
            text
        )

        week = systolic = diastolic = sugar = temp = heart_rate = height = weight = None

        if rows:
            latest = rows[-1]
            week, systolic, diastolic, sugar, temp, heart_rate, height, weight = map(
                float, latest[2:]
            )
        else:
            # ---------- PARAGRAPH FORMAT ----------
            def find(pattern):
                m = re.search(pattern, text)
                return float(m.group(1)) if m else None

            def find_pair(pattern):
                m = re.search(pattern, text)
                return (float(m.group(1)), float(m.group(2))) if m else (None, None)

            week = find(r'GESTATIONAL AGE[:\s]+(\d+)')
            systolic, diastolic = find_pair(r'BLOOD PRESSURE[:\s]+(\d+)\s*/\s*(\d+)')
            sugar = find(r'BLOOD SUGAR[:\s]+(\d+)')
            temp = find(r'BODY TEMPERATURE[:\s]+([\d.]+)')
            heart_rate = find(r'HEART RATE[:\s]+(\d+)')
            height = find(r'HEIGHT[:\s]+(\d+)')
            weight = find(r'WEIGHT[:\s]+(\d+)')

        # ---------- VITAL VALIDATION ----------
        vitals = {
            "systolic": systolic,
            "diastolic": diastolic,
            "sugar": sugar,
            "temp": temp,
            "heart_rate": heart_rate,
            "height": height,
            "weight": weight
        }

        missing = [k for k, v in vitals.items() if v is None]

        # Case 1: No vitals at all
        if len(missing) == len(vitals):
            return jsonify({
                "status": "error",
                "message": "Document uploaded is incorrect – no vital details are present."
                 " Please enter all health values manually."
            }), 400

        # Case 2: Partial vitals
        if missing:
            return jsonify({
                "status": "warning",
                "message": (
                f"Some vital details are missing: {', '.join(missing)}."
                 " Please enter the missing values manually to continue."
                ),
                "age": age,
                "week": week,
                "systolic": systolic,
                "diastolic": diastolic,
                "sugar": sugar,
                "temp": temp,
                "heart_rate": heart_rate,
                "height": height,
                "weight": weight
            }), 200

        # Case 3: All vitals present
        return jsonify({
            "status": "success",
            "age": age,
            "week": week,
            "systolic": systolic,
            "diastolic": diastolic,
            "sugar": sugar,
            "temp": temp,
            "heart_rate": heart_rate,
            "height": height,
            "weight": weight
        })

    except Exception as e:
        print("UPLOAD ERROR:", e)
        return jsonify({"error": str(e)}), 500
    
@app.route("/yoga")
def yoga():
    if "user" not in session or "diet_data" not in session:
        return redirect("/assessment")

    week = session["diet_data"]["week"]
    trimester = get_trimester(week)

    if trimester == "First Trimester":
        return render_template("Yoga_T_1.html", week=week)

    elif trimester == "Second Trimester":
        return render_template("Yoga_T_2.html", week=week)

    elif trimester == "Third Trimester":
        return render_template("Yoga_T_3.html", week=week)

    else:
        return redirect("/assessment")


# ================= LOGOUT =================
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ================= RUN =================
if __name__ == "__main__":
    app.run(debug=True)
