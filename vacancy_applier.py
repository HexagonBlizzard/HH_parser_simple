from time import sleep

from libs import postgres_connect

while True:
    job_dict = postgres_connect.get_unconfirmed_job()
    if not job_dict:
        print("Вакансий больше не найдено, программа завершается.")
        break
    print(job_dict["job_link"])
    if job_dict["auto_letter"]:
        print("Автописьмо:")
        print(job_dict["auto_letter"])
    print("Удалять из дб эту вакансию")
    inp = input().lower()
    if inp == "y" or inp == "д" or inp == "yes" or inp == "да":
        postgres_connect.delete_unconfirmed_job(job_dict["id"])
        sleep(0.5)
