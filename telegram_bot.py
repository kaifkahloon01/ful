"""
Netflix Account Sorter Telegram Bot
Telegram bot interface for sorting Netflix accounts by type, plan, and country
"""

import json
import os
import tempfile
import zipfile
from typing import Dict, List
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, Document
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
from netflix_sorter import NetflixAccount, NetflixAccountParser, NetflixAccountSorter, AccountType, Country


def escape_markdown(text: str) -> str:
    """Escape special characters for Telegram MarkdownV2"""
    special_chars = '_*[]()~`>#+-=|{}.!'
    for char in special_chars:
        text = text.replace(char, f'\\{char}')
    return text


class NetflixTelegramBot:
    """Telegram bot for Netflix Account Sorter"""
    
    def __init__(self, bot_token: str):
        self.bot_token = bot_token
        self.user_sorters: Dict[int, NetflixAccountSorter] = {}  # User-specific sorters
        
    def get_sorter(self, user_id: int) -> NetflixAccountSorter:
        """Get or create sorter for specific user"""
        if user_id not in self.user_sorters:
            self.user_sorters[user_id] = NetflixAccountSorter()
        return self.user_sorters[user_id]
    
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        user_id = update.effective_user.id
        sorter = self.get_sorter(user_id)
        
        welcome_message = f"""
🎬 Netflix Account Sorter Bot

Welcome! I can help you sort Netflix accounts by type, plan, and country.

📊 Current Accounts: {len(sorter.accounts)}

Use the buttons below to navigate the menu.
        """
        
        keyboard = self.get_main_menu_keyboard()
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(welcome_message, reply_markup=reply_markup)
    
    def get_main_menu_keyboard(self):
        """Get main menu keyboard"""
        keyboard = [
            [
                InlineKeyboardButton("➕ Add Accounts", callback_data='menu_add'),
                InlineKeyboardButton("📊 Sort Accounts", callback_data='menu_sort')
            ],
            [
                InlineKeyboardButton("📈 Statistics", callback_data='menu_stats'),
                InlineKeyboardButton("📤 Export", callback_data='menu_export')
            ],
            [
                InlineKeyboardButton("🗑️ Clear All", callback_data='menu_clear'),
                InlineKeyboardButton("❓ Help", callback_data='menu_help')
            ],
            [InlineKeyboardButton("🔄 Refresh Menu", callback_data='menu_refresh')]
        ]
        return keyboard
    
    def get_sort_menu_keyboard(self):
        """Get sort menu keyboard"""
        keyboard = [
            [
                InlineKeyboardButton("📊 By Type", callback_data='sort_type'),
                InlineKeyboardButton("🌍 By Country", callback_data='sort_country')
            ],
            [
                InlineKeyboardButton("📋 By Plan", callback_data='sort_plan'),
                InlineKeyboardButton("🎥 By Quality", callback_data='sort_quality')
            ],
            [
                InlineKeyboardButton("🔀 Type + Country", callback_data='sort_combined')
            ],
            [
                InlineKeyboardButton("👑 Premium Only", callback_data='sort_premium'),
                InlineKeyboardButton("🎥 UHD/4K Only", callback_data='sort_uhd')
            ],
            [
                InlineKeyboardButton("📺 HD Only", callback_data='sort_hd')
            ],
            [InlineKeyboardButton("⬅️ Back to Main Menu", callback_data='menu_main')]
        ]
        return keyboard
    
    def get_export_menu_keyboard(self):
        """Get export menu keyboard"""
        keyboard = [
            [
                InlineKeyboardButton("📄 JSON Format", callback_data='export_json'),
                InlineKeyboardButton("📝 TXT (colon)", callback_data='export_txt_colon')
            ],
            [
                InlineKeyboardButton("📝 TXT (pipe)", callback_data='export_txt_pipe'),
                InlineKeyboardButton("📝 TXT (comma)", callback_data='export_txt_comma')
            ],
            [
                InlineKeyboardButton("📦 ZIP Archive", callback_data='export_zip')
            ],
            [InlineKeyboardButton("⬅️ Back to Main Menu", callback_data='menu_main')]
        ]
        return keyboard
    
    async def help(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        help_message = """
📖 Help Guide

Adding Accounts:
• Paste account data directly in chat
• Upload JSON/TXT/ZIP files
• Use /add command

Sorting Options:
• By Account Type (Premium/Standard/Basic)
• By Country (US/UK/India/etc.)
• By Plan
• Combined (Type + Country)

Export Formats:
• JSON - Complete data with statistics
• TXT - Simple text with separators
• ZIP - All formats in one archive

Commands:
/start - Start bot
/add - Add accounts
/sort - Sort accounts
/stats - Statistics
/export - Export data
/clear - Clear accounts
/help - This help
        """
        await update.message.reply_text(help_message)
    
    async def add_accounts(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /add command"""
        await update.message.reply_text(
            "📥 Add Accounts\n\n"
            "Please send me your account data in one of these ways:\n"
            "1. Paste the text directly\n"
            "2. Upload a JSON/TXT/ZIP file\n\n"
            "Supported formats: JSON, TXT (email:cookies, email|cookies, email,cookies), ZIP"
        )
    
    async def handle_menu_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle menu callback queries"""
        query = update.callback_query
        user_id = query.from_user.id
        sorter = self.get_sorter(user_id)
        
        await query.answer()
        
        menu_action = query.data
        
        if menu_action == 'menu_add':
            message = """
📥 Add Accounts

Please send me your account data in one of these ways:
1. Paste the text directly
2. Upload a JSON/TXT/ZIP file

Supported formats:
- JSON: [{"email": "...", "cookies": "..."}]
- TXT: email:cookies or email|cookies or email,cookies
- ZIP: Files containing JSON/TXT
            """
            keyboard = [[InlineKeyboardButton("⬅️ Back to Main Menu", callback_data='menu_main')]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(message, reply_markup=reply_markup)
        
        elif menu_action == 'menu_sort':
            if not sorter.accounts:
                await query.edit_message_text("❌ No accounts to sort. Add some accounts first!")
                return
            
            message = f"""
📊 Sort Accounts

You have {len(sorter.accounts)} account(s).

Choose sorting method:
            """
            keyboard = self.get_sort_menu_keyboard()
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(message, reply_markup=reply_markup)
        
        elif menu_action == 'menu_stats':
            if not sorter.accounts:
                await query.edit_message_text("❌ No accounts to analyze. Add some accounts first!")
                return
            
            stats = sorter.get_statistics()
            message = f"""
📈 Account Statistics

Total Accounts: {stats['total']}

By Account Type:
"""
            for acc_type, count in stats['by_type'].items():
                message += f"  {acc_type}: {count}\n"
            
            message += "\nBy Country:\n"
            for country, count in stats['by_country'].items():
                message += f"  {country}: {count}\n"
            
            message += "\nBy Plan:\n"
            for plan, count in stats['by_plan'].items():
                message += f"  {plan}: {count}\n"
            
            keyboard = [[InlineKeyboardButton("⬅️ Back to Main Menu", callback_data='menu_main')]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(message, reply_markup=reply_markup)
        
        elif menu_action == 'menu_export':
            if not sorter.accounts:
                await query.edit_message_text("❌ No accounts to export. Add some accounts first!")
                return
            
            message = f"""
📤 Export Accounts

You have {len(sorter.accounts)} account(s).

Choose export format:
            """
            keyboard = self.get_export_menu_keyboard()
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(message, reply_markup=reply_markup)
        
        elif menu_action == 'menu_clear':
            account_count = len(sorter.accounts)
            sorter = NetflixAccountSorter()
            self.user_sorters[user_id] = sorter
            
            message = f"🗑️ Cleared {account_count} account(s). Ready for new data!"
            keyboard = self.get_main_menu_keyboard()
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(message, reply_markup=reply_markup)
        
        elif menu_action == 'menu_help':
            message = """
📖 Help Guide

Adding Accounts:
• Paste account data directly in chat
• Upload JSON/TXT/ZIP files

Sorting Options:
• By Account Type (Premium/Standard/Basic)
• By Country (US/UK/India/etc.)
• By Plan
• By Quality (UHD/HD/SD)
• Combined (Type + Country)
• Quick filters (Premium, UHD, HD)

Export Formats:
• JSON - Complete data with statistics
• TXT - Simple text with separators
• ZIP - All formats in one archive

Quick Tips:
• Use the menu buttons for easy navigation
• Upload ZIP files for bulk import
• Export as ZIP for all formats at once
            """
            keyboard = [[InlineKeyboardButton("⬅️ Back to Main Menu", callback_data='menu_main')]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(message, reply_markup=reply_markup)
        
        elif menu_action == 'menu_refresh':
            message = f"""
🎬 Netflix Account Sorter Bot

Welcome! I can help you sort Netflix accounts by type, plan, and country.

📊 Current Accounts: {len(sorter.accounts)}

Use the buttons below to navigate the menu.
            """
            keyboard = self.get_main_menu_keyboard()
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(message, reply_markup=reply_markup)
        
        elif menu_action == 'menu_main':
            message = f"""
🎬 Netflix Account Sorter Bot

📊 Current Accounts: {len(sorter.accounts)}

Use the buttons below to navigate the menu.
            """
            keyboard = self.get_main_menu_keyboard()
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(message, reply_markup=reply_markup)
    
    async def handle_text(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle text messages with account data"""
        user_id = update.effective_user.id
        sorter = self.get_sorter(user_id)
        
        text = update.message.text
        
        try:
            # Try to parse as JSON first
            if text.startswith('[') or text.startswith('{'):
                data = json.loads(text)
                if isinstance(data, list):
                    sorter.add_accounts_from_details(data)
                else:
                    sorter.add_accounts_from_details([data])
                count = len(data) if isinstance(data, list) else 1
                await update.message.reply_text(f"✅ Added {count} account(s) from JSON!")
            else:
                # Try TXT parsing
                accounts = NetflixAccountParser.parse_txt_file(text)
                for account in accounts:
                    sorter.add_account(account)
                
                if accounts:
                    await update.message.reply_text(f"✅ Added {len(accounts)} account(s) from text!")
                else:
                    await update.message.reply_text("❌ Could not parse accounts. Please check the format.")
        
        except json.JSONDecodeError:
            # Try enhanced TXT parsing
            accounts = NetflixAccountParser.parse_txt_file(text)
            for account in accounts:
                sorter.add_account(account)
            
            if accounts:
                await update.message.reply_text(f"✅ Added {len(accounts)} account(s) from text!")
            else:
                await update.message.reply_text("❌ Could not parse accounts. Please check the format.")
    
    async def handle_document(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle document uploads"""
        user_id = update.effective_user.id
        sorter = self.get_sorter(user_id)
        
        document = update.message.document
        file_name = document.file_name.lower()
        
        try:
            # Download file
            file = await context.bot.get_file(document.file_id)
            
            with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file_name)[1]) as temp_file:
                await file.download_to_drive(temp_file.name)
                temp_path = temp_file.name
            
            # Process based on file type
            if file_name.endswith('.zip'):
                accounts_added = await self.process_zip_file(temp_path, sorter)
                await update.message.reply_text(f"✅ Added {accounts_added} account(s) from ZIP file!")
            elif file_name.endswith('.json'):
                with open(temp_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                data = json.loads(content)
                if isinstance(data, list):
                    sorter.add_accounts_from_details(data)
                    count = len(data)
                else:
                    sorter.add_accounts_from_details([data])
                    count = 1
                await update.message.reply_text(f"✅ Added {count} account(s) from JSON file!")
            elif file_name.endswith('.txt'):
                with open(temp_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                accounts = NetflixAccountParser.parse_txt_file(content)
                for account in accounts:
                    sorter.add_account(account)
                await update.message.reply_text(f"✅ Added {len(accounts)} account(s) from TXT file!")
            else:
                await update.message.reply_text("❌ Unsupported file format. Please use JSON, TXT, or ZIP.")
            
            # Clean up
            os.unlink(temp_path)
        
        except Exception as e:
            await update.message.reply_text(f"❌ Error processing file: {str(e)}")
            if 'temp_path' in locals():
                try:
                    os.unlink(temp_path)
                except:
                    pass
    
    async def process_zip_file(self, zip_path: str, sorter: NetflixAccountSorter) -> int:
        """Process ZIP file and return count of added accounts"""
        accounts_added = 0
        
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            for file_name in zip_ref.namelist():
                if file_name.endswith('.json') or file_name.endswith('.txt'):
                    try:
                        with zip_ref.open(file_name) as file:
                            content = file.read().decode('utf-8')
                        
                        if file_name.endswith('.json'):
                            try:
                                data = json.loads(content)
                                if isinstance(data, list):
                                    sorter.add_accounts_from_details(data)
                                    accounts_added += len(data)
                                else:
                                    sorter.add_accounts_from_details([data])
                                    accounts_added += 1
                            except json.JSONDecodeError:
                                accounts = NetflixAccountParser.parse_txt_file(content)
                                for account in accounts:
                                    sorter.add_account(account)
                                accounts_added += len(accounts)
                        else:
                            accounts = NetflixAccountParser.parse_txt_file(content)
                            for account in accounts:
                                sorter.add_account(account)
                            accounts_added += len(accounts)
                    except Exception as e:
                        print(f"Error processing {file_name}: {str(e)}")
                        continue
        
        return accounts_added
    
    async def sort_accounts(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /sort command - redirect to menu"""
        user_id = update.effective_user.id
        sorter = self.get_sorter(user_id)
        
        if not sorter.accounts:
            await update.message.reply_text("❌ No accounts to sort. Add some accounts first!")
            return
        
        message = f"""
📊 Sort Accounts

You have {len(sorter.accounts)} account(s).

Choose sorting method:
        """
        keyboard = self.get_sort_menu_keyboard()
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(message, reply_markup=reply_markup)
    
    async def handle_sort_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle sort callback queries"""
        query = update.callback_query
        user_id = query.from_user.id
        sorter = self.get_sorter(user_id)
        
        await query.answer()
        
        sort_type = query.data
        result_text = ""
        
        if sort_type == 'sort_type':
            sorted_accounts = sorter.sort_by_type()
            result_text = "📊 Accounts by Type\n\n"
            for acc_type, accounts in sorted_accounts.items():
                result_text += f"{acc_type.value}: {len(accounts)} accounts\n"
                for i, account in enumerate(accounts[:3], 1):  # Show first 3
                    result_text += f"  {i}. {account.email}\n"
                if len(accounts) > 3:
                    result_text += f"  ... and {len(accounts) - 3} more\n"
                result_text += "\n"
        
        elif sort_type == 'sort_country':
            sorted_accounts = sorter.sort_by_country()
            result_text = "🌍 Accounts by Country\n\n"
            for country, accounts in sorted_accounts.items():
                result_text += f"{country.value}: {len(accounts)} accounts\n"
                for i, account in enumerate(accounts[:3], 1):
                    result_text += f"  {i}. {account.email}\n"
                if len(accounts) > 3:
                    result_text += f"  ... and {len(accounts) - 3} more\n"
                result_text += "\n"
        
        elif sort_type == 'sort_plan':
            sorted_accounts = sorter.sort_by_plan()
            result_text = "📋 Accounts by Plan\n\n"
            for plan, accounts in sorted_accounts.items():
                result_text += f"{plan}: {len(accounts)} accounts\n"
                for i, account in enumerate(accounts[:3], 1):
                    result_text += f"  {i}. {account.email}\n"
                if len(accounts) > 3:
                    result_text += f"  ... and {len(accounts) - 3} more\n"
                result_text += "\n"
        
        elif sort_type == 'sort_quality':
            sorted_accounts = sorter.sort_by_quality()
            result_text = "🎥 Accounts by Quality\n\n"
            for quality, accounts in sorted_accounts.items():
                result_text += f"{quality}: {len(accounts)} accounts\n"
                for i, account in enumerate(accounts[:3], 1):
                    result_text += f"  {i}. {account.email}\n"
                if len(accounts) > 3:
                    result_text += f"  ... and {len(accounts) - 3} more\n"
                result_text += "\n"
        
        elif sort_type == 'sort_combined':
            sorted_accounts = sorter.sort_combined('type', 'country')
            result_text = "🔀 Accounts by Type + Country\n\n"
            for acc_type, country_accounts in sorted_accounts.items():
                result_text += f"{acc_type.value}\n"
                for country, accounts in country_accounts.items():
                    result_text += f"  {country.value}: {len(accounts)} accounts\n"
                result_text += "\n"
        
        elif sort_type == 'sort_premium':
            premium_accounts = sorter.sort_by_type_premium()
            if not premium_accounts:
                await query.edit_message_text("❌ No Premium accounts found.")
                return
            
            # Create temporary sorter with filtered accounts
            temp_sorter = NetflixAccountSorter()
            for account in premium_accounts:
                temp_sorter.add_account(account)
            
            # Export as TXT
            txt_file = await self.export_txt(temp_sorter, 'colon')
            # Export as ZIP
            zip_file = await self.export_zip(temp_sorter)
            
            result_text = f"👑 Premium Accounts Exported\n\n"
            result_text += f"Total: {len(premium_accounts)} accounts\n"
            result_text += "Files sent below!"
            
            await query.edit_message_text(result_text)
            
            # Send files
            await context.bot.send_document(
                chat_id=query.message.chat_id,
                document=open(txt_file, 'rb'),
                caption=f"📝 Premium accounts TXT ({len(premium_accounts)} accounts)"
            )
            os.unlink(txt_file)
            
            await context.bot.send_document(
                chat_id=query.message.chat_id,
                document=open(zip_file, 'rb'),
                caption=f"📦 Premium accounts ZIP ({len(premium_accounts)} accounts)"
            )
            os.unlink(zip_file)
        
        elif sort_type == 'sort_uhd':
            uhd_accounts = sorter.sort_by_quality_uhd()
            if not uhd_accounts:
                await query.edit_message_text("❌ No UHD/4K accounts found.")
                return
            
            # Create temporary sorter with filtered accounts
            temp_sorter = NetflixAccountSorter()
            for account in uhd_accounts:
                temp_sorter.add_account(account)
            
            # Export as TXT
            txt_file = await self.export_txt(temp_sorter, 'colon')
            # Export as ZIP
            zip_file = await self.export_zip(temp_sorter)
            
            result_text = f"🎥 UHD/4K Accounts Exported\n\n"
            result_text += f"Total: {len(uhd_accounts)} accounts\n"
            result_text += "Files sent below!"
            
            await query.edit_message_text(result_text)
            
            # Send files
            await context.bot.send_document(
                chat_id=query.message.chat_id,
                document=open(txt_file, 'rb'),
                caption=f"📝 UHD/4K accounts TXT ({len(uhd_accounts)} accounts)"
            )
            os.unlink(txt_file)
            
            await context.bot.send_document(
                chat_id=query.message.chat_id,
                document=open(zip_file, 'rb'),
                caption=f"📦 UHD/4K accounts ZIP ({len(uhd_accounts)} accounts)"
            )
            os.unlink(zip_file)
        
        elif sort_type == 'sort_hd':
            hd_accounts = sorter.sort_by_quality_hd()
            if not hd_accounts:
                await query.edit_message_text("❌ No HD accounts found.")
                return
            
            # Create temporary sorter with filtered accounts
            temp_sorter = NetflixAccountSorter()
            for account in hd_accounts:
                temp_sorter.add_account(account)
            
            # Export as TXT
            txt_file = await self.export_txt(temp_sorter, 'colon')
            # Export as ZIP
            zip_file = await self.export_zip(temp_sorter)
            
            result_text = f"📺 HD Accounts Exported\n\n"
            result_text += f"Total: {len(hd_accounts)} accounts\n"
            result_text += "Files sent below!"
            
            await query.edit_message_text(result_text)
            
            # Send files
            await context.bot.send_document(
                chat_id=query.message.chat_id,
                document=open(txt_file, 'rb'),
                caption=f"📝 HD accounts TXT ({len(hd_accounts)} accounts)"
            )
            os.unlink(txt_file)
            
            await context.bot.send_document(
                chat_id=query.message.chat_id,
                document=open(zip_file, 'rb'),
                caption=f"📦 HD accounts ZIP ({len(hd_accounts)} accounts)"
            )
            os.unlink(zip_file)
        
        else:
            # Regular sorting options - show results with back button
            keyboard = [[InlineKeyboardButton("⬅️ Back to Sort Menu", callback_data='menu_sort')]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(result_text, reply_markup=reply_markup)
    
    async def show_stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /stats command"""
        user_id = update.effective_user.id
        sorter = self.get_sorter(user_id)
        
        if not sorter.accounts:
            await update.message.reply_text("❌ No accounts to analyze. Add some accounts first!")
            return
        
        stats = sorter.get_statistics()
        
        stats_text = f"""
📊 Account Statistics

Total Accounts: {stats['total']}

By Account Type:
"""
        for acc_type, count in stats['by_type'].items():
            stats_text += f"  {acc_type}: {count}\n"
        
        stats_text += "\nBy Country:\n"
        for country, count in stats['by_country'].items():
            stats_text += f"  {country}: {count}\n"
        
        stats_text += "\nBy Plan:\n"
        for plan, count in stats['by_plan'].items():
            stats_text += f"  {plan}: {count}\n"
        
        await update.message.reply_text(stats_text)
    
    async def export_accounts(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /export command - redirect to menu"""
        user_id = update.effective_user.id
        sorter = self.get_sorter(user_id)
        
        if not sorter.accounts:
            await update.message.reply_text("❌ No accounts to export. Add some accounts first!")
            return
        
        message = f"""
� Export Accounts

You have {len(sorter.accounts)} account(s).

Choose export format:
        """
        keyboard = self.get_export_menu_keyboard()
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(message, reply_markup=reply_markup)
    
    async def handle_export_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle export callback queries"""
        query = update.callback_query
        user_id = query.from_user.id
        sorter = self.get_sorter(user_id)
        
        await query.answer("Processing export...")
        
        export_type = query.data
        
        try:
            if export_type == 'export_json':
                file_path = await self.export_json(sorter)
                await query.edit_message_text("📤 Exporting as JSON...")
                await context.bot.send_document(
                    chat_id=query.message.chat_id,
                    document=open(file_path, 'rb'),
                    caption=f"📄 JSON export with {len(sorter.accounts)} accounts"
                )
                os.unlink(file_path)
                
                # Show export menu again
                message = f"""
📤 Export Accounts

You have {len(sorter.accounts)} account(s).

Choose export format:
                """
                keyboard = self.get_export_menu_keyboard()
                reply_markup = InlineKeyboardMarkup(keyboard)
                await context.bot.send_message(query.message.chat_id, message, reply_markup=reply_markup)
            
            elif export_type.startswith('export_txt'):
                separator = export_type.split('_')[2]
                file_path = await self.export_txt(sorter, separator)
                sep_char = ":" if separator == "colon" else "|" if separator == "pipe" else ","
                await query.edit_message_text(f"📤 Exporting as TXT ({sep_char} separator)...")
                await context.bot.send_document(
                    chat_id=query.message.chat_id,
                    document=open(file_path, 'rb'),
                    caption=f"📝 TXT export with {len(sorter.accounts)} accounts"
                )
                os.unlink(file_path)
                
                # Show export menu again
                message = f"""
📤 Export Accounts

You have {len(sorter.accounts)} account(s).

Choose export format:
                """
                keyboard = self.get_export_menu_keyboard()
                reply_markup = InlineKeyboardMarkup(keyboard)
                await context.bot.send_message(query.message.chat_id, message, reply_markup=reply_markup)
            
            elif export_type == 'export_zip':
                file_path = await self.export_zip(sorter)
                await query.edit_message_text("📤 Exporting as ZIP archive...")
                await context.bot.send_document(
                    chat_id=query.message.chat_id,
                    document=open(file_path, 'rb'),
                    caption=f"📦 ZIP archive with all formats ({len(sorter.accounts)} accounts)"
                )
                os.unlink(file_path)
                
                # Show export menu again
                message = f"""
📤 Export Accounts

You have {len(sorter.accounts)} account(s).

Choose export format:
                """
                keyboard = self.get_export_menu_keyboard()
                reply_markup = InlineKeyboardMarkup(keyboard)
                await context.bot.send_message(query.message.chat_id, message, reply_markup=reply_markup)
        
        except Exception as e:
            await query.edit_message_text(f"❌ Export failed: {str(e)}")
    
    async def export_json(self, sorter: NetflixAccountSorter) -> str:
        """Export accounts as JSON and return file path"""
        export_data = {
            "statistics": sorter.get_statistics(),
            "accounts": [account.to_dict() for account in sorter.accounts],
            "sorted_by_type": {k.value: [a.to_dict() for a in v] for k, v in sorter.sort_by_type().items()},
            "sorted_by_country": {k.value: [a.to_dict() for a in v] for k, v in sorter.sort_by_country().items()},
            "sorted_by_plan": {k: [a.to_dict() for a in v] for k, v in sorter.sort_by_plan().items()}
        }
        
        temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json')
        json.dump(export_data, temp_file, indent=2, ensure_ascii=False)
        temp_file.close()
        return temp_file.name
    
    async def export_txt(self, sorter: NetflixAccountSorter, separator: str) -> str:
        """Export accounts as TXT and return file path"""
        sep = ":" if separator == "colon" else "|" if separator == "pipe" else ","
        
        temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt', encoding='utf-8')
        temp_file.write(f"# Netflix Accounts Export\n")
        temp_file.write(f"# Total Accounts: {len(sorter.accounts)}\n")
        temp_file.write(f"# Separator: {sep}\n\n")
        
        for account in sorter.accounts:
            temp_file.write(f"{account.email}{sep}{account.cookies}\n")
        
        temp_file.close()
        return temp_file.name
    
    async def export_zip(self, sorter: NetflixAccountSorter) -> str:
        """Export accounts as ZIP and return file path"""
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.zip')
        
        with zipfile.ZipFile(temp_file.name, 'w', zipfile.ZIP_DEFLATED) as zipf:
            # Add JSON export
            json_data = {
                "statistics": sorter.get_statistics(),
                "accounts": [account.to_dict() for account in sorter.accounts],
                "sorted_by_type": {k.value: [a.to_dict() for a in v] for k, v in sorter.sort_by_type().items()},
                "sorted_by_country": {k.value: [a.to_dict() for a in v] for k, v in sorter.sort_by_country().items()},
                "sorted_by_plan": {k: [a.to_dict() for a in v] for k, v in sorter.sort_by_plan().items()}
            }
            zipf.writestr("accounts.json", json.dumps(json_data, indent=2, ensure_ascii=False))
            
            # Add TXT files with different separators
            for sep_name, sep_char in [("colon", ":"), ("pipe", "|"), ("comma", ",")]:
                txt_content = f"# Netflix Accounts Export\n"
                txt_content += f"# Total Accounts: {len(sorter.accounts)}\n"
                txt_content += f"# Separator: {sep_char}\n\n"
                
                for account in sorter.accounts:
                    txt_content += f"{account.email}{sep_char}{account.cookies}\n"
                
                zipf.writestr(f"accounts_{sep_name}.txt", txt_content)
            
            # Add sorted TXT files
            sorted_by_type = sorter.sort_by_type()
            for acc_type, accounts in sorted_by_type.items():
                type_content = f"# {acc_type.value} Accounts\n"
                type_content += f"# Count: {len(accounts)}\n\n"
                for account in accounts:
                    type_content += f"{account.email}:{account.cookies}\n"
                zipf.writestr(f"sorted_{acc_type.value.lower()}.txt", type_content)
            
            # Add statistics file
            stats = sorter.get_statistics()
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
        
        temp_file.close()
        return temp_file.name
    
    async def clear_accounts(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /clear command"""
        user_id = update.effective_user.id
        sorter = self.get_sorter(user_id)
        
        account_count = len(sorter.accounts)
        sorter = NetflixAccountSorter()
        self.user_sorters[user_id] = sorter
        
        await update.message.reply_text(f"🗑️ Cleared {account_count} account(s). Ready for new data!")
    
    def run(self):
        """Start the bot"""
        application = Application.builder().token(self.bot_token).build()
        
        # Command handlers
        application.add_handler(CommandHandler("start", self.start))
        application.add_handler(CommandHandler("help", self.help))
        application.add_handler(CommandHandler("add", self.add_accounts))
        application.add_handler(CommandHandler("sort", self.sort_accounts))
        application.add_handler(CommandHandler("stats", self.show_stats))
        application.add_handler(CommandHandler("export", self.export_accounts))
        application.add_handler(CommandHandler("clear", self.clear_accounts))
        
        # Callback query handlers
        application.add_handler(CallbackQueryHandler(self.handle_menu_callback, pattern='^menu_'))
        application.add_handler(CallbackQueryHandler(self.handle_sort_callback, pattern='^sort_'))
        application.add_handler(CallbackQueryHandler(self.handle_export_callback, pattern='^export_'))
        
        # Message handlers
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_text))
        application.add_handler(MessageHandler(filters.Document.ALL, self.handle_document))
        
        # Start bot
        application.run_polling()


def main():
    """Main entry point for Telegram bot"""
    # Get bot token from environment variable or config file
    bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
    
    if not bot_token:
        # Try to read from config file
        try:
            with open('bot_config.json', 'r') as f:
                config = json.load(f)
                bot_token = config.get('bot_token')
        except FileNotFoundError:
            print("Error: No bot token found!")
            print("Please set TELEGRAM_BOT_TOKEN environment variable or create bot_config.json")
            print("bot_config.json format: {\"bot_token\": \"your_token_here\"}")
            return
    
    if not bot_token:
        print("Error: Bot token is required!")
        return
    
    bot = NetflixTelegramBot(bot_token)
    print("🤖 Netflix Account Sorter Bot is running...")
    bot.run()


if __name__ == "__main__":
    main()
