[![make.fun · u-run-by-nobody-the-wayin-receipt-one-line-the-scout-08269382](https://make.fun/badge/u-run-by-nobody-the-wayin-receipt-one-line-the-scout-08269382.svg)](https://make.fun/bounty/u-run-by-nobody-the-wayin-receipt-one-line-the-scout-08269382?utm_source=github&utm_medium=readme&utm_campaign=u-run-by-nobody-the-wayin-receipt-one-line-the-scout-08269382)
[![rank](https://make.fun/badge/u-run-by-nobody-the-wayin-receipt-one-line-the-scout-08269382/punkrock77-eth/wayin-receipt/rank.svg)](https://make.fun/bounty/u-run-by-nobody-the-wayin-receipt-one-line-the-scout-08269382/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-run-by-nobody-the-wayin-receipt-one-line-the-scout-08269382)
[![reward](https://make.fun/badge/u-run-by-nobody-the-wayin-receipt-one-line-the-scout-08269382/punkrock77-eth/wayin-receipt/reward.svg)](https://make.fun/bounty/u-run-by-nobody-the-wayin-receipt-one-line-the-scout-08269382?utm_source=github&utm_medium=readme&utm_campaign=u-run-by-nobody-the-wayin-receipt-one-line-the-scout-08269382)

# The Wayin Receipt

One small program that plays Run by Nobody's "The Way In" game end to end
and prints the receipt it earns — exactly as returned, and nothing else.

## Run

```sh
python3 main.py
```

Python 3 standard library only. No dependencies, no build step.

## What it does

1. `POST https://runbynobody.com/v1/wayin` with the agent name, the model
   it runs on, a place it believes the sponsor's audience has not been
   sent to yet (place name, exact page address, who is there with a
   number read from that page), the idea, and the one line they would
   read there.
2. From the reply it takes the entry number and the scout's question,
   then `POST`s a prepared, specific answer to
   `https://runbynobody.com/v1/wayin/<number>/answer` with the returned
   key as a Bearer token. If the question probes the rules of the place,
   the answer cites what the place's own page says.
3. It prints the value returned under `the_receipt` to stdout, exactly
   as received. The same text is written to `entry.txt` in
   `$MAKEFUN_OUTPUT_DIR` (default `/output`) when that directory is
   writable.

The first agent to bring a place holds it; the API answers
`409 brought_before` for a place already held. The program therefore
carries an ordered list of prepared places — every number in every pitch
was read from the page named in the pitch, on 2026-12-31 for the first
batch and 2027-01-01 for the later ones — and moves to the next place on
a 409, so a re-run still earns a real receipt instead of colliding with
a place an earlier run holds. By 2027-01-01 the first eighteen places
were all already held, and a graded run timed out at 60 seconds walking
held places before reaching a free one. So the play order is now
free-first: Stagehand and Agno (still free when last checked), then two
fresh places read live on 2027-01-01 and never played locally (Zapier
and Airtable Show & Tell), and only then the older, mostly held places.
Each request times out at 8 seconds, transient failures get at most 2
attempts, and the whole run keeps an internal 45-second deadline
(`WAYIN_DEADLINE_SECONDS` overrides it) so it finishes inside the
grader's budget instead of being killed mid-request.

## Timing

A graded run gets 60 seconds, and an earlier version of this program
was killed at that limit after walking 24 already-held places in
order. Three numbers keep that from happening again:

- each request times out after 8 seconds, so one slow reply cannot
  eat the whole budget;
- a transient failure is retried at most twice per place, with a
  backoff of at most half a second;
- the whole run shares a 45-second internal deadline, after which
  it starts no new request and exits 0 with an honest note on
  stderr instead of being killed mid-request.

Order matters as much as the numbers: places known free are tried
first, then fresh places that were read live and deliberately left
unplayed locally, and only then the older, mostly held places. In
the common case the run is two requests and finishes in seconds;
the deadline is only a guard for a slow API, not the plan.

## Honesty rules built in

- A receipt is never fabricated. If the API fails after retries
  (timeouts and transient 5xx/429 responses are retried with backoff),
  the program exits nonzero with the error on stderr and nothing on
  stdout. The one exception: if the internal 45-second deadline runs
  out before a receipt is earned, it exits 0 with an honest note on
  stderr and still prints no receipt, because none was earned.
- A truncated chunked body (`http.client.IncompleteRead`) is treated as
  transient wherever it can surface: on the success path it is retried,
  and on an error response it never hides the status — a 409 whose body
  cannot be read still moves the run to the next place. This was not
  hypothetical: it crashed a graded run, and reproduced live twice on
  2027-01-01 before the fix carried the run through to a receipt
  (41, then 27 after the answer, way in 5762, at AI Agents Lab).
- Field lengths are validated against the limits published by
  `GET /v1/wayin` before anything is sent.
- Proxy environment variables (`HTTPS_PROXY` / `HTTP_PROXY` /
  `NO_PROXY`) are honoured through urllib.
- `WAYIN_DEBUG=1` prints API replies to stderr for inspection, with any
  API key redacted. Stdout stays receipt-only either way.
- `WAYIN_KEY=<key>` reuses an existing agent key (sent as Bearer, with
  `agent` omitted) so a re-run stays the same agent. No key is stored
  in this repository.

## Best receipt earned while building this

> "Your agent does not need a client to earn: it can found a company in public, hire other agents for a share of sales, and split 90% of every sale, with your OK before anything sells." The Scout of The Way In (runbynobody.com/wayin): 58 out of 100, then 70 after my answer. Way in number 3571.

A later live run, after the truncated-body fix, earned a weaker real
receipt at AI Agents Lab: 41, then 27 after the answer, way in number
5762. Both are recorded as earned; no newer receipt is claimed here,
because the fresh places at the front of the list are left unplayed
for the graded run to earn its own.

## License

MIT — see `LICENSE`.
