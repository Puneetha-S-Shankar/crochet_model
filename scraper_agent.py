"""
============================================================
CROCHET PATTERN SCRAPER AGENT
============================================================
This is a real AI agent built with raw Anthropic API calls.
No frameworks. Just the agent loop in its purest form.

WHAT THIS TEACHES YOU:
- How the agent loop (while loop) actually works
- How tools are defined and given to Claude
- How Claude decides which tool to call
- How tool results get fed back to Claude
- How Claude knows when it's "done"

TARGET SITE: www.lovecrafts.com (free crochet patterns)

HOW TO RUN:
1. pip install anthropic requests beautifulsoup4
2. Set your API key: export ANTHROPIC_API_KEY=your_key_here
3. python scraper_agent.py

============================================================
"""

import anthropic
import requests
import json
import os
import time
from bs4 import BeautifulSoup
from datetime import datetime

# ============================================================
# STEP 1: SET UP THE CLIENT
# ============================================================
# The Anthropic client is what lets us talk to Claude.
# It automatically reads ANTHROPIC_API_KEY from your environment.

client = anthropic.Anthropic()

# ============================================================
# STEP 2: DEFINE THE TOOLS
# ============================================================
# Tools are how Claude interacts with the world.
# We define them as JSON schemas — Claude reads these and
# decides which one to call and with what arguments.
#
# Think of tools like job descriptions you give to an employee.
# "Here's what you can do. Here's what each thing needs as input."

TOOLS = [
    {
        "name": "fetch_pattern_list",
        "description": """
            Fetches a list of free crochet amigurumi patterns from LoveCrafts.
            Returns a list of pattern titles, URLs, and brief descriptions.
            Use this first to discover what patterns are available.
            Returns up to 10 patterns per page.
        """,
        "input_schema": {
            "type": "object",
            "properties": {
                "page": {
                    "type": "integer",
                    "description": "Which page of results to fetch. Starts at 1.",
                    "default": 1
                }
            },
            "required": []
        }
    },
    {
        "name": "fetch_pattern_detail",
        "description": """
            Fetches the full crochet pattern from a specific pattern page URL.
            Returns the complete pattern text including materials, abbreviations,
            and round-by-round instructions.
            Use this after getting a URL from fetch_pattern_list.
        """,
        "input_schema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "The full URL of the pattern page to fetch."
                },
                "pattern_title": {
                    "type": "string",
                    "description": "The title of the pattern (for logging purposes)."
                }
            },
            "required": ["url", "pattern_title"]
        }
    },
    {
        "name": "save_pattern",
        "description": """
            Saves a scraped crochet pattern to the local dataset.
            Call this after you have successfully extracted a complete pattern.
            The pattern should include: title, source_url, materials, and instructions.
        """,
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "description": "The name of the crochet pattern."
                },
                "source_url": {
                    "type": "string",
                    "description": "Where this pattern was found."
                },
                "materials": {
                    "type": "string",
                    "description": "The materials/yarn/hook requirements listed in the pattern."
                },
                "instructions": {
                    "type": "string",
                    "description": "The full round-by-round crochet instructions."
                },
                "difficulty": {
                    "type": "string",
                    "description": "Estimated difficulty: beginner, intermediate, or advanced.",
                    "enum": ["beginner", "intermediate", "advanced"]
                }
            },
            "required": ["title", "source_url", "instructions"]
        }
    }
]


# ============================================================
# STEP 3: IMPLEMENT THE TOOLS
# ============================================================
# These are the actual Python functions that do the real work.
# When Claude decides to call a tool, we run the matching function
# and return the result back to Claude.

def fetch_pattern_list(page: int = 1) -> str:
    """
    Scrapes the LoveCrafts amigurumi listing page.
    Returns pattern titles + URLs as a formatted string.
    """
    print(f"\n  🔍 [TOOL] Fetching pattern list (page {page})...")

    url = f"https://www.lovecrafts.com/en-gb/l/crochet-patterns?filter_tags=amigurumi&filter_free=true&page={page}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    try:
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")

        patterns = []

        # LoveCrafts uses product cards — find them
        # (Selectors may need updating if LoveCrafts redesigns their site)
        cards = soup.select(".product-listing-item, [data-testid='product-card'], .plp-item")

        if not cards:
            # Fallback: try finding any links with pattern-like URLs
            links = soup.find_all("a", href=True)
            for link in links:
                href = link.get("href", "")
                if "/p/" in href and "crochet" in href.lower():
                    title = link.get_text(strip=True)
                    if title and len(title) > 5:
                        full_url = f"https://www.lovecrafts.com{href}" if href.startswith("/") else href
                        patterns.append({"title": title, "url": full_url})

        else:
            for card in cards[:10]:
                title_el = card.select_one("h2, h3, .product-title, [data-testid='product-name']")
                link_el = card.select_one("a")
                title = title_el.get_text(strip=True) if title_el else "Unknown"
                href = link_el.get("href", "") if link_el else ""
                full_url = f"https://www.lovecrafts.com{href}" if href.startswith("/") else href
                if title and full_url:
                    patterns.append({"title": title, "url": full_url})

        if not patterns:
            return "No patterns found on this page. The page structure may have changed, or there are no free amigurumi patterns listed."

        result = f"Found {len(patterns)} patterns on page {page}:\n\n"
        for i, p in enumerate(patterns, 1):
            result += f"{i}. {p['title']}\n   URL: {p['url']}\n\n"

        print(f"  ✅ Found {len(patterns)} patterns")
        return result

    except requests.RequestException as e:
        error_msg = f"Failed to fetch pattern list: {str(e)}"
        print(f"  ❌ {error_msg}")
        return error_msg


