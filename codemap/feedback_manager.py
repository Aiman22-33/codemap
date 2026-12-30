
import uuid

from datetime import datetime, timezone
from contextlib import closing

from .investigation_db import (
    connect_investigations,
    DEFAULT_DB
)


class FeedbackManager:

    def __init__(self, db_path=DEFAULT_DB):

        self.db_path = db_path

        with closing(connect_investigations(db_path)):
            pass

    def add_feedback(
        self,
        investigation_id,
        rating=None,
        helpful=None,
        comments=""
    ):

        if rating is not None:

            if type(rating) is not int or not 1 <= rating <= 5:
                raise ValueError(
                    "Rating must be an integer between 1 and 5."
                )

        if helpful is not None:

            if not isinstance(helpful, bool):
                raise ValueError(
                    "Helpful must be True or False."
                )

        if not isinstance(comments, str):
            raise ValueError("Comments must be text.")

        if (
            rating is None
            and helpful is None
            and not comments.strip()
        ):
            raise ValueError("Feedback cannot be empty.")

        feedback_id = uuid.uuid4().hex

        timestamp = datetime.now(
            timezone.utc
        ).isoformat()

        with closing(
            connect_investigations(self.db_path)
        ) as conn:

            with conn:

                investigation = conn.execute(
                    """
                    SELECT id
                    FROM investigations
                    WHERE id = ?
                    """,
                    (investigation_id,)
                ).fetchone()

                if investigation is None:
                    raise ValueError(
                        "Investigation not found."
                    )

                conn.execute(
                    """
                    INSERT INTO feedback (
                        id,
                        investigation_id,
                        rating,
                        helpful,
                        comments,
                        created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        feedback_id,
                        investigation_id,
                        rating,
                        int(helpful)
                        if helpful is not None
                        else None,
                        comments.strip(),
                        timestamp
                    )
                )

        return feedback_id

    def list_feedback(self, investigation_id=None):

        with closing(
            connect_investigations(self.db_path)
        ) as conn:

            if investigation_id is None:

                rows = conn.execute(
                    """
                    SELECT *
                    FROM feedback
                    ORDER BY created_at DESC, id
                    """
                ).fetchall()

            else:

                rows = conn.execute(
                    """
                    SELECT *
                    FROM feedback
                    WHERE investigation_id = ?
                    ORDER BY created_at DESC, id
                    """,
                    (investigation_id,)
                ).fetchall()

        results = []

        for row in rows:

            item = dict(row)

            if item["helpful"] is not None:
                item["helpful"] = bool(item["helpful"])

            results.append(item)

        return results

    def delete_feedback(self, feedback_id):

        with closing(
            connect_investigations(self.db_path)
        ) as conn:

            with conn:

                cursor = conn.execute(
                    """
                    DELETE FROM feedback
                    WHERE id = ?
                    """,
                    (feedback_id,)
                )

                deleted = cursor.rowcount > 0

        return deleted

    def get_feedback_summary(self, investigation_id=None):

        records = self.list_feedback(investigation_id)

        ratings = [
            item["rating"]
            for item in records
            if item["rating"] is not None
        ]

        helpful_count = sum(
            item["helpful"] is True
            for item in records
        )

        not_helpful_count = sum(
            item["helpful"] is False
            for item in records
        )

        total_votes = helpful_count + not_helpful_count

        return {
            "total_feedback": len(records),

            "average_rating": round(
                sum(ratings) / len(ratings), 2
            ) if ratings else None,

            "rating_count": len(ratings),

            "helpful_count": helpful_count,

            "not_helpful_count": not_helpful_count,

            "helpfulness_rate": round(
                helpful_count / total_votes * 100, 2
            ) if total_votes else None
        }
