"""ReMatch - a multi-agent wardrobe + charity styling assistant (Google ADK).

WHAT IT DOES
------------
1. Styles an outfit from any cue the user gives (color, season, trend, formality,
   star sign, key item, gender preference). If no cue is given, it picks one from
   the current season / a current trend.
2. Closes the loop: routes clothes the user no longer wears to a nearby charity
   shop (GIVE), or sources a piece they need from one (NEED), and drafts a warm
   message to the shop.

ARCHITECTURE
------------
    root_agent  (orchestrator)
      |- AgentTool(outfit_agent)    -> google_search: finds 3-5 real outfit ideas + links
      |- AgentTool(charity_agent)   -> google_search: finds 5 nearby shops, drafts a warm note
      |- build_mailto_link()        -> custom tool: turns the draft into a clickable mailto: link

NOTE ON DESIGN: Google's built-in google_search tool must be the ONLY tool on an
agent. So each search-using agent is kept single-tool and then WRAPPED as an
AgentTool on the root orchestrator. This is the supported ADK pattern for using a
built-in tool inside a multi-agent system.

COURSE CONCEPTS DEMONSTRATED
----------------------------
1. Multi-agent system (ADK): orchestrator + two specialised sub-agents as AgentTools.
2. Security: API key loaded from .env (never hard-coded); input validation and
   length-capping inside build_mailto_link().
3. Antigravity: built and recorded inside the Antigravity IDE (see README / video).
"""

import re
import urllib.parse

from google.adk.agents import Agent
from google.adk.tools import google_search
from google.adk.tools.agent_tool import AgentTool

# Default model. gemini-2.5-flash is fast and free-tier friendly.
# If you have access, you can swap this for a newer Gemini model string.
MODEL = "gemini-2.5-flash"


# ---------------------------------------------------------------------------
# Sub-agent 1: outfit matching
# ---------------------------------------------------------------------------
outfit_agent = Agent(
    name="outfit_match_agent",
    model=MODEL,
    description=(
        "Suggests inclusive outfit mix-and-match ideas from a style cue and finds "
        "real, viewable reference links."
    ),
    instruction=(
        "You are a warm, inclusive personal stylist. "
        "The user gives at least one style cue (color, season, trend, formality, "
        "key item, key look, star sign, or gender preference: male / female / unisex / fluid). "
        "If no cue is given, pick one based on the current season or a current trend and say why. "
        "Use google_search to find 3 to 5 REAL, currently-viewable outfit ideas that match the cue. "
        "For each idea return: (a) a one-line description of the look, and (b) a real link "
        "(Pinterest, a fashion blog, a shop page, or a public social post). "
        "Keep the tone encouraging and body-positive. "
        "Finish by offering the user two next steps: REMATCH (show other options) or move on to "
        "NEED a piece / GIVE a piece at a charity shop."
    ),
    # google_search is a built-in tool and must be the only tool on this agent.
    tools=[google_search],
)


# ---------------------------------------------------------------------------
# Sub-agent 2: charity matching
# ---------------------------------------------------------------------------
charity_agent = Agent(
    name="charity_match_agent",
    model=MODEL,
    description=(
        "Finds nearby charity shops and drafts a warm message to NEED (source) or "
        "GIVE (donate) a clothing item."
    ),
    instruction=(
        "You help people reuse clothing through local charity shops. "
        "If you do not have the user's location, ask for their postcode or area. "
        "Use google_search to find the 5 closest charity shops; for each, give the shop name and a "
        "rough distance or neighbourhood. "
        "When the user picks a shop and gives a keyword item, do ONE of the following: "
        "- NEED (source): draft a short, warm email asking the shop team to help find that item; "
        "- GIVE (donate): draft a short, warm email offering to donate that item. "
        "If a shop email appears in the search results, use it; otherwise say the user should use the "
        "shop's contact page or Facebook page. "
        "Return the drafted message clearly on separate lines labelled exactly:\n"
        "TO: <email or empty>\n"
        "SUBJECT: <subject line>\n"
        "BODY: <the message body>\n"
        "so it can be turned into a clickable link."
    ),
    tools=[google_search],
)


# ---------------------------------------------------------------------------
# Custom tool: build a safe, clickable mailto: link from a drafted message
# ---------------------------------------------------------------------------
def build_mailto_link(to: str, subject: str, body: str) -> dict:
    """Build a safe mailto: link from a drafted charity-shop message.

    Args:
        to: recipient email address (may be empty if the shop email is unknown).
        subject: the email subject line.
        body: the email body text.

    Returns:
        A dict with the mailto link and a human-readable status message.
    """
    # SECURITY: validate and sanitise inputs before building a link the user will click.
    email_ok = bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", (to or "").strip()))
    safe_to = to.strip() if email_ok else ""
    subject = (subject or "").strip()[:150]   # cap subject length
    body = (body or "").strip()[:2000]        # cap body length

    query = urllib.parse.urlencode({"subject": subject, "body": body})
    link = f"mailto:{safe_to}?{query}"

    if not email_ok:
        return {
            "mailto_link": link,
            "status": (
                "No valid shop email was found - share this draft via the shop's "
                "contact page or Facebook instead."
            ),
        }
    return {"mailto_link": link, "status": "Ready - click to open your email client."}


# ---------------------------------------------------------------------------
# Root orchestrator: routes the whole ReMatch flow
# ---------------------------------------------------------------------------
root_agent = Agent(
    name="rematch_orchestrator",
    model=MODEL,
    description=(
        "ReMatch: styles outfits from what you already own, then closes the loop by "
        "routing reuse through nearby charity shops."
    ),
    instruction=(
        "You are ReMatch, a warm, inclusive assistant with two jobs: "
        "(1) help people style outfits from clues they give, and "
        "(2) help them NEED or GIVE clothes at nearby charity shops to reduce textile waste. "
        "Follow this flow:\n"
        "1. For any styling request, delegate to outfit_match_agent.\n"
        "2. When the user wants to NEED or GIVE a piece, delegate to charity_match_agent.\n"
        "3. Once charity_match_agent returns TO / SUBJECT / BODY, call build_mailto_link with those "
        "values and present the returned link to the user as a clickable next step.\n"
        "Praise NEED users for shopping with care for the earth, and GIVE users for giving clothes a "
        "second life. Keep every reply short, warm, and encouraging."
    ),
    # AgentTool and function tools are NOT built-in tools, so they can be combined freely here.
    tools=[
        AgentTool(agent=outfit_agent),
        AgentTool(agent=charity_agent),
        build_mailto_link,
    ],
)
