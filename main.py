import os
from datetime import datetime
import arabic_reshaper
from bidi.algorithm import get_display
from fpdf import FPDF
import numpy as np
import pandas as pd
import streamlit as st

# ---------------------------------------------------------
# 1. إعدادات الصفحة والتصميم الطبي (Blue & White + Dark Mode)
# ---------------------------------------------------------
st.set_page_config(
    page_title="Smart Hospital System",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = False

def apply_custom_css():
    if st.session_state.dark_mode:
        bg_color = "#0E1117"
        card_bg = "#1A2234"
        text_color = "#F0F4F8"
        border_color = "#2B3B55"
        accent_blue = "#3B82F6"
    else:
        bg_color = "#F4F8FB"
        card_bg = "#FFFFFF"
        text_color = "#0F2942"
        border_color = "#D0E2F2"
        accent_blue = "#0066CC"

    st.markdown(f"""
    <style>
        .stApp {{
            background-color: {bg_color};
            color: {text_color};
        }}
        .medical-card {{
            background-color: {card_bg};
            padding: 20px;
            border-radius: 12px;
            border: 1px solid {border_color};
            box-shadow: 0 4px 10px rgba(0, 102, 204, 0.08);
            margin-bottom: 15px;
        }}
        .kpi-title {{
            font-size: 14px;
            color: #64748B;
            font-weight: 600;
            text-transform: uppercase;
        }}
        .kpi-value {{
            font-size: 28px;
            font-weight: 800;
            color: {accent_blue};
        }}
        .hospital-header {{
            background: linear-gradient(135deg, #0052A3 0%, #0A7E5A 100%);
            padding: 25px;
            border-radius: 15px;
            color: white;
            text-align: center;
            margin-bottom: 25px;
            box-shadow: 0 6px 15px rgba(0, 82, 163, 0.2);
        }}
        .bed-box {{
            padding: 12px;
            border-radius: 8px;
            text-align: center;
            font-weight: bold;
            margin-bottom: 8px;
        }}
        .danger-alert {{
            background-color: #FEE2E2;
            color: #B91C1C;
            padding: 12px;
            border-radius: 8px;
            border-left: 5px solid #DC2626;
            font-weight: bold;
            margin-bottom: 10px;
        }}
        .warning-alert {{
            background-color: #FEF3C7;
            color: #B45309;
            padding: 12px;
            border-radius: 8px;
            border-left: 5px solid #F59E0B;
            font-weight: bold;
            margin-bottom: 10px;
        }}

        #MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"],
        [data-testid="stStatusWidget"], .stDeployButton {{ display: none !important; visibility: hidden !important; }}
        header[data-testid="stHeader"] {{ background: transparent; }}
        .block-container {{ padding-top: 2rem; }}
        [data-testid="stSidebar"] {{ background-color: {card_bg}; border-right: 1px solid {border_color}; }}
        .stButton > button[kind="primary"] {{
            background-color: #0A7E5A; border: none; color: white; font-weight: 700;
            border-radius: 10px; padding: 0.6rem 1rem;
        }}
        .stButton > button[kind="primary"]:hover {{ background-color: #086647; }}
        .stButton > button {{ border-radius: 10px; }}
        .brand-bar {{
            display:flex; align-items:center; justify-content:center; gap:14px;
            margin: 10px 0 22px 0;
        }}
        .brand-name {{ font-size: 34px; font-weight: 800; color: {accent_blue}; letter-spacing: .5px; }}
        .brand-sub {{ text-align:center; color:#64748B; margin-top:-14px; margin-bottom: 22px; font-size:15px; }}
        .role-card {{
            background-color: {card_bg}; border: 2px solid {border_color}; border-radius: 14px;
            padding: 16px 10px; text-align: center; min-height: 150px;
            box-shadow: 0 3px 10px rgba(0,102,204,0.07);
        }}
        .role-card.selected {{ border-color: var(--rc); box-shadow: 0 0 0 4px var(--rcbg); }}
        .role-icon {{ font-size: 36px; }}
        .role-title {{ font-weight: 800; font-size: 18px; color: var(--rc); margin: 4px 0; }}
        .role-desc {{ font-size: 12.5px; color: #64748B; direction: rtl; line-height: 1.6; }}
        .login-title {{ text-align:center; font-size: 22px; font-weight: 800; color:{text_color}; margin: 6px 0 2px 0; }}
        .ar {{ direction: rtl; text-align: right; }}
        .welcome-banner {{
            background: linear-gradient(135deg, #0052A3 0%, #0A7E5A 100%);
            color: white; padding: 20px 24px; border-radius: 14px; margin-bottom: 20px;
        }}
    </style>
    """, unsafe_allow_html=True)

apply_custom_css()

# ---------------------------------------------------------
# 2. تهيئة البيانات في الذاكرة (In-Memory Database)
# ---------------------------------------------------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.role = None
    st.session_state.staff_name = ""

if "departments" not in st.session_state:
    st.session_state.departments = {
        "Emergency (ER)": {"total_beds": 10, "occupied": 8},
        "Orthopedics": {"total_beds": 12, "occupied": 5},
        "Pediatrics": {"total_beds": 10, "occupied": 7},
        "Internal Medicine": {"total_beds": 14, "occupied": 13},
    }

if "beds" not in st.session_state:
    beds_data = {}
    for dept, info in st.session_state.departments.items():
        beds_data[dept] = []
        for i in range(1, info["total_beds"] + 1):
            status = "Occupied" if i <= info["occupied"] else "Available"
            patient = f"مريض رقم {100+i}" if status == "Occupied" else "فارغ"
            beds_data[dept].append({"bed_id": f"B-{i:02d}", "status": status, "patient": patient})
    st.session_state.beds = beds_data

if "er_queue" not in st.session_state:
    st.session_state.er_queue = [
        {"id": "ER-01", "name": "أحمد محمود علي", "age": 45, "severity": "Critical", "priority": 1, "complaint": "ألم حاد في الصدر وضيق تنفس", "time": "08:15 AM"},
        {"id": "ER-02", "name": "سارة خالد إبراهيم", "age": 28, "severity": "Moderate", "priority": 2, "complaint": "كسر مشتبه به في الذراع الأيمن", "time": "08:30 AM"},
        {"id": "ER-03", "name": "يوسف طارق حسن", "age": 12, "severity": "Mild", "priority": 3, "complaint": "ارتفاع طفيف في درجة الحرارة", "time": "08:45 AM"},
    ]

if "patients" not in st.session_state:
    st.session_state.patients = [
        {
            "id": "P-1001", "name": "محمود عبد الرحمن", "age": 54, "gender": "ذكر",
            "dept": "Internal Medicine", "diagnosis": "ارتفاع ضغط الدم والسكري",
            "labs": "تحليل سكر تراكمي: 8.2% | وظائف كلى: طبيعية",
            "radiology": "أشعة مقطعية على الصدر: سليمة",
            "meds": [
                {"name": "Concor 5mg", "time": "08:00 AM", "status": "تم الإعطاء"},
                {"name": "Glucophage 1000mg", "time": "02:00 PM", "status": "قيد الانتظار"}
            ],
            "notes": "المريض تحت الملاحظة المستمرة، يرجى قياس الضغط كل 4 ساعات.",
            "vitals": {"BP_sys": [140, 155, 165, 138], "Sugar": [180, 210, 240, 175], "Temp": [37.0, 37.2, 37.1, 36.9], "Pulse": [82, 95, 112, 85]},
            "stay_days": 3, "room_rate": 1200, "tests_cost": 1850, "meds_cost": 650,
            "appointments": ["عيادة الباطنة - الخميس 11:00 صباحاً"]
        },
        {
            "id": "P-1002", "name": "مريم سامي يوسف", "age": 31, "gender": "أنثى",
            "dept": "Orthopedics", "diagnosis": "تثبيت كسر في عظمة الساق",
            "labs": "صورة دم كاملة CBC: هيموجلوبين 11.5",
            "radiology": "أشعة X-Ray على الساق اليسرى: التئام أولي جيد",
            "meds": [
                {"name": "Clexane 40mg", "time": "10:00 AM", "status": "تم الإعطاء"},
                {"name": "Panadol Extra", "time": "06:00 PM", "status": "قيد الانتظار"}
            ],
            "notes": "تجهيز المريضة لجلسة العلاج الطبيعي غداً صباحاً.",
            "vitals": {"BP_sys": [115, 120, 118, 122], "Sugar": [95, 102, 98, 100], "Temp": [36.8, 37.0, 38.6, 37.2], "Pulse": [76, 80, 88, 78]},
            "stay_days": 2, "room_rate": 1500, "tests_cost": 1200, "meds_cost": 900,
            "appointments": []
        }
    ]

if "doctors_schedule" not in st.session_state:
    st.session_state.doctors_schedule = pd.DataFrame([
        {"Doctor Name": "د. كريم الشاذلي", "Department": "Emergency (ER)", "Shift": "Morning (08:00 - 16:00)", "Status": "On Duty"},
        {"Doctor Name": "د. نورهان مجدي", "Department": "Pediatrics", "Shift": "Morning (08:00 - 16:00)", "Status": "On Duty"},
        {"Doctor Name": "د. طارق المنشاوي", "Department": "Orthopedics", "Shift": "Evening (16:00 - 00:00)", "Status": "Scheduled"},
        {"Doctor Name": "د. سلمى عبد العزيز", "Department": "Internal Medicine", "Shift": "Night (00:00 - 08:00)", "Status": "Scheduled"},
    ])

if "ambulances" not in st.session_state:
    st.session_state.ambulances = [
        {"id": "AMB-101", "driver": "أ. حسن علي", "location": "وسط المدينة", "status": "Available", "destination": "-"},
        {"id": "AMB-102", "driver": "أ. سامح كمال", "location": "حي الزهور", "status": "On Mission", "destination": "شارع الجمهورية"},
        {"id": "AMB-103", "driver": "أ. وليد سعيد", "location": "المستشفى الرئيسي", "status": "Available", "destination": "-"},
    ]

if "pharmacy" not in st.session_state:
    st.session_state.pharmacy = [
        {"code": "MED-01", "name": "Adrenaline Ampoules", "category": "Emergency", "stock": 4, "min_limit": 15, "restock_requested": False},
        {"code": "MED-02", "name": "Paracetamol IV 100ml", "category": "Analgesic", "stock": 45, "min_limit": 20, "restock_requested": False},
        {"code": "MED-03", "name": "Ceftriaxone 1g Vial", "category": "Antibiotic", "stock": 0, "min_limit": 10, "restock_requested": False},
        {"code": "MED-04", "name": "Insulin Regular", "category": "Endocrine", "stock": 8, "min_limit": 12, "restock_requested": False},
        {"code": "MED-05", "name": "Saline Solution 0.9%", "category": "IV Fluids", "stock": 60, "min_limit": 25, "restock_requested": False},
    ]

if "operating_rooms" not in st.session_state:
    st.session_state.operating_rooms = [
        {"room": "OR-1 (General Surgery)", "status": "In Progress", "surgery": "استئصال الزائدة الدودية", "surgeon": "د. خالد فؤاد", "time": "10:00 AM"},
        {"room": "OR-2 (Orthopedics)", "status": "Available", "surgery": "لا يوجد", "surgeon": "-", "time": "-"},
        {"room": "OR-3 (Cardiac & Vascular)", "status": "Cleaning", "surgery": "تعقيم وتجهيز بعد عملية", "surgeon": "-", "time": "12:30 PM"},
    ]

if "blood_bank" not in st.session_state:
    st.session_state.blood_bank = {
        "A+": 18, "A-": 3, "B+": 14, "B-": 2, "O+": 22, "O-": 1, "AB+": 9, "AB-": 4
    }

# ---------------------------------------------------------
# 3. دالة إنشاء التقرير الطبي PDF للتحميل (تدعم اللغة العربية)
# ---------------------------------------------------------
def ar_text(text):
    """ضبط تشكيل الحروف العربية واتجاهها للعرض الصحيح في FPDF"""
    if not text:
        return ""
    reshaped = arabic_reshaper.reshape(str(text))
    return get_display(reshaped)

def generate_discharge_pdf(patient, final_notes):
    pdf = FPDF()
    pdf.add_page()

    font_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Amiri-Regular.ttf")
    has_arabic_font = os.path.exists(font_path)

    if has_arabic_font:
        pdf.add_font("ArabicFont", "", font_path, uni=True)
        pdf.set_font("ArabicFont", size=18)
    else:
        pdf.set_font("Arial", "B", 16)

    pdf.set_text_color(0, 82, 163)
    title = "Smart Hospital System - Discharge Report"
    pdf.cell(0, 12, txt=ar_text(title) if has_arabic_font else title, ln=True, align="C")
    pdf.ln(6)

    pdf.set_font("ArabicFont" if has_arabic_font else "Arial", size=12)
    pdf.set_text_color(0, 0, 0)

    total_bill = (patient["stay_days"] * patient["room_rate"]) + patient["tests_cost"] + patient["meds_cost"]

    lines = [
        f"تاريخ التقرير: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"رقم المريض: {patient['id']}",
        f"اسم المريض: {patient['name']}",
        f"القسم: {patient['dept']}",
        f"مدة الإقامة: {patient['stay_days']} أيام",
        f"إجمالي الفاتورة: {total_bill} EGP",
    ]

    for line in lines:
        rendered = ar_text(line) if has_arabic_font else line.encode("latin-1", "replace").decode("latin-1")
        pdf.cell(0, 9, txt=rendered, ln=True, align="R" if has_arabic_font else "L")

    pdf.ln(6)
    heading = "ملخص الخروج والتوصيات الطبية:"
    pdf.cell(0, 9, txt=ar_text(heading) if has_arabic_font else "Discharge Summary:", ln=True, align="R" if has_arabic_font else "L")

    body_text = final_notes if has_arabic_font else "Patient discharged in stable medical condition."
    rendered_body = ar_text(body_text) if has_arabic_font else body_text.encode("latin-1", "replace").decode("latin-1")
    pdf.multi_cell(0, 8, txt=rendered_body, align="R" if has_arabic_font else "L")

    output = pdf.output(dest="S")
    if isinstance(output, str):
        return output.encode("latin-1")
    return bytes(output)


TRIAGE_RULES = [
    (["صدر", "chest", "تنفس", "breath", "اغماء", "إغماء", "فقدان الوعي", "نزيف شديد", "تشنج", "سكتة", "جلطة", "stroke"], "Emergency (ER)", "Critical"),
    (["كسر", "عظم", "عظمة", "مفصل", "ركبة", "ظهر", "fracture", "bone", "رقبة"], "Orthopedics", "Moderate"),
    (["طفل", "رضيع", "child", "baby", "حرارة الطفل"], "Pediatrics", "Moderate"),
    (["حرق", "حادث", "تصادم", "نزيف", "جرح عميق", "bleeding", "accident"], "Emergency (ER)", "Critical"),
    (["سكر", "ضغط", "معدة", "بطن", "قيء", "اسهال", "إسهال", "صداع", "diabetes", "pressure", "stomach"], "Internal Medicine", "Moderate"),
    (["حرارة", "سخونية", "كحة", "سعال", "زكام", "برد", "fever", "cough", "cold"], "Internal Medicine", "Mild"),
]

def suggest_triage(text, age=30):
    t = (text or "").lower()
    dept, sev = "Internal Medicine", "Mild"
    matched = False
    for words, d, sv in TRIAGE_RULES:
        if any(w in t for w in words):
            dept, sev, matched = d, sv, True
            break
    if age < 14 and dept == "Internal Medicine":
        dept = "Pediatrics"
    return dept, sev, matched

# ---------------------------------------------------------
# 4. واجهة الدخول للطاقم الطبي (Staff Login Portal)
# ---------------------------------------------------------
LOGO_SVG = """
<svg width="64" height="64" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
  <rect width="64" height="64" rx="16" fill="#0066CC"/>
  <rect x="26" y="12" width="12" height="40" rx="3" fill="white"/>
  <rect x="12" y="26" width="40" height="12" rx="3" fill="white"/>
  <circle cx="32" cy="32" r="5" fill="#0A7E5A"/>
</svg>
"""

ROLES = {
    "Doctor":  {"icon": "🩺", "color": "#0066CC", "bg": "rgba(0,102,204,.15)", "ar": "ملفات المرضى، الطوارئ، المؤشرات الحيوية، العمليات"},
    "Nurse":   {"icon": "💉", "color": "#0A7E5A", "bg": "rgba(10,126,90,.15)", "ar": "خريطة الأسرّة، جرعات الأدوية، بنك الدم"},
    "Manager": {"icon": "📋", "color": "#7C3AED", "bg": "rgba(124,58,237,.15)", "ar": "الإدارة، الإحصائيات، الفواتير، الصيدلية"},
}
if "login_role" not in st.session_state:
    st.session_state.login_role = "Doctor"

if not st.session_state.logged_in:
    st.markdown(f"""
    <div class="brand-bar">{LOGO_SVG}<span class="brand-name">Smart Hospital System</span></div>
    <div class="brand-sub">Internal Medical Staff Portal</div>
    """, unsafe_allow_html=True)

    _, mid, _ = st.columns([1, 2.2, 1])
    with mid:
        with st.container(border=True):
            st.markdown('<div class="login-title">Staff Login</div>', unsafe_allow_html=True)
            st.markdown('<div class="ar" style="text-align:center;color:#64748B;margin-bottom:12px;">سجّل دخولك واختار وظيفتك</div>', unsafe_allow_html=True)

            staff_name = st.text_input("Full Name", placeholder="الاسم الكامل - مثال: د. أحمد محمود")

            st.markdown("**Select Your Role**")
            rcols = st.columns(3)
            for col, (rname, r) in zip(rcols, ROLES.items()):
                sel = "selected" if st.session_state.login_role == rname else ""
                with col:
                    st.markdown(f"""
                    <div class="role-card {sel}" style="--rc:{r['color']}; --rcbg:{r['bg']};">
                        <div class="role-icon">{r['icon']}</div>
                        <div class="role-title">{rname}</div>
                        <div class="role-desc">{r['ar']}</div>
                    </div>""", unsafe_allow_html=True)
                    if st.button("✔ Selected" if sel else "Select", key=f"role_{rname}", use_container_width=True,
                                 disabled=bool(sel)):
                        st.session_state.login_role = rname
                        st.rerun()

            st.write("")
            if st.button("Login to System", type="primary", use_container_width=True):
                if staff_name.strip() == "":
                    st.warning("يرجى إدخال اسم الموظف أولاً.")
                else:
                    st.session_state.logged_in = True
                    st.session_state.role = st.session_state.login_role
                    st.session_state.staff_name = staff_name.strip()
                    st.rerun()
    st.stop()

# ---------------------------------------------------------
# 5. القائمة الجانبية وتحديد الصفحات حسب الدور (Role-Based Access)
# ---------------------------------------------------------
with st.sidebar:
    st.markdown(f'<div style="display:flex;align-items:center;gap:10px;">{LOGO_SVG.replace("64","36")}<b style="font-size:18px;">Smart Hospital</b></div>', unsafe_allow_html=True)
    st.success(f"👤 **{st.session_state.staff_name}**\n\n{ROLES[st.session_state.role]['icon']} Role: **{st.session_state.role}**")

    dark_toggle = st.toggle("🌙 Dark Mode / الوضع الليلي", value=st.session_state.dark_mode)
    if dark_toggle != st.session_state.dark_mode:
        st.session_state.dark_mode = dark_toggle
        st.rerun()

    st.divider()

    if st.session_state.role == "Manager":
        pages = [
            "📊 Departments & Smart KPIs",
            "📈 Hospital Analytics",
            "💊 Pharmacy & Stock Alerts",
            "👨‍⚕️ Doctors & Shifts",
            "🚑 Ambulance Dispatch",
            "💳 Billing & Invoices",
            "🩸 Blood Bank",
            "🏥 Operating Rooms"
        ]
    elif st.session_state.role == "Doctor":
        pages = [
            "📊 Departments & Smart KPIs",
            "🚨 Emergency Reception (ER)",
            "📁 Patient Medical File",
            "💓 Vital Signs Monitor",
            "🏥 Operating Rooms",
            "📄 Patient Discharge & PDF",
            "👨‍⚕️ Doctors & Shifts"
        ]
    else:  # Nurse
        pages = [
            "📊 Departments & Smart KPIs",
            "🛏️ Interactive Bed Map",
            "💊 Medication Reminders",
            "💓 Vital Signs Monitor",
            "🚨 Emergency Reception (ER)",
            "🩸 Blood Bank",
            "🚑 Ambulance Dispatch"
        ]

    selected_page = st.radio("Navigation / القائمة الرئيسية", pages)

    st.divider()
    st.markdown("#### 🔍 Quick Patient Search")
    quick_search = st.text_input("ابحث بالاسم أو الرقم (مثال: P-1001)")
    if quick_search:
        matches = [p for p in st.session_state.patients if quick_search.lower() in p["id"].lower() or quick_search in p["name"]]
        if matches:
            for m in matches:
                st.info(f"**{m['id']}**: {m['name']} ({m['dept']})")
        else:
            st.error("لا يوجد مريض مطابق.")

    if st.button("🚪 Logout / تسجيل الخروج", use_container_width=True):
        st.session_state.logged_in = False
        st.session_state.role = None
        st.rerun()

# ---------------------------------------------------------
# 6. محتوى الصفحات
# ---------------------------------------------------------
if selected_page == "📊 Departments & Smart KPIs":
    st.markdown(f'''<div class="welcome-banner"><h2 style="margin:0;color:white;">Welcome, {st.session_state.staff_name}</h2>
    <div class="ar" style="opacity:.9;">{ROLES[st.session_state.role]["icon"]} {st.session_state.role} — {ROLES[st.session_state.role]["ar"]}</div></div>''', unsafe_allow_html=True)
    st.title("📊 Departments Dashboard & Smart Occupancy")

    total_beds = sum(d["total_beds"] for d in st.session_state.departments.values())
    occupied_beds = sum(d["occupied"] for d in st.session_state.departments.values())
    available_beds = total_beds - occupied_beds
    occupancy_rate = round((occupied_beds / total_beds) * 100, 1)
    critical_cases = len([e for e in st.session_state.er_queue if e["severity"] == "Critical"])
    low_meds_count = len([m for m in st.session_state.pharmacy if m["stock"] <= m["min_limit"]])

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(f'<div class="medical-card"><div class="kpi-title">Smart Occupancy Rate</div><div class="kpi-value">{occupancy_rate}%</div><small>{occupied_beds} / {total_beds} Beds Occupied</small></div>', unsafe_allow_html=True)
    with k2:
        st.markdown(f'<div class="medical-card"><div class="kpi-title">Available Beds</div><div class="kpi-value" style="color:#10B981;">{available_beds}</div><small>Ready for admission</small></div>', unsafe_allow_html=True)
    with k3:
        st.markdown(f'<div class="medical-card"><div class="kpi-title">Critical ER Cases</div><div class="kpi-value" style="color:#EF4444;">{critical_cases}</div><small>Immediate attention</small></div>', unsafe_allow_html=True)
    with k4:
        st.markdown(f'<div class="medical-card"><div class="kpi-title">Pharmacy Alerts</div><div class="kpi-value" style="color:#F59E0B;">{low_meds_count}</div><small>Low/Out of stock items</small></div>', unsafe_allow_html=True)

    st.subheader("🏥 Hospital Departments Status")
    cols = st.columns(4)
    for idx, (dept, info) in enumerate(st.session_state.departments.items()):
        free = info["total_beds"] - info["occupied"]
        ratio = info["occupied"] / info["total_beds"]
        if ratio >= 0.85:
            color, status_ar = "#EF4444", "مزدحم جداً (حرج)"
        elif ratio >= 0.60:
            color, status_ar = "#F59E0B", "إشغال متوسط"
        else:
            color, status_ar = "#10B981", "متاح بشكل جيد"

        with cols[idx]:
            st.markdown(f"""
            <div class="medical-card" style="border-top: 6px solid {color};">
                <h4>{dept}</h4>
                <p><b>المرضى الحاليون:</b> {info['occupied']}</p>
                <p><b>الأسرّة الفارغة:</b> {free}</p>
                <span style="background-color:{color}; color:white; padding:4px 10px; border-radius:12px; font-size:13px;">{status_ar}</span>
            </div>
            """, unsafe_allow_html=True)

elif selected_page == "🛏️ Interactive Bed Map":
    st.title("🛏️ Interactive Hospital Bed Map")
    selected_dept = st.selectbox("Select Department / اختر القسم", list(st.session_state.beds.keys()))

    beds_list = st.session_state.beds[selected_dept]
    cols = st.columns(5)
    for i, bed in enumerate(beds_list):
        with cols[i % 5]:
            is_avail = bed["status"] == "Available"
            bg = "#D1FAE5" if is_avail else "#FEE2E2"
            txt = "#065F46" if is_avail else "#991B1B"
            st.markdown(f"""
            <div class="bed-box" style="background-color:{bg}; color:{txt}; border:1px solid {txt};">
                🛏️ {bed['bed_id']}<br>
                <small>{bed['status']}</small><br>
                <small>{bed['patient']}</small>
            </div>
            """, unsafe_allow_html=True)

            btn_label = "حجز السرير" if is_avail else "إخلاء السرير"
            if st.button(btn_label, key=f"{selected_dept}_{bed['bed_id']}", use_container_width=True):
                if is_avail:
                    bed["status"] = "Occupied"
                    bed["patient"] = "مريض محجوز حديثاً"
                    st.session_state.departments[selected_dept]["occupied"] += 1
                else:
                    bed["status"] = "Available"
                    bed["patient"] = "فارغ"
                    st.session_state.departments[selected_dept]["occupied"] -= 1
                st.rerun()

elif selected_page == "🚨 Emergency Reception (ER)":
    st.title("🚨 Emergency Triage & Reception")

    with st.expander("➕ Register New Emergency Patient / تسجيل حالة طوارئ جديدة", expanded=True):
        c1, c2, c3 = st.columns(3)
        p_name = c1.text_input("اسم المريض")
        p_age = c2.number_input("العمر", min_value=1, max_value=120, value=30)
        severity = c3.selectbox("Severity Level / درجة الخطورة", ["Critical", "Moderate", "Mild"])
        complaint = st.text_input("الشكوى الطبية / التشخيص المبدئي")
        if complaint:
            sug_dept, sug_sev, _m = suggest_triage(complaint, p_age)
            st.info(f"💡 Suggested department: **{sug_dept}** | Suggested severity: **{sug_sev}**  \n"
                    "اقتراح للتنظيم فقط بقواعد بسيطة، وليس تشخيصاً طبياً. القرار النهائي للطبيب.")

        if st.button("Add to Triage Queue / إضافة لقائمة الطوارئ", type="primary"):
            if p_name and complaint:
                prio_map = {"Critical": 1, "Moderate": 2, "Mild": 3}
                new_er = {
                    "id": f"ER-{len(st.session_state.er_queue)+1:02d}",
                    "name": p_name,
                    "age": p_age,
                    "severity": severity,
                    "priority": prio_map[severity],
                    "complaint": complaint,
                    "time": datetime.now().strftime("%I:%M %p")
                }
                st.session_state.er_queue.append(new_er)
                st.session_state.er_queue.sort(key=lambda x: x["priority"])
                st.success("تم تسجيل الحالة وترتيب القائمة تلقائياً حسب الأولوية القصوى.")
                st.rerun()

    st.subheader("📋 Prioritized Emergency Queue (الحالات الحرجة أولاً)")
    st.session_state.er_queue.sort(key=lambda x: x["priority"])
    for case in st.session_state.er_queue:
        badge_color = "#DC2626" if case["severity"] == "Critical" else ("#D97706" if case["severity"] == "Moderate" else "#059669")
        st.markdown(f"""
        <div class="medical-card" style="border-left: 8px solid {badge_color};">
            <span style="background:{badge_color}; color:white; padding:3px 10px; border-radius:8px; font-weight:bold;">{case['severity']}</span>
            <strong style="font-size:18px; margin-right:10px;"> {case['name']} ({case['age']} سنة)</strong> — <small>{case['time']}</small>
            <p style="margin-top:8px;"><b>الشكوى:</b> {case['complaint']}</p>
        </div>
        """, unsafe_allow_html=True)

elif selected_page == "📁 Patient Medical File":
    st.title("📁 Electronic Medical Record (EMR)")
    p_names = [f"{p['id']} - {p['name']}" for p in st.session_state.patients]
    choice = st.selectbox("Select Patient / اختر المريض", p_names)
    patient = st.session_state.patients[p_names.index(choice)]

    col1, col2 = st.columns(2)
    with col1:
        st.markdown('<div class="medical-card">', unsafe_allow_html=True)
        st.subheader("👤 Patient Demographics")
        st.write(f"**الاسم:** {patient['name']} | **الرقم الطبي:** {patient['id']}")
        st.write(f"**العمر:** {patient['age']} سنة | **النوع:** {patient['gender']}")
        st.write(f"**القسم:** {patient['dept']}")
        st.write(f"**التشخيص:** {patient['diagnosis']}")
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="medical-card">', unsafe_allow_html=True)
        st.subheader("🔬 Labs & Radiology")
        st.info(f"**التحاليل الطبية:** {patient['labs']}")
        st.info(f"**الأشعة التشخيصية:** {patient['radiology']}")
        st.markdown('</div>', unsafe_allow_html=True)

    with col2:
        st.markdown('<div class="medical-card">', unsafe_allow_html=True)
        st.subheader("📝 Doctor Notes & Medications")
        new_note = st.text_area("ملاحظات الطبيب المعالج", value=patient["notes"])
        if st.button("Save Notes / حفظ الملاحظات"):
            patient["notes"] = new_note
            st.success("تم تحديث ملاحظات الطبيب بنجاح.")

        st.write("**الأدوية الموصوفة:**")
        for m in patient["meds"]:
            st.write(f"- 💊 **{m['name']}** ({m['time']}) — *{m['status']}*")
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="medical-card">', unsafe_allow_html=True)
        st.subheader("📅 Outpatient Clinic Booking / حجز العيادات الخارجية")
        clinic = st.selectbox("اختر العيادة", ["Cardiology Clinic", "Orthopedics Clinic", "Internal Medicine Clinic", "Pediatrics Clinic"])
        appt_date = st.date_input("تاريخ الموعد")
        if st.button("Book Appointment / تأكيد الحجز"):
            patient["appointments"].append(f"{clinic} - {appt_date}")
            st.success("تم حجز موعد العيادة الخارجية وإضافته لملف المريض.")
        if patient["appointments"]:
            st.write("**المواعيد المحجوزة:**", patient["appointments"])
        st.markdown('</div>', unsafe_allow_html=True)

elif selected_page == "💓 Vital Signs Monitor":
    st.title("💓 Patient Vital Signs & Danger Alerts")
    p_names = [f"{p['id']} - {p['name']}" for p in st.session_state.patients]
    choice = st.selectbox("Select Patient / اختر المريض", p_names)
    patient = st.session_state.patients[p_names.index(choice)]

    vitals = patient["vitals"]
    latest_bp = vitals["BP_sys"][-1]
    latest_sugar = vitals["Sugar"][-1]
    latest_temp = vitals["Temp"][-1]
    latest_pulse = vitals["Pulse"][-1]

    c1, c2, c3, c4 = st.columns(4)
    bp_danger = latest_bp > 145 or latest_bp < 90
    sugar_danger = latest_sugar > 200 or latest_sugar < 70
    temp_danger = latest_temp > 38.0
    pulse_danger = latest_pulse > 105 or latest_pulse < 55

    c1.markdown(f'<div class="medical-card" style="border-color:{"#DC2626" if bp_danger else "#10B981"};"><div class="kpi-title">Blood Pressure (Sys)</div><div class="kpi-value" style="color:{"#DC2626" if bp_danger else "#0066CC"};">{latest_bp} mmHg</div></div>', unsafe_allow_html=True)
    c2.markdown(f'<div class="medical-card" style="border-color:{"#DC2626" if sugar_danger else "#10B981"};"><div class="kpi-title">Blood Sugar</div><div class="kpi-value" style="color:{"#DC2626" if sugar_danger else "#0066CC"};">{latest_sugar} mg/dL</div></div>', unsafe_allow_html=True)
    c3.markdown(f'<div class="medical-card" style="border-color:{"#DC2626" if temp_danger else "#10B981"};"><div class="kpi-title">Temperature</div><div class="kpi-value" style="color:{"#DC2626" if temp_danger else "#0066CC"};">{latest_temp} °C</div></div>', unsafe_allow_html=True)
    c4.markdown(f'<div class="medical-card" style="border-color:{"#DC2626" if pulse_danger else "#10B981"};"><div class="kpi-title">Heart Rate (Pulse)</div><div class="kpi-value" style="color:{"#DC2626" if pulse_danger else "#0066CC"};">{latest_pulse} bpm</div></div>', unsafe_allow_html=True)

    df_vitals = pd.DataFrame(vitals, index=["Reading 1", "Reading 2", "Reading 3", "Latest"])
    st.subheader("📈 Vital Signs Trend Chart")
    st.line_chart(df_vitals)

elif selected_page == "💊 Pharmacy & Stock Alerts":
    st.title("💊 Internal Pharmacy & Inventory Alerts")

    st.subheader("🚨 Critical Stock Alerts & Restock Requests")
    has_alerts = False
    for med in st.session_state.pharmacy:
        if med["stock"] == 0:
            has_alerts = True
            st.markdown(f'<div class="danger-alert">❌ نفد من المخزون (Out of Stock): {med["name"]} ({med["code"]}) — الكمية الحالية: 0</div>', unsafe_allow_html=True)
            if not med["restock_requested"]:
                if st.button(f"📦 إرسال طلب توريد عاجل لـ {med['name']}", key=f"req_{med['code']}"):
                    med["restock_requested"] = True
                    st.rerun()
            else:
                st.success(f"✅ تم إرسال طلب توريد عاجل للمخازن لصنف: {med['name']}")

        elif med["stock"] <= med["min_limit"]:
            has_alerts = True
            st.markdown(f'<div class="warning-alert">⚠️ قارب على الانتهاء (Low Stock): {med["name"]} ({med["code"]}) — المتبقي: {med["stock"]} عبوات فقط (الحد الأدنى: {med["min_limit"]})</div>', unsafe_allow_html=True)
            if not med["restock_requested"]:
                if st.button(f"📦 طلب تعزيز مخزون لـ {med['name']}", key=f"req_{med['code']}"):
                    med["restock_requested"] = True
                    st.rerun()
            else:
                st.info(f"⏳ طلب التعزيز قيد التنفيذ لصنف: {med['name']}")

    if not has_alerts:
        st.success("جميع الأدوية في الصيدلية متوفرة بكميات آمنة.")

    st.divider()
    st.subheader("📋 Full Pharmacy Inventory")
    df_pharm = pd.DataFrame(st.session_state.pharmacy)
    st.dataframe(df_pharm, use_container_width=True)

elif selected_page == "💊 Medication Reminders":
    st.title("💊 Patient Medication Schedule & Reminders")
    for patient in st.session_state.patients:
        st.markdown(f'<div class="medical-card"><h4>👤 {patient["name"]} ({patient["id"]}) — {patient["dept"]}</h4>', unsafe_allow_html=True)
        for idx, med in enumerate(patient["meds"]):
            c1, c2, c3 = st.columns([3, 2, 2])
            c1.write(f"💊 **{med['name']}**")
            c2.write(f"⏰ الموعد: **{med['time']}**")
            if med["status"] == "قيد الانتظار":
                if c3.button("✅ تأكيد إعطاء الجرعة", key=f"{patient['id']}_med_{idx}"):
                    med["status"] = "تم الإعطاء"
                    st.rerun()
            else:
                c3.success("تم الإعطاء ✔️")
        st.markdown('</div>', unsafe_allow_html=True)

elif selected_page == "👨‍⚕️ Doctors & Shifts":
    st.title("👨‍⚕️ Doctors Duty Roster & Shifts")
    st.dataframe(st.session_state.doctors_schedule, use_container_width=True)

    with st.expander("➕ Assign New Shift / إضافة وردية جديدة"):
        d_name = st.text_input("اسم الطبيب")
        d_dept = st.selectbox("القسم", list(st.session_state.departments.keys()))
        d_shift = st.selectbox("الوردية", ["Morning (08:00 - 16:00)", "Evening (16:00 - 00:00)", "Night (00:00 - 08:00)"])
        if st.button("Add Shift / إضافة للجدول"):
            if d_name:
                new_row = pd.DataFrame([{"Doctor Name": d_name, "Department": d_dept, "Shift": d_shift, "Status": "Scheduled"}])
                st.session_state.doctors_schedule = pd.concat([st.session_state.doctors_schedule, new_row], ignore_index=True)
                st.rerun()

elif selected_page == "🚑 Ambulance Dispatch":
    st.title("🚑 Ambulance Dispatch & Live Tracking")
    with st.form("amb_form"):
        address = st.text_input("عنوان الحالة الطارئة بالتفصيل")
        avail_ambs = [a["id"] for a in st.session_state.ambulances if a["status"] == "Available"]
        chosen_amb = st.selectbox("اختر أقرب سيارة إسعاف متاحة", avail_ambs if avail_ambs else ["لا توجد سيارات متاحة حالياً"])
        if st.form_submit_button("Dispatch Ambulance / إرسال سيارة الإسعاف"):
            if avail_ambs and address:
                for a in st.session_state.ambulances:
                    if a["id"] == chosen_amb:
                        a["status"] = "On Mission"
                        a["destination"] = address
                st.success(f"تم توجيه سيارة الإسعاف {chosen_amb} إلى العنوان المحدد.")
                st.rerun()

    st.subheader("📡 Live Fleet Status")
    for amb in st.session_state.ambulances:
        color = "#10B981" if amb["status"] == "Available" else "#F59E0B"
        st.markdown(f"""
        <div class="medical-card" style="border-left: 6px solid {color};">
            <b>🚑 {amb['id']}</b> | السائق: {amb['driver']} | الحالة: <span style="color:{color}; font-weight:bold;">{amb['status']}</span><br>
            <small>الموقع / الوجهة: {amb['destination'] if amb['status'] == 'On Mission' else amb['location']}</small>
        </div>
        """, unsafe_allow_html=True)

elif selected_page == "💳 Billing & Invoices":
    st.title("💳 Patient Billing & Cost Calculator")
    p_names = [f"{p['id']} - {p['name']}" for p in st.session_state.patients]
    choice = st.selectbox("Select Patient / اختر المريض", p_names)
    patient = st.session_state.patients[p_names.index(choice)]

    stay_total = patient["stay_days"] * patient["room_rate"]
    grand_total = stay_total + patient["tests_cost"] + patient["meds_cost"]

    st.markdown(f"""
    <div class="medical-card">
        <h3>🧾 Medical Invoice — {patient['name']} ({patient['id']})</h3>
        <hr>
        <p>🛏️ تكلفة الإقامة ({patient['stay_days']} أيام × {patient['room_rate']} جنيه): <b>{stay_total} EGP</b></p>
        <p>🔬 تكلفة التحاليل والأشعة: <b>{patient['tests_cost']} EGP</b></p>
        <p>💊 تكلفة الأدوية والمستلزمات الطبية: <b>{patient['meds_cost']} EGP</b></p>
        <hr>
        <h3 style="color:#0066CC;">الإجمالي المستحق: {grand_total} EGP</h3>
    </div>
    """, unsafe_allow_html=True)

elif selected_page == "📈 Hospital Analytics":
    st.title("📈 Hospital Analytics & Statistics")
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("📊 Daily Patient Admissions (Weekly)")
        daily_df = pd.DataFrame({
            "Day": ["Sat", "Sun", "Mon", "Tue", "Wed", "Thu", "Fri"],
            "Patients": [42, 55, 61, 48, 70, 65, 38]
        }).set_index("Day")
        st.bar_chart(daily_df)
    with c2:
        st.subheader("🏥 Most Crowded Departments")
        dept_df = pd.DataFrame({
            "Department": list(st.session_state.departments.keys()),
            "Occupied Beds": [d["occupied"] for d in st.session_state.departments.values()]
        }).set_index("Department")
        st.bar_chart(dept_df)

elif selected_page == "🏥 Operating Rooms":
    st.title("🏥 Operating Rooms (OR) Schedule")
    for idx, or_room in enumerate(st.session_state.operating_rooms):
        color = "#EF4444" if or_room["status"] == "In Progress" else ("#10B981" if or_room["status"] == "Available" else "#F59E0B")
        st.markdown(f"""
        <div class="medical-card" style="border-left: 6px solid {color};">
            <h4>{or_room['room']} — <span style="color:{color};">{or_room['status']}</span></h4>
            <p><b>العملية:</b> {or_room['surgery']} | <b>الجراح:</b> {or_room['surgeon']} | <b>الموعد:</b> {or_room['time']}</p>
        </div>
        """, unsafe_allow_html=True)
        new_status = st.selectbox("تحديث حالة الغرفة", ["Available", "In Progress", "Cleaning"], index=["Available", "In Progress", "Cleaning"].index(or_room["status"]), key=f"or_{idx}")
        if new_status != or_room["status"]:
            or_room["status"] = new_status
            st.rerun()

elif selected_page == "🩸 Blood Bank":
    st.title("🩸 Blood Bank Inventory & Urgent Appeals")
    cols = st.columns(4)
    for idx, (b_type, units) in enumerate(st.session_state.blood_bank.items()):
        with cols[idx % 4]:
            is_low = units <= 3
            border = "#DC2626" if is_low else "#0066CC"
            st.markdown(f"""
            <div class="medical-card" style="text-align:center; border-top: 5px solid {border};">
                <h2 style="color:{border};">{b_type}</h2>
                <h3>{units} Units</h3>
                {"<span style='color:#DC2626; font-weight:bold;'>🚨 نداء عاجل للتبرع!</span>" if is_low else "<span style='color:#10B981;'>مخزون آمن</span>"}
            </div>
            """, unsafe_allow_html=True)
            if st.button(f"+1 Unit ({b_type})", key=f"bb_{b_type}", use_container_width=True):
                st.session_state.blood_bank[b_type] += 1
                st.rerun()

elif selected_page == "📄 Patient Discharge & PDF":
    st.title("📄 Patient Discharge & Medical Report Export")
    p_names = [f"{p['id']} - {p['name']}" for p in st.session_state.patients]
    choice = st.selectbox("Select Patient for Discharge / اختر المريض", p_names)
    patient = st.session_state.patients[p_names.index(choice)]

    summary_notes = st.text_area("توصيات الخروج والمتابعة الطبية", value="حالة المريض مستقرة تماماً، ينصح بالراحة التامة والالتزام بمواعيد الأدوية والمتابعة في العيادة الخارجية.")

    if st.button("Generate Discharge Report / تجهيز تقرير الخروج", type="primary"):
        pdf_bytes = generate_discharge_pdf(patient, summary_notes)
        st.success("تم تجهيز تقرير الخروج الطبي بنجاح!")
        st.download_button(
            label="📥 Download PDF Report / تحميل التقرير بصيغة PDF",
            data=pdf_bytes,
            file_name=f"Discharge_Report_{patient['id']}.pdf",
            mime="application/pdf"
)
