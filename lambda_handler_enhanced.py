import json
import boto3
import re
from io import BytesIO
from typing import List, Dict, Optional, Tuple
import base64
from PyPDF2 import PdfReader, PdfWriter
from PIL import Image
import io

# AWS clients
textract_client = boto3.client('textract')
s3_client = boto3.client('s3')

class EnhancedDocumentProcessor:
    """
    Enhanced processor with support for:
    - Multi-page PDF processing
    - Image format support (JPG, PNG)
    - Barcode detection via Textract
    - Custom pattern matching
    """

    def __init__(self):
        self.textract = textract_client
        self.s3 = s3_client

        # Define specific patterns for identifiers
        # BATCH = BATCH + 7 digits, INBSHIP = INBSHIP + 5 digits
        self.patterns = {
            'inbship': [
                re.compile(r'INBSHIP\s*(\d{5})\b', re.IGNORECASE),
                re.compile(r'INBSHIP[#:\s]+(\d{5})\b', re.IGNORECASE)
            ],
            'batch': [
                re.compile(r'BATCH\s*(\d{7})\b', re.IGNORECASE),
                re.compile(r'BATCH[#:\s]+(\d{7})\b', re.IGNORECASE)
            ]
        }

    def _detect_file_type(self, file_bytes: bytes) -> str:
        """
        Detect file type from magic bytes
        Returns: 'pdf', 'jpeg', 'png', or 'unknown'
        """
        if file_bytes.startswith(b'%PDF'):
            return 'pdf'
        elif file_bytes.startswith(b'\xff\xd8\xff'):
            return 'jpeg'
        elif file_bytes.startswith(b'\x89PNG\r\n\x1a\n'):
            return 'png'
        else:
            return 'unknown'

    def _convert_image_to_pdf(self, image_bytes: bytes) -> bytes:
        """
        Convert image (JPG, PNG) to PDF format
        """
        try:
            # Open image using PIL
            image = Image.open(BytesIO(image_bytes))

            # Convert RGBA to RGB if necessary
            if image.mode in ('RGBA', 'LA', 'P'):
                rgb_image = Image.new('RGB', image.size, (255, 255, 255))
                if image.mode == 'P':
                    image = image.convert('RGBA')
                rgb_image.paste(image, mask=image.split()[-1] if image.mode == 'RGBA' else None)
                image = rgb_image

            # Save as PDF
            pdf_output = BytesIO()
            image.save(pdf_output, format='PDF')
            pdf_output.seek(0)

            return pdf_output.read()

        except Exception as e:
            print(f"Error converting image to PDF: {str(e)}")
            raise

    def process_document(self, file_bytes: bytes, extract_barcodes: bool = True) -> List[Dict]:
        """
        Main processing function for documents (PDF, JPG, PNG)
        Strategy: Try barcode detection first, fall back to text extraction

        Args:
            file_bytes: Document file as bytes (PDF, JPG, or PNG)
            extract_barcodes: Whether to try barcode detection first

        Returns:
            List of page-wise extraction results with base64 page data
        """
        results = []

        try:
            # Detect file type
            file_type = self._detect_file_type(file_bytes)
            print(f"Detected file type: {file_type}")

            # Handle different file types
            if file_type in ('jpeg', 'png'):
                # For images, convert to PDF and treat as single page
                pdf_bytes = self._convert_image_to_pdf(file_bytes)
                page_bytes_list = [pdf_bytes]  # Single page
                print(f"Converted {file_type.upper()} image to PDF")
            elif file_type == 'pdf':
                # Split PDF into individual pages
                page_bytes_list = self._split_pdf_to_pages(file_bytes)
            else:
                raise ValueError(f"Unsupported file type: {file_type}")

            total_pages = len(page_bytes_list)
            print(f"Processing document with {total_pages} pages")

            # Process each page individually
            for page_num, page_bytes in enumerate(page_bytes_list, start=1):
                page_result = {
                    'page': page_num,
                    'inbship': None,
                    'batch': None,
                    'identification_method': None,
                    'page_data_base64': base64.b64encode(page_bytes).decode('utf-8'),
                    'confidence': 0.0
                }

                # Step 1: Try barcode detection first
                if extract_barcodes:
                    barcodes = self._detect_barcodes_from_page(page_bytes)
                    if barcodes:
                        # Extract identifiers from barcodes
                        for barcode in barcodes:
                            inbship_match = re.search(r'INBSHIP(\d{5})', barcode, re.IGNORECASE)
                            batch_match = re.search(r'BATCH(\d{7})', barcode, re.IGNORECASE)

                            if inbship_match:
                                page_result['inbship'] = inbship_match.group(1)
                            if batch_match:
                                page_result['batch'] = batch_match.group(1)

                        if page_result['inbship'] or page_result['batch']:
                            page_result['identification_method'] = 'barcode'
                            page_result['confidence'] = 100.0
                            print(f"Page {page_num}: Identified via barcode")

                # Step 2: If no barcode found, fall back to text extraction
                if not page_result['identification_method']:
                    text_result = self._process_page_text(page_bytes)
                    page_result['inbship'] = text_result.get('inbship')
                    page_result['batch'] = text_result.get('batch')
                    page_result['confidence'] = text_result.get('confidence', 0.0)

                    if page_result['inbship'] or page_result['batch']:
                        page_result['identification_method'] = 'text'
                        print(f"Page {page_num}: Identified via text extraction")
                    else:
                        page_result['identification_method'] = 'none'
                        print(f"Page {page_num}: No identifiers found")

                results.append(page_result)

        except Exception as e:
            print(f"Error in process_pdf: {str(e)}")
            raise

        return results
    
    def _process_page_text(self, page_bytes: bytes) -> Dict:
        """
        Extract text from a single page and identify patterns
        """
        try:
            response = self.textract.detect_document_text(
                Document={'Bytes': page_bytes}
            )

            page_text = self._extract_text_from_response(response)

            return {
                'inbship': self._extract_with_patterns(page_text, 'inbship'),
                'batch': self._extract_with_patterns(page_text, 'batch'),
                'confidence': self._calculate_confidence(response.get('Blocks', []))
            }

        except Exception as e:
            print(f"Page text processing error: {str(e)}")
            return {
                'inbship': None,
                'batch': None,
                'confidence': 0.0
            }
    
    def _process_multipage_async(self, pdf_bytes: bytes) -> List[Dict]:
        """
        Process multi-page PDF using async Textract
        Note: For production, consider using S3 + async processing
        This method is kept for reference but not currently used.
        """
        import uuid
        # Upload to S3 temporarily for async processing
        bucket = 'your-temp-bucket'  # Replace with your bucket
        key = f'temp/{uuid.uuid4()}.pdf'
        
        try:
            # Upload to S3
            self.s3.put_object(
                Bucket=bucket,
                Key=key,
                Body=pdf_bytes
            )
            
            # Start async job
            response = self.textract.start_document_text_detection(
                DocumentLocation={
                    'S3Object': {
                        'Bucket': bucket,
                        'Name': key
                    }
                }
            )
            
            job_id = response['JobId']
            
            # Wait for completion (implement proper polling in production)
            result = self._wait_for_textract_job(job_id)
            
            # Process results by page
            pages = self._organize_by_page(result)
            
            results = []
            for page_num in sorted(pages.keys()):
                page_blocks = pages[page_num]
                page_text = self._extract_text_from_blocks(page_blocks)
                
                results.append({
                    'page': page_num,
                    'inbship': self._extract_with_patterns(page_text, 'inbship'),
                    'batch': self._extract_with_patterns(page_text, 'batch'),
                    'raw_text': page_text[:500],
                    'confidence': self._calculate_confidence(page_blocks)
                })
            
            return results
            
        finally:
            # Cleanup
            try:
                self.s3.delete_object(Bucket=bucket, Key=key)
            except:
                pass
    
    def _wait_for_textract_job(self, job_id: str, max_attempts: int = 30) -> Dict:
        """Wait for Textract async job to complete"""
        import time

        for _ in range(max_attempts):
            response = self.textract.get_document_text_detection(JobId=job_id)
            status = response['JobStatus']
            
            if status == 'SUCCEEDED':
                # Get all pages
                blocks = response['Blocks']
                next_token = response.get('NextToken')
                
                while next_token:
                    response = self.textract.get_document_text_detection(
                        JobId=job_id,
                        NextToken=next_token
                    )
                    blocks.extend(response['Blocks'])
                    next_token = response.get('NextToken')
                
                return {'Blocks': blocks}
                
            elif status == 'FAILED':
                raise Exception(f"Textract job failed: {response.get('StatusMessage')}")
            
            time.sleep(2)  # Wait 2 seconds between polls
        
        raise Exception("Textract job timeout")
    
    def _split_pdf_to_pages(self, pdf_bytes: bytes) -> List[bytes]:
        """
        Split PDF into individual pages and return as bytes
        """
        pages = []
        try:
            pdf_reader = PdfReader(BytesIO(pdf_bytes))

            for page_num in range(len(pdf_reader.pages)):
                # Create a new PDF writer for this page
                pdf_writer = PdfWriter()
                pdf_writer.add_page(pdf_reader.pages[page_num])

                # Write to bytes
                page_output = BytesIO()
                pdf_writer.write(page_output)
                page_output.seek(0)
                pages.append(page_output.read())

        except Exception as e:
            print(f"Error splitting PDF: {str(e)}")
            raise

        return pages

    def _detect_barcodes_from_page(self, page_bytes: bytes) -> List[str]:
        """
        Detect barcodes from a single page using AWS Textract
        """
        try:
            response = self.textract.analyze_document(
                Document={'Bytes': page_bytes},
                FeatureTypes=['TABLES', 'FORMS']
            )

            barcodes = []
            for block in response.get('Blocks', []):
                # Textract returns barcode values in specific block types
                if block.get('BlockType') == 'KEY_VALUE_SET':
                    # Check if this contains barcode data
                    if 'EntityTypes' in block and 'VALUE' in block['EntityTypes']:
                        # Extract the text value
                        if 'Relationships' in block:
                            for relationship in block['Relationships']:
                                if relationship['Type'] == 'CHILD':
                                    for child_id in relationship['Ids']:
                                        # Find the child block
                                        for child_block in response.get('Blocks', []):
                                            if child_block['Id'] == child_id and child_block.get('Text'):
                                                text = child_block['Text']
                                                # Check if it matches our patterns
                                                if re.search(r'(BATCH\d{7}|INBSHIP\d{5})', text, re.IGNORECASE):
                                                    barcodes.append(text)

                # Some barcodes might be directly in WORD blocks
                if block.get('BlockType') == 'WORD' and block.get('Text'):
                    text = block['Text']
                    if re.search(r'(BATCH\d{7}|INBSHIP\d{5})', text, re.IGNORECASE):
                        barcodes.append(text)

            return barcodes

        except Exception as e:
            print(f"Barcode detection error: {str(e)}")
            return []
    
    def _extract_text_from_response(self, response: Dict) -> str:
        """Extract full text from Textract response"""
        lines = []
        for block in response.get('Blocks', []):
            if block['BlockType'] == 'LINE':
                lines.append(block.get('Text', ''))
        return '\n'.join(lines)
    
    def _extract_text_from_blocks(self, blocks: List[Dict]) -> str:
        """Extract text from block list"""
        lines = []
        for block in blocks:
            if block['BlockType'] == 'LINE':
                lines.append(block.get('Text', ''))
        return '\n'.join(lines)
    
    def _organize_by_page(self, response: Dict) -> Dict[int, List]:
        """Organize blocks by page number"""
        pages = {}
        for block in response.get('Blocks', []):
            page_num = block.get('Page', 1)
            if page_num not in pages:
                pages[page_num] = []
            pages[page_num].append(block)
        return pages
    
    def _extract_with_patterns(self, text: str, pattern_type: str) -> Optional[str]:
        """Try multiple patterns to extract value"""
        patterns = self.patterns.get(pattern_type, [])
        
        for pattern in patterns:
            match = pattern.search(text)
            if match:
                return match.group(1).strip()
        
        return None
    
    def _calculate_confidence(self, blocks: List[Dict]) -> float:
        """Calculate average confidence score"""
        confidences = [
            block.get('Confidence', 0) 
            for block in blocks 
            if 'Confidence' in block
        ]
        return round(sum(confidences) / len(confidences), 2) if confidences else 0.0


