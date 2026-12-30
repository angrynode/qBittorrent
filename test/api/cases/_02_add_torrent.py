import sys

sys.path.append("../")

from runner import Runner


def run(runner: Runner) -> None:
    res = runner.get_endpoint("torrents/info")
    runner.assert_eq("application/json", res.headers["content-type"])
    runner.assert_eq(200, res.status_code)
    runner.assert_eq_response([], res.json())

    # Bad torrent added means 415 Unsupported media type
    res = runner.post_multipart_endpoint(
        "torrents/add", data={"torrents": "this is not a torrent file"}
    )
    runner.assert_eq("text/plain; charset=UTF-8", res.headers["content-type"])
    runner.assert_eq(415, res.status_code)
    runner.assert_eq("Error: 'torrents' is not a valid torrent file.", res.text)

    # No torrent added means 409 Conflict
    res = runner.post_multipart_endpoint("torrents/add", data={})
    runner.assert_eq("text/plain; charset=UTF-8", res.headers["content-type"])
    runner.assert_eq(409, res.status_code)
    runner.assert_eq("Conflict", res.text)

    form_data = {"torrents": open("../testdata/testtorrent.torrent", "rb")}
    res = runner.post_multipart_endpoint("torrents/add", data=form_data)
    runner.assert_eq("application/json", res.headers["content-type"])
    runner.assert_eq(200, res.status_code)
    runner.assert_eq_response_file("cases/_02_add_torrent.json", res.json())

    # Apparently on a slower machine like a Github Actions runner, qBittorrent
    # is not fast enough to update the list instantly. We need to wait for the
    # torrent list to be updated.
    runner.retry_until(10, lambda r: r.get_endpoint("torrents/info").json() != [])

    # Depending on Session\RefreshInterval setting, the torrent state may be
    # "checkingResumeData" for a little while. We lowered this setting to speed up
    # the test suite. TODO: we may want to try with different values see if the test suite
    # still passes.
    runner.retry_until(
        10,
        lambda r: (
            r.get_endpoint("torrents/info").json()[0]["state"] != "checkingResumeData"
        ),
    )

    # Torrent state is stalledDL
    res = runner.get_endpoint("torrents/info")
    runner.assert_eq("application/json", res.headers["content-type"])
    runner.assert_eq(200, res.status_code)
    runner.assert_eq_response_file("cases/_02_add_torrent_list.json", res.json())

    # Pause the torrent download before next steps
    res = runner.post_endpoint(
        "torrents/stop", data={"hashes": runner.testtorrent["torrentid"]}
    )
    runner.assert_eq("text/plain; charset=UTF-8", res.headers["content-type"])
    runner.assert_eq(200, res.status_code)
    runner.assert_eq("", res.text)

    # Wait until torrent state is changed
    runner.retry_until(
        10, lambda r: r.get_endpoint("torrents/info").json()[0]["state"] == "stoppedDL"
    )
