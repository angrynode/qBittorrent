import sys

sys.path.append("../")

from runner import Runner


def run(runner: Runner) -> None:
    res = runner.get_endpoint("app/webapiVersion")
    runner.assert_eq("text/plain; charset=UTF-8", res.headers["content-type"])
    runner.assert_eq(200, res.status_code)
    runner.assert_eq_response("2.17", res.text)
