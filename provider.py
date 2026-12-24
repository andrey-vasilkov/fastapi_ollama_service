from openai import AsyncOpenAI
from openai.types.chat import ChatCompletionUserMessageParam

from config_file import settings
from models import ModelAnswerIn

client = AsyncOpenAI(base_url=settings.ollama_base_url,
                     api_key=settings.ollama_api_key,
                     timeout=settings.request_timeout)





async def get_model_answer(data:ModelAnswerIn) -> dict[str, str|bool]:
    message: ChatCompletionUserMessageParam = {"role": "user",
                                               "content": data.question}
    response = await client.chat.completions.create(
        model =settings.model_name,
        messages = [message])
    result: dict[str, str|bool] = {}
    result["question"]= data.question
    result["model"] = response.model
    result["answer"] = response.choices[0].message.content or ""
    result["success"] = True
    return result

