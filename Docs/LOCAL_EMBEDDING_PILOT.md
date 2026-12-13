# Local embedding pilot

13 December 2026. This is a synthetic CPU feasibility measurement, not enabled semantic search or personal knowledge extraction. The application dependency lock and exact/lexical search remain independent of this optional runtime.

## Model and safety boundary

The base [multilingual-E5-small model card](https://huggingface.co/intfloat/multilingual-e5-small) specifies 384 dimensions, a 512-token input limit, masked mean pooling, normalization and query/passage prefixes, including for non-English text. It declares MIT licensing. The [Xenova ONNX conversion](https://huggingface.co/Xenova/multilingual-e5-small/tree/761b726dd34fb83930e26aab4e9ac3899aa1fa78) provides a compact CPU candidate. Only these two public files were downloaded at that immutable revision:

| File | Bytes | SHA256 |
| --- | ---: | --- |
| `onnx/model_quantized.onnx` | 118,308,185 | `f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193` |
| `tokenizer.json` | 17,082,730 | `0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39` |

Combined files occupy about 129.1 MiB, excluding the optional environment. No whole model repository, PyTorch, GPU runtime or build tools are required. Model binaries stay outside Git in the ignored local tools area. Retain upstream licence notices if packaging/distributing weights later; the pilot does not distribute them.

`intelligence/local_e5.py` verifies file sizes and hashes before loading through ONNX Runtime and the local tokenizer. It has no download, remote code, cloud fallback or database path. It disables ONNX telemetry, uses CPU-only execution with two intra-op threads, bounds calls to eight texts/16,384 characters per text and refuses any input exceeding512 tokens including prefixes/special tokens. Imported text is never truncated silently. Callers must enforce evidence permissions before encoding; this provider itself has no account access.

The benchmark accepts only a model directory and uses fixed synthetic examples. Python socket construction is blocked during inference as defence in depth; this is not an OS firewall or proof that arbitrary native code cannot communicate. The actual provider opens verified local files only. Model download requests contained public file names and no personal content.

## Reproduction

Create a separate Python 3.13 environment on a drive with space, install `scripts/requirements-embedding-pilot.lock` using binary wheels and no package cache, and download the two files above into a selected local directory. The small top-level requirements file records the intended three direct dependencies; the lock captures this pilot's transitive versions. [ONNX Runtime's published wheels](https://pypi.org/project/onnxruntime/1.32.0/) support this CPU environment. Do not install these packages into the application environment merely to run exact search.

From the repository root in PowerShell, using that environment's Python:

```powershell
$env:PYTHONPATH = Join-Path (Get-Location) 'backend/src'
$env:HF_HUB_OFFLINE = '1'
$env:HF_HUB_DISABLE_TELEMETRY = '1'
$env:DO_NOT_TRACK = '1'
python scripts/benchmark_local_embeddings.py --model-dir <verified-local-model-directory>
```

The command outputs fixture IDs, aggregate timings, token counts and quality results; it accepts no personal input file. Windows peak process working set includes runtime/model memory and is not a whole-system measurement.

## Observed results and engineering decision

Initial dynamic-int8 execution pooled several items per forward call. One passage encoded alone versus with other passages had cosine 0.997123. Different batch contents affect quantized activations; unchanged text could therefore acquire different vectors during incremental imports. The provider now executes each item separately with no padding and records that policy in the recipe fingerprint. In the final pilot the same comparison had cosine 1.0. The fixture checks a 1e-6 cosine tolerance; this is not a promise of byte-identical results across hardware/runtime upgrades.

| Measurement | Final synthetic run |
| --- | ---: |
| Runtime | ONNX Runtime 1.32.0, Tokenizers 0.23.3, NumPy 2.2.6 |
| Load, including integrity verification | 6.767 seconds |
| Eight short passages | 0.472 seconds |
| Six short queries | 0.237 seconds |
| Four passages of 455 tokens each | 3.224 seconds, about 1.241 passages/second |
| Peak process working set | 516,591,616 bytes, about 492.7 MiB |
| English/Hindi/mixed-script expected result ranked first | 6/6 questions over 8 documents |
| Long mixed Unicode text windowing | 5 windows; complete character coverage; every window encoded within budget |
| Oversized input | Rejected before inference |
| Unanswerable passport-number question | Still returned a nearest cosine of 0.798957 |

Recipe fingerprint: `22a8a1971ab0df0f2e736ae122d172a8f7a6778fa3760712fd757d8d0eb3b14f`. It covers model/revision, weight/tokenizer digests, runtime versions/execution policy, dimensions, token limit, prefixes, pooling and normalization. This identifies encoding behavior; a future database embedding-set ID must additionally bind chunking/context recipes and eligible generation scope. Equal vector dimensions never establish compatible generations.

`retrieval/token_windows.py` now supplies a separately versioned recipe: at most 450 actual prefixed/special tokens and 4000 Unicode characters per window, with overlap bounded by 256 characters and a quarter of the window. It returns exact original character offsets, bounds input to 65,536 characters and output to 1000 windows, and fails explicitly on unrepresentable/beyond-budget work. Larger evidence must be partitioned by a future coordinator with global offsets. Whitespace is retained in coverage; blank-only windows can be omitted from embeddings. The original lexical chunk recipe is unchanged.

Six questions are a correctness smoke test, not representative recall, identity resolution, negation understanding or extraction accuracy. An unknown question's high cosine demonstrates why similarity cannot establish a personal fact or an abstention threshold. The initial and final timings are single observations under concurrent development/test load; no speedup or SLA is inferred.

Two single-item runs measured about 1.24–1.92 long passages/second. At those observed rates, 100,000 similar passages imply about 14.5–22.4 hours of inference alone. Applying the existing Notion 0.5–1.2M token *scenario* at 450 new tokens/passage gives roughly 1,112–2,667 passages and 10–36 minutes, before overlap, short-page boundaries, I/O, permission checks and index writes. These are extrapolations, not measured corpus counts. Mail/other Takeout need deterministic representation/quotation deduplication before such arithmetic is meaningful. Do not use short-query throughput to estimate a full backfill.

## Remaining acceptance gates

- Persist token-window mappings and global source offsets through the common coordinator; existing 4000-character lexical chunks must not simply be sent to E5. The bounded planner and real-tokenizer synthetic coverage proof above are implemented.
- Durable embedding generation mappings, exact evidence/context revisions, transactional publish/cancel/retry and correction/deletion invalidation; no stale vectors in retrieval or backups.
- PostgreSQL vector support and filtered-recall evaluation before indexing. No separate vector database is justified by this pilot.
- Larger synthetic/authorized local evaluation with mixed languages, negation, repeated content, distractors, long documents, unsupported questions and source exclusions. Compare hybrid fusion with the existing literal/lexical baseline.
- Measured storage/memory preflight, bounded backfill scheduling, model-upgrade rebuild/recovery and an explicit model-disabled fallback. No automatic personal import or cloud disclosure is enabled here.

Independent read-only review found no blocker for the isolated pilot, and identified the batch-dependence and socket-isolation caveats above. Contract tests validate generation changes, finite normalized outputs, bounded collections and file-integrity rejection without requiring model packages in the core test environment.
