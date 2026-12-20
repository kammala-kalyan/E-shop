# E-Shop: product content that can't make things up

An e-commerce demo where AI agents write each product page from the merchant's JSON, and every claim is checked against that JSON before it is published. Anything the data doesn't prove is sent back and rewritten.

**Live demo:** https://e-shop-agents.vercel.app (the free server sleeps when unused, so the first load can take about a minute)

**Result on 30 products:** sentences with made-up content fell from **60%** (single prompt) to **2.4%** (agents), with all key facts still included. [See how it was measured](#evaluation).

## How it works

Open [architecture.html](frontend/public/architecture.html) for the full diagram.

1. **Read, filter and validate.** Any category works. Only category, name, brand and cost are required, and every other field becomes a product detail. Text that looks like a prompt injection is removed and logged, and Pydantic reports exactly what to fix.
2. **Plan.** A planner agent assigns facts to sections, and names the item in everyday words. Code uses that word to see that a department such as "Clothing" can't stand for a jacket in a sentence. Nothing the planner returns is shown, so it can't introduce a claim.
3. **Write.** The SEO writer runs first. Once its text is verified, the title, bullets and description writers run in parallel. They write `{{product.ram}}`, never "8 GB", and code fills in the value. The admin can ask for any tone.
4. **Check with code.** Placeholders, typed numbers, risky words without proof, format, and whether every key fact is used.
5. **Check with an LLM judge.** A different model labels each claim and must name the field that proves it. Code confirms that the field exists.
6. **Repair.** Only the failed section is rewritten, with its mistakes in the prompt. Missing facts go back to the planner.
7. **Publish.** This is automatic when every claim is proven. After 4 failed rewrites, the graph pauses for a human.

The product chatbot is not RAG: the product is already known and its data fits in the prompt, so it is fetched by ID. It declines when the data has no answer.

## Evaluation

### Single prompt vs agents
30 made-up products (phones and washing machines), same writer model (`gemini-3.5-flash-lite`), friendly tone. The single prompt was also told to use only the data. Other categories and tones use the same workflow, but they aren't part of this measurement.

| | Single prompt | Agents |
|---|---|---|
| Sentences with made-up content | 59.8% (192 of 321) | **2.4% (6 of 252)** |
| Key facts included | 100% | 100% |
| Published without human review | no checks | 30 of 30 |
| Median time per product | 1.4 s | 14.5 s |
| LLM calls per product | 1 | 10.2 |
| Tokens per product | 476 | 8,081 |

The agents cost about 17 times more tokens. That is the price of checking.

How to read these numbers:
- Sentences were checked by `gemini-helium`, which neither system uses. It saw both systems' sentences shuffled and unlabelled.
- "Made-up" is strict. Praise and implied benefits count ("a reliable battery to get you through the day"), not only wrong specs. The agents are told this rule in detail, while the single prompt is only told not to make anything up.
- These are automatic labels. `backend/eval/results/label_sheet.csv` is a blind sheet for checking them by hand.

### Can the judge be trusted?
Tested on 100 short claims and 40 harder sentences that hide a small made-up part inside a true statement, all with known answers.

| Checker | Short: caught | Short: wrongly rejected | Hard: caught | Hard: wrongly rejected |
|---|---|---|---|---|
| `gemini-3.1-flash-lite` (used) | 100% | 0% | 95% | 0% |
| `nli-deberta-v3-small` | 96% | 24% | 100% | 40% |

The NLI model catches false claims but rejects too many true ones, which would cause endless rewrites.

## Tech stack

| Part | Choice | Why |
|---|---|---|
| Workflow | LangGraph | Loops, parallel writers, checkpoints, and pausing for a human |
| LLM | Gemini | Structured JSON output, with fallback models when one is overloaded |
| Backend | FastAPI, Pydantic | Typed validation with clear field errors |
| Database, login | Firebase | One document per product, and live progress in the admin portal |
| Frontend | Next.js | Server-rendered pages, so the generated SEO text is used |

## Run it locally

You need Python 3.12, Node 20+, Java 21+ (for the Firebase emulators) and a [Gemini API key](https://aistudio.google.com/apikey).

```bash
# 1. Firebase emulators (leave running)
npx firebase-tools@15.0.0 emulators:start --project demo-pcg --only auth,firestore

# 2. Backend
cd backend
python -m venv .venv
.venv\Scripts\activate            # Mac or Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
copy .env.example .env            # add your Gemini key and uncomment the emulator lines
python make_admin.py you@example.com
uvicorn app.main:app --port 8000

# 3. Frontend
cd frontend
npm install
copy .env.example .env.local      # set NEXT_PUBLIC_USE_EMULATORS=true and the project ID to demo-pcg
npm run dev
```

Open http://localhost:3000/admin, sign in, and paste a file from `backend/samples`. The emulators forget everything when they stop.

```bash
cd backend
pytest                                      # no API key or network needed
python -m eval.run_judge gemini-3.1-flash-lite
python -m eval.run_content generate 30      # then audit, sheet, summary
```

## Known limits
- It trusts the merchant's data. If the JSON is wrong, the page is wrong.
- The judge misses a few claims, such as "includes a child lock for safety".
- The injection filter uses patterns, so new wording can get past it. The judge is the second line of defence, and merchant notes are never used as proof.
- Jobs run inside the API process. A queue with separate workers would be the next step for higher load.
