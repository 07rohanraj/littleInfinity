from dataclasses import replace

import pytest

from littleinfinity.retrieval.token_windows import WindowRecipe, passage_windows


def test_unicode_windows_cover_every_character_with_budgeted_prefix_and_overlap():
    text = "जलरंग🙂 English and हिन्दी\n" * 200
    # Synthetic counted tokenizer includes prefix/special-token overhead.
    counter = lambda value: len(value) + 7
    windows = passage_windows(text, counter)
    assert windows[0].start == 0 and windows[-1].end == len(text)
    reached = 0
    for window in windows:
        assert window.start <= reached < window.end
        assert window.token_count == counter(text[window.start:window.end]) <= 450
        reached = window.end
    assert all(left.start < right.start < left.end for left, right in zip(windows, windows[1:]))


def test_whitespace_is_preserved_and_empty_source_has_no_windows():
    assert passage_windows("", len) == ()
    text = "first" + " " * 12000 + "last"
    windows = passage_windows(text, lambda value: len(value.split()) + 2)
    assert windows[-1].end == len(text)
    assert all(right.start <= left.end for left, right in zip(windows, windows[1:]))


@pytest.mark.parametrize("counter,code", [
    (lambda _: 513, "prefix_exceeds_budget"),
    (lambda value: 1 if not value else 600, "character_exceeds_budget"),
    (lambda _: True, "invalid_token_window_count"),
    (lambda _: -1, "invalid_token_window_count"),
])
def test_unrepresentable_or_invalid_tokenizer_fails_explicitly(counter, code):
    with pytest.raises(ValueError, match=code):
        passage_windows("some text", counter)


def test_storage_and_overlap_recipe_changes_have_distinct_identities():
    original = WindowRecipe()
    assert replace(original).id == original.id
    assert replace(original, max_tokens=400).id != original.id
    assert replace(original, overlap_characters=100).id != original.id


def test_window_count_and_source_size_have_hard_limits():
    with pytest.raises(ValueError, match="invalid_token_window_input"):
        passage_windows("x" * 65537, len)
    with pytest.raises(ValueError, match="token_window_limit_exceeded"):
        passage_windows("x" * 65536, len, recipe=WindowRecipe(max_tokens=32, max_characters=32, overlap_characters=8))
