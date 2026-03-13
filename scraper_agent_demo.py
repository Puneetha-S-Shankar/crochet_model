"""
============================================================
SCRAPER AGENT — DEMO VERSION (runs without internet)
============================================================
This uses mock/fake data so you can see the agent loop
working RIGHT NOW on any machine, without needing internet.

Once you understand the loop here, switch to scraper_agent.py
which does real scraping.

Run this with: python scraper_agent_demo.py
(no API key needed for the mock tools, but you DO need
 ANTHROPIC_API_KEY for the Claude calls)
============================================================
"""

import anthropic
import json
import os
from datetime import datetime

client = anthropic.Anthropic()

# ── SAME TOOL DEFINITIONS AS THE REAL VERSION ───────────────
TOOLS = [
    {
        "name": "fetch_pattern_list",
        "description": "Fetches a list of free crochet amigurumi patterns. Returns titles and URLs.",
        "input_schema": {
            "type": "object",
            "properties": {
                "page": {"type": "integer", "description": "Page number, starts at 1", "default": 1}
            },
            "required": []
        }
    },
    {
        "name": "fetch_pattern_detail",
        "description": "Fetches the full crochet pattern from a URL. Returns materials and instructions.",
        "input_schema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "Pattern page URL"},
                "pattern_title": {"type": "string", "description": "Title of the pattern"}
            },
            "required": ["url", "pattern_title"]
        }
    },
    {
        "name": "save_pattern",
        "description": "Saves a scraped pattern to the local dataset as a JSON file.",
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "source_url": {"type": "string"},
                "materials": {"type": "string"},
                "instructions": {"type": "string"},
                "difficulty": {"type": "string", "enum": ["beginner", "intermediate", "advanced"]}
            },
            "required": ["title", "source_url", "instructions"]
        }
    }
]

# ── MOCK DATA ────────────────────────────────────────────────
# Fake but realistic data that mimics what real scraping returns

MOCK_PATTERN_LIST = """
Found 5 patterns on page 1:

1. Baby Bear Amigurumi
   URL: https://www.lovecrafts.com/en-gb/p/baby-bear-amigurumi

2. Tiny Elephant Plushie  
   URL: https://www.lovecrafts.com/en-gb/p/tiny-elephant-plushie

3. Rainbow Unicorn Crochet Doll
   URL: https://www.lovecrafts.com/en-gb/p/rainbow-unicorn-doll

4. Sleepy Owl Amigurumi
   URL: https://www.lovecrafts.com/en-gb/p/sleepy-owl-amigurumi

5. Mini Cactus Set
   URL: https://www.lovecrafts.com/en-gb/p/mini-cactus-set
"""

