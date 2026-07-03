"""Allure report integration helpers.

`split_data_parameter` reaches into allure-pytest internals (listener cache / logger); validated against the
pinned allure-pytest 2.15.3 — re-verify when upgrading.
"""

from allure_commons.model2 import Parameter


def flatten_case(case: dict, prefix: str = "") -> dict:
    """Flatten nested dicts with dot notation: {"expected": {"code": "TW"}} -> {"expected.code": "TW"}."""
    flat = {}
    for key, value in case.items():
        name = f"{prefix}{key}"
        if isinstance(value, dict):
            flat.update(flatten_case(value, prefix=f"{name}."))
        else:
            flat[name] = value
    return flat


def split_data_parameter(item) -> None:
    """Replace the single auto-generated `data` parameter in the Allure result with one parameter per case key,
    so the report shows e.g. `keyword` / `description` instead of one truncated dict blob.
    """
    callspec = getattr(item, "callspec", None)
    case = callspec.params.get("data") if callspec else None
    if not isinstance(case, dict):
        return

    listener = item.config.pluginmanager.get_plugin("allure_listener")
    if not listener:
        return
    uuid = listener._cache.get(item.nodeid)
    test_result = listener.allure_logger.get_test(uuid) if uuid else None
    if not test_result:
        return

    test_result.parameters = [p for p in test_result.parameters if p.name != "data"]
    test_result.parameters.extend(Parameter(name=name, value=repr(value)) for name, value in flatten_case(case).items())
