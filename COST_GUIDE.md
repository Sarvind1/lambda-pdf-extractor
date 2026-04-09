# Cost Estimation & Scaling Guide

## AWS Service Costs (US East - N. Virginia, as of 2024)

### 1. Amazon Textract

#### detect_document_text (Basic OCR)
- **Price**: $1.50 per 1,000 pages
- **Use case**: Simple text extraction from scanned documents
- **What you get**: Text extraction, word/line boundaries, confidence scores

#### start_document_analysis (Advanced)
- **Price**: $10.00 per 1,000 pages
- **Use case**: Forms, tables, key-value pairs
- **Additional features**: Table extraction, form field detection

#### Recommendation for INBSHIP/Batch Extraction
Use `detect_document_text` - sufficient for text extraction, significantly cheaper.

### 2. Lambda Costs

#### Compute Charges
**Formula**: `(GB-seconds used) × $0.0000166667`

**Example configurations:**

| Memory | Avg Duration | Cost per Invocation | Cost per 1,000 |
|--------|--------------|---------------------|----------------|
| 512 MB | 3 sec       | $0.000025           | $0.025         |
| 1024 MB| 2 sec       | $0.000033           | $0.033         |
| 1536 MB| 1.5 sec     | $0.000038           | $0.038         |
| 2048 MB| 1 sec       | $0.000033           | $0.033         |

**Free Tier**: 
- 1 million requests per month
- 400,000 GB-seconds of compute time per month

### 3. API Gateway Costs

**REST API Pricing:**
- **First 1 million requests**: $3.50 per million
- **Next 4 million requests**: $2.80 per million
- **Over 5 million requests**: $2.38 per million

**Free Tier**: 1 million API calls per month (12 months)

### 4. S3 Costs (if using temporary storage)

**Standard Storage:**
- **First 50 TB**: $0.023 per GB per month
- **Put requests**: $0.005 per 1,000 requests
- **Get requests**: $0.0004 per 1,000 requests

**Lifecycle policies**: Free (use to auto-delete temp files)

### 5. CloudWatch Logs

**Log Storage**: $0.50 per GB ingested
**Log Storage**: $0.03 per GB per month

## Cost Scenarios

### Scenario 1: Low Volume (1,000 PDFs/month)
Assumptions:
- Average 3 pages per PDF = 3,000 pages
- 1 sec processing per PDF at 1024 MB
- Minimal logging

| Service | Calculation | Cost |
|---------|-------------|------|
| Textract | 3,000 pages × $1.50/1000 | $4.50 |
| Lambda | 1,000 × $0.000033 | $0.03 |
| API Gateway | 1,000 calls (free tier) | $0.00 |
| S3 (temp) | Negligible | $0.01 |
| Logs | 500 MB × $0.50 | $0.25 |
| **Total** | | **$4.79** |

**Cost per PDF**: $0.00479

### Scenario 2: Medium Volume (10,000 PDFs/month)
Assumptions:
- Average 3 pages per PDF = 30,000 pages
- 1 sec processing per PDF at 1024 MB

| Service | Calculation | Cost |
|---------|-------------|------|
| Textract | 30,000 pages × $1.50/1000 | $45.00 |
| Lambda | 10,000 × $0.000033 | $0.33 |
| API Gateway | 10,000 calls (free tier) | $0.00 |
| S3 (temp) | Negligible | $0.10 |
| Logs | 5 GB × $0.50 | $2.50 |
| **Total** | | **$47.93** |

**Cost per PDF**: $0.00479

### Scenario 3: High Volume (100,000 PDFs/month)
Assumptions:
- Average 3 pages per PDF = 300,000 pages
- 1 sec processing per PDF at 1024 MB
- Optimized logging

| Service | Calculation | Cost |
|---------|-------------|------|
| Textract | 300,000 pages × $1.50/1000 | $450.00 |
| Lambda | 100,000 × $0.000033 | $3.30 |
| API Gateway | 100,000 calls × $3.50/1M | $0.35 |
| S3 (temp) | Minimal with lifecycle | $1.00 |
| Logs | 30 GB × $0.50 | $15.00 |
| **Total** | | **$469.65** |

**Cost per PDF**: $0.00470

### Scenario 4: Enterprise (1 Million PDFs/month)
Assumptions:
- Average 3 pages per PDF = 3,000,000 pages
- Optimized processing: 0.8 sec at 2048 MB
- Reserved capacity discounts possible