MOCK_PATTERNS = {
    "baby-bear-amigurumi": """
BABY BEAR AMIGURUMI — Full Pattern

Materials:
- DK weight yarn: brown (50g), cream (10g), black (5g)  
- Crochet hook: 3.5mm
- Fiberfill stuffing
- 2x safety eyes (9mm)
- Yarn needle, stitch markers

Abbreviations:
sc = single crochet | inc = increase (2sc in 1 st) | dec = decrease | 
ch = chain | st = stitch | rnd = round | sl st = slip stitch

HEAD (brown yarn):
Rnd 1: Magic ring, 6sc [6]
Rnd 2: Inc in each st [12]
Rnd 3: *sc, inc* repeat 6x [18]
Rnd 4: *sc 2, inc* repeat 6x [24]
Rnd 5: *sc 3, inc* repeat 6x [30]
Rnd 6-10: sc all around [30]
Rnd 11: *sc 3, dec* repeat 6x [24]
— Insert safety eyes between rnds 7-8, 6 sts apart —
Rnd 12: *sc 2, dec* repeat 6x [18]
Rnd 13: *sc, dec* repeat 6x [12]
Stuff firmly with fiberfill.
Rnd 14: dec 6x [6]. Fasten off, close hole.

EARS (make 2, brown yarn):
Rnd 1: Magic ring, 6sc [6]
Rnd 2: Inc in each st [12]
Rnd 3: sc all around [12]
Fasten off, leave tail for sewing.

SNOUT (cream yarn):
Rnd 1: Magic ring, 6sc [6]
Rnd 2: Inc in each st [12]
Rnd 3: sc all around [12]
Fasten off, leave tail. Embroider nose in black.

BODY (brown yarn):
Rnd 1: Magic ring, 6sc [6]
Rnd 2: Inc in each st [12]
Rnd 3: *sc, inc* repeat 6x [18]
Rnd 4: *sc 2, inc* repeat 6x [24]
Rnd 5-9: sc all around [24]
Rnd 10: *sc 2, dec* repeat 6x [18]
Rnd 11: *sc, dec* repeat 6x [12]
Stuff. Rnd 12: dec 6x [6]. Fasten off.

ARMS (make 2, brown yarn):
Rnd 1: Magic ring, 5sc [5]
Rnd 2: Inc in each st [10]
Rnd 3-7: sc all around [10]
Fasten off, leave tail. Lightly stuff.

LEGS (make 2, brown yarn):
Rnd 1: Magic ring, 6sc [6]
Rnd 2: Inc in each st [12]
Rnd 3-4: sc all around [12]
Rnd 5: *sc, dec* repeat 4x [8]
Rnd 6-9: sc all around [8]
Fasten off, leave tail. Stuff.

ASSEMBLY:
Sew snout to face. Sew ears to top of head.
Attach head to body. Sew arms to upper body sides.
Sew legs to bottom of body. Weave in all ends.
""",
    "tiny-elephant-plushie": """
TINY ELEPHANT PLUSHIE — Full Pattern

Materials:
- Aran weight yarn: grey (60g), pink (10g)
- Crochet hook: 4.5mm  
- Fiberfill stuffing
- 2x safety eyes (8mm)
- Yarn needle

Abbreviations:
sc = single crochet | inc = 2sc in same st | dec = invisible decrease |
MR = magic ring | rnd = round | BLO = back loops only

BODY (grey):
Rnd 1: MR, 6sc [6]
Rnd 2: Inc x6 [12]
Rnd 3: *sc, inc* x6 [18]
Rnd 4: *sc2, inc* x6 [24]
Rnd 5: *sc3, inc* x6 [30]
Rnd 6-12: sc around [30]
Rnd 13: *sc3, dec* x6 [24]
Rnd 14: *sc2, dec* x6 [18]
Insert eyes between rnds 10-11, 5 sts apart.
Rnd 15: *sc, dec* x6 [12]
Stuff firmly.
Rnd 16: dec x6 [6]. Fasten off.

TRUNK (grey):
Ch 10, join to form ring (or work in spiral).
Rnd 1: sc around [10]
Rnd 2-8: sc around [10]
Rnd 9: *sc3, dec* x2 [8]
Rnd 10-12: sc around [8]
Do not stuff. Fasten off, leave tail.

EARS (make 2):
OUTER EAR (grey):
Rnd 1: MR, 6sc [6]
Rnd 2: Inc x6 [12]
Rnd 3: *sc, inc* x6 [18]
Rnd 4-5: sc around [18]
INNER EAR (pink): Repeat rnds 1-3 only [18]
Sew inner to outer, leave base open for sewing to head.

LEGS (make 4, grey):
Rnd 1: MR, 6sc [6]
Rnd 2: Inc x6 [12]
Rnd 3-4: sc around [12]
Rnd 5: *sc2, dec* x3 [9]
Rnd 6-8: sc around [9]
Stuff lightly. Fasten off.

TAIL (grey):
Ch 8, sc back along chain. Fasten off.

ASSEMBLY:
Sew trunk to front of face. Sew ears to sides of head.
Attach 4 legs to body underside. Sew tail to back.
""",
    "sleepy-owl-amigurumi": """
SLEEPY OWL AMIGURUMI — Full Pattern

Materials:
- Sport weight yarn: brown (40g), cream (15g), orange (5g), white (5g)
- Crochet hook: 3mm
- Fiberfill stuffing
- Black embroidery thread for closed eyes
- Yarn needle

BODY (brown):
Rnd 1: MR, 7sc [7]
Rnd 2: Inc x7 [14]
Rnd 3: *sc, inc* x7 [21]
Rnd 4: *sc2, inc* x7 [28]
Rnd 5-11: sc around [28]
Rnd 12: *sc2, dec* x7 [21]
Rnd 13: *sc, dec* x7 [14]
Stuff. Rnd 14: dec x7 [7]. Fasten off.

EYE PATCHES (make 2, cream):
Rnd 1: MR, 6sc [6]
Rnd 2: Inc x6 [12]
Rnd 3: *sc, inc* x6 [18]
Fasten off, embroider closed eyes with black thread (curved line).

BEAK (orange):
Rnd 1: MR, 4sc [4]
Rnd 2: *sc, inc* x2 [6]
Fasten off. Don't stuff.

WINGS (make 2, brown):
Rnd 1: MR, 5sc [5]
Rnd 2: Inc x5 [10]
Rnd 3: *sc, inc* x5 [15]
Rnd 4-6: sc around [15]
Fold flat. Fasten off, leave tail.

EARS/TUFTS (make 2, brown):
Ch 4. Sc in 2nd ch from hook, sc, sl st. 
Fasten off, leave tail.

FEET (make 2, orange):
Ch 8. In 2nd ch from hook: sc, sc, sl st (toe 1).
Go back to base, ch 4, sc, sc, sl st (toe 2).
Go back to base, ch 4, sc, sc, sl st (toe 3).
Fasten off.

ASSEMBLY:
Sew eye patches to front of body. Position beak between eyes.
Sew ear tufts to top of head. Attach wings to sides.
Sew feet to bottom. Weave in ends.
"""
}

