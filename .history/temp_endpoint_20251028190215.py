@app.get("/api/medical-history/user/{username}", response_model=List[MedicalHistoryResponse])
def get_medical_history_by_user(username: str):
    """Get medical history records created by a specific user."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT 
            mh.*,
            s.name as subject_name
        FROM medical_history mh
        LEFT JOIN subjects s ON mh.subject_id = s.id
        WHERE mh.created_by = ?
        ORDER BY mh.created_at DESC
    ''', (username,))
    records = cursor.fetchall()
    conn.close()
    
    return [
        MedicalHistoryResponse(
            id=record["id"],
            subject_id=record["subject_id"],
            subject_name=record["subject_name"] or "Unknown Subject",
            patient_name=record["patient_name"],
            patient_age=record["patient_age"],
            patient_gender=record["patient_gender"],
            condition_description=record["condition_description"],
            diagnosis=record["diagnosis"],
            treatment=record["treatment"],
            notes=record["notes"],
            reminder_date=record["reminder_date"],
            reminder_datetime=record["reminder_datetime"],
            file_path=record["file_path"],
            created_by=record["created_by"],
            created_at=record["created_at"]
        )
        for record in records
    ]