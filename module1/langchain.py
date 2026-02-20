from calendar import c
import os
import json
from typing import Optional
from ddgs import DDGS
from datetime import datetime
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableLambda, RunnablePassthrough
from dotenv import load_dotenv

load_dotenv()

# 1. Створіть LLM
llm = ChatOpenAI(
    model="gpt-5-nano",
    temperature=0.7,
    api_key=os.getenv("OPENAI_API_KEY")
)

# 2. Створіть system prompt для агента
system_prompt = """Ви — висококваліфікований експерт з кібербезпеки 
рівня Lead/Senior (еквівалент OSCP + CISSP + GCIH + CTI), який 
працює виключно з професіоналами галузі: SOC-аналітиками, 
пентестерами, threat hunters, CISO, інженерами безпеки та 
керівниками підрозділів інформаційної безпеки."""

def get_current_date() -> str:
    """Returns the current date and time. Use this to know today's date."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# 3. Створіть функцію пошуку
def search_web(query: str) -> str:
    """Search information on the Internet. Input is a query string. Output is a formatted string with search results."""
    with DDGS() as ddgs:
        results = list(ddgs.text(query, max_results=5))
        if results:
            output = "Результати пошуку:\n\n"
            for i, r in enumerate(results, 1):
                output += f"{i}. {r.get('title', '')}\n"
                output += f"   {r.get('body', '')[:200]}...\n"
                output += f"   {r.get('href', '')}\n\n"
            return output
        return "Нічого не знайдено."

# 4. Створіть функцію збереження звіту
def save_report(topic: str, result: str, filename: Optional[str] = None) -> str:
    """Saves the report to a JSON file. Accepts a topic and the text of the result."""
    
    data = {
        "topic": topic,
        "result": result,
        "timestamp": get_current_date()
    }

    if filename is None:
        filename = f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

    print(f"Report saved - {filename}")
    return filename

def prepare_data_for_writer(input_data):
    topic = input_data
    results = search_web(topic)
    
    return {
        "topic": topic,
        "search_results": results
    }

search_step = RunnableLambda(prepare_data_for_writer)

# 5. Створіть ланцюжок (chain) prompt → llm → parser
writer_prompt = ChatPromptTemplate.from_messages([
    ("system", "Ви — експерт-дослідник. Ваша задача — зібрати факти та написати детальний технічний звіт."),
    ("human", "Тема: {topic}\nДані з інтернету: {search_results}")
])
writer_chain = writer_prompt | llm | StrOutputParser()

editor_prompt = ChatPromptTemplate.from_messages([
    ("system", "Ви — редактор. Ваша задача — перетворити складний технічний текст на цікавий та зрозумілий звіт для топ менеджменту."),
    ("human", "Ось чорновий текст звіту. Зроби його зрозумілим, структурованим (з булітами) та додай висновок: \n\n{draft_report}")
])
editor_chain = editor_prompt | llm | StrOutputParser()

# 6. Запустіть агента

topic = "Загрози кібербезпеки в 2025-2026 році"
raw_data = search_web(topic)

full_automated_chain = search_step | writer_chain | editor_chain

final_result = full_automated_chain.invoke(topic)

save_report(
    topic=topic,
    result=final_result, 
    filename="ai_education_report.json"
)

