import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")
model_name = os.getenv("MODEL_NAME")

if not api_key:
    raise ValueError("groq api key is missing")
if not model_name:
    raise ValueError("MODEL_NAME is missing from .env")

llm = ChatGroq(
    model=model_name,
    temperature=0.2,
    api_key=api_key
)

messages = [
    SystemMessage(
        content="You are a helpful Python programming assistant."
    ),
    HumanMessage(
        content="Explain the difference between a Python list and tuple in 3 points."
    )
]

print("\nSending request to Groq...\n")

response = llm.invoke(messages)

print("Groq Response:")
print(response.content)

print("\nToken Usage:")
print(response.usage_metadata)