| Service | Calculation | Cost |
|---------|-------------|------|
| Textract | 3M pages × $1.50/1000 | $4,500.00 |
| Lambda | 1M × $0.000027 | $27.00 |
| API Gateway | 1M × $3.50/1M | $3.50 |
| S3 (temp) | With lifecycle | $10.00 |
| Logs (minimal) | 200 GB × $0.50 | $100.00 |
| **Total** | | **$4,640.50** |

**Cost per PDF**: $0.00464

## Cost Breakdown by Component

### Primary Cost Driver: Textract (90-95%)
- Textract dominates the cost structure
- Every page processed costs $0.0015
- Optimization: Reduce page count, improve PDF quality

### Secondary Costs: Lambda & API Gateway (3-5%)
- Lambda scales well with volume
- API Gateway costs are minimal
- Optimization: Reduce execution time, increase memory

### Tertiary Costs: Logs & Storage (2-3%)
- S3 temp storage is negligible with lifecycle policies
- Logs can grow if verbose
- Optimization: Reduce log verbosity, use structured logging

## Cost Optimization Strategies

### 1. Textract Optimization

**a) Process Only Necessary Pages**
```python
# Check if page has relevant content before Textract
def should_process_page(page_image):
    # Quick pre-check (e.g., check for specific markers)
    # Only process if likely to contain INBSHIP/Batch
    return True  # Implement your logic

# Savings: Up to 50% if filtering out half the pages
```

**b) Batch Processing**
```python
# Group small documents to process together
# Reduces API overhead
# Savings: 10-15% on API overhead
```

**c) Caching**
```python
# Cache results for previously processed documents
# Use document hash as key
# Savings: 100% for duplicate documents
```

### 2. Lambda Optimization

**a) Right-Size Memory**
```python
# Test different memory configurations
# More memory = faster CPU = shorter duration
# Sweet spot usually: 1024-1536 MB

# Example improvement:
# 512 MB @ 4 sec = 2048 MB-sec = $0.000034
# 1536 MB @ 1.5 sec = 2304 MB-sec = $0.000038
# Difference: Only $0.000004 more, but 2.67× faster
```

**b) Reduce Cold Starts**
```python
# Use Provisioned Concurrency for high traffic
# Cost: $0.015 per GB-hour
# Benefit: Consistent performance, no cold starts

# For 1 instance at 1024 MB:
# Cost: ~$11/month
# Worth it if processing > 10,000 PDFs/month
```

**c) Minimize Dependencies**
```python
# Only import what you need
# Smaller package = faster cold start
# Use Lambda Layers for shared dependencies

# Example:
# Full PIL: 15 MB
# Minimal PIL: 5 MB
# Savings: 10 MB × faster load time
```

### 3. Storage Optimization

**a) Use Lifecycle Policies**
```python
# Auto-delete temp files after 1 day
s3_client.put_bucket_lifecycle_configuration(
    Bucket='temp-bucket',
    LifecycleConfiguration={
        'Rules': [{
            'Id': 'DeleteAfter1Day',
            'Status': 'Enabled',
            'Prefix': 'temp/',
            'Expiration': {'Days': 1}
        }]
    }
)
# Savings: 99% of storage costs
```

**b) Process In-Memory When Possible**
```python
# Avoid S3 for single-page PDFs
# Process directly from HTTP body
# Savings: All S3 costs for those documents
```

### 4. Logging Optimization

**a) Structured Logging**
```python
import json

# Bad: Print everything
print(f"Processing {pdf_name} with {page_count} pages...")
print(f"Extracted: {full_text}")  # Could be huge!

# Good: Structured, minimal
logging.info(json.dumps({
    'event': 'process_complete',
    'pages': page_count,
    'found_inbship': bool(inbship),
    'found_batch': bool(batch)
}))
# Savings: 50-80% reduction in log volume
```

**b) Log Retention**
```python
# Set appropriate retention period
# Default: Never expire (expensive!)
# Recommended: 7-30 days

aws logs put-retention-policy \
  --log-group-name /aws/lambda/pdf-extractor \
  --retention-in-days 7

# Savings: After 30 days, 90% cost reduction
```

## Scaling Considerations

### Horizontal Scaling (More Requests)

**Lambda Auto-Scaling:**
- Default: 1,000 concurrent executions
- Can request increase to 10,000+
- Cost scales linearly

**Bottlenecks to Watch:**
1. **Textract API Limits**
   - Default: 10 transactions/sec (detect_document_text)
   - Can request increase
   - Solution: Implement queue (SQS) + retry logic

2. **API Gateway Limits**
   - Default: 10,000 requests/sec
   - Rarely a bottleneck
   - Solution: Use CloudFront if needed

3. **S3 Request Limits**
   - 3,500 PUT/sec per prefix
   - 5,500 GET/sec per prefix
   - Solution: Use multiple prefixes

