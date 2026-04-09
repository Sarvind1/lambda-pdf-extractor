# Pyzbar + Zbar Layer - INCOMPLETE

This layer contains the **pyzbar Python package** but is **MISSING the native zbar library**.

## What's Missing:

The `libzbar.so` binary files for Amazon Linux 2

## How to Complete This Layer:

### Option 1: Use AWS CloudShell (Recommended - FREE)

1. Open AWS CloudShell in your AWS Console (browser-based)
2. Upload the script `build_zbar_cloudshell.sh` to CloudShell
3. Run: `bash build_zbar_cloudshell.sh`
4. Download `~/zbar_lambda_layer/zbar_binaries.zip`
5. Unzip it and copy the `lib/` folder contents to this layer's `lib/` folder
6. Rezip the layer

### Option 2: Manual Placement

If you already have compiled `libzbar.so` files:

1. Place them in: `lib/libzbar.so` (and any `libzbar.so.0`, `libzbar.so.0.3.0`)
2. Zip the layer:
   ```bash
   cd lambda_layers/4_pyzbar_zbar_layer
   zip -r ../pyzbar_zbar_layer.zip python/ lib/
   ```

## Expected Structure After Completion:

```
pyzbar_zbar_layer.zip
├── python/
│   └── lib/
│       └── python3.9/
│           └── site-packages/
│               └── pyzbar/
│                   └── (Python package files)
└── lib/
    ├── libzbar.so
    ├── libzbar.so.0
    └── libzbar.so.0.3.0
```

## Modified Files:

`python/lib/python3.9/site-packages/pyzbar/zbar_library.py` has been patched to:
- Check `/opt/lib/libzbar.so` first (Lambda layer path)
- Fall back to system library search
- Work in both Lambda and local environments

## Environment Variables for Lambda:

When deploying, set:
```
LD_LIBRARY_PATH=/opt/lib
```
