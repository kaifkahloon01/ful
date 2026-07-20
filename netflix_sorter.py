"""
Netflix Account Sorter
Sorts Netflix accounts by type, plan, and country from cookies or account details
"""

import json
import re
import zipfile
import os
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Optional
from collections import defaultdict
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog


class AccountType(Enum):
    PREMIUM = "Premium"
    STANDARD = "Standard"
    BASIC = "Basic"
    UNKNOWN = "Unknown"


class Country(Enum):
    US = "United States"
    UK = "United Kingdom"
    IN = "India"
    CA = "Canada"
    AU = "Australia"
    JP = "Japan"
    BR = "Brazil"
    DE = "Germany"
    FR = "France"
    OTHER = "Other"


@dataclass
class NetflixAccount:
    """Represents a Netflix account with all relevant details"""
    email: str
    cookies: str
    account_type: AccountType = AccountType.UNKNOWN
    plan: str = "Unknown"
    country: Country = Country.OTHER
    screens: int = 1
    quality: str = "Unknown"
    status: str = "Active"
    raw_data: Dict = field(default_factory=dict)

    def to_dict(self) -> Dict:
        return {
            "email": self.email,
            "account_type": self.account_type.value,
            "plan": self.plan,
            "country": self.country.value,
            "screens": self.screens,
            "quality": self.quality,
            "status": self.status,
            "cookies": self.cookies[:50] + "..." if len(self.cookies) > 50 else self.cookies
        }


