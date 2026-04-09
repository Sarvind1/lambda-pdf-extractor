#!/usr/bin/env python3
"""
Local testing script for document processing (PDF, JPG, PNG)
Tests barcode detection and text extraction
Run this locally to test before deploying to Lambda

Usage:
    python test_local.py                    # Interactive mode
    python test_local.py image.png          # Test single file
    python test_local.py test-dir ./images  # Test directory
    python test_local.py test-patterns      # Test pattern matching
"""

import json
import base64
import os
from pathlib import Path

# Mock AWS context for local testing
class MockContext:
    aws_request_id = "local-test-123"
    log_group_name = "/aws/lambda/test"
    log_stream_name = "test"
    function_name = "pdf-text-extractor-test"
    memory_limit_in_mb = 1024
    function_version = "$LATEST"
    invoked_function_arn = "arn:aws:lambda:us-east-1:123456789012:function:test"

def load_file_as_event(file_path: str, use_s3: bool = False) -> dict:
    """
    Load a file (PDF, JPG, PNG) and create a Lambda event

    Args:
        file_path: Path to file (PDF, JPG, or PNG)
        use_s3: If True, create S3 event format (requires file to be in S3)

    Returns:
        Lambda event dict
    """
    if use_s3:
        # S3 event format
        return {
            's3_bucket': 'your-bucket-name',
            's3_key': file_path,
            'options': {
                'extract_barcodes': True
            }
        }
    else:
        # HTTP POST event format
        with open(file_path, 'rb') as f:
            file_bytes = f.read()
            file_base64 = base64.b64encode(file_bytes).decode('utf-8')

        return {
            'body': file_base64,
            'isBase64Encoded': True,
            'options': {
                'extract_barcodes': True
            }
        }

def test_single_file(file_path: str):
    """Test extraction on a single file (PDF, JPG, PNG)"""
    print(f"\n{'='*60}")
    print(f"Testing: {file_path}")
    print(f"{'='*60}\n")

    # Check if file exists
    if not os.path.exists(file_path):
        print(f"❌ File not found: {file_path}")
        return

    # Get file info
    file_size = os.path.getsize(file_path)
    file_ext = os.path.splitext(file_path)[1].lower()
    print(f"File type: {file_ext}")
    print(f"File size: {file_size:,} bytes ({file_size/1024/1024:.2f} MB)")

    # Create event
    event = load_file_as_event(file_path)
    context = MockContext()

    # Import and run handler
    try:
        # Try no-textract version first (open source, no AWS credentials needed)
        try:
            from lambda_handler_no_textract import lambda_handler
            print("Using open-source handler (Tesseract + pyzbar)\n")
        except ImportError:
            try:
                from lambda_handler_enhanced import lambda_handler
                print("Using AWS Textract handler\n")
            except ImportError:
                from lambda_handler import lambda_handler
                print("Using basic handler\n")

        # Execute
        result = lambda_handler(event, context)

        # Parse and display results
        status_code = result.get('statusCode')
        body = json.loads(result.get('body', '{}'))

        if status_code == 200 and body.get('success'):
            print("✅ SUCCESS\n")

            # Display results
            summary = body.get('summary', {})
            print(f"Total results: {summary.get('total_results', 0)}")
            print(f"\nResults:")

            # Use 'results' key from new format
            for result in body.get('results', []):
                print(f"\n  Page {result['page']}:")
                print(f"    Method:     {result.get('method', 'unknown')}")
                print(f"    Field:      {result.get('field', 'none')}")
                print(f"    Data:       {result.get('data', 'Not found')}")
                print(f"    Confidence: {result.get('confidence', 0):.1f}")

                # Show if base64 data is present
                if result.get('page_data_base64'):
                    base64_len = len(result['page_data_base64'])
                    print(f"    Page data:  {base64_len:,} chars base64 ({base64_len*3//4:,} bytes)")

            # Show summary
            if summary:
                print(f"\nSummary:")

                # Show by field
                if 'by_field' in summary:
                    fields = summary['by_field']
                    print(f"  By field:")
                    print(f"    INBSHIP: {fields.get('inbship', 0)}")
                    print(f"    BATCH:   {fields.get('batch', 0)}")

                # Show by method
                if 'by_method' in summary:
                    methods = summary['by_method']
                    print(f"  By method:")
                    print(f"    Barcode: {methods.get('barcode', 0)}")
                    print(f"    Text:    {methods.get('text', 0)}")
                    print(f"    None:    {methods.get('none', 0)}")
        else:
            print("❌ FAILED\n")
            print(f"Status: {status_code}")
            print(f"Error: {body.get('error', 'Unknown error')}")

    except Exception as e:
        print(f"❌ EXCEPTION: {str(e)}")
        import traceback
        traceback.print_exc()

