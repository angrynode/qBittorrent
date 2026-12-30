import sys

sys.path.append("../")

from runner import Runner


def run(runner: Runner) -> None:
    # A properly formed request but using GET instead of POST returns 405
    res = runner.get_endpoint(
        "torrents/addPeers",
        params={
            "hashes": runner.testtorrent["torrentid"],
            "peers": runner.rtorrent_ip_port,
        },
    )
    runner.assert_eq("text/plain; charset=UTF-8", res.headers["content-type"])
    runner.assert_eq(405, res.status_code)
    runner.assert_eq("Method Not Allowed", res.text)

    # A properly formed request but using POST multipart returns 400 missing params
    res = runner.post_multipart_endpoint(
        "torrents/addPeers",
        data={
            "hashes": runner.testtorrent["torrentid"],
            "peers": runner.rtorrent_ip_port,
        },
    )
    runner.assert_eq("text/plain; charset=UTF-8", res.headers["content-type"])
    runner.assert_eq(400, res.status_code)
    runner.assert_eq("Missing required parameters: hashes, peers", res.text)

    # A request with no peers returns 400
    res = runner.post_multipart_endpoint(
        "torrents/addPeers", data={"hashes": runner.testtorrent["torrentid"]}
    )
    runner.assert_eq("text/plain; charset=UTF-8", res.headers["content-type"])
    runner.assert_eq(400, res.status_code)
    runner.assert_eq("Missing required parameters: hashes, peers", res.text)

    # A request with bad peers returns 400
    res = runner.post_multipart_endpoint(
        "torrents/addPeers",
        data={
            "hashes": runner.testtorrent["torrentid"],
            "peers": "127.0.0.0.0.0.0.1:5000000000",
        },
    )
    runner.assert_eq("text/plain; charset=UTF-8", res.headers["content-type"])
    runner.assert_eq(400, res.status_code)
    runner.assert_eq("Missing required parameters: hashes, peers", res.text)

    # A request with one bad peer and one good peer returns 400
    res = runner.post_multipart_endpoint(
        "torrents/addPeers",
        data={
            "hashes": runner.testtorrent["torrentid"],
            "peers": f"127.0.0.0.0.0.0.1:5000000000|{runner.rtorrent_ip_port}",
        },
    )
    runner.assert_eq("text/plain; charset=UTF-8", res.headers["content-type"])
    runner.assert_eq(400, res.status_code)
    runner.assert_eq("Missing required parameters: hashes, peers", res.text)

    # A wrong torrent hash returns 200 {} if the peers are valid
    res = runner.post_endpoint(
        "torrents/addPeers",
        data={"hashes": "this is not a hash", "peers": runner.rtorrent_ip_port},
    )
    runner.assert_eq("application/json", res.headers["content-type"])
    runner.assert_eq(200, res.status_code)
    runner.assert_eq_response({}, res.json())

    # A non-existent torrent hash returns 200 {} if the peers are valid but does nothing
    res = runner.post_endpoint(
        "torrents/addPeers",
        data={
            "hashes": runner.testtorrent["v1"].replace("1", "2"),
            "peers": runner.rtorrent_ip_port,
        },
    )
    runner.assert_eq("application/json", res.headers["content-type"])
    runner.assert_eq(200, res.status_code)
    runner.assert_eq_response({}, res.json())

    # Using hash v1 returns 200 {} if the peers are valid but does nothing
    res = runner.post_endpoint(
        "torrents/addPeers",
        data={"hashes": runner.testtorrent["v1"], "peers": runner.rtorrent_ip_port},
    )
    runner.assert_eq("application/json", res.headers["content-type"])
    runner.assert_eq(200, res.status_code)
    runner.assert_eq_response({}, res.json())

    # Using hash v2 returns 200 {} if the peers are valid but does nothing
    res = runner.post_endpoint(
        "torrents/addPeers",
        data={"hashes": runner.testtorrent["v2"], "peers": runner.rtorrent_ip_port},
    )
    runner.assert_eq("application/json", res.headers["content-type"])
    runner.assert_eq(200, res.status_code)
    runner.assert_eq_response({}, res.json())

    # There is still 0 peers (nothing was done)
    res = runner.get_endpoint(
        "torrents/properties", params={"hash": runner.testtorrent["torrentid"]}
    )
    runner.assert_eq("application/json", res.headers["content-type"])
    runner.assert_eq(200, res.status_code)
    runner.assert_eq_response_file("cases/_03_torrent_properties.json", res.json())

    # Using the torrent ID returns 200 if the peers are valid and effectively adds a peer, effectively
    # returning more information about the operation.
    res = runner.post_endpoint(
        "torrents/addPeers",
        data={
            "hashes": runner.testtorrent["torrentid"],
            "peers": runner.rtorrent_ip_port,
        },
    )
    runner.assert_eq("application/json", res.headers["content-type"])
    runner.assert_eq(200, res.status_code)
    expected = {"b759d477b860432a67e197f42ced6d9bf6f9b1c8": {"added": 1, "failed": 0}}
    runner.assert_eq_response(expected, res.json())

    runner.retry_until(
        45,
        lambda r: (
            r.get_endpoint(
                "torrents/properties", params={"hash": runner.testtorrent["torrentid"]}
            ).json()["peers_total"]
            != 0
        ),
    )

    # Now we have 1 peer. However, there is a racing condition that torrent download may have
    # started/finished before reaching this test. That's why we pause it in case 2 now, before
    # adding a peer. So at this point, the download is not even started.
    res = runner.get_endpoint(
        "torrents/properties", params={"hash": runner.testtorrent["torrentid"]}
    )
    runner.assert_eq("application/json", res.headers["content-type"])
    runner.assert_eq(200, res.status_code)
    expected = runner.load_case_output("cases/_03_torrent_properties.json")
    expected["nb_connections"] = "__ANY_INT_GE_0__"
    # Why do we have 0 peers but 1 peers total? Is it because the download is finished already?
    expected["peers"] = "__ANY_INT_GE_0__"
    expected["peers_total"] = 1
    runner.assert_eq_response(expected, res.json())

    # Start the torrent download before next steps
    res = runner.post_endpoint(
        "torrents/start", data={"hashes": runner.testtorrent["torrentid"]}
    )
    runner.assert_eq("text/plain; charset=UTF-8", res.headers["content-type"])
    runner.assert_eq(200, res.status_code)
    runner.assert_eq("", res.text)

    # Wait until torrent state is changed backed to stalledDL
    runner.retry_until(
        10, lambda r: r.get_endpoint("torrents/info").json()[0]["state"] == "stalledDL"
    )

    # Wait for the peers list to be populated
    runner.retry_until(
        10,
        lambda r: (
            r.get_endpoint(
                "sync/torrentPeers", params={"hash": runner.testtorrent["torrentid"]}
            ).json()["peers"]
            != {}
        ),
    )

    # Check the peers list
    res = runner.get_endpoint(
        "sync/torrentPeers", params={"hash": runner.testtorrent["torrentid"]}
    )
    runner.assert_eq("application/json", res.headers["content-type"])
    runner.assert_eq(200, res.status_code)
    runner.assert_eq_response_file("cases/_04_add_peers.json", res.json())

    # The peer state changes because of some reason. Maybe because we finished downloading already? But
    # the torrent state in torrents/info hasn't been updated yet.
    runner.retry_until(
        10,
        lambda r: (
            r.get_endpoint(
                "sync/torrentPeers", params={"hash": runner.testtorrent["torrentid"]}
            ).json()
            != expected
        ),
    )

    # It takes a while for the torrent to stop stalling
    runner.retry_until(
        10, lambda r: r.get_endpoint("torrents/info").json()[0]["state"] != "stalledDL"
    )

    # NOTE: there may be intermediary states before reaching amount_left = 0
    #       but it's hard to notice (race conditions).
    runner.retry_until(
        10, lambda r: r.get_endpoint("torrents/info").json()[0]["amount_left"] == 0
    )

    # Now the torrent has finished downloading
    res = runner.get_endpoint("torrents/info")
    runner.assert_eq("application/json", res.headers["content-type"])
    runner.assert_eq(200, res.status_code)
    expected = runner.load_case_output("cases/_02_add_torrent_list.json")
    expected[0]["connections_count"] = 0
    expected[0]["num_incomplete"] = 0
    expected[0]["num_complete"] = 1
    expected[0]["state"] = "stalledUP"
    expected[0]["amount_left"] = 0
    expected[0]["availability"] = -1
    expected[0]["completed"] = 10
    expected[0]["completion_on"] = "__ANY_INT_GT_0__"
    expected[0]["downloaded_session"] = 32768
    expected[0]["pieces_have"] = 2
    expected[0]["priority"] = 0
    expected[0]["progress"] = 1
    expected[0]["dlspeed"] = "__ANY_INT_GE_0__"
    expected[0]["seeding_time"] = "__ANY_INT_GE_0__"
    expected[0]["time_active"] = "__ANY_INT_GE_0__"
    # Here sometimes `downloaded` is 0, sometimes a positive number. Not sure when
    # it's updated but apparently not as soon as the torrent is marked downloaded.
    expected[0]["downloaded"] = "__ANY_INT_GE_0__"
    runner.assert_eq_response(expected, res.json())
