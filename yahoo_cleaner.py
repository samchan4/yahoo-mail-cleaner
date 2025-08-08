#!/usr/bin/env python3
"""
Yahoo Mail Cleaner CLI

A command-line tool to clean up your Yahoo Mail account.
"""

import imaplib
import email
import os
import sys
from datetime import datetime, timedelta
from typing import List, Optional, Tuple
import ssl
import re

import click
from dotenv import load_dotenv
from colorama import init, Fore, Style
from tqdm import tqdm

# Initialize colorama for cross-platform colored output
init()

# Load environment variables
load_dotenv()


class YahooMailCleaner:
    """Main class for Yahoo Mail operations"""
    
    def __init__(self):
        self.email_address = os.getenv('YAHOO_EMAIL')
        self.password = os.getenv('YAHOO_PASSWORD')
        self.imap_server = 'imap.mail.yahoo.com'
        self.imap_port = 993
        self.connection = None
        
        if not self.email_address or not self.password:
            click.echo(f"{Fore.RED}Error: YAHOO_EMAIL and YAHOO_PASSWORD must be set in .env file{Style.RESET_ALL}")
            sys.exit(1)
    
    def connect(self):
        """Connect to Yahoo Mail via IMAP"""
        try:
            click.echo(f"{Fore.BLUE}Connecting to Yahoo Mail...{Style.RESET_ALL}")
            context = ssl.create_default_context()
            self.connection = imaplib.IMAP4_SSL(self.imap_server, self.imap_port, ssl_context=context)
            self.connection.login(self.email_address, self.password)
            click.echo(f"{Fore.GREEN}✓ Connected successfully{Style.RESET_ALL}")
            return True
        except imaplib.IMAP4.error as e:
            click.echo(f"{Fore.RED}IMAP Error: {e}{Style.RESET_ALL}")
            click.echo(f"{Fore.YELLOW}Make sure you're using an App Password, not your regular password{Style.RESET_ALL}")
            return False
        except Exception as e:
            click.echo(f"{Fore.RED}Connection Error: {e}{Style.RESET_ALL}")
            return False
    
    def disconnect(self):
        """Disconnect from Yahoo Mail"""
        if self.connection:
            try:
                self.connection.close()
                self.connection.logout()
                click.echo(f"{Fore.BLUE}Disconnected from Yahoo Mail{Style.RESET_ALL}")
            except:
                pass
    
    def get_folders(self) -> List[str]:
        """Get list of available folders"""
        try:
            status, folders = self.connection.list()
            if status != 'OK':
                return []
            
            folder_names = []
            for folder in folders:
                # Parse folder name from IMAP response
                folder_info = folder.decode('utf-8')
                match = re.search(r'"([^"]*)"$', folder_info)
                if match:
                    folder_names.append(match.group(1))
                else:
                    # Fallback for folders without quotes
                    parts = folder_info.split()
                    if len(parts) >= 3:
                        folder_names.append(parts[-1])
            
            return folder_names
        except Exception as e:
            click.echo(f"{Fore.RED}Error getting folders: {e}{Style.RESET_ALL}")
            return []
    
    def select_folder(self, folder: str = 'INBOX'):
        """Select a mail folder"""
        try:
            status, messages = self.connection.select(folder)
            if status != 'OK':
                click.echo(f"{Fore.RED}Could not select folder: {folder}{Style.RESET_ALL}")
                return False
            return True
        except Exception as e:
            click.echo(f"{Fore.RED}Error selecting folder {folder}: {e}{Style.RESET_ALL}")
            return False
    
    def get_email_stats(self, folder: str = 'INBOX') -> dict:
        """Get statistics about emails in a folder"""
        if not self.select_folder(folder):
            return {}
        
        try:
            # Get total messages
            status, messages = self.connection.search(None, 'ALL')
            total_messages = len(messages[0].split()) if messages[0] else 0
            
            # Get unread messages
            status, unread_messages = self.connection.search(None, 'UNSEEN')
            unread_count = len(unread_messages[0].split()) if unread_messages[0] else 0
            
            # Get messages from last 30 days
            thirty_days_ago = (datetime.now() - timedelta(days=30)).strftime('%d-%b-%Y')
            status, recent_messages = self.connection.search(None, f'SINCE {thirty_days_ago}')
            recent_count = len(recent_messages[0].split()) if recent_messages[0] else 0
            
            return {
                'total': total_messages,
                'unread': unread_count,
                'recent_30_days': recent_count,
                'folder': folder
            }
        except Exception as e:
            click.echo(f"{Fore.RED}Error getting stats: {e}{Style.RESET_ALL}")
            return {}
    
    def search_emails(self, criteria: str, folder: str = 'INBOX') -> List[int]:
        """Search for emails based on criteria"""
        if not self.select_folder(folder):
            return []
        
        try:
            status, messages = self.connection.search(None, criteria)
            if status == 'OK' and messages[0]:
                return [int(msg_id) for msg_id in messages[0].split()]
            return []
        except Exception as e:
            click.echo(f"{Fore.RED}Error searching emails: {e}{Style.RESET_ALL}")
            return []
    
    def mark_as_read(self, message_ids: List[int], folder: str = 'INBOX') -> bool:
        """Mark messages as read"""
        if not self.select_folder(folder):
            return False
        
        try:
            for msg_id in tqdm(message_ids, desc="Marking as read"):
                self.connection.store(str(msg_id), '+FLAGS', '\\Seen')
            return True
        except Exception as e:
            click.echo(f"{Fore.RED}Error marking messages as read: {e}{Style.RESET_ALL}")
            return False
    
    def delete_emails(self, message_ids: List[int], folder: str = 'INBOX', dry_run: bool = True) -> bool:
        """Delete emails (with dry-run option)"""
        if not self.select_folder(folder):
            return False
        
        if dry_run:
            click.echo(f"{Fore.YELLOW}DRY RUN: Would delete {len(message_ids)} messages{Style.RESET_ALL}")
            return True
        
        try:
            # Check if folder is writable
            try:
                status, data = self.connection.status(folder, '(UIDVALIDITY)')
                if status != 'OK':
                    click.echo(f"{Fore.RED}Cannot access folder {folder} for deletion{Style.RESET_ALL}")
                    return False
            except:
                pass  # Continue anyway, some servers don't support STATUS
            
            deleted_count = 0
            failed_count = 0
            
            # Delete emails in smaller batches to avoid timeouts
            batch_size = 50
            for i in tqdm(range(0, len(message_ids), batch_size), desc="Deleting emails"):
                batch = message_ids[i:i + batch_size]
                
                for msg_id in batch:
                    try:
                        # First try to mark as deleted
                        result = self.connection.store(str(msg_id), '+FLAGS', '\\Deleted')
                        if result[0] == 'OK':
                            deleted_count += 1
                        else:
                            failed_count += 1
                            click.echo(f"{Fore.YELLOW}Warning: Could not delete message {msg_id}: {result[1]}{Style.RESET_ALL}")
                    except imaplib.IMAP4.error as e:
                        failed_count += 1
                        if "STORE" in str(e).upper():
                            click.echo(f"{Fore.YELLOW}Warning: STORE command failed for message {msg_id}. Folder may be read-only.{Style.RESET_ALL}")
                        else:
                            click.echo(f"{Fore.YELLOW}Warning: Could not delete message {msg_id}: {e}{Style.RESET_ALL}")
                    except Exception as e:
                        failed_count += 1
                        click.echo(f"{Fore.YELLOW}Warning: Unexpected error deleting message {msg_id}: {e}{Style.RESET_ALL}")
            
            # Try to expunge (permanently delete marked messages)
            try:
                self.connection.expunge()
                click.echo(f"{Fore.GREEN}✓ Successfully deleted {deleted_count} messages{Style.RESET_ALL}")
                if failed_count > 0:
                    click.echo(f"{Fore.YELLOW}⚠️  {failed_count} messages could not be deleted{Style.RESET_ALL}")
                    click.echo(f"{Fore.CYAN}Tip: Some folders in Yahoo Mail are read-only. Try moving emails to Trash first.{Style.RESET_ALL}")
            except imaplib.IMAP4.error as e:
                click.echo(f"{Fore.YELLOW}Warning: Expunge failed: {e}{Style.RESET_ALL}")
                click.echo(f"{Fore.CYAN}Messages were marked for deletion but may not be permanently removed.{Style.RESET_ALL}")
            
            return deleted_count > 0
            
        except Exception as e:
            click.echo(f"{Fore.RED}Error deleting messages: {e}{Style.RESET_ALL}")
            click.echo(f"{Fore.CYAN}Tip: Try using a different folder or check if the folder allows deletions.{Style.RESET_ALL}")
            return False
    
    def move_to_trash(self, message_ids: List[int], folder: str = 'INBOX', dry_run: bool = True) -> bool:
        """Move emails to Trash folder (alternative to direct deletion)"""
        if not self.select_folder(folder):
            return False
        
        if dry_run:
            click.echo(f"{Fore.YELLOW}DRY RUN: Would move {len(message_ids)} messages to Trash{Style.RESET_ALL}")
            return True
        
        try:
            # Common trash folder names for Yahoo Mail
            trash_folders = ['Trash', 'TRASH', '[Gmail]/Trash', 'Deleted Messages', 'Deleted Items']
            trash_folder = None
            
            # Find the trash folder
            available_folders = self.get_folders()
            for folder_name in trash_folders:
                if folder_name in available_folders:
                    trash_folder = folder_name
                    break
            
            if not trash_folder:
                click.echo(f"{Fore.YELLOW}Warning: Could not find Trash folder. Available folders: {available_folders[:5]}{Style.RESET_ALL}")
                # Fallback to direct deletion
                return self.delete_emails(message_ids, folder, dry_run=False)
            
            moved_count = 0
            failed_count = 0
            
            for msg_id in tqdm(message_ids, desc="Moving to Trash"):
                try:
                    # Copy message to trash folder
                    result = self.connection.copy(str(msg_id), trash_folder)
                    if result[0] == 'OK':
                        # Mark original as deleted
                        self.connection.store(str(msg_id), '+FLAGS', '\\Deleted')
                        moved_count += 1
                    else:
                        failed_count += 1
                except Exception as e:
                    failed_count += 1
                    click.echo(f"{Fore.YELLOW}Warning: Could not move message {msg_id}: {e}{Style.RESET_ALL}")
            
            # Expunge to remove from original folder
            try:
                self.connection.expunge()
                click.echo(f"{Fore.GREEN}✓ Moved {moved_count} messages to {trash_folder}{Style.RESET_ALL}")
                if failed_count > 0:
                    click.echo(f"{Fore.YELLOW}⚠️  {failed_count} messages could not be moved{Style.RESET_ALL}")
            except Exception as e:
                click.echo(f"{Fore.YELLOW}Warning: Expunge failed: {e}{Style.RESET_ALL}")
            
            return moved_count > 0
            
        except Exception as e:
            click.echo(f"{Fore.RED}Error moving messages to trash: {e}{Style.RESET_ALL}")
            return False
    
    def get_email_info(self, message_id: int) -> dict:
        """Get basic info about an email"""
        try:
            status, data = self.connection.fetch(str(message_id), '(RFC822.HEADER)')
            if status != 'OK':
                return {}
            
            email_message = email.message_from_bytes(data[0][1])
            return {
                'from': email_message.get('From', ''),
                'subject': email_message.get('Subject', ''),
                'date': email_message.get('Date', ''),
                'message_id': message_id
            }
        except Exception as e:
            return {'error': str(e), 'message_id': message_id}


