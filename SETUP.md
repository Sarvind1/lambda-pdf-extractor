# Document Processor Setup Guide

## No AWS Credentials Needed! 🎉

This version uses **open-source OCR** instead of AWS Textract:
- ✅ Works locally without AWS credentials
- ✅ Works in Lambda without IAM role setup
- ✅ Free (no AWS Textract costs)
- ✅ Simple deployment

## Local Testing Setup

### 1. Install Tesseract OCR

**macOS:**
```bash
brew install tesseract
```

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install tesseract-ocr
```

**Windows:**
Download from: https://github.com/UB-Mannheim/tesseract/wiki

### 2. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 3. Test with Your Image

```bash
# Test with image.png
python test_local.py image.png

# Or use interactive mode
python test_local.py
```

## Expected Output

```
============================================================
Testing: image.png
============================================================

File type: .png
File size: 2,450,123 bytes (2.34 MB)
Using open-source handler (Tesseract + pyzbar)

Detected file type: png
Converted PNG image to PDF
Processing document with 1 pages
Detected barcode: INBSHIP15332
Page 1: Identified via barcode

✅ SUCCESS

Total pages: 1

Results:

  Page 1:
    INBSHIP#: 15332
    Batch#:   0011760
    Method:   barcode
    Confidence: 100.0
    Page data: 45,678 chars base64

Summary:
  Pages with INBSHIP#: 1
  Pages with Batch#: 1
  Identification methods:
    Barcode: 1
    Text:    0
    None:    0
```

## Deploy to AWS Lambda

### Option 1: Simple Deploy (Works for small files)

1. **Create Lambda Function:**
   - Runtime: Python 3.11
   - Memory: 512 MB (or more for large PDFs)
   - Timeout: 60 seconds

2. **Upload Code:**
   ```bash
   # Create deployment package
   pip install -r requirements.txt -t package/
   cp lambda_handler_no_textract.py package/
   cd package
   zip -r ../deployment.zip .
   ```

3. **Upload deployment.zip** to Lambda

### Option 2: Lambda Layer (Recommended)

Tesseract needs to be compiled for Lambda. Use a pre-built layer:

**Layer ARN (us-east-1):**
```
arn:aws:lambda:us-east-1:770693421928:layer:Klayers-p311-tesseract:1
```

Or build your own layer with Tesseract binary.

### Option 3: Docker Container (Easiest for Lambda)

Create a `Dockerfile`:

```dockerfile
FROM public.ecr.aws/lambda/python:3.11

# Install Tesseract and dependencies
RUN yum install -y tesseract

# Copy requirements and install
COPY requirements.txt .
RUN pip install -r requirements.txt

# Copy function code
COPY lambda_handler_no_textract.py .

CMD ["lambda_handler_no_textract.lambda_handler"]
```

Build and push:
```bash
docker build -t my-ocr-lambda .
# Push to ECR and create Lambda from container
```

## Testing API Endpoint

Once deployed, test with:

```bash
# Encode your image to base64
base64 -i image.png -o image.base64

# Call Lambda
curl -X POST https://your-api-gateway-url/process \
  -H "Content-Type: application/json" \
  -d '{
    "body": "'$(cat image.base64)'",
    "isBase64Encoded": true,
    "options": {
      "extract_barcodes": true
    }
  }'
```

## Supported File Types

- PDF (single or multi-page)
- JPG/JPEG
- PNG

## Pattern Detection

The processor looks for:
- **INBSHIP** followed by exactly **5 digits** (e.g., INBSHIP15332)
- **BATCH** followed by exactly **7 digits** (e.g., BATCH0011760)

Detection methods (in order):
1. **Barcode scanning** (using pyzbar) - highest accuracy
2. **Text extraction** (using Tesseract OCR) - fallback

## Troubleshooting

**"tesseract: command not found"**
- Tesseract is not installed. Follow step 1 above.

**Low confidence scores**
- Try improving image quality/resolution
- Ensure text is clear and not skewed
- Consider preprocessing (rotation, contrast adjustment)

**Barcode not detected**
- Verify barcode is a standard format (CODE128, QR, etc.)
- Ensure barcode is clear and high resolution
- Text extraction will be used as fallback

**Lambda timeout**
- Increase memory (more memory = faster CPU)
- Increase timeout to 60-120 seconds
- For very large PDFs, consider processing pages individually