### Vertical Scaling (Larger Files)

**Handling Large PDFs:**
```python
# Split large PDFs into chunks
def process_large_pdf(pdf_bytes):
    if len(pdf_bytes) > 5_000_000:  # 5 MB
        # Process page by page
        return process_pages_individually(pdf_bytes)
    else:
        # Process whole document
        return process_whole_document(pdf_bytes)
```

**Memory Requirements:**
| PDF Size | Recommended Memory | Max Duration |
|----------|-------------------|--------------|
| < 1 MB   | 512 MB           | 10 sec       |
| 1-5 MB   | 1024 MB          | 30 sec       |
| 5-10 MB  | 1536 MB          | 60 sec       |
| > 10 MB  | 2048 MB          | 120 sec      |

### Handling Spikes

**Strategy 1: Reserved Concurrency**
```python
# Guarantee capacity for critical workloads
# Prevents throttling during spikes
# Cost: No additional cost, but limits other functions

aws lambda put-function-concurrency \
  --function-name pdf-extractor \
  --reserved-concurrent-executions 100
```

**Strategy 2: Queue-Based Processing**
```python
# Use SQS queue between API Gateway and Lambda
# Benefits:
# - Handles spikes gracefully
# - Retries failures automatically
# - Can batch process

# Architecture:
# API Gateway → SQS → Lambda → DynamoDB/S3
```

## Cost Monitoring & Alerts

### Set Up Cost Alerts

```python
# CloudWatch alarm for daily costs
aws cloudwatch put-metric-alarm \
  --alarm-name pdf-extractor-daily-cost \
  --alarm-description "Alert if daily cost > $50" \
  --metric-name EstimatedCharges \
  --namespace AWS/Billing \
  --statistic Maximum \
  --period 86400 \
  --threshold 50 \
  --comparison-operator GreaterThanThreshold \
  --evaluation-periods 1

# SNS topic for notifications
aws sns create-topic --name cost-alerts
aws sns subscribe \
  --topic-arn arn:aws:sns:region:account:cost-alerts \
  --protocol email \
  --notification-endpoint your-email@example.com
```

### Track Metrics

**Key Metrics to Monitor:**
1. Cost per PDF processed
2. Textract pages processed
3. Lambda invocations & duration
4. Error rate
5. Processing time percentiles (p50, p95, p99)

**Dashboard Example:**
```python
# Create CloudWatch dashboard
aws cloudwatch put-dashboard \
  --dashboard-name pdf-extractor \
  --dashboard-body file://dashboard.json
```

## ROI Analysis

### Compared to Manual Processing

**Manual Processing:**
- Time: 2 minutes per document
- Cost: $20/hour labor
- Throughput: 30 documents/hour
- **Cost per document**: $0.67

**Automated with AWS:**
- Time: 1-2 seconds per document
- Cost: $0.0047 per document
- Throughput: 1,000+ documents/hour
- **Cost per document**: $0.0047

**Savings:** 99.3% cost reduction
**Break-even:** ~7 documents

### Compared to Other OCR Solutions

| Solution | Cost/Page | Notes |
|----------|-----------|-------|
| AWS Textract | $0.0015 | Excellent accuracy, managed |
| Google Vision API | $0.0015 | Similar pricing, similar quality |
| Azure Form Recognizer | $0.0010 | Slightly cheaper, form-focused |
| Tesseract (self-hosted) | $0.0001 | Server costs, lower accuracy |
| ABBYY | $0.0050+ | Premium, very high accuracy |

**Recommendation:** Textract offers best balance of cost, accuracy, and ease of use.

## Summary

### Cost Structure
- **Dominated by Textract**: 90-95% of costs
- **Predictable scaling**: ~$0.0047 per 3-page PDF
- **Volume discounts**: Minimal (consider AWS Enterprise)

### Optimization Priorities
1. **Reduce pages processed** (biggest impact)
2. **Cache duplicate documents**
3. **Right-size Lambda memory**
4. **Implement lifecycle policies**
5. **Minimize logging**

### Sweet Spot
- **Memory**: 1024-1536 MB
- **Timeout**: 60-120 seconds
- **Batch size**: 1-10 PDFs per invocation
- **Volume**: 1,000+ PDFs/month for cost efficiency

### When to Consider Alternatives
- **< 100 PDFs/month**: Consider manual processing
- **> 10M PDFs/month**: Consider self-hosted OCR
- **Very high accuracy needs**: Consider ABBYY or hybrid approach
- **Budget extremely constrained**: Consider Tesseract on EC2 spot instances
