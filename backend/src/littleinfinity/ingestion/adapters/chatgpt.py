"""Bounded ChatGPT conversation parsing with exact source JSON preservation.

This adapter is not wired to the one-file/one-document durable pipeline. It
preserves tree-shaped evidence separately from role-labelled search projections.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import PurePosixPath
import re
from typing import Iterator

from littleinfinity.domain.conversations import ConversationEvidence, MessageEvidence
from littleinfinity.domain.source_slices import HashedInput, SourceSlice
from littleinfinity.ingestion.readers.capture import CaptureEntry, CaptureReader


SHARD_NAME = re.compile(r"conversations(?:-\d+)?\.json$", re.IGNORECASE)
MAX_CONVERSATIONS_PER_SHARD = 100_000
MAX_NODES_PER_CONVERSATION = 100_000
MAX_SHARD_BYTES = 16 * 1024 * 1024


class ChatGPTError(ValueError):
    """Redacted adapter diagnostic; source paths/content are never interpolated."""


@dataclass(frozen=True)
class ChatGPTOutcome:
    entry: CaptureEntry
    disposition: str
    conversations: tuple[ConversationEvidence, ...] = ()


def _pairs(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ChatGPTError("chatgpt_duplicate_json_key")
        result[key] = value
    return result


def _nonfinite(_: str) -> None:
    raise ChatGPTError("chatgpt_nonfinite_json")


def _float(value: str) -> float:
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ChatGPTError("chatgpt_nonfinite_json")
    return parsed


def _identity(value: object, *, optional: bool = False) -> str | None:
    if optional and value is None:
        return None
    if not isinstance(value, str) or not value or len(value) > 512 or "\x00" in value:
        raise ChatGPTError("chatgpt_invalid_identity")
    return value


def _flag(obj: dict, *keys: str) -> bool:
    # Unknown flag encodings conservatively suppress the projection.
    return any(key in obj and obj[key] is not None and obj[key] is not False for key in keys)


def _conversation(obj: object, raw: bytes, selector: str, input_slice: SourceSlice) -> ConversationEvidence:
    if not isinstance(obj, dict) or not isinstance(obj.get("mapping"), dict):
        raise ChatGPTError("chatgpt_invalid_conversation")
    key = _identity(obj.get("id", obj.get("conversation_id")))
    if obj.get("id") is not None and obj.get("conversation_id") is not None and obj["id"] != obj["conversation_id"]:
        raise ChatGPTError("chatgpt_conflicting_conversation_id")
    mapping = obj["mapping"]
    if len(mapping) > MAX_NODES_PER_CONVERSATION:
        raise ChatGPTError("chatgpt_node_limit")
    title = obj.get("title") or ""
    if not isinstance(title, str):
        raise ChatGPTError("chatgpt_invalid_title")
    messages = []
    warnings: set[str] = set()
    for node_id, node in mapping.items():
        _identity(node_id)
        if node is None:
            warnings.add("null_node")
            continue
        if not isinstance(node, dict):
            raise ChatGPTError("chatgpt_invalid_node")
        if node.get("id") is not None and node["id"] != node_id:
            raise ChatGPTError("chatgpt_conflicting_node_id")
        parent = _identity(node.get("parent"), optional=True)
        children = node.get("children", [])
        if not isinstance(children, list):
            raise ChatGPTError("chatgpt_invalid_children")
        children = tuple(_identity(child) for child in children)
        if parent is not None and parent not in mapping or any(child not in mapping for child in children):
            warnings.add("unavailable_tree_link")
        message = node.get("message")
        if message is None:
            continue
        if not isinstance(message, dict):
            raise ChatGPTError("chatgpt_invalid_message")
        message_id = _identity(message.get("id"), optional=True)
        author = message.get("author") or {}
        content = message.get("content") or {}
        metadata = message.get("metadata") or {}
        if not all(isinstance(value, dict) for value in (author, content, metadata)):
            raise ChatGPTError("chatgpt_invalid_message_fields")
        role = author.get("role", "unknown")
        content_type = content.get("content_type", "unknown")
        if not isinstance(role, str) or not isinstance(content_type, str):
            raise ChatGPTError("chatgpt_invalid_message_fields")
        parts = content.get("parts", [])
        if not isinstance(parts, list):
            raise ChatGPTError("chatgpt_invalid_content_parts")
        # Only plain source strings from reviewed text types are searchable.
        # Unknown/multimodal attachment structures remain intact in source JSON.
        text_parts = tuple(part for part in parts if isinstance(part, str)) if content_type in {"text", "multimodal_text"} else ()
        created = message.get("create_time")
        try:
            if type(created) not in (float, int) or not math.isfinite(created):
                raise ValueError()
            datetime.fromtimestamp(created, timezone.utc)
        except (ValueError, OverflowError, OSError):
            if created is not None:
                warnings.add("unrepresentable_message_time")
            created = None
        internal = content_type not in {"text", "multimodal_text"} or _flag(metadata, "is_user_system_message")
        # Unknown channel encodings suppress projection; lists/dicts must not
        # escape as an unredacted TypeError from hash-based membership tests.
        internal = internal or message.get("channel") not in (None, "final")
        internal = internal or _flag(metadata, "is_reasoning", "is_internal")
        messages.append(MessageEvidence(
            node_id=node_id, message_id=message_id, parent_node_id=parent, child_node_ids=children,
            role=role, content_type=content_type, text_parts=text_parts, created_at_source=created,
            hidden=_flag(message, "is_hidden", "hidden") or _flag(metadata, "is_visually_hidden_from_conversation", "is_hidden"),
            deleted=_flag(message, "is_deleted", "deleted") or _flag(metadata, "is_deleted"),
            internal=internal,
        ))
    current = _identity(obj.get("current_node"), optional=True)
    branch = []
    seen = set()
    cursor = current
    while cursor is not None:
        if cursor in seen:
            warnings.add("cyclic_active_branch")
            branch = []
            break
        seen.add(cursor)
        node = mapping.get(cursor)
        if not isinstance(node, dict):
            warnings.add("unavailable_active_branch")
            branch = []
            break
        branch.append(cursor)
        cursor = _identity(node.get("parent"), optional=True)
    if current is None:
        warnings.add("missing_current_node")
    return ConversationEvidence(
        source_key=key, selector=selector, raw_bytes=raw, sha256=hashlib.sha256(raw).hexdigest(),
        title=title, current_node_id=current, active_branch_node_ids=tuple(reversed(branch)),
        messages=tuple(messages), source_node_count=len(mapping), archived=_flag(obj, "is_archived"),
        hidden=_flag(obj, "is_hidden", "hidden"), deleted=_flag(obj, "is_deleted", "deleted"),
        do_not_remember=_flag(obj, "is_do_not_remember"), input_slice=input_slice, warnings=tuple(sorted(warnings)),
    )


def parse_shard(raw: bytes, selector: str) -> tuple[ConversationEvidence, ...]:
    if not isinstance(raw, bytes) or len(raw) > MAX_SHARD_BYTES:
        raise ChatGPTError("chatgpt_shard_limit")
    try:
        text = raw.decode("utf-8-sig")
        source = HashedInput(selector, raw)
        byte_cursor = 3 if raw.startswith(b"\xef\xbb\xbf") else 0
        char_cursor = 0
        decoder = json.JSONDecoder(object_pairs_hook=_pairs, parse_constant=_nonfinite, parse_float=_float)
        position = 0

        def skip_space() -> None:
            nonlocal position
            while position < len(text) and text[position] in " \t\r\n":
                position += 1

        skip_space()
        if position >= len(text) or text[position] != "[":
            raise ChatGPTError("chatgpt_expected_conversation_array")
        position += 1
        skip_space()
        result = []
        keys = set()
        while position < len(text) and text[position] != "]":
            if len(result) >= MAX_CONVERSATIONS_PER_SHARD:
                raise ChatGPTError("chatgpt_conversation_limit")
            start = position
            obj, position = decoder.raw_decode(text, position)
            # JSON decoder offsets are Unicode characters. Retention references
            # bytes, including the unit's BOM and intervening separators. Track
            # each gap once rather than repeatedly encoding the entire prefix.
            start_byte = byte_cursor + len(text[char_cursor:start].encode("utf-8"))
            payload = text[start:position].encode("utf-8")
            end_byte = start_byte + len(payload)
            span = source.slice(start_byte, end_byte)
            conversation = _conversation(obj, payload, selector + f"#/{len(result)}", span)
            byte_cursor, char_cursor = end_byte, position
            if conversation.source_key in keys:
                raise ChatGPTError("chatgpt_duplicate_conversation_id")
            keys.add(conversation.source_key)
            result.append(conversation)
            skip_space()
            if position < len(text) and text[position] == ",":
                position += 1
                skip_space()
                if position < len(text) and text[position] == "]":
                    raise ChatGPTError("chatgpt_invalid_json")
            elif position < len(text) and text[position] != "]":
                raise ChatGPTError("chatgpt_invalid_json")
        if position >= len(text) or text[position] != "]":
            raise ChatGPTError("chatgpt_invalid_json")
        position += 1
        skip_space()
        if position != len(text):
            raise ChatGPTError("chatgpt_invalid_json")
        return tuple(result)
    except ChatGPTError:
        raise
    except (UnicodeDecodeError, ValueError, RecursionError, OverflowError):
        raise ChatGPTError("chatgpt_invalid_json") from None


def inventory_outcomes(reader: CaptureReader) -> Iterator[ChatGPTOutcome]:
    entries = reader.inventory()
    if not any(SHARD_NAME.fullmatch(PurePosixPath(entry.selector).name) for entry in entries):
        raise ChatGPTError("chatgpt_ambiguous_source")
    seen = set()
    for entry in entries:
        raw = reader.read(entry)
        if not SHARD_NAME.fullmatch(PurePosixPath(entry.selector).name):
            yield ChatGPTOutcome(entry, "unsupported_preserved")
            continue
        conversations = parse_shard(raw, entry.selector)
        for conversation in conversations:
            if conversation.source_key in seen:
                raise ChatGPTError("chatgpt_duplicate_conversation_id")
            seen.add(conversation.source_key)
        yield ChatGPTOutcome(entry, "empty_preserved" if not conversations else "conversation_evidence", conversations)


def stream_conversations(reader: CaptureReader) -> Iterator[ConversationEvidence]:
    for outcome in inventory_outcomes(reader):
        yield from outcome.conversations
