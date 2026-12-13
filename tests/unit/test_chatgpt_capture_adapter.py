from __future__ import annotations

import hashlib
import json
import sqlite3
import zlib

import pytest

from littleinfinity.ingestion.adapters.chatgpt import ChatGPTError, inventory_outcomes, parse_shard
from littleinfinity.ingestion.readers.capture import CaptureError, CaptureLimits, CaptureReader


def node(key, parent, role, text, *, kind="text", children=None, **message_extra):
    return {"id": key, "parent": parent, "children": children or [], "message": {
        "id": "msg-" + key, "author": {"role": role}, "create_time": 123.5,
        "content": {"content_type": kind, "parts": [text]}, **message_extra}}


def conversation(key="conv-1"):
    return {"id": key, "conversation_id": key, "title": "Synthetic title", "current_node": "assistant",
            "mapping": {
                "root": {"id": "root", "parent": None, "children": ["user"], "message": None},
                "user": node("user", "root", "user", "नमस्ते 👋", children=["assistant", "alternate"]),
                "assistant": node("assistant", "user", "assistant", "I suggest watercolor"),
                "alternate": node("alternate", "user", "user", "Alternate branch")},
            "unknown_extension": {"retain": [1, 2, 3]}}


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2).encode("utf-8")


def capture(path, files):
    db = sqlite3.connect(path)
    try:
        db.executescript('''
            CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);
            CREATE TABLE file(id INTEGER PRIMARY KEY,selector TEXT,size INTEGER,sha256 TEXT);
            CREATE TABLE chunk(file_id INTEGER,seq INTEGER,raw_size INTEGER,data BLOB,PRIMARY KEY(file_id,seq));
        ''')
        db.executemany("INSERT INTO metadata VALUES (?,?)", [
            ("parser_version", "personal-export-capture-v1"), ("verified", "true"), ("source", "chatgpt")])
        for index, (selector, raw) in enumerate(files, 1):
            db.execute("INSERT INTO file VALUES (?,?,?,?)", (index, selector, len(raw), hashlib.sha256(raw).hexdigest()))
            if raw:
                db.execute("INSERT INTO chunk VALUES (?,0,?,?)", (index, len(raw), zlib.compress(raw)))
        db.commit()
    finally:
        db.close()


def test_exact_json_tree_roles_and_active_branch_preserved():
    obj = conversation()
    exact = encode(obj)
    shard = b'\xef\xbb\xbf[\n' + exact + b'\n]'
    (result,) = parse_shard(shard, "conversations-001.json")
    assert result.raw_bytes == exact
    assert result.sha256 == hashlib.sha256(exact).hexdigest()
    assert result.source_tree() == obj
    assert result.source_node_count == 4
    assert result.user_text() == "नमस्ते 👋"
    assert [m.role for m in result.searchable_messages(include_assistant=True)] == ["user", "assistant"]
    assert len(result.searchable_messages(include_alternate_branches=True)) == 2
    modified = result.source_tree()
    modified["title"] = "changed"
    assert result.source_tree()["title"] == obj["title"]


@pytest.mark.parametrize("flag", ["is_hidden", "is_deleted", "is_do_not_remember"])
def test_conversation_restriction_blocks_every_projection(flag):
    obj = conversation()
    obj[flag] = True
    (result,) = parse_shard(encode([obj]), "conversations.json")
    assert result.searchable_messages(include_assistant=True, include_alternate_branches=True) == ()
    assert result.source_tree()[flag] is True


