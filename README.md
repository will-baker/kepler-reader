# Kepler - AI-Curated Article Discovery TUI

A terminal-based article discovery and reading application that uses multiple AI agents to curate personalized long-form content. Kepler orchestrates three "scout" agents (X/Twitter via xAI, OpenAI Deep Research, Gemini Deep Research) to find high-quality articles, then synthesizes their findings into a top 10 personalized reading list.

## Features

- **AI-Powered Curation**: Orchestrator and curator agents use Claude Sonnet to understand your preferences and rank articles
- **Multi-Source Discovery**: Three specialized scout agents search X/Twitter, OpenAI Deep Research, and Gemini Deep Research in parallel
- **Distraction-Free Reading**: Split-pane TUI interface optimized for terminal-based reading
- **File-First Architecture**: All configuration as editable Markdown/JSON files in `~/.kepler/`
- **User Feedback Loop**: "See less" feedback system learns from your triaging
- **Scheduled Runs**: Automatic discovery runs on custom schedules
- **Article Extraction**: Clean markdown extraction from web content
- **Saved Articles**: Persistent history of articles you want to keep

## Installation

### Requirements
- Python 3.10 or higher
- API keys for: Anthropic, OpenAI, Google Generative AI, xAI

### Setup

1. Clone the repository:
```bash
git clone https://github.com/yourusername/kepler-reader
cd kepler-reader
```

2. Install dependencies:
```bash
python3 -m pip install -e .
```

3. Create a `.env` file with your API keys:
```bash
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...
GOOGLE_API_KEY=...
XAI_API_KEY=...
```

4. Run Kepler:
```bash
python3 -m kepler
```

On first run, Kepler will initialize `~/.kepler/` with default configuration, templates, and preferences.

## Usage

### Main Interface

```
┌─────────────────────────────────────────────────────────────────┐
│ KEPLER v0.1.0          Last run: 2h ago       Article 3/10 read │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  LIST (40%)              │  READER (60%)                        │
│  ═════════════════════════════════════════════════════════════  │
│  The Year in LLMs        │  The Year in LLMs                    │
│  simonwillison.net│8d│15m│  Simon Willison | 2025-12-28        │
│                          │  Reading time: 15 min                │
│  AI Economic Bubbles     │  https://simonwillison.net/2025/...  │
│  stratechery.com│2d│22m  │  ════════════════════════════════   │
│                          │  Comprehensive LLM retrospective...  │
│  Defence AI Apps         │  [Article content scrolls here...]   │
│  warontherocks.com│4d│18m│                                      │
│                          │                                      │
├─────────────────────────────────────────────────────────────────┤
│ ↑/↓:navigate  s:save  a:see less  o:open  R:run  ?:help        │
└─────────────────────────────────────────────────────────────────┘
```

### Keyboard Shortcuts

**Navigation**
- `↑` / `↓` - Navigate articles (list) or scroll content (reader)
- `←` / `→` - Switch between list and reader panes
- `n` - Next article

**Actions**
- `s` - Save article to SavedArticles.md
- `a` - "See less" feedback (deprioritize topic/author/publisher)
- `o` - Open current article in browser
- `O` - Open all 10 articles in browser tabs
- `c` - Copy URL to clipboard
- `C` - Copy as markdown link

**System**
- `R` - Run new discovery (with optional custom prompt)
- `?` - Show help screen
- `q` - Quit

## Configuration

All configuration lives in `~/.kepler/`:

- **Preferences.md** - Your interests, preferred authors, topics to deprioritize
- **SavedArticles.md** - Articles you've saved (append-only)
- **schedule.json** - Scheduled discovery runs (e.g., daily at 6am)
- **templates/** - System prompts for agents (can be customized)
- **scouts/** - Scout-specific templates and configuration
- **runs/** - Historical discovery runs (auto-pruned after 30 days)

### Preferences.md Structure

```markdown
# Kepler Preferences

## Topics of Interest
- AI & Machine Learning
- Defence & Security
- Economics

## Prioritize

### Authors
- Simon Willison
- Ben Thompson

### Publishers
- Stratechery
- War on the Rocks

## Deprioritize

### Topics
- Bitcoin, web3, cryptocurrency

[... more sections ...]
```

### Schedule Configuration

Enable automatic discovery runs by editing `schedule.json`:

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
      "custom_prompt": "focus on deep dives over the last 30 days"
    }
  ]
}
```

## How It Works

### Discovery Pipeline

1. **Orchestrator Agent** reads your `Preferences.md` and generates three specialized prompts
2. **Scout Agents** (X, OpenAI, Gemini) run in parallel, each returning 30 ranked articles
3. **Curator Agent** synthesizes ~90 articles into a personalized top 10
4. **Extraction** fetches and converts article content to clean markdown
5. **Results** are saved and ready to read in the TUI

### Article Curation

The curator agent ranks articles based on:
- Your stated preferences (primary signal)
- Scout consensus (found by multiple scouts = stronger)
- Author/publisher preferences
- Content depth and originality
- Diversity of perspectives

### Feedback Loop

"See less" feedback helps tune future runs:
- Select topic, author, or publisher to deprioritize
- Claude Haiku generates preference lines
- Appended to Preferences.md Deprioritize section
- Next discovery run considers these preferences

## Project Structure

```
kepler-reader/
├── src/kepler/
│   ├── agents/           # Orchestrator, curator, scouts
│   ├── config/           # Settings, initialization
│   ├── discovery/        # Runner, scheduler, cleanup
│   ├── extraction/       # Article fetching & parsing
│   ├── feedback/         # "See less" feedback handler
│   ├── models/           # Pydantic data models
│   ├── persistence/      # File I/O (preferences, saved articles)
│   ├── tui/              # Textual-based UI
│   └── utils/            # Helpers (time, clipboard, browser)
│
├── templates/            # Default configuration templates
├── pyproject.toml        # Project metadata & dependencies
└── README.md            # This file
```

## Technologies

- **TUI Framework**: Textual (built on Rich)
- **API Clients**: Anthropic, OpenAI, Google, xAI official SDKs
- **Article Extraction**: trafilatura + markdownify
- **HTTP**: httpx with async support
- **Data Validation**: Pydantic v2
- **Config**: Environment variables + JSON/Markdown files

## Development

### Running Tests

```bash
python3 -m pytest tests/
```

### Code Style

The project follows PEP 8 with Black formatting (configured in pyproject.toml).

## Known Limitations (v0.1.0)

- Scheduled runs require the TUI to be open (not a background daemon)
- No persistent scroll position within articles
- Limited retry logic for failed extractions
- No full-text search across saved articles

## Roadmap

### v0.2
- Background daemon mode for scheduled runs
- Search and filter in saved articles
- Reading statistics and analytics
- Dark mode improvements

### v0.3
- Browser extension for bookmarking
- Integration with Obsidian/Notion
- Multi-user support
- Learning-based ranking refinement

## Contributing

This is a personal project. If you want to adapt it for your own use:

1. Fork and customize `templates/Preferences.md` with your interests
2. Adjust scout templates in `templates/scouts/`
3. Set up your API keys in `.env`
4. Run and enjoy personalized article curation!

## License

MIT License - see LICENSE file for details

## Acknowledgments

- **Anthropic** for Claude and the API
- **OpenAI** for Deep Research capabilities
- **Google** for Gemini Deep Research
- **xAI** for Grok and X search integration
- **Textual** for the TUI framework
- **Rich** for terminal rendering

## Support

For issues or questions, check the CLAUDE.md specification file in the repository for detailed architecture documentation.

---

Built with ❤️ for distraction-free, AI-curated reading.
