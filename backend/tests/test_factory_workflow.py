from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.main import app
import app.factory_api as factory_api


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    monkeypatch.setattr(
        factory_api,
        "_hn_search",
        lambda query: (17, [{
            "objectID": "test-1",
            "title": "Test trend story",
            "url": "https://news.ycombinator.com/item?id=test-1",
            "points": 8,
            "num_comments": 2,
        }]),
    )
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_factory_generate_edit_ready_and_play(client: TestClient) -> None:
    topics_response = client.get("/api/factory/topics")
    assert topics_response.status_code == 200
    topic = topics_response.json()[0]

    sources = client.get(f"/api/factory/topics/{topic['id']}/sources").json()
    assert any(source["type"] == "reference" for source in sources)
    assert any(source["type"] == "trend" for source in sources)
    assert any(source["publisher"] == "Wikimedia Commons" for source in sources)

    generated = client.post("/api/factory/generate", json={"topic_id": topic["id"]})
    assert generated.status_code == 200
    assert generated.json()["count"] == 5
    assert client.post(
        "/api/factory/generate", json={"topic_id": topic["id"]}
    ).json()["count"] == 5  # idempotent

    quizzes = client.get(f"/api/factory/topics/{topic['id']}/quizzes").json()
    assert len(quizzes) == 5
    assert len({quiz["title"] for quiz in quizzes}) == 5
    assert {quiz["mechanic"] for quiz in quizzes} >= {"choice", "image_guess"}

    user_id = client.get("/api/demo/user").json()["id"]
    generated_ids = {quiz["id"] for quiz in quizzes}
    catalog_before = client.get("/api/quizzes").json()
    assert generated_ids.isdisjoint({quiz["id"] for quiz in catalog_before})
    assert client.post(
        "/api/attempts", params={"user_id": user_id, "quiz_id": quizzes[0]["id"]}
    ).status_code == 404  # drafts are not playable

    for quiz in quizzes:
        editor = client.get(f"/api/factory/quizzes/{quiz['id']}").json()
        assert editor["status"] == "draft"
        assert len(editor["questions"]) == 5
        if quiz["mechanic"] == "image_guess":
            assert len({question["image_url"] for question in editor["questions"]}) == 5
        for question in editor["questions"]:
            assert question["sources"]
            if question["mechanic"] == "image_guess":
                assert question["image_url"].startswith(
                    "https://commons.wikimedia.org/wiki/Special:FilePath/"
                )
                assert any(
                    source["publisher"] == "Wikimedia Commons"
                    for source in question["sources"]
                )
            options = question["options"]
            option_ids = [option["id"] for option in options]
            payload = {
                "prompt": question["prompt"] + " (проверено)",
                "explanation": question["explanation"] or "Проверено редактором.",
                "options": [option["text"] for option in options],
                "correct_index": next(
                    i for i, option in enumerate(options) if option["is_correct"]
                ),
                "verified": True,
            }
            saved = client.put(
                f"/api/factory/questions/{question['id']}", json=payload
            )
            assert saved.status_code == 200
            saved_question = next(
                item for item in client.get(
                    f"/api/factory/quizzes/{quiz['id']}"
                ).json()["questions"] if item["id"] == question["id"]
            )
            # Editing must preserve option IDs so old answers keep their meaning.
            assert [option["id"] for option in saved_question["options"]] == option_ids
            assert saved_question["verified"] is True
        assert client.get(f"/api/factory/quizzes/{quiz['id']}").json()["status"] == "draft"
        assert client.post(f"/api/factory/quizzes/{quiz['id']}/ready").status_code == 200

    catalog_after = client.get("/api/quizzes").json()
    assert generated_ids <= {quiz["id"] for quiz in catalog_after}

    quiz_id = quizzes[0]["id"]
    detail = client.get(f"/api/quizzes/{quiz_id}").json()
    assert detail["category_name"]
    assert detail["difficulty"] is not None
    attempt_id = client.post(
        "/api/attempts", params={"user_id": user_id, "quiz_id": quiz_id}
    ).json()["attempt_id"]
    question = client.get(f"/api/attempts/{attempt_id}/next").json()["question"]
    editor_questions = client.get(f"/api/factory/quizzes/{quiz_id}").json()["questions"]
    correct_option = next(
        option for item in editor_questions if item["id"] == question["id"]
        for option in item["options"] if option["is_correct"]
    )
    option_id = correct_option["id"]
    answer = client.post(
        f"/api/attempts/{attempt_id}/answer",
        json={"question_id": question["id"], "option_id": option_id},
    )
    assert answer.status_code == 200
    assert answer.json()["correct"] is True
    assert answer.json()["correct_option_id"] == option_id
    assert client.get(f"/api/users/{user_id}/adaptation-history").json()
    assert client.post(f"/api/users/{user_id}/adaptation/reset").status_code == 200
    assert client.get(f"/api/users/{user_id}/adaptation-history").json() == []
    completed = client.post(f"/api/attempts/{attempt_id}/complete")
    assert completed.status_code == 200
    assert completed.json()["score_percent"] == 100.0


def test_every_topic_gets_five_distinct_visual_questions(client: TestClient) -> None:
    topics = client.get("/api/factory/topics").json()
    assert len(topics) == 5
    for topic in topics:
        generated = client.post("/api/factory/generate", json={"topic_id": topic["id"]})
        assert generated.status_code == 200, (topic["title"], generated.text)
        quizzes = client.get(
            f"/api/factory/topics/{topic['id']}/quizzes"
        ).json()
        assert len(quizzes) == 5
        visual = next(quiz for quiz in quizzes if quiz["mechanic"] == "image_guess")
        questions = client.get(
            f"/api/factory/quizzes/{visual['id']}"
        ).json()["questions"]
        assert len(questions) == 5
        image_urls = {question["image_url"] for question in questions}
        assert len(image_urls) == 5
        assert all(
            url.startswith("https://commons.wikimedia.org/wiki/Special:FilePath/")
            for url in image_urls
        )
        for question in questions:
            publishers = {source["publisher"] for source in question["sources"]}
            assert "Wikimedia Commons" in publishers
