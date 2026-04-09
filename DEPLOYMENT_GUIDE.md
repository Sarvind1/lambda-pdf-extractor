# PDF Text Extraction Lambda - Deployment Guide

## Overview
This Lambda function extracts INBSHIP# and Batch# from scanned PDF documents using AWS Textract.

## Architecture Components

### 1. AWS Services
- **Lambda**: Main processing function
- **Textract**: OCR and text extraction
- **S3**: Temporary storage for multi-page PDFs (optional)
- **API Gateway**: HTTP endpoint for PDF upload

### 2. Libraries Used
- **boto3**: AWS SDK
- **PyPDF2**: PDF manipulation
- **Pillow**: Image processing
- **pyzbar** (optional): Barcode reading

## Deployment Steps

### Step 1: Prepare Lambda Package

```bash
# Create deployment directory
mkdir lambda-package
cd lambda-package

# Install dependencies
pip install -r requirements.txt -t .

# Copy your handler file
cp lambda_handler.py .
# OR
cp lambda_handler_enhanced.py lambda_handler.py

# Create deployment package
zip -r lambda-function.zip .
```

### Step 2: Create Lambda Function

```bash
# Create IAM role for Lambda
aws iam create-role \
  --role-name lambda-pdf-processor-role \
  --assume-role-policy-document '{
    "Version": "2012-10-17",
    "Statement": [{
      "Effect": "Allow",
      "Principal": {"Service": "lambda.amazonaws.com"},
      "Action": "sts:AssumeRole"
    }]
  }'

# Attach policies
aws iam attach-role-policy \
  --role-name lambda-pdf-processor-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole

aws iam attach-role-policy \
  --role-name lambda-pdf-processor-role \
  --policy-arn arn:aws:iam::aws:policy/AmazonTextractFullAccess

# If using S3
aws iam attach-role-policy \
  --role-name lambda-pdf-processor-role \
  --policy-arn arn:aws:iam::aws:policy/AmazonS3FullAccess

# Create Lambda function
aws lambda create-function \
  --function-name pdf-text-extractor \
  --runtime python3.11 \
  --role arn:aws:iam::YOUR-ACCOUNT-ID:role/lambda-pdf-processor-role \
  --handler lambda_handler.lambda_handler \
  --zip-file fileb://lambda-function.zip \
  --timeout 300 \
  --memory-size 1024
```

### Step 3: Configure API Gateway

```bash
# Create REST API
aws apigateway create-rest-api \
  --name "PDF Text Extractor API" \
  --description "API for extracting text from PDFs"

# Get the API ID and root resource ID from the output
API_ID="your-api-id"
ROOT_ID="your-root-id"

# Create resource
aws apigateway create-resource \
  --rest-api-id $API_ID \
  --parent-id $ROOT_ID \
  --path-part "extract"

# Configure POST method
RESOURCE_ID="your-resource-id"

aws apigateway put-method \
  --rest-api-id $API_ID \
  --resource-id $RESOURCE_ID \
  --http-method POST \
  --authorization-type NONE

# Set up Lambda integration
aws apigateway put-integration \
  --rest-api-id $API_ID \
  --resource-id $RESOURCE_ID \
  --http-method POST \
  --type AWS_PROXY \
  --integration-http-method POST \
  --uri arn:aws:apigateway:REGION:lambda:path/2015-03-31/functions/arn:aws:lambda:REGION:ACCOUNT-ID:function:pdf-text-extractor/invocations

# Deploy API
aws apigateway create-deployment \
  --rest-api-id $API_ID \
  --stage-name prod
```

### Step 4: Configure Lambda Permissions

```bash
aws lambda add-permission \
  --function-name pdf-text-extractor \
  --statement-id apigateway-invoke \
  --action lambda:InvokeFunction \
  --principal apigateway.amazonaws.com \
  --source-arn "arn:aws:execute-api:REGION:ACCOUNT-ID:API-ID/*/*/extract"
```

## Configuration

### Lambda Environment Variables
```
TEMP_BUCKET=your-s3-bucket-for-temp-files
MAX_FILE_SIZE=10485760  # 10MB
TEXTRACT_TIMEOUT=60
```

### Lambda Settings
- **Runtime**: Python 3.11
- **Memory**: 1024 MB (adjust based on PDF size)
- **Timeout**: 300 seconds (5 minutes for large PDFs)
- **Ephemeral Storage**: 512 MB - 1024 MB

## API Usage

### Endpoint
```
POST https://API-ID.execute-api.REGION.amazonaws.com/prod/extract
```

### Request Format

**Option 1: Base64 Encoded PDF in Body**
```json
{
  "body": "JVBERi0xLjQKJeLjz9MKMy...",
  "isBase64Encoded": true,
  "options": {
    "extract_barcodes": true,
    "return_raw_text": false
  }
}
```

**Option 2: S3 Reference**
```json
{
  "s3_bucket": "my-bucket",
  "s3_key": "path/to/document.pdf",
  "options": {
    "extract_barcodes": true
  }
}
```

