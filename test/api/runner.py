import json
import time
from collections.abc import Callable
from typing import Any, Self

from requests import Response, get, post

from differ import Differ, FileDiffer


class Runner:
    def __init__(self, qbt_port: str, qbt_profile_dir: str, rtorrent_ip_port: str):
        self.qbt_port = qbt_port
        self.qbt_profile_dir = qbt_profile_dir
        self.rtorrent_ip_port = rtorrent_ip_port

        # The default test torrent provided in the test suite
        self.testtorrent = {
            "v1": "ac3b251029615c543c6e1b319a7e4961e760aeb4",
            "v2": "b759d477b860432a67e197f42ced6d9bf6f9b1c8569b789548cda1f0e7f8541e",
            "torrentid": "b759d477b860432a67e197f42ced6d9bf6f9b1c8",
        }

    def _endpoint(self, endpoint: str) -> str:
        return f"http://localhost:{self.qbt_port}/api/v2/{endpoint}"

    def get_endpoint(
        self, endpoint: str, params: dict[str, str] | None = None
    ) -> Response:
        if params is None:
            params = {}
        url = self._endpoint(endpoint)
        print(f"GET {url} with params {params}")
        return get(url, params=params)

    def post_endpoint(
        self,
        endpoint: str,
        data: dict[str, Any] | None = None,
        params: dict[str, str] | None = None,
    ) -> Response:
        if data is None:
            data = {}
        if params is None:
            params = {}

        url = self._endpoint(endpoint)
        print(f"POST {url} (keys: {list(data.keys())})")
        return post(url, data=data, params=params)

    def post_multipart_endpoint(
        self, endpoint: str, data: dict[str, Any] | None = None
    ) -> Response:
        if data is None:
            data = {}

        url = self._endpoint(endpoint)
        print(f"POST {url} (keys: {list(data.keys())})")
        return post(url, files=data)

    # Here we define the values to be replaced in stringy values expected.
    def replace_values(self) -> dict[str, str]:
        replace = {}
        replace["__QBT_PROFILE_DIR__"] = self.qbt_profile_dir
        replace["__RTORRENT_IP_PORT__"] = self.rtorrent_ip_port
        return replace

    def assert_eq(self, expected: Any, found: Any) -> None:
        if expected != found:
            raise Exception(
                f"Assertion failed!\nExpected: `{expected}`\nFound: `{found}`"
            )

    def assert_eq_response(self, expected: Any, found: Any) -> None:
        differ = Differ(expected, found, replace=self.replace_values())
        differ.assert_eq()

    def assert_eq_response_file(self, expected_filename: str, found: Any) -> None:
        differ = FileDiffer(expected_filename, found, replace=self.replace_values())
        differ.assert_eq()

    # Some tests need to wait until qBittorrent internal state changes.
    #
    # We provide a method to wait with a timeout, and a lambda function to check
    # if the condition has successfully been reached.
    #
    # The timeout time is approximate.
    def retry_until(
        self, timeout_seconds: int, condition: Callable[[Self], bool]
    ) -> None:
        count = 0
        while count < timeout_seconds * 2:
            if condition(self):
                return
            time.sleep(0.5)
            count += 1

        raise Exception(
            f"Timeout waiting {timeout_seconds} seconds for condition to come true"
        )

    # Tiny helper for when cases need to alter the data somehow.
    #
    # For example, cases/_4_add_peers.py reuses cases/_3_torrent_properties.success.output but
    # expects 1 peer instead of 0, at some point.
    def load_case_output(self, expected_filename: str) -> Any:
        with open(expected_filename) as file:
            return json.load(file)
