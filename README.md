# Crochet Pattern Scraper Agent

A real AI agent built with **raw Anthropic API calls** — no LangChain, no CrewAI, no frameworks.
This is how you learn what agents *actually* are.

---

## What You'll Learn

By reading and running this code you'll understand:

- What an **agent loop** is (it's a while loop)
- How **tools** are defined and given to Claude
- How Claude **decides** which tool to call
- How **tool results** get fed back to Claude
- How Claude knows when it's **done**

---

## Files

| File | What it does |
|------|-------------|
| `scraper_agent.py` | The real agent — scrapes LoveCrafts.com |
| `scraper_agent_demo.py` | Demo version with mock data — run this first |

---

## Setup

```bash
# 1. Install dependencies
pip install anthropic requests beautifulsoup4

# 2. Set your API key
export ANTHROPIC_API_KEY=your_key_here   # Mac/Linux
set ANTHROPIC_API_KEY=your_key_here      # Windows

# 3. Run the demo first (no internet needed)
python scraper_agent_demo.py

# 4. Then run the real scraper
python scraper_agent.py
```

---

## The Agent Loop (the most important thing)

```
You give Claude a GOAL (not instructions)
         ↓
Claude thinks: "what tool should I use?"
         ↓
Claude calls a tool (fetch_pattern_list)
         ↓
You run the tool and get results
         ↓
You send results back to Claude
         ↓
Claude thinks: "what should I do next?"
         ↓
... repeat until Claude says it's done ...
         ↓
Claude says "end_turn" → agent stops
```

In code (from scraper_agent.py):
```python
while step < max_steps:
    response = client.messages.create(model=..., tools=TOOLS, messages=messages)
    
    if response.stop_reason == "end_turn":
        break  # Claude is done
    
    elif response.stop_reason == "tool_use":
        result = execute_tool(...)         # run the tool
        messages.append(result)            # feed result back
        # loop continues → Claude decides next step
```

That is the entire concept of an agent.

---

## What Gets Saved

Each scraped pattern is saved as a JSON file in `dataset/`:

```json
{
  "title": "Baby Bear Amigurumi",
  "source_url": "https://www.lovecrafts.com/...",
  "difficulty": "beginner",
  "materials": "DK weight yarn: brown (50g)...",
  "instructions": "HEAD:\nRnd 1: Magic ring, 6sc [6]\n...",
  "scraped_at": "2026-03-13T10:30:00"
}
```

This is the dataset that will later train your crochet pattern generator.

---

## Next Steps After This

1. **Add the Cleaner Agent** — takes raw scraped text, normalizes it into consistent format
2. **Add the Validator Agent** — checks the math (if rnd 1 = 6 sts and rnd 2 = inc x6, result should be 12)
3. **Add the Image Agent** — downloads the finished object photo to pair with each pattern
4. **Wire with LangGraph** — connect all agents into a proper pipeline

---

## Troubleshooting

**"No patterns found"** → LoveCrafts may have changed their HTML structure. Update the CSS selectors in `fetch_pattern_list()`.

**"403 Forbidden"** → Add a delay between requests (`time.sleep(2)`) and make sure the User-Agent header is set.

**"API key not found"** → Make sure `ANTHROPIC_API_KEY` is set in your environment before running.