# CLI Commands
@click.group()
@click.version_option(version='1.0.0')
def cli():
    """Yahoo Mail Cleaner - Clean up your Yahoo Mail account efficiently"""
    pass


@cli.command()
@click.option('--folder', default='INBOX', help='Folder to analyze (default: INBOX)')
def stats(folder):
    """Show email statistics"""
    cleaner = YahooMailCleaner()
    
    if not cleaner.connect():
        return
    
    try:
        click.echo(f"\n{Fore.CYAN}📊 Email Statistics for {folder}{Style.RESET_ALL}")
        click.echo("=" * 40)
        
        stats = cleaner.get_email_stats(folder)
        if stats:
            click.echo(f"Total messages: {Fore.YELLOW}{stats['total']}{Style.RESET_ALL}")
            click.echo(f"Unread messages: {Fore.RED}{stats['unread']}{Style.RESET_ALL}")
            click.echo(f"Recent (30 days): {Fore.GREEN}{stats['recent_30_days']}{Style.RESET_ALL}")
        
        # Show available folders
        click.echo(f"\n{Fore.CYAN}📁 Available folders:{Style.RESET_ALL}")
        folders = cleaner.get_folders()
        for folder_name in folders[:10]:  # Show first 10 folders
            click.echo(f"  • {folder_name}")
        
        if len(folders) > 10:
            click.echo(f"  ... and {len(folders) - 10} more")
    
    finally:
        cleaner.disconnect()


