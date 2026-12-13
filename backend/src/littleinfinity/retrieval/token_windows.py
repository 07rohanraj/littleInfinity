"""Token-bounded Unicode windows with exact source offsets and no truncation.

The caller supplies the actual provider's prefixed/special-token counter. This
does not change lexical chunks or infer that a window contains a personal fact.
"""
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from typing import Callable


@dataclass(frozen=True)
class WindowRecipe:
    max_tokens: int = 450
    max_characters: int = 4000
    overlap_characters: int = 256
    algorithm: str = "bounded-prefix-bisection-quarter-overlap-v1"

    def __post_init__(self):
        if (type(self.max_tokens) is not int or not 32 <= self.max_tokens <= 512
                or type(self.max_characters) is not int or not 32 <= self.max_characters <= 4000
                or type(self.overlap_characters) is not int
                or not 0 <= self.overlap_characters < self.max_characters
                or self.algorithm != "bounded-prefix-bisection-quarter-overlap-v1"):
            raise ValueError("invalid_token_window_recipe")

    @property
    def id(self) -> str:
        return sha256(json.dumps(asdict(self), sort_keys=True, separators=(",", ":")).encode()).hexdigest()


@dataclass(frozen=True)
class TokenWindow:
    start: int
    end: int
    token_count: int


def passage_windows(text: str, count_tokens: Callable[[str], int], *,
                    recipe: WindowRecipe = WindowRecipe()) -> tuple[TokenWindow, ...]:
    """Return at most1000 windows over at most65536 Unicode codepoints.

    Every source character is covered, including whitespace. Callers may omit
    blank-only windows from embeddings while retaining their original source.
    Bisection need not find the longest possible prefix for nonmonotonic BPE;
    each chosen prefix is independently counted and must fit the budget.
    """
    if not isinstance(text, str) or len(text) > 65536 or not callable(count_tokens):
        raise ValueError("invalid_token_window_input")
    if not isinstance(recipe, WindowRecipe):
        raise ValueError("invalid_token_window_recipe")

    def count(value):
        tokens = count_tokens(value)
        if type(tokens) is not int or tokens < 0:
            raise ValueError("invalid_token_window_count")
        return tokens

    if count("") > recipe.max_tokens:
        raise ValueError("token_window_prefix_exceeds_budget")
    start = 0
    windows = []
    while start < len(text):
        if len(windows) == 1000:
            raise ValueError("token_window_limit_exceeded")
        end = min(start + recipe.max_characters, len(text))
        tokens = count(text[start:end])
        if tokens > recipe.max_tokens:
            lo, hi = start, end
            while hi - lo > 1:
                mid = (lo + hi) // 2
                if count(text[start:mid]) <= recipe.max_tokens:
                    lo = mid
                else:
                    hi = mid
            end = lo
            if end == start:
                raise ValueError("token_window_character_exceeds_budget")
            tokens = count(text[start:end])
        if tokens > recipe.max_tokens:
            raise ValueError("token_window_budget_exceeded")
        windows.append(TokenWindow(start, end, tokens))
        if end == len(text):
            break
        start = end - min(recipe.overlap_characters, (end - start) // 4)
    return tuple(windows)
