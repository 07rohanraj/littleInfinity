"""Conversation evidence and conservative role-labelled search projections.

The source's user role is not an independently verified person identity. Exact
conversation JSON remains separate from derived text and is never an owner fact.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json

from .source_slices import SourceSlice


@dataclass(frozen=True)
class MessageEvidence:
    node_id: str
    message_id: str | None
    parent_node_id: str | None
    child_node_ids: tuple[str, ...]
    role: str
    content_type: str
    text_parts: tuple[str, ...]
    created_at_source: float | int | None
    hidden: bool
    deleted: bool
    internal: bool

    @property
    def text(self) -> str:
        return "\n".join(self.text_parts)


@dataclass(frozen=True)
class ConversationEvidence:
    source_key: str
    selector: str
    raw_bytes: bytes
    sha256: str
    title: str
    current_node_id: str | None
    active_branch_node_ids: tuple[str, ...]
    messages: tuple[MessageEvidence, ...]
    source_node_count: int
    archived: bool
    hidden: bool
    deleted: bool
    do_not_remember: bool
    input_slice: SourceSlice
    warnings: tuple[str, ...] = ()
    adapter_version: str = "chatgpt-conversation-v2"

    def __post_init__(self) -> None:
        if not self.source_key or len(self.source_key) > 512 or "\x00" in self.source_key:
            raise ValueError("conversation_invalid_identity")
        if not self.selector or len(self.selector) > 4096 or "\x00" in self.selector:
            raise ValueError("conversation_invalid_selector")
        if hashlib.sha256(self.raw_bytes).hexdigest() != self.sha256:
            raise ValueError("conversation_digest_mismatch")
        if (not isinstance(self.input_slice, SourceSlice) or self.input_slice.payload_sha256 != self.sha256
                or self.input_slice.end_byte - self.input_slice.start_byte != len(self.raw_bytes)):
            raise ValueError("conversation_input_slice_mismatch")

    def source_tree(self) -> dict:
        """Return a fresh source object; mutations cannot change retained bytes."""
        return json.loads(self.raw_bytes)

    def searchable_messages(
        self, *, include_assistant: bool = False, include_alternate_branches: bool = False,
    ) -> tuple[MessageEvidence, ...]:
        """Return eligible source-labelled messages, never internal reasoning.

        Archived is an organizational flag, not deletion. Missing branch context
        gives no default projection; the caller can explicitly inspect alternates.
        """
        if self.hidden or self.deleted or self.do_not_remember:
            return ()
        roles = {"user", "assistant"} if include_assistant else {"user"}
        active = set(self.active_branch_node_ids)
        selected = [message for message in self.messages
                    if message.role in roles and not message.hidden and not message.deleted
                    and not message.internal and message.text_parts
                    and (include_alternate_branches or message.node_id in active)]
        if not include_alternate_branches:
            order = {node_id: index for index, node_id in enumerate(self.active_branch_node_ids)}
            selected.sort(key=lambda message: order[message.node_id])
        return tuple(selected)

    def user_text(self) -> str:
        """Default source-user projection; identity confirmation remains separate."""
        return "\n\n".join(message.text for message in self.searchable_messages())