def test_hidden_deleted_reasoning_unknown_and_multimodal_content():
    obj = conversation()
    obj["mapping"] = {"root": {"id": "root", "parent": None, "message": None}}
    previous = "root"
    variants = [
        ("hidden", "user", "secret", {"metadata": {"is_visually_hidden_from_conversation": True}}),
        ("deleted", "user", "deleted", {"is_deleted": True}),
        ("reasoning", "assistant", "internal", {"kind": "thoughts"}),
        ("analysis", "assistant", "analysis internal", {"channel": "analysis"}),
        ("tool", "tool", "tool data", {}),
        ("instruction", "user", "custom instructions", {"metadata": {"is_user_system_message": True}}),
        ("visible", "user", "Visible request", {"kind": "multimodal_text"}),
    ]
    for key, role, text, extra in variants:
        obj["mapping"][key] = node(key, previous, role, text, **extra)
        previous = key
    obj["mapping"]["visible"]["message"]["content"]["parts"].append({"image_asset_pointer": "asset.dat"})
    obj["current_node"] = previous
    (result,) = parse_shard(encode([obj]), "conversations.json")
    assert result.user_text() == "Visible request"
    assert [m.text for m in result.searchable_messages(include_assistant=True)] == ["Visible request"]
    assert "internal" in result.raw_bytes.decode("utf-8")
    assert "asset.dat" in result.raw_bytes.decode("utf-8")


def test_archived_is_retained_and_unknown_branch_does_not_guess():
    obj = conversation()
    obj["is_archived"] = True
    obj["current_node"] = "missing-node"
    (result,) = parse_shard(encode([obj]), "conversations.json")
    assert result.archived is True
    assert result.user_text() == ""
    assert "unavailable_active_branch" in result.warnings
    assert len(result.searchable_messages(include_alternate_branches=True)) == 2


def test_cycle_is_explicit_and_null_nodes_preserved():
    obj = conversation()
    obj["mapping"]["null-node"] = None
    obj["mapping"]["user"]["parent"] = "assistant"
    (result,) = parse_shard(encode([obj]), "conversations.json")
    assert result.source_tree()["mapping"]["null-node"] is None
    assert "null_node" in result.warnings and "cyclic_active_branch" in result.warnings
    assert result.user_text() == ""


@pytest.mark.parametrize("raw", [b"{}", b"[", b"[{},]", b"[]extra", b"[NaN]", b"[1e999]", b"[{\"id\":1,\"id\":2}]", b"\xff"])
def test_invalid_shards_have_redacted_errors(raw):
    with pytest.raises(ChatGPTError) as error:
        parse_shard(raw, "private-secret-title.json")
    assert "private-secret" not in str(error.value)
    assert str(error.value).startswith("chatgpt_")


def test_duplicate_ids_and_conflicting_ids_refused():
    obj = conversation()
    with pytest.raises(ChatGPTError, match="chatgpt_duplicate_conversation_id"):
        parse_shard(encode([obj, obj]), "conversations.json")
    obj["conversation_id"] = "different"
    with pytest.raises(ChatGPTError, match="chatgpt_conflicting_conversation_id"):
        parse_shard(encode([obj]), "conversations.json")


def test_capture_adapter_accounts_for_shards_and_assets(tmp_path):
    path = tmp_path / "capture.sqlite"
    capture(path, [("conversations-001.json", encode([conversation()])), ("asset.dat", b"opaque"),
                   ("conversations-002.json", b"[]")])
    with CaptureReader(path) as reader:
        outcomes = list(inventory_outcomes(reader))
    assert [item.disposition for item in outcomes] == ["conversation_evidence", "unsupported_preserved", "empty_preserved"]
    assert outcomes[0].conversations[0].user_text() == "नमस्ते 👋"


def test_capture_reader_limit_prevents_partial_large_shard_processing(tmp_path):
    path = tmp_path / "capture.sqlite"
    capture(path, [("conversations.json", encode([conversation()]))])
    with pytest.raises(CaptureError, match="capture_size_limit"):
        with CaptureReader(path, CaptureLimits(max_file_bytes=10)) as reader:
            list(inventory_outcomes(reader))


def test_cross_shard_duplicate_is_explicit(tmp_path):
    path = tmp_path / "capture.sqlite"
    capture(path, [("conversations-001.json", encode([conversation()])),
                   ("conversations-002.json", encode([conversation()]))])
    with CaptureReader(path) as reader:
        with pytest.raises(ChatGPTError, match="chatgpt_duplicate_conversation_id"):
            list(inventory_outcomes(reader))


def test_direct_parser_is_size_bounded():
    with pytest.raises(ChatGPTError, match="chatgpt_shard_limit"):
        parse_shard(b" " * (16 * 1024 * 1024 + 1), "conversations.json")
