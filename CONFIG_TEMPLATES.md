# Configuration Template for PDF Text Extractor

## config.yaml

```yaml
# AWS Configuration
aws:
  region: us-east-1
  lambda:
    function_name: pdf-text-extractor
    runtime: python3.11
    memory_size: 1024
    timeout: 300
    environment_variables:
      LOG_LEVEL: INFO
      MAX_FILE_SIZE_MB: 10
      TEMP_BUCKET: your-temp-bucket-name
  
  api_gateway:
    name: pdf-extractor-api
    stage: prod
    throttle:
      rate_limit: 100  # requests per second
      burst_limit: 200

# Extraction Configuration
extraction:
  # Patterns for INBSHIP# extraction
  inbship_patterns:
    - regex: 'INBSHIP[#\s]*:?\s*([A-Z0-9\-]+)'
      case_insensitive: true
      description: "Standard INBSHIP# format"
    
    - regex: 'INBOUND\s*SHIP(?:MENT)?[#\s]*:?\s*([A-Z0-9\-]+)'
      case_insensitive: true
      description: "Full 'Inbound Shipment' format"
    
    - regex: 'INB\s*(?:SHIP)?[#\s]*:?\s*([A-Z0-9\-]+)'
      case_insensitive: true
      description: "Abbreviated INB format"
  
  # Patterns for Batch# extraction
  batch_patterns:
    - regex: 'BATCH[#\s]*:?\s*([A-Z0-9\-]+)'
      case_insensitive: true
      description: "Standard BATCH# format"
    
    - regex: 'BATCH\s*(?:NUMBER|NO|NUM)[#\s\.]*:?\s*([A-Z0-9\-]+)'
      case_insensitive: true
      description: "Batch Number/No format"
    
    - regex: 'LOT[#\s]*(?:NUMBER|NO)?[#\s]*:?\s*([A-Z0-9\-]+)'
      case_insensitive: true
      description: "Lot number format"
  
  # Validation rules
  validation:
    inbship:
      min_length: 3
      max_length: 20
      pattern: '^[A-Z0-9\-]+$'
      required: false
    
    batch:
      min_length: 3
      max_length: 15
      pattern: '^[A-Z0-9\-]+$'
      required: false

# Processing Options
processing:
  # Textract options
  textract:
    use_async_for_pages: 5  # Use async processing for PDFs with >5 pages
    confidence_threshold: 70  # Minimum confidence score to accept
    max_retries: 3
  
  # Image processing
  image_preprocessing:
    enabled: false  # Enable image enhancement before OCR
    enhance_contrast: true
    denoise: true
    dpi_threshold: 150  # Warn if DPI is below this
  
  # Barcode detection
  barcodes:
    enabled: true
    formats: ['CODE_128', 'QR_CODE', 'EAN_13']  # Formats to detect
  
  # Performance
  performance:
    process_pages_individually: false  # Process each page separately
    max_concurrent_pages: 3
    use_cache: true
    cache_ttl_hours: 24

# Monitoring and Logging
monitoring:
  cloudwatch:
    enable_detailed_metrics: true
    log_retention_days: 7
    metric_namespace: PDFExtractor
  
  logging:
    level: INFO  # DEBUG, INFO, WARN, ERROR
    include_raw_text: false  # Include extracted text in logs (careful with PII!)
    log_textract_confidence: true
    structured_logging: true
  
  alerts:
    email: your-email@example.com
    error_threshold: 10  # Alert after N errors
    cost_threshold_daily: 50  # Alert if daily cost exceeds $50
    latency_p95_threshold_ms: 5000  # Alert if p95 latency > 5s

# Cost Optimization
cost_optimization:
  # Caching
  cache:
    enabled: true
    backend: dynamodb  # or redis, s3
    ttl_hours: 24
    key_strategy: sha256_hash  # Hash document content for cache key
  
  # Storage
  storage:
    temp_files_ttl_hours: 24
    use_lifecycle_policies: true
    compress_results: false
  
  # Throttling
  rate_limiting:
    max_requests_per_minute: 100
    per_user: true  # Apply per user/API key

# Security
security:
  # API authentication
  authentication:
    type: api_key  # none, api_key, iam, cognito
    require_https: true
  
  # Input validation
  input_validation:
    max_file_size_mb: 10
    allowed_mime_types:
      - application/pdf
    scan_for_malware: false  # Integrate with virus scanning service
  
  # Data handling
  data:
    encrypt_temp_files: true
    encrypt_logs: false
    pii_detection: false  # Detect and mask PII in logs
    data_retention_days: 30

# Testing
testing:
  # Test files
  test_files_directory: ./test-pdfs
  
  # Synthetic tests
  synthetic_monitoring:
    enabled: false
    frequency_minutes: 15
    test_endpoint: true
  
  # Load testing
  load_test:
    target_rps: 10  # requests per second
    duration_minutes: 5
    ramp_up_minutes: 1
```

