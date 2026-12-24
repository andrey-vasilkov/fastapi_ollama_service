

from pathlib import Path
from unittest.mock import AsyncMock

from pydantic import ValidationError
from pytest import mark, raises

from config_file import MySettings, settings
from models import ModelAnswerIn, SuccessModelAnswerOut, UnSuccessRequestOut
from provider import get_model_answer

test_request = {"question": "Привет, ты здесь?"}
request_model = ModelAnswerIn.model_validate(test_request)
url = "model_answer"
fake_model="fake_model"
fake_answer = "Привет, я здесь"

def check_test_file(tmp_path:Path) -> bool:
    test_file = tmp_path.joinpath("test_file")
    return test_file.exists()


async def test_happy_post_answer_model(client, fake_func, tmp_path):
    assert not check_test_file(tmp_path)
    response  = await client.post(url=url,
                                json=test_request)
    assert response.status_code == 200
    data = response.json()
    data_from_schema = SuccessModelAnswerOut.model_validate(data).model_dump()
    assert data_from_schema == data
    expected_keys = ["question", "answer", "model", "success"]
    assert sorted(data) == sorted(expected_keys)
    assert data["success"] is True
    assert data["model"] == settings.model_name
    assert data["question"] == test_request["question"].strip()
    assert data.get("answer")
    assert check_test_file(tmp_path)

async def test_unhappy_post_answer_model_with_invalid_question(client,fake_func, tmp_path):
    bad_request = {"question": "     "}
    assert not check_test_file(tmp_path)
    response  = await client.post(url=url,
                                json=bad_request)
    assert response.status_code == 422
    assert "Пользовательский ввод не может быть пустым" in response.text
    assert not check_test_file(tmp_path)


async def test_unhappy_post_answer_model_timeout(client, fake_error_func_timeout, tmp_path, caplog):
    assert not check_test_file(tmp_path)
    response  = await client.post(url=url,
                                  json=test_request)
    assert response.status_code == 503
    data = response.json()
    data_from_schema = UnSuccessRequestOut.model_validate(data).model_dump()
    assert data_from_schema == data
    expected_keys = ["question", "answer", "model", "success"]
    assert sorted(data) == sorted(expected_keys)
    assert data["success"] is False
    assert data["model"] is None
    assert data["question"] is None
    assert data.get("answer") is None
    assert check_test_file(tmp_path)
    assert len(caplog.records) == 1
    record = caplog.records[0]
    assert record.levelname == "ERROR"
    assert record.getMessage() == "Fail in local model, Request timed out."

async def test_unhappy_post_answer_model_connection_error(client, fake_error_func_connection, tmp_path, caplog):
    assert not check_test_file(tmp_path)
    response  = await client.post(url=url,
                                  json=test_request)
    assert response.status_code == 503
    data = response.json()
    data_from_schema = UnSuccessRequestOut.model_validate(data).model_dump()
    assert data_from_schema == data
    expected_keys = ["question", "answer", "model", "success"]
    assert sorted(data) == sorted(expected_keys)
    assert data["success"] is False
    assert data["model"] is None
    assert data["question"] is None
    assert data.get("answer") is None
    assert check_test_file(tmp_path)
    assert len(caplog.records) == 1
    record = caplog.records[0]
    assert record.levelname == "ERROR"
    assert record.getMessage() == "Fail in local model, Connection error."

async def test_unhappy_post_answer_model_no_such_model(client, fake_error_func_not_model, tmp_path, caplog):
    assert not check_test_file(tmp_path)
    response  = await client.post(url=url,
                                  json=test_request)
    assert response.status_code == 503
    data = response.json()
    data_from_schema = UnSuccessRequestOut.model_validate(data).model_dump()
    assert data_from_schema == data
    expected_keys = ["question", "answer", "model", "success"]
    assert sorted(data) == sorted(expected_keys)
    assert data["success"] is False
    assert data["model"] is None
    assert data["question"] is None
    assert data.get("answer") is None
    assert check_test_file(tmp_path)
    assert len(caplog.records) == 1
    record = caplog.records[0]
    assert record.levelname == "ERROR"
    assert record.getMessage() == 'Fail in local model, No such model'


async def test_successfully_get_model_answer(monkeypatch):
    class FakeAnswer:
        def __init__(self, text: str | None):
            self.content = text
    answer = FakeAnswer(text=fake_answer)

    class FakeMessage:
        def __init__(self, message: FakeAnswer):
            self.message = message
    fake_message = FakeMessage(message=answer)
    class FakeResult:
        def __init__(self,
                     model:str,
                     message: list[FakeMessage]):
            self.model = model
            self.choices = message
    fake_result = FakeResult(model=fake_model,
                             message=[fake_message])
    fake_response = AsyncMock(return_value = fake_result)
    monkeypatch.setattr("provider.client.chat.completions.create", fake_response)
    result = await get_model_answer(data=request_model)
    expected_keys = ["question", "answer", "model", "success"]
    assert sorted(result) == sorted(expected_keys)
    assert result.get("question") == test_request.get("question")
    assert result.get("answer") == fake_answer
    assert result.get("model") == fake_model
    assert result.get("success") is True


@mark.parametrize("env_name", ["MODEL_NAME", "OLLAMA_API_KEY", "OLLAMA_BASE_URL"])
def test_env_param_empty(env_name, monkeypatch):
    monkeypatch.setenv(env_name, "   ")
    with raises(ValidationError) as err:
        MySettings()
    assert f"Field {env_name.lower()} can't be empty" in err.value.errors()[0]["msg"]