class NetflixAccountParser:
    """Parser for Netflix account cookies and details"""
    
    # Patterns to identify account type from cookies
    TYPE_PATTERNS = {
        AccountType.PREMIUM: [r'premium', r'4k', r'uhd', r'ultra'],
        AccountType.STANDARD: [r'standard', r'1080p', r'hd'],
        AccountType.BASIC: [r'basic', r'sd', r'480p']
    }
    
    # Country code mapping
    COUNTRY_MAP = {
        'us': Country.US,
        'usa': Country.US,
        'gb': Country.UK,
        'uk': Country.UK,
        'in': Country.IN,
        'india': Country.IN,
        'ca': Country.CA,
        'canada': Country.CA,
        'au': Country.AU,
        'australia': Country.AU,
        'jp': Country.JP,
        'japan': Country.JP,
        'br': Country.BR,
        'brazil': Country.BR,
        'de': Country.DE,
        'germany': Country.DE,
        'fr': Country.FR,
        'france': Country.FR,
        'za': Country.OTHER,
        'south africa': Country.OTHER,
        'sa': Country.OTHER
    }
    
    @staticmethod
    def parse_cookies(cookie_string: str, email: str = "") -> NetflixAccount:
        """Parse Netflix cookies and extract account information"""
        account = NetflixAccount(
            email=email or "unknown@example.com",
            cookies=cookie_string,
            raw_data={"cookie_string": cookie_string}
        )
        
        # Try to extract account type from cookies
        account.account_type = NetflixAccountParser._detect_account_type(cookie_string)
        
        # Try to extract country from cookies
        account.country = NetflixAccountParser._detect_country(cookie_string)
        
        # Extract plan information
        account.plan = NetflixAccountParser._detect_plan(cookie_string)
        
        # Extract quality
        account.quality = NetflixAccountParser._detect_quality(cookie_string)
        
        # Extract screens
        account.screens = NetflixAccountParser._detect_screens(cookie_string)
        
        return account
    
    @staticmethod
    def parse_txt_file(content: str) -> List[NetflixAccount]:
        """Parse TXT file with various formats and return list of accounts"""
        accounts = []
        
        # Check if content contains structured Netflix account format
        if 'NETFLIX PREMIUM ACCOUNT' in content or 'NETFLIX ACCOUNT' in content:
            structured_accounts = NetflixAccountParser.parse_structured_format(content)
            accounts.extend(structured_accounts)
            return accounts
        
        lines = content.strip().split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Try JSON format first
            if line.startswith('{') or line.startswith('['):
                try:
                    data = json.loads(line)
                    if isinstance(data, list):
                        for item in data:
                            accounts.append(NetflixAccountParser.parse_account_details(item))
                    else:
                        accounts.append(NetflixAccountParser.parse_account_details(data))
                    continue
                except json.JSONDecodeError:
                    pass
            
            # Try email:cookies format
            if ':' in line:
                parts = line.split(':', 1)
                if len(parts) == 2:
                    email, cookies = parts[0].strip(), parts[1].strip()
                    if email and cookies:
                        accounts.append(NetflixAccountParser.parse_cookies(cookies, email))
                        continue
            
            # Try pipe/space separated format: email|cookies or email cookies
            if '|' in line:
                parts = line.split('|', 1)
                if len(parts) == 2:
                    email, cookies = parts[0].strip(), parts[1].strip()
                    if email and cookies:
                        accounts.append(NetflixAccountParser.parse_cookies(cookies, email))
                        continue
            
            # Try comma separated: email,cookies
            if ',' in line:
                parts = line.split(',', 1)
                if len(parts) == 2:
                    email, cookies = parts[0].strip(), parts[1].strip()
                    if email and cookies:
                        accounts.append(NetflixAccountParser.parse_cookies(cookies, email))
                        continue
            
            # If nothing else works, treat as cookies only
            if len(line) > 10:  # Minimum reasonable cookie length
                accounts.append(NetflixAccountParser.parse_cookies(line))
        
        return accounts
    
    @staticmethod
    def parse_structured_format(content: str) -> List[NetflixAccount]:
        """Parse structured Netflix account format with detailed information"""
        accounts = []
        
        # Split by account separators (looking for NETFLIX header)
        account_blocks = re.split(r'=+.*NETFLIX.*ACCOUNT=+', content)
        
        for block in account_blocks:
            if not block.strip():
                continue
            
            account = NetflixAccountParser.parse_single_structured_account(block)
            if account:
                accounts.append(account)
        
        return accounts
    
    @staticmethod
    def parse_single_structured_account(block: str) -> NetflixAccount:
        """Parse a single structured account block"""
        account_data = {}
        
        # Extract information using regex patterns
        patterns = {
            'name': r'Name:\s*(.+)',
            'email': r'Email:\s*(.+)',
            'country': r'Country:\s*(.+)',
            'plan': r'Plan:\s*(.+)',
            'quality': r'Quality:\s*(.+)',
            'max_streams': r'Max Streams:\s*(\d+)',
            'extra_slots': r'Extra Slots:\s*(\d+)',
            'card_last4': r'Card Last 4:\s*(\d+)',
            'phone': r'Phone:\s*(.+)',
            'user_guid': r'User GUID:\s*(.+)',
            'member_since': r'Member Since:\s*(.+)',
            'next_billing': r'Next Billing:\s*(.+)'
        }
        
        for key, pattern in patterns.items():
            match = re.search(pattern, block, re.IGNORECASE)
            if match:
                account_data[key] = match.group(1).strip()
        
        # Extract cookies from Netscape format
        cookies = NetflixAccountParser.extract_netscape_cookies(block)
        
        if not account_data.get('email') and not cookies:
            return None
        
        # Create account
        email = account_data.get('email', 'unknown@example.com')
        account = NetflixAccount(
            email=email,
            cookies=cookies,
            raw_data=account_data
        )
        
        # Set account type from plan
        plan = account_data.get('plan', '').lower()
        if 'premium' in plan:
            account.account_type = AccountType.PREMIUM
        elif 'standard' in plan:
            account.account_type = AccountType.STANDARD
        elif 'basic' in plan:
            account.account_type = AccountType.BASIC
        
        # Set country - extract country code if present in parentheses
        country_str = account_data.get('country', '')
        # Extract country code from format like "South Africa (ZA)"
        country_match = re.search(r'\(([A-Z]{2})\)', country_str)
        if country_match:
            country_code = country_match.group(1).lower()
            account.country = NetflixAccountParser._parse_country(country_code)
            # Store the full country name in raw data
            account.raw_data['country_name'] = country_str
        else:
            # Try to parse country name directly
            account.country = NetflixAccountParser._parse_country(country_str.lower())
            if account.country == Country.OTHER:
                account.raw_data['country_name'] = country_str
        
        # Set plan
        account.plan = account_data.get('plan', 'Unknown')
        
        # Set quality
        account.quality = account_data.get('quality', 'Unknown')
        
        # Set screens
        try:
            account.screens = int(account_data.get('max_streams', 1))
        except (ValueError, TypeError):
            account.screens = 1
        
        # Store additional info in raw_data
        account.raw_data.update({
            'name': account_data.get('name', ''),
            'phone': account_data.get('phone', ''),
            'card_last4': account_data.get('card_last4', ''),
            'user_guid': account_data.get('user_guid', ''),
            'member_since': account_data.get('member_since', ''),
            'next_billing': account_data.get('next_billing', '')
        })
        
        return account
    
    @staticmethod
    def extract_netscape_cookies(block: str) -> str:
        """Extract cookies from Netscape cookie format"""
        cookies = []
        
        # Find the cookie section
        cookie_section_match = re.search(r'RAW COOKIE\s*-+\s*(.+?)(?:=-+|$)', block, re.DOTALL | re.IGNORECASE)
        if not cookie_section_match:
            # Try alternative pattern
            cookie_section_match = re.search(r'RAW COOKIE\s*-+\s*([\s\S]+?)(?:=-+|https?://|$)', block, re.IGNORECASE)
        
        if cookie_section_match:
            cookie_lines = cookie_section_match.group(1).strip().split('\n')
            
            for line in cookie_lines:
                line = line.strip()
                # Skip comments and empty lines
                if line.startswith('#') or not line:
                    continue
                
                # Parse Netscape cookie format
                parts = line.split('\t')
                if len(parts) >= 7:
                    # Format: domain, flag, path, secure, expiration, name, value
                    cookie_str = f"{parts[5]}={parts[6]}"
                    cookies.append(cookie_str)
                elif '=' in line:
                    # Fallback for simple cookie format
                    cookies.append(line)
        
        return '; '.join(cookies) if cookies else ''
    
    @staticmethod
    def parse_account_details(details: Dict) -> NetflixAccount:
        """Parse account details from dictionary"""
        account = NetflixAccount(
            email=details.get('email', 'unknown@example.com'),
            cookies=details.get('cookies', ''),
            raw_data=details
        )
        
        # Direct mapping if available
        if 'account_type' in details:
            account.account_type = NetflixAccountParser._parse_account_type(details['account_type'])
        
        if 'country' in details:
            account.country = NetflixAccountParser._parse_country(details['country'])
        
        account.plan = details.get('plan', 'Unknown')
        account.screens = details.get('screens', 1)
        account.quality = details.get('quality', 'Unknown')
        account.status = details.get('status', 'Active')
        
        return account
    
    @staticmethod
    def _detect_account_type(text: str) -> AccountType:
        """Detect account type from text"""
        text_lower = text.lower()
        
        for acc_type, patterns in NetflixAccountParser.TYPE_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, text_lower):
                    return acc_type
        
        return AccountType.UNKNOWN
    
    @staticmethod
    def _detect_country(text: str) -> Country:
        """Detect country from text"""
        text_lower = text.lower()
        
        for code, country in NetflixAccountParser.COUNTRY_MAP.items():
            if code in text_lower:
                return country
        
        return Country.OTHER
    
    @staticmethod
    def _detect_plan(text: str) -> str:
        """Detect plan from text"""
        if 'premium' in text.lower():
            return "Premium Plan"
        elif 'standard' in text.lower():
            return "Standard Plan"
        elif 'basic' in text.lower():
            return "Basic Plan"
        return "Unknown Plan"
    
    @staticmethod
    def _detect_quality(text: str) -> str:
        """Detect video quality from text"""
        text_lower = text.lower()
        if '4k' in text_lower or 'uhd' in text_lower or 'ultra' in text_lower:
            return "4K Ultra HD"
        elif '1080' in text_lower or 'hd' in text_lower:
            return "1080p HD"
        elif '720' in text_lower:
            return "720p HD"
        elif '480' in text_lower or 'sd' in text_lower:
            return "480p SD"
        return "Unknown"
    
    @staticmethod
    def _detect_screens(text: str) -> int:
        """Detect number of screens from text"""
        # Look for patterns like "4 screens", "2 screen", etc.
        match = re.search(r'(\d+)\s*screens?', text.lower())
        if match:
            return int(match.group(1))
        
        # Default based on account type
        if 'premium' in text.lower():
            return 4
        elif 'standard' in text.lower():
            return 2
        elif 'basic' in text.lower():
            return 1
        
        return 1
    
    @staticmethod
    def _parse_account_type(type_str: str) -> AccountType:
        """Parse account type from string"""
        type_lower = type_str.lower()
        if 'premium' in type_lower:
            return AccountType.PREMIUM
        elif 'standard' in type_lower:
            return AccountType.STANDARD
        elif 'basic' in type_lower:
            return AccountType.BASIC
        return AccountType.UNKNOWN
    
    @staticmethod
    def _parse_country(country_str: str) -> Country:
        """Parse country from string"""
        country_lower = country_str.lower().strip()
        
        # First try exact match
        if country_lower in NetflixAccountParser.COUNTRY_MAP:
            return NetflixAccountParser.COUNTRY_MAP[country_lower]
        
        # Try exact code match (for 2-letter codes)
        if len(country_lower) == 2 and country_lower in NetflixAccountParser.COUNTRY_MAP:
            return NetflixAccountParser.COUNTRY_MAP[country_lower]
        
        return Country.OTHER


