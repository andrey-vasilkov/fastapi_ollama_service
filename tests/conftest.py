import httpx
from httpx import ASGITransport, AsyncClient
from openai import APIConnectionError, APIStatusError, APITimeoutError
from pytest import fixture

from config_file import settings
from main import app_factory


@fixture()
async def app():
    app = app_factory()
    yield app


@fixture()
async def client(app):
    transport = ASGITransport(app=app,
                              raise_app_exceptions=False)
    async with AsyncClient(base_url="http://tests",
                           transport=transport) as cl:
        yield cl

@fixture()
async def fake_func(monkeypatch, tmp_path):
    async def fake_func(data):
        test_file = tmp_path.joinpath("test_file")
        test_file.touch(exist_ok=True)
        return {
            "question": data.question,
            "answer": "Привет, да, я здесь",
            "model": settings.model_name,
            "success": True}
    monkeypatch.setattr("main.get_model_answer", fake_func)
    return fake_func

@fixture()
async def fake_error_func_timeout(monkeypatch, tmp_path):
    async def fake_func(data):
        test_file = tmp_path.joinpath("test_file")
        test_file.touch(exist_ok=True)
        raise APITimeoutError(request=httpx.Request("POST", "http://fake_url"))
    monkeypatch.setattr("main.get_model_answer", fake_func)
    return fake_func

@fixture()
async def fake_error_func_connection(monkeypatch, tmp_path):
    async def fake_func(data):
        test_file = tmp_path.joinpath("test_file")
        test_file.touch(exist_ok=True)
        raise APIConnectionError(request=httpx.Request("POST", "http://fake_url"))
    monkeypatch.setattr("main.get_model_answer", fake_func)
    return fake_func

@fixture()
async def fake_error_func_not_model(monkeypatch, tmp_path):
    async def fake_func(data):
        test_file = tmp_path.joinpath("test_file")
        test_file.touch(exist_ok=True)
        raise APIStatusError(message="No such model",
                             response=httpx.Response(404,
                                                     request=httpx.Request("POST", "http://fake_url")),
                             body=None)
    monkeypatch.setattr("main.get_model_answer", fake_func)
    return fake_func