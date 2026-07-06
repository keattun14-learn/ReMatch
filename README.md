# ReMatch - match, rematch, give

A lightweight multi-agent styling assistant that helps you wear what you already own,
and closes the loop by routing clothes you no longer wear to a nearby charity shop -
or sourcing what you are missing from one.

Built with Google's Agent Development Kit (ADK) inside the Google Antigravity IDE.

**Track: Agents for Good** (circular fashion / textile-waste reduction)

---

## The problem

Textile waste is one of the fastest-growing waste streams, and a large share of it is
clothing that is still perfectly wearable. Two everyday frictions keep clothes out of use:

1. People own plenty but do not know how to combine it, so they buy more.
2. When they do clear out their wardrobe, donating or sourcing second-hand is a hassle,
   so items go to landfill instead of a charity shop.

ReMatch tackles both: it helps you style outfits from what you have, then makes reuse a
one-tap action.

## Why agents

This problem needs *reasoning plus action*, not a chatbot answer. An agent can take a
vague cue ("something for autumn"), decide what to search for, retrieve real outfit
references from the live web, then hand off to a second specialist that finds real local
charity shops and drafts a ready-to-send message. Each step involves a decision and a tool
call - exactly what agents are for.

## Solution & architecture

ReMatch is a three-part multi-agent system. A root orchestrator routes the user through
the flow and calls two specialist agents (each wrapped as an `AgentTool`) plus one custom
tool.

```
                         User  (via adk web UI)
                              |
                    root_agent (orchestrator, ADK)
                    /            |             \
     AgentTool(outfit_agent)  AgentTool(charity_agent)  build_mailto_link()
        |                        |                          |
   google_search           google_search              custom tool:
   3-5 outfit links        5 nearby shops             validates + builds
                           + warm draft note          clickable mailto: link

   ---------------------------------------------------------------------
   Security layer:  .env API keys  .  input validation  .  scoped tools
```

- **`outfit_match_agent`** - takes a style cue (color, season, trend, formality, key item,
  star sign, or gender preference) and uses `google_search` to return 3-5 real, viewable
  outfit ideas with links. If no cue is given, it picks one from the season or a trend.
- **`charity_match_agent`** - finds the 5 closest charity shops for the user's postcode and
  drafts a warm NEED (source) or GIVE (donate) message.
- **`build_mailto_link`** - a custom tool that validates the shop email, caps field lengths,
  and returns a safe, clickable `mailto:` link.

> Design note: Google's built-in `google_search` tool must be the only tool on an agent, so
> each search agent is kept single-tool and wrapped as an `AgentTool` on the orchestrator.
> This is the supported ADK pattern for using a built-in tool inside a multi-agent system.

## Course concepts demonstrated

1. **Multi-agent system (ADK)** - an orchestrator coordinating two specialist sub-agents
   plus a custom tool. *(see `rematch/agent.py`)*
2. **Security features** - the API key is loaded from `.env` and never hard-coded; the
   custom tool validates the recipient email and caps input lengths before building a link.
3. **Antigravity** - the whole project was built and recorded inside the Antigravity IDE
   *(see the video)*.

Bonus: clever use of an existing toolset - one built-in `google_search` grounding tool
powers both the outfit and charity agents.

## Setup

Prerequisites: Python 3.10+ and a free Gemini API key from
https://aistudio.google.com/apikey

```bash
# 1. Install the Agent Development Kit
pip install google-adk

# 2. Add your key
#    Copy rematch/.env.example to rematch/.env and paste your key in.

# 3. Run the built-in ADK web UI from the project root
adk web
```

Then open the URL ADK prints (usually http://localhost:8000), select **rematch** in the
top-left agent dropdown, and start chatting. Try:

- `A smart-casual autumn outfit, unisex`
- then `I want to GIVE a wool coat`
- then give a postcode when asked, pick a shop, and watch it draft the message + link.

## Project structure

```
rematch_project/
  rematch/
    __init__.py        # exposes the agent to `adk web`
    agent.py           # all three agents + the custom tool (commented)
    .env.example       # copy to .env and add your key
  requirements.txt
  .gitignore           # keeps .env out of the repo
  README.md
```

## Safety & privacy notes

- No API keys or secrets are stored in the code; `.env` is git-ignored.
- Location is only used to find nearby shops and is never stored.
- The agent drafts messages but never sends them - the user always reviews and clicks send.

## Future work

- Real geolocation and a maps API for exact shop distances.
- Outfit image thumbnails instead of links.
- More send channels (Facebook, shop contact forms) beyond email.
