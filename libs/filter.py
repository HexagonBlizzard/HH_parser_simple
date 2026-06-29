def filter(vacancy: dict) -> bool:
    if not vacancy:
        return False
    employer_name = vacancy.get("employer", {}).get("name")
    if employer_name and "Алабуга" in employer_name:
        return False
    return True
