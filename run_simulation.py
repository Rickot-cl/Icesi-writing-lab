import json
import time
import os
from google import genai
from google.genai import types

from src.prompt_builder import build_system_prompt
from src.logger import save_interaction_gsheet

# Obtener la API key de Gemini
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    secrets_path = ".streamlit/secrets.toml"
    if os.path.exists(secrets_path):
        with open(secrets_path, "r", encoding="utf-8") as f:
            for line in f:
                if "GEMINI_API_KEY" in line:
                    api_key = line.split("=")[1].strip().strip('"').strip("'")
                    break

# Cliente con Timeout explícito de 30s para evitar cuelgues indefinidos de socket
client = genai.Client(
    api_key=api_key,
    http_options=types.HttpOptions(timeout=30000)
)

# Modelo activo y confirmado
MODEL_NAME = "gemini-3.5-flash-lite"

PROFILE_MAP = {
    "Bloque 1": "Profile A: Basic / Subject-Verb Agreement Errors",
    "Bloque 2": "Profile B: Intermediate / Verb Tense Errors",
    "Bloque 3": "Profile C: Persistent / Repeated Errors"
}

SYSTEM_PROMPT_STUDENT = """
You are a simulated L2 English A2 student at Universidad Icesi.
Your TASK:
1. Read the tutor's feedback carefully.
2. Rewrite your previous text, attempting to fix ONLY the specific verb errors or sentences the tutor pointed out.
3. Keep the rest of your text unchanged.
4. Output ONLY the rewritten paragraph without any intro, quotes, meta-comments, or rules.
"""

def get_tutor_response(history_messages):
    system_prompt = build_system_prompt()
    
    config = types.GenerateContentConfig(
        system_instruction=system_prompt,
        temperature=0.3,
        max_output_tokens=500
    )
    
    contents = []
    for msg in history_messages:
        role_label = "Student" if msg["role"] == "user" else "Tutor"
        contents.append(f"{role_label}: {msg['content']}")
    
    full_prompt = "Conversation History:\n" + "\n".join(contents) + "\n\nProvide Feedback as Tutor:"
    
    attempt = 1
    while True:
        try:
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=full_prompt,
                config=config
            )
            if response.text and response.text.strip():
                text = response.text.strip()
                lines = [l for l in text.splitlines() if not l.strip().startswith("Length:") and not l.strip().startswith("**Constraints")]
                cleaned = "\n".join(lines).strip()
                if cleaned:
                    return cleaned
        except Exception as e:
            err_msg = str(e).lower()
            print(f"\n    ⚠️ Excepción o tiempo de espera agotado (Tutor - Intento {attempt}): {e}")
            if "429" in err_msg or "resource_exhausted" in err_msg or "503" in err_msg or "timeout" in err_msg:
                print("    ⏳ Pausando 15s antes de reintentar...")
                time.sleep(15)
            else:
                time.sleep(5)
            attempt += 1

def get_simulated_student_response(original_text, tutor_feedback):
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT_STUDENT,
        temperature=0.2,
        max_output_tokens=300
    )
    
    prompt = f"Original Text: \"{original_text}\"\nTutor Feedback: \"{tutor_feedback}\"\nProvide the updated rewritten paragraph:"
    
    attempt = 1
    while True:
        try:
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt,
                config=config
            )
            if response.text and response.text.strip():
                cleaned = response.text.strip().replace('"', '')
                if "user prompt" in cleaned.lower() or cleaned.startswith("-"):
                    continue
                return cleaned
        except Exception as e:
            err_msg = str(e).lower()
            print(f"\n    ⚠️ Excepción o tiempo de espera agotado (Estudiante - Intento {attempt}): {e}")
            if "429" in err_msg or "resource_exhausted" in err_msg or "503" in err_msg or "timeout" in err_msg:
                print("    ⏳ Pausando 15s antes de reintentar...")
                time.sleep(15)
            else:
                time.sleep(5)
            attempt += 1

def run_simulation(limit_students=None, start_from=1):
    if not os.path.exists("data/matriz_estudiantes_iniciales.json"):
        print("❌ Error: No se encontró data/matriz_estudiantes_iniciales.json.")
        return

    with open("data/matriz_estudiantes_iniciales.json", "r", encoding="utf-8") as f:
        students_data = json.load(f)

    # Convertir start_from (base 1) a índice base 0
    start_idx = max(0, start_from - 1)

    if limit_students:
        students_data = students_data[start_idx : start_idx + limit_students]
        print(f"🚀 Procesando {len(students_data)} estudiante(s) desde el Estudiante_{start_from:02d}...")
    else:
        students_data = students_data[start_idx:]
        print(f"🚀 Iniciando simulación desde el Estudiante_{start_from:02d} hasta el final ({len(students_data)} estudiantes en total)...")

    for student in students_data:
        s_name = student["student_name"]
        s_code = student["student_code"]
        print(f"\n==========================================")
        print(f"🎬 Iniciando Simulación para {s_name} ({s_code})")
        print(f"==========================================")

        for ing in student["ingresos"]:
            ing_id = ing["ingreso_id"]
            session_id = f"SESS_{s_code}_{ing_id}"
            history_tutor = []
            current_text = ing["initial_text"]

            raw_bloque = ing.get("bloque", "Bloque 1")
            detailed_profile = PROFILE_MAP.get(raw_bloque, raw_bloque)

            print(f"\n📌 {ing_id} ({detailed_profile}):")

            for turn in range(1, 4):
                print(f"  ➜ Turno {turn}/3 enviando...")
                
                history_tutor.append({"role": "user", "content": current_text})
                
                tutor_reply = get_tutor_response(history_tutor)
                
                history_tutor.append({"role": "assistant", "content": tutor_reply})
                print(f"    🤖 Tutor: {tutor_reply[:80]}...")

                try:
                    save_interaction_gsheet(
                        session_id=session_id,
                        student_name=s_name,
                        student_code=s_code,
                        student_profile=detailed_profile,
                        turn=f"{ing_id}_Turn_{turn}",
                        user_message=current_text,
                        ai_response=tutor_reply
                    )
                except Exception as e:
                    print(f"    ⚠️ Error al guardar interacción: {e}")

                time.sleep(2.0) # Pausa estratégica para no saturar la cuota RPM

                if turn < 3:
                    simulated_text = get_simulated_student_response(current_text, tutor_reply)
                    if simulated_text and isinstance(simulated_text, str):
                        current_text = simulated_text
                    time.sleep(2.0) # Pausa estratégica

    print("\n🎉 ¡Simulación finalizada con éxito!")

if __name__ == "__main__":
    run_simulation(limit_students=None, start_from=11)