def lambda_handler(event, _context):
    """
    Enhanced Lambda handler with barcode-first identification strategy
    Supports: PDF, JPG, PNG file formats

    Expected event:
    {
        "body": "<base64-encoded-file-content>",  # PDF, JPG, or PNG
        "isBase64Encoded": true,
        "options": {
            "extract_barcodes": true
        }
    }

    OR for S3:
    {
        "s3_bucket": "bucket-name",
        "s3_key": "path/to/file.pdf",  # or .jpg, .png
        "options": {
            "extract_barcodes": true
        }
    }

    Response format:
    {
        "success": true,
        "pages": [
            {
                "page": 1,
                "inbship": "12345",  // 5 digits if found
                "batch": "1234567",  // 7 digits if found
                "identification_method": "barcode" | "text" | "none",
                "page_data_base64": "<base64-encoded-page-pdf>",
                "confidence": 95.5
            }
        ],
        "summary": {
            "total_pages": 1,
            "pages_with_inbship": 1,
            "pages_with_batch": 1,
            "identification_methods": {
                "barcode": 1,
                "text": 0,
                "none": 0
            }
        }
    }
    """
    
    processor = EnhancedDocumentProcessor()
    
    try:
        # Parse options
        options = event.get('options', {})
        extract_barcodes = options.get('extract_barcodes', True)

        # Get file bytes (supports PDF, JPG, PNG)
        if 's3_bucket' in event and 's3_key' in event:
            response = s3_client.get_object(
                Bucket=event['s3_bucket'],
                Key=event['s3_key']
            )
            file_bytes = response['Body'].read()
        else:
            body = event.get('body', '')
            if event.get('isBase64Encoded', False):
                file_bytes = base64.b64decode(body)
            else:
                file_bytes = body.encode('utf-8')

        # Validate file
        if not file_bytes or len(file_bytes) < 100:
            raise ValueError("Invalid or empty file content")

        # Process document (PDF, JPG, or PNG)
        results = processor.process_document(file_bytes, extract_barcodes)

        # Calculate summary statistics
        summary = {
            'total_pages': len(results),
            'pages_with_inbship': sum(1 for r in results if r.get('inbship')),
            'pages_with_batch': sum(1 for r in results if r.get('batch')),
            'identification_methods': {
                'barcode': sum(1 for r in results if r.get('identification_method') == 'barcode'),
                'text': sum(1 for r in results if r.get('identification_method') == 'text'),
                'none': sum(1 for r in results if r.get('identification_method') == 'none')
            }
        }

        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'success': True,
                'pages': results,
                'summary': summary
            }, indent=2)
        }
        
    except Exception as e:
        print(f"Lambda error: {str(e)}")
        import traceback
        traceback.print_exc()
        
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'success': False,
                'error': str(e),
                'error_type': type(e).__name__
            })
        }