### Response Format
```json
{
  "success": true,
  "total_pages": 3,
  "extractions": [
    {
      "page": 1,
      "inbship": "INB12345",
      "batch": "BATCH-2025-001",
      "confidence": 95.4
    },
    {
      "page": 2,
      "inbship": "INB12346",
      "batch": "BATCH-2025-002",
      "confidence": 92.1
    }
  ],
  "summary": {
    "pages_with_inbship": 2,
    "pages_with_batch": 2
  }
}
```

## Testing

### Local Testing
```python
import json
import base64

# Read PDF file
with open('test.pdf', 'rb') as f:
    pdf_content = base64.b64encode(f.read()).decode('utf-8')

# Create event
event = {
    'body': pdf_content,
    'isBase64Encoded': True
}

# Test (assuming you have AWS credentials configured)
from lambda_handler import lambda_handler
result = lambda_handler(event, None)
print(json.dumps(json.loads(result['body']), indent=2))
```

### cURL Example
```bash
# Encode PDF to base64
PDF_BASE64=$(base64 -i document.pdf)

# Send request
curl -X POST https://API-ID.execute-api.REGION.amazonaws.com/prod/extract \
  -H "Content-Type: application/json" \
  -d "{\"body\":\"$PDF_BASE64\",\"isBase64Encoded\":true}"
```

### Python Example
```python
import requests
import base64

# Read and encode PDF
with open('document.pdf', 'rb') as f:
    pdf_base64 = base64.b64encode(f.read()).decode('utf-8')

# Send request
response = requests.post(
    'https://API-ID.execute-api.REGION.amazonaws.com/prod/extract',
    json={
        'body': pdf_base64,
        'isBase64Encoded': True,
        'options': {
            'extract_barcodes': True
        }
    }
)

print(response.json())
```

## Customization

### Pattern Matching
Edit the patterns in the processor class to match your specific format:

```python
self.patterns = {
    'inbship': [
        re.compile(r'INBSHIP[#\s]*:?\s*([A-Z0-9\-]+)', re.IGNORECASE),
        # Add more patterns as needed
    ],
    'batch': [
        re.compile(r'BATCH[#\s]*:?\s*([A-Z0-9\-]+)', re.IGNORECASE),
        # Add more patterns as needed
    ]
}
```

### Add New Fields
To extract additional fields:

1. Add pattern to `self.patterns`
2. Extract in processing methods
3. Add to result dictionary

```python
# In _process_single_page or similar method
result = {
    'page': 1,
    'inbship': self._extract_with_patterns(page_text, 'inbship'),
    'batch': self._extract_with_patterns(page_text, 'batch'),
    'new_field': self._extract_with_patterns(page_text, 'new_field'),
    # ...
}
```

## Cost Optimization

### Textract Costs (as of 2024)
- **detect_document_text**: $1.50 per 1,000 pages
- **start_document_analysis**: $10 per 1,000 pages (for forms/tables)

### Tips
1. Use `detect_document_text` for simple text extraction
2. Batch process multiple pages when possible
3. Cache results if processing same documents
4. Use S3 lifecycle policies for temporary files

## Troubleshooting

### Common Issues

**Issue: Lambda timeout**
- Solution: Increase timeout, reduce memory, or process pages individually

**Issue: Poor text extraction quality**
- Solution: Ensure PDF quality is good (at least 150 DPI for scanned docs)
- Solution: Use image preprocessing to enhance contrast

**Issue: Pattern not matching**
- Solution: Check regex patterns, print raw text for debugging
- Solution: Add more pattern variations

**Issue: Memory errors**
- Solution: Increase Lambda memory allocation
- Solution: Process large PDFs page by page

### Debugging
Enable detailed logging:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### View Logs
```bash
aws logs tail /aws/lambda/pdf-text-extractor --follow
```

## Security Considerations

1. **Input Validation**: Validate PDF size and format
2. **API Authentication**: Add API Gateway authorizer
3. **Rate Limiting**: Configure API Gateway throttling
4. **Encryption**: Ensure S3 encryption if storing files
5. **IAM Policies**: Use principle of least privilege

## Performance Tips

1. **Concurrent Processing**: For multiple PDFs, use Lambda async invocation
2. **Layer Optimization**: Create Lambda layers for heavy dependencies
3. **Memory Allocation**: More memory = faster CPU = faster processing
4. **Regional Deployment**: Deploy in same region as S3 bucket

## Monitoring

### CloudWatch Metrics to Monitor
- Invocations
- Duration
- Errors
- Throttles
- Textract API calls

### Set Up Alarms
```bash
aws cloudwatch put-metric-alarm \
  --alarm-name pdf-processor-errors \
  --alarm-description "Alert on Lambda errors" \
  --metric-name Errors \
  --namespace AWS/Lambda \
  --statistic Sum \
  --period 300 \
  --threshold 5 \
  --comparison-operator GreaterThanThreshold \
  --dimensions Name=FunctionName,Value=pdf-text-extractor
```

## Next Steps

1. Test with your actual PDF documents
2. Adjust regex patterns for your specific format
3. Implement additional error handling
4. Add logging and monitoring
5. Consider adding caching layer
6. Implement batch processing for large volumes
