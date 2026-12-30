import sys

sys.path.append("../")

from runner import Runner


def run(runner: Runner) -> None:
    res = runner.get_endpoint("torrents/info")
    runner.assert_eq("application/json", res.headers["content-type"])
    runner.assert_eq(200, res.status_code)
    runner.assert_eq_response([], res.json())
