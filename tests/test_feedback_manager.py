
import pytest

from codemap.investigation_manager import InvestigationManager
from codemap.feedback_manager import FeedbackManager


@pytest.fixture
def managers(tmp_path):

    db_path = tmp_path / "feedback.db"

    return (
        InvestigationManager(db_path),
        FeedbackManager(db_path)
    )


@pytest.fixture
def investigation_id(managers):

    investigations, feedback = managers

    return investigations.save_investigation(
        repository_id="repo_001",
        repository_name="Requests",
        title="HTTP Request Investigation",
        symbol="Session.request"
    )


def test_add_feedback(managers, investigation_id):

    _, feedback = managers

    feedback_id = feedback.add_feedback(
        investigation_id,
        rating=5,
        helpful=True,
        comments="Useful explanation."
    )

    assert feedback_id
    assert len(feedback.list_feedback(investigation_id)) == 1


def test_retrieve_feedback(managers, investigation_id):

    _, feedback = managers

    feedback.add_feedback(
        investigation_id,
        rating=4,
        helpful=True,
        comments="Good investigation."
    )

    record = feedback.list_feedback(investigation_id)[0]

    assert record["rating"] == 4
    assert record["helpful"] is True
    assert record["comments"] == "Good investigation."
    assert record["investigation_id"] == investigation_id


def test_multiple_feedback(managers, investigation_id):

    _, feedback = managers

    first = feedback.add_feedback(
        investigation_id,
        rating=5
    )

    second = feedback.add_feedback(
        investigation_id,
        rating=3
    )

    assert first != second
    assert len(feedback.list_feedback(investigation_id)) == 2


def test_average_rating(managers, investigation_id):

    _, feedback = managers

    feedback.add_feedback(investigation_id, rating=5)
    feedback.add_feedback(investigation_id, rating=3)

    summary = feedback.get_feedback_summary(investigation_id)

    assert summary["average_rating"] == 4.0
    assert summary["rating_count"] == 2


def test_helpfulness_rate(managers, investigation_id):

    _, feedback = managers

    feedback.add_feedback(investigation_id, helpful=True)
    feedback.add_feedback(investigation_id, helpful=False)

    summary = feedback.get_feedback_summary(investigation_id)

    assert summary["helpful_count"] == 1
    assert summary["not_helpful_count"] == 1
    assert summary["helpfulness_rate"] == 50.0


def test_unrated_feedback_excluded(managers, investigation_id):

    _, feedback = managers

    feedback.add_feedback(investigation_id, rating=5)
    feedback.add_feedback(investigation_id, helpful=True)

    summary = feedback.get_feedback_summary(investigation_id)

    assert summary["total_feedback"] == 2
    assert summary["rating_count"] == 1
    assert summary["average_rating"] == 5.0


def test_unanswered_helpfulness_excluded(
    managers, investigation_id
):

    _, feedback = managers

    feedback.add_feedback(investigation_id, helpful=True)
    feedback.add_feedback(investigation_id, rating=3)

    summary = feedback.get_feedback_summary(investigation_id)

    assert summary["helpfulness_rate"] == 100.0


def test_empty_feedback_summary(managers, investigation_id):

    _, feedback = managers

    summary = feedback.get_feedback_summary(investigation_id)

    assert summary["total_feedback"] == 0
    assert summary["average_rating"] is None
    assert summary["helpfulness_rate"] is None
    assert summary["rating_count"] == 0


@pytest.mark.parametrize(
    "rating",
    [0, 6, -1, 2.5, "5", True]
)
def test_invalid_rating_rejected(
    managers, investigation_id, rating
):

    _, feedback = managers

    with pytest.raises(ValueError):

        feedback.add_feedback(
            investigation_id,
            rating=rating
        )


def test_invalid_helpful_value(managers, investigation_id):

    _, feedback = managers

    with pytest.raises(ValueError):

        feedback.add_feedback(
            investigation_id,
            helpful="yes"
        )


def test_invalid_comments_type(managers, investigation_id):

    _, feedback = managers

    with pytest.raises(ValueError):

        feedback.add_feedback(
            investigation_id,
            comments=123
        )


def test_empty_feedback_rejected(managers, investigation_id):

    _, feedback = managers

    with pytest.raises(ValueError):

        feedback.add_feedback(investigation_id)


def test_comments_only_feedback(managers, investigation_id):

    _, feedback = managers

    feedback.add_feedback(
        investigation_id,
        comments="More detail would be helpful."
    )

    record = feedback.list_feedback(investigation_id)[0]

    assert record["rating"] is None
    assert record["helpful"] is None
    assert record["comments"] == "More detail would be helpful."


def test_missing_investigation_rejected(managers):

    _, feedback = managers

    with pytest.raises(ValueError):

        feedback.add_feedback(
            "unknown_id",
            rating=5
        )


def test_delete_feedback(managers, investigation_id):

    _, feedback = managers

    feedback_id = feedback.add_feedback(
        investigation_id,
        rating=5
    )

    assert feedback.delete_feedback(feedback_id)
    assert feedback.list_feedback(investigation_id) == []


def test_delete_missing_feedback(managers):

    _, feedback = managers

    assert feedback.delete_feedback("unknown_id") is False


def test_cascade_deletion(managers, investigation_id):

    investigations, feedback = managers

    feedback.add_feedback(
        investigation_id,
        rating=5
    )

    assert investigations.delete_investigation(investigation_id)

    assert feedback.list_feedback(investigation_id) == []


def test_persistent_feedback(managers, investigation_id):

    _, feedback = managers

    feedback.add_feedback(
        investigation_id,
        rating=4,
        helpful=True
    )

    reopened = FeedbackManager(feedback.db_path)

    records = reopened.list_feedback(investigation_id)

    assert len(records) == 1
    assert records[0]["rating"] == 4


def test_feedback_isolation(managers, investigation_id):

    investigations, feedback = managers

    second_id = investigations.save_investigation(
        repository_id="repo_002",
        repository_name="Flask",
        title="Flask Investigation"
    )

    feedback.add_feedback(investigation_id, rating=5)
    feedback.add_feedback(second_id, rating=2)

    first_summary = feedback.get_feedback_summary(
        investigation_id
    )

    second_summary = feedback.get_feedback_summary(
        second_id
    )

    assert first_summary["average_rating"] == 5.0
    assert second_summary["average_rating"] == 2.0

    investigations.delete_investigation(investigation_id)

    assert len(feedback.list_feedback(second_id)) == 1


def test_global_feedback_summary(managers, investigation_id):

    investigations, feedback = managers

    second_id = investigations.save_investigation(
        repository_id="repo_002",
        repository_name="Flask",
        title="Flask Investigation"
    )

    feedback.add_feedback(
        investigation_id,
        rating=5,
        helpful=True
    )

    feedback.add_feedback(
        second_id,
        rating=3,
        helpful=False
    )

    summary = feedback.get_feedback_summary()

    assert summary["total_feedback"] == 2
    assert summary["average_rating"] == 4.0
    assert summary["helpfulness_rate"] == 50.0