class NetflixAccountSorter:
    """Sorts Netflix accounts by various criteria"""
    
    def __init__(self):
        self.accounts: List[NetflixAccount] = []
    
    def add_account(self, account: NetflixAccount):
        """Add an account to the sorter"""
        self.accounts.append(account)
    
    def add_accounts_from_cookies(self, cookies_list: List[tuple]):
        """Add multiple accounts from cookie strings"""
        for email, cookies in cookies_list:
            account = NetflixAccountParser.parse_cookies(cookies, email)
            self.add_account(account)
    
    def add_accounts_from_details(self, details_list: List[Dict]):
        """Add multiple accounts from detail dictionaries"""
        for details in details_list:
            account = NetflixAccountParser.parse_account_details(details)
            self.add_account(account)
    
    def sort_by_type(self) -> Dict[AccountType, List[NetflixAccount]]:
        """Sort accounts by type"""
        sorted_accounts = defaultdict(list)
        for account in self.accounts:
            sorted_accounts[account.account_type].append(account)
        return dict(sorted_accounts)
    
    def sort_by_country(self) -> Dict[Country, List[NetflixAccount]]:
        """Sort accounts by country"""
        sorted_accounts = defaultdict(list)
        for account in self.accounts:
            sorted_accounts[account.country].append(account)
        return dict(sorted_accounts)
    
    def sort_by_plan(self) -> Dict[str, List[NetflixAccount]]:
        """Sort accounts by plan"""
        sorted_accounts = defaultdict(list)
        for account in self.accounts:
            sorted_accounts[account.plan].append(account)
        return dict(sorted_accounts)
    
    def sort_by_quality(self) -> Dict[str, List[NetflixAccount]]:
        """Sort accounts by quality"""
        sorted_accounts = defaultdict(list)
        for account in self.accounts:
            sorted_accounts[account.quality].append(account)
        return dict(sorted_accounts)
    
    def sort_by_type_premium(self) -> List[NetflixAccount]:
        """Quick sort to get only Premium accounts"""
        return [acc for acc in self.accounts if acc.account_type == AccountType.PREMIUM]
    
    def sort_by_quality_uhd(self) -> List[NetflixAccount]:
        """Quick sort to get only UHD/4K accounts"""
        return [acc for acc in self.accounts if 'uhd' in acc.quality.lower() or '4k' in acc.quality.lower()]
    
    def sort_by_quality_hd(self) -> List[NetflixAccount]:
        """Quick sort to get only HD accounts"""
        return [acc for acc in self.accounts if 'hd' in acc.quality.lower() and 'uhd' not in acc.quality.lower() and '4k' not in acc.quality.lower()]
    
    def sort_combined(self, primary='type', secondary='country') -> Dict:
        """Sort accounts by combined criteria"""
        if primary == 'type':
            primary_sorted = self.sort_by_type()
            result = {}
            for acc_type, accounts in primary_sorted.items():
                secondary_sorted = defaultdict(list)
                for account in accounts:
                    if secondary == 'country':
                        secondary_sorted[account.country].append(account)
                    elif secondary == 'plan':
                        secondary_sorted[account.plan].append(account)
                result[acc_type] = dict(secondary_sorted)
            return result
        return {}
    
    def get_statistics(self) -> Dict:
        """Get statistics about the accounts"""
        stats = {
            "total": len(self.accounts),
            "by_type": {},
            "by_country": {},
            "by_plan": {}
        }
        
        for account in self.accounts:
            # Count by type
            type_name = account.account_type.value
            stats["by_type"][type_name] = stats["by_type"].get(type_name, 0) + 1
            
            # Count by country
            country_name = account.country.value
            stats["by_country"][country_name] = stats["by_country"].get(country_name, 0) + 1
            
            # Count by plan
            stats["by_plan"][account.plan] = stats["by_plan"].get(account.plan, 0) + 1
        
        return stats


