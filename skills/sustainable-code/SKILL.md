---
name: sustainable-code
description: 'Measure and optimize Python code to reduce CO₂ emissions. Use when: writing computationally intensive code, refactoring for efficiency, or comparing algorithm choices. Provides real emissions measurements and actionable optimizations.'
compatibility: Requires Python 3.8+, uv (auto-installs CodeCarbon>=2.4.1), and Linux/macOS/Windows 11+ for hardware metrics
---

# Sustainable Code

Measure Python code electricity consumption and CO₂ emissions using CodeCarbon, then propose and benchmark greener alternatives with quantified impact.

## When to Use

**In scope:**
- Optimizing computationally intensive Python functions
- Comparing performance vs. sustainability trade-offs
- Refactoring algorithms for lower carbon footprint
- Benchmarking before/after implementations

**Out of scope:**
- Cloud or infrastructure sustainability (use cloud provider tools)
- GenAI API call emissions (use EcoLogits)
- Network, disk I/O, or deep system-level tuning
- CodeCarbon configuration tuning or API tokens
- Non-Python languages (Python-only MVP)
- Production monitoring (one-time analysis only)

## Available Scripts

- **`scripts/helpers.py`** — Self-contained PEP 723 script (`uv run`) that runs Python files under CodeCarbon to measure emissions (`measure`) or compare two implementations (`compare`).

See [references/SETUP.md](references/SETUP.md) for `uv` installation and hardware-metric troubleshooting, and [references/EXAMPLES.md](references/EXAMPLES.md) for worked examples.

## Workflow

Rely on `scripts/helpers.py` for all measurements — never estimate or guess emissions. All `scripts/helpers.py` paths below are relative to the skill directory root.

1. **Measure baseline**
   - For a `.py` file:
     ```bash
     uv run scripts/helpers.py measure path/to/code.py
     ```
   - For an inline snippet: write it to a temporary `.py` file first, then run `measure`.
   - Record CO₂ (`kg CO₂eq`), energy (`kWh`), duration (`s`), and emissions rate (`g CO₂/s`).

2. **Identify inefficiencies and write the greener alternative**
   - Preserve original functionality and keep changes practical and readable (avoid micro-optimizations or unnecessary dependencies).
   - Target the high-impact patterns below.
   - **When optimizing a `.py` file** and file-writing tools are available: save the optimized version to `optimized.py` in the same directory and summarize the changes rather than repeating the full code inline.

3. **Benchmark before and after**
   ```bash
   uv run scripts/helpers.py compare path/to/before.py path/to/after.py
   ```
   (Use `--json` if you also need a JSON block alongside the text output.)

4. **Report the quantified impact** using this response structure:

```markdown
🌍 **Sustainable Code Analysis**

Original Code:
- CO₂: X.XXXXXX kg CO₂eq
- Energy: Y.YYYYYYYY kWh
- Duration: Z seconds

Optimized Code:
- CO₂: X.XXXXXX kg CO₂eq ✓
- Energy: Y.YYYYYYYY kWh
- Duration: Z seconds

**Impact: Z% reduction** ↓

Here's the optimized code (for inline snippets; when optimizing a `.py` file, state `Saved to optimized.py` and omit the code block):
[CODE BLOCK]

**Why this is greener:**
1. [Technical reason 1]
2. [Technical reason 2]
3. [Trade-offs if any]
```

## Key Optimization Patterns

| Pattern | Issue | Optimization | Typical Savings |
|---------|-------|--------------|-----------------|
| Nested loops | O(n²) complexity | Vectorization (NumPy/Pandas), sets, hashing | 80-99% |
| Full file load | High RAM usage | Streaming, generators | 70-90% |
| Manual iteration | CPU overhead | Built-ins, comprehensions, libraries | 50-80% |
| Algorithm choice | Wrong complexity class | Better algorithm / O(n log n) or O(n) | 60-95% |
| Redundant calls | Duplicate work | Caching, memoization, lazy evaluation | 40-75% |

## Rules & Limitations

- **Always measure, never guess:** Do not make optimization claims without running CodeCarbon on identical test data.
- **Accept CodeCarbon defaults:** Do not recommend API tokens, config changes, or optional CodeCarbon features.
- **Short-running code:** CodeCarbon overhead can dominate sub-second scripts; use realistic workloads (1+ seconds) when benchmarking.
- **Scope limits:** Measurements reflect local CPU/GPU/RAM using country-level grid averages, and results for parallel/async code may vary.

## Resources

- **Setup & Troubleshooting:** [references/SETUP.md](references/SETUP.md)
- **Examples:** [references/EXAMPLES.md](references/EXAMPLES.md)
- **CodeCarbon Docs:** https://docs.codecarbon.io/
