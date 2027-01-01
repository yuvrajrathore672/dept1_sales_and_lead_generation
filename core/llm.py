import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()

def client():
    api_key = os.getenv('GROQ_API_KEY')
    if not api_key:
        raise RuntimeError('Groq api key not found')

    return ChatGroq(model="openai/gpt-oss-120b",temperature=0.2,api_key=api_key)


