import os
import io
import pandas as pd
from datetime import datetime
import gspread
from google.oauth2.service_account import Credentials

LOGS_DIR = os.path.join("data", "logs_simulaciones")
MASTER_EXCEL_PATH = os.path.join(LOGS_DIR, "Icesi_Writing_Lab_Master_Logs.xlsx")
SPREADSHEET_URL = "https://docs.google.com/spreadsheets/d/1mPXNQo80Zi2LDttUc74lMKhkigDsf7wITS95RqIqUOw/edit?gid=0#gid=0"

def ensure_logs_directory():
    if not os.path.exists(LOGS_DIR):
        os.makedirs(LOGS_DIR)

def get_gspread_client():
    """Obtiene el cliente autenticado de gspread desde el JSON de Service Account."""
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]
    
    # 1. Prioridad: Archivo JSON directo en .streamlit/
    json_path = os.path.join(".streamlit", "google_keys.json")
    if os.path.exists(json_path):
        try:
            creds = Credentials.from_service_account_file(json_path, scopes=scopes)
            return gspread.authorize(creds)
        except Exception as e:
            print(f"    ⚠️ Error cargando .streamlit/google_keys.json: {e}")

    # 2. Respaldo: .streamlit/secrets.toml
    secrets_path = os.path.join(".streamlit", "secrets.toml")
    if os.path.exists(secrets_path):
        try:
            import tomllib
            with open(secrets_path, "rb") as f:
                secrets = tomllib.load(f)
            
            sa_info = None
            if "connections" in secrets and "gsheets" in secrets["connections"]:
                sa_info = dict(secrets["connections"]["gsheets"])
            elif "gcp_service_account" in secrets:
                sa_info = dict(secrets["gcp_service_account"])
                
            if sa_info:
                if "private_key" in sa_info:
                    sa_info["private_key"] = sa_info["private_key"].replace("\\n", "\n")
                creds = Credentials.from_service_account_info(sa_info, scopes=scopes)
                return gspread.authorize(creds)
        except Exception as e:
            print(f"    ⚠️ Error cargando secrets.toml: {e}")

    return None

def save_interaction_gsheet(session_id, student_name, student_code, student_profile, turn, user_message, ai_response):
    """Guarda la interacción localmente en Excel y sincroniza directamente con Google Sheets."""
    ensure_logs_directory()
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    new_record = {
        "Timestamp": timestamp,
        "Session ID": session_id,
        "Student Name": student_name,
        "Student Code": student_code,
        "Student Profile": student_profile,
        "Interaction Turn": turn,
        "Student Message (Simulated)": user_message,
        "AI Tutor Response": ai_response
    }
    
    df_new = pd.DataFrame([new_record])
    
    # Persistencia local en Excel
    if not os.path.exists(MASTER_EXCEL_PATH):
        df_new.to_excel(MASTER_EXCEL_PATH, index=False, engine="openpyxl")
    else:
        try:
            df_existing = pd.read_excel(MASTER_EXCEL_PATH, engine="openpyxl")
            df_combined = pd.concat([df_existing, df_new], ignore_index=True)
            df_combined.to_excel(MASTER_EXCEL_PATH, index=False, engine="openpyxl")
        except Exception:
            df_new.to_excel(MASTER_EXCEL_PATH, index=False, engine="openpyxl")

    # Persistencia en Google Sheets
    try:
        gc = get_gspread_client()
        if gc:
            sh = gc.open_by_url(SPREADSHEET_URL)
            worksheet = sh.sheet1
            
            if len(worksheet.get_all_values()) == 0:
                worksheet.append_row(list(new_record.keys()))
                
            worksheet.append_row(list(new_record.values()))
    except Exception as e:
        print(f"    ⚠️ Error en la sincronización con Google Sheets: {e}")

def generate_excel_bytes(dataframe):
    """Genera el archivo de Excel descargable en memoria con dos pestañas para el perfil de Teacher."""
    output = io.BytesIO()
    
    summary_df = dataframe.groupby("Session ID").agg(
        Student_Name=("Student Name", "first"),
        Student_Code=("Student Code", "first"),
        Student_Profile=("Student Profile", "first"),
        Total_Turns=("Interaction Turn", "max"),
        Start_Time=("Timestamp", "min"),
        End_Time=("Timestamp", "max")
    ).reset_index()
    
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        summary_df.to_excel(writer, sheet_name="Sessions Summary", index=False)
        dataframe.to_excel(writer, sheet_name="Detailed Turn Logs", index=False)
        
    return output.getvalue()