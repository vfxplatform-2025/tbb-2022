#!/bin/bash
set -e

VERSION="2022.2.0"
ARCHIVE="oneTBB-${VERSION}.tar.gz"
DOWNLOAD_URL="https://github.com/oneapi-src/oneTBB/archive/refs/tags/v${VERSION}.tar.gz"

mkdir -p source
cd source

if [ -f "${ARCHIVE}" ]; then
    file_type=$(file -b --mime-type "${ARCHIVE}")
    if [[ "$file_type" != "application/gzip" ]]; then
        echo "⚠️ Removing invalid archive: ${ARCHIVE}"
        rm -f "${ARCHIVE}"
    fi
fi

if [ ! -f "${ARCHIVE}" ]; then
    echo "📥 Downloading oneTBB ${VERSION}..."
    curl -L -o "${ARCHIVE}" "${DOWNLOAD_URL}"
fi

if [ -d "oneTBB-${VERSION}" ]; then
    echo "🧹 Removing previous extract: oneTBB-${VERSION}"
    rm -rf "oneTBB-${VERSION}"
fi

echo "📦 Extracting..."
tar -xzf "${ARCHIVE}"
echo "✅ oneTBB ${VERSION} ready"