## Environment Variables (.env)

```bash
# AWS Credentials (for local testing only, never commit!)
AWS_ACCESS_KEY_ID=your-access-key
AWS_SECRET_ACCESS_KEY=your-secret-key
AWS_DEFAULT_REGION=us-east-1

# Lambda Configuration
LAMBDA_FUNCTION_NAME=pdf-text-extractor
LAMBDA_ROLE_ARN=arn:aws:iam::123456789012:role/lambda-textract-role

# API Gateway
API_GATEWAY_ID=your-api-id
API_ENDPOINT=https://your-api.execute-api.us-east-1.amazonaws.com/prod

# Processing
MAX_FILE_SIZE_MB=10
TEXTRACT_TIMEOUT_SECONDS=60
ENABLE_BARCODE_DETECTION=true

# Storage
TEMP_BUCKET=your-temp-bucket
CACHE_TABLE=pdf-extractor-cache

# Monitoring
LOG_LEVEL=INFO
CLOUDWATCH_LOG_GROUP=/aws/lambda/pdf-text-extractor
ALERT_EMAIL=your-email@example.com

# Cost Management
ENABLE_CACHING=true
CACHE_TTL_HOURS=24
```

## Python Config Loader (config_loader.py)

```python
import os
import yaml
import json
from typing import Dict, Any

class Config:
    """Configuration loader supporting YAML, JSON, and environment variables"""
    
    def __init__(self, config_file: str = None):
        self.config = {}
        
        # Load from file if provided
        if config_file and os.path.exists(config_file):
            self.config = self._load_file(config_file)
        
        # Override with environment variables
        self._load_env_vars()
    
    def _load_file(self, file_path: str) -> Dict[str, Any]:
        """Load configuration from YAML or JSON file"""
        with open(file_path, 'r') as f:
            if file_path.endswith('.yaml') or file_path.endswith('.yml'):
                return yaml.safe_load(f)
            elif file_path.endswith('.json'):
                return json.load(f)
        return {}
    
    def _load_env_vars(self):
        """Override config with environment variables"""
        env_mappings = {
            'AWS_REGION': ['aws', 'region'],
            'LAMBDA_FUNCTION_NAME': ['aws', 'lambda', 'function_name'],
            'LOG_LEVEL': ['monitoring', 'logging', 'level'],
            'MAX_FILE_SIZE_MB': ['processing', 'performance', 'max_file_size_mb'],
            'TEMP_BUCKET': ['aws', 'lambda', 'environment_variables', 'TEMP_BUCKET'],
            'ENABLE_CACHING': ['cost_optimization', 'cache', 'enabled'],
        }
        
        for env_var, config_path in env_mappings.items():
            value = os.getenv(env_var)
            if value is not None:
                self._set_nested(config_path, self._parse_value(value))
    
    def _set_nested(self, path: list, value: Any):
        """Set nested dictionary value from path list"""
        current = self.config
        for key in path[:-1]:
            if key not in current:
                current[key] = {}
            current = current[key]
        current[path[-1]] = value
    
    def _parse_value(self, value: str) -> Any:
        """Parse string value to appropriate type"""
        # Boolean
        if value.lower() in ('true', 'yes', '1'):
            return True
        if value.lower() in ('false', 'no', '0'):
            return False
        
        # Number
        try:
            if '.' in value:
                return float(value)
            return int(value)
        except ValueError:
            pass
        
        return value
    
    def get(self, path: str, default: Any = None) -> Any:
        """
        Get configuration value using dot notation
        Example: config.get('aws.lambda.memory_size')
        """
        keys = path.split('.')
        value = self.config
        
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        
        return value
    
    def get_patterns(self, pattern_type: str) -> list:
        """Get regex patterns for specific type (inbship, batch)"""
        patterns = self.get(f'extraction.{pattern_type}_patterns', [])
        return [p['regex'] for p in patterns if 'regex' in p]
    
    def get_validation_rules(self, field: str) -> Dict[str, Any]:
        """Get validation rules for specific field"""
        return self.get(f'extraction.validation.{field}', {})

# Usage example
if __name__ == '__main__':
    # Load from file
    config = Config('config.yaml')
    
    # Access configuration
    memory_size = config.get('aws.lambda.memory_size', 1024)
    log_level = config.get('monitoring.logging.level', 'INFO')
    
    # Get patterns
    inbship_patterns = config.get_patterns('inbship')
    batch_patterns = config.get_patterns('batch')
    
    # Get validation rules
    inbship_rules = config.get_validation_rules('inbship')
    
    print(f"Memory size: {memory_size}")
    print(f"Log level: {log_level}")
    print(f"INBSHIP patterns: {len(inbship_patterns)}")
```

