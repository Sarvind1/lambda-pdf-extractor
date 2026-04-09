# PDF Text Extractor - File Index

## 📁 Complete Solution Package

This package contains everything you need to deploy and run a PDF text extraction Lambda function.

---

## Core Implementation Files

### 1. **lambda_handler.py** (5.4 KB)
**Purpose:** Basic Lambda function implementation
- Simple, straightforward implementation
- Uses Amazon Textract for OCR
- Extracts INBSHIP# and Batch# from PDFs
- Handles single and multi-page documents
- Good for most use cases

**When to use:** Start with this for simpler requirements

### 2. **lambda_handler_enhanced.py** (12 KB)
**Purpose:** Advanced Lambda function with additional features
- Everything in basic handler, plus:
- Async processing for large documents
- Barcode detection support
- Enhanced error handling
- Multiple pattern variations
- Progress tracking
- Better memory management

**When to use:** For production environments or complex requirements

### 3. **requirements.txt** (406 bytes)
**Purpose:** Python dependencies
- boto3 (AWS SDK)
- PyPDF2 (PDF processing)
- Pillow (Image manipulation)
- pyzbar (Barcode reading - optional)

---

## Documentation Files

### 4. **README.md** (11 KB) ⭐ START HERE
**Purpose:** Main documentation and quick start guide
- Overview of the solution
- Quick start instructions
- Usage examples
- Customization guide
- Troubleshooting
- **Read this first!**

### 5. **DEPLOYMENT_GUIDE.md** (9 KB)
**Purpose:** Step-by-step deployment instructions
- AWS setup procedures
- IAM role creation
- Lambda function deployment
- API Gateway configuration
- Testing procedures
- Production checklist

**Use when:** Ready to deploy to AWS

### 6. **PATTERN_GUIDE.md** (11 KB)
**Purpose:** Comprehensive guide to text pattern matching
- How regex patterns work
- Pattern examples for your use case
- Custom pattern builder
- Testing tools
- Validation strategies
- Position-based extraction

**Use when:** Customizing extraction patterns for your specific document format

### 7. **COST_GUIDE.md** (12 KB)
**Purpose:** Cost analysis and optimization strategies
- Detailed AWS service costs
- Cost scenarios by volume
- Optimization techniques
- Scaling considerations
- ROI analysis
- Monitoring setup

**Use when:** Planning budget or optimizing costs

### 8. **CONFIG_TEMPLATES.md** (13 KB)
**Purpose:** Configuration templates and examples
- YAML configuration format
- Environment variables
- Python config loader
- Terraform infrastructure code
- CloudFormation template

**Use when:** Setting up configuration management

---

## Utility Scripts

### 9. **test_local.py** (7.2 KB) ⭐ TEST FIRST
**Purpose:** Local testing script (executable)
- Test PDFs before deploying
- Interactive testing mode
- Pattern matching tests
- Batch testing support
- No AWS deployment needed initially

**Usage:**
```bash
python3 test_local.py your-document.pdf
```

### 10. **setup.sh** (8.6 KB) ⭐ AUTOMATED DEPLOYMENT
**Purpose:** Automated deployment script (executable)
- One-command deployment
- Creates all AWS resources
- Configures IAM roles
- Sets up API Gateway
- Tests deployment

**Usage:**
```bash
./setup.sh
```

---

## Quick Start Guide

### Step 1: Test Locally (5 minutes)
```bash
# Install dependencies
pip3 install boto3 PyPDF2 Pillow

# Test with your PDF
python3 test_local.py path/to/your/test.pdf
```

### Step 2: Customize Patterns (10 minutes)
- Open `lambda_handler.py` or `lambda_handler_enhanced.py`
- Modify the `self.patterns` dictionary
- Test again with `test_local.py`
- Refer to `PATTERN_GUIDE.md` for help

### Step 3: Deploy to AWS (10 minutes)

**Option A - Automated (Recommended):**
```bash
chmod +x setup.sh
./setup.sh
```

**Option B - Manual:**
Follow `DEPLOYMENT_GUIDE.md` step by step