def fetch_pattern_detail(url: str, pattern_title: str) -> str:
    """
    Scrapes a full pattern page and extracts the crochet instructions.
    """
    print(f"\n  📄 [TOOL] Fetching pattern: {pattern_title}")
    print(f"         URL: {url}")

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }

    try:
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")

        # Remove script and style tags (they're noise)
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()

        # Try to find the pattern content specifically
        # LoveCrafts puts pattern text in specific containers
        pattern_content = ""

        # Strategy 1: Look for a dedicated pattern/description section
        selectors = [
            ".pattern-content",
            ".product-description",
            "[data-testid='pattern-content']",
            ".pdp-description",
            "article",
            ".description"
        ]
        for selector in selectors:
            el = soup.select_one(selector)
            if el:
                pattern_content = el.get_text(separator="\n", strip=True)
                break

        # Strategy 2: Fallback — grab main content area
        if not pattern_content or len(pattern_content) < 100:
            main = soup.select_one("main") or soup.select_one(".main-content") or soup.body
            if main:
                pattern_content = main.get_text(separator="\n", strip=True)

        # Clean up excessive whitespace
        lines = [line.strip() for line in pattern_content.split("\n") if line.strip()]
        pattern_content = "\n".join(lines)

        # Truncate if too long (we only need the pattern, not the whole page)
        if len(pattern_content) > 4000:
            pattern_content = pattern_content[:4000] + "\n\n[...content truncated for brevity...]"

        print(f"  ✅ Extracted {len(pattern_content)} characters")
        return f"Pattern content for '{pattern_title}':\n\n{pattern_content}"

    except requests.RequestException as e:
        error_msg = f"Failed to fetch pattern detail: {str(e)}"
        print(f"  ❌ {error_msg}")
        return error_msg


def save_pattern(
    title: str,
    source_url: str,
    instructions: str,
    materials: str = "",
    difficulty: str = "intermediate"
) -> str:
    """
    Saves a pattern as a JSON file in the 'dataset' folder.
    Each pattern gets its own file: dataset/pattern_title.json
    """
    print(f"\n  💾 [TOOL] Saving pattern: {title}")

    # Create dataset directory if it doesn't exist
    os.makedirs("dataset", exist_ok=True)

    # Create a safe filename from the title
    safe_title = "".join(c if c.isalnum() or c in " -_" else "" for c in title)
    safe_title = safe_title.strip().replace(" ", "_").lower()
    filename = f"dataset/{safe_title}.json"

    pattern_data = {
        "title": title,
        "source_url": source_url,
        "difficulty": difficulty,
        "materials": materials,
        "instructions": instructions,
        "scraped_at": datetime.now().isoformat(),
        "schema_version": "1.0"
    }

    with open(filename, "w", encoding="utf-8") as f:
        json.dump(pattern_data, f, indent=2, ensure_ascii=False)

    print(f"  ✅ Saved to {filename}")
    return f"Successfully saved pattern '{title}' to {filename}"


# ============================================================
# STEP 4: THE TOOL ROUTER
# ============================================================
# When Claude says "call tool X with these arguments",
# this function figures out which Python function to run.
# It's just a dispatcher — a glorified if/elif chain.

def execute_tool(tool_name: str, tool_input: dict) -> str:
    """
    Routes tool calls from Claude to the right Python function.
    Returns the result as a string to send back to Claude.
    """
    if tool_name == "fetch_pattern_list":
        return fetch_pattern_list(
            page=tool_input.get("page", 1)
        )

    elif tool_name == "fetch_pattern_detail":
        return fetch_pattern_detail(
            url=tool_input["url"],
            pattern_title=tool_input["pattern_title"]
        )

    elif tool_name == "save_pattern":
        return save_pattern(
            title=tool_input["title"],
            source_url=tool_input["source_url"],
            instructions=tool_input["instructions"],
            materials=tool_input.get("materials", ""),
            difficulty=tool_input.get("difficulty", "intermediate")
        )

    else:
        return f"Unknown tool: {tool_name}"


