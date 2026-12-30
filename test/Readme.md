# Test suite

## qBittorrent unit tests

To run tests, add `-DTESTING=ON` argument when invoking cmake, then build the app as usual. \
After building, run `cmake --build <build> --target check` where `<build>` is your cmake build directory.

## WebAPI test suite

The qBittorrent Web API is documented [on the wiki](https://github.com/qbittorrent/qBittorrent/wiki/WebUI-API-(qBittorrent-5.0)),
but we provide a reference test suite in the `test/api` directory, in case the wiki was not updated for some reason.

The test suite requires a qbittorrent binary, a rtorrent binary, bash, curl, nc (netcat), and python3 with the requests module, as well
as standard GNU/POSIX utils (cut, grep, etc).

### Running the WebAPI tests

To run tests, go to the `test/api` directory, and run `test.sh`, giving it as first argument the `qbittorrent-nox` binary you'd like to test.
For example:

```bash
cd test/api
./test.sh ../../build/qbittorrent-nox
```

If you'd like to use a specific rtorrent binary, you can pass it as second argument:

```bash
cd test/api
./test.sh ../../build/qbittorrent-nox /usr/local/bin/rtorrent
```

### Understanding the WebAPI tests

The tests are defined in `tests/api/cases`. They are run serially in alphanumeric order, which is why there's prefixed with a number,
and an underscore because python does not allow module names to start with a number.

> [!IMPORTANT]
> The qBittorrent session state is shared between test cases, and a single failure interrupts the entire run.

A test case, in addition to the python script, may use external files for to compare output. There are prefixed with the test case name,
and have a `.json` extension. The test runner provides three methods for asserting equality:

- `runner.assert_eq` provides a basic equality check (eg. for content-type and status code)
- `runner.assert_eq_response` provides detailed diagnostics for comparing dicts and lists (for JSON results)
- `runner.assert_eq_response_file` is the same, but loads the expected output from a JSON file on disk

### WebAPI semantic versioning

The checks performed are stricter than semantic versioning. Each difference (except key order in dicts) will trigger an error,
and your human judgement should decide whether it's a breaking change that should be a major API revision,
or a non-breaking change that should only be a minor API revision.

Please don't forget to update the [wiki page](https://github.com/qbittorrent/qBittorrent/wiki/WebUI-API-(qBittorrent-5.0)) with
your changes!
