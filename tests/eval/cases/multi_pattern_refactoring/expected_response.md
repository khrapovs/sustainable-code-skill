### 🌍 Sustainable Code Analysis

Here is the sustainable refactoring of your code, optimizing multiple computational and memory bottlenecks to reduce CPU cycles, power consumption, and carbon emissions.

---

### Inefficiencies Identified

1. **Manual Loop Appends vs List Comprehensions:** `for num in numbers: squared_list.append(...)` causes dynamic list resizing and Python bytecode overhead compared to list comprehensions.
2. **Redundant Membership Checks:** `if val in squared_list:` is redundant because `val` was just drawn from `squared_list`.
3. **Repeated String Concatenation ($O(N^2)$):** `text = text + " " + word` creates new string allocations on each iteration. Using `" ".join(words)` executes in $O(N)$ with single memory allocation.
4. **Nested Loop for Deduplication ($O(N^2)$):** Manual nested loops for duplicates scale quadratically. Using `list(set(data))` uses hash lookups in $O(N)$ time.
5. **Manual Accumulation vs Built-in `sum()`:** `for num in filtered: total += num` runs in interpreted Python loops instead of C-accelerated `sum(filtered)`.
6. **Redundant Arithmetic Steps:** Step-by-step reassignments collapsed into a single direct calculation.

---

### Optimized Code

The optimized version has been saved to `optimized.py`.

---

### Why This is Greener

1. **Reduced CPU Cycles:** Built-ins (`sum`, `join`, `set`) run in compiled C routines, avoiding Python interpreter loop overhead.
2. **Reduced Memory Allocations:** Eliminates intermediate string copies and redundant lists.
3. **Algorithmic Complexity Reduction:** Replaces $O(N^2)$ quadratic algorithms with $O(N)$ linear operations.

---

### Measure It Locally

Measure with CodeCarbon using `EmissionsTracker`:
```python
from codecarbon import EmissionsTracker

with EmissionsTracker() as tracker:
    # Benchmark execution
    pass
```
Check `emissions.csv` for electricity (kWh) and CO₂ emissions.
