"""Sorting algorithms used to prioritise parcels."""
import random


def urgency_key(p):
    """Earlier deadline first, then higher priority, then id (deterministic)."""
    return (p.deadline, p.priority, p.pid)


def merge_sort(items, key=lambda x: x):
    """Stable, O(n log n) in every case, O(n) extra space."""
    if len(items) <= 1:
        return list(items)
    mid = len(items) // 2
    left, right = merge_sort(items[:mid], key), merge_sort(items[mid:], key)
    out, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if key(right[j]) < key(left[i]):
            out.append(right[j])
            j += 1
        else:
            out.append(left[i])
            i += 1
    return out + left[i:] + right[j:]


def quick_sort(items, key=lambda x: x, seed=0):
    """Randomised 3-way quick sort: average O(n log n), worst O(n^2)."""
    a = list(items)
    rng = random.Random(seed)
    stack = [(0, len(a) - 1)]
    while stack:
        lo, hi = stack.pop()
        if lo >= hi:
            continue
        pivot = key(a[rng.randint(lo, hi)])
        lt, i, gt = lo, lo, hi
        while i <= gt:
            k = key(a[i])
            if k < pivot:
                a[lt], a[i] = a[i], a[lt]
                lt += 1
                i += 1
            elif k > pivot:
                a[i], a[gt] = a[gt], a[i]
                gt -= 1
            else:
                i += 1
        stack.append((lo, lt - 1))
        stack.append((gt + 1, hi))
    return a


def insertion_sort(items, key=lambda x: x):
    """Stable, O(n^2) average and worst, O(n) on already sorted input."""
    a = list(items)
    for i in range(1, len(a)):
        cur, j = a[i], i - 1
        while j >= 0 and key(a[j]) > key(cur):
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = cur
    return a
