from dotenv import load_dotenv
import os
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

load_dotenv()

# 1. Create a ChatGoogleGenerativeAI model instance
llm = ChatGoogleGenerativeAI(model="models/gemini-2.5-flash")

# 2. Create a prompt template
prompt = ChatPromptTemplate.from_messages([
    ("system", "You are a helpful assistant."),
    ("user", "{question}")
])

# 3. Create a simple chain
chain = prompt | llm | StrOutputParser()

# 4. Invoke the chain with a question
question = "What is the capital of France?"
response = chain.invoke({"question": question})

# 5. Print the response
print(f"Question: {question}")
print(f"Answer: {response}")
