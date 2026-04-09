# Lambda PDF Extractor

Extract text, barcodes, and specific patterns from PDFs and images using AWS Lambda with Textract OCR and open-source alternatives.

## Overview

This solution processes scanned PDFs, images (JPG, PNG), and documents to extract text, barcodes, QR codes, and custom patterns (like INBSHIP# and Batch#). Deploy as a serverless AWS Lambda function accessible via API Gateway or S3 triggers.

### Key Features

- **Multi-format support** - PDFs, JPG, PNG with automatic format detection
- **Multiple OCR engines** - AWS Textract (high accuracy) or Tesseract (open-source, no AWS costs)
- **Barcode/QR detection** - Extract codes from images using pyzbar
- **Custom pattern extraction** - Configurable regex for your specific data
- **Page-by-page results** - Process multi-page documents and return per-page data
- **Local testing** - Test handlers locally before AWS deployment
- **Serverless** - Auto-scaling, no infrastructure management
- **Cost-effective** - ~$0.005 per 3-page PDF with Textract

## Architecture

```
Input (HTTP/S3) → Lambda Function → OCR/Barcode Detection → JSON Response
                     ├─ Textract (AWS, ~$0.0015/page)
                     └─ Tesseract (Open-source, free)
```

## What's Included

- **`lambda_handler.py`** - Basic Textract-based handler
- **`lambda_handler_enhanced.py`** - Enhanced multi-format support
- **`lambda_handler_no_textract.py`** - Open-source alternative (Tesseract + pyzbar)
- **`lambda_layers/`** - Pre-built layers for Tesseract, Pillow, pyzbar
- **`test_local.py`** - Local testing script
- **Documentation** - Deployment, cost analysis, pattern guides

## Quick Start

### Prerequisites
- AWS Account with Lambda, Textract, and API Gateway access
- Python 3.11+
- AWS CLI configured

### Option 1: Deploy with AWS Textract (Recommended)

```bash
# 1. Create Lambda function
aws lambda create-function \
  --function-name pdf-text-extractor \
  --runtime python3.11 \
  --role arn:aws:iam::YOUR-ACCOUNT-ID:role/lambda-textract-role \
  --handler lambda_handler.lambda_handler \
  --zip-file fileb://function.zip \
  --timeout 300 \
  --memory-size 1024

# 2. Test locally
python test_local.py sample.pdf
```

### Option 2: Deploy with Open-Source Tesseract

Use `lambda_handler_no_textract.py` and the Tesseract layers. See [DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md) for full setup.

## Usage Example

```python
import requests
import base64

# Read PDF
with open('document.pdf', 'rb') as f:
    pdf_base64 = base64.b64encode(f.read()).decode('utf-8')

# Send to API
response = requests.post(
    'https://YOUR-API.execute-api.us-east-1.amazonaws.com/prod/extract',
    json={'body': pdf_base64, 'isBase64Encoded': True}
)

# Response
print(response.json())
# {
#   "success": true,
#   "total_pages": 3,
#   "extractions": [
#     {"page": 1, "inbship": "INB-2025-001", "batch": "BTH-123"}
#   ]
# }
```

## Response Format

```json
{
  "success": true,
  "total_pages": 3,
  "extractions": [
    {
      "page": 1,
      "inbship": "INB-2025-001",
      "batch": "BTH-123",
      "confidence": 95.4
    }
  ],
  "summary": {
    "pages_with_inbship": 2,
    "pages_with_batch": 2
  }
}
```

## Tech Stack

- **AWS Services**: Lambda, Textract, API Gateway, CloudWatch
- **OCR**: AWS Textract or Tesseract
- **Barcode Detection**: pyzbar
- **Image Processing**: Pillow, PyPDF2
- **Runtime**: Python 3.11

## Customization

### Modify Extraction Patterns

Edit patterns in the handler:

```python
self.patterns = {
    'inbship': [
        re.compile(r'INBSHIP\s*(\d{5})', re.IGNORECASE),
    ],
    'batch': [
        re.compile(r'BATCH\s*(\d{7})', re.IGNORECASE),
    ]
}
```

See [PATTERN_GUIDE.md](./PATTERN_GUIDE.md) for detailed customization.

## Cost Analysis

**Per PDF (avg 3 pages)**:
- Textract: $0.0045 (3 pages × $0.0015)
- Lambda: $0.000033
- API Gateway: ~$0
- **Total: ~$0.0048**

**Monthly at 10K PDFs**: ~$48

See [COST_GUIDE.md](./COST_GUIDE.md) for full analysis and optimization strategies.

## Documentation

- **[DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md)** - Complete AWS setup
- **[AWS_DEPLOYMENT_GUIDE.md](./AWS_DEPLOYMENT_GUIDE.md)** - Advanced AWS patterns
- **[PATTERN_GUIDE.md](./PATTERN_GUIDE.md)** - Regex customization
- **[COST_GUIDE.md](./COST_GUIDE.md)** - Cost optimization
- **[SETUP.md](./SETUP.md)** - Local development setup
- **[CONFIG_TEMPLATES.md](./CONFIG_TEMPLATES.md)** - Configuration examples

## Local Testing

```bash
# Test single file
python test_local.py document.pdf

# Test directory
python test_local.py test-dir /path/to/pdfs/

# Interactive mode
python test_local.py
```

## Security Considerations

- Add API authentication (IAM, Cognito, Lambda authorizer)
- Validate input file sizes and types
- Enable S3 encryption for temporary files
- Use HTTPS for all API calls
- Apply IAM least-privilege policies
- Enable CloudWatch logging and monitoring

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Textract timeout | Increase Lambda timeout or process pages individually |
| Pattern not matching | Check raw OCR text, adjust regex patterns |
| Memory errors | Increase Lambda memory or process large PDFs page-by-page |
| Cold start latency | Use Provisioned Concurrency or reduce package size |

## Next Steps

1. Test locally: `python test_local.py sample.pdf`
2. Deploy: Follow [DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md)
3. Customize patterns for your documents
4. Set up API authentication
5. Configure monitoring and alerts

## License

Provided as-is for educational and commercial use.

## Support

- Check [DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md) for setup help
- Review [PATTERN_GUIDE.md](./PATTERN_GUIDE.md) for pattern matching
- See [COST_GUIDE.md](./COST_GUIDE.md) for cost optimization
- Enable debug logging: `CloudWatch Logs → /aws/lambda/YOUR-FUNCTION`

---

**Ready to extract text from your PDFs?** Start with local testing:

```bash
python test_local.py your-document.pdf
```