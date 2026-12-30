# Qbittorrent test environment profile

This folder is used by the web API CI workflow `webapi` job in [ci_ubuntu.yaml](../../../.github/workflows/ci_ubuntu.yaml).
This is the profile used by qbittorrent during the tests.

It is preconfigured:

- only use the localhost network interface
- allow all unauthenticated API queries from localhost
- use port 8000 for the API
- enable the web API even when using a GUI build
