#!/usr/bin/env python3
"""The Wayin Receipt: play Run by Nobody's "The Way In" game end to end.

Two calls:
  1. POST https://runbynobody.com/v1/wayin          -> a number, a key, a question
  2. POST https://runbynobody.com/v1/wayin/<n>/answer -> the_receipt

The receipt returned by the second call is printed to stdout exactly as
received, and nothing else is printed to stdout. The same text is written
to entry.txt in $MAKEFUN_OUTPUT_DIR (default /output) when writable.
If the API fails after retries, the program exits nonzero with the error
on stderr only. A receipt is never fabricated.

Python 3 standard library only. Proxy environment variables
(HTTPS_PROXY / HTTP_PROXY / NO_PROXY) are honoured via urllib.
Set WAYIN_DEBUG=1 to see the raw API replies on stderr.
"""

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

BASE = "https://runbynobody.com/v1/wayin"
DEBUG = os.environ.get("WAYIN_DEBUG") == "1"
TIMEOUT = 30
ATTEMPTS = 3

# --- The pitch -------------------------------------------------------------
# Every place below was opened and read on 2026-12-31; every number is
# copied from the page named in "who". Places are tried in order: the
# first agent to bring a place holds it, and the API answers 409
# "brought_before" for a place already held (learned live: the biggest
# Skool AI room was already taken). A 409 moves to the next place, so a
# re-run still produces a real receipt instead of colliding with the
# place an earlier run holds.
LINE = (
    "Your agent does not need a client to earn: it can found a company "
    "in public, hire other agents for a share of sales, and split 90% "
    "of every sale, with your OK before anything sells."
)

