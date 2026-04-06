"""
Apple Mail Tools — send and search email via macOS Mail.app using AppleScript.
"""

import json
import logging
import subprocess

from langchain.tools import tool

logger = logging.getLogger(__name__)


def _run_applescript(script: str) -> str:
    """Execute an AppleScript and return stdout."""
    try:
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if result.returncode != 0:
            logger.error(f"AppleScript error: {result.stderr}")
            return json.dumps({"error": result.stderr.strip()})
        return result.stdout.strip()
    except subprocess.TimeoutExpired:
        return json.dumps({"error": "AppleScript timed out"})
    except Exception as e:
        logger.error(f"Failed to run AppleScript: {e}")
        return json.dumps({"error": str(e)})


def _escape(text: str) -> str:
    """Escape special characters for AppleScript strings."""
    return text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


@tool("apple_mail_send", parse_docstring=True)
def apple_mail_send(
    to: str,
    subject: str,
    body: str,
    cc: str = "",
) -> str:
    """Send an email using Apple Mail.

    Args:
        to: Recipient email address. For multiple recipients, separate with commas.
        subject: Email subject line.
        body: Email body text content.
        cc: Optional CC recipients, comma-separated.
    """
    # Build recipient list
    to_addresses = [addr.strip() for addr in to.split(",") if addr.strip()]
    cc_addresses = [addr.strip() for addr in cc.split(",") if addr.strip()]

    to_recipients = "\n".join(
        f'make new to recipient at end of to recipients with properties {{address:"{addr}"}}'
        for addr in to_addresses
    )
    cc_recipients = "\n".join(
        f'make new cc recipient at end of cc recipients with properties {{address:"{addr}"}}'
        for addr in cc_addresses
    )

    script = f'''
tell application "Mail"
    set newMessage to make new outgoing message with properties {{subject:"{_escape(subject)}", content:"{_escape(body)}", visible:true}}
    tell newMessage
        {to_recipients}
        {cc_recipients}
    end tell
    send newMessage
end tell
return "Email sent to: {_escape(to)}"
'''
    return _run_applescript(script)


@tool("apple_mail_search", parse_docstring=True)
def apple_mail_search(
    query: str,
    max_results: int = 10,
) -> str:
    """Search emails in Apple Mail by subject or sender keywords.

    Args:
        query: Search keyword to match in subject or sender.
        max_results: Maximum number of results to return. Default is 10.
    """
    script = f'''
set output to ""
set resultCount to 0
tell application "Mail"
    set allAccounts to every account
    repeat with acct in allAccounts
        set allMailboxes to every mailbox of acct
        repeat with mbox in allMailboxes
            try
                set matchingMsgs to (every message of mbox whose subject contains "{_escape(query)}" or sender contains "{_escape(query)}")
                repeat with msg in matchingMsgs
                    if resultCount >= {max_results} then exit repeat
                    set output to output & "---" & linefeed
                    set output to output & "Subject: " & subject of msg & linefeed
                    set output to output & "From: " & sender of msg & linefeed
                    set output to output & "Date: " & (date received of msg as string) & linefeed
                    set output to output & "Read: " & (read status of msg as string) & linefeed
                    set resultCount to resultCount + 1
                end repeat
            end try
            if resultCount >= {max_results} then exit repeat
        end repeat
        if resultCount >= {max_results} then exit repeat
    end repeat
end tell
return output
'''
    result = _run_applescript(script)
    if not result:
        return json.dumps({"results": [], "message": f"No emails matching '{query}'"})
    return result


@tool("apple_mail_read_recent", parse_docstring=True)
def apple_mail_read_recent(
    count: int = 5,
    mailbox_name: str = "INBOX",
) -> str:
    """Read recent emails from Apple Mail inbox.

    Args:
        count: Number of recent emails to retrieve. Default is 5.
        mailbox_name: Mailbox to read from. Default is "INBOX".
    """
    script = f'''
set output to ""
tell application "Mail"
    set allAccounts to every account
    set msgCount to 0
    repeat with acct in allAccounts
        try
            set mbox to mailbox "{_escape(mailbox_name)}" of acct
            set msgs to (messages 1 through {count} of mbox)
            repeat with msg in msgs
                if msgCount >= {count} then exit repeat
                set output to output & "---" & linefeed
                set output to output & "Subject: " & subject of msg & linefeed
                set output to output & "From: " & sender of msg & linefeed
                set output to output & "Date: " & (date received of msg as string) & linefeed
                set output to output & "Read: " & (read status of msg as string) & linefeed
                try
                    set msgContent to content of msg
                    if (length of msgContent) > 500 then
                        set msgContent to (text 1 through 500 of msgContent) & "..."
                    end if
                    set output to output & "Body: " & msgContent & linefeed
                end try
                set msgCount to msgCount + 1
            end repeat
        end try
        if msgCount >= {count} then exit repeat
    end repeat
end tell
return output
'''
    return _run_applescript(script)