### Step 4: Test API (2 minutes)
```bash
curl -X POST https://your-api-endpoint/prod/extract \
  -H 'Content-Type: application/json' \
  -d '{"body":"BASE64_PDF_CONTENT","isBase64Encoded":true}'
```

---

## File Decision Tree

**"I want to understand what this solution does"**
→ Read `README.md`

**"I want to test if this works with my PDFs"**
→ Use `test_local.py`

**"My document format is different"**
→ Read `PATTERN_GUIDE.md` and customize patterns

**"I want to deploy this to AWS"**
→ Run `setup.sh` OR follow `DEPLOYMENT_GUIDE.md`

**"How much will this cost?"**
→ Read `COST_GUIDE.md`

**"I need advanced configuration"**
→ Read `CONFIG_TEMPLATES.md`

**"Which handler should I use?"**
- Simple use case → `lambda_handler.py`
- Production/Complex → `lambda_handler_enhanced.py`

---

## Recommended Reading Order

### For Quick Testing:
1. README.md (skim)
2. test_local.py (run it)
3. PATTERN_GUIDE.md (if patterns don't match)

### For Deployment:
1. README.md (full read)
2. DEPLOYMENT_GUIDE.md (follow steps)
3. setup.sh (run it) OR manual deployment
4. Test API endpoint

### For Production:
1. All of the above
2. COST_GUIDE.md (budget planning)
3. CONFIG_TEMPLATES.md (proper configuration)
4. Set up monitoring and alerts

---

## Architecture Summary

```
┌─────────────────────────────────────────────────────────┐
│                     Your Application                      │
└────────────────────┬────────────────────────────────────┘
                     │ HTTP POST (PDF)
                     ▼
┌─────────────────────────────────────────────────────────┐
│                     API Gateway                           │
│            (created by setup.sh or manually)             │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│                  Lambda Function                          │
│       (lambda_handler.py or _enhanced.py)                │
│                                                           │
│  ┌─────────────────────────────────────────────────┐   │
│  │  1. Receive PDF                                  │   │
│  │  2. Parse PDF pages                              │   │
│  │  3. Send to Textract (OCR)                       │   │
│  │  4. Extract text                                 │   │
│  │  5. Apply regex patterns                         │   │
│  │  6. Return results page-by-page                  │   │
│  └─────────────────────────────────────────────────┘   │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│                  AWS Textract                             │
│            (Managed OCR Service)                         │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│                    Response                               │
│  {                                                        │
│    "page": 1,                                            │
│    "inbship": "INB-2025-001",                           │
│    "batch": "BTH-123",                                  │
│    "confidence": 95.4                                    │
│  }                                                        │
└─────────────────────────────────────────────────────────┘
```

---

## Key Features by File

| File | Textract | Multi-page | Barcode | Config | Tests |
|------|----------|------------|---------|--------|-------|
| lambda_handler.py | ✅ | ✅ | ❌ | Basic | ❌ |
| lambda_handler_enhanced.py | ✅ | ✅ | ✅ | Advanced | ❌ |
| test_local.py | ✅ | ✅ | ❌ | N/A | ✅ |

---

## Support & Resources

### Getting Help
1. Check README.md for common issues
2. Review relevant guide (PATTERN, DEPLOYMENT, COST)
3. Enable debug logging in code
4. Check CloudWatch Logs
5. Use test_local.py to debug locally

### External Resources
- [AWS Textract Documentation](https://docs.aws.amazon.com/textract/)
- [Lambda Best Practices](https://docs.aws.amazon.com/lambda/latest/dg/best-practices.html)
- [Python Regex Tutorial](https://docs.python.org/3/howto/regex.html)

---

## Version History

- **v1.0** - Initial release
  - Basic OCR extraction
  - INBSHIP# and Batch# patterns
  - Multi-page support
  - Complete documentation

---

## Next Steps

1. ✅ Read README.md
2. ✅ Test locally with test_local.py
3. ✅ Customize patterns if needed
4. ✅ Deploy with setup.sh
5. ✅ Test API endpoint
6. ✅ Set up monitoring
7. ✅ Optimize based on COST_GUIDE.md

**You're ready to go! Start with README.md and test_local.py.**
