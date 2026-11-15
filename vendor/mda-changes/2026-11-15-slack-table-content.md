# Upstream as-is.

**What:** Slack's `message_content.py` renders table rows with pipe-separated raw-text and rich-text cells, and renders human rich-text blocks when event text is empty or Slack's interactive-elements fallback.
The renderer is exported from `managed_deepagents` so the backend can share it without importing SDK internals.

**Why:** Robin needs the resource details people send in Slack tables in both trigger input and subsequent thread reads, instead of asking people to paste them again.

**Upstream:** drop this change once MDA renders Slack tables and recovers human rich text behind the fallback, preserving existing duplicate suppression.
