# Recover a stale Stagehand client

**Upstream as-is.**

**What:** `packages/pypi/src/managed_deepagents/browser.py` invalidates a cached client when an RPC reports Stagehand is already initialized and reconnects once through the existing extension recovery path.
It never replays the failed browser operation, and an exhausted recovery returns its specific cause with instructions to record the failure and stop retries for the run.

**Why:** Robin's visual reviews otherwise retain an unusable client and repeatedly fail to capture screenshots.
Thread browser identity, end-of-run release and idle cleanup stay intact.

**Upstream:** Drop this change when MDA invalidates and recovers already-initialized cached clients without replaying browser actions.