@cli.command()
@click.option('--folder', default='INBOX', help='Folder to process (default: INBOX)')
@click.option('--dry-run', is_flag=True, default=True, help='Show what would be marked as read without doing it')
def mark_read(folder, dry_run):
    """Mark all unread emails as read"""
    cleaner = YahooMailCleaner()
    
    if not cleaner.connect():
        return
    
    try:
        # Find unread emails
        unread_ids = cleaner.search_emails('UNSEEN', folder)
        
        if not unread_ids:
            click.echo(f"{Fore.GREEN}✓ No unread emails found in {folder}{Style.RESET_ALL}")
            return
        
        click.echo(f"Found {Fore.YELLOW}{len(unread_ids)}{Style.RESET_ALL} unread emails in {folder}")
        
        if dry_run:
            click.echo(f"{Fore.YELLOW}DRY RUN: Would mark {len(unread_ids)} emails as read{Style.RESET_ALL}")
            click.echo("Use --no-dry-run to actually mark them as read")
            return
        
        if click.confirm(f"Mark {len(unread_ids)} emails as read?"):
            if cleaner.mark_as_read(unread_ids, folder):
                click.echo(f"{Fore.GREEN}✓ Successfully marked {len(unread_ids)} emails as read{Style.RESET_ALL}")
    
    finally:
        cleaner.disconnect()


