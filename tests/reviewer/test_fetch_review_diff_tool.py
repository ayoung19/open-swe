from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from deepagents.backends.protocol import ExecuteResponse

from openswe.review.diff import MaterializedReviewDiff
from openswe.tools.fetch_review_diff import _INLINE_DIFF_MAX_BYTES, fetch_review_diff


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("diff_bytes", "file_count"),
    [(100, 1), (_INLINE_DIFF_MAX_BYTES, 1), (_INLINE_DIFF_MAX_BYTES + 1, 201)],
)
async def test_fetch_review_diff_bounds_inline_text(diff_bytes: int, file_count: int) -> None:
    files = [f"app{i}.py" for i in range(file_count)]
    diff_text = "".join(f"diff --git a/{file} b/{file}\n" for file in files)
    diff_text += "@@ -1 +1 @@\n-old\n+"
    remaining = diff_bytes - len(diff_text.encode())
    diff_text += "é" * (remaining // 2) + "x" * (remaining % 2)
    backend = MagicMock(
        ready=AsyncMock(),
        aexecute=AsyncMock(return_value=ExecuteResponse(output="", exit_code=0)),
        adownload_files=AsyncMock(return_value=[]),
        aupload_files=AsyncMock(return_value=[]),
    )
    config = {
        "configurable": {
            "thread_id": "thread-1",
            "repo": {"owner": "acme", "name": "repo"},
            "base_sha": "a" * 40,
            "head_sha": "b" * 40,
        }
    }

    with (
        patch("openswe.run_config.get_config", return_value=config),
        patch(
            "openswe.tools.fetch_review_diff.get_cached_sandbox_backend",
            return_value=backend,
        ),
        patch(
            "openswe.tools.fetch_review_diff.resolve_sandbox_work_dir",
            new_callable=AsyncMock,
            return_value="/workspace",
        ),
        patch(
            "openswe.review.diff.compute_diff_in_sandbox",
            new_callable=AsyncMock,
            return_value=diff_text,
        ),
    ):
        result = await fetch_review_diff()

    uploaded = backend.aupload_files.await_args
    assert uploaded is not None
    [(path, content)] = uploaded.args[0]
    assert content == diff_text.encode()
    inline = diff_bytes <= _INLINE_DIFF_MAX_BYTES
    expected: dict[str, object] = {
        "success": True,
        "path": path,
        "bytes": len(diff_text.encode()),
        "files": files[:200],
        "file_count": file_count,
        "files_truncated": file_count > 200,
        "base_sha": "a" * 40,
        "head_sha": "b" * 40,
        "cached": False,
        "inline": inline,
    }
    if inline:
        expected["diff"] = diff_text
    assert result == expected


@pytest.mark.asyncio
async def test_fetch_review_diff_uses_incremental_range_for_re_review() -> None:
    config = {
        "configurable": {
            "thread_id": "thread-1",
            "repo": {"owner": "acme", "name": "repo"},
            "base_sha": "a" * 40,
            "last_reviewed_sha": "b" * 40,
            "head_sha": "c" * 40,
            "re_review": True,
        }
    }
    materialized = MaterializedReviewDiff(
        path="/workspace/review-diff.patch",
        diff_text="",
        base_ref="b" * 40,
        head_ref="c" * 40,
        merge_base=False,
        cached=False,
    )

    with (
        patch("openswe.run_config.get_config", return_value=config),
        patch(
            "openswe.tools.fetch_review_diff.get_cached_sandbox_backend",
            return_value=MagicMock(
                ready=AsyncMock(),
                aexecute=AsyncMock(return_value=ExecuteResponse(output="", exit_code=0)),
            ),
        ),
        patch(
            "openswe.tools.fetch_review_diff.resolve_sandbox_work_dir",
            new_callable=AsyncMock,
            return_value="/workspace",
        ),
        patch(
            "openswe.tools.fetch_review_diff.materialize_review_diff",
            new_callable=AsyncMock,
            return_value=materialized,
        ) as mock_materialize,
    ):
        result = await fetch_review_diff()

    assert result["base_sha"] == "b" * 40
    assert mock_materialize.await_args is not None
    assert mock_materialize.await_args.kwargs == {
        "work_dir": "/workspace/repo",
        "base_ref": "b" * 40,
        "head_ref": "c" * 40,
        "merge_base": False,
    }
