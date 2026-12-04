# 09 - AI Agents & Harness 🟡

🔗 **Chapter 08 se connection:** Chapter 08 mein tool calling ka flow **fixed** tha: LLM tool maange → Python chalaye → LLM jawab de → khatam (sirf 2 calls). Par asli kaam mein kai steps lagte hain, aur **agla step pichle result pe depend** karta hai. Isi ke liye **agent** chahiye.

```mermaid
flowchart LR
    S1["Step 1<br/>Agent loop<br/>(chained calls)"] -->|"model galat plan bana leta hai"| S2["Step 2<br/>ReAct: pehle socho ⏳"]
    S2 -->|"sirf maths tools hain"| S3["Step 3<br/>Real tools: files ⏳"]
    S3 -->|"khatarnak kaam, context bharna"| S4["Step 4<br/>Harness ⏳"]
```

## 📁 Is chapter ki files
| File | Kya hai |
|---|---|
| [step1_agent_loop.py](step1_agent_loop.py) | `while` jaisa loop jo tab tak tools chalata hai jab tak kaam pura na ho |
| Tools | Naye nahi banaye. Chapter 08 ka [tools.py](../08_tool_calling/tools.py) hi import kiya hai |

---

## Step 1: Agent loop (chained calls) → [step1_agent_loop.py](step1_agent_loop.py)
🔗 **Fixes Chapter 08:** 2-call flow mein tool sirf **ek round** chalta tha. Ab loop lagayenge.

### 🧠 Concept: Parallel vs Chained
| | Parallel (Ch 08 Step 3) | Chained (yahan) |
|---|---|---|
| Kya hai | Ek jawab mein kai tools **ek saath** | Pehle tool ka **result dekh ke** agla tool |
| Example | "Time kya hai **aur** 25 × 4?" | "37 × 24 karo, **phir us result** mein se 150 ghatao" |
| LLM calls | Hamesha 2 | Pata nahi kitne, jab tak kaam pura na ho |
| Loop | `for` (tool_calls pe) | Bahar wala loop (LLM calls pe) |

### 🧠 Concept: Agent = LLM + Tools + Loop
```mermaid
flowchart LR
    Q["❓ Sawal"] --> L["🧠 LLM"]
    L -->|"tool_calls hai"| T["🐍 Tool chalao<br/>result messages mein jodo"]
    T -->|"wapas LLM ke paas"| L
    L -->|"tool_calls nahi"| A["✅ Final jawab"]
```
- Har round mein **poori `messages` list** wapas bhejte hain (Ch 01 ki memory). Isliye LLM ko pichle saare tool results dikhte hain, aur wo unke hisaab se agla step chunta hai.
- **Rukna kab hai?** Jab LLM `tool_calls` nahi bhejta, matlab usne final jawab de diya.
- **`MAX_STEPS`** = safety. Agar model rukta hi nahi, to loop hamesha chalta rahega aur tokens (paise) jalte rahenge.

> 💬 **Hinglish:** Ch 08 wala waiter = ek baar kitchen jaata hai, wapas aake jawab deta hai. Agent waiter = "paneer hai?" poochta hai, jawab sun ke "to paneer tikka banao" bolta hai, phir "bill banao". Jab tak order pura na ho, chakkar lagata rehta hai.

### 🔍 Demo (temperature 0)
**Part A: loop hai, par koi instruction nahi**
```
You: What is 48271 times 9183? Then divide that result by 7.   (sahi: 63324656.14)
   🔁 Step 1: calculate(48271, 9183, multiply) → 443272593.0
   ✅ Step 2: final jawab
🤖 AI: ... 443272593.0 / 7 = 63579585.57 ...     ❌
```
Loop tayyar tha, par model ne **pehla step tool se** kiya aur **doosra step khud andaaze se**. Jawab galat aaya. Loop hone se model use karega, ye zaroori nahi.

**Part B: loop + system prompt "har maths step tool se karo"**
```
You: 37 boxes × 24 pens, 150 damaged. Kitne achhe pens?   (sahi: 738)
   🔁 Step 1: calculate(37, 24, multiply) → 888.0
   🔁 Step 2: calculate(888, 150, subtract) → 738.0      ← Step 1 ka result yahan use hua
   ✅ Step 3: final jawab
🤖 AI: The shop has 738 good pens left.     ✅
```
Ye hai **chained call**: Step 2 ke inputs (`888`) Step 1 ke result se aaye.