# ── MOCK TOOL IMPLEMENTATIONS ────────────────────────────────

def fetch_pattern_list(page: int = 1) -> str:
    print(f"\n  🔍 [MOCK TOOL] fetch_pattern_list(page={page})")
    result = MOCK_PATTERN_LIST if page == 1 else "No more patterns on this page."
    print(f"  ✅ Returning {len(MOCK_PATTERN_LIST.splitlines())} lines of data")
    return result


def fetch_pattern_detail(url: str, pattern_title: str) -> str:
    print(f"\n  📄 [MOCK TOOL] fetch_pattern_detail('{pattern_title}')")

    # Match URL to mock data
    key = url.split("/")[-1]
    if key in MOCK_PATTERNS:
        content = MOCK_PATTERNS[key]
        print(f"  ✅ Found mock pattern ({len(content)} chars)")
        return f"Pattern content for '{pattern_title}':\n{content}"
    else:
        print(f"  ⚠️  No mock data for key '{key}', returning generic message")
        return f"Could not retrieve detailed pattern for '{pattern_title}'. Pattern may require purchase."


def save_pattern(title, source_url, instructions, materials="", difficulty="intermediate"):
    print(f"\n  💾 [MOCK TOOL] save_pattern('{title}')")
    os.makedirs("dataset", exist_ok=True)

    safe_title = "".join(c if c.isalnum() or c in " -_" else "" for c in title)
    safe_title = safe_title.strip().replace(" ", "_").lower()
    filename = f"dataset/{safe_title}.json"

    data = {
        "title": title,
        "source_url": source_url,
        "difficulty": difficulty,
        "materials": materials,
        "instructions": instructions,
        "scraped_at": datetime.now().isoformat()
    }

    with open(filename, "w") as f:
        json.dump(data, f, indent=2)

    print(f"  ✅ Saved → {filename}")
    return f"Successfully saved '{title}' to {filename}"


# ── TOOL ROUTER ──────────────────────────────────────────────

def execute_tool(tool_name: str, tool_input: dict) -> str:
    if tool_name == "fetch_pattern_list":
        return fetch_pattern_list(tool_input.get("page", 1))
    elif tool_name == "fetch_pattern_detail":
        return fetch_pattern_detail(tool_input["url"], tool_input["pattern_title"])
    elif tool_name == "save_pattern":
        return save_pattern(
            title=tool_input["title"],
            source_url=tool_input["source_url"],
            instructions=tool_input["instructions"],
            materials=tool_input.get("materials", ""),
            difficulty=tool_input.get("difficulty", "intermediate")
        )
    return f"Unknown tool: {tool_name}"


# ── THE AGENT LOOP ───────────────────────────────────────────
# Identical to scraper_agent.py — this is what you're learning

def run_agent(goal: str):
    print("\n" + "="*60)
    print("🤖  SCRAPER AGENT DEMO (mock data)")
    print("="*60)
    print(f"Goal: {goal}\n")

    messages = [{"role": "user", "content": goal}]
    step = 0

    while step < 15:
        step += 1
        print(f"\n{'─'*40}")
        print(f"STEP {step} — sending to Claude...")

        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=2048,
            tools=TOOLS,
            system="""You are a crochet pattern scraper agent using mock data.
Fetch the pattern list, then get details for 2-3 patterns, then save them.
Be concise and efficient. Work through one pattern at a time.""",
            messages=messages
        )

        print(f"Stop reason: {response.stop_reason}")

        # ── Done ──
        if response.stop_reason == "end_turn":
            final = "".join(b.text for b in response.content if hasattr(b, "text"))
            print("\n" + "="*60)
            print("✅ AGENT DONE")
            print("="*60)
            print(final)

            files = os.listdir("dataset") if os.path.exists("dataset") else []
            print(f"\n📁 Saved {len(files)} pattern file(s): {files}")
            return

        # ── Tool use ──
        elif response.stop_reason == "tool_use":
            messages.append({"role": "assistant", "content": response.content})

            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    print(f"\n🔧 Tool call: {block.name}")
                    print(f"   Args: {json.dumps(block.input, indent=2)}")
                    result = execute_tool(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result
                    })

            messages.append({"role": "user", "content": tool_results})


if __name__ == "__main__":
    run_agent(
        "Scrape 3 amigurumi crochet patterns. "
        "First get the list, then fetch details for the bear, elephant, and owl patterns, "
        "then save each one. Summarize what you collected at the end."
    )
