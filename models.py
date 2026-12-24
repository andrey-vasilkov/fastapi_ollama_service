from pydantic import BaseModel, Field, field_validator


class ModelAnswerIn(BaseModel):
    question: str = Field(description="question to model",
                          examples=["Привет, Ты здесь?"])
    @field_validator("question")
    @classmethod
    def check_field(cls, value:str) -> str:
        checked_value = value.strip()
        if checked_value:
            return checked_value
        raise ValueError("Пользовательский ввод не может быть пустым")



class UnSuccessRequestOut(BaseModel):
    success: bool = False
    model: None = None
    answer: None = None
    question: None = None


class SuccessModelAnswerOut(BaseModel):

    question: str = Field(description="question to model",
                          min_length=1,
                          examples=["Привет, Ты здесь?"])

    answer: str = Field(description="Model's answer",
                        examples=["Привет, да, я здесь"])

    model: str = Field(description="Model's name",
                       min_length=1,
                       examples=["qwen2.5:7b"])
    success: bool = True


class MyValidationError(BaseModel):

    detail:str = Field(description="text of error",
                       examples=["Пользовательский ввод не может быть пустым"])