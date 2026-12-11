from collections.abc import Generator
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.main import app
import app.factory_api as factory_api
from app.models.models import Quiz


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
    today = date.today()
    monkeypatch.setattr(
        factory_api,
        "_wiki_pageviews",
        lambda article: (123_456, today - timedelta(days=7), today - timedelta(days=1)),
    )
    factory_api._topics_cache.update(at=None, data=None)
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    factory_api._topics_cache.update(at=None, data=None)
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def _refresh(client: TestClient) -> list[dict]:
    response = client.post("/api/factory/refresh")
    assert response.status_code == 200, response.text
    return response.json()["topics"]


def _generate(client: TestClient, topic_id: int) -> list[dict]:
    response = client.post("/api/factory/generate", json={"topic_id": topic_id})
    assert response.status_code == 200, response.text
    assert response.json()["count"] == 5
    return client.get(f"/api/factory/topics/{topic_id}/quizzes").json()


def _make_ready(client: TestClient, quiz_id: int) -> None:
    editor = client.get(f"/api/factory/quizzes/{quiz_id}").json()
    for question in editor["questions"]:
        payload = {
            "prompt": question["prompt"] + " (проверено)",
            "explanation": question["explanation"] or "Проверено редактором.",
            "options": [option["text"] for option in question["options"]],
            "correct_index": next(
                index
                for index, option in enumerate(question["options"])
                if option["is_correct"]
            ),
            "verified": True,
        }
        saved = client.put(
            f"/api/factory/questions/{question['id']}", json=payload
        )
        assert saved.status_code == 200, saved.text
    ready = client.post(f"/api/factory/quizzes/{quiz_id}/ready")
    assert ready.status_code == 200, ready.text


