"""Builds the LangChain prompt chain and answers with bounded history."""
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import RunnableLambda

from .settings import WINDOW
from .cloudflare_client import generate

prompt = ChatPromptTemplate.from_messages([
    ("system", "You are Folio, a technical study partner. Answer clearly and concisely. "
     "Use earlier conversation when relevant. Ask for missing details. Distinguish "
     "assumptions from facts. You have no external tools."),
    MessagesPlaceholder("history"),
    ("human", "{question}"),
])

chain = prompt | RunnableLambda(generate)


def reply(question, turns):
    history = []
    for turn in turns[-WINDOW:]:
        history.extend([("human", turn.question), ("ai", turn.answer)])
    return chain.invoke({"history": history, "question": question})
