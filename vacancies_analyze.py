import sys

from libs import (
    parse,
    postgres_connect,
    redis_connect,
    vacancies_analyze_helper,
)

try:
    from libs import llm_queries
except ImportError:
    sys.exit(
        "Не найден 'llm_queries'. Вероятно, вы его не создали. Прочитайте readme.md для более подробной информации."
    )

s = parse.init()
redis_session = redis_connect.init()

agent_approver = llm_queries.agent_approver_init()
agent_letter_writer = llm_queries.agent_letter_writer_init()

personal_data = vacancies_analyze_helper.personal_data_opener()

vacancies_to_parse = 100

if not personal_data["time_restriction"]:
    print(
        "Введите количество вакансий каждой роли, которые хотите спарсить (числа больше 100 будут округляться до ближайшего числа выше или равного данному числу и кратному 100)"
    )
    while True:
        try:
            vacancies_to_parse = int(input())
            if vacancies_to_parse == 0:
                sys.exit()
            elif vacancies_to_parse < 0:
                print("Введите пожалуйста положительное число")
                continue
            else:
                break
        except Exception:
            print("Введите пожалуйста целое число")

vacancies_analyze_helper.parse_vacancies(
    personal_data,
    redis_session,
    s,
    personal_data["vacancy_parse_reasons"][1],
    personal_data["time_restriction"],
    vacancies_to_parse,
)

counter = 0
for i in range(int(redis_session.get("vacancies_unreaded")) or 0):
    vacancy = redis_connect.read_index_vacancy_unreaded(i, redis_session)
    verdict_lower = vacancies_analyze_helper.agent_verdict(
        vacancies_analyze_helper.analyze_vacancy(vacancy["description"], agent_approver)
    ).lower()
    if verdict_lower == "yes":
        letter = None
        if personal_data["auto_letter"]:
            vacancies_analyze_helper.write_letter(
                vacancy["description"], agent_letter_writer
            )
        postgres_connect.create_unconfirmed_job(
            vacancy["id"],
            vacancy["description"],
            vacancy["alternate_url"],
            letter,
            vacancy["apply_alternate_url"],
        )
        counter += 1
    print(
        f"{counter}/{int(redis_session.get('vacancies_unreaded'))} вакансий, положительно - {counter}"
    )

if personal_data["time_restriction"]:
    for i in personal_data["current_areas"]:
        postgres_connect.add_scan_date(personal_data["vacancy_parse_reasons"][1], i)
