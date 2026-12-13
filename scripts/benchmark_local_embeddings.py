"""Offline, synthetic-only E5 pilot. This command never accepts personal text."""
import argparse
import ctypes
import json
import math
import os
from pathlib import Path
import socket
from time import perf_counter

from littleinfinity.intelligence.local_e5 import EmbeddingUnavailable, LocalE5
from littleinfinity.retrieval.token_windows import WindowRecipe, passage_windows


DOCUMENTS = (
    ("painting", "मुझे खाली समय में जलरंग से चित्र बनाना पसंद है।"),
    ("running", "My goal is to finish a five kilometre run before September."),
    ("diet", "मैं vegetarian खाना खाता हूँ। My meals do not include meat."),
    ("project", "The Atlas software project review is scheduled for Friday afternoon."),
    ("coffee", "I normally choose coffee in the morning. I do not enjoy tea."),
    ("finance", "The household electricity bill is paid on the tenth day of each month."),
    ("movies", "The film club meets on Saturday to discuss science fiction movies."),
    ("music", "I practice the guitar for thirty minutes after dinner."),
)
QUESTIONS = (
    ("cross_language_hobby", "What kind of painting do I enjoy?", "painting"),
    ("exercise_goal", "What distance am I aiming to run?", "running"),
    ("mixed_language_diet", "मेरे खाने में मांस होता है या शाकाहारी खाना?", "diet"),
    ("project_schedule", "When is the Atlas review?", "project"),
    ("hindi_drink", "सुबह मैं कौन सा पेय पीना पसंद करता हूँ?", "coffee"),
    ("music_routine", "Which instrument do I rehearse in the evening?", "music"),
)


def _deny_network(*args, **kwargs):
    raise RuntimeError("network_disabled_in_synthetic_pilot")


def _peak_memory_bytes():
    if os.name != "nt":
        return None
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
            (name, ctypes.c_size_t) for name in (
                "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage",
                "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")]

    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    get_process = ctypes.windll.kernel32.GetCurrentProcess
    get_process.restype = wintypes.HANDLE
    memory_info = ctypes.windll.psapi.GetProcessMemoryInfo
    memory_info.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    memory_info.restype = wintypes.BOOL
    if not memory_info(get_process(), ctypes.byref(counters), counters.cb):
        return None
    return counters.PeakWorkingSetSize


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, required=True)
    args = parser.parse_args()
    # Blocking sockets is defence in depth: the provider only opens verified local files.
    socket.socket = _deny_network
    socket.create_connection = _deny_network
    started = perf_counter()
    provider = LocalE5(args.model_dir)
    load_seconds = perf_counter() - started
    started = perf_counter()
    documents = provider.encode([text for _, text in DOCUMENTS], kind="passage")
    passage_seconds = perf_counter() - started
    started = perf_counter()
    queries = provider.encode([text for _, text, _ in QUESTIONS], kind="query")
    query_seconds = perf_counter() - started
    outcomes = []
    for (case_id, _, expected), vector in zip(QUESTIONS, queries.vectors):
        ranking = sorted(((sum(a * b for a, b in zip(vector, passage)), document_id)
            for (document_id, _), passage in zip(DOCUMENTS, documents.vectors)), reverse=True)
        outcomes.append({"case": case_id, "expected": expected, "first": ranking[0][1],
            "top1_correct": ranking[0][1] == expected,
            "expected_rank": next(index for index, (_, key) in enumerate(ranking, 1) if key == expected)})
    # An unanswerable query still has a nearest neighbour. Its score is not a truth probability.
    unknown = provider.encode(["What is my passport number?"], kind="query").vectors[0]
    unknown_score = max(sum(a * b for a, b in zip(unknown, passage)) for passage in documents.vectors)
    alone = provider.encode([DOCUMENTS[0][1]], kind="passage").vectors[0]
    padding_cosine = sum(a * b for a, b in zip(alone, documents.vectors[0]))
    if not math.isclose(padding_cosine, 1.0, abs_tol=1e-6):
        raise RuntimeError("padding_invariance_failed")
    long_text = "We planned a morning walk beside the river. " * 45
    started = perf_counter()
    long_batch = provider.encode([long_text] * 4, kind="passage")
    long_seconds = perf_counter() - started
    oversized_rejected = False
    try:
        provider.encode(["watercolor " * 1000], kind="passage")
    except EmbeddingUnavailable as error:
        oversized_rejected = str(error) == "embedding_input_exceeds_token_budget"
    if not oversized_rejected:
        raise RuntimeError("silent_truncation_detected")
    window_source = ("जलरंग से चित्र बनाना 🙂. Evening watercolor practice.\n" * 120)
    windows = passage_windows(window_source, provider.passage_token_count)
    reached = 0
    for window in windows:
        if window.start > reached or window.token_count > 450:
            raise RuntimeError("token_window_coverage_failed")
        reached = window.end
    if reached != len(window_source):
        raise RuntimeError("token_window_coverage_failed")
    for position in range(0, len(windows), 8):
        provider.encode([window_source[item.start:item.end] for item in windows[position:position + 8]], kind="passage")
    report = {
        "synthetic_only": True, "python_sockets_blocked": True, "recipe_id": provider.recipe.id,
        "model_id": provider.recipe.model_id, "revision": provider.recipe.revision,
        "runtime": provider.recipe.runtime, "dimensions": provider.recipe.dimensions,
        "load_seconds": round(load_seconds, 3), "passage_seconds_8_short": round(passage_seconds, 3),
        "query_seconds_6_short": round(query_seconds, 3),
        "long_batch_seconds": round(long_seconds, 3), "long_batch_token_counts": long_batch.token_counts,
        "long_passages_per_second": round(4 / long_seconds, 3),
        "peak_process_working_set_bytes": _peak_memory_bytes(),
        "padding_cosine": round(padding_cosine, 6), "oversized_rejected": oversized_rejected,
        "window_recipe_id": WindowRecipe().id, "unicode_windows": len(windows),
        "unicode_windows_complete_coverage": reached == len(window_source),
        "top1_accuracy": sum(item["top1_correct"] for item in outcomes) / len(outcomes),
        "questions": outcomes, "unknown_nearest_cosine": round(unknown_score, 6),
        "unknown_note": "Nearest-neighbour retrieval cannot establish support or abstain by itself.",
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
