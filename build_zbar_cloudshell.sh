#!/bin/bash
# Run this script in AWS CloudShell to compile libzbar.so for Lambda
# CloudShell is free and runs Amazon Linux 2
#
# Usage:
#   1. Open AWS CloudShell (https://console.aws.amazon.com/cloudshell)
#   2. Upload this script
#   3. Run: bash build_zbar_cloudshell.sh
#   4. Download the generated zbar_binaries.zip file
#   5. Extract and use the lib/ folder in your Lambda layer

set -e  # Exit on error

echo "================================================"
echo "Building libzbar.so for AWS Lambda"
echo "================================================"

echo ""
echo "[1/5] Installing build tools..."
sudo yum groupinstall -y "Development Tools" > /dev/null 2>&1
sudo yum install -y autoconf automake libtool > /dev/null 2>&1

echo "[2/5] Cloning zbar repository..."
cd /tmp
rm -rf zbar  # Clean up if exists
git clone --quiet https://github.com/mchehab/zbar.git
cd zbar

echo "[3/5] Configuring zbar build..."
autoreconf -vfi > /dev/null 2>&1
./configure --prefix=/usr \
    --without-xshm \
    --without-xv \
    --without-jpeg \
    --without-imagemagick \
    --without-gtk \
    --without-python \
    --without-qt \
    --disable-video > /dev/null 2>&1

echo "[4/5] Compiling zbar (this may take a few minutes)..."
make > /dev/null 2>&1

echo "[5/5] Creating Lambda layer package..."
mkdir -p ~/zbar_lambda_layer/lib
cp -a zbar/.libs/libzbar.so* ~/zbar_lambda_layer/lib/

cd ~/zbar_lambda_layer
zip -r zbar_binaries.zip lib/ > /dev/null

# Show what was created
echo ""
echo "================================================"
echo "✅ Build Complete!"
echo "================================================"
echo ""
echo "Created files:"
ls -lh ~/zbar_lambda_layer/lib/
echo ""
echo "Layer package: ~/zbar_lambda_layer/zbar_binaries.zip"
echo "Size: $(du -h ~/zbar_lambda_layer/zbar_binaries.zip | cut -f1)"
echo ""
echo "Next steps:"
echo "1. Download zbar_binaries.zip from CloudShell"
echo "2. Extract the lib/ folder"
echo "3. Add it to your Lambda layer alongside the pyzbar Python package"
echo ""
