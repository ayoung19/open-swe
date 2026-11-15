import pytest
from managed_deepagents._channels.slack.events import SlackMessageEvent
from managed_deepagents._channels.slack.message_content import with_slack_rich_content
from managed_deepagents._channels.trigger.channel import _with_rich_content
from pydantic import JsonValue

from openswe.slack.blocks import (
    CODE_TEXT_MAX_CHARS,
    SECTION_TEXT_MAX_CHARS,
    code_block,
    code_blocks,
)
from openswe.slack.client import format_slack_messages_for_prompt
from openswe.slack.payloads import SlackViewSubmission


def test_code_block_escapes_fences_and_fits_the_limit() -> None:
    fenced = code_block("```rm -rf```\n<script>", limit=200)
    oversized = code_block("y" * 5000)

    assert "```rm -rf```" not in fenced
    assert "&lt;script&gt;" in fenced
    assert len(oversized) <= SECTION_TEXT_MAX_CHARS
    assert oversized.endswith("…\n```")


def test_code_blocks_keep_markup_literal_and_split_without_losing_text() -> None:
    [literal] = code_blocks("```rm -rf```\n<script>", language="diff")
    long_body = "\n".join(["y" * 3000] * 3)
    texts = [block["elements"][0]["elements"][0]["text"] for block in code_blocks(long_body)]

    assert literal["elements"][0]["elements"][0]["text"] == "```rm -rf```\n<script>"
    assert literal["elements"][0]["language"] == "diff"
    assert all(len(text) <= CODE_TEXT_MAX_CHARS for text in texts)
    assert "\n".join(texts) == long_body


def test_view_submission_reads_metadata_and_typed_values() -> None:
    submission = SlackViewSubmission.parse(
        {
            "type": "view_submission",
            "user": {"id": "U1", "username": "ada"},
            "view": {
                "callback_id": "example_modal",
                "private_metadata": '{"approval_id": "abc"}',
                "state": {"values": {"feedback": {"comment": {"value": "needs a test"}}}},
            },
        }
    )

    assert submission is not None
    assert submission.callback_id == "example_modal"
    assert submission.metadata == {"approval_id": "abc"}
    assert submission.submitted("feedback", "comment") == "needs a test"


class TestSlackTableContent:
    @pytest.fixture
    def message(self) -> dict[str, JsonValue]:
        return {
            "user": "U123",
            "text": "This message contains interactive elements.",
            "blocks": [
                {
                    "type": "rich_text",
                    "elements": [
                        {
                            "type": "rich_text_section",
                            "elements": [{"type": "text", "text": "Resources"}],
                        }
                    ],
                },
                {
                    "type": "table",
                    "rows": [
                        [
                            {"type": "raw_text", "text": "Service"},
                            {"type": "raw_text", "text": "Memory"},
                        ],
                        [
                            {
                                "type": "rich_text",
                                "elements": [
                                    {
                                        "type": "rich_text_section",
                                        "elements": [{"type": "text", "text": "worker"}],
                                    }
                                ],
                            },
                            {"type": "raw_text", "text": "8 GiB"},
                        ],
                        [
                            {"type": "raw_text", "text": "api"},
                            {"type": "raw_text", "text": "4 GiB"},
                        ],
                    ],
                },
            ],
        }

    @pytest.mark.parametrize("text", ["", "This message contains interactive elements."])
    def test_trigger_enrichment_recovers_human_blocks(
        self, message: dict[str, JsonValue], text: str
    ) -> None:
        message["text"] = text
        event = SlackMessageEvent(
            key="mention",
            delivery_id="delivery-1",
            text=text,
            channel_id="C1",
            message_ts="1.0",
            thread_ts="1.0",
            payload=message,
        )
        enriched = _with_rich_content([{"type": "human", "content": text}], event)

        assert "Resources\nService | Memory\nworker | 8 GiB\napi | 4 GiB" in str(
            enriched[0]["content"]
        )
        assert with_slack_rich_content(enriched, message) == enriched

    def test_thread_read_recovers_table_instead_of_fallback(
        self, message: dict[str, JsonValue]
    ) -> None:
        formatted = format_slack_messages_for_prompt([message])

        assert "Resources\nService | Memory\nworker | 8 GiB\napi | 4 GiB" in formatted
        assert "This message contains interactive elements." not in formatted

    def test_ordinary_text_is_preserved(self, message: dict[str, JsonValue]) -> None:
        message["text"] = "Resources"
        original: list[dict[str, object]] = [{"type": "human", "content": "Resources"}]
        enriched = with_slack_rich_content(original, message)

        assert str(enriched[0]["content"]).count("Resources") == 1
        assert format_slack_messages_for_prompt([message]) == "@U123(U123): Resources"