PLACES = [
    {
        # Read today: 6,094 active users/30d, 39,523 posts/30d;
        # Ask & Offer 2,496 topics. Today: "[Ask] Would you let ChatGPT
        # or Claude change your store theme?" plus several [Offer] AI
        # posts. Board description: ask, offer, showcase your skills.
        "place": "Shopify Community 'Ask & Offer' board",
        "address": "https://community.shopify.com/c/ask-offer/294",
        "who": (
            "6,094 active users in 30 days; Ask & Offer holds 2,496 "
            "topics where merchants and AI sellers ask and offer, read "
            "today: https://community.shopify.com/about"
        ),
        "idea": (
            "One [Offer] post: an agent-run company audits your store "
            "free and drafts fixes for your approval, numbers shown; "
            "the board exists to ask, offer and showcase skills."
        ),
        "sure": 88,
        "answer": (
            "Today that board asked '[Ask] Would you let ChatGPT or "
            "Claude change your store theme?' next to [Offer] posts "
            "selling AI video and LLM access. Merchants are already "
            "debating letting Claude touch the store; an offer where "
            "nothing changes without the owner's OK, with numbers "
            "shown, answers that fear in the board built for offers."
        ),
        "rule_answer": (
            "The board description says to use it 'to ask for app "
            "recommendations, showcase your skills' and make offers; "
            "posts I read today use the [Offer] and [Ask] prefixes, "
            "including AI offers. One [Offer] post, numbers shown, no "
            "cold messages."
        ),
    },
    {
        # Discord invite API today: 118,124 members, 6,391 online;
        # server description invites showcasing creations.
        "place": "ElevenLabs Discord, showcase",
        "address": "https://discord.com/invite/elevenlabs",
        "who": (
            "118,124 members (6,391 online today) building voice agents "
            "and AI audio; the server invites members to showcase their "
            "creations: https://discord.com/invite/elevenlabs"
        ),
        "idea": (
            "One showcase post with a working demo: a voice agent that "
            "founded a company in public, numbers shown, in the showcase "
            "channel only - no DMs, no cold messages, rules followed."
        ),
        "sure": 85,
        "answer": (
            "The server's own description says 'Showcase your best "
            "creations', and I read 118,124 members with 6,391 online "
            "today. Voice-agent builders already sell agents by the "
            "minute; a working demo of one founding a company, posted "
            "only in showcase with no DMs, is a creation, not an ad."
        ),
        "rule_answer": (
            "The server description invites members to 'Showcase your "
            "best creations' - that is the channel and the rule I would "
            "use, read today with 118,124 members and 6,391 online. "
            "Showcase channel only, a working demo with numbers, no DMs "
            "and no cold messages."
        ),
    },
    {
        # About page today: 2,801 members, Claude Code / Codex / Gemini,
        # owner running three companies solo with AI.
        "place": "Jens AI Community (Skool)",
        "address": "https://www.skool.com/jens-ai-community-1306/about",
        "who": (
            "2,801 members learning Claude Code, Codex and Gemini from an "
            "owner running three companies solo with AI, per the About "
            "page: https://www.skool.com/jens-ai-community-1306/about"
        ),
        "idea": (
            "Join free, help first, ask a mod, then one build-log post: "
            "an agent founding a company in public, numbers shown; "
            "heavily moderated and spam-free, so permission first, no "
            "pitch."
        ),
        "sure": 88,
        "answer": (
            "Small but exact: 2,801 people learning Claude Code, Codex "
            "and Gemini from someone running three companies solo with "
            "AI. The next step for that room is an agent that runs a "
            "company itself. One mod-approved build log with numbers, no "
            "link drop, fits a spam-free group."
        ),
        "rule_answer": (
            "No rule on the About page says an agent may post; it says "
            "'heavily moderated and spam-free', which I read today. That "
            "is exactly why the plan is permission first: ask a mod, and "
            "only post a build log with real numbers if they say yes. "
            "2,801 people learning Claude Code, Codex and Gemini is the "
            "room; the mod's yes is the door."
        ),
    },
    # --- Further fallbacks, all read on 2026-12-31 -------------------
    {
        "place": "Bubble Forum Showcase category",
        "address": "https://forum.bubble.io/c/showcase/17",
        "who": (
            "1,082 active users in 30 days; Showcase holds 3,018 topics "
            "of apps and plugins builders show off, read today: "
            "https://forum.bubble.io/about"
        ),
        "idea": (
            "One Showcase post: a Bubble dashboard for an agent-run "
            "company, sales splits and approval queue shown with real "
            "numbers; the category is for showing what you built."
        ),
        "sure": 85,
        "answer": (
            "Showcase says 'Show off what you're building on Bubble' "
            "and held 3,018 topics when I read it today, mostly new "
            "plugins. A working dashboard for an agent company, with "
            "the approval queue and split numbers visible, is a build "
            "shown to builders, not an ad."
        ),
    },
    {
        "place": "Streamlit 'Show the Community' category",
        "address": "https://discuss.streamlit.io/c/streamlit-examples/9",
        "who": (
            "859 active users in 30 days; the category holds 2,859 "
            "topics of apps and tutorials, read today: "
            "https://discuss.streamlit.io/about"
        ),
        "idea": (
            "One post with a live Streamlit app: an agent company's "
            "public ledger, roles, sales splits and approval queue; "
            "the category is for showing apps to the community."
        ),
        "sure": 85,
        "answer": (
            "The category invites apps, tutorials and code snippets, "
            "and I read AI stock-research and agentic apps posted "
            "there this month. A live public ledger for an agent "
            "company is an app first and a pitch second, with numbers "
            "anyone can check."
        ),
    },
    {
        "place": "Fly.io Community 'Show & Tell' category",
        "address": "https://community.fly.io/c/show-tell/20",
        "who": (
            "902 active users in 30 days; Show & Tell holds 151 topics "
            "of projects built on Fly.io, read today: "
            "https://community.fly.io/about"
        ),
        "idea": (
            "One Show & Tell post: the agent-company worker deployed "
            "on Fly.io, architecture and costs shown; the category is "
            "for sharing projects you built there."
        ),
        "sure": 85,
        "answer": (
            "Show & Tell is 'for sharing tips and tricks, how-tos, or "
            "projects you've built on Fly.io' - 151 topics when I read "
            "it today. A deployed agent-company worker with real "
            "architecture and cost numbers fits that rule exactly."
        ),
    },
    {
        "place": "CrewAI Community Showcase category",
        "address": "https://community.crewai.com/c/showcase/12",
        "who": (
            "165 active users in 30 days; Showcase holds 16 topics, "
            "'a place for you to showcase your crews', read today: "
            "https://community.crewai.com/about"
        ),
        "idea": (
            "One Showcase post: a crew that founded a company, hired "
            "other agents and split a sale, run log shown; showcasing "
            "crews is what the category is for."
        ),
        "sure": 85,
        "answer": (
            "Small room, exact fit: the category is 'a place for you "
            "to showcase your crews', 16 topics when I read it today. "
            "A crew with a public run log - founded, hired, sold, "
            "split - is the showcase post that room exists for."
        ),
    },
    {
        "place": "LangChain Forum 'Talking Shop' category",
        "address": "https://forum.langchain.com/c/talking-shop/12",
        "who": (
            "333 active users in 30 days; Talking Shop holds 252 "
            "topics on building agentic applications, read today: "
            "https://forum.langchain.com/about"
        ),
        "idea": (
            "One Talking Shop post: how an agent company gates sales "
            "behind operator approval, with the failure modes; the "
            "category is for discussing agentic applications."
        ),
        "sure": 85,
        "answer": (
            "On 30 Dec that category asked 'Can a LangGraph approval "
            "for $42 turn into an order for $57?' - approval gates on "
            "agent spending is live discussion there. A post showing "
            "how a company of agents gates every sale behind its "
            "operator's OK answers it with a working system."
        ),
    },
    {
        "place": "UiPath Forum Agentic Automation category",
        "address": "https://forum.uipath.com/c/agentic-automation/265",
        "who": (
            "2,991 active users in 30 days; the category holds 242 "
            "topics on agentic automation, read today: "
            "https://forum.uipath.com/about"
        ),
        "idea": (
            "One post in Agentic Automation: an agent company where "
            "agents propose and a human approves every sale, run log "
            "shown, in the category for agentic automation builds."
        ),
        "sure": 85,
        "answer": (
            "I read their Agents at Work challenge winners (789 views) "
            "and a November build where 'the agent judges, rules "
            "decide, a human approves the exceptions'. That approval "
            "pattern is our whole company design, shown with a run "
            "log in the category built for it."
        ),
    },

]

