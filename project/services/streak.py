from datetime import date, datetime, timedelta

from project.services.db import query


def _to_date(value):
    if isinstance(value, date):
        return value
    return datetime.strptime(str(value), "%Y-%m-%d").date()


def calculate_streak_from_dates(values, today=None):
    today = today or date.today()
    completed_dates = {_to_date(value) for value in values if value}

    if not completed_dates:
        return {"current_streak": 0, "best_streak": 0}

    anchor = today if today in completed_dates else today - timedelta(days=1)
    current = 0

    while anchor in completed_dates:
        current += 1
        anchor -= timedelta(days=1)

    best = 0
    run = 0
    previous = None

    for completed in sorted(completed_dates):
        if previous and (completed - previous).days == 1:
            run += 1
        else:
            run = 1
        best = max(best, run)
        previous = completed

    return {"current_streak": current, "best_streak": best}


def calculate_user_streak(user_id):
    rows = query(
        """
        SELECT DISTINCT date
        FROM habit_logs
        WHERE user_id = ?
        ORDER BY date
        """,
        (user_id,),
    )
    return calculate_streak_from_dates([row["date"] for row in rows])


def update_streak(user_id):
    streak = calculate_user_streak(user_id)

    query(
        """
        INSERT INTO streaks (user_id, current_streak, best_streak, last_date, updated_at)
        VALUES (?, ?, ?, DATE('now'), CURRENT_TIMESTAMP)
        ON CONFLICT(user_id) DO UPDATE SET
            current_streak = excluded.current_streak,
            best_streak = MAX(streaks.best_streak, excluded.best_streak),
            last_date = excluded.last_date,
            updated_at = CURRENT_TIMESTAMP
        """,
        (user_id, streak["current_streak"], streak["best_streak"]),
    )

    saved = query(
        "SELECT current_streak, best_streak FROM streaks WHERE user_id = ?",
        (user_id,),
        one=True,
    )

    return dict(saved) if saved else streak
