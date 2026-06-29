import datetime

import psycopg


def hh_postgres_insert_jobs_train_fiber(jobs):
    jobs_fibered = []
    for i in jobs:
        jobs_fibered.append(
            (
                i["job_id"],
                i["job_data"],
                i["user_comments"],
                i["user_apply"],
                i["job_specification_id"],
                i["letter"],
                i["letter_type"],
                datetime.datetime.today(),
            )
        )
    insert_jobs_train(jobs_fibered)


def insert_jobs_train(jobs):
    with psycopg.connect("dbname=jobs user=postgres") as conn:
        with conn.cursor() as cur:
            # You can use `cur.executemany()` to perform an operation in batch
            cur.executemany(
                "INSERT INTO jobs_train (job_id, job_data, user_comments, user_apply, job_specification_id, letter, letter_type, datetime) values (%s, %s, %s, %s, %s, %s, %s, %s)",
                jobs,
            )
            # Make the changes to the database persistent
            conn.commit()


def get_jobs_dict():
    with psycopg.connect("dbname=jobs user=postgres") as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    job_id,
                    job_data,
                    user_comments,
                    user_apply,
                    job_specification_id,
                    letter,
                    letter_type,
                    datetime
                FROM jobs_train
                ORDER BY job_id
                """
            )

            rows = cur.fetchall()

            columns = [
                "job_id",
                "job_data",
                "user_comments",
                "user_apply",
                "job_specification_id",
                "letter",
                "letter_type",
                "datetime",
            ]

            return [dict(zip(columns, row)) for row in rows]


def create_unconfirmed_job(
    job_id: int, job_data: str, job_link: str, auto_letter: str | None, apply_link: str
) -> None:
    add_scanned_job(job_id)
    with psycopg.connect("dbname=jobs user=postgres") as conn:
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO unconfirmed_jobs (job_id, job_data, job_link, auto_letter, apply_link)
                   VALUES (%s, %s, %s, %s, %s);""",
                (job_id, job_data, job_link, auto_letter, apply_link),
            )


def get_unconfirmed_job() -> dict | None:
    with psycopg.connect("dbname=jobs user=postgres") as conn:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT id, job_id, job_data, job_link, auto_letter, apply_link
                FROM unconfirmed_jobs
                ORDER BY id ASC
                LIMIT 1;"""
            )
            row = cur.fetchone()
            if row is None:
                return {}
            columns = [desc[0] for desc in cur.description]
            return dict(zip(columns, row))


def get_unconfirmed_jobs_all() -> list[dict] | None:
    with psycopg.connect("dbname=jobs user=postgres") as conn:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT id, job_id, job_data, job_link, auto_letter, apply_link
                   FROM unconfirmed_jobs
                   ORDER BY id ASC;"""
            )
            rows = cur.fetchall()
            if not rows:
                return []
            columns = [desc[0] for desc in cur.description]
            return [dict(zip(columns, row)) for row in rows]


def delete_unconfirmed_job(id: int) -> bool:
    with psycopg.connect("dbname=jobs user=postgres") as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM unconfirmed_jobs WHERE id = %s;", (id,))
            return cur.rowcount > 0


def add_scan_date(reason, area):
    with psycopg.connect("dbname=jobs user=postgres") as conn:
        with conn.cursor() as cur:
            now_time_presice = datetime.datetime.now()
            cur.execute(
                "INSERT INTO scans_dates (scan_time, reason, area) values (%s, %s, %s)",
                (now_time_presice, reason, area),
            )


def create_unprocessed_job(
    job_id: int,
    job_data: str,
    job_link: str,
) -> None:
    with psycopg.connect("dbname=jobs user=postgres") as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO unprocessed_jobs (
                    job_id,
                    job_data,
                    job_link
                )
                VALUES (%s, %s, %s);
                """,
                (job_id, job_data, job_link),
            )


def delete_unprocessed_job(id: int) -> bool:
    with psycopg.connect("dbname=jobs user=postgres") as conn:
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM unprocessed_jobs WHERE id = %s;",
                (id,),
            )
            return cur.rowcount > 0


def get_unprocessed_job() -> dict | None:
    with psycopg.connect("dbname=jobs user=postgres") as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    id,
                    job_id,
                    job_data,
                    job_link
                FROM unprocessed_jobs
                ORDER BY id ASC
                LIMIT 1;
                """
            )

            row = cur.fetchone()

            if row is None:
                return None

            columns = [desc[0] for desc in cur.description]

            return dict(zip(columns, row))


