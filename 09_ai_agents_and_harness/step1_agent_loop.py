# Step 1: Import libraries
import os
import sys
import json
from dotenv import load_dotenv
from openai import OpenAI

# NEW - reuse the tools we already made in chapter 08 (tell Python where tools.py is)
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "08_tool_calling"))
from tools import time_tool_schema, calculator_tool_schema, run_tool_safely

# Step 2: Connect to Ollama (same as before)
load_dotenv()
client = OpenAI(
    base_url=os.getenv("OLLAMA_BASE_URL"),
    api_key=os.getenv("OLLAMA_API_KEY"),
)
model = os.getenv("MODEL_NAME")
tools = [time_tool_schema, calculator_tool_schema]

MAX_STEPS = 6  # NEW - safety: never loop forever


# Step 3: NEW - the agent loop. Keep calling the LLM until it stops asking for tools.
def run_agent(question, system_prompt=None):
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": question})

    for step in range(1, MAX_STEPS + 1):
        response = client.chat.completions.create(model=model, messages=messages, tools=tools, temperature=0)
        ai_message = response.choices[0].message

        # No tool asked -> the LLM is done -> this is the final answer
        if not ai_message.tool_calls:
            print(f"   ✅ Step {step}: final jawab")
            return ai_message.content

        # Tool asked -> run it, add the result, and go around the loop AGAIN
        messages.append(ai_message)
        for tool_call in ai_message.tool_calls:
            name = tool_call.function.name
            args = json.loads(tool_call.function.arguments)
            result = run_tool_safely(name, args)
            print(f"   🔁 Step {step}: {name}({args}) → {result}")
            messages.append({"role": "tool", "tool_call_id": tool_call.id, "content": result})

    return "⚠️ MAX_STEPS khatam, kaam pura nahi hua"


big_math = "What is 48271 times 9183? Then divide that result by 7."
pens = "A shop sells 37 boxes, each box has 24 pens. 150 pens get damaged. How many good pens are left?"


# ---------- Part A: loop, but no instructions ----------
print("=== Part A: Loop hai, par koi instruction nahi ===")
print("You:", big_math, "(sahi: 63324656.14)")
print("🤖 AI:", run_agent(big_math))


# ---------- Part B: loop + system prompt "har step tool se karo" ----------
step_by_step = (
    "Never do math in your head. Use the calculate tool for EVERY math step, one operation at a time. "
    "After each tool result, if more math is needed, call the tool again with that result. "
    "Only give the final answer when all steps are done."
)

print("\n=== Part B: Loop + 'har step tool se karo' ===")
for question, correct in [(pens, "738"), (big_math, "63324656.14")]:
    print("You:", question, f"(sahi: {correct})")
    print("🤖 AI:", run_agent(question, step_by_step), "\n")
