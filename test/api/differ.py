import json
from typing import Any


# This class allows to compare an expected result with a found result.
#
# It is constructed from two arbitrary python values. If you'd like to load
# an expected test output from a file, use `FileDiffer` instead.
#
# Only lists and stringy keys in dicts are supported.
#
# Additional comparison option:
#
# - expected integers can be replaced with `__ANY_INT_LT_0__`, `__ANY_INT_LE_0__`,
#   `__ANY_INT_GT_0__`, `__ANY_INT_GE__0`  or `__ANY_INT__` (eg. for values that
#   are usually positive or 0, but can also be -1)
# - an additional `replace` dict will perform string replace operations on found
#   stringy values (does not affect keys); the replace key can be contained and
#   not strictly equal to the value
class Differ:
    def __init__(
        self,
        expected: Any,
        found: Any,
        replace: dict[str, str] | None = None,
        expected_filename: str | None = None,
    ):
        if replace is None:
            replace = {}

        self.expected = expected
        self.expected_filename = expected_filename
        self.found = found
        self.replace = replace

    # This method is a semi-strict comparison.
    #
    # Criteria:
    #
    # - list items have to match, and order is important
    # - dict items have to match, and order is not important (extra items
    #   found are an error, unlike a semver equality)
    # -
    def assert_eq(self) -> None:
        try:
            self._assert_eq_item([], self.expected, self.found)
        except Exception as e:
            if self.expected_filename is not None:
                expected = f"Expected content from file {self.expected_filename}"
            else:
                # If no file is provided, the value is probably short and can be printed inline
                expected = f"Expected: {self.fmt_found(self.expected)}"
            raise Exception(
                f"Expected output doesn't match found output (see inner exceptions higher up in the logs).\n{expected}\nFound:\n{self.fmt_found(self.found)}\n\nThis is the outer failed comparison. See higher in the logs for details about the value which didn't match."
            ) from e

    # Helper function to provide context of where a diff error emerged.
    #
    # Lets the programmer know that the error was in the overall result
    # (eg. expected list, found array), or that it happened at a specific
    # key, eg. `0['foo']` or `results['foo']['bar']`.
    def fmt_acc(self, acc: list[str]) -> str:
        if len(acc) == 0:
            return "in outer result"
        formatted = f"at key {acc[0]}"
        count = 1
        while count < len(acc):
            formatted += f"['{acc[count]}']"
            count += 1
        return formatted

    # We reserialize to json the found value (unless it's a simple str/int)
    # so that it can be copy-pasted to start forming the output.
    def fmt_found(self, found: Any) -> str:
        return json.dumps(found, indent=2)

    # Compare two items, throwing a helpful exception containing the location
    # where the error occurred if the items do not match.
    #
    # This is a semi-strict equality used in `assert_eq`.
    def _assert_eq_item(self, acc: list[str], expected: Any, found: Any) -> None:
        if isinstance(expected, str):
            return self._assert_eq_str(acc, expected, found)
        elif isinstance(expected, list):
            return self._assert_eq_list(acc, expected, found)
        elif isinstance(expected, dict):
            return self._assert_eq_dict(acc, expected, found)
        elif isinstance(expected, int):
            return self._assert_eq_int(acc, expected, found)
        elif expected is None:
            return self._assert_eq_none(acc, found)
        else:
            raise Exception(
                f"Cannot diff type {type(expected).__name__} at key {self.fmt_acc(acc)}"
            )

    # Compares two item, expecting a stringy value, with the exception
    # of `__ANY_INT` special values. Replacements defined in the `replace`
    # dict are also applied.
    def _assert_eq_str(self, acc: list[str], expected: str, found: Any) -> None:
        if expected.startswith("__ANY_INT_"):
            self._assert_eq_any_int(acc, expected, found)
            return

        if not isinstance(found, str):
            raise Exception(
                f"Expected string {self.fmt_acc(acc)}, found {type(found).__name__}\nGot:\n{self.fmt_found(found)}"
            )

        for replace_key, replace_val in self.replace.items():
            expected = expected.replace(replace_key, replace_val)

        if expected != found:
            raise Exception(
                f"String value does not match {self.fmt_acc(acc)}\nExpected:{expected}\nGot:\n{found}"
            )

    # Compares two items, expecting an integer matching a special value.
    def _assert_eq_any_int(self, acc: list[str], expected: str, found: Any) -> None:
        if not isinstance(found, int):
            raise Exception(
                f"Expected integer {self.fmt_acc(acc)}, found {type(found).__name__}\nGot:\n{self.fmt_found(found)}"
            )

        if expected == "__ANY_INT__":
            return
        elif expected == "__ANY_INT_LT_0__":
            if found >= 0:
                raise Exception(
                    f"Expected integer < 0 {self.fmt_acc(acc)}, found {found}"
                )
        elif expected == "__ANY_INT_LE_0__":
            if found > 0:
                raise Exception(
                    f"Expected integer <= 0 {self.fmt_acc(acc)}, found {found}"
                )
        elif expected == "__ANY_INT_GT_0__":
            if found <= 0:
                raise Exception(
                    f"Expected integer > 0 {self.fmt_acc(acc)}, found {found}"
                )
        elif expected == "__ANY_INT_GE_0__":
            if found < 0:
                raise Exception(
                    f"Expected integer >= 0 {self.fmt_acc(acc)}, found {found}"
                )
        else:
            raise Exception(f"Unrecognized special key {expected} {self.fmt_acc(acc)}")

    # Compares two items, expecting an integer with strict equality
    def _assert_eq_int(self, acc: list[str], expected: int, found: Any) -> None:
        if not isinstance(found, int):
            raise Exception(
                f"Expected integer {self.fmt_acc(acc)}, found {type(found).__name__}\nGot:\n{self.fmt_found(found)}"
            )

        if found != expected:
            raise Exception(
                f"Expected integer {expected} {self.fmt_acc(acc)}, found {found}"
            )

    # Checks if the provided value is None/null.
    #
    # TODO: should we also allow not providing the key in this case? If so,
    #       this logic needs to be changed in _assert_eq_item method.
    def _assert_eq_none(self, acc: list[str], found: Any) -> None:
        if found is not None:
            raise Exception(
                f"Expected null {self.fmt_acc(acc)}, found {type(found).__name__}\nGot:\n{self.fmt_found(found)}"
            )

    # Compares two items, expecting a list with strict ordering
    def _assert_eq_list(self, acc: list[str], expected: list[Any], found: Any) -> None:
        if not isinstance(found, list):
            raise Exception(
                f"Expected list {self.fmt_acc(acc)}, found {type(found).__name__}\nGot:\n{self.fmt_found(found)}"
            )

        count = 0
        for item in expected:
            if count + 1 > len(found):
                raise Exception(
                    f"Missing item in list {self.fmt_acc(acc)}, with {count} previous matching elements (expected {len(expected)} items, found {len(found)} items)\nGot:\n{self.fmt_found(found)}"
                )
            # TODO: int acc
            self._assert_eq_item(acc + [str(count)], item, found[count])
            count += 1

        if count < len(found):
            raise Exception(
                f"Extra item in list {self.fmt_acc(acc)}, with {count} previous matching elements and {len(found) - count} extra elements.\nGot:\n{self.fmt_found(found)}"
            )

    def _assert_eq_dict(
        self, acc: list[str], expected: dict[Any, Any], found: Any
    ) -> None:
        if not isinstance(found, dict):
            raise Exception(
                f"Expected dict {self.fmt_acc(acc)}, found {type(found).__name__}\nGot:\n{self.fmt_found(found)}"
            )

        for key, value in expected.items():
            # Only str-keyed dicts are supported
            if not isinstance(key, str):
                raise Exception(
                    f"Broken test case: you should only have string dict keys {self.fmt_acc(acc)}"
                )
            if key not in found:
                raise Exception(f"Missing dict key {key} {self.fmt_acc(acc)}")
            self._assert_eq_item(acc + [key], value, found[key])

        # Here we are stricter than semver. An extra field in the response is an error.
        for key, value in found.items():
            if key not in expected:
                raise Exception(
                    f"Extra key {key} in dict {self.fmt_acc(acc)}\nGot:\n{self.fmt_found(found)}"
                )


# This is a special Differ that will take a file path as `expected`
# input and load it as a JSON value.
class FileDiffer(Differ):
    def __init__(
        self,
        expected_filename: str,
        found: Any,
        replace: dict[str, str] | None = None,
    ):
        with open(expected_filename) as file:
            expected = json.load(file)

        super().__init__(expected, found, replace, expected_filename=expected_filename)
