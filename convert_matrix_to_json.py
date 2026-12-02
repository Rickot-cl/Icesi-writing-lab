import docx
import json
import re
import os

DOCX_PATH = "Icesi_Writing_Lab_Matriz_20_Estudiantes.docx"
OUTPUT_JSON = "data/matriz_estudiantes_iniciales.json"

def parse_docx_matrix(docx_path):
    doc = docx.Document(docx_path)
    students_data = []
    current_student = None

    # Recorrer todos los párrafos y tablas del documento secuencialmente
    all_text_element_lines = []

    # Extraer texto de párrafos
    for p in doc.paragraphs:
        txt = p.text.strip()
        if txt:
            all_text_element_lines.append(txt)

    # Extraer texto de celdas de tablas
    for table in doc.tables:
        for row in table.rows:
            row_cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if row_cells:
                # Unir el contenido de la fila
                all_text_element_lines.append(" | ".join(row_cells))

    # Procesar la lista de líneas obtenidas
    for line in all_text_element_lines:
        # Detectar estudiante (ej: ESTUDIANTE 01 (SIM-001) o ESTUDIANTE 1)
        student_match = re.search(r"ESTUDIANTE\s*(\d+)\s*(?:\((SIM-\d+)\))?", line, re.IGNORECASE)
        if student_match:
            student_num = student_match.group(1).zfill(2)
            student_code = student_match.group(2) if student_match.group(2) else f"SIM-{student_num}"
            
            current_student = {
                "student_name": f"Estudiante_{student_num}",
                "student_code": student_code,
                "ingresos": []
            }
            students_data.append(current_student)
            continue

        # Si tenemos un estudiante activo y la línea contiene un texto de ingreso (párrafo en inglés)
        if current_student:
            # Filtramos comillas y espacios
            clean_line = line.strip('"').strip()
            
            # Un texto de estudiante típico tiene más de 40 caracteres y contiene palabras en inglés
            if len(clean_line) > 35 and not clean_line.startswith("Bloque") and not clean_line.startswith("ID Ingreso") and not "Matriz de Insumos" in clean_line:
                ingreso_num = len(current_student["ingresos"]) + 1
                
                # Evitar duplicados consecutivos si la tabla repite la celda
                if not current_student["ingresos"] or current_student["ingresos"][-1]["initial_text"] != clean_line:
                    current_student["ingresos"].append({
                        "ingreso_id": f"Ingreso_{ingreso_num}",
                        "bloque": f"Bloque {(ingreso_num - 1) // 3 + 1}",
                        "ingreso_label": f"Ingreso {ingreso_num}",
                        "initial_text": clean_line
                    })

    return students_data

def main():
    if not os.path.exists(DOCX_PATH):
        print(f"❌ Error: No se encontró el archivo '{DOCX_PATH}' en la raíz del proyecto.")
        return

    os.makedirs("data", exist_ok=True)
    
    print(f"📖 Leyendo la matriz desde {DOCX_PATH}...")
    data = parse_docx_matrix(DOCX_PATH)
    
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    total_ingresos = sum(len(s["ingresos"]) for s in data)
    print(f"✅ ¡Proceso completado con éxito!")
    print(f"📊 Estudiantes procesados: {len(data)}")
    print(f"📝 Total de ingresos extraídos: {total_ingresos}")
    print(f"📁 Archivo guardado en: {OUTPUT_JSON}")

if __name__ == "__main__":
    main()
