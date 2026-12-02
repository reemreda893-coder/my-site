import os
import html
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
    page_icon=":material/local_hospital:",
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
        input_bg = "#111A2B"
        muted = "#9DB2CE"
        hover_bg = "rgba(59,130,246,.14)"
    else:
        bg_color = "#F4F8FB"
        card_bg = "#FFFFFF"
        text_color = "#0F2942"
        border_color = "#D0E2F2"
        accent_blue = "#0066CC"
        input_bg = "#FFFFFF"
        muted = "#64748B"
        hover_bg = "rgba(0,102,204,.07)"

    # إصلاحات إضافية للوضع الليلي فقط (تنبيهات Streamlit الفاتحة)
    dark_fixes = ""
    if st.session_state.dark_mode:
        dark_fixes = f"""
        div[data-testid="stAlert"] {{
            background-color: {card_bg} !important;
            border: 1px solid {border_color} !important;
        }}
        div[data-testid="stAlert"] [data-testid="stMarkdownContainer"] p {{
            color: {text_color} !important;
        }}
        div[data-testid="stAlert"] svg {{ fill: {accent_blue}; }}
        """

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

        #MainMenu, footer, [data-testid="stDecoration"], [data-testid="stMainMenu"],
        [data-testid="stStatusWidget"], .stDeployButton, [data-testid="stAppDeployButton"] {{ display: none !important; visibility: hidden !important; }}
        header[data-testid="stHeader"] {{ background: transparent; }}
        /* ---- أسهم فتح وقفل القائمة الجانبية: دايما ظاهرة ---- */
        [data-testid="stSidebarCollapseButton"],
        [data-testid="stSidebarCollapseButton"] button,
        [data-testid="stExpandSidebarButton"],
        [data-testid="stSidebarCollapsedControl"],
        [data-testid="collapsedControl"] {{
            display: flex !important; visibility: visible !important; opacity: 1 !important;
        }}
        [data-testid="stSidebarCollapseButton"] button,
        [data-testid="stExpandSidebarButton"],
        [data-testid="stExpandSidebarButton"] button,
        [data-testid="stSidebarCollapsedControl"] button,
        [data-testid="collapsedControl"] button {{
            background-color: {card_bg} !important; color: {text_color} !important;
            border: 1px solid {border_color} !important; border-radius: 10px !important;
        }}
        [data-testid="stSidebarCollapseButton"] svg, [data-testid="stSidebarCollapseButton"] span,
        [data-testid="stExpandSidebarButton"] svg, [data-testid="stExpandSidebarButton"] span,
        [data-testid="stSidebarCollapsedControl"] svg, [data-testid="collapsedControl"] svg {{
            color: {text_color} !important; fill: {text_color} !important;
        }}
        /* ---- شاشة الدخول ---- */
        .login-hero {{
            background: linear-gradient(150deg, #0052A3 0%, #0A7E5A 100%);
            border-radius: 22px; padding: 34px 28px; color: white; text-align: center;
            min-height: 470px; display: flex; flex-direction: column; justify-content: center; align-items: center;
            box-shadow: 0 10px 28px rgba(0, 82, 163, 0.28);
        }}
        .login-hero h1 {{ color: white !important; font-size: 34px; margin: 14px 0 4px 0; line-height: 1.15; }}
        .login-hero p {{ color: rgba(255,255,255,.88) !important; margin: 0; font-size: 15px; }}
        .role-line {{ font-size: 13px; color: {muted}; margin: 2px 0; }}
        .role-line b {{ color: {text_color}; }}
        .user-card {{
            background: {hover_bg}; border: 1px solid {border_color}; border-radius: 12px;
            padding: 10px 12px; margin: 10px 0; color: {text_color}; font-size: 14px;
        }}
        .item-meta {{ color: {muted}; font-size: 13px; }}
        [data-testid="stFormSubmitButton"] button[kind="primary"], [data-testid="stBaseButton-primaryFormSubmit"] {{
            background-color: #0A7E5A !important; border: none !important; color: #FFFFFF !important;
            font-weight: 700; border-radius: 10px;
        }}
        [data-testid="stFormSubmitButton"] button[kind="primary"] p, [data-testid="stBaseButton-primaryFormSubmit"] p {{ color: #FFFFFF !important; }}
        [data-testid="stBaseButton-segmented_controlActive"] {{
            background-color: {accent_blue} !important; border-color: {accent_blue} !important; color: #FFFFFF !important;
        }}
        [data-testid="stBaseButton-segmented_controlActive"] p {{ color: #FFFFFF !important; }}
        [data-testid="stBaseButton-segmented_control"] {{ background-color: {input_bg} !important; border-color: {border_color} !important; }}
        [data-testid="stBaseButton-segmented_control"] p, button[kind="segmented_control"] p {{ color: {text_color} !important; }}
        button[kind="segmented_control"] {{ background-color: {input_bg} !important; border-color: {border_color} !important; }}
        .stApp .stButton > button[kind="secondary"], .stApp [data-testid="stDownloadButton"] button,
        .stApp [data-testid="stFormSubmitButton"] button[kind="secondary"], .stApp [data-testid="stBaseButton-secondaryFormSubmit"] {{
            background-color: {card_bg}; color: {text_color}; border: 1px solid {border_color};
        }}
        .stApp .stButton > button[kind="secondary"]:hover, .stApp [data-testid="stDownloadButton"] button:hover {{
            color: {accent_blue}; border-color: {accent_blue};
        }}
        .stApp .stButton > button[kind="secondary"] p, .stApp [data-testid="stDownloadButton"] button p,
        .stApp [data-testid="stDownloadButton"] button span, .stApp .stButton > button[kind="secondary"] span {{ color: inherit !important; }}
        button[kind="segmented_controlActive"] {{
            background-color: {accent_blue} !important; border-color: {accent_blue} !important; color: #FFFFFF !important;
        }}
        button[kind="segmented_controlActive"] p {{ color: #FFFFFF !important; }}
        [data-testid="stButtonGroup"] button[role="radio"] {{
            background-color: {input_bg} !important; border: 1px solid {border_color} !important; color: {text_color} !important;
        }}
        [data-testid="stButtonGroup"] button[role="radio"] * {{ color: {text_color} !important; }}
        [data-testid="stButtonGroup"] button[role="radio"][aria-checked="true"] {{
            background-color: {accent_blue} !important; border-color: {accent_blue} !important;
        }}
        [data-testid="stButtonGroup"] button[role="radio"][aria-checked="true"] * {{ color: #FFFFFF !important; }}
        [data-testid="stSidebar"] .stButton > button > div {{ justify-content: flex-start !important; width: 100%; }}
        [data-testid="stSidebar"] .stButton > button [data-testid="stMarkdownContainer"] {{ text-align: left !important; flex: 1; }}
        .block-container {{ padding-top: 2rem; }}
        [data-testid="stSidebar"] {{ background-color: {card_bg}; border-right: 1px solid {border_color}; }}
        .stButton > button[kind="primary"] {{
            background-color: #0A7E5A; border: none; color: white; font-weight: 700;
            border-radius: 10px; padding: 0.6rem 1rem;
        }}
        .stButton > button[kind="primary"]:hover {{ background-color: #086647; }}
        .stButton > button {{ border-radius: 10px; }}

        /* ---- نص واضح القراءة في كل العناصر (فاتح/ليلي) ---- */
        .stApp [data-testid="stMarkdownContainer"] p,
        .stApp [data-testid="stMarkdownContainer"] li,
        [data-testid="stHeading"] h1, [data-testid="stHeading"] h2, [data-testid="stHeading"] h3,
        .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6,
        .stApp label, .stApp legend, .stApp small,
        [data-testid="stCaptionContainer"] {{
            color: {text_color};
        }}
        .stApp .stButton > button p,
        .stApp .stButton > button [data-testid="stMarkdownContainer"] p,
        .stApp .stButton > button span {{ color: inherit !important; }}

        /* ---- حقول الإدخال والقوائم المنسدلة ---- */
        .stTextInput input, .stNumberInput input, .stDateInput input,
        .stTextArea textarea, .stSelectbox input {{
            background-color: {input_bg} !important;
            color: {text_color} !important;
            border-color: {border_color} !important;
        }}
        .stTextInput input::placeholder, .stTextArea textarea::placeholder {{ color: {muted}; opacity: 1; }}
        .stNumberInput button {{
            background-color: {card_bg} !important; color: {text_color} !important;
            border-color: {border_color} !important;
        }}
        [data-baseweb="select"] > div {{
            background-color: {input_bg} !important;
            border-color: {border_color} !important;
        }}
        [data-baseweb="select"] span, [data-baseweb="select"] div {{ color: {text_color} !important; }}
        [data-baseweb="select"] svg {{ fill: {text_color}; }}
        [data-baseweb="popover"] [role="listbox"], [data-baseweb="menu"] {{
            background-color: {card_bg} !important;
        }}
        [data-baseweb="popover"] li, [data-baseweb="menu"] li {{ color: {text_color} !important; }}
        [data-baseweb="calendar"] {{ background-color: {card_bg} !important; }}
        [data-baseweb="calendar"] * {{ color: {text_color} !important; }}

        /* ---- Expander / DataFrame / Divider ---- */
        [data-testid="stExpander"] {{
            background-color: {card_bg} !important;
            border: 1px solid {border_color} !important;
            border-radius: 12px;
        }}
        [data-testid="stExpander"] summary {{
            background-color: {card_bg} !important;
            color: {text_color} !important;
            border-radius: 12px;
        }}
        [data-testid="stExpander"] summary:hover {{ color: {accent_blue} !important; }}
        [data-testid="stExpander"] summary p, [data-testid="stExpander"] summary span {{
            color: {text_color} !important;
        }}
        [data-testid="stExpander"] summary svg {{ fill: {text_color}; }}
        [data-testid="stDataFrame"] {{
            background-color: {card_bg}; border: 1px solid {border_color}; border-radius: 10px; padding: 6px;
        }}
        hr {{ border-color: {border_color}; }}

        /* ---- قائمة جانبية بأزرار وأيقونات ---- */
        .side-brand, .side-brand b {{ color: {text_color}; }}
        .nav-group {{
            font-size: 11.5px; font-weight: 800; letter-spacing: 1.2px; text-transform: uppercase;
            color: {muted}; margin: 16px 0 6px 4px;
        }}
        [data-testid="stSidebar"] .stButton > button {{
            width: 100%; text-align: left; justify-content: flex-start;
            padding: 0.5rem 0.9rem; font-weight: 600;
        }}
        [data-testid="stSidebar"] .stButton > button p {{ text-align: left; font-size: 15px; }}
        [data-testid="stSidebar"] .stButton > button[kind="secondary"] {{
            background-color: transparent;
            border: 1px solid transparent;
            color: {text_color};
        }}
        [data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover {{
            background-color: {hover_bg};
            color: {accent_blue};
            border-color: {border_color};
        }}
        [data-testid="stSidebar"] .stButton > button[kind="primary"] {{
            background: linear-gradient(135deg, #0052A3 0%, #0A7E5A 100%);
            border: none; color: #FFFFFF;
            box-shadow: 0 3px 8px rgba(0, 82, 163, 0.28);
        }}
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
        {dark_fixes}
    </style>
    """, unsafe_allow_html=True)

apply_custom_css()

# ---------------------------------------------------------
# 2. تهيئة البيانات في الذاكرة (In-Memory Database)
# ---------------------------------------------------------
esc = html.escape

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.role = None
    st.session_state.staff_name = ""

if "counters" not in st.session_state:
    st.session_state.counters = {"P": 1002, "ER": 3, "AMB": 103, "MED": 5, "INV": 1001, "OR": 3, "DOC": 4}

def nid(prefix):
    c = st.session_state.counters
    c[prefix] = c.get(prefix, 0) + 1
    return c[prefix]

def flash(msg):
    st.session_state.flash = msg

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

def sync_depts():
    """يحسب عدد الأسرّة والإشغال من خريطة الأسرّة دايماً"""
    new = {}
    for d, bl in st.session_state.beds.items():
        new[d] = {"total_beds": len(bl), "occupied": sum(1 for b in bl if b["status"] == "Occupied")}
    st.session_state.departments = new

sync_depts()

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
                {"id": 1, "name": "Concor 5mg", "time": "08:00 AM", "status": "تم الإعطاء"},
                {"id": 2, "name": "Glucophage 1000mg", "time": "02:00 PM", "status": "قيد الانتظار"}
            ],
            "notes": "المريض تحت الملاحظة المستمرة، يرجى قياس الضغط كل 4 ساعات.",
            "vitals": {"BP_sys": [140, 155, 165, 138], "Sugar": [180, 210, 240, 175], "Temp": [37.0, 37.2, 37.1, 36.9], "Pulse": [82, 95, 112, 85]},
            "stay_days": 3, "room_rate": 1200, "tests_cost": 1850, "meds_cost": 650,
            "appointments": ["عيادة الباطنة - الخميس 11:00 صباحاً"], "bed": None
        },
        {
            "id": "P-1002", "name": "مريم سامي يوسف", "age": 31, "gender": "أنثى",
            "dept": "Orthopedics", "diagnosis": "تثبيت كسر في عظمة الساق",
            "labs": "صورة دم كاملة CBC: هيموجلوبين 11.5",
            "radiology": "أشعة X-Ray على الساق اليسرى: التئام أولي جيد",
            "meds": [
                {"id": 3, "name": "Clexane 40mg", "time": "10:00 AM", "status": "تم الإعطاء"},
                {"id": 4, "name": "Panadol Extra", "time": "06:00 PM", "status": "قيد الانتظار"}
            ],
            "notes": "تجهيز المريضة لجلسة العلاج الطبيعي غداً صباحاً.",
            "vitals": {"BP_sys": [115, 120, 118, 122], "Sugar": [95, 102, 98, 100], "Temp": [36.8, 37.0, 38.6, 37.2], "Pulse": [76, 80, 88, 78]},
            "stay_days": 2, "room_rate": 1500, "tests_cost": 1200, "meds_cost": 900,
            "appointments": [], "bed": None
        }
    ]

if "doctors_schedule" not in st.session_state:
    st.session_state.doctors_schedule = [
        {"id": 1, "Doctor Name": "د. كريم الشاذلي", "Department": "Emergency (ER)", "Shift": "Morning (08:00 - 16:00)", "Status": "On Duty"},
        {"id": 2, "Doctor Name": "د. نورهان مجدي", "Department": "Pediatrics", "Shift": "Morning (08:00 - 16:00)", "Status": "On Duty"},
        {"id": 3, "Doctor Name": "د. طارق المنشاوي", "Department": "Orthopedics", "Shift": "Evening (16:00 - 00:00)", "Status": "Scheduled"},
        {"id": 4, "Doctor Name": "د. سلمى عبد العزيز", "Department": "Internal Medicine", "Shift": "Night (00:00 - 08:00)", "Status": "Scheduled"},
    ]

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
        {"id": 1, "room": "OR-1 (General Surgery)", "status": "In Progress", "surgery": "استئصال الزائدة الدودية", "surgeon": "د. خالد فؤاد", "time": "10:00 AM"},
        {"id": 2, "room": "OR-2 (Orthopedics)", "status": "Available", "surgery": "لا يوجد", "surgeon": "-", "time": "-"},
        {"id": 3, "room": "OR-3 (Cardiac & Vascular)", "status": "Cleaning", "surgery": "تعقيم وتجهيز بعد عملية", "surgeon": "-", "time": "12:30 PM"},
    ]

if "blood_bank" not in st.session_state:
    st.session_state.blood_bank = {
        "A+": 18, "A-": 3, "B+": 14, "B-": 2, "O+": 22, "O-": 1, "AB+": 9, "AB-": 4
    }

if "invoices" not in st.session_state:
    st.session_state.invoices = [
        {"id": "INV-1001", "patient": "محمود عبد الرحمن (P-1001)", "description": "كشف استشاري + تحاليل", "amount": 750, "status": "Unpaid"},
    ]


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

HERO_SVG = """<svg width="100%" viewBox="0 0 320 230" xmlns="http://www.w3.org/2000/svg" style="max-width:340px;">
  <rect x="70" y="26" width="150" height="196" rx="12" fill="#FFFFFF"/>
  <rect x="112" y="16" width="66" height="22" rx="7" fill="#0052A3"/>
  <circle cx="145" cy="27" r="5" fill="#FFFFFF"/>
  <g fill="#CFE3F7">
    <rect x="88" y="54" width="112" height="7" rx="3.5"/><rect x="88" y="72" width="86" height="7" rx="3.5"/><rect x="88" y="90" width="100" height="7" rx="3.5"/>
  </g>
  <g fill="none" stroke="#0A7E5A" stroke-width="4" stroke-linecap="round" stroke-linejoin="round">
    <path d="M88 118 l7 7 l13 -15"/><path d="M88 142 l7 7 l13 -15"/>
  </g>
  <g fill="#CFE3F7"><rect x="122" y="116" width="78" height="7" rx="3.5"/><rect x="122" y="140" width="62" height="7" rx="3.5"/></g>
  <polyline points="88,196 112,196 124,174 138,214 150,184 158,196 202,196" fill="none" stroke="#0052A3" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>
  <g fill="none" stroke="#10242F" stroke-width="5" stroke-linecap="round">
    <path d="M232 128 Q232 206 270 206 Q300 206 300 176 L300 160"/><path d="M232 128 Q232 108 220 108"/>
  </g>
  <circle cx="300" cy="148" r="14" fill="#7CF0B0" stroke="#10242F" stroke-width="4"/>
  <circle cx="220" cy="108" r="4.5" fill="#10242F"/>
</svg>"""

ROLES = {
    "Doctor":  {"color": "#0066CC", "ar": "ملفات المرضى، الطوارئ، المؤشرات الحيوية، العمليات"},
    "Nurse":   {"color": "#0A7E5A", "ar": "خريطة الأسرّة، جرعات الأدوية، بنك الدم"},
    "Manager": {"color": "#7C3AED", "ar": "الإدارة، الإحصائيات، الفواتير، الصيدلية"},
}

if not st.session_state.logged_in:
    left, right = st.columns([1.1, 1], gap="large")
    with left:
        st.markdown(
            '<div class="login-hero">' + HERO_SVG +
            '<h1>Smart Hospital System</h1><p>Internal Medical Staff Portal</p></div>',
            unsafe_allow_html=True)
    with right:
        st.write("")
        with st.container(border=True):
            st.markdown('<div class="login-title">Staff Login</div>', unsafe_allow_html=True)
            st.markdown('<div class="ar" style="text-align:center;color:#64748B;margin-bottom:12px;">سجّل دخولك واختار وظيفتك</div>', unsafe_allow_html=True)
            with st.form("login_form"):
                staff_name = st.text_input("Full Name", placeholder="الاسم الكامل - مثال: د. أحمد محمود")
                role_sel = st.segmented_control("Select Your Role", list(ROLES.keys()), default="Doctor", key="login_role")
                submitted = st.form_submit_button("Login to System", type="primary", use_container_width=True)
            if submitted:
                if staff_name.strip() == "":
                    st.warning("يرجى إدخال اسم الموظف أولاً.")
                elif not role_sel:
                    st.warning("اختار وظيفتك (Doctor / Nurse / Manager).")
                else:
                    st.session_state.logged_in = True
                    st.session_state.role = role_sel
                    st.session_state.staff_name = staff_name.strip()
                    st.rerun()
            for rname, r in ROLES.items():
                st.markdown(f'<div class="role-line ar"><b>{rname}:</b> {r["ar"]}</div>', unsafe_allow_html=True)
            login_dark = st.toggle("Dark Mode / الوضع الليلي", value=st.session_state.dark_mode, key="login_dark_toggle")
            if login_dark != st.session_state.dark_mode:
                st.session_state.dark_mode = login_dark
                st.rerun()
    st.stop()

# ---------------------------------------------------------
# 5. القائمة الجانبية وتحديد الصفحات حسب الدور (Role-Based Access)
# ---------------------------------------------------------
PAGES = {
    "dashboard": ("Departments & Smart KPIs", ":material/dashboard:"),
    "analytics": ("Hospital Analytics", ":material/monitoring:"),
    "pharmacy": ("Pharmacy & Stock Alerts", ":material/medication:"),
    "shifts": ("Doctors & Shifts", ":material/stethoscope:"),
    "ambulance": ("Ambulance Dispatch", ":material/emergency:"),
    "blood": ("Blood Bank", ":material/bloodtype:"),
    "or": ("Operating Rooms", ":material/meeting_room:"),
    "billing": ("Billing & Invoices", ":material/receipt_long:"),
    "er": ("Emergency Reception (ER)", ":material/crisis_alert:"),
    "file": ("Patient Medical File", ":material/folder_shared:"),
    "vitals": ("Vital Signs Monitor", ":material/monitor_heart:"),
    "discharge": ("Patient Discharge & PDF", ":material/assignment_turned_in:"),
    "beds": ("Interactive Bed Map", ":material/bed:"),
    "meds": ("Medication Reminders", ":material/alarm:"),
}
NAV_GROUPS = {
    "Manager": [
        ("Overview", ["dashboard", "analytics"]),
        ("Clinical Operations", ["pharmacy", "shifts", "ambulance", "blood", "or"]),
        ("Finance", ["billing"]),
    ],
    "Doctor": [
        ("Overview", ["dashboard"]),
        ("Patient Care", ["er", "file", "vitals", "discharge"]),
        ("Operations", ["or", "shifts"]),
    ],
    "Nurse": [
        ("Overview", ["dashboard"]),
        ("Patient Care", ["beds", "meds", "vitals", "er"]),
        ("Operations", ["blood", "ambulance"]),
    ],
}

with st.sidebar:
    st.markdown(f'<div class="side-brand" style="display:flex;align-items:center;gap:10px;">{LOGO_SVG.replace("64","36")}<b style="font-size:18px;">Smart Hospital</b></div>', unsafe_allow_html=True)
    st.markdown(f'<div class="user-card"><b>{esc(st.session_state.staff_name)}</b><br><span class="item-meta">Role: {esc(st.session_state.role)}</span></div>', unsafe_allow_html=True)

    dark_toggle = st.toggle("Dark Mode / الوضع الليلي", value=st.session_state.dark_mode)
    if dark_toggle != st.session_state.dark_mode:
        st.session_state.dark_mode = dark_toggle
        st.rerun()

    st.divider()

    groups = NAV_GROUPS[st.session_state.role]
    allowed_pages = [p for _, items in groups for p in items]
    if st.session_state.get("current_page") not in allowed_pages:
        st.session_state.current_page = allowed_pages[0]

    for group_title, items in groups:
        st.markdown(f'<div class="nav-group">{group_title}</div>', unsafe_allow_html=True)
        for pkey in items:
            label, icon = PAGES[pkey]
            is_active = st.session_state.current_page == pkey
            if st.button(label, key=f"nav_{pkey}", icon=icon, use_container_width=True,
                         type="primary" if is_active else "secondary"):
                st.session_state.current_page = pkey
                st.rerun()

    selected_page = st.session_state.current_page

    st.divider()
    st.markdown("**Quick Patient Search**")
    quick_search = st.text_input("ابحث بالاسم أو الرقم (مثال: P-1001)")
    if quick_search:
        matches = [p for p in st.session_state.patients if quick_search.lower() in p["id"].lower() or quick_search in p["name"]]
        if matches:
            for m in matches:
                st.info(f"**{m['id']}**: {m['name']} ({m['dept']})")
        else:
            st.error("لا يوجد مريض مطابق.")

    if st.button("Logout / تسجيل الخروج", icon=":material/logout:", use_container_width=True):
        st.session_state.logged_in = False
        st.session_state.role = None
        st.rerun()

# ---------------------------------------------------------
# 6. دوال مساعدة
# ---------------------------------------------------------
def free_patient_bed(patient):
    """يفضّي السرير المرتبط بالمريض (لو موجود)"""
    bed_ref = patient.get("bed")
    if bed_ref:
        dept, bed_id = bed_ref
        for b in st.session_state.beds.get(dept, []):
            if b["bed_id"] == bed_id:
                b["status"], b["patient"] = "Available", "فارغ"
        sync_depts()

def patient_total(p):
    return p["stay_days"] * p["room_rate"] + p["tests_cost"] + p["meds_cost"]

def discharge_patient(patient, settle=True):
    """تصفية الحساب وخروج المريض ومسحه من القوائم"""
    if settle:
        st.session_state.invoices.append({
            "id": f"INV-{nid('INV')}", "patient": f"{patient['name']} ({patient['id']})",
            "description": "الفاتورة النهائية عند الخروج", "amount": patient_total(patient), "status": "Paid"})
        for inv in st.session_state.invoices:
            if inv["patient"].endswith(f"({patient['id']})") and inv["status"] == "Unpaid":
                inv["status"] = "Paid"
    free_patient_bed(patient)
    st.session_state.patients = [p for p in st.session_state.patients if p["id"] != patient["id"]]

def pick_patient(label="Select Patient / اختر المريض", key=None):
    pats = st.session_state.patients
    if not pats:
        st.info("لا يوجد مرضى حالياً. أضف مريض جديد من صفحة Patient Medical File.")
        return None
    names = [f"{p['id']} - {p['name']}" for p in pats]
    choice = st.selectbox(label, names, key=key)
    return pats[names.index(choice)]

def section_title(text):
    st.title(text)
    msg = st.session_state.pop("flash", None)
    if msg:
        st.success(msg)

def dept_names():
    return list(st.session_state.beds.keys())

# ---------------------------------------------------------
# 7. محتوى الصفحات
# ---------------------------------------------------------
if selected_page == "dashboard":
    st.markdown(f'''<div class="welcome-banner"><h2 style="margin:0;color:white;">Welcome, {esc(st.session_state.staff_name)}</h2>
    <div class="ar" style="opacity:.9;">{st.session_state.role} — {ROLES[st.session_state.role]["ar"]}</div></div>''', unsafe_allow_html=True)
    section_title("Departments Dashboard & Smart Occupancy")

    total_beds = sum(d["total_beds"] for d in st.session_state.departments.values())
    occupied_beds = sum(d["occupied"] for d in st.session_state.departments.values())
    available_beds = total_beds - occupied_beds
    occupancy_rate = round((occupied_beds / total_beds) * 100, 1) if total_beds else 0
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

    st.subheader("Hospital Departments Status")
    with st.expander("Add / Delete Department", icon=":material/add_circle:"):
        with st.form("add_dept_form", clear_on_submit=True):
            c1, c2 = st.columns([3, 1])
            new_dept = c1.text_input("اسم القسم الجديد (Department name)")
            new_beds = c2.number_input("عدد الأسرّة", min_value=1, max_value=60, value=8)
            if st.form_submit_button("Add Department / إضافة قسم", type="primary"):
                name = new_dept.strip()
                if not name:
                    st.warning("اكتب اسم القسم.")
                elif name in st.session_state.beds:
                    st.warning("القسم ده موجود بالفعل.")
                else:
                    st.session_state.beds[name] = [{"bed_id": f"B-{i:02d}", "status": "Available", "patient": "فارغ"} for i in range(1, int(new_beds) + 1)]
                    sync_depts()
                    flash(f"تمت إضافة قسم {name}.")
                    st.rerun()
        if len(st.session_state.beds) > 1:
            del_dept = st.selectbox("اختر قسم للحذف", dept_names(), key="del_dept_sel")
            if st.button("Delete Department / حذف القسم", icon=":material/delete:", key="del_dept_btn"):
                del st.session_state.beds[del_dept]
                sync_depts()
                flash(f"تم حذف قسم {del_dept}.")
                st.rerun()
        else:
            st.caption("لازم يفضل قسم واحد على الأقل.")

    dept_items = list(st.session_state.departments.items())
    for row_start in range(0, len(dept_items), 4):
        cols = st.columns(4)
        for j, (dept, info) in enumerate(dept_items[row_start:row_start + 4]):
            free = info["total_beds"] - info["occupied"]
            ratio = info["occupied"] / info["total_beds"] if info["total_beds"] else 0
            if ratio >= 0.85:
                color, status_ar = "#EF4444", "مزدحم جداً (حرج)"
            elif ratio >= 0.60:
                color, status_ar = "#F59E0B", "إشغال متوسط"
            else:
                color, status_ar = "#10B981", "متاح بشكل جيد"
            with cols[j]:
                st.markdown(f"""
                <div class="medical-card" style="border-top: 6px solid {color};">
                    <h4>{esc(dept)}</h4>
                    <p><b>المرضى الحاليون:</b> {info['occupied']}</p>
                    <p><b>الأسرّة الفارغة:</b> {free}</p>
                    <span style="background-color:{color}; color:white; padding:4px 10px; border-radius:12px; font-size:13px;">{status_ar}</span>
                </div>
                """, unsafe_allow_html=True)

elif selected_page == "beds":
    section_title("Interactive Hospital Bed Map")
    selected_dept = st.selectbox("Select Department / اختر القسم", dept_names())

    c_add, c_rem, _sp = st.columns([1, 1, 3])
    if c_add.button("Add Bed", icon=":material/add:", use_container_width=True):
        bl = st.session_state.beds[selected_dept]
        bl.append({"bed_id": f"B-{len(bl)+1:02d}", "status": "Available", "patient": "فارغ"})
        sync_depts()
        st.rerun()
    if c_rem.button("Remove Last Bed", icon=":material/remove:", use_container_width=True):
        bl = st.session_state.beds[selected_dept]
        if bl and bl[-1]["status"] == "Available":
            bl.pop()
            sync_depts()
            st.rerun()
        else:
            st.warning("آخر سرير مشغول أو مفيش أسرّة. أخلي السرير الأول.")

    beds_list = st.session_state.beds[selected_dept]
    cols = st.columns(5)
    for i, bed in enumerate(beds_list):
        with cols[i % 5]:
            is_avail = bed["status"] == "Available"
            bg = "#D1FAE5" if is_avail else "#FEE2E2"
            txt = "#065F46" if is_avail else "#991B1B"
            st.markdown(f"""
            <div class="bed-box" style="background-color:{bg}; color:{txt}; border:1px solid {txt};">
                {bed['bed_id']}<br>
                <small>{bed['status']}</small><br>
                <small>{esc(bed['patient'])}</small>
            </div>
            """, unsafe_allow_html=True)

            btn_label = "حجز السرير" if is_avail else "إخلاء السرير"
            if st.button(btn_label, key=f"{selected_dept}_{bed['bed_id']}", use_container_width=True):
                if is_avail:
                    bed["status"] = "Occupied"
                    bed["patient"] = "مريض محجوز حديثاً"
                else:
                    for p in st.session_state.patients:
                        if p.get("bed") == [selected_dept, bed["bed_id"]] or p.get("bed") == (selected_dept, bed["bed_id"]):
                            p["bed"] = None
                    bed["status"] = "Available"
                    bed["patient"] = "فارغ"
                sync_depts()
                st.rerun()

elif selected_page == "er":
    section_title("Emergency Triage & Reception")

    def add_er_case():
        name = st.session_state.get("er_name", "").strip()
        complaint = st.session_state.get("er_complaint", "").strip()
        if not name or not complaint:
            st.session_state.er_warn = True
            return
        sev = st.session_state.er_sev
        prio_map = {"Critical": 1, "Moderate": 2, "Mild": 3}
        st.session_state.er_queue.append({
            "id": f"ER-{nid('ER'):02d}", "name": name, "age": st.session_state.er_age, "severity": sev,
            "priority": prio_map[sev], "complaint": complaint, "time": datetime.now().strftime("%I:%M %p")})
        st.session_state.er_queue.sort(key=lambda x: x["priority"])
        st.session_state.er_name = ""
        st.session_state.er_complaint = ""
        st.session_state.er_warn = False
        flash("تم تسجيل الحالة وترتيب القائمة تلقائياً حسب الأولوية القصوى.")

    with st.expander("Register New Emergency Patient / تسجيل حالة طوارئ جديدة", expanded=True, icon=":material/add_circle:"):
        c1, c2, c3 = st.columns(3)
        c1.text_input("اسم المريض", key="er_name")
        c2.number_input("العمر", min_value=1, max_value=120, value=30, key="er_age")
        c3.selectbox("Severity Level / درجة الخطورة", ["Critical", "Moderate", "Mild"], key="er_sev")
        st.text_input("الشكوى الطبية / التشخيص المبدئي", key="er_complaint")
        if st.session_state.get("er_complaint"):
            sug_dept, sug_sev, _m = suggest_triage(st.session_state.er_complaint, st.session_state.er_age)
            st.info(f"Suggested department: **{sug_dept}** | Suggested severity: **{sug_sev}**  \n"
                    "اقتراح للتنظيم فقط بقواعد بسيطة، وليس تشخيصاً طبياً. القرار النهائي للطبيب.")
        st.button("Add to Triage Queue / إضافة لقائمة الطوارئ", type="primary", icon=":material/add:", on_click=add_er_case)
        if st.session_state.get("er_warn"):
            st.warning("اكتب اسم المريض والشكوى الأول.")

    st.subheader("Prioritized Emergency Queue (الحالات الحرجة أولاً)")
    st.session_state.er_queue.sort(key=lambda x: x["priority"])
    if not st.session_state.er_queue:
        st.info("مفيش حالات طوارئ حالياً.")
    for case in list(st.session_state.er_queue):
        badge_color = "#DC2626" if case["severity"] == "Critical" else ("#D97706" if case["severity"] == "Moderate" else "#059669")
        st.markdown(f"""
        <div class="medical-card" style="border-left: 8px solid {badge_color}; margin-bottom:6px;">
            <span style="background:{badge_color}; color:white; padding:3px 10px; border-radius:8px; font-weight:bold;">{case['severity']}</span>
            <strong style="font-size:18px; margin-right:10px;"> {esc(case['name'])} ({case['age']} سنة)</strong> — <small>{case['time']}</small>
            <p style="margin-top:8px;"><b>الشكوى:</b> {esc(case['complaint'])}</p>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Delete Case / حذف الحالة", key=f"del_{case['id']}", icon=":material/delete:"):
            st.session_state.er_queue = [c for c in st.session_state.er_queue if c["id"] != case["id"]]
            st.rerun()

elif selected_page == "file":
    section_title("Electronic Medical Record (EMR)")

    with st.expander("Add New Patient / إضافة مريض جديد", icon=":material/person_add:"):
        with st.form("add_patient_form", clear_on_submit=True):
            c1, c2, c3 = st.columns([3, 1, 1])
            n_name = c1.text_input("اسم المريض")
            n_age = c2.number_input("العمر", min_value=0, max_value=120, value=30)
            n_gender = c3.selectbox("النوع", ["ذكر", "أنثى"])
            c4, c5 = st.columns(2)
            n_dept = c4.selectbox("القسم", dept_names())
            n_rate = c5.number_input("سعر الإقامة لليوم (EGP)", min_value=0, value=1000, step=100)
            n_diag = st.text_input("التشخيص")
            n_bed = st.checkbox("احجز سرير فاضي في القسم تلقائياً", value=True)
            if st.form_submit_button("Add Patient / حفظ المريض", type="primary"):
                if not n_name.strip():
                    st.warning("اكتب اسم المريض.")
                else:
                    bed_ref = None
                    if n_bed:
                        for b in st.session_state.beds[n_dept]:
                            if b["status"] == "Available":
                                b["status"], b["patient"] = "Occupied", n_name.strip()
                                bed_ref = [n_dept, b["bed_id"]]
                                break
                        sync_depts()
                    st.session_state.patients.append({
                        "id": f"P-{nid('P')}", "name": n_name.strip(), "age": int(n_age), "gender": n_gender,
                        "dept": n_dept, "diagnosis": n_diag.strip() or "-", "labs": "-", "radiology": "-", "meds": [],
                        "notes": "", "vitals": {"BP_sys": [120], "Sugar": [100], "Temp": [37.0], "Pulse": [80]},
                        "stay_days": 1, "room_rate": int(n_rate), "tests_cost": 0, "meds_cost": 0,
                        "appointments": [], "bed": bed_ref})
                    flash("تمت إضافة المريض.")
                    st.rerun()

    patient = pick_patient()
    if patient:
        col1, col2 = st.columns(2)
        with col1:
            with st.container(border=True):
                st.subheader("Patient Demographics")
                st.write(f"**الاسم:** {patient['name']} | **الرقم الطبي:** {patient['id']}")
                st.write(f"**العمر:** {patient['age']} سنة | **النوع:** {patient['gender']}")
                st.write(f"**القسم:** {patient['dept']}")
                st.write(f"**التشخيص:** {patient['diagnosis']}")

            with st.container(border=True):
                st.subheader("Labs & Radiology")
                new_labs = st.text_input("التحاليل الطبية", value=patient["labs"], key=f"labs_{patient['id']}")
                new_rad = st.text_input("الأشعة التشخيصية", value=patient["radiology"], key=f"rad_{patient['id']}")
                if st.button("Save Labs & Radiology / حفظ", key=f"savelab_{patient['id']}"):
                    patient["labs"], patient["radiology"] = new_labs, new_rad
                    flash("تم حفظ التحاليل والأشعة.")
                    st.rerun()

        with col2:
            with st.container(border=True):
                st.subheader("Doctor Notes & Medications")
                new_note = st.text_area("ملاحظات الطبيب المعالج", value=patient["notes"], key=f"note_{patient['id']}")
                if st.button("Save Notes / حفظ الملاحظات", key=f"savenote_{patient['id']}"):
                    patient["notes"] = new_note
                    flash("تم تحديث ملاحظات الطبيب بنجاح.")
                    st.rerun()

                st.write("**الأدوية الموصوفة:**")
                if not patient["meds"]:
                    st.caption("مفيش أدوية. تقدر تضيف من صفحة Medication Reminders.")
                for m in patient["meds"]:
                    st.write(f"- **{m['name']}** ({m['time']}) — *{m['status']}*")

            with st.container(border=True):
                st.subheader("Outpatient Clinic Booking / حجز العيادات الخارجية")
                clinic = st.selectbox("اختر العيادة", ["Cardiology Clinic", "Orthopedics Clinic", "Internal Medicine Clinic", "Pediatrics Clinic"], key=f"clinic_{patient['id']}")
                appt_date = st.date_input("تاريخ الموعد", key=f"appt_{patient['id']}")
                if st.button("Book Appointment / تأكيد الحجز", key=f"book_{patient['id']}"):
                    patient["appointments"].append(f"{clinic} - {appt_date}")
                    flash("تم حجز موعد العيادة الخارجية وإضافته لملف المريض.")
                    st.rerun()
                for ai, appt in enumerate(list(patient["appointments"])):
                    a1, a2 = st.columns([5, 1])
                    a1.write(appt)
                    if a2.button("Delete", key=f"delappt_{patient['id']}_{ai}", icon=":material/delete:"):
                        patient["appointments"].pop(ai)
                        st.rerun()

        st.divider()
        if st.button("Delete Patient Record / حذف المريض", icon=":material/delete:", key=f"delpat_{patient['id']}"):
            free_patient_bed(patient)
            st.session_state.patients = [p for p in st.session_state.patients if p["id"] != patient["id"]]
            flash("تم حذف ملف المريض.")
            st.rerun()

elif selected_page == "vitals":
    section_title("Patient Vital Signs & Danger Alerts")
    patient = pick_patient()
    if patient:
        vitals = patient["vitals"]

        with st.expander("Add New Vital Signs Reading / إضافة قراءة جديدة", icon=":material/add_circle:"):
            with st.form(f"vit_form_{patient['id']}", clear_on_submit=True):
                v1, v2, v3, v4 = st.columns(4)
                n_bp = v1.number_input("Blood Pressure (Sys)", min_value=40, max_value=300, value=120)
                n_sugar = v2.number_input("Blood Sugar", min_value=20, max_value=700, value=100)
                n_temp = v3.number_input("Temperature", min_value=30.0, max_value=45.0, value=37.0, step=0.1)
                n_pulse = v4.number_input("Heart Rate", min_value=20, max_value=250, value=80)
                if st.form_submit_button("Add Reading / حفظ القراءة", type="primary"):
                    vitals["BP_sys"].append(int(n_bp))
                    vitals["Sugar"].append(int(n_sugar))
                    vitals["Temp"].append(float(n_temp))
                    vitals["Pulse"].append(int(n_pulse))
                    flash("تمت إضافة القراءة.")
                    st.rerun()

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

        n_read = len(vitals["BP_sys"])
        idx_labels = [f"Reading {i+1}" for i in range(n_read - 1)] + ["Latest"] if n_read > 1 else ["Latest"]
        df_vitals = pd.DataFrame(vitals, index=idx_labels)
        st.subheader("Vital Signs Trend Chart")
        st.line_chart(df_vitals)
        if n_read > 1:
            if st.button("Delete Latest Reading / حذف آخر قراءة", icon=":material/delete:", key=f"delvit_{patient['id']}"):
                for k in vitals:
                    vitals[k].pop()
                st.rerun()

elif selected_page == "pharmacy":
    section_title("Internal Pharmacy & Inventory Alerts")

    with st.expander("Add New Medicine / إضافة دواء جديد", icon=":material/add_circle:"):
        with st.form("add_med_form", clear_on_submit=True):
            m1, m2 = st.columns(2)
            nm_name = m1.text_input("اسم الدواء")
            nm_cat = m2.text_input("التصنيف (مثال: Antibiotic)")
            m3, m4 = st.columns(2)
            nm_stock = m3.number_input("الكمية الحالية", min_value=0, value=10)
            nm_min = m4.number_input("الحد الأدنى", min_value=0, value=10)
            if st.form_submit_button("Add Medicine / إضافة", type="primary"):
                if not nm_name.strip():
                    st.warning("اكتب اسم الدواء.")
                else:
                    st.session_state.pharmacy.append({
                        "code": f"MED-{nid('MED'):02d}", "name": nm_name.strip(), "category": nm_cat.strip() or "General",
                        "stock": int(nm_stock), "min_limit": int(nm_min), "restock_requested": False})
                    flash("تمت إضافة الدواء للمخزون.")
                    st.rerun()

    st.subheader("Critical Stock Alerts & Restock Requests")
    has_alerts = False
    for med in st.session_state.pharmacy:
        if med["stock"] == 0:
            has_alerts = True
            st.markdown(f'<div class="danger-alert">نفد من المخزون (Out of Stock): {esc(med["name"])} ({med["code"]}) — الكمية الحالية: 0</div>', unsafe_allow_html=True)
            if not med["restock_requested"]:
                if st.button(f"إرسال طلب توريد عاجل لـ {med['name']}", key=f"req_{med['code']}", icon=":material/inventory_2:"):
                    med["restock_requested"] = True
                    st.rerun()
            else:
                st.success(f"تم إرسال طلب توريد عاجل للمخازن لصنف: {med['name']}")

        elif med["stock"] <= med["min_limit"]:
            has_alerts = True
            st.markdown(f'<div class="warning-alert">قارب على الانتهاء (Low Stock): {esc(med["name"])} ({med["code"]}) — المتبقي: {med["stock"]} عبوات فقط (الحد الأدنى: {med["min_limit"]})</div>', unsafe_allow_html=True)
            if not med["restock_requested"]:
                if st.button(f"طلب تعزيز مخزون لـ {med['name']}", key=f"req_{med['code']}", icon=":material/inventory_2:"):
                    med["restock_requested"] = True
                    st.rerun()
            else:
                st.info(f"طلب التعزيز قيد التنفيذ لصنف: {med['name']}")

    if not has_alerts:
        st.success("جميع الأدوية في الصيدلية متوفرة بكميات آمنة.")

    st.divider()
    st.subheader("Full Pharmacy Inventory")
    if st.session_state.pharmacy:
        df_pharm = pd.DataFrame(st.session_state.pharmacy)
        st.dataframe(df_pharm, use_container_width=True)

        with st.expander("Update Stock / Delete Medicine", icon=":material/edit:"):
            names = [f"{m['code']} - {m['name']}" for m in st.session_state.pharmacy]
            sel = st.selectbox("اختر الدواء", names, key="ph_sel")
            med = st.session_state.pharmacy[names.index(sel)]
            new_stock = st.number_input("الكمية الجديدة", min_value=0, value=int(med["stock"]), key=f"ph_stock_{med['code']}")
            b1, b2, _x = st.columns([1, 1, 2])
            if b1.button("Update Stock", icon=":material/save:", key="ph_upd", use_container_width=True):
                med["stock"] = int(new_stock)
                if med["stock"] > med["min_limit"]:
                    med["restock_requested"] = False
                flash("تم تحديث الكمية.")
                st.rerun()
            if b2.button("Delete", icon=":material/delete:", key="ph_del", use_container_width=True):
                st.session_state.pharmacy = [m for m in st.session_state.pharmacy if m["code"] != med["code"]]
                flash("تم حذف الدواء.")
                st.rerun()
    else:
        st.info("المخزون فاضي. أضف دواء جديد من فوق.")

elif selected_page == "meds":
    section_title("Patient Medication Schedule & Reminders")

    if st.session_state.patients:
        with st.expander("Add Medication Reminder / إضافة دواء ومعاد", icon=":material/add_circle:"):
            with st.form("add_medrem_form", clear_on_submit=True):
                names = [f"{p['id']} - {p['name']}" for p in st.session_state.patients]
                r_pat = st.selectbox("المريض", names)
                r1, r2 = st.columns(2)
                r_name = r1.text_input("اسم الدواء والجرعة (مثال: Augmentin 1g)")
                r_time = r2.text_input("الموعد", value="08:00 AM")
                if st.form_submit_button("Add Reminder / إضافة", type="primary"):
                    if not r_name.strip():
                        st.warning("اكتب اسم الدواء.")
                    else:
                        st.session_state.patients[names.index(r_pat)]["meds"].append(
                            {"id": nid("MED") + 1000, "name": r_name.strip(), "time": r_time.strip() or "-", "status": "قيد الانتظار"})
                        flash("تمت إضافة الدواء.")
                        st.rerun()
    else:
        st.info("لا يوجد مرضى حالياً.")

    for patient in st.session_state.patients:
        with st.container(border=True):
            st.markdown(f'<h4>{esc(patient["name"])} ({patient["id"]}) — {patient["dept"]}</h4>', unsafe_allow_html=True)
            if not patient["meds"]:
                st.caption("مفيش أدوية مسجلة.")
            for idx, med in enumerate(list(patient["meds"])):
                c1, c2, c3, c4 = st.columns([3, 2, 2, 1])
                c1.write(f"**{med['name']}**")
                c2.write(f"الموعد: **{med['time']}**")
                if med["status"] == "قيد الانتظار":
                    if c3.button("تأكيد إعطاء الجرعة", key=f"{patient['id']}_med_{med['id']}", icon=":material/check_circle:"):
                        med["status"] = "تم الإعطاء"
                        st.rerun()
                else:
                    c3.success("تم الإعطاء")
                if c4.button("Delete", key=f"{patient['id']}_meddel_{med['id']}", icon=":material/delete:"):
                    patient["meds"] = [m for m in patient["meds"] if m["id"] != med["id"]]
                    st.rerun()

elif selected_page == "shifts":
    section_title("Doctors Duty Roster & Shifts")

    with st.expander("Assign New Shift / إضافة وردية جديدة", icon=":material/add_circle:"):
        with st.form("add_shift_form", clear_on_submit=True):
            d_name = st.text_input("اسم الطبيب")
            d_dept = st.selectbox("القسم", dept_names())
            d_shift = st.selectbox("الوردية", ["Morning (08:00 - 16:00)", "Evening (16:00 - 00:00)", "Night (00:00 - 08:00)"])
            d_status = st.selectbox("الحالة", ["Scheduled", "On Duty", "Off Duty"])
            if st.form_submit_button("Add Shift / إضافة للجدول", type="primary"):
                if not d_name.strip():
                    st.warning("اكتب اسم الطبيب.")
                else:
                    st.session_state.doctors_schedule.append(
                        {"id": nid("DOC"), "Doctor Name": d_name.strip(), "Department": d_dept, "Shift": d_shift, "Status": d_status})
                    flash("تمت إضافة الوردية.")
                    st.rerun()

    sched = st.session_state.doctors_schedule
    if sched:
        st.dataframe(pd.DataFrame(sched).drop(columns=["id"]), use_container_width=True)
        with st.expander("Change Status / Delete Shift", icon=":material/edit:"):
            labels = [f"{s['Doctor Name']} - {s['Shift']}" for s in sched]
            sel = st.selectbox("اختر الوردية", labels, key="shift_sel")
            row = sched[labels.index(sel)]
            statuses = ["Scheduled", "On Duty", "Off Duty"]
            new_status = st.selectbox("الحالة", statuses, index=statuses.index(row["Status"]) if row["Status"] in statuses else 0, key=f"shift_status_{row['id']}")
            b1, b2, _x = st.columns([1, 1, 2])
            if b1.button("Update", icon=":material/save:", key="shift_upd", use_container_width=True):
                row["Status"] = new_status
                st.rerun()
            if b2.button("Delete", icon=":material/delete:", key="shift_del", use_container_width=True):
                st.session_state.doctors_schedule = [s for s in sched if s["id"] != row["id"]]
                flash("تم حذف الوردية.")
                st.rerun()
    else:
        st.info("الجدول فاضي.")

elif selected_page == "ambulance":
    section_title("Ambulance Dispatch & Live Tracking")

    with st.form("amb_form"):
        address = st.text_input("عنوان الحالة الطارئة بالتفصيل")
        avail_ambs = [a["id"] for a in st.session_state.ambulances if a["status"] == "Available"]
        chosen_amb = st.selectbox("اختر أقرب سيارة إسعاف متاحة", avail_ambs if avail_ambs else ["لا توجد سيارات متاحة حالياً"])
        if st.form_submit_button("Dispatch Ambulance / إرسال سيارة الإسعاف"):
            if avail_ambs and address.strip():
                for a in st.session_state.ambulances:
                    if a["id"] == chosen_amb:
                        a["status"] = "On Mission"
                        a["destination"] = address.strip()
                flash(f"تم توجيه سيارة الإسعاف {chosen_amb} إلى العنوان المحدد.")
                st.rerun()
            else:
                st.warning("اكتب العنوان وتأكد إن فيه سيارة متاحة.")

    with st.expander("Add New Ambulance / إضافة سيارة إسعاف", icon=":material/add_circle:"):
        with st.form("add_amb_form", clear_on_submit=True):
            a1, a2 = st.columns(2)
            a_driver = a1.text_input("اسم السائق")
            a_loc = a2.text_input("الموقع الحالي", value="المستشفى الرئيسي")
            if st.form_submit_button("Add Ambulance / إضافة", type="primary"):
                if not a_driver.strip():
                    st.warning("اكتب اسم السائق.")
                else:
                    st.session_state.ambulances.append({
                        "id": f"AMB-{nid('AMB')}", "driver": a_driver.strip(), "location": a_loc.strip() or "-",
                        "status": "Available", "destination": "-"})
                    flash("تمت إضافة سيارة الإسعاف.")
                    st.rerun()

    st.subheader("Live Fleet Status")
    if not st.session_state.ambulances:
        st.info("مفيش سيارات إسعاف مسجلة.")
    for amb in list(st.session_state.ambulances):
        color = "#10B981" if amb["status"] == "Available" else "#F59E0B"
        st.markdown(f"""
        <div class="medical-card" style="border-left: 6px solid {color}; margin-bottom:6px;">
            <b>{amb['id']}</b> | السائق: {esc(amb['driver'])} | الحالة: <span style="color:{color}; font-weight:bold;">{amb['status']}</span><br>
            <small>الموقع / الوجهة: {esc(amb['destination'] if amb['status'] == 'On Mission' else amb['location'])}</small>
        </div>
        """, unsafe_allow_html=True)
        b1, b2, _x = st.columns([1.3, 1, 3])
        if amb["status"] == "On Mission":
            if b1.button("Mark Returned", key=f"ret_{amb['id']}", icon=":material/check_circle:", use_container_width=True):
                amb["status"], amb["destination"] = "Available", "-"
                st.rerun()
        if b2.button("Delete", key=f"delamb_{amb['id']}", icon=":material/delete:", use_container_width=True):
            st.session_state.ambulances = [a for a in st.session_state.ambulances if a["id"] != amb["id"]]
            st.rerun()

elif selected_page == "billing":
    section_title("Patient Billing & Cost Calculator")
    patient = pick_patient()
    if patient:
        stay_total = patient["stay_days"] * patient["room_rate"]
        grand_total = patient_total(patient)

        st.markdown(f"""
        <div class="medical-card">
            <h3>Medical Invoice — {esc(patient['name'])} ({patient['id']})</h3>
            <hr>
            <p>تكلفة الإقامة ({patient['stay_days']} أيام × {patient['room_rate']} جنيه): <b>{stay_total} EGP</b></p>
            <p>تكلفة التحاليل والأشعة: <b>{patient['tests_cost']} EGP</b></p>
            <p>تكلفة الأدوية والمستلزمات الطبية: <b>{patient['meds_cost']} EGP</b></p>
            <hr>
            <h3 style="color:#0066CC;">الإجمالي المستحق: {grand_total} EGP</h3>
        </div>
        """, unsafe_allow_html=True)

        with st.expander("Add Charge / إضافة بند للفاتورة", icon=":material/add_circle:"):
            with st.form(f"charge_form_{patient['id']}", clear_on_submit=True):
                kind = st.selectbox("نوع البند", ["أيام إقامة إضافية", "تحاليل وأشعة", "أدوية ومستلزمات"])
                amount = st.number_input("القيمة (عدد الأيام أو المبلغ بالجنيه)", min_value=0, value=0, step=50)
                if st.form_submit_button("Add Charge / إضافة", type="primary"):
                    if amount <= 0:
                        st.warning("اكتب قيمة أكبر من صفر.")
                    else:
                        if kind == "أيام إقامة إضافية":
                            patient["stay_days"] += int(amount)
                        elif kind == "تحاليل وأشعة":
                            patient["tests_cost"] += int(amount)
                        else:
                            patient["meds_cost"] += int(amount)
                        flash("تم تحديث الفاتورة.")
                        st.rerun()

        if st.button("Settle Bill & Discharge Patient / تصفية الحساب وخروج المريض", type="primary", icon=":material/payments:", key=f"settle_{patient['id']}"):
            discharge_patient(patient, settle=True)
            flash(f"تم دفع الفاتورة ({grand_total} EGP) وخروج المريض ومسحه من القائمة.")
            st.rerun()

    st.divider()
    st.subheader("Invoices Register / سجل الفواتير")
    with st.expander("Add New Invoice / إضافة فاتورة جديدة", icon=":material/add_circle:"):
        with st.form("add_invoice_form", clear_on_submit=True):
            i1, i2 = st.columns(2)
            i_pat = i1.text_input("اسم المريض / الجهة")
            i_amount = i2.number_input("المبلغ (EGP)", min_value=0, value=0, step=50)
            i_desc = st.text_input("الوصف (مثال: كشف، أشعة)")
            i_status = st.selectbox("الحالة", ["Unpaid", "Paid"])
            if st.form_submit_button("Add Invoice / حفظ", type="primary"):
                if not i_pat.strip() or i_amount <= 0:
                    st.warning("اكتب الاسم ومبلغ أكبر من صفر.")
                else:
                    st.session_state.invoices.append({
                        "id": f"INV-{nid('INV')}", "patient": i_pat.strip(), "description": i_desc.strip() or "-",
                        "amount": int(i_amount), "status": i_status})
                    flash("تمت إضافة الفاتورة.")
                    st.rerun()

    if not st.session_state.invoices:
        st.info("مفيش فواتير مسجلة.")
    for inv in list(st.session_state.invoices):
        color = "#10B981" if inv["status"] == "Paid" else "#F59E0B"
        with st.container(border=True):
            c1, c2, c3, c4 = st.columns([4, 1.4, 1.3, 1.1])
            c1.markdown(f'**{inv["id"]}** — {esc(inv["patient"])}<br><span class="item-meta">{esc(inv["description"])}</span>', unsafe_allow_html=True)
            c2.markdown(f'**{inv["amount"]} EGP**<br><span style="color:{color};font-weight:700;">{inv["status"]}</span>', unsafe_allow_html=True)
            if inv["status"] == "Unpaid":
                if c3.button("Mark Paid", key=f"pay_{inv['id']}", icon=":material/check_circle:", use_container_width=True):
                    inv["status"] = "Paid"
                    st.rerun()
            if c4.button("Delete", key=f"delinv_{inv['id']}", icon=":material/delete:", use_container_width=True):
                st.session_state.invoices = [x for x in st.session_state.invoices if x["id"] != inv["id"]]
                st.rerun()

elif selected_page == "analytics":
    section_title("Hospital Analytics & Statistics")
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Daily Patient Admissions (Weekly)")
        daily_df = pd.DataFrame({
            "Day": ["Sat", "Sun", "Mon", "Tue", "Wed", "Thu", "Fri"],
            "Patients": [42, 55, 61, 48, 70, 65, 38]
        }).set_index("Day")
        st.bar_chart(daily_df)
    with c2:
        st.subheader("Most Crowded Departments")
        dept_df = pd.DataFrame({
            "Department": list(st.session_state.departments.keys()),
            "Occupied Beds": [d["occupied"] for d in st.session_state.departments.values()]
        }).set_index("Department")
        st.bar_chart(dept_df)

elif selected_page == "or":
    section_title("Operating Rooms (OR) Schedule")

    with st.expander("Add Operating Room / Schedule Surgery", icon=":material/add_circle:"):
        with st.form("add_or_form", clear_on_submit=True):
            o1, o2 = st.columns(2)
            o_room = o1.text_input("اسم الغرفة (مثال: OR-4 (Neuro))")
            o_status = o2.selectbox("الحالة", ["Available", "In Progress", "Cleaning"])
            o3, o4, o5 = st.columns(3)
            o_surg = o3.text_input("العملية", value="لا يوجد")
            o_doc = o4.text_input("الجراح", value="-")
            o_time = o5.text_input("الموعد", value="-")
            if st.form_submit_button("Add Room / إضافة", type="primary"):
                if not o_room.strip():
                    st.warning("اكتب اسم الغرفة.")
                else:
                    st.session_state.operating_rooms.append({
                        "id": nid("OR"), "room": o_room.strip(), "status": o_status,
                        "surgery": o_surg.strip() or "-", "surgeon": o_doc.strip() or "-", "time": o_time.strip() or "-"})
                    flash("تمت إضافة الغرفة.")
                    st.rerun()

    if not st.session_state.operating_rooms:
        st.info("مفيش غرف عمليات.")
    for or_room in list(st.session_state.operating_rooms):
        color = "#EF4444" if or_room["status"] == "In Progress" else ("#10B981" if or_room["status"] == "Available" else "#F59E0B")
        st.markdown(f"""
        <div class="medical-card" style="border-left: 6px solid {color}; margin-bottom:6px;">
            <h4>{esc(or_room['room'])} — <span style="color:{color};">{or_room['status']}</span></h4>
            <p><b>العملية:</b> {esc(or_room['surgery'])} | <b>الجراح:</b> {esc(or_room['surgeon'])} | <b>الموعد:</b> {esc(or_room['time'])}</p>
        </div>
        """, unsafe_allow_html=True)
        s1, s2, _x = st.columns([2, 1, 2])
        statuses = ["Available", "In Progress", "Cleaning"]
        new_status = s1.selectbox("تحديث حالة الغرفة", statuses, index=statuses.index(or_room["status"]), key=f"or_{or_room['id']}")
        if new_status != or_room["status"]:
            or_room["status"] = new_status
            st.rerun()
        s2.write("")
        s2.write("")
        if s2.button("Delete", key=f"delor_{or_room['id']}", icon=":material/delete:", use_container_width=True):
            st.session_state.operating_rooms = [r for r in st.session_state.operating_rooms if r["id"] != or_room["id"]]
            st.rerun()

elif selected_page == "blood":
    section_title("Blood Bank Inventory & Urgent Appeals")

    with st.expander("Add / Use Blood Units / إضافة أو صرف وحدات", icon=":material/add_circle:"):
        with st.form("blood_form", clear_on_submit=True):
            bb1, bb2 = st.columns(2)
            bb_type = bb1.selectbox("فصيلة الدم", list(st.session_state.blood_bank.keys()))
            bb_units = bb2.number_input("عدد الوحدات", min_value=1, max_value=100, value=1)
            f1, f2, _x = st.columns([1, 1, 2])
            do_add = f1.form_submit_button("Add Units", type="primary")
            do_use = f2.form_submit_button("Use Units")
            if do_add:
                st.session_state.blood_bank[bb_type] += int(bb_units)
                flash(f"تمت إضافة {int(bb_units)} وحدة {bb_type}.")
                st.rerun()
            if do_use:
                if st.session_state.blood_bank[bb_type] >= bb_units:
                    st.session_state.blood_bank[bb_type] -= int(bb_units)
                    flash(f"تم صرف {int(bb_units)} وحدة {bb_type}.")
                    st.rerun()
                else:
                    st.warning("الكمية المتاحة أقل من المطلوب.")

    cols = st.columns(4)
    for idx, (b_type, units) in enumerate(st.session_state.blood_bank.items()):
        with cols[idx % 4]:
            is_low = units <= 3
            border = "#DC2626" if is_low else "#0066CC"
            st.markdown(f"""
            <div class="medical-card" style="text-align:center; border-top: 5px solid {border};">
                <h2 style="color:{border};">{b_type}</h2>
                <h3>{units} Units</h3>
                {"<span style='color:#DC2626; font-weight:bold;'>نداء عاجل للتبرع!</span>" if is_low else "<span style='color:#10B981;'>مخزون آمن</span>"}
            </div>
            """, unsafe_allow_html=True)
            if st.button(f"+1 Unit ({b_type})", key=f"bb_{b_type}", use_container_width=True):
                st.session_state.blood_bank[b_type] += 1
                st.rerun()

elif selected_page == "discharge":
    section_title("Patient Discharge & Medical Report Export")

    last = st.session_state.get("last_discharge")
    if last:
        st.success(f"تم خروج المريض {last['name']} وتصفية الحساب ومسحه من القائمة.")
        st.download_button(
            label="Download PDF Report / تحميل التقرير بصيغة PDF",
            data=last["pdf"], file_name=f"Discharge_Report_{last['id']}.pdf", mime="application/pdf",
            icon=":material/download:", key="dl_last")

    patient = pick_patient("Select Patient for Discharge / اختر المريض")
    if patient:
        summary_notes = st.text_area("توصيات الخروج والمتابعة الطبية", value="حالة المريض مستقرة تماماً، ينصح بالراحة التامة والالتزام بمواعيد الأدوية والمتابعة في العيادة الخارجية.", key=f"dnotes_{patient['id']}")
        st.markdown(f'<div class="medical-card">الفاتورة الإجمالية: <b>{patient_total(patient)} EGP</b></div>', unsafe_allow_html=True)

        c1, c2 = st.columns(2)
        with c1:
            if st.button("Generate Discharge Report / تجهيز تقرير الخروج", icon=":material/description:", key=f"gen_{patient['id']}"):
                pdf_bytes = generate_discharge_pdf(patient, summary_notes)
                st.success("تم تجهيز تقرير الخروج الطبي بنجاح!")
                st.download_button(
                    label="Download PDF Report / تحميل التقرير بصيغة PDF",
                    data=pdf_bytes, file_name=f"Discharge_Report_{patient['id']}.pdf", mime="application/pdf",
                    icon=":material/download:", key=f"dl_{patient['id']}")
        with c2:
            if st.button("Settle Bill & Discharge (remove patient) / تصفية الحساب وخروج المريض", type="primary", icon=":material/payments:", key=f"dis_{patient['id']}"):
                pdf_bytes = generate_discharge_pdf(patient, summary_notes)
                st.session_state.last_discharge = {"id": patient["id"], "name": patient["name"], "pdf": pdf_bytes}
                discharge_patient(patient, settle=True)
                st.rerun()