def test_factory_generate_edit_ready_and_play(client: TestClient) -> None:
    topics = _refresh(client)
    assert len(topics) == 5
    assert all(topic["source_mode"] == "live" for topic in topics)
    assert {topic["metric_label"] for topic in topics} == {"Wikimedia Pageviews"}
    topic = topics[0]

    sources = client.get(f"/api/factory/topics/{topic['id']}/sources").json()
    assert any(source["type"] == "trend_index" for source in sources)
    assert any(source["type"] == "reference" for source in sources)
    assert any(source["publisher"] == "Wikimedia Commons" for source in sources)

    quizzes = _generate(client, topic["id"])
    assert len(quizzes) == 5
    assert len({quiz["title"] for quiz in quizzes}) == 5
    assert {quiz["mechanic"] for quiz in quizzes} == {
        "choice",
        "image_guess",
        "true_false",
        "blitz",
    }

    # Five quizzes x five questions = 25 unique prompts, no overlaps.
    all_prompts: list[str] = []
    for quiz in quizzes:
        editor = client.get(f"/api/factory/quizzes/{quiz['id']}").json()
        assert editor["status"] == "draft"
        assert len(editor["questions"]) == 5
        all_prompts.extend(question["prompt"] for question in editor["questions"])
    assert len(all_prompts) == len(set(all_prompts)) == 25

    user_id = client.get("/api/demo/user").json()["id"]
    catalog_before = client.get("/api/quizzes").json()
    assert catalog_before == []  # seed libraries are not editorially checked
    assert client.post(
        "/api/attempts", params={"user_id": user_id, "quiz_id": quizzes[0]["id"]}
    ).status_code == 404  # drafts are not playable

    for quiz in quizzes:
        editor = client.get(f"/api/factory/quizzes/{quiz['id']}").json()
        if quiz["mechanic"] == "image_guess":
            assert len(
                {question["image_url"] for question in editor["questions"]}
            ) == 5
        if quiz["mechanic"] == "true_false":
            assert all(
                {option["text"] for option in question["options"]}
                == {"Верно", "Неверно"}
                for question in editor["questions"]
            )
        if quiz["mechanic"] == "image_guess":
            assert len(
                {question["difficulty"] for question in editor["questions"]}
            ) >= 3
        for question in editor["questions"]:
            assert question["sources"]
            assert any(source["quote"] for source in question["sources"])
            if question["mechanic"] == "image_guess":
                assert question["image_url"].startswith(
                    "https://commons.wikimedia.org/wiki/Special:FilePath/"
                )
                assert question["image_attribution"]
                assert any(
                    source["publisher"] == "Wikimedia Commons"
                    for source in question["sources"]
                )
            option_ids = [option["id"] for option in question["options"]]
            payload = {
                "prompt": question["prompt"] + " (проверено)",
                "explanation": question["explanation"] or "Проверено редактором.",
                "options": [option["text"] for option in question["options"]],
                "correct_index": next(
                    index
                    for index, option in enumerate(question["options"])
                    if option["is_correct"]
                ),
                "verified": True,
            }
            saved = client.put(
                f"/api/factory/questions/{question['id']}", json=payload
            )
            assert saved.status_code == 200
            saved_question = next(
                item
                for item in client.get(
                    f"/api/factory/quizzes/{quiz['id']}"
                ).json()["questions"]
                if item["id"] == question["id"]
            )
            assert [option["id"] for option in saved_question["options"]] == option_ids
            assert saved_question["verified"] is True
        assert client.get(
            f"/api/factory/quizzes/{quiz['id']}"
        ).json()["status"] == "draft"
        ready = client.post(f"/api/factory/quizzes/{quiz['id']}/ready")
        assert ready.status_code == 200, ready.text

    catalog_after = client.get("/api/quizzes").json()
    assert {quiz["id"] for quiz in quizzes} <= {
        quiz["id"] for quiz in catalog_after
    }
    assert {quiz["category_name"] for quiz in catalog_after} == {
        "Искусственный интеллект"
    }

    quiz_id = quizzes[0]["id"]
    detail = client.get(f"/api/quizzes/{quiz_id}").json()
    assert detail["category_name"]
    assert detail["difficulty"] is not None
    attempt_id = client.post(
        "/api/attempts", params={"user_id": user_id, "quiz_id": quiz_id}
    ).json()["attempt_id"]
    question = client.get(f"/api/attempts/{attempt_id}/next").json()["question"]
    # The question payload must not expose is_correct and options are shuffled.
    assert all("is_correct" not in option for option in question["options"])
    editor_questions = client.get(
        f"/api/factory/quizzes/{quiz_id}"
    ).json()["questions"]
    correct_option = next(
        option
        for item in editor_questions
        if item["id"] == question["id"]
        for option in item["options"]
        if option["is_correct"]
    )
    option_id = correct_option["id"]
    answer = client.post(
        f"/api/attempts/{attempt_id}/answer",
        json={"question_id": question["id"], "option_id": option_id},
    )
    assert answer.status_code == 200
    assert answer.json()["correct"] is True
    assert answer.json()["correct_option_id"] == option_id
    assert answer.json()["knowledge_score"] > 50
    assert client.get(f"/api/users/{user_id}/adaptation-history").json()
    result = client.get(f"/api/attempts/{attempt_id}/result").json()
    assert result["total_answered"] == 1
    assert result["answers"][0]["chosen_text"] == correct_option["text"]
    assert client.post(f"/api/users/{user_id}/adaptation/reset").status_code == 200
    assert client.get(f"/api/users/{user_id}/adaptation-history").json() == []
    completed = client.post(f"/api/attempts/{attempt_id}/complete")
    assert completed.status_code == 200
    assert completed.json()["score_percent"] == 100.0


def test_ready_check_lists_positions_and_refusals(client: TestClient) -> None:
    topics = _refresh(client)
    quizzes = _generate(client, topics[0]["id"])
    quiz = quizzes[0]
    response = client.post(f"/api/factory/quizzes/{quiz['id']}/ready")
    assert response.status_code == 409
    detail = response.json()["detail"]
    assert detail["message"] == "Опросник пока нельзя опубликовать."
    assert any("Вопрос 1 из 5" in problem for problem in detail["problems"])
    assert all("№" not in problem for problem in detail["problems"])
    # A draft can be previewed in the player without being published.
    preview = client.get(f"/api/quizzes/{quiz['id']}?preview=true")
    assert preview.status_code == 200
    assert preview.json()["preview"] is True
    assert client.get(f"/api/quizzes/{quiz['id']}").status_code == 404


