
import pytest

from codemap.investigation_manager import InvestigationManager

@pytest.fixture
def manager(tmp_path):

    return InvestigationManager(
        tmp_path / "investigations.db"
    )

@pytest.fixture
def investigation_id(manager):

    return manager.save_investigation(
        repository_id="repo_001",
        repository_name="Requests",
        title="HTTP Request Analysis",
        query="How are HTTP requests sent?",
        search_mode="hybrid",
        symbol="Session.request",
        notes="Initial investigation.",
        source_references=[
            "src/requests/sessions.py:557-653"
        ]
    )

def test_save_investigation(manager, investigation_id):

    assert investigation_id
    assert len(manager.list_investigations()) == 1

def test_retrieve_investigation(manager, investigation_id):

    result = manager.get_investigation(investigation_id)

    assert result["title"] == "HTTP Request Analysis"
    assert result["repository_id"] == "repo_001"
    assert result["symbol"] == "Session.request"
    assert result["search_mode"] == "hybrid"
    assert result["query"] == "How are HTTP requests sent?"

def test_source_references(manager, investigation_id):

    result = manager.get_investigation(investigation_id)

    assert result["source_references"] == [
        "src/requests/sessions.py:557-653"
    ]

def test_list_investigations(manager, investigation_id):

    manager.save_investigation(
        repository_id="repo_002",
        repository_name="Flask",
        title="Flask Investigation"
    )

    assert len(manager.list_investigations()) == 2

def test_repository_filter(manager, investigation_id):

    manager.save_investigation(
        repository_id="repo_002",
        repository_name="Flask",
        title="Flask Investigation"
    )

    results = manager.list_investigations("repo_001")

    assert len(results) == 1
    assert results[0]["id"] == investigation_id
    assert manager.list_investigations("unknown") == []

def test_update_investigation(manager, investigation_id):

    assert manager.update_investigation(
        investigation_id,
        title="Updated Investigation",
        notes="Updated notes."
    )

    result = manager.get_investigation(investigation_id)

    assert result["title"] == "Updated Investigation"
    assert result["notes"] == "Updated notes."
    assert len(manager.list_investigations()) == 1

def test_update_timestamp(manager, investigation_id):

    original = manager.get_investigation(investigation_id)

    manager.update_investigation(
        investigation_id,
        notes="New notes."
    )

    updated = manager.get_investigation(investigation_id)

    assert updated["created_at"] == original["created_at"]
    assert updated["updated_at"] > original["updated_at"]

def test_delete_investigation(manager, investigation_id):

    assert manager.delete_investigation(investigation_id)

    assert manager.get_investigation(investigation_id) is None
    assert manager.list_investigations() == []

def test_missing_investigation(manager):

    assert manager.get_investigation("unknown") is None

def test_update_missing_investigation(manager):

    assert manager.update_investigation(
        "unknown",
        title="Updated"
    ) is False

def test_delete_missing_investigation(manager):

    assert manager.delete_investigation("unknown") is False

def test_empty_title_rejected(manager):

    with pytest.raises(ValueError):

        manager.save_investigation(
            repository_id="repo_001",
            repository_name="Requests",
            title="   "
        )

def test_empty_repository_id_rejected(manager):

    with pytest.raises(ValueError):

        manager.save_investigation(
            repository_id="",
            repository_name="Requests",
            title="Investigation"
        )

def test_invalid_search_mode(manager):

    with pytest.raises(ValueError):

        manager.save_investigation(
            repository_id="repo_001",
            repository_name="Requests",
            title="Investigation",
            search_mode="invalid"
        )

def test_invalid_source_references(manager):

    with pytest.raises(ValueError):

        manager.save_investigation(
            repository_id="repo_001",
            repository_name="Requests",
            title="Investigation",
            source_references="invalid reference format"
        )

def test_empty_updated_title(manager, investigation_id):

    with pytest.raises(ValueError):

        manager.update_investigation(
            investigation_id,
            title=""
        )

def test_update_without_changes(manager, investigation_id):

    with pytest.raises(ValueError):

        manager.update_investigation(investigation_id)

def test_persistent_storage(manager, investigation_id):

    reopened = InvestigationManager(manager.db_path)

    result = reopened.get_investigation(investigation_id)

    assert result is not None
    assert result["id"] == investigation_id

def test_duplicate_titles_have_unique_ids(manager):

    first = manager.save_investigation(
        repository_id="repo_001",
        repository_name="Requests",
        title="Same Title"
    )

    second = manager.save_investigation(
        repository_id="repo_001",
        repository_name="Requests",
        title="Same Title"
    )

    assert first != second
    assert len(manager.list_investigations()) == 2

def test_special_characters_preserved(manager):

    notes = "Python's HTTP workflow — Unicode test 🧭"

    investigation_id = manager.save_investigation(
        repository_id="repo_001",
        repository_name="Requests",
        title="Special Characters",
        notes=notes
    )

    result = manager.get_investigation(investigation_id)

    assert result["notes"] == notes
