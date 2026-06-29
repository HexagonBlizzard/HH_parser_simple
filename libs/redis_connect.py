import json

import redis


def init() -> redis.client.Redis:
    r = redis.Redis(host="localhost", port=6379, decode_responses=True)
    r.set("vacancies_unreaded", 0)
    r.set("vacancies_readed", 0)
    r.set("vacancies_processed", 0)
    return r


def add_vacancy_unreaded(vacancy: dict, r: redis.client.Redis) -> None:
    vacancies_unreaded = r.get("vacancies_unreaded")
    r.set(f"vacancy_unreaded:{vacancies_unreaded}", json.dumps(vacancy))
    r.set("vacancies_unreaded", int(vacancies_unreaded) + 1)


def read_last_vacancy_unreaded(r: redis.client.Redis) -> dict:
    return json.loads(r.get(f"vacancy_unreaded:{r.get('vacancies_readed')}"))


def read_index_vacancy_unreaded(i, r: redis.client.Redis) -> dict:
    return json.loads(r.get(f"vacancy_unreaded:{i}"))


def add_vacancy_readed(vacancy: dict, is_approved: str, r: redis.client.Redis) -> None:
    vacancies_readed = r.get("vacancies_readed")
    r.set(
        f"vacancy_readed:{vacancies_readed}",
        json.dumps({"vacancy": vacancy, "is_approved": is_approved}),
    )
    r.set("vacancies_readed", int(vacancies_readed) + 1)


def process_vacancy(r: redis.client.Redis) -> str | None:
    try:
        vacancies_processed = r.get("vacancies_processed")
        vacancy = r.get(f"vacancy_readed:{vacancies_processed}")
        r.set("vacancies_processed", int(vacancies_processed) + 1)
        if vacancy["is_approved"]:
            return vacancy["vacancy"]
        else:
            return None
    except Exception:
        return None


def get_vacancies_unreaded_counter(r: redis.client.Redis) -> int:
    return int(r.get("vacancies_unreaded"))
