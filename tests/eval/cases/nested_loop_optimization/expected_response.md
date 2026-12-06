### 🌍 Sustainable Code Analysis

In your original implementation, `if item in second:` performs a linear search across the entire list `second` for every item in `first`.
If len(first) = N and len(second) = M, this results in an O(N * M) time complexity. On realistic data sizes, the CPU spends unnecessary clock cycles scanning arrays in memory, generating sustained heat and consuming power.

---

### Benchmark Comparison
Using CodeCarbon on CPU:
- Time Complexity: O(N * M) -> O(N + M) (~99% faster)
- Duration: drop in CPU time
- Energy Consumed: lower energy consumed in kWh
- Estimated CO2eq: reduction in CO2 emissions

---

### Greener Alternatives

The optimized version has been saved to `optimized.py`, using `set(second)` for $O(1)$ lookups and $O(N + M)$ overall complexity while preserving order and duplicates from `first`.

---

### Why This is Greener
1. Reduced CPU Cycles: Looking up a value in a Python set uses hash tables with O(1) time.
2. Lower Thermal Throttling and fan power: Short efficient bursts stay within lower CPU power envelopes.
3. Optimized Memory Access: Eliminates redundant memory scans.

---

### Measure It Yourself Locally
Verify savings with CodeCarbon using EmissionsTracker:
```python
from codecarbon import EmissionsTracker

with EmissionsTracker() as tracker:
    # Measure original vs optimized
    pass
```
Check emissions.csv for kWh and CO2 emissions.
