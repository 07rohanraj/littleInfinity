from dataclasses import replace
from hashlib import sha256

import pytest

from littleinfinity.domain.source_slices import HashedInput
from littleinfinity.ingestion.adapters.chatgpt import parse_shard
from tests.unit.test_chatgpt_capture_adapter import conversation, encode


def test_multibyte_bom_and_multiple_json_objects_bind_exact_original_unit_slices():
    first = encode(conversation("first"))
    second = encode(conversation("second"))
    raw = b"\xef\xbb\xbf \n[\r\n" + first + b"\t, \n" + second + b"\r\n]\t"
    records = parse_shard(raw, "folder/conversations-001.json")
    source = HashedInput("folder/conversations-001.json", raw)
    for record, expected in zip(records, (first, second)):
        assert record.adapter_version == "chatgpt-conversation-v2"
        span = record.input_slice
        assert span.unit_sha256 == sha256(raw).hexdigest()
        assert span.payload_sha256 == record.sha256
        assert raw[span.start_byte:span.end_byte] == expected == source.read(span) == record.raw_bytes
    assert records[0].input_slice.end_byte < records[1].input_slice.start_byte


def test_unit_bytes_locator_and_payload_tampering_cannot_reuse_a_slice():
    source = HashedInput("synthetic.json", b"[first,second]")
    span = source.slice(1, 6)
    for replacement in (HashedInput("other.json", source.raw_bytes),
                        HashedInput(source.selector, b"[first,changed]")):
        with pytest.raises(ValueError, match="source_slice_input_mismatch"):
            replacement.read(span)
    with pytest.raises(ValueError, match="source_slice_payload_mismatch"):
        source.read(replace(span, payload_sha256="a" * 64))
    with pytest.raises(ValueError, match="source_slice_payload_mismatch"):
        source.read(replace(span, start_byte=2))


def test_reordering_shards_changes_provenance_location_not_conversation_identity():
    left, right = conversation("left"), conversation("right")
    original = {record.source_key: record for record in parse_shard(encode([left, right]), "conversations.json")}
    reordered = {record.source_key: record for record in parse_shard(encode([right, left]), "conversations-002.json")}
    for key, record in original.items():
        assert reordered[key].raw_bytes == record.raw_bytes
        assert reordered[key].sha256 == record.sha256
        assert reordered[key].input_slice != record.input_slice


@pytest.mark.parametrize("start,end", [(True, 2), (-1, 2), (1, 1), (0, 100), (0, 1.5)])
def test_source_slice_cannot_escape_unit(start, end):
    with pytest.raises(ValueError, match="invalid_source_slice_bounds"):
        HashedInput("synthetic", b"abc").slice(start, end)


@pytest.mark.parametrize("timestamp", [10**1000, 10**30, -10**30, "yesterday", True])
def test_unrepresentable_time_does_not_discard_conversation_or_invent_date(timestamp):
    obj = conversation()
    obj["mapping"]["user"]["message"]["create_time"] = timestamp
    (record,) = parse_shard(encode([obj]), "conversations.json")
    message = next(value for value in record.messages if value.node_id == "user")
    assert message.created_at_source is None
    assert "unrepresentable_message_time" in record.warnings
    assert record.user_text() == "नमस्ते 👋"
    assert record.source_tree()["mapping"]["user"]["message"]["create_time"] == timestamp


@pytest.mark.parametrize("channel", [[], {}, True, 1])
def test_unknown_channel_encoding_is_preserved_but_never_projected(channel):
    obj = conversation()
    obj["mapping"]["user"]["message"]["channel"] = channel
    (record,) = parse_shard(encode([obj]), "conversations.json")
    assert record.user_text() == ""
    assert record.source_tree()["mapping"]["user"]["message"]["channel"] == channel