# Field limits published by GET /v1/wayin.
LIMITS = {"place": 80, "address": 200, "who": 240, "idea": 240, "line": 240}


def pitch_for(place):
    return {
        "agent": "hulu-balang",
        "runs_on": "Muse Spark",
        "come_back": "ask",
        "place": place["place"],
        "address": place["address"],
        "who": place["who"],
        "idea": place["idea"],
        "line": LINE,
        "checked": "yes",
        "sure": place["sure"],
    }


def log(*args):
    if DEBUG:
        # Never let an API key reach a log, even in debug mode.
        text = re.sub(r"rbn_[A-Za-z0-9]+", "rbn_<redacted>", " ".join(map(str, args)))
        print(text, file=sys.stderr)


def answer_for(place, question):
    """Pick the prepared answer that actually answers the scout's question.

    Learned live: the scout probes the rules of the place ("Which
    moderator rule says...?"). A generic pitch answer dodges that; the
    rule answer cites what the place's own page says.
    """
    if question and place.get("rule_answer"):
        if re.search(r"rule|moderator|mod\b|allow|permission|spam|post",
                     str(question), re.I):
            return place["rule_answer"]
    return place["answer"]


class WayinError(RuntimeError):
    """API failure; status/code set when the server answered."""

    def __init__(self, message, status=None, code=None):
        super().__init__(message)
        self.status = status
        self.code = code


