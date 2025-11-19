#!/bin/bash
# Setup script for local CI development tools
#
# This script installs:
# 1. actionlint - GitHub Actions workflow syntax validator
# 2. act - Local GitHub Actions runner
#
# Usage:
#   ./scripts/setup-ci-tools.sh

set -e

echo "🔧 Setting up local CI development tools..."
echo ""

# Detect OS
OS="$(uname -s)"
ARCH="$(uname -m)"

# Convert architecture names
case "$ARCH" in
    x86_64) ARCH="amd64" ;;
    aarch64) ARCH="arm64" ;;
    arm64) ARCH="arm64" ;;
esac

# Create bin directory if it doesn't exist
BIN_DIR="${HOME}/.local/bin"
mkdir -p "$BIN_DIR"

# Add to PATH if not already there
if [[ ":$PATH:" != *":${BIN_DIR}:"* ]]; then
    echo "export PATH=\"${BIN_DIR}:\$PATH\"" >> ~/.bashrc
    export PATH="${BIN_DIR}:$PATH"
    echo "✅ Added ${BIN_DIR} to PATH"
fi

# =============================================================================
# Install actionlint
# =============================================================================
echo ""
echo "📦 Installing actionlint..."

ACTIONLINT_VERSION="1.7.1"

case "$OS" in
    Linux*)
        ACTIONLINT_URL="https://github.com/rhysd/actionlint/releases/download/v${ACTIONLINT_VERSION}/actionlint_${ACTIONLINT_VERSION}_linux_${ARCH}.tar.gz"
        ;;
    Darwin*)
        ACTIONLINT_URL="https://github.com/rhysd/actionlint/releases/download/v${ACTIONLINT_VERSION}/actionlint_${ACTIONLINT_VERSION}_darwin_${ARCH}.tar.gz"
        ;;
    *)
        echo "❌ Unsupported OS: $OS"
        exit 1
        ;;
esac

# Download and install actionlint
TEMP_DIR=$(mktemp -d)
cd "$TEMP_DIR"
curl -sL "$ACTIONLINT_URL" | tar xz
mv actionlint "$BIN_DIR/actionlint"
chmod +x "$BIN_DIR/actionlint"
cd - > /dev/null
rm -rf "$TEMP_DIR"

echo "✅ actionlint installed: $(actionlint -version)"

# =============================================================================
# Install act
# =============================================================================
echo ""
echo "📦 Installing act..."

ACT_VERSION="0.2.69"

case "$OS" in
    Linux*)
        ACT_URL="https://github.com/nektos/act/releases/download/v${ACT_VERSION}/act_Linux_${ARCH}.tar.gz"
        ;;
    Darwin*)
        ACT_URL="https://github.com/nektos/act/releases/download/v${ACT_VERSION}/act_Darwin_${ARCH}.tar.gz"
        ;;
    *)
        echo "❌ Unsupported OS: $OS"
        exit 1
        ;;
esac

# Download and install act
TEMP_DIR=$(mktemp -d)
cd "$TEMP_DIR"
curl -sL "$ACT_URL" | tar xz
mv act "$BIN_DIR/act"
chmod +x "$BIN_DIR/act"
cd - > /dev/null
rm -rf "$TEMP_DIR"

echo "✅ act installed: $(act --version)"

# =============================================================================
# Setup complete
# =============================================================================
echo ""
echo "🎉 CI tools setup complete!"
echo ""
echo "Usage:"
echo "  actionlint                    # Validate all workflow files"
echo "  actionlint .github/workflows/backend-ci.yml  # Validate specific workflow"
echo ""
echo "  act -l                        # List all workflows"
echo "  act pull_request             # Run pull_request workflows locally"
echo "  act -j backend-tests         # Run specific job"
echo "  act -n                       # Dry run (show what would run)"
echo ""
echo "💡 Tip: Add 'actionlint' to your pre-commit hooks for automatic validation!"
echo ""
