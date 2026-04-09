#!/bin/bash
# Quick Setup Script for PDF Text Extractor Lambda
# This script automates the deployment process

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
FUNCTION_NAME="pdf-text-extractor"
RUNTIME="python3.11"
MEMORY_SIZE=1024
TIMEOUT=300
REGION="us-east-1"

echo -e "${GREEN}================================${NC}"
echo -e "${GREEN}PDF Text Extractor - Quick Setup${NC}"
echo -e "${GREEN}================================${NC}\n"

# Check prerequisites
echo "Checking prerequisites..."

# Check AWS CLI
if ! command -v aws &> /dev/null; then
    echo -e "${RED}✗ AWS CLI not found${NC}"
    echo "Please install: https://aws.amazon.com/cli/"
    exit 1
fi
echo -e "${GREEN}✓ AWS CLI found${NC}"

# Check Python
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}✗ Python 3 not found${NC}"
    exit 1
fi
PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
echo -e "${GREEN}✓ Python ${PYTHON_VERSION} found${NC}"

# Check pip
if ! command -v pip3 &> /dev/null; then
    echo -e "${RED}✗ pip3 not found${NC}"
    exit 1
fi
echo -e "${GREEN}✓ pip3 found${NC}"

# Check AWS credentials
if ! aws sts get-caller-identity &> /dev/null; then
    echo -e "${RED}✗ AWS credentials not configured${NC}"
    echo "Run: aws configure"
    exit 1
fi
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo -e "${GREEN}✓ AWS credentials configured (Account: ${ACCOUNT_ID})${NC}\n"

# Prompt for configuration
read -p "Enter AWS region [${REGION}]: " input_region
REGION=${input_region:-$REGION}

read -p "Enter Lambda function name [${FUNCTION_NAME}]: " input_name
FUNCTION_NAME=${input_name:-$FUNCTION_NAME}

read -p "Enter memory size in MB [${MEMORY_SIZE}]: " input_memory
MEMORY_SIZE=${input_memory:-$MEMORY_SIZE}

echo -e "\n${YELLOW}Configuration:${NC}"
echo "  Region: ${REGION}"
echo "  Function: ${FUNCTION_NAME}"
echo "  Memory: ${MEMORY_SIZE} MB"
echo "  Timeout: ${TIMEOUT} seconds"

read -p $'\nProceed with deployment? (y/n): ' proceed
if [ "$proceed" != "y" ]; then
    echo "Deployment cancelled"
    exit 0
fi

echo -e "\n${GREEN}Starting deployment...${NC}\n"

# Create deployment directory
DEPLOY_DIR="lambda-deployment"
rm -rf $DEPLOY_DIR
mkdir -p $DEPLOY_DIR

echo "1. Installing dependencies..."
pip3 install -q boto3 PyPDF2 Pillow -t $DEPLOY_DIR/

# Choose handler
if [ -f "lambda_handler_enhanced.py" ]; then
    echo "   Using enhanced handler"
    cp lambda_handler_enhanced.py $DEPLOY_DIR/lambda_handler.py
elif [ -f "lambda_handler.py" ]; then
    echo "   Using basic handler"
    cp lambda_handler.py $DEPLOY_DIR/
else
    echo -e "${RED}✗ No handler file found${NC}"
    exit 1
fi

# Create deployment package
echo "2. Creating deployment package..."
cd $DEPLOY_DIR
zip -q -r ../lambda-function.zip .
cd ..
echo -e "${GREEN}✓ Package created ($(du -h lambda-function.zip | cut -f1))${NC}"

# Create IAM role
ROLE_NAME="${FUNCTION_NAME}-role"
echo "3. Creating IAM role..."

# Check if role exists
if aws iam get-role --role-name $ROLE_NAME &> /dev/null; then
    echo "   Role already exists, skipping..."
    ROLE_ARN=$(aws iam get-role --role-name $ROLE_NAME --query 'Role.Arn' --output text)
else
    # Create role
    TRUST_POLICY=$(cat <<EOF
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Service": "lambda.amazonaws.com"},
    "Action": "sts:AssumeRole"
  }]
}
EOF
)
    
    ROLE_ARN=$(aws iam create-role \
        --role-name $ROLE_NAME \
        --assume-role-policy-document "$TRUST_POLICY" \
        --query 'Role.Arn' \
        --output text)
    
    # Attach policies
    aws iam attach-role-policy \
        --role-name $ROLE_NAME \
        --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
    
    aws iam attach-role-policy \
        --role-name $ROLE_NAME \
        --policy-arn arn:aws:iam::aws:policy/AmazonTextractFullAccess
    
    echo "   Waiting for role to propagate..."
    sleep 10
    
    echo -e "${GREEN}✓ Role created: ${ROLE_ARN}${NC}"
fi

# Create/Update Lambda function
echo "4. Deploying Lambda function..."

if aws lambda get-function --function-name $FUNCTION_NAME &> /dev/null; then
    echo "   Updating existing function..."
    aws lambda update-function-code \
        --function-name $FUNCTION_NAME \
        --zip-file fileb://lambda-function.zip \
        --region $REGION > /dev/null
    
    aws lambda update-function-configuration \
        --function-name $FUNCTION_NAME \
        --memory-size $MEMORY_SIZE \
        --timeout $TIMEOUT \
        --region $REGION > /dev/null