@cli.command()
@click.option('--folder', default='INBOX', help='Folder to process (default: INBOX)')
@click.option('--older-than', type=int, help='Delete emails older than X days')
@click.option('--from-sender', help='Delete emails from specific sender')
@click.option('--subject-contains', help='Delete emails with subject containing text')
@click.option('--unread', is_flag=True, help='Delete all unread emails')
@click.option('--move-to-trash', is_flag=True, help='Move to Trash instead of permanent deletion (recommended for Yahoo Mail)')
@click.option('--dry-run', is_flag=True, default=True, help='Show what would be deleted without doing it')
def delete(folder, older_than, from_sender, subject_contains, unread, move_to_trash, dry_run):
    """Delete emails based on criteria"""
    cleaner = YahooMailCleaner()
    
    if not cleaner.connect():
        return
    
    try:
        criteria_parts = []
        
        if older_than:
            cutoff_date = (datetime.now() - timedelta(days=older_than)).strftime('%d-%b-%Y')
            criteria_parts.append(f'BEFORE {cutoff_date}')
        
        if from_sender:
            criteria_parts.append(f'FROM "{from_sender}"')
        
        if subject_contains:
            criteria_parts.append(f'SUBJECT "{subject_contains}"')
        
        if unread:
            criteria_parts.append('UNSEEN')
        
        if not criteria_parts:
            click.echo(f"{Fore.RED}Error: Please specify at least one deletion criteria{Style.RESET_ALL}")
            return
        
        criteria = ' '.join(criteria_parts)
        click.echo(f"Searching with criteria: {criteria}")
        
        message_ids = cleaner.search_emails(criteria, folder)
        
        if not message_ids:
            click.echo(f"{Fore.GREEN}✓ No emails found matching the criteria{Style.RESET_ALL}")
            return
        
        click.echo(f"Found {Fore.YELLOW}{len(message_ids)}{Style.RESET_ALL} emails matching criteria in {folder}")
        
        # Show sample emails
        if len(message_ids) > 0:
            click.echo(f"\n{Fore.CYAN}Sample emails that would be deleted:{Style.RESET_ALL}")
            sample_size = min(5, len(message_ids))
            for i, msg_id in enumerate(message_ids[:sample_size]):
                info = cleaner.get_email_info(msg_id)
                if 'error' not in info:
                    click.echo(f"  {i+1}. From: {info.get('from', 'Unknown')[:50]}")
                    click.echo(f"     Subject: {info.get('subject', 'No Subject')[:60]}")
                    click.echo()
        
        if dry_run:
            action_text = "moved to Trash" if move_to_trash else "deleted"
            click.echo(f"{Fore.YELLOW}DRY RUN: Would {action_text} {len(message_ids)} emails{Style.RESET_ALL}")
            click.echo("Use --no-dry-run to actually perform the action")
            return
        
        action_text = "move to Trash" if move_to_trash else "permanently delete"
        click.echo(f"{Fore.RED}⚠️  WARNING: This will {action_text} {len(message_ids)} emails!{Style.RESET_ALL}")
        if click.confirm("Are you sure you want to proceed?"):
            if move_to_trash:
                success = cleaner.move_to_trash(message_ids, folder, dry_run=False)
            else:
                success = cleaner.delete_emails(message_ids, folder, dry_run=False)
            
            if success:
                action_past = "moved to Trash" if move_to_trash else "deleted"
                click.echo(f"{Fore.GREEN}✓ Successfully {action_past} emails{Style.RESET_ALL}")
            else:
                click.echo(f"{Fore.RED}❌ Operation failed. Try using --move-to-trash for Yahoo Mail compatibility.{Style.RESET_ALL}")
    
    finally:
        cleaner.disconnect()