def cleanup_jobs() -> None:
    with psycopg.connect("dbname=jobs user=postgres") as conn:
        with conn.cursor() as cur:
            cur.execute("""
                DELETE FROM unprocessed_jobs
                WHERE id NOT IN (
                    SELECT MIN(id)
                    FROM unprocessed_jobs
                    GROUP BY job_id
                );
            """)

            # Удаляем дубликаты из unconfirmed_jobs
            cur.execute("""
                DELETE FROM unconfirmed_jobs
                WHERE id NOT IN (
                    SELECT MIN(id)
                    FROM unconfirmed_jobs
                    GROUP BY job_id
                );
            """)

            # Удаляем unprocessed_jobs,
            # если такой job_id уже есть в unconfirmed_jobs
            cur.execute("""
                DELETE FROM unprocessed_jobs up
                USING unconfirmed_jobs uc
                WHERE up.job_id = uc.job_id;
            """)

            conn.commit()


def get_last_scan_date() -> datetime.datetime | None:
    with psycopg.connect("dbname=jobs user=postgres") as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT scan_time, area, reason
                FROM scans_dates
                ORDER BY scan_time DESC
                LIMIT 1;
                """
            )

            row = cur.fetchone()

            if row is None:
                return None

            return row[0]


def get_last_scan_date_reason_area(reason, area) -> dict | None:
    with psycopg.connect("dbname=jobs user=postgres") as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT scan_time, area, reason
                FROM scans_dates
                WHERE reason = %s AND area = %s
                ORDER BY scan_time DESC
                LIMIT 1;
                """,
                (reason, area),
            )

            row = cur.fetchone()

            if row is None:
                return None

            columns = [desc[0] for desc in cur.description]

            return dict(zip(columns, row))


def add_scanned_job(job_id: int) -> None:
    with psycopg.connect("dbname=jobs user=postgres") as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO scaned_jobs (job_id)
                VALUES (%s);
                """,
                (job_id,),
            )


def exists_scanned_job(job_id: int) -> bool:
    with psycopg.connect("dbname=jobs user=postgres") as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM scaned_jobs WHERE job_id = %s LIMIT 1;",
                (job_id,),
            )
            return cur.fetchone() is not None


if __name__ == "__main__":
    # Connect to an existing database
    with psycopg.connect("dbname=jobs user=postgres") as conn:
        # Open a cursor to perform database operations
        with conn.cursor() as cur:
            # Execute a command: this creates a new table
            cur.execute("""
                CREATE TABLE jobs_train (
                    id serial PRIMARY KEY,
                    job_id integer,
                    job_data text,
                    user_comments text,
                    user_apply text,
                    job_specification_id integer,
                    letter text,
                    letter_type text,
                    datetime timestamp)
                """)
            cur.execute("""
                CREATE TABLE unconfirmed_jobs (
                    id serial PRIMARY KEY,
                    job_id integer,
                    job_data text,
                    job_link text,
                    auto_letter text,
                    apply_link text)
                """)
            cur.execute("""
                CREATE TABLE unprocessed_jobs (
                    id serial PRIMARY KEY,
                    job_id integer,
                    job_data text,
                    job_link text)
                """)
            cur.execute("""
                CREATE TABLE scans_dates (
                    id serial PRIMARY KEY,
                    scan_time timestamp,
                    area int,
                    reason text)
                """)
            cur.execute("""
                CREATE TABLE scaned_jobs (
                    id serial PRIMARY KEY,
                    job_id integer NOT NULL)
                """)
            # Make the changes to the database persistent
            conn.commit()


# Aliases для обратной совместимости с тестами
hh_postgres_insert_jobs_fiber = hh_postgres_insert_jobs_train_fiber
insert_jobs = insert_jobs_train
get_last_scan_date_reason = get_last_scan_date_reason_area
