"""
Google Forms Client Module
Fetches responses from Google Forms using Google Sheets API
"""

import os
import pickle
import time
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError


class GoogleFormsClient:
    """Client for fetching Google Forms responses"""
    
    # Scopes required for reading Google Sheets (Forms responses)
    SCOPES = ['https://www.googleapis.com/auth/spreadsheets.readonly']
    
    def __init__(self, credentials_file='credentials.json', token_file='token.pickle'):
        """
        Initialize Google Forms client
        
        Args:
            credentials_file: Path to Google API credentials JSON file
            token_file: Path to store/load the authentication token
        """
        self.credentials_file = credentials_file
        self.token_file = token_file
        self.creds = None
        self.service = None
        
    def authenticate(self):
        """
        Authenticate with Google API
        
        Returns:
            True if authentication successful, False otherwise
        """
        # Check if token file exists and load credentials
        if os.path.exists(self.token_file):
            with open(self.token_file, 'rb') as token:
                self.creds = pickle.load(token)
        
        # If credentials are invalid or don't exist, authenticate
        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                try:
                    self.creds.refresh(Request())
                except Exception as e:
                    print(f"Error refreshing credentials: {e}")
                    self.creds = None
            
            if not self.creds:
                if not os.path.exists(self.credentials_file):
                    print(f"Error: Credentials file '{self.credentials_file}' not found")
                    print("Please download your credentials.json from Google Cloud Console")
                    return False
                
                try:
                    flow = InstalledAppFlow.from_client_secrets_file(
                        self.credentials_file, self.SCOPES)
                    self.creds = flow.run_local_server(port=0)
                except Exception as e:
                    print(f"Error during authentication: {e}")
                    return False
            
            # Save credentials for next time
            with open(self.token_file, 'wb') as token:
                pickle.dump(self.creds, token)
        
        try:
            # Build the service without explicit http (credentials handle it)
            self.service = build('sheets', 'v4', credentials=self.creds)
            return True
        except Exception as e:
            print(f"Error building Google Sheets service: {e}")
            return False
    
    def get_form_responses(self, spreadsheet_id, range_name='Form Responses 1'):
        """
        Get responses from Google Form (via linked Google Sheet)
        
        Args:
            spreadsheet_id: ID of the Google Sheet linked to the form
            range_name: Sheet range to read (default: 'Form Responses 1')
            
        Returns:
            List of responses (each response is a list of values)
        """
        if not self.service:
            if not self.authenticate():
                return []
        
        try:
            sheet = self.service.spreadsheets()
            # Wrap range name in single quotes if it contains spaces or special characters
            if ' ' in range_name or not range_name.isascii():
                range_name = f"'{range_name}'"
            result = sheet.values().get(spreadsheetId=spreadsheet_id,
                                       range=range_name).execute()
            values = result.get('values', [])
            
            if not values:
                print('No data found.')
                return []
            
            return values
            
        except HttpError as err:
            print(f"Error fetching form responses: {err}")
            return []
    
    def get_latest_response(self, spreadsheet_id, range_name='Form Responses 1'):
        """
        Get the latest (most recent) response from the form
        
        Args:
            spreadsheet_id: ID of the Google Sheet linked to the form
            range_name: Sheet range to read (default: 'Form Responses 1')
            
        Returns:
            Dictionary with column headers as keys and response values
        """
        responses = self.get_form_responses(spreadsheet_id, range_name)
        
        if len(responses) < 2:  # Need at least header + 1 response
            print("No responses found or only headers present")
            return None
        
        headers = responses[0]
        latest = responses[-1]  # Last row is the latest response
        
        # Create dictionary mapping headers to values
        response_dict = {}
        for i, header in enumerate(headers):
            value = latest[i] if i < len(latest) else ''
            response_dict[header] = value
        
        return response_dict
    
    def get_unprocessed_responses(self, spreadsheet_id, processed_file='processed_responses.txt',
                                  range_name='Form Responses 1', check_colored=False):
        """
        Get responses that haven't been processed yet
        
        Args:
            spreadsheet_id: ID of the Google Sheet linked to the form
            processed_file: File storing IDs of processed responses
            range_name: Sheet range to read
            check_colored: If True, skip responses with colored timestamps
            
        Returns:
            List of unprocessed response dictionaries
        """
        responses = self.get_form_responses(spreadsheet_id, range_name)
        
        if len(responses) < 2:
            print("No responses found")
            return []
        
        # Get formatting data if checking for colored cells
        formatting_data = {}
        if check_colored:
            print("Fetching cell formatting data...")
            formatting_data = self.get_cell_formatting(spreadsheet_id, range_name)
            if formatting_data is None:
                formatting_data = {}  # Empty dict means no colors found
        
        # Load processed response IDs - ALWAYS read fresh from file to avoid stale cache
        processed_ids = set()
        processed_row_nums = set()
        if os.path.exists(processed_file):
            try:
                with open(processed_file, 'r') as f:
                    for line in f:
                        line = line.strip()
                        if line:
                            processed_ids.add(line)
                            # Also extract row number if in format "timestamp_rownum"
                            try:
                                parts = line.rsplit('_', 1)
                                if len(parts) == 2:
                                    row_num = int(parts[1])
                                    processed_row_nums.add(row_num)
                            except (ValueError, IndexError):
                                pass
            except Exception as e:
                print(f"Warning: Error reading processed file: {e}")
        
        headers = responses[0]
        unprocessed = []

        # START_FROM_ROW: skip all rows before this row number (1-indexed, row 2 = first data row)
        # Useful when your database already has old records and you want to process only newer rows.
        try:
            start_from_row = int(os.getenv('START_FROM_ROW', '2').strip() or '2')
        except ValueError:
            start_from_row = 2  # Default: start from first data row
        
        # Process each response (skip header row)
        for row_num, response_values in enumerate(responses[1:], start=2):
            # Skip rows before START_FROM_ROW
            if row_num < start_from_row:
                continue

            timestamp = response_values[0] if response_values else ''
            response_id = f"{timestamp}_{row_num}"
            
            # Check multiple ID formats for backward compatibility
            is_processed = (
                response_id in processed_ids or 
                row_num in processed_row_nums  # Also check if row number was processed
            )
            
            # Skip if already processed
            if is_processed:
                continue
            
            # Check if timestamp is colored (skip if it is)
            if check_colored and formatting_data:
                row_idx = row_num - 1  # Convert to 0-indexed
                
                if row_idx in formatting_data and formatting_data[row_idx]:
                    print(f"Skipping row {row_num}: timestamp has background color (marked as done)")
                    # Mark as processed so we don't check it again
                    with open(processed_file, 'a') as f:
                        f.write(f"{response_id}\n")
                    continue
            
            # Add to unprocessed list
            response_dict = {}
            for j, header in enumerate(headers):
                value = response_values[j] if j < len(response_values) else ''
                response_dict[header] = value
            response_dict['_id'] = response_id
            response_dict['_row_num'] = row_num  # Store row number for reference
            response_dict['_row_values'] = response_values  # Preserve raw row order (A/B/C)
            unprocessed.append(response_dict)
        
        return unprocessed
    
    def get_cell_formatting(self, spreadsheet_id, range_name='Form Responses 1', max_retries=3):
        """
        Get cell formatting information (colors, etc.) for timestamp column only
        
        Args:
            spreadsheet_id: ID of the Google Sheet
            range_name: Sheet range to read formatting for
            max_retries: Maximum number of retries for timeout errors
            
        Returns:
            Dictionary mapping row_number to has_color boolean, or empty dict if error
        """
        if not self.service:
            if not self.authenticate():
                return {}
        
        for attempt in range(max_retries):
            try:
                sheet = self.service.spreadsheets()
                # Wrap range name in single quotes if it contains spaces or special characters
                if ' ' in range_name or not range_name.isascii():
                    # Format: 'Sheet Name'!A:A for single column
                    range_name_col = f"'{range_name}'!A:A"
                else:
                    range_name_col = f"{range_name}!A:A"
                
                # Get the first column (timestamp) with formatting
                result = sheet.get(
                    spreadsheetId=spreadsheet_id,
                    ranges=[range_name_col],
                    fields='sheets(data(rowData(values(formattedValue,userEnteredFormat))))'
                ).execute()
                
                # Success - break out of retry loop
                break
                
            except TimeoutError as e:
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt  # Exponential backoff: 1s, 2s, 4s
                    print(f"Timeout fetching formatting (attempt {attempt + 1}/{max_retries}), retrying in {wait_time}s...")
                    time.sleep(wait_time)
                    continue
                else:
                    # Final attempt failed - return empty dict as graceful fallback
                    print(f"Error fetching cell formatting after {max_retries} attempts: {e}")
                    print("Continuing without color detection...")
                    return {}
            except HttpError as err:
                print(f"Error fetching cell formatting: {err}")
                return {}
            except Exception as e:
                print(f"Unexpected error fetching cell formatting: {e}")
                return {}
        
        formatting_data = {}
        
        # Extract formatting information for timestamp column only
        if 'sheets' in result and len(result['sheets']) > 0:
            sheet_data = result['sheets'][0].get('data', [])
            if sheet_data and len(sheet_data) > 0:
                row_data = sheet_data[0].get('rowData', [])
                
                for row_idx, row in enumerate(row_data):
                    values = row.get('values', [])
                    if values:  # Check if row has any values
                        cell = values[0]  # First (and only) column
                        # Check if cell has backgroundColor (color formatting)
                        format_info = cell.get('userEnteredFormat', {})
                        bg_color = format_info.get('backgroundColor')
                        
                        if bg_color:
                            # Store that this row has color
                            formatting_data[row_idx] = True
        
        return formatting_data
    
    def has_colored_timestamp(self, spreadsheet_id, row_num, range_name='Form Responses 1'):
        """
        Check if the timestamp cell (column A) in a given row has any background color
        
        Args:
            spreadsheet_id: ID of the Google Sheet
            row_num: Row number to check (1-indexed, where 1 = header)
            range_name: Sheet range name
            
        Returns:
            True if cell has background color, False otherwise
        """
        formatting = self.get_cell_formatting(spreadsheet_id, range_name)
        
        if not formatting:
            # Empty dict means no colors or error occurred - safe default is False
            return False
        
        # Convert row_num from 1-indexed to 0-indexed for formatting data
        row_idx = row_num - 1
        
        # Check if this row's timestamp cell has color
        has_color = row_idx in formatting and formatting[row_idx]
        
        return has_color
    
    def mark_as_processed(self, response_id, processed_file='processed_responses.txt'):
        """
        Mark a response as processed
        
        Args:
            response_id: ID of the response to mark as processed
            processed_file: File to store processed response IDs
        """
        with open(processed_file, 'a') as f:
            f.write(f"{response_id}\n")
