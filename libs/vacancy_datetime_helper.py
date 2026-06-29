import datetime
import json

from libs import postgres_connect


def reason_check(reason: str) -> None:
    with open("../personal_data.json", "r") as file:
        personal_data = json.load(file)
    if reason not in personal_data["vacancy_parse_reasons"]:
        raise ValueError(
            f'There is no that reason "{reason}" in personal_data.json["vacancy_parse_reasons"]'
        )


def get_time_by_reason(reason: str) -> datetime.datetime | None:
    reason_check(reason)
    last_scan_date_dict = postgres_connect.get_last_scan_date_reason(reason)
    if last_scan_date_dict:
        return last_scan_date_dict["datetime"]


def set_time_by_reason_and_area(reason: str, area: int) -> None:
    reason_check(reason)
    postgres_connect.add_scan_date(reason, area)