## Terraform Configuration (infrastructure.tf)

```hcl
# Terraform configuration for complete infrastructure

terraform {
  required_version = ">= 1.0"
  
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

# Variables
variable "aws_region" {
  default = "us-east-1"
}

variable "function_name" {
  default = "pdf-text-extractor"
}

variable "lambda_memory_size" {
  default = 1024
}

variable "lambda_timeout" {
  default = 300
}

# Lambda IAM Role
resource "aws_iam_role" "lambda_role" {
  name = "${var.function_name}-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action = "sts:AssumeRole"
      Effect = "Allow"
      Principal = {
        Service = "lambda.amazonaws.com"
      }
    }]
  })
}

# Attach policies
resource "aws_iam_role_policy_attachment" "lambda_basic" {
  role       = aws_iam_role.lambda_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_iam_role_policy_attachment" "textract_full" {
  role       = aws_iam_role.lambda_role.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonTextractFullAccess"
}

# Lambda Function
resource "aws_lambda_function" "pdf_extractor" {
  filename      = "lambda-function.zip"
  function_name = var.function_name
  role          = aws_iam_role.lambda_role.arn
  handler       = "lambda_handler.lambda_handler"
  runtime       = "python3.11"
  timeout       = var.lambda_timeout
  memory_size   = var.lambda_memory_size

  environment {
    variables = {
      LOG_LEVEL        = "INFO"
      MAX_FILE_SIZE_MB = "10"
    }
  }
}

# API Gateway
resource "aws_apigatewayv2_api" "pdf_extractor_api" {
  name          = "${var.function_name}-api"
  protocol_type = "HTTP"
}

resource "aws_apigatewayv2_integration" "lambda" {
  api_id           = aws_apigatewayv2_api.pdf_extractor_api.id
  integration_type = "AWS_PROXY"
  integration_uri  = aws_lambda_function.pdf_extractor.invoke_arn
}

resource "aws_apigatewayv2_route" "post_extract" {
  api_id    = aws_apigatewayv2_api.pdf_extractor_api.id
  route_key = "POST /extract"
  target    = "integrations/${aws_apigatewayv2_integration.lambda.id}"
}

resource "aws_apigatewayv2_stage" "prod" {
  api_id      = aws_apigatewayv2_api.pdf_extractor_api.id
  name        = "prod"
  auto_deploy = true
}

# Lambda permission for API Gateway
resource "aws_lambda_permission" "api_gateway" {
  statement_id  = "AllowAPIGatewayInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.pdf_extractor.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.pdf_extractor_api.execution_arn}/*/*"
}

# CloudWatch Log Group
resource "aws_cloudwatch_log_group" "lambda_logs" {
  name              = "/aws/lambda/${var.function_name}"
  retention_in_days = 7
}

# Outputs
output "api_endpoint" {
  value = aws_apigatewayv2_stage.prod.invoke_url
}

output "lambda_function_name" {
  value = aws_lambda_function.pdf_extractor.function_name
}
```

## CloudFormation Template (template.yaml)

```yaml
AWSTemplateFormatVersion: '2010-09-09'
Transform: AWS::Serverless-2016-10-31
Description: PDF Text Extractor - Serverless Application

Parameters:
  FunctionName:
    Type: String
    Default: pdf-text-extractor
  MemorySize:
    Type: Number
    Default: 1024
  Timeout:
    Type: Number
    Default: 300

Resources:
  PDFExtractorFunction:
    Type: AWS::Serverless::Function
    Properties:
      FunctionName: !Ref FunctionName
      Runtime: python3.11
      Handler: lambda_handler.lambda_handler
      MemorySize: !Ref MemorySize
      Timeout: !Ref Timeout
      Policies:
        - AWSLambdaBasicExecutionRole
        - AmazonTextractFullAccess
      Events:
        ExtractAPI:
          Type: Api
          Properties:
            Path: /extract
            Method: POST

Outputs:
  APIEndpoint:
    Description: API Gateway endpoint URL
    Value: !Sub 'https://${ServerlessRestApi}.execute-api.${AWS::Region}.amazonaws.com/Prod/extract'
  FunctionName:
    Description: Lambda Function Name
    Value: !Ref PDFExtractorFunction
```
