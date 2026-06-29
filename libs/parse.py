from datetime import timezone

import requests

from libs import postgres_connect, vacancies_analyze_helper


def halfInit():
    personal_data = vacancies_analyze_helper.personal_data_opener()
    headers = {
        "HH-User-Agent": f"AutomateSearchJob/1.0 ({personal_data['email']})",
        "Accept-Language": "ru-RU,ru;q=0.9",
    }
    session = requests.Session()
    session.headers.update(headers)
    return session


def start_and_auth(session):
    personal_data = vacancies_analyze_helper.personal_data_opener()
    r = session.get(
        "https://hh.ru",
        timeout=30,
    )
    print(r.status_code)
    params_auth = {
        "client_id": personal_data["client_id"],
        "client_secret": personal_data["client_secret"],
        "grant_type": "client_credentials",
    }
    r_auth = session.post("https://api.hh.ru/token", json=params_auth)
    print(r_auth.status_code)
    return r_auth.json()


def search(
    search_text: str,
    role: int,
    session,
    reason,
    search_restricted_by_time: bool,
    pages=1,
    per_page=20,
):
    date_from = "1970-01-01T00:00:00+00:00"
    personal_data = vacancies_analyze_helper.personal_data_opener()
    r = []
    for i in personal_data["current_areas"]:
        for j in range(pages):
            if search_restricted_by_time:
                last_scan = postgres_connect.get_last_scan_date_reason_area(reason, i)
                if last_scan:
                    if last_scan["scan_time"].tzinfo is None:
                        last_scan["scan_time"] = last_scan["scan_time"].replace(
                            tzinfo=timezone.utc
                        )
                    formatted = last_scan["scan_time"].isoformat()
                    date_from = formatted
            params = {
                "text": search_text,
                "per_page": per_page,
                "page": j,
                "search_field": "name",
                "order_by": "publication_time",
                "area": i,
                "professional_role": role,
                "date_from": date_from,
            }
            r.append(session.get("https://api.hh.ru/vacancies", params=params).json())
    return r


def get_vacancy(id, session):
    r = session.get(f"https://api.hh.ru/vacancies/{id}")
    print(f"id = {id}")
    print(f"status_code = {r.status_code}")
    vacancie = r.json()
    vacancie = vacancies_analyze_helper.vacansy_description_delete_html(vacancie)
    return vacancie


def get_vacancie_raw(id, session):
    r = session.get(f"https://api.hh.ru/vacancies/{id}")
    print(f"id = {id}")
    print(f"status_code = {r.status_code}")
    return r.content


def get_vacancy_discription(id, session):
    vacancy = get_vacancy(id, session)
    vacancy = vacancies_analyze_helper.vacansy_description_delete_html(vacancy)
    return vacancy["description"]


def get_profile(session):
    r = session.get("https://api.hh.ru/me")
    print(r.status_code)
    print(r.json())
    return r


def get_regions(session):
    r = session.get("https://api.hh.ru/areas")
    print(r.status_code)
    print(r.json())
    return r


def get_professional_roles(session):
    r = session.get("https://api.hh.ru/professional_roles")
    print(r.status_code)
    print(r.json())
    return r


def get_it_roles(session):
    for i in get_professional_roles(session).json()["categories"]:
        if i["id"] == "11":
            for j in i["roles"]:
                print(j["id"])
                print(j["name"])
                print("\n")


def init():
    personal_data = vacancies_analyze_helper.personal_data_opener()
    session = halfInit()
    token = personal_data["hh_app_token"]
    headers = {
        "HH-User-Agent": f"AutomateSearchJob/1.0 ({personal_data['email']})",
        "Accept-Language": "ru-RU,ru;q=0.9",
        "Authorization": f"Bearer {token}",
    }
    session.headers.update(headers)
    return session


if __name__ == "__main__":
    print(start_and_auth(halfInit()))
