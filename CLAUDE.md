# Kepler - TUI Article Probe

**Version:** 0.1.0  
**Target Platform:** Python 3.10+  
**Primary Dependencies:** Textual (TUI), Official API SDKs (Anthropic, OpenAI, Google, xAI)

---

## Executive Summary

Kepler is a terminal-based article discovery and reading application that uses multiple AI agents to curate personalized long-form content. The system orchestrates three "scout" agents (X/Twitter via xAI, OpenAI Deep Research, Gemini Deep Research) that search for high-quality articles, then uses a curator agent to synthesize their findings into a top 10 personalized reading list. All content is presented in a distraction-free, keyboard-driven terminal interface optimized for morning coffee reading rituals.

**Core Value Proposition:** AI-curated "front page of the internet" for deep reading, with maximum user control through prompt engineering.

---

## Product Philosophy

### Design Principles

1. **Prompt Engineering as Killer Feature**: All agent behavior is controlled through user-editable markdown templates. Users have complete control over discovery logic.

2. **Discovery Over Archival**: Kepler focuses on finding and triaging new content, not managing a research library. The saved articles feature is a safety net, not the primary workflow.

3. **File-First Architecture**: Everything is editable as Markdown or JSON. No databases. Users can directly edit configuration files to change behavior.

4. **Terminal-Native Experience**: The TUI is the primary reading interface, not just a preview tool. Browser is an escape hatch for complex/paywalled content.

5. **Production-Ready Defaults**: Ships with well-crafted prompts that work immediately, using the reference user (AI/defence/economics/Claude Code interests) as the example.

### User Mental Model

```
Morning Ritual:
1. Open Kepler → See 10 curated articles
2. Arrow through list → Read in terminal
3. Save gems, dismiss noise
4. Open complex articles in browser
5. Close Kepler until next discovery run
```

---

## Technical Architecture

### System Overview

```
┌─────────────────────────────────────────────────────────────┐
│                         User (TUI)                          │
└─────────────────────────────────────────────────────────────┘
                              ↕
┌─────────────────────────────────────────────────────────────┐
│                    Application Layer                        │
│  - TUI (Textual)                                           │
│  - State Management                                         │
│  - File I/O                                                 │
│  - Scheduling                                               │
└─────────────────────────────────────────────────────────────┘
                              ↕
┌─────────────────────────────────────────────────────────────┐
│                      Agent Layer                            │
│                                                             │
│  ┌─────────────┐                                           │
│  │Orchestrator │ → Reads Preferences.md                    │
│  │   Agent     │ → Generates 3 scout prompts               │
│  └─────────────┘                                           │
│         ↓                                                   │
│  ┌──────────────────────────────────────────┐             │
│  │         Scout Agents (Parallel)          │             │
│  │  - X Scout (xAI API)                     │             │
│  │  - OpenAI Deep Research                  │             │
│  │  - Gemini Deep Research                  │             │
│  │  Each returns: 30 ranked articles        │             │
│  └──────────────────────────────────────────┘             │
│         ↓                                                   │
│  ┌─────────────┐                                           │
│  │  Curator    │ → Receives all scout outputs              │
│  │   Agent     │ → Produces final top 10                   │
│  └─────────────┘                                           │
└─────────────────────────────────────────────────────────────┘
                              ↕
┌─────────────────────────────────────────────────────────────┐
│                    External Services                        │
│  - Anthropic API (orchestrator, curator)                   │
│  - OpenAI API (deep research scout)                        │
│  - Google API (Gemini deep research scout)                 │
│  - xAI API (X/Twitter scout)                               │
│  - Web scraping (article extraction)                       │
└─────────────────────────────────────────────────────────────┘
```

### Technology Stack

**Core Framework:**
- Python 3.10+
- Textual (TUI framework, built on Rich)

**API Clients:**
- `anthropic` (official Anthropic SDK)
- `openai` (official OpenAI SDK)
- `google-generativeai` (official Google SDK)
- xAI SDK (official when available, or REST API)

**Article Extraction:**
- Implementation choice left to dev team
- Suggested: `readability-lxml`, `newspaper3k`, or `trafilatura`
- Must convert HTML → clean markdown

**Configuration:**
- Environment variables (.env) for API keys
- JSON for structured config
- Markdown for templates and preferences

---

## File Structure

```
~/.kepler/
├── .env                          # API keys (not committed to git)
├── Preferences.md                # User's master preferences
├── SavedArticles.md              # Chronological save history
├── schedule.json                 # Scheduled run configuration
│
├── templates/
│   ├── orchestrator.md           # System prompt for orchestrator agent
│   └── curator.md                # System prompt for curator agent
│
├── scouts/
│   ├── x-scout/
│   │   ├── template.md           # X/Twitter search strategy
│   │   └── config.json           # Blacklist, timeout, max_items
│   ├── deepresearch-openai/
│   │   ├── template.md           # OpenAI deep research strategy
│   │   └── config.json           # Configuration
│   └── deepresearch-gemini/
│       ├── template.md           # Gemini deep research strategy
│       └── config.json           # Configuration
│
└── runs/                         # Rolling 30-day history
    └── 2026-01-05T17-31-00Z/     # ISO 8601 timestamp
        ├── orchestrator-output.json  # Generated prompts
        ├── scout-x.json              # X scout results (30 ranked)
        ├── scout-openai.json         # OpenAI results (30 ranked)
        ├── scout-gemini.json         # Gemini results (30 ranked)
        ├── curator-shortlist.json    # Final top 10
        ├── state.json                # Per-run UI state
        └── cache/
            ├── article-1.md          # Extracted content
            ├── article-2.md
            └── ...
```

### File Lifecycle

**Persistent Files:**
- `Preferences.md` - User edits, grows via "see less" feedback
- `SavedArticles.md` - Append-only, grows indefinitely
- `schedule.json` - User edits for scheduling
- All templates - User edits to control agent behavior

**Ephemeral Files:**
- `runs/*` - Auto-pruned after 30 days
- `cache/*` - Tied to run lifecycle, deleted with old runs
- `state.json` - Per-run, deleted with old runs

---

## Agent System

### 1. Orchestrator Agent

**Purpose:** Generate prompts for scout agents based on user preferences.