### ⚠️ Test mein mili 2 asli problems
**1. Tool sahi, par model ne final jawab mein number galat copy kiya**
```
   🔁 Step 2: calculate(443272593, 7, divide) → 63324656.14285714   ✅ tool sahi
🤖 AI: ... approximately 63,242,561.14     ❌ copy karte waqt digits badal gaye
```
Model text **token by token** likhta hai (Ch 02). Lamba number copy karna bhi uske liye "predict" karna hai. Isliye important apps **tool ka result seedha** user ko dikhate hain, model ke likhe text pe nahi chhodte.

**2. Model ne plan hi galat banaya** (system prompt ke saath bhi)
```
You: 1250 rupees hain, 275 ki 3 books li. Kitne bache?   (sahi: 425)
   🔁 Step 1: calculate(1250, 275, subtract) → 975.0     ← "3 books" bhool gaya
🤖 AI: You have 975.0 rupees left.     ❌
```
Tools sahi chale, par model ne **galat steps** chune. Agent utna hi achha hai jitna uska plan. Iska ek fix: model pehle plan likhe, phir tools chalaye (→ Step 2, ReAct).

### 📝 Code: Ch 08 se kya naya hai
```python
for step in range(1, MAX_STEPS + 1):          # NEW - bahar wala loop
    response = client.chat.completions.create(model=model, messages=messages, tools=tools)
    ai_message = response.choices[0].message

    if not ai_message.tool_calls:              # tool nahi maanga = kaam khatam
        return ai_message.content

    messages.append(ai_message)
    for tool_call in ai_message.tool_calls:    # Ch 08 wala andar ka loop
        ...
        messages.append({"role": "tool", "tool_call_id": tool_call.id, "content": result})
    # loop wapas upar → LLM ko naye results ke saath dobara bulao
```
- Ch 08 mein 1st call aur 2nd call **alag-alag** likhe the. Yahan **ek hi call** loop mein baar-baar chalti hai.
- `range(1, MAX_STEPS + 1)` = 1 se 6 tak. Ye `while True` jaisa hi hai, par ek limit ke saath.
- Tools Ch 08 se import kiye: `sys.path.append(...)` Python ko batata hai ki `tools.py` doosre folder mein bhi dhoondho.

### 🌍 Real world
- **Claude Code, Cursor**: ek kaam ke liye files padhte hain → code likhte hain → tests chalate hain → error dekh ke phir code theek karte hain. Ye sab isi loop mein hota hai, kabhi kabhi 50+ steps.
- **ChatGPT deep research**: search karo → page padho → naya search → ... phir report.
- Har agent product mein **max steps / time / budget ki limit** hoti hai, bilkul humare `MAX_STEPS` jaisi.
- Sach mein jo **"agent ne galti ki"** wali khabarein aati hain, wo aksar Problem 2 jaisi hain: tools sahi the, **plan galat** tha.

### 🧪 Khud try karo
```bash
python 09_ai_agents_and_harness/step1_agent_loop.py
```
- `MAX_STEPS = 1` karke chalao. Kya hota hai?
- Books wala sawal Part B mein daalo aur dekho model galat plan banata hai ya nahi
- Apna 3-step sawal banao: *"(15 × 8) + 40, phir result ko 4 se divide karo"* (sahi: 40)

**Problem 🤔** Model bina soche seedha tool chala deta hai, aur kabhi steps galat chun leta hai (books wala sawal). Agar wo **pehle plan likhe** ("3 × 275 = ?, phir 1250 − usko"), phir tools chalaye, to galti kam hogi. → Step 2 (ReAct)

---

## Step 2: ReAct, pehle socho phir karo ⏳
**Re**ason + **Act**: Think → Act → Observe → repeat. Ch 03 ka chain-of-thought + tools.

## Step 3: Real tools ⏳
Files padhna / likhna. Mini project: agent jo folder ki files padhe aur ek summary file likhe.

## Step 4: Harness ⏳
Model ke around ka poora system: loop, tools, memory, context management, permissions, guardrails.
Model = engine, harness = poori car 🚗. Agents kab fail hote hain (infinite loop, galat tool, context bhar jaana).
