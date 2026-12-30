
import json
import uuid

from datetime import datetime, timezone
from contextlib import closing

from .investigation_db import (
    connect_investigations,
    DEFAULT_DB
)


def utc_now():
    return datetime.now(timezone.utc).isoformat()


class InvestigationManager:

    def __init__(self, db_path=DEFAULT_DB):

        self.db_path = db_path

        with closing(connect_investigations(db_path)):
            pass

    @staticmethod
    def _to_dict(row):

        if row is None:
            return None

        result = dict(row)

        result["source_references"] = json.loads(
            result["source_references"]
        )

        return result

    def save_investigation(
        self,
        repository_id,
        repository_name,
        title,
        query="",
        search_mode="hybrid",
        symbol="",
        notes="",
        source_references=None, snapshot_hash=None
    ):

        if not title.strip():
            raise ValueError("Title is required.")

        if not repository_id.strip():
            raise ValueError("Repository ID is required.")

        if search_mode not in (
            "lexical", "semantic", "hybrid"
        ):
            raise ValueError("Invalid search mode.")

        if source_references is None:
            source_references = []

        if not isinstance(source_references, list):
            raise ValueError(
                "Source references must be a list."
            )

        investigation_id = uuid.uuid4().hex

        timestamp = utc_now()

        with closing(
            connect_investigations(self.db_path)
        ) as conn:

            with conn:

                conn.execute(
                    """
                    INSERT INTO investigations (
                        id,
                        repository_id,
                        repository_name,
                        title,
                        query,
                        search_mode,
                        symbol,
                        notes,
                        source_references, snapshot_hash,
                        created_at,
                        updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        investigation_id,
                        repository_id,
                        repository_name,
                        title.strip(),
                        query,
                        search_mode,
                        symbol,
                        notes,
                        json.dumps(
                            source_references,
                            ensure_ascii=False
                        ),
                        snapshot_hash, timestamp,
                        timestamp
                    )
                )

        return investigation_id

    def get_investigation(self, investigation_id):

        with closing(
            connect_investigations(self.db_path)
        ) as conn:

            row = conn.execute(
                """
                SELECT *
                FROM investigations
                WHERE id = ?
                """,
                (investigation_id,)
            ).fetchone()

        return self._to_dict(row)

    def list_investigations(self, repository_id=None):

        with closing(
            connect_investigations(self.db_path)
        ) as conn:

            if repository_id is None:

                rows = conn.execute(
                    """
                    SELECT *
                    FROM investigations
                    ORDER BY updated_at DESC, id
                    """
                ).fetchall()

            else:

                rows = conn.execute(
                    """
                    SELECT *
                    FROM investigations
                    WHERE repository_id = ?
                    ORDER BY updated_at DESC, id
                    """,
                    (repository_id,)
                ).fetchall()

        return [
            self._to_dict(row)
            for row in rows
        ]

    def update_investigation(
        self,
        investigation_id,
        title=None,
        notes=None
    ):

        if title is None and notes is None:
            raise ValueError("No changes provided.")

        fields = []
        values = []

        if title is not None:

            if not title.strip():
                raise ValueError("Title cannot be empty.")

            fields.append("title = ?")
            values.append(title.strip())

        if notes is not None:

            fields.append("notes = ?")
            values.append(notes)

        fields.append("updated_at = ?")
        values.append(utc_now())

        values.append(investigation_id)

        with closing(
            connect_investigations(self.db_path)
        ) as conn:

            with conn:

                cursor = conn.execute(
                    f"""
                    UPDATE investigations
                    SET {", ".join(fields)}
                    WHERE id = ?
                    """,
                    values
                )

                updated = cursor.rowcount > 0

        return updated

    def delete_investigation(self, investigation_id):

        with closing(
            connect_investigations(self.db_path)
        ) as conn:

            with conn:

                cursor = conn.execute(
                    """
                    DELETE FROM investigations
                    WHERE id = ?
                    """,
                    (investigation_id,)
                )

                deleted = cursor.rowcount > 0

        return deleted
