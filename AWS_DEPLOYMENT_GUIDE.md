# AWS Lambda Deployment Guide
## Document Processing with OCR & Barcode Detection

---

## 📋 Quick Summary

**Goal**: Deploy `lambda_handler_no_textract.py` to AWS Lambda

**Challenge**: Our code needs system binaries (Tesseract, zbar) that aren't available by default in Lambda

**Solution**: Use Lambda Layers to package dependencies

**Estimated Total Size**: ~65-70MB (well within Lambda's 250MB limit)

---

## 🔍 Dependencies Breakdown

| Dependency | Purpose | Type | Deployment | Size | Notes |
|------------|---------|------|------------|------|-------|
| **PyPDF2** | Split PDF into pages | Pure Python | ✅ Function zip or layer | ~500KB | Easy |
| **Pillow (PIL)** | Image processing | C extension | ⚠️ Layer (needs compilation) | ~3MB | Available in spare_layer |
| **pytesseract** | Tesseract wrapper | Pure Python | ✅ Function zip or layer | ~50KB | Easy |
| **Tesseract binary** | OCR engine | System binary | 🔴 Layer (must compile for AL2) | ~30MB | Complex |
| **tessdata** | OCR language files | Data files | 🔴 Layer | ~10MB | Must bundle |
| **pyzbar** | Barcode wrapper | Pure Python | ✅ Function zip or layer | ~100KB | Easy |
| **zbar library** | Barcode decoder | System binary | 🔴 Layer (must compile for AL2) | ~5MB | Complex |
| **PyMuPDF (fitz)** | PDF to image | C extension | ⚠️ Layer (needs compilation) | ~15MB | Moderate |

**Legend:**
- ✅ Easy - Pure Python, no compilation
- ⚠️ Moderate - C extensions, need correct compilation
- 🔴 Complex - System binaries, must match Amazon Linux 2

---

## 🏗️ Layer Architecture Options

### **Option 1: Single "All-In-One" Layer** (Simplest)

```
Layer: document-processor-complete (~65MB)
├── python/lib/python3.11/site-packages/
│   ├── PIL/ (Pillow)
│   ├── PyPDF2/
│   ├── pytesseract/
│   ├── pyzbar/
│   └── fitz/ (PyMuPDF)
├── bin/
│   └── tesseract
├── lib/
│   └── libzbar.so*
└── tessdata/
    └── eng.traineddata

Function: lambda_handler_no_textract.py (~18KB)
```

**Pros:**
- Simple to manage
- One layer to maintain

**Cons:**
- Must rebuild entire layer for any update
- Large upload (but still under 250MB limit)

---

### **Option 2: Separate Layers** (Recommended)

```
Layer 1: python-dependencies (~20MB)
└── python/lib/python3.11/site-packages/
    ├── PIL/
    ├── PyPDF2/
    ├── pytesseract/
    ├── pyzbar/
    └── fitz/

Layer 2: system-binaries (~45MB)
├── bin/tesseract
├── lib/libzbar.so*
└── tessdata/eng.traineddata

Function: lambda_handler_no_textract.py (~18KB)
```

**Pros:**
- Update function code without touching layers
- Update Python packages without rebuilding binaries
- Faster iteration

**Cons:**
- Two layers to manage
- Must ensure layers are compatible

---

### **Option 3: Use existing spare_layer + Custom Layer** (Use with Caution)

```
Layer 1: spare_layer (existing) - Provides Pillow 11.1.0
Layer 2: custom-ocr-barcode-layer (new) - Everything else
Function: lambda_handler_no_textract.py
```

**⚠️ WARNING:**
- spare_layer is Python 3.12, Lambda runtime should be 3.11
- Version mismatch can cause issues
- spare_layer includes WeasyPrint & graphics libs (not needed)

**Recommendation**: Only use if you must, and test thoroughly

---

## 📦 What spare_layer Provides

**✅ Available:**
- Pillow 11.1.0 (PIL) - Image processing
- libpng16 - PNG support
- libfreetype, libcairo - Graphics rendering
- fontTools, WeasyPrint - HTML/PDF conversion
- Fonts (DejaVu, Noto Sans)

**❌ Still Missing:**
- PyPDF2
- pytesseract
- Tesseract binary
- tessdata (OCR language files)
- pyzbar
- zbar library
- PyMuPDF (fitz)

**Python Version**: 3.12 (⚠️ Lambda typically uses 3.11)

---

## 🛠️ Build Instructions

### **Building Layer for Amazon Linux 2**

Lambda runs on Amazon Linux 2, so all dependencies must be compiled for that platform.

#### **Build Python Dependencies Layer**

```bash
# Use Docker to match Lambda environment
docker run --rm -v "$PWD":/var/task public.ecr.aws/sam/build-python3.11 /bin/bash -c "
  mkdir -p python/lib/python3.11/site-packages
  pip install PyPDF2 Pillow pytesseract pyzbar PyMuPDF -t python/lib/python3.11/site-packages/
  exit
"

# Create layer zip
zip -r python-dependencies-layer.zip python/
```

#### **Build System Binaries Layer**

```bash
# Use Amazon Linux 2 container
docker run --rm -v "$PWD":/var/task amazonlinux:2 /bin/bash -c "
  # Install packages
  yum install -y tesseract zbar wget tar gzip

  # Create layer structure
  mkdir -p layer/bin layer/lib layer/tessdata

  # Copy Tesseract
  cp /usr/bin/tesseract layer/bin/
  cp -r /usr/share/tessdata/* layer/tessdata/

  # Copy zbar
  cp /usr/bin/zbarimg layer/bin/
  cp /usr/lib64/libzbar.so* layer/lib/

  # Copy dependencies
  ldd /usr/bin/tesseract | grep '=>' | awk '{print \$3}' | xargs -I {} cp {} layer/lib/ 2>/dev/null || true
  ldd /usr/lib64/libzbar.so.0 | grep '=>' | awk '{print \$3}' | xargs -I {} cp {} layer/lib/ 2>/dev/null || true

  # Package
  cd layer && zip -r ../binaries-layer.zip .
  exit
"
```

---

## 🚀 Lambda Configuration

### **1. Create Lambda Function**

- **Runtime**: Python 3.11
- **Architecture**: x86_64
- **Memory**: 1024 MB (minimum, 2048 MB recommended for large PDFs)
- **Timeout**: 60 seconds (increase to 120s for large multi-page PDFs)
- **Handler**: `lambda_handler_no_textract.lambda_handler`

### **2. Upload Layers**

**Create Python Dependencies Layer:**
1. Lambda Console → Layers → Create Layer
2. Name: `document-processor-python-deps`
3. Upload: `python-dependencies-layer.zip`
4. Compatible runtimes: Python 3.11
5. Note the Layer ARN

**Create System Binaries Layer:**
1. Lambda Console → Layers → Create Layer
2. Name: `document-processor-binaries`
3. Upload: `binaries-layer.zip`
4. Compatible runtimes: Python 3.11
5. Note the Layer ARN

### **3. Attach Layers to Function**

1. Go to your Lambda function
2. Configuration → Layers → Add a layer
3. Add `document-processor-python-deps`
4. Add `document-processor-binaries`

**⚠️ Order matters**: Python dependencies first, then binaries

### **4. Set Environment Variables**

```bash
TESSDATA_PREFIX=/opt/tessdata
LD_LIBRARY_PATH=/opt/lib:/var/lang/lib
PATH=/opt/bin:/var/lang/bin:/usr/local/bin:/usr/bin:/bin
```

**Why these are needed:**
- `TESSDATA_PREFIX`: Tells Tesseract where to find language data files
- `LD_LIBRARY_PATH`: Tells system where to find shared libraries (.so files)
- `PATH`: Tells system where to find binaries (tesseract, zbarimg)

### **5. Upload Function Code**

```bash
# Create function deployment package
zip lambda-function.zip lambda_handler_no_textract.py

# Upload via AWS CLI
aws lambda update-function-code \
  --function-name document-processor \
  --zip-file fileb://lambda-function.zip
```

Or upload via Lambda console: Code → Upload from → .zip file

---

## 🎯 Testing Your Deployment

### **Test Event Format**

```json
{
  "body": "<base64-encoded-file-content>",
  "isBase64Encoded": true,
  "options": {
    "extract_barcodes": true
  }
}
```

### **Create Test Event from image.png**

```bash
# Encode your test image
base64 -i image.png > image.base64

# Create test event JSON
cat > test-event.json <<EOF
{
  "body": "$(cat image.base64 | tr -d '\n')",
  "isBase64Encoded": true,
  "options": {
    "extract_barcodes": true
  }
}
EOF

# Test via AWS CLI
aws lambda invoke \
  --function-name document-processor \
  --payload file://test-event.json \
  response.json

# View results
cat response.json | jq .
```

---

## 🔧 Troubleshooting

### **Error: "tesseract: command not found"**

**Cause**: Tesseract binary not found in PATH

**Solutions:**
1. Verify binaries layer is attached
2. Check environment variable: `PATH=/opt/bin:...`
3. Verify tesseract is in layer at `/opt/bin/tesseract`
4. Check layer was built for correct architecture (x86_64 vs arm64)

### **Error: "ImportError: libzbar.so.0: cannot open shared object file"**

**Cause**: zbar shared library not found

**Solutions:**
1. Check `LD_LIBRARY_PATH=/opt/lib:...`
2. Verify libzbar.so files are in binaries layer at `/opt/lib/`
3. Ensure all library dependencies were copied (use `ldd` to check)

### **Error: "Unable to load any of the following tessdata files"**

**Cause**: Tesseract can't find language data

**Solutions:**
1. Check `TESSDATA_PREFIX=/opt/tessdata`
2. Verify `eng.traineddata` is in binaries layer at `/opt/tessdata/`
3. Ensure tessdata directory was copied correctly

### **Error: "ModuleNotFoundError: No module named 'PIL'"**

**Cause**: Pillow not installed or layer not attached

**Solutions:**
1. Verify python-dependencies layer is attached
2. Check layer contains `/opt/python/lib/python3.11/site-packages/PIL/`
3. Ensure layer was built for Python 3.11 (not 3.12)

### **Error: "No identifiers found" despite clear text/barcode**

**Cause**: OCR quality or pattern mismatch

**Solutions:**
1. Enable `TESTING_MODE = True` in code to see all detection attempts
2. Check CloudWatch logs for OCR output
3. Verify patterns match your document format:
   - INBSHIP + exactly 5 digits
   - BATCH + exactly 7 digits
4. Increase Lambda memory (more memory = faster CPU = better OCR)
5. Check image resolution (300 DPI recommended for OCR)

### **Timeout Errors**

**Cause**: Processing takes too long

**Solutions:**
1. Increase Lambda timeout (Configuration → General → Timeout)
2. Increase memory allocation (more memory = faster CPU)
3. For very large PDFs, consider processing pages individually
4. Optimize: Disable barcode detection if not needed

### **Layer Size Limit Exceeded**

**Cause**: Each layer max 250MB unzipped, 50MB zipped

**Solutions:**
1. Split into multiple layers
2. Remove unnecessary tessdata languages (keep only `eng.traineddata`)
3. Strip debug symbols from binaries: `strip layer/bin/*`
4. Remove unnecessary library files

---

## 🐳 Alternative: Docker Container Image

If Lambda layers prove too complex, consider deploying as a Docker container.

### **Why Docker is Easier:**

✅ Install dependencies like a normal Linux system
✅ No need to hunt for pre-compiled binaries
✅ `yum install tesseract zbar` just works
✅ Easy to test locally: `docker run -p 9000:8080 my-image`
✅ Same environment locally and in Lambda

### **Dockerfile Example:**

```dockerfile
FROM public.ecr.aws/lambda/python:3.11

# Install system dependencies
RUN yum install -y tesseract zbar

# Install Python dependencies
COPY requirements.txt .
RUN pip install -r requirements.txt

# Copy function code
COPY lambda_handler_no_textract.py .

# Set Lambda handler
CMD ["lambda_handler_no_textract.lambda_handler"]
```

### **Deploy:**

```bash
# Build
docker build -t document-processor .

# Test locally
docker run -p 9000:8080 document-processor

# Push to ECR and deploy to Lambda
aws ecr create-repository --repository-name document-processor
docker tag document-processor:latest <account>.dkr.ecr.<region>.amazonaws.com/document-processor:latest
docker push <account>.dkr.ecr.<region>.amazonaws.com/document-processor:latest

aws lambda create-function \
  --function-name document-processor \
  --package-type Image \
  --code ImageUri=<account>.dkr.ecr.<region>.amazonaws.com/document-processor:latest \
  --role arn:aws:iam::<account>:role/lambda-execution-role
```

**Container size**: ~500MB (within Lambda's 10GB limit)

---

## ⚖️ Deployment Comparison

| Approach | Complexity | Build Time | Update Speed | Troubleshooting |
|----------|-----------|------------|--------------|-----------------|
| **Single Layer** | Medium | 30-45 min | Slow (rebuild layer) | Medium |
| **Split Layers** | Medium | 30-45 min | Fast (update function only) | Medium |
| **Docker Container** | Low | 10-15 min | Medium (rebuild image) | Easy |
| **spare_layer + Custom** | High | 20-30 min | Fast | Hard (version conflicts) |

---

## 📝 Deployment Checklist

### **Before Deployment:**

- [ ] Test code locally with `test_local.py`
- [ ] Verify all dependencies in `requirements.txt`
- [ ] Check patterns match your document format
- [ ] Test with various image formats (PDF, JPG, PNG)

### **Layer Creation:**

- [ ] Build Python dependencies layer for Python 3.11
- [ ] Build system binaries layer for Amazon Linux 2
- [ ] Verify layer sizes under limits (50MB zipped, 250MB unzipped)
- [ ] Test layers locally with Docker if possible

### **Lambda Configuration:**

- [ ] Create Lambda function with Python 3.11 runtime
- [ ] Set memory to 1024 MB minimum
- [ ] Set timeout to 60 seconds minimum
- [ ] Attach both layers in correct order
- [ ] Set all environment variables (PATH, LD_LIBRARY_PATH, TESSDATA_PREFIX)
- [ ] Upload function code

### **Testing:**

- [ ] Create test event with base64-encoded image
- [ ] Run test and check response
- [ ] Check CloudWatch logs for errors
- [ ] Verify all detection methods work (barcode, text)
- [ ] Test with multi-page PDF
- [ ] Test with different file formats

### **Monitoring:**

- [ ] Set up CloudWatch alarms for errors
- [ ] Monitor execution duration
- [ ] Monitor memory usage
- [ ] Track success/failure rates

---

## 🎓 Key Takeaways

1. **Lambda Layers are required** because Tesseract and zbar are system binaries
2. **Python version must match** - Build layers for Python 3.11 if using Python 3.11 runtime
3. **Platform matters** - Build on Amazon Linux 2 or use Docker with AL2 base image
4. **Environment variables are critical** - Set PATH, LD_LIBRARY_PATH, TESSDATA_PREFIX
5. **spare_layer has Pillow** but is Python 3.12 - version mismatch risk
6. **Docker is simpler** if you're comfortable with containers
7. **Test locally first** using Docker to simulate Lambda environment
8. **Size is not a problem** - Our ~65MB total is well under 250MB limit

---

## 🔗 Useful Resources

- **AWS Lambda Layers**: https://docs.aws.amazon.com/lambda/latest/dg/configuration-layers.html
- **AWS Lambda Container Images**: https://docs.aws.amazon.com/lambda/latest/dg/images-create.html
- **AWS Samples Barcode Decoder**: https://github.com/aws-samples/barcode-qr-decoder-lambda
- **Tesseract Documentation**: https://github.com/tesseract-ocr/tesseract
- **pyzbar Documentation**: https://github.com/NaturalHistoryMuseum/pyzbar

---

## 💡 Recommendation

**For Production**: Use **Docker Container** approach
- Simplest to build and maintain
- Easiest to troubleshoot
- Most reliable
- Works identically locally and in Lambda

**For Learning**: Use **Split Layers** approach
- Understand Lambda layers better
- Faster function updates
- Reusable layers across functions

**Avoid**: Using spare_layer unless you test thoroughly and accept Python version mismatch risks

---

*Last Updated: 2024-12-04*
*Compatible with: Python 3.11, Amazon Linux 2, Lambda Runtime*