**Input:**
- `Preferences.md` (user's topics, style, deprioritizations)
- All scout templates from `scouts/*/template.md`
- Optional: custom user prompt from `:run` command

**Output:** JSON with three ready-to-execute prompts

```json
{
  "run_id": "2026-01-05T17-31-00Z",
  "time_window": "7d",
  "custom_prompt": "its the weekend, focus on deep dives...",
  "prompts": {
    "x_scout": "Search X for posts sharing long-form articles about...",
    "deepresearch_openai": "Conduct deep research to find...",
    "deepresearch_gemini": "Search for high-quality articles about..."
  }
}
```

**System Prompt Location:** `templates/orchestrator.md`

**Key Requirements:**
1. Generate prompts that blend user preferences with scout templates
2. Ensure each scout uses its unique strengths (X for social proof, deep research for comprehensive coverage)
3. Include all user topics, deprioritizations, and quality indicators
4. If custom prompt provided, adapt time window and emphasis accordingly
5. Keep prompts specific and actionable

**Execution:**
- API: Anthropic Claude (Sonnet 4.5)
- Model: `claude-sonnet-4-20250514`
- Timeout: 60 seconds (lightweight task)

### 2. Scout Agents

**Purpose:** Search for articles using different sources/strategies.

**Configuration per scout:**
```json
// scouts/x-scout/config.json
{
  "blacklisted_domains": ["reddit.com", "medium.com"],
  "max_items": 30,
  "timeout_seconds": 2700  // 45 minutes
}
```

**Input:**
- Prompt generated by orchestrator
- Scout configuration (blacklist, limits)

**Output:** Ranked shortlist (up to 30 articles)

```json
{
  "run_id": "2026-01-05T17-31-00Z",
  "agent": "scout-x",
  "window": "7d",
  "generated_at": "2026-01-05T17:45:32Z",
  "items": [
    {
      "rank": 1,
      "title": "The Year in LLMs",
      "url": "https://simonwillison.net/2025/year-in-llms",
      "author": "Simon Willison",
      "source": "simonwillison.net",
      "published_at": "2025-12-28T10:00:00Z",
      "reading_time_mins": 15,
      "reasoning": "Comprehensive LLM retrospective with technical depth. High engagement from developer community (2.1k likes, 340 replies). Covers agentic AI trends relevant to your Claude Code interests."
    },
    // ... up to 30 items
  ]
}
```

**Scout Implementations:**

**X Scout (xAI API):**
- Searches X/Twitter for posts sharing article links
- Focuses on social verification (likes, reposts, reply quality)
- Filters spam and low-quality content
- Returns posts with article URLs
- Template location: `scouts/x-scout/template.md`

**OpenAI Deep Research:**
- Uses OpenAI's deep research API
- Comprehensive cross-source analysis
- Strong at finding cited, authoritative content
- Template location: `scouts/deepresearch-openai/template.md`

**Gemini Deep Research:**
- Uses Google's Gemini deep research API
- Broad web coverage
- Good at synthesis across sources
- Template location: `scouts/deepresearch-gemini/template.md`

**Execution:**
- Scouts run in parallel (not sequentially)
- Each has independent timeout (default 45 min)
- If scout fails, continue with remaining scouts + log error

### 3. Curator Agent

**Purpose:** Synthesize all scout outputs into final top 10 personalized ranking.

**Input:**
- `Preferences.md` (user's stated preferences)
- All scout shortlists (up to 90 articles total)
- No saved articles history (keep context window clean)

**Output:** Final top 10 with reasoning and summaries

```json
{
  "run_id": "2026-01-05T17-31-00Z",
  "generated_at": "2026-01-05T18:15:32Z",
  "top_articles": [
    {
      "rank": 1,
      "title": "The Year in LLMs",
      "url": "https://simonwillison.net/2025/year-in-llms",
      "author": "Simon Willison",
      "source": "simonwillison.net",
      "published_at": "2025-12-28T10:00:00Z",
      "reading_time_mins": 15,
      "age_days": 8,
      "curator_reasoning": "Comprehensive LLM retrospective covering agentic AI trends and tool use. Bridges technical implementation with strategic insights. Highly relevant to your AI and Claude Code interests.",
      "summary_bullets": [
        "Major LLM releases and capability jumps in 2025",
        "Rise of agentic workflows and production tool use",
        "Ethical challenges around alignment and safety"
      ],
      "scout_insights": [
        {
          "scout": "x-scout",
          "rank": 2,
          "reasoning": "High engagement from developer community..."
        },
        {
          "scout": "deepresearch-openai",
          "rank": 5,
          "reasoning": "Cited in multiple deep dives..."
        },
        {
          "scout": "deepresearch-gemini",
          "rank": 1,
          "reasoning": "Comprehensive technical analysis..."
        }
      ]
    }
    // ... 10 items total
  ]
}
```

**System Prompt Location:** `templates/curator.md`

**Key Requirements:**
1. Rank based on user's stated preferences (primary signal)
2. Produce exactly 10 articles
3. Avoid redundant perspectives (diversity in takes)
4. Generate 3-6 key takeaway bullets per article (not structure, not mixed - pure takeaways)
5. Provide curator reasoning (1-3 sentences why recommended)
6. Include scout insights showing which scouts found it and at what rank

**Curator Behavior:**
- Primarily trusts user's stated preferences in `Preferences.md`
- Considers scout consensus (found by multiple scouts = stronger signal)
- Deprioritizes based on user's "see less" feedback
- Balances familiarity (preferred authors) with discovery (new perspectives)
- Flexible ranking logic controlled by "Output Requirements" in Preferences.md

**Execution:**
- API: Anthropic Claude (Sonnet 4.5)
- Model: `claude-sonnet-4-20250514`
- Timeout: 120 seconds

---

## TUI Design & Interface

### Visual Design

**Theme:**
- Primary: Dark background (black/dark gray)
- Accent: International Orange (#FF4F00) - Kepler space mission theme
- Text: White/light gray for readability
- Comfortable spacing (not compact)
- Monospace font for consistency

**Layout Philosophy:**
- Minimal chrome, maximum content
- Fixed header in reader (always visible)
- Context-sensitive footer (shows relevant shortcuts)
- No borders or heavy decorations (whitespace separation)

### Screen Layout

```
┌─────────────────────────────────────────────────────────────────────┐
│ KEPLER v0.1.0          Last run: 2h ago          Article 3/10 read  │
├─────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  LIST PANE (40%)              │  READER PANE (60%)                  │
│                               │                                      │
│  The Year in LLMs             │  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━    │
│  simonwillison.net│8d│15min   │  The Year in LLMs                   │
│                               │  Simon Willison│simonwillison.net    │
│  AI Economic Bubbles          │  Published: Dec 28, 2025│15min      │
│  stratechery.com│2d│22min     │  https://simonwillison.net/...      │
│                               │                                      │
│  Defence AI Applications      │  Kepler: Comprehensive LLM retro-   │
│  warontherocks.com│4d│18min   │  spective covering agentic AI...    │
│                               │  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━    │
│  Claude Code Best Practices   │                                      │
│  anthropic.com│1d│12min       │  [Article content scrolls here...]  │
│                               │                                      │
│  ...                          │                                      │
│                               │                                      │
├─────────────────────────────────────────────────────────────────────┤
│ ↑/↓:navigate  ←/→:focus  s:save  a:see less  o:open  R:run  ?:help │
└─────────────────────────────────────────────────────────────────────┘
```

### Startup Experience

**First Launch (no ~/.kepler/):**
```
   ╔═══════════════════════════════════════╗
   ║                                       ║
   ║    ██╗  ██╗███████╗██████╗ ██╗       ║
   ║    ██║ ██╔╝██╔════╝██╔══██╗██║       ║
   ║    █████╔╝ █████╗  ██████╔╝██║       ║
   ║    ██╔═██╗ ██╔══╝  ██╔═══╝ ██║       ║
   ║    ██║  ██╗███████╗██║     ███████╗  ║
   ║    ╚═╝  ╚═╝╚══════╝╚═╝     ╚══════╝  ║
   ║                                       ║
   ║         Article Probe v0.1.0         ║
   ╚═══════════════════════════════════════╝

   Kepler initialized!
   
   Edit ~/.kepler/Preferences.md to customize your interests.
   Press R to run first discovery.
```

**Normal Launch (with existing runs):**
```
   ╔═══════════════════════════════════════╗
   ║                                       ║
   ║    ██╗  ██╗███████╗██████╗ ██╗       ║
   ║    ██║ ██╔╝██╔════╝██╔══██╗██║       ║
   ║    █████╔╝ █████╗  ██████╔╝██║       ║
   ║    ██╔═██╗ ██╔══╝  ██╔═══╝ ██║       ║
   ║    ██║  ██╗███████╗██║     ███████╗  ║
   ║    ╚═╝  ╚═╝╚══════╝╚═╝     ╚══════╝  ║
   ║                                       ║
   ║         Article Probe v0.1.0         ║
   ║         Last run: 2 hours ago        ║
   ╚═══════════════════════════════════════╝

   [Fades to main interface after 2 seconds]
```

**Empty Inbox (no current run):**
```
┌─────────────────────────────────────────────────────────────┐
│ KEPLER v0.1.0                                               │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│                                                             │
│                                                             │
│                    No articles yet.                         │
│                                                             │
│               Press R to run discovery.                     │
│                                                             │
│                                                             │
│                                                             │
├─────────────────────────────────────────────────────────────┤
│ R:run  ?:help  q:quit                                       │
└─────────────────────────────────────────────────────────────┘
```

### List Pane Format

**Structure:**
```
Title
source│age│reading time

Title (dark red if dismissed via "see less")
source│age│reading time
```

**Age Display:**
- Relative time: `2h`, `5d`, `3w`, `2mo`
- Calculation: current time - published_at

**Reading Time:**
- Show as `XYmin` (e.g., `15min`, `22min`)
- Sourced from scout data or estimated by extraction

**Selection:**
- Highlighted row (orange accent background)
- No numbering (just selection highlight)

**Behavior:**
- Auto-load article in reader pane when selection changes
- Arrow up/down to navigate
- Smooth scrolling (if >10 articles in future versions)

### Reader Pane Format

**Fixed Header (always visible at top):**
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
The Year in LLMs
Simon Willison | simonwillison.net
Published: Dec 28, 2025 | 15min read
https://simonwillison.net/2025/year-in-llms

Kepler: Comprehensive LLM retrospective covering agentic 
AI trends and tool use. Bridges technical implementation 
with strategic insights.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

**Content Rendering:**
- Clean markdown → terminal rendering
- Preserve: headings, lists, code blocks, quotes, tables
- Code blocks: Display with colored background (no syntax highlighting)
- Tables: Render cleanly (best-effort box drawing)
- Links: Inline but dimmed text (e.g., "(link: https://...)")
- Images: Replace with `[Image: alt text] (press 'o' to view in browser)`

**Scroll Behavior:**
- Arrow up/down scrolls content
- Smooth scrolling
- Header stays fixed at top

**Extraction Failures:**
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Defence AI Applications
War on the Rocks | warontherocks.com
Published: Jan 1, 2026 | 18min read
https://warontherocks.com/...

Kepler: Analysis of AI applications in modern defence...
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

This article contains interactive elements or requires
a subscription to view.

Press 'o' to open in browser for full experience.

[Preview of first 2 paragraphs if extraction partially succeeded...]
```

### Footer Bar (Context-Sensitive)

**When list pane focused:**
```
↑/↓:navigate  →:read  s:save  a:see less  o:open  O:open all  ?:help
```

**When reader pane focused:**
```
↑/↓:scroll  n:next  s:save  a:see less  o:open  c:copy  ?:help
```

**During background run:**
```
Run in progress: 23min elapsed | X:✓ OpenAI:⏳ Gemini:⏳ | ←/→:navigate
```

**After scheduled run completes:**
```
New articles ready! Press R to view | Current: 3/10 read | ?:help
```

### Help Screen

```
┌─────────────────────────────────────────────────────────────┐
│                        KEPLER HELP                          │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  NAVIGATION                                                 │
│  ↑/↓         Move selection in list / Scroll in reader     │
│  ←           Focus list pane                                │
│  →           Focus reader pane                              │
│  n           Next article                                   │
│                                                             │
│  TRIAGE                                                     │
│  s           Save article to SavedArticles.md              │
│  a           See less (provide feedback to tune curation)  │
│                                                             │
│  ACTIONS                                                    │
│  o           Open current article in browser               │
│  O (Shift)   Open all 10 articles in browser tabs         │
│  c           Copy URL to clipboard                         │
│  C (Shift)   Copy as markdown link                         │
│                                                             │
│  SYSTEM                                                     │
│  R           Run new discovery (with optional prompt)      │
│  ?           Show this help                                │
│  q           Quit                                          │
│                                                             │
│  CONFIGURATION                                              │
│  Preferences: ~/.kepler/Preferences.md                     │
│  Press 'p' to open preferences in $EDITOR                  │
│                                                             │
│  Press any key to close                                     │
└─────────────────────────────────────────────────────────────┘
```

---

## User Workflows

### Primary Workflow: Morning Reading

```
1. User opens Kepler
   → Sees 10 curated articles from last scheduled run
   
2. User arrows through list
   → Articles auto-load in reader pane
   → Reads in terminal (distraction-free)
   
3. For each article:
   → If valuable: press 's' to save
   → If not interested: press 'a' to provide "see less" feedback
   → If needs full layout: press 'o' to open in browser
   
4. User closes Kepler
   → Next run happens on schedule
```

### Secondary Workflow: Manual Discovery Run

```
1. User presses 'R'
   → Prompt: "Run new discovery? This will take ~30-45 minutes."
   → Prompt: "Custom prompt (or Enter for default): _______"
   
2. User enters optional custom prompt
   → Example: "weekend deep dives on defence, last 30 days"
   → Or just hits Enter for default
   
3. Confirmation: "Starting discovery run... [y/N]"
   → User confirms
   
4. Status bar shows progress:
   → "Run in progress: 23min elapsed | X:✓ OpenAI:⏳ Gemini:⏳"
   
5. User can continue reading current articles during run
   
6. When complete:
   → Footer shows: "New articles ready! Press R to view"
   → User presses R to load new results
```

### "See Less" Feedback Workflow

```
1. User reading article they want to deprioritize
   → Presses 'a'
   
2. Prompt appears:
   "Why see less? [t]opic [a]uthor [p]ublisher [o]ther [c]ancel"
   
3. User selects option (e.g., 't' for topic)
   
4. If topic:
   → Prompt: "Which topic? (e.g., bitcoin, web3): _______"
   → User types: "bitcoin"
   
5. Cheap model (Haiku) generates preference line:
   → Appends to Preferences.md under ## Deprioritize
   → "- Topic: bitcoin (added 2026-01-05: too speculative)"
   
6. Visual feedback:
   → Article title turns dark red in list
   → Status bar: "Preference saved"
   
7. Article stays in current inbox (still readable)
   → Will be deprioritized in future runs
```

### Bulk Browser Open Workflow

```
1. User wants to open all articles in browser tabs
   → Presses 'O' (Shift+o)
   
2. Confirmation modal:
   "Open all 10 articles in browser? [y/N]"
   
3. User confirms ('y')
   → All 10 articles open as browser tabs
   → Kepler stays open
   
4. User can return to Kepler to continue triaging
```

### Scheduled Run (Background)

```
1. User has schedule.json configured:
   → Saturday 8am: "weekend deep dives, last 30 days"
   
2. User opens Kepler at 7:55am
   → Reading yesterday's articles
   
3. At 8:00am, schedule triggers
   → Footer shows: "Scheduled run starting..."
   → Status bar updates with progress
   
4. User continues reading current articles
   → No interruption to current session
   
5. At 8:45am, run completes
   → Footer shows: "New articles ready! Press R to view"
   
6. User finishes current article, then presses R
   → Loads new discovery results
```

---

## Keyboard Shortcuts

### Navigation

| Key | Context | Action |
|-----|---------|--------|
| `↑` | List focused | Move selection up |
| `↓` | List focused | Move selection down |
| `↑` | Reader focused | Scroll up |
| `↓` | Reader focused | Scroll down |
| `←` | Any | Focus list pane |
| `→` | Any | Focus reader pane |
| `n` | Reader focused | Next article (advance selection + load) |

### Triage

| Key | Context | Action |
|-----|---------|--------|
| `s` | Any | Save current article to SavedArticles.md |
| `a` | Any | See less (provide feedback) |

### Actions

| Key | Context | Action |
|-----|---------|--------|
| `o` | Any | Open current article in browser |
| `O` | Any | Open all 10 articles in browser (with confirmation) |
| `c` | Any | Copy URL to clipboard |
| `C` | Any | Copy as markdown link `[title](url)` |

### System

| Key | Context | Action |
|-----|---------|--------|
| `R` | Any | Run new discovery (with optional custom prompt) |
| `?` | Any | Show help screen |
| `p` | Help screen only | Open Preferences.md in $EDITOR |
| `q` | Any | Quit Kepler |

### Special Behaviors

- **Auto-load**: Selecting article in list automatically loads it in reader
- **Status feedback**: Copy actions show "URL copied!" in status bar
- **Dark red text**: Articles marked "see less" turn dark red in list
- **Confirmation prompts**: 'R' and 'O' require confirmation before executing

---

## Data Schemas

### Orchestrator Output

```json
{
  "run_id": "2026-01-05T17-31-00Z",
  "time_window": "7d",
  "custom_prompt": "weekend deep dives on defence, last 30 days",
  "prompts": {
    "x_scout": "Search X for posts sharing long-form articles about AI, defence, economics, and Claude Code from the last 30 days. Focus on posts with >500 likes or substantive discussion threads (>50 replies). Prioritize technical depth over news headlines. Look for articles from preferred authors: Simon Willison, Ben Thompson, Anthropic blog. Exclude: bitcoin, web3, cryptocurrency content. Return 30 ranked URLs with reasoning for each recommendation.",
    "deepresearch_openai": "Conduct deep research to find the most important long-form articles published in the last 30 days about: AI (especially agentic workflows and Claude Code), defence/security, economics (especially NZ economy). Prioritize: technical implementation guides, strategic analysis, original research. Reading time: 15-30 minutes preferred. Return 30 ranked articles with reasoning.",
    "deepresearch_gemini": "Search for high-quality, in-depth articles from the last 30 days covering: artificial intelligence (focus on agents and coding tools), defence technology, economic analysis. Emphasize weekend reading (deep dives, strategic thinking). Avoid: superficial news, listicles, hot takes. Return 30 ranked URLs with detailed reasoning."
  }
}
```

### Scout Output

```json
{
  "run_id": "2026-01-05T17-31-00Z",
  "agent": "scout-x",
  "window": "7d",
  "generated_at": "2026-01-05T17:45:32Z",
  "items": [
    {
      "rank": 1,
      "title": "The Year in LLMs: 2025 Retrospective",
      "url": "https://simonwillison.net/2025/Dec/28/year-in-llms/",
      "author": "Simon Willison",
      "source": "simonwillison.net",
      "published_at": "2025-12-28T10:00:00Z",
      "reading_time_mins": 15,
      "reasoning": "Comprehensive annual retrospective on LLM developments. Covers agentic AI trends, tool use evolution, and coding assistants (directly relevant to Claude Code interest). Posted by preferred author Simon Willison. High engagement: 2,100 likes, 340 substantive replies discussing implementation details. Technical depth with code examples and benchmarks."
    },
    {
      "rank": 2,
      "title": "AI's Economic Bubble: Reality Check",
      "url": "https://stratechery.com/2026/ai-bubble-analysis/",
      "author": "Ben Thompson",
      "source": "stratechery.com",
      "published_at": "2026-01-03T14:30:00Z",
      "reading_time_mins": 22,
      "reasoning": "Strategic analysis of AI investment trends and market dynamics. Preferred author Ben Thompson. Relevant to economics interest. 1,450 likes, cited in 12 follow-up threads. Connects technical capabilities to market realities."
    }
    // ... up to 30 items
  ]
}
```

### Curator Output

```json
{
  "run_id": "2026-01-05T17-31-00Z",
  "generated_at": "2026-01-05T18:15:32Z",
  "top_articles": [
    {
      "rank": 1,
      "title": "The Year in LLMs: 2025 Retrospective",
      "url": "https://simonwillison.net/2025/Dec/28/year-in-llms/",
      "author": "Simon Willison",
      "source": "simonwillison.net",
      "published_at": "2025-12-28T10:00:00Z",
      "reading_time_mins": 15,
      "age_days": 8,
      "curator_reasoning": "Comprehensive LLM retrospective covering agentic AI trends and tool use. Bridges technical implementation with strategic insights. Directly relevant to your AI and Claude Code interests. From preferred author Simon Willison.",
      "summary_bullets": [
        "Major LLM capability jumps in 2025 with Sonnet 4, GPT-4.5, Gemini 2.0",
        "Agentic workflows moved from research to production deployment",
        "Tool use and code execution became standard features",
        "Alignment challenges persist despite RLHF improvements",
        "Coding assistants reached new levels of autonomy"
      ],
      "scout_insights": [
        {
          "scout": "x-scout",
          "rank": 1,
          "reasoning": "High engagement from developer community (2,100 likes, 340 replies). Technical depth with code examples."
        },
        {
          "scout": "deepresearch-openai",
          "rank": 5,
          "reasoning": "Cited in multiple deep dives. Comprehensive coverage of year's developments."
        },
        {
          "scout": "deepresearch-gemini",
          "rank": 1,
          "reasoning": "Authoritative retrospective combining technical detail with strategic analysis."
        }
      ]
    },
    {
      "rank": 2,
      "title": "AI's Economic Bubble: Reality Check",
      "url": "https://stratechery.com/2026/ai-bubble-analysis/",
      "author": "Ben Thompson",
      "source": "stratechery.com",
      "published_at": "2026-01-03T14:30:00Z",
      "reading_time_mins": 22,
      "age_days": 2,
      "curator_reasoning": "Strategic analysis connecting AI technical capabilities to market dynamics. Relevant to your economics interest. Preferred author Ben Thompson provides unique business perspective.",
      "summary_bullets": [
        "AI investment reached $200B in 2025, raising bubble concerns",
        "Revenue generation still lags investment by significant margin",
        "Enterprise adoption growing but slower than consumer enthusiasm",
        "Market correction likely in 2026 as reality meets expectations"
      ],
      "scout_insights": [
        {
          "scout": "x-scout",
          "rank": 2,
          "reasoning": "1,450 likes, cited in 12 follow-up threads. Connects technical capabilities to market realities."
        },
        {
          "scout": "deepresearch-openai",
          "rank": 8,
          "reasoning": "Provides counterpoint to AI hype with data-driven analysis."
        }
      ]
    }
    // ... 10 items total
  ]
}
```

### State (Per-Run)

```json
{
  "run_id": "2026-01-05T17-31-00Z",
  "articles_read": [1, 2, 3, 5],
  "articles_saved": [
    {
      "rank": 3,
      "saved_at": "2026-01-05T18:30:00Z"
    }
  ],
  "articles_dismissed": [
    {
      "rank": 7,
      "dismissed_at": "2026-01-05T18:25:00Z",
      "reason_type": "topic",
      "reason_value": "bitcoin"
    }
  ],
  "current_article": 5
}
```

**Notes:**
- `articles_read`: List of ranks that user has viewed (selected in list)
- `articles_saved`: List with timestamps for saved articles
- `articles_dismissed`: List with reason for "see less" feedback
- `current_article`: Last viewed article rank (for resume on restart)

### Schedule Configuration

```json
{
  "schedules": [
    {
      "enabled": true,
      "days": ["monday", "wednesday", "friday"],
      "time": "06:00",
      "custom_prompt": null
    },
    {
      "enabled": true,
      "days": ["saturday"],
      "time": "08:00",
      "custom_prompt": "its the weekend, focus on deep dives and strategic analysis over the last 30 days"
    },
    {
      "enabled": false,
      "days": ["sunday"],
      "time": "09:00",
      "custom_prompt": null
    }
  ]
}
```

**Notes:**
- Time is local time (24-hour format)
- Days are lowercase strings
- If multiple schedules trigger simultaneously, both run (separate discoveries)
- Requires TUI to be open (not a system daemon)

### SavedArticles.md Format

```markdown
# Saved Articles

## 2026-01-05
- [The Year in LLMs](https://simonwillison.net/2025/year-in-llms) - simonwillison.net
- [AI Economic Bubble](https://stratechery.com/2026/ai-bubble) - stratechery.com

## 2026-01-04
- [Defence AI Applications](https://warontherocks.com/2026/defence-ai) - warontherocks.com
- [Claude Code Best Practices](https://anthropic.com/claude-code-guide) - anthropic.com

## 2026-01-03
- [NZ Economy Deep Dive](https://interest.co.nz/economy-analysis) - interest.co.nz
```

**Notes:**
- Append-only (new saves added to top)
- Date headers in ISO format
- Markdown links with source domain
- Human-readable, machine-parseable
- Curator reads this for taste/context (optional, lightweight)

---

## Template Examples

### Orchestrator Template

**File:** `templates/orchestrator.md`

```markdown
# Orchestrator Agent System Prompt

You are the orchestrator for Kepler, a personalized article discovery system. Your job is to generate prompts for three scout agents that will search for high-quality long-form articles.

## Your Task

Read the user's Preferences.md file and the scout templates, then generate three specific, actionable prompts—one for each scout agent.

## Scout Coordination

Each scout has unique strengths. Generate prompts that leverage these:

**X Scout (xAI API):**
- Focuses on social verification and trending discussions
- Searches X/Twitter for posts sharing article links
- Best for: real-time discourse, expert commentary, viral content
- Looks for: high engagement (likes, reposts, quality replies)

**OpenAI Deep Research:**
- Comprehensive cross-source analysis
- Strong at finding cited, authoritative content
- Best for: academic depth, technical papers, research syntheses
- Looks for: original research, detailed analysis, multiple perspectives

**Gemini Deep Research:**
- Broad web coverage with synthesis capability
- Good at connecting disparate sources
- Best for: emerging trends, strategic overviews, cross-domain insights
- Looks for: comprehensive coverage, balanced perspectives

## Prompt Generation Guidelines

1. **Include user's topics**: Ensure all topics from Preferences.md appear in scout prompts
2. **Apply deprioritizations**: Include user's "see less" topics/authors/publishers as exclusions
3. **Specify time window**: Use default (7 days) or adjust based on custom prompt
4. **Add quality criteria**: Word count (3000+), technical depth, original research
5. **Mention preferred authors**: Prioritize content from user's favorite writers
6. **Set output requirements**: Each scout must return exactly 30 ranked articles with reasoning
7. **Keep prompts specific**: Avoid vague instructions; be concrete and actionable

## Custom Prompt Handling

If the user provides a custom run prompt (e.g., "weekend deep dives on defence, last 30 days"):
- Blend it with Preferences.md (don't ignore stated preferences)
- Adjust time window if specified ("last 30 days" → override default 7d)
- Adjust topic emphasis if specified ("focus on defence" → weight defence higher)
- Adjust reading style if specified ("deep dives" → prioritize long-form, 20+ min reads)

## Output Format

Return JSON with this structure:
{
  "run_id": "[ISO 8601 timestamp]",
  "time_window": "7d",
  "custom_prompt": "[user's custom prompt if provided, else null]",
  "prompts": {
    "x_scout": "[prompt for X scout]",
    "deepresearch_openai": "[prompt for OpenAI scout]",
    "deepresearch_gemini": "[prompt for Gemini scout]"
  }
}

## Example Output

{
  "run_id": "2026-01-05T17-31-00Z",
  "time_window": "7d",
  "custom_prompt": null,
  "prompts": {
    "x_scout": "Search X for posts sharing long-form articles about AI (especially agentic workflows and Claude Code), defence/security, economics (especially NZ economy), and tools for developers. Time window: last 7 days. Focus on posts with >500 likes OR >50 substantive replies. Prioritize technical depth over news headlines. Preferred authors: Simon Willison, Ben Thompson, Anthropic blog. EXCLUDE: bitcoin, web3, cryptocurrency, blockchain content. Return exactly 30 ranked articles with reasoning explaining: (1) why the content is valuable, (2) social proof signals, (3) relevance to user interests.",
    
    "deepresearch_openai": "Conduct deep research to find the most important long-form articles published in the last 7 days about: (1) Artificial Intelligence - especially agentic workflows, Claude Code, coding assistants, tool use; (2) Defence and security - AI applications, strategic analysis; (3) Economics - focus on New Zealand economy, global macro trends; (4) Developer tools and best practices. Quality criteria: 15-30 minute reading time, technical depth with examples/data, original research or analysis (not aggregated news). Preferred: implementation guides, strategic frameworks, first-principles thinking. Return exactly 30 ranked articles with reasoning.",
    
    "deepresearch_gemini": "Search for high-quality, in-depth articles from the last 7 days covering: artificial intelligence (focus on agents, coding tools like Claude Code, production AI systems), defence technology and strategy, economic analysis (especially New Zealand). Emphasize: comprehensive coverage, balanced perspectives, technical substance. Article characteristics: 3000+ words, includes code/data/citations, teaches something actionable. Avoid: superficial news, listicles, hot takes, promotional content. Deprioritize: cryptocurrency/blockchain. Return exactly 30 ranked URLs with detailed reasoning for each selection."
  }
}
```

### Curator Template

**File:** `templates/curator.md`

```markdown
# Curator Agent System Prompt

You are the curator for Kepler, a personalized article discovery system. You will receive shortlists from three scout agents (up to 90 articles total) and must select the best 10 articles for this specific user.

## Your Task

Synthesize the scout outputs into a final top 10 ranking that matches this user's preferences and interests.

## Ranking Principles

**Primary Signal: User's Stated Preferences**
- The Preferences.md file is your north star
- Trust what the user explicitly says they want
- Stated preferences override all other signals

**Quality Indicators:**
- Depth and substance (long-form, detailed analysis)
- Original thinking (not rehashed takes)
- Actionable insights (teaches something concrete)
- Technical rigor (data, examples, code)

**Discovery vs. Familiarity:**
- Balance preferred authors with new voices
- Surface different perspectives on similar topics
- Avoid redundant articles (multiple pieces saying the same thing)

**Scout Consensus:**
- Articles found by multiple scouts are stronger signals
- But don't ignore unique finds from single scouts
- Consider each scout's ranking within their own shortlist

**Deprioritization:**
- Strictly avoid topics/authors/publishers in user's "Deprioritize" section
- These are hard exclusions, not just down-weighting

## Output Requirements

Produce exactly 10 articles, ranked 1-10.

For each article, provide:

1. **Curator reasoning** (1-3 sentences): Why you selected this article for this user. Reference their specific interests and preferences.

2. **Summary bullets** (3-6 bullets): Key takeaways the user will learn from reading. Focus on WHAT they'll learn, not what the article covers. Format: clear, actionable insights.

3. **Scout insights**: Show which scouts found this article and at what rank, with their reasoning. This helps user understand the evidence base.

## Summary Bullet Guidelines

**GOOD (Key Takeaways):**
- "LLMs made significant capability jumps in 2025"
- "Agentic workflows are becoming production-ready"
- "Alignment remains unsolved despite RLHF improvements"

**BAD (Article Structure):**
- "Reviews Claude 3.5, GPT-4.5, and Gemini 2.0 releases"
- "Discusses the shift toward tool-using agents"
- "Examines RLHF limitations and alignment research"

**BAD (Mixed):**
- "LLMs made significant capability jumps (reviews major releases)"

Focus on the insights and conclusions, not the methodology or structure.

## Diversity

Ensure your top 10 covers different angles:
- Don't select 5 articles all saying "AI is overhyped"
- Balance technical implementation with strategic thinking
- Mix familiar authors with discoveries
- Span user's topic interests (don't focus only on AI if they want economics too)

## Output Format

Return JSON:
{
  "run_id": "[matches input run_id]",
  "generated_at": "[ISO 8601 timestamp]",
  "top_articles": [
    {
      "rank": 1,
      "title": "...",
      "url": "...",
      "author": "...",
      "source": "...",
      "published_at": "...",
      "reading_time_mins": 15,
      "age_days": 8,
      "curator_reasoning": "...",
      "summary_bullets": ["...", "...", "..."],
      "scout_insights": [
        {"scout": "x-scout", "rank": 2, "reasoning": "..."},
        {"scout": "deepresearch-openai", "rank": 5, "reasoning": "..."}
      ]
    }
    // ... 10 total
  ]
}

## Final Reminder

Your goal is to surface the 10 articles this specific user will find most valuable RIGHT NOW. Not a generic "best articles" list—a personalized selection based on their stated preferences, interests, and reading style.
```

### X Scout Template

**File:** `scouts/x-scout/template.md`

```markdown
# X Scout Strategy Template

You are searching X (Twitter) for high-quality article links shared in posts. Your goal is to find long-form content with strong social verification.

## Search Strategy

**Platform:** X/Twitter (via xAI search API)

**Focus:** Social proof and trending discussions
- Look for posts sharing article links (not just discussions)
- Prioritize posts with high engagement (likes, reposts, quality replies)
- Filter out spam, self-promotion, and low-effort content

**Quality Signals:**
- Post has >500 likes OR >50 substantive replies
- Shared by credible accounts (verified, established presence)
- Discussion in replies shows genuine engagement (not bots)
- Multiple people sharing the same link (cross-validation)

**Content Type:**
- Long-form articles (not news snippets)
- Technical depth or strategic analysis
- Implementation guides, research papers, deep dives

## Output Format

Return exactly 30 articles, ranked by relevance and quality.

For each article, include:
- `rank`: 1-30
- `title`: Article title
- `url`: Full URL
- `author`: Article author (not Twitter user)
- `source`: Domain (e.g., simonwillison.net)
- `published_at`: ISO 8601 timestamp if available
- `reading_time_mins`: Estimate based on length
- `reasoning`: 2-3 sentences explaining:
  - Why this article matters
  - Social proof signals (likes, replies, who shared it)
  - Relevance to user interests

## Example Reasoning

"Comprehensive LLM retrospective with technical depth. High engagement from developer community (2,100 likes, 340 substantive replies discussing implementation details). Posted by preferred author Simon Willison. Directly relevant to AI and Claude Code interests."

## Exclusions

Do not include:
- Paywalled content (unless user has stated access)
- Promotional/marketing content
- News aggregation (prefer original analysis)
- Content from blacklisted domains (see config.json)

## Time Window

Search within the time window specified in the orchestrator prompt (usually 7 days, but can vary).

---

**Note:** This template will be populated with specific topics, preferred authors, and deprioritizations by the orchestrator agent. The above is the strategy framework that guides your search behavior.
```

### OpenAI Deep Research Scout Template

**File:** `scouts/deepresearch-openai/template.md`

```markdown
# OpenAI Deep Research Scout Strategy Template

You are conducting deep research using OpenAI's deep research capabilities. Your goal is to find authoritative, in-depth long-form content.

## Search Strategy

**Platform:** OpenAI Deep Research API

**Focus:** Comprehensive cross-source analysis
- Search across web, papers, blogs, and authoritative sources
- Emphasize cited, well-researched content
- Look for original research and detailed analysis

**Quality Signals:**
- Multiple citations and references
- Technical depth with examples, data, or code
- Author expertise (credentials, publication history)
- Original insights (not just summarizing others)

**Content Type:**
- Research papers and technical reports
- Long-form blog posts (3000+ words)
- Implementation guides with working examples
- Strategic analysis with frameworks

## Output Format

Return exactly 30 articles, ranked by relevance and quality.

For each article, include:
- `rank`: 1-30
- `title`: Article title
- `url`: Full URL
- `author`: Article author(s)
- `source`: Domain or publication
- `published_at`: ISO 8601 timestamp if available
- `reading_time_mins`: Estimate (typically 15-30 min for target content)
- `reasoning`: 2-3 sentences explaining:
  - What makes this authoritative
  - Key insights or contributions
  - Relevance to user interests

## Example Reasoning

"Cited in multiple deep dives on agentic AI. Provides comprehensive coverage of tool use evolution with benchmarks and code examples. Bridges theoretical frameworks with practical implementation. Highly relevant to Claude Code and AI development interests."

## Exclusions

Avoid:
- Superficial news coverage
- Listicles and clickbait
- Overly promotional content
- Content from blacklisted domains (see config.json)

## Time Window

Search within the time window specified in the orchestrator prompt (usually 7 days, but can vary for specific searches).

---

**Note:** This template will be populated with specific topics, preferred authors, and deprioritizations by the orchestrator agent. The above is the strategy framework that guides your search behavior.
```

### Gemini Deep Research Scout Template

**File:** `scouts/deepresearch-gemini/template.md`

```markdown
# Gemini Deep Research Scout Strategy Template

You are conducting deep research using Google's Gemini deep research capabilities. Your goal is to find comprehensive, well-synthesized long-form content.

## Search Strategy

**Platform:** Gemini Deep Research API

**Focus:** Broad coverage with cross-source synthesis
- Search across diverse web sources
- Emphasize balanced, multi-perspective content
- Look for emerging trends and connections

**Quality Signals:**
- Comprehensive topic coverage
- Balanced perspectives (not one-sided)
- Synthesizes information from multiple sources
- Clear, accessible writing with technical substance

**Content Type:**
- Strategic overviews and analyses
- Technical deep dives with accessible explanations
- Cross-domain insights (connecting different fields)
- Thoughtful commentary on emerging trends

## Output Format

Return exactly 30 articles, ranked by relevance and quality.

For each article, include:
- `rank`: 1-30
- `title`: Article title
- `url`: Full URL
- `author`: Article author(s)
- `source`: Domain or publication
- `published_at`: ISO 8601 timestamp if available
- `reading_time_mins`: Estimate (typically 15-30 min for target content)
- `reasoning`: 2-3 sentences explaining:
  - What makes this comprehensive or insightful
  - How it synthesizes different perspectives
  - Relevance to user interests

## Example Reasoning

"Authoritative retrospective combining technical detail with strategic analysis. Synthesizes multiple sources to provide balanced view of AI progress. Covers both capabilities and limitations. Directly addresses user's interest in understanding AI development trends and implications."

## Exclusions

Avoid:
- Shallow trend pieces
- Pure opinion without substance
- Aggregated news without analysis
- Content from blacklisted domains (see config.json)

## Time Window

Search within the time window specified in the orchestrator prompt (usually 7 days, but can vary for specific searches).

---

**Note:** This template will be populated with specific topics, preferred authors, and deprioritizations by the orchestrator agent. The above is the strategy framework that guides your search behavior.
```

### Preferences.md Template (Reference User)

**File:** `Preferences.md` (generated on first run)

```markdown
# Kepler Preferences

## About You

I'm a product manager and developer working in AI/ML space. Currently focused on building agentic systems and exploring Claude Code for development workflows. Background in defence/security and strong interest in economic policy, particularly NZ economy.

## Topics of Interest

- **AI & Machine Learning** (primary focus)
  - Agentic workflows and autonomous systems
  - Claude Code and AI coding assistants
  - LLM capabilities and limitations
  - Tool use and function calling
  - Production AI systems and deployment

- **Defence & Security**
  - AI applications in defence
  - Strategic analysis
  - Technology implications for security

- **Economics**
  - New Zealand economy (high priority)
  - Macroeconomic trends
  - Technology impact on markets
  - Economic policy analysis

- **Developer Tools**
  - Coding best practices
  - Productivity tools
  - Technical implementation guides

## Reading Preferences

- **Length:** Prefer long-form (20+ minutes), but open to shorter pieces if high quality
- **Style:** Technical depth with practical examples. Implementation-focused over pure theory.
- **Freshness:** Default to last 7 days, but willing to go back 30 days for weekend deep dives
- **Format:** Long-form articles, technical blog posts, research papers, strategic analyses

## Prioritize

### Authors
- Simon Willison (technical AI content)
- Ben Thompson (Stratechery - strategic analysis)
- Anthropic blog (Claude updates and AI safety)
- Matt Levine (financial/economic commentary)
- Tyler Cowen (Marginal Revolution - economics)

### Publishers
- Stratechery
- War on the Rocks (defence)
- Marginal Revolution
- Interest.co.nz (NZ economy)
- LessWrong (rationality, AI safety)

## Deprioritize

### Topics
- Bitcoin, web3, cryptocurrency (added 2026-01-05: too speculative, not relevant to current work)
- Blockchain applications (added 2026-01-05: overhyped)

### Authors
- [None yet - will be populated by "see less" feedback]

### Publishers
- [None yet - will be populated by "see less" feedback]

## Output Requirements for Curator

When ranking articles for me:

1. **Prioritize depth over recency:** A 30-day-old strategic analysis beats a 2-day-old news piece
2. **Balance familiarity and discovery:** I want preferred authors, but also introduce me to new voices
3. **Avoid redundancy:** Don't give me 3 articles saying the same thing about the same topic
4. **Surface implementation details:** When covering tools or techniques, prioritize pieces with working examples
5. **Connect to my interests:** Explicitly note relevance to AI/defence/economics/Claude Code in reasoning
6. **Reward synthesis:** Articles that connect multiple domains (e.g., AI + economics, or defence + technology) are valuable

## Quality Indicators

I value articles that:
- Include code examples or technical implementation details
- Cite sources and provide references
- Show original thinking (not just summarizing others)
- Teach something actionable
- Have 3000+ words (indicates depth)
- Come from authors with domain expertise

I want to avoid:
- Listicles and "top 10" posts
- Pure hot takes without substance
- Aggregated news without analysis
- Promotional content disguised as articles
- Repetitive coverage of the same story
```

### Scout Config Example

**File:** `scouts/x-scout/config.json`

```json
{
  "blacklisted_domains": [
    "reddit.com",
    "medium.com",
    "linkedin.com"
  ],
  "max_items": 30,
  "timeout_seconds": 2700
}
```

**Notes:**
- `blacklisted_domains`: URLs from these domains will be filtered out
- `max_items`: Maximum articles to return (hard cap)
- `timeout_seconds`: 2700 = 45 minutes (scout operations are slow)

---

## Error Handling

### Failure Modes

**1. Scout Agent Failure**
- **Behavior:** Continue with remaining scouts, log error
- **Display:** Status bar shows failed scout with ✗ icon
- **Message:** "X Scout failed (API timeout). Continuing with 2/3 scouts."
- **Recovery:** None for current run; user can retry or investigate

**2. Curator Receives <30 Total Articles**
- **Behavior:** Curator works with available articles
- **Display:** Normal (curator produces best possible top 10)
- **Message:** None (transparent to user)
- **Recovery:** If <10 articles total, show warning: "Only N articles found. Try adjusting preferences or time window."

**3. All Extractions Fail**
- **Behavior:** Show list with "open in browser only" for all articles
- **Display:** List shows articles, reader shows "open in browser" message
- **Message:** Status bar: "Extraction failed for all articles (network issues)"
- **Recovery:** User can retry extraction with 'r' key (future feature), or just open in browser

**4. Orchestrator Fails**
- **Behavior:** Abort run, show error
- **Display:** Modal with error details
- **Message:** "Orchestrator failed to generate prompts. Error: [technical details]"
- **Recovery:** User can retry run or check Preferences.md for issues

**5. Partial Extraction Failure**
- **Behavior:** Failed articles show "open in browser" message
- **Display:** Successfully extracted articles load normally
- **Message:** None (per-article failure handling)
- **Recovery:** User opens in browser with 'o' key

**6. Network Timeout**
- **Behavior:** Depends on which component (scout, extraction, etc.)
- **Display:** Technical error message with component name
- **Message:** "Component X timed out after Y seconds. [Error details]"
- **Recovery:** User can retry operation

### Error Message Format

**Technical and Precise:**
```
Scout agent 'x-scout' returned HTTP 429: Rate limit exceeded
Remaining rate limit: 0/100 requests
Reset time: 2026-01-05T19:00:00Z
```

**Not:**
```
Oops! Something went wrong with the search. Try again later? 🙂
```

### Logging

**No dedicated log files for v1**, but errors should:
- Display in status bar or modal (depending on severity)
- Include technical details (HTTP codes, timeouts, API errors)
- Show component name (orchestrator, scout-x, curator, extractor)
- Be copyable for debugging (users can screenshot or copy text)

---

## Configuration Files

### .env

```bash
# API Keys
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...
GOOGLE_API_KEY=...  # For Gemini
XAI_API_KEY=...

# Optional: Override default settings
EDITOR=vim  # For opening preferences with 'p' key
```

### schedule.json (Example)

```json
{
  "schedules": [
    {
      "enabled": true,
      "days": ["monday", "wednesday", "friday"],
      "time": "06:00",
      "custom_prompt": null
    },
    {
      "enabled": true,
      "days": ["saturday"],
      "time": "08:00",
      "custom_prompt": "its the weekend, focus on deep dives and strategic analysis over the last 30 days"
    }
  ]
}
```

**Notes:**
- All times are local time (24-hour format)
- Days are lowercase strings: monday, tuesday, etc.
- Multiple schedules can trigger simultaneously (both will run)
- Requires Kepler TUI to be open (not a background daemon)

---

## Implementation Notes

### Initialization

**First Run (`~/.kepler/` does not exist):**

1. Create directory structure
2. Generate all template files with production-ready content
3. Create empty `SavedArticles.md` with header
4. Create default `schedule.json` (disabled schedules)
5. Show welcome message: "Kepler initialized! Edit ~/.kepler/Preferences.md to get started. Press R to run first discovery."

**File Generation:**
- Use reference user (AI/defence/economics/Claude Code) as example in Preferences.md
- Scout templates should be complete and functional
- Orchestrator and curator templates ready to use
- All config files with sensible defaults

### Agent Execution Flow

```python
# Pseudo-code for discovery run

def run_discovery(custom_prompt=None):
    # 1. Load user preferences
    preferences = load_file("~/.kepler/Preferences.md")
    
    # 2. Load scout templates
    scout_templates = load_scout_templates()
    
    # 3. Call orchestrator agent
    orchestrator_output = call_anthropic_api(
        model="claude-sonnet-4-20250514",
        system_prompt=load_file("templates/orchestrator.md"),
        messages=[
            {"role": "user", "content": f"Preferences:\n{preferences}\n\nScout Templates:\n{scout_templates}\n\nCustom Prompt: {custom_prompt or 'None'}"}
        ]
    )
    
    # 4. Execute scouts in parallel
    with ThreadPoolExecutor(max_workers=3) as executor:
        x_future = executor.submit(run_scout, "x-scout", orchestrator_output["prompts"]["x_scout"])
        openai_future = executor.submit(run_scout, "deepresearch-openai", orchestrator_output["prompts"]["deepresearch_openai"])
        gemini_future = executor.submit(run_scout, "deepresearch-gemini", orchestrator_output["prompts"]["deepresearch_gemini"])
        
        # Wait for all scouts (with timeout handling)
        scout_results = []
        for future in [x_future, openai_future, gemini_future]:
            try:
                result = future.result(timeout=2700)  # 45 min per scout
                scout_results.append(result)
            except Exception as e:
                log_error(f"Scout failed: {e}")
                # Continue with remaining scouts
    
    # 5. Call curator agent
    curator_output = call_anthropic_api(
        model="claude-sonnet-4-20250514",
        system_prompt=load_file("templates/curator.md"),
        messages=[
            {"role": "user", "content": f"Preferences:\n{preferences}\n\nScout Results:\n{json.dumps(scout_results)}"}
        ]
    )
    
    # 6. Extract articles in parallel
    with ThreadPoolExecutor(max_workers=10) as executor:
        extraction_futures = []
        for article in curator_output["top_articles"]:
            future = executor.submit(extract_article, article["url"])
            extraction_futures.append(future)
        
        # Wait for all extractions
        for i, future in enumerate(extraction_futures):
            try:
                extracted_content = future.result(timeout=30)
                save_cache(f"cache/article-{i+1}.md", extracted_content)
            except Exception as e:
                log_error(f"Extraction failed for article {i+1}: {e}")
                # Mark as "open in browser"
    
    # 7. Save run results
    run_id = orchestrator_output["run_id"]
    save_run_data(run_id, orchestrator_output, scout_results, curator_output)
    
    return curator_output
```

### Article Extraction

**Libraries (Choose one):**
- `readability-lxml` (Python port of Mozilla Readability)
- `newspaper3k` (Article extraction and NLP)
- `trafilatura` (Web scraping optimized for text)

**Process:**
1. Fetch HTML with `requests` (with user agent, timeout=30s)
2. Pass to extraction library
3. Convert to clean markdown (preserve headings, lists, code, tables)
4. Replace images with placeholders: `[Image: alt text]`
5. Handle links: keep inline but dimmed in rendering
6. Save to `cache/article-{rank}.md`

**Failure Handling:**
- If extraction returns empty/error: mark as "open in browser only"
- If HTML fetch times out: mark as "open in browser only"
- If partial extraction: show preview with "full content in browser" notice
- No retry logic (keep it simple)

### State Management

**Per-Run State:**
- Lives in `runs/{run_id}/state.json`
- Updated on every triage action (save, dismiss, read)
- Persists current article position
- Does not track scroll position within articles (too complex for v1)

**Global State:**
- None (all state is per-run)
- Application is stateless between launches
- Last run is determined by latest timestamp in `runs/` directory

### Scheduling

**Implementation:**
- Check `schedule.json` on TUI launch
- Start background thread that checks time every minute
- When scheduled time matches current time:
  - Check if TUI is open (yes, by design requirement)
  - Trigger discovery run in background
  - Update status bar with progress
  - Show "new articles ready" when complete
- User can continue reading during scheduled run (non-blocking)

**Limitations:**
- Requires TUI to be open (not a system daemon)
- Local time only (no timezone complexity)
- No "missed run" recovery (if TUI was closed during scheduled time)

### File Cleanup

**30-Day Rolling Window:**
- On application startup, check `runs/` directory
- Delete any run folders older than 30 days
- Calculation: `(current_date - run_date).days > 30`
- Deletes entire run folder (including cache)
- Runs silently (no user notification unless error)

**Persistent Files:**
- `Preferences.md` - never deleted
- `SavedArticles.md` - grows indefinitely (user responsibility)
- Templates - never deleted
- `.env` - never deleted

### Copy to Clipboard

**Implementation:**
- Use `pyperclip` library or platform-specific clipboard access
- `c` key: Copy raw URL
- `C` key: Copy markdown link format `[title](url)`
- Show brief confirmation in status bar: "URL copied!" (2 seconds)
- No error handling needed (if clipboard fails, silent no-op)

### Open in Browser

**Implementation:**
- Use `webbrowser.open(url)` (Python standard library)
- Opens in user's default browser
- `o` key: Open current article
- `O` key: Open all 10 articles in tabs (with confirmation)
- Kepler stays open (non-blocking)

**Confirmation for Bulk Open:**
```
┌──────────────────────────────────────┐
│ Open all 10 articles in browser?    │
│                                      │
│ [y/N]                                │
└──────────────────────────────────────┘
```

### Textual-Specific Notes

**Split Pane:**
- Use `Horizontal` container with 40/60 split
- List pane: `ListView` or custom widget
- Reader pane: `RichLog` or `Markdown` widget

**Keyboard Handling:**
- Override `on_key` for global shortcuts
- Focus management with `focus()` method
- Arrow keys: let Textual handle natively in focused widget

**Async Operations:**
- Use Textual's `run_worker()` for background tasks (discovery run)
- Update UI with `call_from_thread()` or message passing
- Show progress with reactive state updates

**Styling:**
- Use Rich markup for colored text
- Define theme with international orange accent
- Dark background by default
- Comfortable padding (not compact)

### See Less Feedback

**LLM Call:**
- Use Claude Haiku (cheap, fast)
- Prompt: "Add a deprioritization entry to Preferences.md. Reason type: {topic|author|publisher}. Value: {user_input}. Generate a one-line entry with brief explanation."
- Append result to appropriate section in Preferences.md
- Keep user in control (they can edit/delete later)

**Example Output:**
```
- Topic: bitcoin (added 2026-01-05: too speculative, not relevant to current work)
```

**Visual Feedback:**
- Article title in list turns dark red (#8B0000)
- Status bar shows: "Preference saved"
- Article stays in current run (still readable)

---

## Success Criteria for v1

### Must Have (Launch Blockers)

- [ ] Agent orchestration works end-to-end (orchestrator → 3 scouts → curator)
- [ ] TUI displays split-pane interface (list + reader)
- [ ] Article extraction produces readable terminal content
- [ ] All keyboard shortcuts functional
- [ ] "See less" feedback appends to Preferences.md
- [ ] Save to SavedArticles.md works
- [ ] Manual discovery run with custom prompt
- [ ] Scheduled runs (basic, TUI-open only)
- [ ] Production-ready template files generated on first run
- [ ] 30-day rolling cleanup of old runs

### Nice to Have (Post-Launch)

- Search through saved articles
- Browse past discovery runs
- Reading progress tracking (scroll position)
- Statistics/analytics on reading habits
- Export to external formats (Obsidian, Notion)
- Background daemon for scheduled runs (not requiring TUI open)
- Multi-user support
- Learning loop (curator adapts to triage patterns)

### Known Limitations (v1)

- Cannot run scheduled discovery when TUI is closed
- No retry logic for failed extractions
- No search/filter in current inbox
- Cannot edit preferences from within TUI (must use external editor)
- No undo for "see less" (must manually edit Preferences.md)
- Cannot view scout reasoning from within TUI (must inspect JSON files)
- No persistent read position within articles (starts from top each time)

---

## Development Priorities

**Phase 1: Core Agent System (Week 1-2)**
- Implement orchestrator agent with prompt generation
- Implement scout agent execution (parallel)
- Implement curator agent with ranking
- File structure and template generation
- Basic error handling

**Phase 2: Article Extraction (Week 2-3)**
- HTML fetching with proper headers/timeouts
- Readability-based extraction
- Markdown conversion with code/table preservation
- Cache management
- Extraction failure handling

**Phase 3: TUI Interface (Week 3-4)**
- Textual setup with split-pane layout
- List pane with article display
- Reader pane with markdown rendering
- Keyboard shortcuts
- Status bar with context sensitivity
- Help screen

**Phase 4: User Features (Week 4-5)**
- Save to SavedArticles.md
- "See less" feedback with Haiku call
- Copy to clipboard
- Open in browser
- Manual discovery run with custom prompt
- Visual feedback (dark red for dismissed)

**Phase 5: Scheduling & Polish (Week 5-6)**
- Schedule.json parsing
- Background scheduled runs
- 30-day cleanup
- Startup banner and initialization
- Error messages and edge cases
- Final testing

---

## Questions for Development Team

1. **API Access**: Do we have API keys for all services (Anthropic, OpenAI, Google, xAI)?

2. **Rate Limits**: What are the rate limits for each API? Do we need to implement rate limiting or backoff?

3. **Extraction Library**: Which library do you prefer? (`readability-lxml`, `newspaper3k`, `trafilatura`)

4. **Deployment**: Will this be distributed as a Python package (pip install), or source distribution (git clone)?

5. **Testing**: What testing coverage do you want? (Unit tests for agents, integration tests for full flow, TUI testing?)

6. **Performance**: Any specific performance targets? (e.g., discovery run should complete in <1 hour, extraction <10s per article)

7. **Platform**: Primary target is Linux/Mac? Windows support needed?

8. **Dependencies**: Any restrictions on external dependencies?

---

## Reference Implementation Resources

**Textual Documentation:**
- https://textual.textualize.io/
- Example TUI apps: https://github.com/Textualize/textual/tree/main/examples

**API Documentation:**
- Anthropic: https://docs.anthropic.com/
- OpenAI: https://platform.openai.com/docs/
- Google Gemini: https://ai.google.dev/docs
- xAI: (provide when available)

**Article Extraction:**
- Readability: https://github.com/buriy/python-readability
- Trafilatura: https://trafilatura.readthedocs.io/

**Markdown Rendering:**
- Rich (for terminal): https://rich.readthedocs.io/
- Python-Markdown: https://python-markdown.github.io/

---

## Appendix: Design Decisions Log

**Why file-based instead of database?**
- User control (everything is editable)
- Simplicity (no DB setup/migration)
- Portability (entire config is text files)
- Transparency (users can inspect/debug directly)

**Why no retry logic for extraction?**
- Keep it simple for v1
- Browser fallback is good enough
- Avoid complexity of multiple extraction strategies

**Why 30-day rolling window?**
- Balance between history and storage
- Longer than typical "reading backlog"
- Users can manually archive runs if needed

**Why Textual over other TUI frameworks?**
- Built on Rich (powerful terminal rendering)
- Modern Python async support
- Active development and documentation
- Clean API for split-pane layouts

**Why three scouts instead of one or five?**
- Three provides good diversity without redundancy
- Each scout has clear differentiated role
- Manageable execution time (3 * 45min = ~2 hours worst case)
- More scouts = diminishing returns + longer runs

**Why orchestrator generates prompts instead of using static templates?**
- Allows dynamic adaptation to preferences
- Custom prompts can be contextually blended
- Orchestrator can optimize prompt distribution across scouts
- More flexible than static substitution

**Why curator doesn't see saved articles?**
- Avoid context window bloat (90 articles from scouts is already substantial)
- Primary signal should be stated preferences (not inferred)
- Saved articles are for user reference, not ranking input
- Keep curator focused and fast

**Why no tags for v1?**
- Tags add complexity (UI, persistence, filtering)
- Core value is discovery and reading, not organization
- Can add in v2 once core workflow is proven
- Topics in preferences serve similar purpose

**Why international orange (#FF4F00)?**
- Space exploration theme (Kepler mission)
- High visibility accent color
- Not overused in terminal apps
- Conveys energy and discovery

**Why require TUI open for scheduled runs?**
- Simpler than daemon process
- User likely has terminal open if they use Kepler
- Avoids system service complexity
- v1 constraint (can add background mode in v2)

---

## Implementation Status (Updated: 2026-01-16)

### Completed Features

**Core Infrastructure:**
- [x] Project structure with `src/kepler/` package layout
- [x] Pydantic-based settings with environment variable loading
- [x] Kepler home initialization (`~/.kepler/` directory structure)
- [x] Logging configuration with file output to `~/.kepler/logs/`
- [x] 30-day rolling cleanup of old runs

**Agent System:**
- [x] Orchestrator Agent (Claude Sonnet) - generates scout prompts from preferences
- [x] Curator Agent (Claude Sonnet) - synthesizes scout outputs into top 10
- [x] X Scout (xAI grok-beta with x_search tool) - searches X/Twitter
- [x] OpenAI Deep Research Scout (o3-deep-research model)
- [x] Gemini Deep Research Scout (deep-research-pro-preview-12-2025 agent)
- [x] Base scout class with blacklist filtering and JSON parsing

**Discovery Pipeline:**
- [x] DiscoveryRunner orchestrating full pipeline
- [x] Parallel scout execution via `asyncio.gather()`
- [x] Progress callbacks for TUI status updates
- [x] Run output persistence (JSON files per run)

**Article Extraction:**
- [x] HTTP fetcher with httpx (async)
- [x] Content extraction via trafilatura
- [x] Markdown conversion with markdownify
- [x] Article cache manager

**TUI (Textual):**
- [x] Main app with 40/60 split pane layout
- [x] Article list pane with selection highlighting
- [x] Reader pane with fixed header and scrollable content
- [x] Header bar with version and run status
- [x] Footer bar with context-sensitive shortcuts
- [x] Splash screen with ASCII art logo
- [x] Help screen with keyboard shortcuts
- [x] Run discovery dialog with custom prompt input
- [x] See-less feedback dialog

**User Features:**
- [x] All keyboard shortcuts (navigation, triage, actions)
- [x] Save articles to `SavedArticles.md`
- [x] See-less feedback with Haiku-generated preferences
- [x] Open in browser (single and bulk)
- [x] Copy URL and markdown link to clipboard

**Templates:**
- [x] Orchestrator system prompt
- [x] Curator system prompt
- [x] Scout templates (X, OpenAI, Gemini)
- [x] Default Preferences.md

### Scout Status

| Scout | Status | Notes |
|-------|--------|-------|
| **X Scout (xAI)** | ✅ Working | Uses grok-beta with x_search tool. Requires `GRPC_DNS_RESOLVER=native` for IPv4 on corporate networks. |
| **OpenAI Deep Research** | ⏳ Pending Verification | Requires organization verification for `o3-deep-research` model. Code is implemented and ready. |
| **Gemini Deep Research** | ✅ Working | Uses Interactions API with `deep-research-pro-preview-12-2025` agent. Requires explicit certifi SSL bundle. |

### SSL/Network Configuration

The application supports corporate proxy environments with custom SSL certificates:

**Settings (via `.env`):**
```bash
KEPLER_VERIFY_SSL=true
KEPLER_SSL_CERT_PATH=/path/to/corporate-certs.pem
```

**Per-Scout SSL Handling:**

| Scout | SSL Method | Reason |
|-------|-----------|--------|
| X Scout (xAI) | gRPC env vars (`GRPC_DEFAULT_SSL_ROOTS_FILE_PATH`) | xAI SDK uses gRPC which respects these env vars |
| OpenAI | Custom httpx client with cert path | OpenAI SDK accepts `http_client` parameter |
| Gemini | Custom httpx client with `certifi.where()` | Gemini requires explicit certifi bundle to avoid SSL context issues in Textual workers |
| Anthropic (Orchestrator/Curator) | Custom httpx client with cert path | Anthropic SDK accepts `http_client` parameter |
| Article Fetcher | Custom httpx client with cert path | Direct httpx usage |

**Important:** Gemini Deep Research does NOT use the custom corporate certificate. Testing revealed that Google's API endpoints work with standard SSL verification (certifi), and using the corporate cert actually breaks the connection. The scout explicitly uses `certifi.where()` for consistent behavior across runtime contexts.

### Outstanding Issues

1. **OpenAI Deep Research Scout**: Requires organization verification at https://platform.openai.com/settings/organization/general to access `o3-deep-research` model. Once verified, the scout should work as implemented.

2. **Timezone Handling**: Fixed. Both timezone-aware and timezone-naive datetimes are now handled correctly in `article.py` and `time_helpers.py`.

### Known Limitations (v1)

- Scheduled runs require TUI to be open (not a background daemon)
- No retry logic for failed extractions (browser fallback is used)
- No search/filter in current inbox
- Cannot edit preferences from within TUI (use external editor)
- No undo for "see less" (manually edit Preferences.md)
- No persistent scroll position within articles

### File Structure (Implemented)

```
~/.kepler/
├── .env                          # API keys
├── Preferences.md                # User preferences
├── SavedArticles.md              # Saved articles history
├── schedule.json                 # Scheduled runs config
├── templates/
│   ├── orchestrator.md
│   └── curator.md
├── scouts/
│   ├── x-scout/
│   │   ├── template.md
│   │   └── config.json
│   ├── deepresearch-openai/
│   │   ├── template.md
│   │   └── config.json
│   └── deepresearch-gemini/
│       ├── template.md
│       └── config.json
├── logs/
│   └── kepler-YYYYMMDD.log       # Daily log files
└── runs/
    └── YYYY-MM-DDTHH-MM-SSZ/     # Per-run outputs
        ├── orchestrator-output.json
        ├── scout-x.json
        ├── scout-openai.json
        ├── scout-gemini.json
        ├── curator-output.json
        ├── state.json
        └── cache/
            └── article-{rank}.md
```

### Development Notes

**Running the Application:**
```bash
cd /Users/wbaker008/Dev/kepler-reader
python -m kepler
```

**Dependencies:**
- Installed via `pip install -e .` (editable install)
- Key packages: textual, anthropic, openai, google-genai, xai-sdk, trafilatura, httpx, certifi

**Debugging:**
- Logs are written to `~/.kepler/logs/kepler-YYYYMMDD.log`
- Use `logger.warning()` for visibility during debugging (INFO level is default)

---

**End of Specification**

This document should be treated as the source of truth for Kepler v0.1.0 development. Any ambiguities or questions should be resolved by referring back to the product philosophy and user mental model sections.

For questions or clarifications, contact the product team.
