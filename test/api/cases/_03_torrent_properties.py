import sys

sys.path.append("../")

from runner import Runner


def run(runner: Runner) -> None:
    # A wrong torrent hash returns 404 with "Not Found" body
    # TODO: API docs say it returns an empty string
    # https://github.com/qbittorrent/qBittorrent/wiki/WebUI-API-(qBittorrent-5.0)#get-torrent-generic-properties
    res = runner.get_endpoint(
        "torrents/properties", params={"hash": "this is not a hash"}
    )
    runner.assert_eq("text/plain; charset=UTF-8", res.headers["content-type"])
    runner.assert_eq(404, res.status_code)
    runner.assert_eq("Not Found", res.text)

    # Bittorrent v1 hash returns not found
    res = runner.get_endpoint(
        "torrents/properties", params={"hash": runner.testtorrent["v1"]}
    )
    runner.assert_eq("text/plain; charset=UTF-8", res.headers["content-type"])
    runner.assert_eq(404, res.status_code)
    runner.assert_eq("Not Found", res.text)

    # Bittorrent v2 hash returns not found
    res = runner.get_endpoint(
        "torrents/properties", params={"hash": runner.testtorrent["v2"]}
    )
    runner.assert_eq("text/plain; charset=UTF-8", res.headers["content-type"])
    runner.assert_eq(404, res.status_code)
    runner.assert_eq("Not Found", res.text)

    # TorrentID (truncated v2 hash) returns info about the torrent
    res = runner.get_endpoint(
        "torrents/properties", params={"hash": runner.testtorrent["torrentid"]}
    )
    runner.assert_eq("application/json", res.headers["content-type"])
    runner.assert_eq(200, res.status_code)
    runner.assert_eq_response_file("cases/_03_torrent_properties.json", res.json())
