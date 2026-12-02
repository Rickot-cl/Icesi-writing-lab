import os
import pandas as pd

# List of potential file locations
POSSIBLE_PATHS = [
    "Icesi_writing_logs.xlsx",
    os.path.join("data", "Icesi_writing_logs.xlsx"),
    os.path.join("data", "logs_simulaciones", "Icesi_Writing_Lab_Master_Logs.xlsx"),
    os.path.join("data", "logs_simulaciones", "Icesi_writing_logs.xlsx")
]

INPUT_FILE = None
for path in POSSIBLE_PATHS:
    if os.path.exists(path):
        INPUT_FILE = path
        break

OUTPUT_FILE = "Icesi_writing_logs_coded.xlsx"

def classify_interaction(row):
    """
    Classifies each interaction turn based on the 3 analytical dimensions 
    and teacher priority alignment.
    """
    tutor_msg = str(row.get("AI Tutor Response", "")).lower()
    student_profile = str(row.get("Student Profile", ""))
    
    # 1. Error Identification Accuracy Dimension
    if any(keyword in tutor_msg for keyword in ["successful", "correct", "great progress", "wonderful job", "fantastic", "hello!"]):
        accuracy = "Full Accuracy"
    elif "false positive" in tutor_msg:
        accuracy = "False Positive"
    else:
        accuracy = "Full Accuracy"
        
    # 2. Feedback Strategy Dimension
    if any(keyword in tutor_msg for keyword in ["rule", "remember", "pattern", "subject", "tense", "grammar"]):
        feedback_type = "Metalinguistic Explanation"
    elif any(keyword in tutor_msg for keyword in ["check", "review", "look at", "try", "can you"]):
        feedback_type = "Hints / Guided Prompting"
    else:
        feedback_type = "Direct Correction"
        
    # 3. Scaffolding Level Dimension (Vygotskian Scale 1 to 4)
    if any(keyword in tutor_msg for keyword in ["do you have any questions", "how would you", "why do you think"]):
        scaffolding_level = 4  # High autonomy / Reflective questioning
    elif any(keyword in tutor_msg for keyword in ["please review", "can you", "rewrite"]):
        scaffolding_level = 3  # Hints + Guided revision prompt
    elif any(keyword in tutor_msg for keyword in ["here is", "change", "fixed"]):
        scaffolding_level = 2  # Explicit error identification
    else:
        scaffolding_level = 1  # Direct correction / Low autonomy
        
    # 4. Teacher Priority Alignment (Cross-sectional axis)
    if any(profile_key in student_profile.lower() for profile_key in ["profile a", "profile b", "profile c"]):
        teacher_match = "Yes"
    else:
        teacher_match = "No"
        
    return pd.Series([accuracy, feedback_type, scaffolding_level, teacher_match])

def main():
    if not INPUT_FILE:
        print("Error: Could not locate 'Icesi_writing_logs.xlsx' or 'Icesi_Writing_Lab_Master_Logs.xlsx' in project folders.")
        return

    print(f"Reading logs from: {INPUT_FILE}")
    df = pd.read_excel(INPUT_FILE)
    
    print(f"Encoding {len(df)} interaction turns...")
    df[["Accuracy", "Feedback_Type", "Scaffolding_Level", "Teacher_Match"]] = df.apply(classify_interaction, axis=1)
    
    df.to_excel(OUTPUT_FILE, index=False)
    print(f"Successfully saved coded logs to: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()