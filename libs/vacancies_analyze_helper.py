import json
import math
import re
import threading
from operator import xor
from time import sleep

import redis

from libs import llm_queries, parse, postgres_connect, redis_connect
from libs.filter import filter


def letter_type_check(letter_type: str) -> None:
    personal_data = personal_data_opener()
    if letter_type not in personal_data["letter_types"]:
        raise ValueError(
            f'Не существует letter_type "{letter_type}" в personal_data.json["letter_types"]'
        )


def save_train_data_postgres(
    letters: list[str] | None,
    my_comments: list[str] | None,
    applies,
    redis_session: redis.client.Redis,
    letter_type: str | None,
) -> None:
    arr = []
    count = redis_connect.get_vacancies_unreaded_counter(redis_session) or 0
    if not letters and not my_comments:
        for i in range(count):
            v = redis_connect.read_index_vacancy_unreaded(i, redis_session)
            if v is not None and v.get("id") is not None:
                arr.append(
                    {
                        "job_id": v["id"],
                        "job_data": v["description"],
                        "user_comments": None,
                        "user_apply": applies[i],
                        "job_specification_id": v["professional_roles"][0]["id"],
                        "letter": None,
                        "letter_type": letter_type,
                    }
                )
        postgres_connect.hh_postgres_insert_jobs_train_fiber(arr)
        return
    if not my_comments:
        my_comments = ["" for x in range(len(letters))]
    if not letters:
        letters = ["" for x in range(len(my_comments))]
    if len(my_comments) != len(letters):
        raise ValueError(
            "Длина my_comments и letters не совпадает в функции vacancies_analyze_helper.save_train_data_postgres"
        )
    for i in range(count):
        v = redis_connect.read_index_vacancy_unreaded(i, redis_session)
        if v is not None and v.get("id") is not None:
            arr.append(
                {
                    "job_id": v["id"],
                    "job_data": v["description"],
                    "user_comments": my_comments[i],
                    "user_apply": applies[i],
                    "job_specification_id": v["professional_roles"][0]["id"],
                    "letter": letters[i],
                    "letter_type": letter_type,
                }
            )
    postgres_connect.hh_postgres_insert_jobs_train_fiber(arr)


def review_changes(
    my_comments: list[str],
    responses: list[str],
    agent,
    redis_session: redis.client.Redis,
) -> None:
    changes = []
    for i in range(int(redis_session.get("vacancies_unreaded")) or 0):
        vacancy = redis_connect.read_index_vacancy_unreaded(i, redis_session)
        changes.append(
            llm_queries.change_review(
                vacancy["description"], my_comments[i], responses[i], agent
            )
        )
    print(llm_queries.changes_review_verdict(changes, agent))


def analyze_vacancy(description: str, agent) -> str:
    return llm_queries.analyze_vacancy(description, agent)


def agent_verdict(
    response: str,
) -> str:  # В той либе которую я использую нету mcp, если в вашей есть можете там переопределить эту функцию
    if "Да, она подходит" in response:
        return "Yes"
    elif "Нет, не подходит" in response:
        return "No"
    else:
        return "?"


def re_delete_html_tags(html_string: str) -> str:
    return re.sub(r"<.*?>", " ", html_string)


def vacansy_description_delete_html(vacancy: dict) -> dict:
    vacancy["description"] = re_delete_html_tags(vacancy["description"])
    return vacancy


def write_letter(description: str, agent) -> str:
    return llm_queries.write_letter(description, agent)


def parse_vacancies(
    personal_data, redis_session, s, reason, time_restriction, vacancies_count
):
    pages = 1
    vacancies_per_page = 0
    if vacancies_count > 100:
        pages = math.ceil(vacancies_count / 100)
        vacancies_per_page = 100
    else:
        vacancies_per_page = vacancies_count
    for i in personal_data["current_search_roles"]:
        vacancies_current_role = parse.search(
            "", i, s, reason, True, pages, vacancies_per_page
        )
        for j in vacancies_current_role:
            for k in j["items"]:
                sleep(0.4)
                id = k["id"]
                if not postgres_connect.exists_scanned_job(k["id"]) or time_restriction:
                    if filter(k):
                        redis_connect.add_vacancy_unreaded(
                            parse.get_vacancy(id, s), redis_session
                        )


def personal_data_opener():
    with open("personal_data.json", "r") as file:
        personal_data = json.load(file)
        return personal_data
