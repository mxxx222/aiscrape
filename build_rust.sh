#!/bin/bash
# Build script for Rust scraping extension

set -e

echo "🔧 Building Rust scraping extension..."

# Check if Rust is installed
if ! command -v cargo &> /dev/null; then
    echo "❌ Rust is not installed. Please install Rust first:"
    echo "curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh"
    exit 1
fi

# Check if maturin is installed
if ! command -v maturin &> /dev/null; then
    echo "📦 Installing maturin..."
    pip install maturin
fi

# Build the extension
cd rust-scraping
echo "🏗️  Building Rust extension..."
maturin develop

echo "✅ Rust extension built successfully!"
echo "🚀 You can now use the hybrid scraper with Rust performance boost!"