class NetflixSorterGUI:
    """GUI for Netflix Account Sorter"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Netflix Account Sorter")
        self.root.geometry("1000x700")
        
        self.sorter = NetflixAccountSorter()
        
        self.create_widgets()
    
    def create_widgets(self):
        """Create GUI widgets"""
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(1, weight=1)
        
        # Input section
        input_frame = ttk.LabelFrame(main_frame, text="Input Accounts", padding="10")
        input_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Input text area
        ttk.Label(input_frame, text="Enter account details (JSON or Email:Cookies format):").grid(row=0, column=0, sticky=tk.W)
        
        self.input_text = scrolledtext.ScrolledText(input_frame, height=10, width=80)
        self.input_text.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(5, 10))
        
        # Buttons
        button_frame = ttk.Frame(input_frame)
        button_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E))
        
        ttk.Button(button_frame, text="Parse & Add", command=self.parse_input).grid(row=0, column=0, padx=(0, 5))
        ttk.Button(button_frame, text="Load from File", command=self.load_from_file).grid(row=0, column=1, padx=5)
        ttk.Button(button_frame, text="Load from ZIP", command=self.load_from_zip).grid(row=0, column=2, padx=5)
        ttk.Button(button_frame, text="Clear Input", command=self.clear_input).grid(row=0, column=3, padx=5)
        ttk.Button(button_frame, text="Clear All", command=self.clear_all).grid(row=0, column=4, padx=5)
        
        # Sorting options
        sort_frame = ttk.LabelFrame(main_frame, text="Sort Options", padding="10")
        sort_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 5))
        
        ttk.Label(sort_frame, text="Sort By:").grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        
        self.sort_var = tk.StringVar(value="type")
        ttk.Radiobutton(sort_frame, text="Account Type", variable=self.sort_var, value="type").grid(row=1, column=0, sticky=tk.W)
        ttk.Radiobutton(sort_frame, text="Country", variable=self.sort_var, value="country").grid(row=2, column=0, sticky=tk.W)
        ttk.Radiobutton(sort_frame, text="Plan", variable=self.sort_var, value="plan").grid(row=3, column=0, sticky=tk.W)
        ttk.Radiobutton(sort_frame, text="Quality", variable=self.sort_var, value="quality").grid(row=4, column=0, sticky=tk.W)
        ttk.Radiobutton(sort_frame, text="Type + Country", variable=self.sort_var, value="combined_type_country").grid(row=5, column=0, sticky=tk.W)
        
        ttk.Button(sort_frame, text="Sort Accounts", command=self.sort_accounts).grid(row=6, column=0, pady=(10, 0), sticky=tk.W)
        ttk.Button(sort_frame, text="Show Statistics", command=self.show_statistics).grid(row=7, column=0, pady=(5, 0), sticky=tk.W)
        ttk.Button(sort_frame, text="Export Results", command=self.export_results).grid(row=8, column=0, pady=(5, 0), sticky=tk.W)
        
        # Quick sort buttons
        ttk.Separator(sort_frame, orient='horizontal').grid(row=9, column=0, sticky=(tk.W, tk.E), pady=(15, 10))
        ttk.Label(sort_frame, text="Quick Sort:").grid(row=10, column=0, sticky=tk.W, pady=(0, 5))
        
        ttk.Button(sort_frame, text="👑 Premium Only", command=self.sort_premium).grid(row=11, column=0, pady=(0, 5), sticky=tk.W)
        ttk.Button(sort_frame, text="🎥 UHD/4K Only", command=self.sort_uhd).grid(row=12, column=0, pady=(0, 5), sticky=tk.W)
        ttk.Button(sort_frame, text="📺 HD Only", command=self.sort_hd).grid(row=13, column=0, pady=(0, 5), sticky=tk.W)
        
        # Results section
        results_frame = ttk.LabelFrame(main_frame, text="Results", padding="10")
        results_frame.grid(row=1, column=1, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.results_text = scrolledtext.ScrolledText(results_frame, height=20, width=60)
        self.results_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        results_frame.columnconfigure(0, weight=1)
        results_frame.rowconfigure(0, weight=1)
        
        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief=tk.SUNKEN)
        status_bar.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(10, 0))
    
    def parse_input(self):
        """Parse input and add accounts"""
        input_data = self.input_text.get("1.0", tk.END).strip()
        
        if not input_data:
            messagebox.showwarning("Warning", "Please enter account details")
            return
        
        try:
            # Try JSON format first
            if input_data.startswith('[') or input_data.startswith('{'):
                data = json.loads(input_data)
                if isinstance(data, list):
                    self.sorter.add_accounts_from_details(data)
                else:
                    self.sorter.add_accounts_from_details([data])
            else:
                # Try enhanced TXT parsing
                accounts = NetflixAccountParser.parse_txt_file(input_data)
                for account in accounts:
                    self.sorter.add_account(account)
                
                if not accounts:
                    # Fallback to email:cookies format
                    lines = input_data.split('\n')
                    cookies_list = []
                    for line in lines:
                        if ':' in line:
                            parts = line.split(':', 1)
                            if len(parts) == 2:
                                email, cookies = parts[0].strip(), parts[1].strip()
                                cookies_list.append((email, cookies))
                    
                    if cookies_list:
                        self.sorter.add_accounts_from_cookies(cookies_list)
                    else:
                        # Treat entire input as cookies
                        self.sorter.add_accounts_from_cookies([("", input_data)])
            
            self.status_var.set(f"Added accounts. Total: {len(self.sorter.accounts)}")
            messagebox.showinfo("Success", f"Accounts parsed successfully! Total: {len(self.sorter.accounts)}")
            
        except json.JSONDecodeError:
            # If not JSON, try enhanced TXT parsing
            accounts = NetflixAccountParser.parse_txt_file(input_data)
            for account in accounts:
                self.sorter.add_account(account)
            
            if accounts:
                self.status_var.set(f"Added accounts. Total: {len(self.sorter.accounts)}")
                messagebox.showinfo("Success", f"Accounts parsed successfully! Total: {len(self.sorter.accounts)}")
            else:
                messagebox.showerror("Error", "Could not parse input. Please use JSON, TXT, or Email:Cookies format")
    
    def load_from_file(self):
        """Load accounts from file"""
        file_path = filedialog.askopenfilename(
            title="Select Account File",
            filetypes=[("JSON files", "*.json"), ("Text files", "*.txt"), ("ZIP files", "*.zip"), ("All files", "*.*")]
        )
        
        if file_path:
            try:
                if file_path.endswith('.zip'):
                    self.load_zip_file(file_path)
                else:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                    self.input_text.delete("1.0", tk.END)
                    self.input_text.insert("1.0", content)
                    self.status_var.set(f"Loaded file: {file_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load file: {str(e)}")
    
    def load_from_zip(self):
        """Load accounts from ZIP file"""
        file_path = filedialog.askopenfilename(
            title="Select ZIP File",
            filetypes=[("ZIP files", "*.zip"), ("All files", "*.*")]
        )
        
        if file_path:
            self.load_zip_file(file_path)
    
    def load_zip_file(self, file_path):
        """Process ZIP file and extract accounts"""
        try:
            accounts_added = 0
            
            with zipfile.ZipFile(file_path, 'r') as zip_ref:
                file_list = zip_ref.namelist()
                
                for file_name in file_list:
                    if file_name.endswith('.json') or file_name.endswith('.txt'):
                        try:
                            with zip_ref.open(file_name) as file:
                                content = file.read().decode('utf-8')
                            
                            # Parse based on file type
                            if file_name.endswith('.json'):
                                try:
                                    data = json.loads(content)
                                    if isinstance(data, list):
                                        self.sorter.add_accounts_from_details(data)
                                        accounts_added += len(data)
                                    else:
                                        self.sorter.add_accounts_from_details([data])
                                        accounts_added += 1
                                except json.JSONDecodeError:
                                    # Try as TXT if JSON fails
                                    accounts = NetflixAccountParser.parse_txt_file(content)
                                    for account in accounts:
                                        self.sorter.add_account(account)
                                    accounts_added += len(accounts)
                            else:
                                # TXT file
                                accounts = NetflixAccountParser.parse_txt_file(content)
                                for account in accounts:
                                    self.sorter.add_account(account)
                                accounts_added += len(accounts)
                        
                        except Exception as e:
                            print(f"Error processing {file_name}: {str(e)}")
                            continue
            
            if accounts_added > 0:
                self.status_var.set(f"Loaded {accounts_added} accounts from ZIP: {os.path.basename(file_path)}")
                messagebox.showinfo("Success", f"Successfully loaded {accounts_added} accounts from ZIP file!")
            else:
                messagebox.showwarning("Warning", "No accounts found in ZIP file")
        
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load ZIP file: {str(e)}")
    
    def clear_input(self):
        """Clear input field"""
        self.input_text.delete("1.0", tk.END)
        self.status_var.set("Input cleared")
    
    def clear_all(self):
        """Clear all accounts"""
        self.sorter = NetflixAccountSorter()
        self.results_text.delete("1.0", tk.END)
        self.status_var.set("All accounts cleared")
    
    def sort_accounts(self):
        """Sort and display accounts"""
        if not self.sorter.accounts:
            messagebox.showwarning("Warning", "No accounts to sort")
            return
        
        sort_by = self.sort_var.get()
        self.results_text.delete("1.0", tk.END)
        
        if sort_by == "type":
            sorted_accounts = self.sorter.sort_by_type()
            self.display_sorted_by_type(sorted_accounts)
        elif sort_by == "country":
            sorted_accounts = self.sorter.sort_by_country()
            self.display_sorted_by_country(sorted_accounts)
        elif sort_by == "plan":
            sorted_accounts = self.sorter.sort_by_plan()
            self.display_sorted_by_plan(sorted_accounts)
        elif sort_by == "quality":
            sorted_accounts = self.sorter.sort_by_quality()
            self.display_sorted_by_quality(sorted_accounts)
        elif sort_by == "combined_type_country":
            sorted_accounts = self.sorter.sort_combined('type', 'country')
            self.display_combined_sort(sorted_accounts)
        
        self.status_var.set(f"Sorted {len(self.sorter.accounts)} accounts by {sort_by}")
    
    def sort_premium(self):
        """Quick sort for Premium accounts only"""
        if not self.sorter.accounts:
            messagebox.showwarning("Warning", "No accounts to sort")
            return
        
        premium_accounts = self.sorter.sort_by_type_premium()
        self.results_text.delete("1.0", tk.END)
        
        self.results_text.insert(tk.END, f"\n{'='*60}\n")
        self.results_text.insert(tk.END, f"👑 Premium Accounts Only ({len(premium_accounts)} accounts)\n")
        self.results_text.insert(tk.END, f"{'='*60}\n")
        
        for i, account in enumerate(premium_accounts, 1):
            self.results_text.insert(tk.END, f"\n{i}. Email: {account.email}\n")
            self.results_text.insert(tk.END, f"   Plan: {account.plan}\n")
            self.results_text.insert(tk.END, f"   Country: {account.country.value}\n")
            self.results_text.insert(tk.END, f"   Quality: {account.quality}\n")
            self.results_text.insert(tk.END, f"   Screens: {account.screens}\n")
        
        self.status_var.set(f"Found {len(premium_accounts)} Premium accounts")
    
    def sort_uhd(self):
        """Quick sort for UHD/4K accounts only"""
        if not self.sorter.accounts:
            messagebox.showwarning("Warning", "No accounts to sort")
            return
        
        uhd_accounts = self.sorter.sort_by_quality_uhd()
        self.results_text.delete("1.0", tk.END)
        
        self.results_text.insert(tk.END, f"\n{'='*60}\n")
        self.results_text.insert(tk.END, f"🎥 UHD/4K Accounts Only ({len(uhd_accounts)} accounts)\n")
        self.results_text.insert(tk.END, f"{'='*60}\n")
        
        for i, account in enumerate(uhd_accounts, 1):
            self.results_text.insert(tk.END, f"\n{i}. Email: {account.email}\n")
            self.results_text.insert(tk.END, f"   Type: {account.account_type.value}\n")
            self.results_text.insert(tk.END, f"   Plan: {account.plan}\n")
            self.results_text.insert(tk.END, f"   Country: {account.country.value}\n")
            self.results_text.insert(tk.END, f"   Quality: {account.quality}\n")
            self.results_text.insert(tk.END, f"   Screens: {account.screens}\n")
        
        self.status_var.set(f"Found {len(uhd_accounts)} UHD/4K accounts")
    
    def sort_hd(self):
        """Quick sort for HD accounts only"""
        if not self.sorter.accounts:
            messagebox.showwarning("Warning", "No accounts to sort")
            return
        
        hd_accounts = self.sorter.sort_by_quality_hd()
        self.results_text.delete("1.0", tk.END)
        
        self.results_text.insert(tk.END, f"\n{'='*60}\n")
        self.results_text.insert(tk.END, f"📺 HD Accounts Only ({len(hd_accounts)} accounts)\n")
        self.results_text.insert(tk.END, f"{'='*60}\n")
        
        for i, account in enumerate(hd_accounts, 1):
            self.results_text.insert(tk.END, f"\n{i}. Email: {account.email}\n")
            self.results_text.insert(tk.END, f"   Type: {account.account_type.value}\n")
            self.results_text.insert(tk.END, f"   Plan: {account.plan}\n")
            self.results_text.insert(tk.END, f"   Country: {account.country.value}\n")
            self.results_text.insert(tk.END, f"   Quality: {account.quality}\n")
            self.results_text.insert(tk.END, f"   Screens: {account.screens}\n")
        
        self.status_var.set(f"Found {len(hd_accounts)} HD accounts")
    
    def display_sorted_by_type(self, sorted_accounts):
        """Display accounts sorted by type"""
        for acc_type, accounts in sorted_accounts.items():
            self.results_text.insert(tk.END, f"\n{'='*60}\n")
            self.results_text.insert(tk.END, f"Account Type: {acc_type.value} ({len(accounts)} accounts)\n")
            self.results_text.insert(tk.END, f"{'='*60}\n")
            
            for i, account in enumerate(accounts, 1):
                self.results_text.insert(tk.END, f"\n{i}. Email: {account.email}\n")
                self.results_text.insert(tk.END, f"   Plan: {account.plan}\n")
                self.results_text.insert(tk.END, f"   Country: {account.country.value}\n")
                self.results_text.insert(tk.END, f"   Screens: {account.screens}\n")
                self.results_text.insert(tk.END, f"   Quality: {account.quality}\n")
                self.results_text.insert(tk.END, f"   Status: {account.status}\n")
    
    def display_sorted_by_country(self, sorted_accounts):
        """Display accounts sorted by country"""
        for country, accounts in sorted_accounts.items():
            self.results_text.insert(tk.END, f"\n{'='*60}\n")
            self.results_text.insert(tk.END, f"Country: {country.value} ({len(accounts)} accounts)\n")
            self.results_text.insert(tk.END, f"{'='*60}\n")
            
            for i, account in enumerate(accounts, 1):
                self.results_text.insert(tk.END, f"\n{i}. Email: {account.email}\n")
                self.results_text.insert(tk.END, f"   Type: {account.account_type.value}\n")
                self.results_text.insert(tk.END, f"   Plan: {account.plan}\n")
                self.results_text.insert(tk.END, f"   Screens: {account.screens}\n")
                self.results_text.insert(tk.END, f"   Quality: {account.quality}\n")
    
    def display_sorted_by_plan(self, sorted_accounts):
        """Display accounts sorted by plan"""
        for plan, accounts in sorted_accounts.items():
            self.results_text.insert(tk.END, f"\n{'='*60}\n")
            self.results_text.insert(tk.END, f"Plan: {plan} ({len(accounts)} accounts)\n")
            self.results_text.insert(tk.END, f"{'='*60}\n")
            
            for i, account in enumerate(accounts, 1):
                self.results_text.insert(tk.END, f"\n{i}. Email: {account.email}\n")
                self.results_text.insert(tk.END, f"   Type: {account.account_type.value}\n")
                self.results_text.insert(tk.END, f"   Country: {account.country.value}\n")
                self.results_text.insert(tk.END, f"   Screens: {account.screens}\n")
                self.results_text.insert(tk.END, f"   Quality: {account.quality}\n")
    
    def display_sorted_by_quality(self, sorted_accounts):
        """Display accounts sorted by quality"""
        for quality, accounts in sorted_accounts.items():
            self.results_text.insert(tk.END, f"\n{'='*60}\n")
            self.results_text.insert(tk.END, f"Quality: {quality} ({len(accounts)} accounts)\n")
            self.results_text.insert(tk.END, f"{'='*60}\n")
            
            for i, account in enumerate(accounts, 1):
                self.results_text.insert(tk.END, f"\n{i}. Email: {account.email}\n")
                self.results_text.insert(tk.END, f"   Type: {account.account_type.value}\n")
                self.results_text.insert(tk.END, f"   Plan: {account.plan}\n")
                self.results_text.insert(tk.END, f"   Country: {account.country.value}\n")
                self.results_text.insert(tk.END, f"   Screens: {account.screens}\n")
                self.results_text.insert(tk.END, f"   Quality: {account.quality}\n")
    
    def display_combined_sort(self, sorted_accounts):
        """Display accounts with combined sorting"""
        for acc_type, country_accounts in sorted_accounts.items():
            self.results_text.insert(tk.END, f"\n{'='*60}\n")
            self.results_text.insert(tk.END, f"Account Type: {acc_type.value}\n")
            self.results_text.insert(tk.END, f"{'='*60}\n")
            
            for country, accounts in country_accounts.items():
                self.results_text.insert(tk.END, f"\n  Country: {country.value} ({len(accounts)} accounts)\n")
                for i, account in enumerate(accounts, 1):
                    self.results_text.insert(tk.END, f"    {i}. {account.email} - {account.plan}\n")
    
    def show_statistics(self):
        """Display account statistics"""
        if not self.sorter.accounts:
            messagebox.showwarning("Warning", "No accounts to analyze")
            return
        
        stats = self.sorter.get_statistics()
        
        self.results_text.delete("1.0", tk.END)
        self.results_text.insert(tk.END, f"\n{'='*60}\n")
        self.results_text.insert(tk.END, f"ACCOUNT STATISTICS\n")
        self.results_text.insert(tk.END, f"{'='*60}\n")
        self.results_text.insert(tk.END, f"\nTotal Accounts: {stats['total']}\n")
        
        self.results_text.insert(tk.END, f"\n--- By Account Type ---\n")
        for acc_type, count in stats['by_type'].items():
            self.results_text.insert(tk.END, f"{acc_type}: {count}\n")
        
        self.results_text.insert(tk.END, f"\n--- By Country ---\n")
        for country, count in stats['by_country'].items():
            self.results_text.insert(tk.END, f"{country}: {count}\n")
        
        self.results_text.insert(tk.END, f"\n--- By Plan ---\n")
        for plan, count in stats['by_plan'].items():
            self.results_text.insert(tk.END, f"{plan}: {count}\n")
        
        self.status_var.set("Statistics displayed")
    
    def export_results(self):
        """Export results to file"""
        if not self.sorter.accounts:
            messagebox.showwarning("Warning", "No accounts to export")
            return
        
        # Create export format selection dialog
        export_window = tk.Toplevel(self.root)
        export_window.title("Export Options")
        export_window.geometry("400x300")
        export_window.transient(self.root)
        export_window.grab_set()
        
        ttk.Label(export_window, text="Select Export Format:", font=('Arial', 12, 'bold')).pack(pady=10)
        
        format_var = tk.StringVar(value="json")
        
        formats = [
            ("JSON Format", "json", "Export as JSON with all sorting data"),
            ("TXT Format (email:cookies)", "txt_colon", "Export as TXT with colon separator"),
            ("TXT Format (email|cookies)", "txt_pipe", "Export as TXT with pipe separator"),
            ("TXT Format (email,cookies)", "txt_comma", "Export as TXT with comma separator"),
            ("ZIP Archive", "zip", "Export as ZIP with JSON and TXT files")
        ]
        
        for text, value, description in formats:
            frame = ttk.Frame(export_window)
            frame.pack(fill=tk.X, padx=20, pady=5)
            ttk.Radiobutton(frame, text=text, variable=format_var, value=value).pack(anchor=tk.W)
            ttk.Label(frame, text=description, font=('Arial', 8), foreground='gray').pack(anchor=tk.W, padx=20)
        
        def do_export():
            selected_format = format_var.get()
            export_window.destroy()
            self.perform_export(selected_format)
        
        button_frame = ttk.Frame(export_window)
        button_frame.pack(pady=20)
        ttk.Button(button_frame, text="Export", command=do_export).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Cancel", command=export_window.destroy).pack(side=tk.LEFT, padx=5)
    
    def perform_export(self, export_format):
        """Perform the export based on selected format"""
        if export_format == "json":
            self.export_json()
        elif export_format.startswith("txt"):
            separator = "_" + export_format.split("_")[1]
            self.export_txt(separator)
        elif export_format == "zip":
            self.export_zip()
    
    def export_json(self):
        """Export results as JSON"""
        file_path = filedialog.asksaveasfilename(
            title="Save JSON Results",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json")]
        )
        
        if file_path:
            try:
                export_data = {
                    "statistics": self.sorter.get_statistics(),
                    "accounts": [account.to_dict() for account in self.sorter.accounts],
                    "sorted_by_type": {k.value: [a.to_dict() for a in v] for k, v in self.sorter.sort_by_type().items()},
                    "sorted_by_country": {k.value: [a.to_dict() for a in v] for k, v in self.sorter.sort_by_country().items()},
                    "sorted_by_plan": {k: [a.to_dict() for a in v] for k, v in self.sorter.sort_by_plan().items()}
                }
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(export_data, f, indent=2, ensure_ascii=False)
                
                self.status_var.set(f"Results exported to {file_path}")
                messagebox.showinfo("Success", f"Results exported successfully as JSON!")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export: {str(e)}")
    
    def export_txt(self, separator="colon"):
        """Export results as TXT with specified separator"""
        file_path = filedialog.asksaveasfilename(
            title="Save TXT Results",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt")]
        )
        
        if file_path:
            try:
                sep = ":" if separator == "colon" else "|" if separator == "pipe" else ","
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    # Write header
                    f.write(f"# Netflix Accounts Export\n")
                    f.write(f"# Total Accounts: {len(self.sorter.accounts)}\n")
                    f.write(f"# Separator: {sep}\n\n")
                    
                    # Write accounts
                    for account in self.sorter.accounts:
                        f.write(f"{account.email}{sep}{account.cookies}\n")
                
                self.status_var.set(f"Results exported to {file_path}")
                messagebox.showinfo("Success", f"Results exported successfully as TXT!")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export: {str(e)}")
    
    def export_zip(self):
        """Export results as ZIP archive with multiple formats"""
        file_path = filedialog.asksaveasfilename(
            title="Save ZIP Archive",
            defaultextension=".zip",
            filetypes=[("ZIP files", "*.zip")]
        )
        
        if file_path:
            try:
                import tempfile
                
                with zipfile.ZipFile(file_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                    # Create temporary files and add to ZIP
                    
                    # Add JSON export
                    json_data = {
                        "statistics": self.sorter.get_statistics(),
                        "accounts": [account.to_dict() for account in self.sorter.accounts],
                        "sorted_by_type": {k.value: [a.to_dict() for a in v] for k, v in self.sorter.sort_by_type().items()},
                        "sorted_by_country": {k.value: [a.to_dict() for a in v] for k, v in self.sorter.sort_by_country().items()},
                        "sorted_by_plan": {k: [a.to_dict() for a in v] for k, v in self.sorter.sort_by_plan().items()}
                    }
                    zipf.writestr("accounts.json", json.dumps(json_data, indent=2, ensure_ascii=False))
                    
                    # Add TXT files with different separators
                    for sep_name, sep_char in [("colon", ":"), ("pipe", "|"), ("comma", ",")]:
                        txt_content = f"# Netflix Accounts Export\n"
                        txt_content += f"# Total Accounts: {len(self.sorter.accounts)}\n"
                        txt_content += f"# Separator: {sep_char}\n\n"
                        
                        for account in self.sorter.accounts:
                            txt_content += f"{account.email}{sep_char}{account.cookies}\n"
                        
                        zipf.writestr(f"accounts_{sep_name}.txt", txt_content)
                    
                    # Add sorted TXT files
                    sorted_by_type = self.sorter.sort_by_type()
                    for acc_type, accounts in sorted_by_type.items():
                        type_content = f"# {acc_type.value} Accounts\n"
                        type_content += f"# Count: {len(accounts)}\n\n"
                        for account in accounts:
                            type_content += f"{account.email}:{account.cookies}\n"
                        zipf.writestr(f"sorted_{acc_type.value.lower()}.txt", type_content)
                    
                    # Add statistics file
                    stats = self.sorter.get_statistics()
                    stats_content = "# Account Statistics\n\n"
                    stats_content += f"Total Accounts: {stats['total']}\n\n"
                    stats_content += "--- By Account Type ---\n"
                    for acc_type, count in stats['by_type'].items():
                        stats_content += f"{acc_type}: {count}\n"
                    stats_content += "\n--- By Country ---\n"
                    for country, count in stats['by_country'].items():
                        stats_content += f"{country}: {count}\n"
                    stats_content += "\n--- By Plan ---\n"
                    for plan, count in stats['by_plan'].items():
                        stats_content += f"{plan}: {count}\n"
                    zipf.writestr("statistics.txt", stats_content)
                
                self.status_var.set(f"Results exported to {file_path}")
                messagebox.showinfo("Success", f"Results exported successfully as ZIP archive!")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export: {str(e)}")


def main():
    """Main entry point"""
    root = tk.Tk()
    app = NetflixSorterGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