def test_pattern_matching():
    """Test pattern matching on sample text"""
    print("\n" + "="*60)
    print("Pattern Matching Test")
    print("="*60 + "\n")
    
    test_texts = [
        "INBSHIP#: INB-2025-001\nBATCH#: BTH-123",
        "Inbound Shipment: 12345\nBatch Number: 2025-Q1-001",
        "INB SHIP #ABC123\nLOT: L456",
        "Random text without patterns",
    ]
    
    try:
        # Import processor
        try:
            from lambda_handler_no_textract import DocumentProcessor
            processor = DocumentProcessor()
        except ImportError:
            try:
                from lambda_handler_enhanced import EnhancedDocumentProcessor
                processor = EnhancedDocumentProcessor()
            except ImportError:
                from lambda_handler import DocumentProcessor
                processor = DocumentProcessor()
        
        for i, text in enumerate(test_texts, 1):
            print(f"Test {i}:")
            print(f"Text: {text}")
            
            inbship = processor._extract_with_patterns(text, 'inbship')
            batch = processor._extract_with_patterns(text, 'batch')
            
            print(f"  INBSHIP#: {inbship or 'Not found'}")
            print(f"  Batch#:   {batch or 'Not found'}")
            print()
            
    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()

def interactive_test():
    """Interactive testing mode"""
    print("\n" + "="*60)
    print("Document Processor - Interactive Test Mode")
    print("Supports: PDF, JPG, PNG")
    print("="*60 + "\n")

    while True:
        print("\nOptions:")
        print("1. Test a file (PDF, JPG, PNG)")
        print("2. Test pattern matching")
        print("3. Test all files in a directory")
        print("4. Quit")

        choice = input("\nEnter choice (1-4): ").strip()

        if choice == '1':
            file_path = input("Enter file path: ").strip()
            test_single_file(file_path)

        elif choice == '2':
            test_pattern_matching()

        elif choice == '3':
            dir_path = input("Enter directory path: ").strip()
            test_directory(dir_path)

        elif choice == '4':
            print("Exiting...")
            break
        else:
            print("Invalid choice")

def test_directory(dir_path: str):
    """Test all supported files (PDF, JPG, PNG) in a directory"""
    print(f"\nScanning directory: {dir_path}")

    # Find all supported file types
    files = []
    for ext in ['*.pdf', '*.PDF', '*.jpg', '*.JPG', '*.jpeg', '*.JPEG', '*.png', '*.PNG']:
        files.extend(Path(dir_path).glob(ext))

    if not files:
        print("No supported files found (PDF, JPG, PNG)")
        return

    print(f"Found {len(files)} file(s)\n")

    for file_path in files:
        test_single_file(str(file_path))
        print()

def main():
    """Main entry point"""
    import sys

    if len(sys.argv) > 1:
        # Command line mode
        if sys.argv[1] == 'test-patterns':
            test_pattern_matching()
        elif sys.argv[1] == 'test-dir' and len(sys.argv) > 2:
            test_directory(sys.argv[2])
        else:
            # Assume it's a file path
            test_single_file(sys.argv[1])
    else:
        # Interactive mode
        interactive_test()

if __name__ == '__main__':
    # Check if boto3 is available
    try:
        import boto3
        print("✓ boto3 available")
    except ImportError:
        print("⚠ Warning: boto3 not found. Install with: pip install boto3")
        print("You'll need valid AWS credentials to test with Textract\n")
    
    main()