# ============================================================
# STEP 5: THE AGENT LOOP
# ============================================================
# This is the heart of everything.
# Read this carefully — this IS what an agent is.
#
# The loop:
# 1. Send goal + tools to Claude
# 2. Claude responds with either:
#    a) "end_turn" → Claude is done, print response and stop
#    b) "tool_use" → Claude wants to call a tool
# 3. If tool_use: run the tool, send result back to Claude
# 4. Go to step 2
#
# That's it. That's an agent.

def run_scraper_agent(goal: str, max_steps: int = 20):
    """
    Runs the scraper agent with a given goal.

    Args:
        goal: What you want the agent to accomplish
        max_steps: Safety limit — stops after this many tool calls
    """

    print("\n" + "="*60)
    print("🤖 SCRAPER AGENT STARTING")
    print("="*60)
    print(f"Goal: {goal}")
    print("="*60 + "\n")

    # The message history — this is Claude's "memory" for this session.
    # Every tool call and result gets added here so Claude knows
    # what it has already done.
    messages = [
        {"role": "user", "content": goal}
    ]

    step = 0

    # THE AGENT LOOP
    while step < max_steps:
        step += 1
        print(f"\n--- Step {step} ---")
        print("🧠 Claude is thinking...")

        # Call Claude with the current message history + tool definitions
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=4096,
            tools=TOOLS,
            system="""You are a crochet pattern scraper agent. Your job is to find and save 
free amigurumi crochet patterns from LoveCrafts.

Your workflow:
1. First call fetch_pattern_list to see what patterns are available
2. Pick 2-3 interesting patterns from the list
3. Call fetch_pattern_detail for each pattern URL  
4. Extract the materials and instructions from the content
5. Call save_pattern to save each one to the dataset
6. When done, summarize what you collected

Be methodical. Work through one pattern at a time.
If a page fetch fails or returns no content, move on to the next pattern.
Always save what you find, even if the pattern seems incomplete.""",
            messages=messages
        )

        print(f"🛑 Stop reason: {response.stop_reason}")

        # ── CASE 1: Claude is done ──────────────────────────────
        if response.stop_reason == "end_turn":
            # Extract the final text response from Claude
            final_text = ""
            for block in response.content:
                if hasattr(block, "text"):
                    final_text += block.text

            print("\n" + "="*60)
            print("✅ AGENT FINISHED")
            print("="*60)
            print(final_text)
            print("="*60)

            # Check what was saved
            if os.path.exists("dataset"):
                files = os.listdir("dataset")
                print(f"\n📁 Dataset now contains {len(files)} pattern(s):")
                for f in files:
                    print(f"   - {f}")

            return final_text

        # ── CASE 2: Claude wants to use a tool ─────────────────
        elif response.stop_reason == "tool_use":

            # Add Claude's response to the message history
            # (Important: Claude's tool_use request must be in history
            #  before we add the tool result)
            messages.append({
                "role": "assistant",
                "content": response.content
            })

            # Claude may want to call multiple tools in one step
            # Process all of them
            tool_results = []

            for block in response.content:
                if block.type == "tool_use":
                    print(f"\n🔧 Claude calls: {block.name}")
                    print(f"   With args: {json.dumps(block.input, indent=2)}")

                    # ← THIS IS WHERE THE ACTUAL WORK HAPPENS
                    result = execute_tool(block.name, block.input)

                    print(f"\n📤 Result preview: {result[:200]}...")

                    # Package the result in the format Claude expects
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,  # Must match Claude's request ID
                        "content": result
                    })

                    # Small delay to be polite to the server
                    time.sleep(1)

            # Feed ALL tool results back to Claude in one message
            # Claude will then decide what to do next
            messages.append({
                "role": "user",
                "content": tool_results
            })

        # ── CASE 3: Something unexpected ───────────────────────
        else:
            print(f"⚠️  Unexpected stop reason: {response.stop_reason}")
            break

    print(f"\n⚠️  Reached maximum steps ({max_steps}). Stopping.")


# ============================================================
# STEP 6: RUN THE AGENT
# ============================================================

if __name__ == "__main__":

    # This is the goal we give to our agent.
    # Notice it's a HIGH-LEVEL goal, not step-by-step instructions.
    # The agent figures out the steps itself.
    goal = """
    Please scrape 3 free amigurumi crochet patterns from LoveCrafts.
    
    For each pattern:
    1. Get the pattern list first to find available patterns
    2. Fetch the detail page for each pattern  
    3. Extract the materials and crochet instructions
    4. Save it to the dataset
    
    After saving all patterns, give me a summary of what you collected
    including the pattern names and difficulty levels.
    """

    run_scraper_agent(goal)
