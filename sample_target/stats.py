"""
Sample Target — Stats Module
Contains intentional bugs for BugSage AI to detect and fix.
"""


def calculate_average(numbers):
    """Calculate the arithmetic mean of a list of numbers.
    
    BUG: Raises ZeroDivisionError when numbers is empty.
    Should return 0.0 or raise a ValueError with a clear message.
    """
    total = sum(numbers)
    return total / len(numbers)  # BUG: no guard for empty list


def calculate_median(numbers):
    """Return the median value of a list."""
    if not numbers:
        raise ValueError("Cannot calculate median of empty list")
    sorted_nums = sorted(numbers)
    n = len(sorted_nums)
    mid = n // 2
    if n % 2 == 0:
        return (sorted_nums[mid - 1] + sorted_nums[mid]) / 2
    return sorted_nums[mid]


def calculate_std_dev(numbers):
    """Return the standard deviation of a list."""
    if not numbers:
        return 0.0
    avg = calculate_average(numbers)
    variance = sum((x - avg) ** 2 for x in numbers) / len(numbers)
    return variance ** 0.5


def calculate_mode(numbers):
    """Return the most frequent value."""
    if not numbers:
        return None
    freq = {}
    for n in numbers:
        freq[n] = freq.get(n, 0) + 1
    return max(freq, key=freq.get)
