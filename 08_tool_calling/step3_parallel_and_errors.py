# Step 1: Import libraries
import os
import json
from dotenv import load_dotenv
from openai import OpenAI

# Our tools come from tools.py. NEW - run_tool_safely() never crashes
from tools import time_tool_schema, calculator_tool_schema, run_tool_safely

# Step 2: Connect to Ollama (same as before)
load_dotenv()
client = OpenAI(
    base_url=os.getenv("OLLAMA_BASE_URL"),
    api_key=os.getenv("OLLAMA_API_KEY"),
)
model = os.getenv("MODEL_NAME")
tools = [time_tool_schema, calculator_tool_schema]


# Same 2-call flow as step 2, now inside a function so we can test many questions
def chat_with_tools(question):
    messages = [{"role": "user", "content": question}]

    # FIRST call - LLM decides which tool(s)
    response = client.chat.completions.create(model=model, messages=messages, tools=tools, temperature=0)
    ai_message = response.choices[0].message

    if not ai_message.tool_calls:
        return ai_message.content

    messages.append(ai_message)
    print(f"   🧠 LLM ne {len(ai_message.tool_calls)} tool call(s) maange")

    for tool_call in ai_message.tool_calls:
        name = tool_call.function.name
        args = json.loads(tool_call.function.arguments)
        result = run_tool_safely(name, args)  # NEW - error aaye to bhi crash nahi
        print(f"   🐍 {name}({args}) → {result}")
        messages.append({"role": "tool", "tool_call_id": tool_call.id, "content": result})

    # SECOND call - LLM writes the final answer using ALL results
    final = client.chat.completions.create(model=model, messages=messages, tools=tools, temperature=0)
    return final.choices[0].message.content


# ---------- Part A: parallel tool calls (2 tools in ONE reply) ----------
print("=== Part A: Ek sawal, 2 tools ek saath ===")
question = "What time is it now, and what is 25 times 4?"
print("You:", question)
print("🤖 AI:", chat_with_tools(question))


# ---------- Part B: tool fails - send the error back to the LLM ----------
print("\n=== Part B: Tool fail hua (10 ÷ 0) ===")
question = "What is 10 divided by 0?"
print("You:", question)
print("🤖 AI:", chat_with_tools(question))


# ---------- Part C: same tool needed 2 times - small model is not always reliable ----------
print("\n=== Part C: Same tool 2 baar chahiye (2 milte-julte sawal) ===")
for question in ["What is 12 plus 8, and 4837 divided by 7?", "What is 12 plus 8 and 100 divided by 5?"]:
    print("You:", question)
    print("🤖 AI:", chat_with_tools(question), "\n")


# ---------- Part D: tool_choice - "don't use tools" ----------
print("\n=== Part D: tool_choice='none' (Ollama isko ignore karta hai) ===")
messages = [{"role": "user", "content": "Hi, how are you?"}]
response = client.chat.completions.create(model=model, messages=messages, tools=tools, tool_choice="none", temperature=0)
print("   With tools + tool_choice='none' → tool_calls:", [t.function.name for t in (response.choices[0].message.tool_calls or [])])

# Fix that works everywhere: if this message doesn't need tools, don't send tools at all
response = client.chat.completions.create(model=model, messages=messages, temperature=0)
print("   Without tools                    → 🤖", response.choices[0].message.content)
