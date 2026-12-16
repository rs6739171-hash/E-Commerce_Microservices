from app.Customer_support_assistant.main.config import settings
from functools import lru_cache
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage,HumanMessage


@lru_cache(maxsize=1)
def chatmodels() -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(
        model=settings.MODEL_NAME,
        google_api_key=settings.GEMINI_API_KEY,
    )


def respond(system: str, question: str):
    output = chatmodels().invoke(
        [SystemMessage(content=system), HumanMessage(content=question)]
    )
    if isinstance(output,str):
        return output
    if isinstance(output,list):
        return ' '.join(x.get('text','')for x in output if isinstance(x,dict)).strip()
    return str(output)