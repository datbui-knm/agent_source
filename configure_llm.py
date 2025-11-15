import os

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
load_dotenv()

llm = init_chat_model(
    model="gemini-2.5-flash",
    model_provider="google_genai",
    api_key=os.environ["GOOGLE_API_KEY"],
)





llm_output = init_chat_model(
    model="gemini-2.0-flash",
    model_provider="google_genai",
    api_key=os.environ["GOOGLE_API_KEY"],
)