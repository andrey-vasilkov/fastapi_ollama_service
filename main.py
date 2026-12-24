import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from openai import APIError

from models import (
    ModelAnswerIn,
    MyValidationError,
    SuccessModelAnswerOut,
    UnSuccessRequestOut,
)
from provider import get_model_answer

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

def app_factory() -> FastAPI:
    app = FastAPI()

    @app.post("/model_answer",
              response_model=SuccessModelAnswerOut,
              responses={503: {"model": UnSuccessRequestOut},
                         422: {"model": MyValidationError}})
    async def post_model_answer(data:ModelAnswerIn):
        try:
            result = await get_model_answer(data=data)
            return result
        except APIError as err:
            logger.error("Fail in local model, %s", str(err))
            return JSONResponse(status_code=503,
                                content=UnSuccessRequestOut().model_dump())


    @app.exception_handler(RequestValidationError)
    async def handler_validation(req:Request, err: RequestValidationError) -> JSONResponse:
        err_text ="; ".join(str(e.get("ctx", {}).get("error", "Невалидные данные")) for e in err.errors())
        return JSONResponse(status_code=422,
                            content={"detail": err_text})

    return app

app = app_factory()