else
    echo "   Creating new function..."
    aws lambda create-function \
        --function-name $FUNCTION_NAME \
        --runtime $RUNTIME \
        --role $ROLE_ARN \
        --handler lambda_handler.lambda_handler \
        --zip-file fileb://lambda-function.zip \
        --timeout $TIMEOUT \
        --memory-size $MEMORY_SIZE \
        --region $REGION > /dev/null
fi

echo -e "${GREEN}✓ Lambda function deployed${NC}"

# Create API Gateway
echo "5. Setting up API Gateway..."

API_NAME="${FUNCTION_NAME}-api"

# Check if API exists
API_ID=$(aws apigatewayv2 get-apis --region $REGION --query "Items[?Name=='${API_NAME}'].ApiId" --output text)

if [ -z "$API_ID" ]; then
    # Create API
    API_ID=$(aws apigatewayv2 create-api \
        --name $API_NAME \
        --protocol-type HTTP \
        --region $REGION \
        --query 'ApiId' \
        --output text)
    echo "   Created API: ${API_ID}"
else
    echo "   Using existing API: ${API_ID}"
fi

# Get Lambda ARN
LAMBDA_ARN=$(aws lambda get-function \
    --function-name $FUNCTION_NAME \
    --region $REGION \
    --query 'Configuration.FunctionArn' \
    --output text)

# Create integration
INTEGRATION_ID=$(aws apigatewayv2 create-integration \
    --api-id $API_ID \
    --integration-type AWS_PROXY \
    --integration-uri $LAMBDA_ARN \
    --payload-format-version 2.0 \
    --region $REGION \
    --query 'IntegrationId' \
    --output text 2>/dev/null || \
    aws apigatewayv2 get-integrations \
    --api-id $API_ID \
    --region $REGION \
    --query 'Items[0].IntegrationId' \
    --output text)

# Create route
aws apigatewayv2 create-route \
    --api-id $API_ID \
    --route-key 'POST /extract' \
    --target "integrations/${INTEGRATION_ID}" \
    --region $REGION &> /dev/null || echo "   Route already exists"

# Create stage
aws apigatewayv2 create-stage \
    --api-id $API_ID \
    --stage-name prod \
    --auto-deploy \
    --region $REGION &> /dev/null || echo "   Stage already exists"

# Add Lambda permission
aws lambda add-permission \
    --function-name $FUNCTION_NAME \
    --statement-id apigateway-invoke \
    --action lambda:InvokeFunction \
    --principal apigateway.amazonaws.com \
    --source-arn "arn:aws:execute-api:${REGION}:${ACCOUNT_ID}:${API_ID}/*/*/extract" \
    --region $REGION &> /dev/null || echo "   Permission already exists"

API_ENDPOINT=$(aws apigatewayv2 get-api \
    --api-id $API_ID \
    --region $REGION \
    --query 'ApiEndpoint' \
    --output text)

echo -e "${GREEN}✓ API Gateway configured${NC}"

# Test the function
echo -e "\n6. Testing function..."

# Create a test event
TEST_EVENT=$(cat <<EOF
{
  "body": "test",
  "isBase64Encoded": false
}
EOF
)

# Invoke function
RESPONSE=$(aws lambda invoke \
    --function-name $FUNCTION_NAME \
    --payload "$TEST_EVENT" \
    --region $REGION \
    response.json 2>&1)

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Function test successful${NC}"
    rm -f response.json
else
    echo -e "${YELLOW}⚠ Function test returned an error (this may be expected)${NC}"
fi

# Clean up
echo -e "\n7. Cleaning up..."
rm -rf $DEPLOY_DIR lambda-function.zip
echo -e "${GREEN}✓ Cleanup complete${NC}"

# Summary
echo -e "\n${GREEN}================================${NC}"
echo -e "${GREEN}Deployment Complete!${NC}"
echo -e "${GREEN}================================${NC}\n"

echo "Function Details:"
echo "  Name: ${FUNCTION_NAME}"
echo "  Region: ${REGION}"
echo "  ARN: ${LAMBDA_ARN}"
echo ""
echo "API Endpoint:"
echo "  ${API_ENDPOINT}/prod/extract"
echo ""
echo -e "${YELLOW}Next Steps:${NC}"
echo "1. Test locally:"
echo "   python3 test_local.py path/to/your/test.pdf"
echo ""
echo "2. Test via API:"
echo "   curl -X POST ${API_ENDPOINT}/prod/extract \\"
echo "     -H 'Content-Type: application/json' \\"
echo "     -d '{\"body\":\"BASE64_PDF_CONTENT\",\"isBase64Encoded\":true}'"
echo ""
echo "3. View logs:"
echo "   aws logs tail /aws/lambda/${FUNCTION_NAME} --follow"
echo ""
echo "4. Update function:"
echo "   ./setup.sh"
echo ""
echo -e "${GREEN}Happy extracting!${NC}"