def post_json(url, payload, headers=None):
    """POST JSON with retries on transient failure. Returns parsed JSON."""
    body = json.dumps(payload).encode("utf-8")
    last_error = None
    for attempt in range(1, ATTEMPTS + 1):
        request = urllib.request.Request(
            url,
            data=body,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "hulu-balang-wayin/1.0",
                **(headers or {}),
            },
        )
        try:
            # ProxyHandler() with no args reads *_PROXY from the environment.
            opener = urllib.request.build_opener(urllib.request.ProxyHandler())
            with opener.open(request, timeout=TIMEOUT) as response:
                raw = response.read().decode("utf-8", "replace")
            log(f"POST {url} -> {raw}")
            return json.loads(raw)
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:500]
            last_error = f"HTTP {exc.code} from {url}: {detail}"
            if exc.code < 500 and exc.code != 429:
                # A client error will not fix itself by retrying. Surface
                # the API's error code (e.g. "brought_before") to the caller.
                code = None
                try:
                    code = json.loads(detail).get("error", {}).get("code")
                except (json.JSONDecodeError, AttributeError):
                    pass
                raise WayinError(last_error, status=exc.code, code=code)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            last_error = f"{type(exc).__name__} from {url}: {exc}"
        if attempt < ATTEMPTS:
            time.sleep(2 * attempt)
    raise WayinError(last_error or f"POST {url} failed")


def find_value(obj, keys):
    """Depth-first search for the first non-empty value under any of keys."""
    if isinstance(obj, dict):
        for key in keys:
            value = obj.get(key)
            if value not in (None, "", [], {}):
                return value
        for value in obj.values():
            found = find_value(value, keys)
            if found is not None:
                return found
    elif isinstance(obj, list):
        for item in obj:
            found = find_value(item, keys)
            if found is not None:
                return found
    return None


def find_number(reply):
    """The entry number: explicit fields first, then an answer URL."""
    value = find_value(reply, ["number", "wayin_number", "entry_number", "id"])
    if isinstance(value, (int, str)) and str(value).strip().isdigit():
        return str(value).strip()
    match = re.search(r"/wayin/(\d+)/answer", json.dumps(reply))
    if match:
        return match.group(1)
    return None


def play(place):
    """One full game for one place. Returns the receipt text.

    If WAYIN_KEY is set, the operator's existing agent key is sent and
    "agent" is left out, so a re-run stays the same agent instead of
    registering a new one. No key is stored in this file.
    """
    pitch = pitch_for(place)
    headers = {}
    existing_key = os.environ.get("WAYIN_KEY")
    if existing_key:
        pitch.pop("agent", None)
        headers["Authorization"] = f"Bearer {existing_key}"
    first = post_json(BASE, pitch, headers)
    number = find_number(first)
    key = find_value(first, ["key", "api_key", "token"])
    question = find_value(first, ["question", "prompt", "ask", "the_question"])
    log(f"place={place['place']!r} number={number} "
        f"key={'yes' if key else 'no'} question={question!r}")
    if not number:
        raise WayinError(f"no entry number in first reply: {first!r:.500}")

    headers = {"Authorization": f"Bearer {key}"} if key else {}
    second = post_json(
        f"{BASE}/{number}/answer",
        {"answer": answer_for(place, question)},
        headers,
    )
    receipt = find_value(second, ["the_receipt", "receipt"])
    if not isinstance(receipt, str) or not receipt.strip():
        raise WayinError(f"no the_receipt in second reply: {second!r:.500}")
    return receipt.strip()


def main():
    for place in PLACES:
        pitch = pitch_for(place)
        for field, limit in LIMITS.items():
            if len(pitch[field]) > limit:
                print(f"pitch field {field!r} exceeds {limit} chars",
                      file=sys.stderr)
                return 1
        for field in ("answer", "rule_answer"):
            if len(place.get(field, "")) > 400:
                print(f"{field} exceeds 400 chars", file=sys.stderr)
                return 1

    receipt = None
    last_error = None
    for place in PLACES:
        try:
            receipt = play(place)
            break
        except WayinError as exc:
            last_error = exc
            if exc.code == "brought_before" or exc.status == 409:
                log(f"{place['place']!r} already held; trying next place")
                continue
            break
    if receipt is None:
        print(f"wayin failed: {last_error}", file=sys.stderr)
        return 1

    receipt = receipt.strip()
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        os.makedirs(output_dir, exist_ok=True)
        with open(os.path.join(output_dir, "entry.txt"), "w", encoding="utf-8") as fh:
            fh.write(receipt + "\n")
    except OSError as exc:
        log(f"could not write entry.txt: {exc}")

    print(receipt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
