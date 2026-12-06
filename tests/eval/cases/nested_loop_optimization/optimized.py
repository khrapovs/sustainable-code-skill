"""Optimized version - set-based lookup for O(N + M) complexity."""


def find_common_elements(first: list[int], *, second: list[int]) -> list[int]:
    second_set = set(second)  # O(M) conversion
    return [item for item in first if item in second_set]  # O(N) lookup
