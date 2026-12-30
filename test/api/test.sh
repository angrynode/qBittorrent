#! /usr/bin/env bash

# Make sure we're in the right folder to start the tests
if ! [ -d ci_profile ] || ! [ -f ../../README.md ]; then
    echo "Please run me from the test/api folder"
    exit 1
fi

# Make sure we have dependencies installed
for prog in curl nc python3; do
    if ! command -v $prog 2>&1 >/dev/null; then
        echo "Dependency '$prog' is missing. Please install it first!"
        exit 1
    fi
done

for python_module in requests; do
    if ! python3 -c "import $python_module"; then
        echo "Python module '$python_module' is missing. Please install it first!"
        exit 1
    fi
done

if [ $# -lt 1 ]; then
    echo "Please give the path to qbittorrent-nox binary as first argument"
    exit 1
fi
qbtExec=$1

if [ $# -gt 1 ]; then
    rtorrentExec=$2
    if ! [ -f "$rtorrentExec" ] || ! [ -x "$rtorrentExec" ]; then
        echo "Provided rtorrent binary '$rtorrentExec' is not an executable file"
        exit 1
    fi
else
    if ! command -v rtorrent 2>&1 >/dev/null; then
        echo "Dependency 'rtorrent' is missing. Please install it first!"
        exit 1
    fi
    rtorrentExec=rtorrent
fi

if ! [ -f "$qbtExec" ] || ! [ -x "$qbtExec" ]; then
    echo "Provided qbittorrent-nox binary '$qbtExec' is not an executable file"
    exit 1
fi

echo "Using qbittorrent '$qbtExec' and rtorrent '$rtorrentExec' binaries"

qbtDir=$(mktemp -d)
cp -a ci_profile $qbtDir/
# Symlink runtime qbittorrent logs to current directory
ln -sf $qbtDir/ci_profile/qBittorrent_ci/data/logs/qbittorrent.log qbt.log
rtorrentDir=$(mktemp -d)

echo "Starting qbittorrent and rtorrent in the background"

"$qbtExec" --webui-port=8000 --torrenting-port=50001 --profile=$qbtDir/ci_profile --configuration=ci --confirm-legal-notice 2>&1 >qbt_cli.log &
qbittorrentPid=$!
echo "qBittorrent logs available at $qbtDir/ci_profile/qBittorrent_ci/data/logs/qbittorrent.log"

# Depending on rtorrent version, we need to use:
#
# - -o network.port_range.set (v0.9.8 on Ubuntu 24.04 running on Github Actions)
# - -o network.listen.port.range.set (v0.16.30 on Archlinux)
# - other versions produce an error on purpose so their behavior can be documented/implemented here
rtorrentVersionString="$($rtorrentExec -h | head -n 1 | grep -oP 'version \d+(\.\d+)+' | cut -d' ' -f2)"
if [[ "$rtorrentVersionString" == 0.16.* ]]; then
    echo "Starting rtorrent version 0.16.X"
    "$rtorrentExec" -n -o network.listen.port.range.set=50000-50000 -o system.daemon.set=true -b 127.0.0.1 -d ../testdata/ -s $rtorrentDir ../testdata/testtorrent.torrent 2>&1 >rtorrent.log&
    rtorrentPid=$!
elif [[ "$rtorrentVersionString" == 0.9.* ]]; then
    echo "Starting rtorrent version 0.9.X"
    "$rtorrentExec" -n -o network.port_range.set=50000-50000 -o system.daemon.set=true -b 127.0.0.1 -d ../testdata/ -s $rtorrentDir ../testdata/testtorrent.torrent 2>&1 >rtorrent.log&
    rtorrentPid=$!
else
    echo "Unsupported rtorrent version ($rtorrentVersionString). Please contribute support for CLI options for this rtorrent version!"
    exit 1
fi

echo "Waiting for qbittorrent and rtorrent to start"

count=0
while [ $count -lt 100 ]; do
    if curl --silent http://localhost:8000/api/v2/app/webapiVersion 2>&1 >/dev/null; then
        echo "qBittorrent is now available."
        break
    fi
    sleep 0.1
    count=$((count + 1))
done
if [ $count -eq 100 ]; then
    echo "Timeout waiting for qBittorrent to come online"
    kill $qbittorrentPid
    kill $rtorrentPid
    exit 1
fi

count=0
while [ $count -lt 100 ]; do
    if nc -z 127.0.0.1 50000; then
        echo "rtorrent is now available."
        break
    fi
    sleep 0.1
    count=$((count + 1))
done
if [ $count -eq 100 ]; then
    echo "Timeout waiting for rtorrent to come online"
    kill $qbittorrentPid
    kill $rtorrentPid
    exit 1
fi

echo "Listing programs listening on specific ports to make sure we don't have something Github specific interfering"
lsof -ni

echo "Starting API test suite"

./test_inner.py 8000 $qbtDir/ci_profile 127.0.0.1:50000
success=$?

echo "Cleaning up background processes"

# sleep 180

kill $qbittorrentPid
kill $rtorrentPid

exit $success
