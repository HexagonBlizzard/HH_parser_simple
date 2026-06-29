from libs import (
    parse,
    postgres_connect,
    redis_connect,
    vacancies_analyze_helper,
)

personal_data = vacancies_analyze_helper.personal_data_opener()

s = parse.init()
redis_session = redis_connect.init()

vacancies_analyze_helper.parse_vacancies(
    personal_data,
    redis_session,
    s,
    personal_data["vacancy_parse_reasons"][0],
    personal_data["time_restriction"],
    1,
)

applies = ["" for i in range(int(redis_session.get("vacancies_unreaded")) or 0)]
counter = 0
for i in range(int(redis_session.get("vacancies_unreaded")) or 0):
    vacancy = redis_connect.read_index_vacancy_unreaded(i, redis_session)
    print(vacancy["description"])
    print(f"{counter}/{redis_session.get('vacancies_unreaded')}")
    while True:
        print("y/n/?")
        inp = input()
        if inp == "y" or inp == "Y":
            applies[i] = "Yes"
            break
        elif inp == "n" or inp == "N":
            applies[i] = "No"
            break
        elif inp == "?":
            applies[i] = "?"
            break
    counter += 1
vacancies_analyze_helper.save_train_data_postgres(
    None,
    None,
    applies,
    redis_session,
    None,
)
for i in personal_data["current_areas"]:
    postgres_connect.add_scan_date(personal_data["vacancy_parse_reasons"][0], i)
redis_session.close()