def test_edit_is_reflected_in_next_preview_attempt(client: TestClient) -> None:
    topics = _refresh(client)
    quiz = _generate(client, topics[0]["id"])[0]
    _make_ready(client, quiz["id"])
    user_id = client.get("/api/demo/user").json()["id"]

    first_attempt = client.post(
        "/api/attempts", params={"user_id": user_id, "quiz_id": quiz["id"]}
    ).json()["attempt_id"]
    question = client.get(
        f"/api/attempts/{first_attempt}/next"
    ).json()["question"]
    marker = " ИЗМЕНЕНО РЕДАКТОРОМ"
    editor_question = next(
        item
        for item in client.get(f"/api/factory/quizzes/{quiz['id']}").json()[
            "questions"
        ]
        if item["id"] == question["id"]
    )
    saved = client.put(
        f"/api/factory/questions/{question['id']}",
        json={
            "prompt": question["prompt"] + marker,
            "explanation": editor_question["explanation"] or "Проверено.",
            "options": [option["text"] for option in editor_question["options"]],
            "correct_index": next(
                index
                for index, option in enumerate(editor_question["options"])
                if option["is_correct"]
            ),
            "verified": True,
        },
    )
    assert saved.status_code == 200
    # Editing returns the quiz to draft and hides it from the catalog.
    assert client.get(f"/api/quizzes/{quiz['id']}").status_code == 404

    preview_attempt = client.post(
        "/api/attempts",
        params={"user_id": user_id, "quiz_id": quiz["id"], "preview": True},
    ).json()["attempt_id"]
    prompts: list[str] = []
    for _ in range(5):
        current = client.get(
            f"/api/attempts/{preview_attempt}/next"
        ).json()["question"]
        prompts.append(current["prompt"])
        answered = client.post(
            f"/api/attempts/{preview_attempt}/answer",
            json={
                "question_id": current["id"],
                "option_id": current["options"][0]["id"],
            },
        )
        assert answered.status_code == 200, answered.text
    assert any(prompt.endswith(marker) for prompt in prompts)


def test_timed_out_answer_is_saved_as_incorrect(client: TestClient) -> None:
    topics = _refresh(client)
    quiz = next(
        item
        for item in _generate(client, topics[0]["id"])
        if item["mechanic"] == "blitz"
    )
    _make_ready(client, quiz["id"])
    user_id = client.get("/api/demo/user").json()["id"]
    attempt = client.post(
        "/api/attempts", params={"user_id": user_id, "quiz_id": quiz["id"]}
    ).json()["attempt_id"]
    question = client.get(f"/api/attempts/{attempt}/next").json()["question"]

    response = client.post(
        f"/api/attempts/{attempt}/answer",
        json={"question_id": question["id"], "timed_out": True},
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["correct"] is False
    assert payload["timed_out"] is True
    assert payload["correct_option_id"] is not None
    assert payload["next_question"] is not None

    result = client.get(f"/api/attempts/{attempt}/result").json()
    assert result["answers"][0]["timed_out"] is True
    assert result["answers"][0]["chosen_text"] is None
    assert result["answers"][0]["correct_text"]
    assert result["correct_answers"] == 0
    assert client.post(f"/api/attempts/{attempt}/complete").status_code == 200


def test_invalid_payload_returns_russian_problems(client: TestClient) -> None:
    response = client.post(
        "/api/factory/generate", json={"topic_id": "not-a-number"}
    )
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert detail["message"] == "Проверьте параметры запроса."
    assert any("целое число" in problem for problem in detail["problems"])


def test_every_topic_gets_five_distinct_visual_questions(client: TestClient) -> None:
    topics = _refresh(client)
    assert len(topics) == 5
    for topic in topics:
        quizzes = _generate(client, topic["id"])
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
            assert question["image_attribution"]