@cli.command()
@click.option('--folder', default='INBOX', help='Folder to clean (default: INBOX)')
def cleanup(folder):
    """Interactive cleanup mode"""
    cleaner = YahooMailCleaner()
    
    if not cleaner.connect():
        return
    
    try:
        click.echo(f"\n{Fore.CYAN}🧹 Interactive Cleanup Mode for {folder}{Style.RESET_ALL}")
        click.echo("=" * 40)
        
        # Show stats first
        stats = cleaner.get_email_stats(folder)
        if stats:
            click.echo(f"Total messages: {stats['total']}")
            click.echo(f"Unread messages: {stats['unread']}")
            click.echo(f"Recent (30 days): {stats['recent_30_days']}")
        
        click.echo("\nWhat would you like to do?")
        click.echo("1. Mark all unread emails as read")
        click.echo("2. Delete emails older than X days")
        click.echo("3. Delete emails from specific sender")
        click.echo("4. Delete all unread emails")
        click.echo("5. Move emails to Trash (safer for Yahoo Mail)")
        click.echo("6. Show more statistics")
        click.echo("7. Exit")
        
        choice = click.prompt("Enter your choice (1-7)", type=int)
        
        if choice == 1:
            if stats and stats['unread'] > 0:
                if click.confirm(f"Mark {stats['unread']} unread emails as read?"):
                    unread_ids = cleaner.search_emails('UNSEEN', folder)
                    cleaner.mark_as_read(unread_ids, folder)
            else:
                click.echo("No unread emails to mark as read")
        
        elif choice == 2:
            days = click.prompt("Delete emails older than how many days?", type=int)
            cutoff_date = (datetime.now() - timedelta(days=days)).strftime('%d-%b-%Y')
            criteria = f'BEFORE {cutoff_date}'
            message_ids = cleaner.search_emails(criteria, folder)
            
            if message_ids:
                click.echo(f"Found {len(message_ids)} emails older than {days} days")
                if click.confirm(f"Delete these {len(message_ids)} emails?"):
                    cleaner.delete_emails(message_ids, folder, dry_run=False)
            else:
                click.echo("No emails found matching the criteria")
        
        elif choice == 3:
            sender = click.prompt("Enter sender email address")
            criteria = f'FROM "{sender}"'
            message_ids = cleaner.search_emails(criteria, folder)
            
            if message_ids:
                click.echo(f"Found {len(message_ids)} emails from {sender}")
                if click.confirm(f"Delete these {len(message_ids)} emails?"):
                    cleaner.delete_emails(message_ids, folder, dry_run=False)
            else:
                click.echo("No emails found from that sender")
        
        elif choice == 4:
            if stats and stats['unread'] > 0:
                click.echo(f"{Fore.RED}⚠️  WARNING: This will permanently delete {stats['unread']} unread emails!{Style.RESET_ALL}")
                if click.confirm(f"Delete {stats['unread']} unread emails?"):
                    unread_ids = cleaner.search_emails('UNSEEN', folder)
                    cleaner.delete_emails(unread_ids, folder, dry_run=False)
            else:
                click.echo("No unread emails to delete")
        
        elif choice == 5:
            click.echo("\nMove emails to Trash (safer method for Yahoo Mail):")
            click.echo("a. Move unread emails")
            click.echo("b. Move emails older than X days")
            click.echo("c. Move emails from specific sender")
            
            sub_choice = click.prompt("Choose option (a/b/c)", type=str).lower()
            
            if sub_choice == 'a' and stats and stats['unread'] > 0:
                if click.confirm(f"Move {stats['unread']} unread emails to Trash?"):
                    unread_ids = cleaner.search_emails('UNSEEN', folder)
                    cleaner.move_to_trash(unread_ids, folder, dry_run=False)
            elif sub_choice == 'b':
                days = click.prompt("Move emails older than how many days?", type=int)
                cutoff_date = (datetime.now() - timedelta(days=days)).strftime('%d-%b-%Y')
                criteria = f'BEFORE {cutoff_date}'
                message_ids = cleaner.search_emails(criteria, folder)
                if message_ids:
                    click.echo(f"Found {len(message_ids)} emails older than {days} days")
                    if click.confirm(f"Move these {len(message_ids)} emails to Trash?"):
                        cleaner.move_to_trash(message_ids, folder, dry_run=False)
                else:
                    click.echo("No emails found matching the criteria")
            elif sub_choice == 'c':
                sender = click.prompt("Enter sender email address")
                criteria = f'FROM "{sender}"'
                message_ids = cleaner.search_emails(criteria, folder)
                if message_ids:
                    click.echo(f"Found {len(message_ids)} emails from {sender}")
                    if click.confirm(f"Move these {len(message_ids)} emails to Trash?"):
                        cleaner.move_to_trash(message_ids, folder, dry_run=False)
                else:
                    click.echo("No emails found from that sender")
        
        elif choice == 6:
            # Show more detailed stats
            folders = cleaner.get_folders()
            click.echo(f"\n{Fore.CYAN}📁 All folders:{Style.RESET_ALL}")
            for folder_name in folders:
                folder_stats = cleaner.get_email_stats(folder_name)
                if folder_stats:
                    click.echo(f"  {folder_name}: {folder_stats['total']} total, {folder_stats['unread']} unread")
        
        elif choice == 7:
            click.echo("Goodbye!")
    
    finally:
        cleaner.disconnect()


if __name__ == '__main__':
    cli()
