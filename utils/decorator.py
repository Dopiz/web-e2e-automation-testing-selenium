import pytest


def parametrize(test_data: list[dict]):
    """Shorthand for data-driven parametrize with indirect ``data`` fixture."""
    return pytest.mark.parametrize(
        "data",
        test_data,
        ids=lambda d: d.get("description"),
        indirect=True,
    )
