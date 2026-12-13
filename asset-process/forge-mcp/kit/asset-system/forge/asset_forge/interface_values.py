"""Bounds shared by the portable UI compiler and Forge."""
def _integer(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"Expected an integer in {low}..{high}")
    return value
