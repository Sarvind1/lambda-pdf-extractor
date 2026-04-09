import json
import boto3
import re
from io import BytesIO
from typing import List, Dict, Optional
import base64

# AWS clients
textract_client = boto3.client('textract')
s3_client = boto3.client('s3')

class DocumentProcessor:
    """Process scanned PDFs to extract INBSHIP# and Batch# information"""
    
    def __init__(self):
        self.textract = textract_client
        self.s3 = s3_client
        
        # Define regex patterns for INBSHIP# and Batch#
        # Adjust these patterns based on your actual format
        self.patterns = {
            'inbship': re.compile(r'INBSHIP[#\s]*:?\s*([A-Z0-9\-]+)', re.IGNORECASE),
            'batch': re.compile(r'BATCH[#\s]*:?\s*([A-Z0-9\-]+)', re.IGNORECASE)
        }
    
    def extract_from_textract(self, document_bytes: bytes) -> List[Dict]:
        """
        Extract text using Amazon Textract and parse for INBSHIP# and Batch#
        
        Args:
            document_bytes: PDF file bytes
            
        Returns:
            List of dictionaries containing page-wise extracted data
        """
        results = []
        
        try:
            # For multi-page documents, use start_document_analysis
            # For simpler cases (< 10 pages), use detect_document_text
            
            response = self.textract.detect_document_text(
                Document={'Bytes': document_bytes}
            )
            
            # Process by page
            pages = self._organize_by_page(response)
            
            for page_num, page_blocks in pages.items():
                page_text = self._extract_text_from_blocks(page_blocks)
                
                # Extract INBSHIP# and Batch#
                inbship = self._extract_pattern(page_text, 'inbship')
                batch = self._extract_pattern(page_text, 'batch')
                
                results.append({
                    'page': page_num,
                    'inbship': inbship,
                    'batch': batch,
                    'confidence': self._calculate_confidence(page_blocks)
                })
                
        except Exception as e:
            print(f"Textract error: {str(e)}")
            raise
            
        return results
    
    def _organize_by_page(self, textract_response: Dict) -> Dict[int, List]:
        """Organize Textract blocks by page number"""
        pages = {}
        
        for block in textract_response.get('Blocks', []):
            page_num = block.get('Page', 1)
            if page_num not in pages:
                pages[page_num] = []
            pages[page_num].append(block)
            
        return pages
    
    def _extract_text_from_blocks(self, blocks: List[Dict]) -> str:
        """Extract text content from Textract blocks"""
        text_lines = []
        
        for block in blocks:
            if block['BlockType'] == 'LINE':
                text_lines.append(block.get('Text', ''))
                
        return '\n'.join(text_lines)
    
    def _extract_pattern(self, text: str, pattern_name: str) -> Optional[str]:
        """Extract specific pattern from text"""
        pattern = self.patterns.get(pattern_name)
        if pattern:
            match = pattern.search(text)
            if match:
                return match.group(1).strip()
        return None
    
    def _calculate_confidence(self, blocks: List[Dict]) -> float:
        """Calculate average confidence from blocks"""
        confidences = [
            block.get('Confidence', 0) 
            for block in blocks 
            if 'Confidence' in block
        ]
        return sum(confidences) / len(confidences) if confidences else 0.0


def lambda_handler(event, context):
    """
    AWS Lambda handler for PDF processing
    
    Expected event format:
    {
        "body": "<base64-encoded-pdf-content>",
        "isBase64Encoded": true
    }
    
    OR
    
    {
        "s3_bucket": "bucket-name",
        "s3_key": "path/to/file.pdf"
    }
    """
    
    processor = DocumentProcessor()
    
    try:
        # Get PDF bytes from request
        if 's3_bucket' in event and 's3_key' in event:
            # Load from S3
            response = s3_client.get_object(
                Bucket=event['s3_bucket'],
                Key=event['s3_key']
            )
            pdf_bytes = response['Body'].read()
        else:
            # Load from HTTP body
            body = event.get('body', '')
            if event.get('isBase64Encoded', False):
                pdf_bytes = base64.b64decode(body)
            else:
                pdf_bytes = body.encode('utf-8')
        
        # Process the document
        results = processor.extract_from_textract(pdf_bytes)
        
        # Format response
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'success': True,
                'total_pages': len(results),
                'extractions': results
            })
        }
        
    except Exception as e:
        print(f"Error processing document: {str(e)}")
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'success': False,
                'error': str(e)
            })
        }
