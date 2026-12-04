#!/usr/bin/env python3
"""
URL Checker Bot for .com domains
- Checks if websites are accessible
- Handles URL input from users
- Provides site status information
- Avoids image processing to prevent "model does not support image input" errors
"""

import os
import sys
import re
import asyncio
import socket
import urllib.request
import urllib.error
from datetime import datetime

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
    ContextTypes,
)

# ---- Token ----
TOKEN = os.getenv("TELEGRAM_TOKEN") or "9234035952:AAHR58GzTeZ4mzRNaKr4vzA3v1F1l1A35Io"

# ----------------------------------------------------------
# HELPER: Check if a URL/website is accessible
# ----------------------------------------------------------
def is_valid_url(text: str) -> str:
    """Try to extract a URL from text, return it cleaned or None."""
    # Match http:// or https:// URLs
    url_pattern = r"(https?://[^\s<>\"'\)\]\},;]+)"
    match = re.search(url_pattern, text)
    if match:
        url = match.group(1)
        # Clean trailing punctuation
        url = url.rstrip(".,;:!?)]}|")
        return url
    return None


async def check_website(url: str) -> dict:
    """
    Check if a website is accessible.
    Returns dict with status, code, response_time, error info.
    """
    result = {
        "status": "unknown",
        "code": None,
        "response_time": None,
        "error": None,
        "title": None,
    }

    # Parse URL
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    try:
        start = datetime.now()
        # Use urllib with a short timeout
        req = urllib.request.Request(url, method="HEAD")
        req.add_header("User-Agent", "Mozilla/5.0 (compatible; URL-Checker-Bot/1.0)")
        with urllib.request.urlopen(req, timeout=15) as response:
            elapsed = (datetime.now() - start).total_seconds()
            result["status"] = "up"
            result["code"] = response.getcode()
            result["response_time"] = round(elapsed * 1000)  # ms
            # Try to get a title
            try:
                # Read a bit of content for title
                content = response.read(2000).decode("utf-8", errors="ignore")
                title_match = re.search(r"<title>(.*?)</title>", content, re.IGNORECASE)
                if title_match:
                    result["title"] = title_match.group(1).strip()[:100]
            except Exception:
                pass
    except urllib.error.HTTPError as e:
        result["status"] = "http_error"
        result["code"] = e.code
        result["error"] = f"HTTP {e.code}: {e.reason}"
    except urllib.error.URLError as e:
        result["status"] = "down"
        result["error"] = f"Connection error: {str(e.reason)[:100]}"
    except Exception as e:
        result["status"] = "error"
        result["error"] = f"Error: {str(e)[:100]}"

    return result


# ----------------------------------------------------------
# KEYBOARDS
# ----------------------------------------------------------
def get_main_keyboard():
    keyboard = [
        [InlineKeyboardButton("🌐 Check URL", callback_data="check_url")],
        [InlineKeyboardButton("ℹ️ Help", callback_data="help")],
    ]
    return InlineKeyboardMarkup(keyboard)


# ----------------------------------------------------------
# COMMANDS
# ----------------------------------------------------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Welcome to URL Checker Bot!\n\n"
        "I can check if websites are accessible.\n"
        "Just send me a URL like:\n"
        "• https://fxc-android.com\n"
        "• example.com\n\n"
        "Or just the domain name and I'll add https://\n\n"
        "⚠️ Note: I don't process images to avoid errors.",
        reply_markup=get_main_keyboard(),
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "ℹ️ HELP\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "\n"
        "Usage:\n"
        "  • Send any URL starting with http:// or https://\n"
        "  • Or just send a domain name (e.g., 'google.com')\n"
        "  • I'll check if the site is up or down\n"
        "\n"
        "Features:\n"
        "  • Checks website status (UP/DOWN)\n"
        "  • Returns HTTP code if available\n"
        "  • Measures response time (ms)\n"
        "  • Shows page title if possible\n"
        "\n"
        "⚠️ I don't process images/files to avoid errors.\n"
        "Just send URLs!\n"
        "\n"
        "👤 DEV: @PRIVATESRCWALA",
        parse_mode="Markdown",
        reply_markup=get_main_keyboard(),
    )


# ----------------------------------------------------------
# MESSAGE HANDLER - Main logic
# ----------------------------------------------------------
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (update.message.text or "").strip()

    # Skip commands
    if text.startswith("/"):
        return

    # Try to extract URL
    url = is_valid_url(text)
    if not url:
        await update.message.reply_text(
            "❌ Couldn't find a valid URL in your message.\n\n"
            "Please send a URL like:\n"
            "• https://fxc-android.com\n"
            "• http://example.com\n"
            "• Just the domain: google.com",
            reply_markup=get_main_keyboard(),
        )
        return

    # Send typing action while checking
    await update.message.chat.send_action("typing")

    # Check the website
    result = await check_website(url)

    # Build response
    status_emoji = {
        "up": "✅",
        "down": "❌",
        "http_error": "⚠️",
        "error": "❌",
        "unknown": "?",
    }.get(result["status"], "?")

    response = (
        f"{status_emoji} **Website Status**\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"🌐 **URL:** `{url}`\n"
        f"📡 **Status:** `{result['status'].upper()}`\n"
    )

    if result["code"] is not None:
        response += f"🔢 **HTTP Code:** `{result['code']}`\n"
    if result["response_time"] is not None:
        response += f"⏱ **Response Time:** `{result['response_time']} ms`\n"
    if result["title"]:
        response += f"📄 **Title:** {result['title']}\n"
    if result["error"]:
        response += f"❌ **Error:** {result['error']}\n"

    response += (
        f"\n━━━━━━━━━━━━━━━━━━━━\n"
        f"🕒 **Checked:** {datetime.now().strftime('%H:%M:%S')}\n"
        f"👤 **DEV:** @PRIVATESRCWALA"
    )

    await update.message.reply_text(
        response,
        parse_mode="Markdown",
        reply_markup=get_main_keyboard(),
    )


# ----------------------------------------------------------
# BUTTON HANDLER
# ----------------------------------------------------------
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data

    if data == "check_url":
        await query.edit_message_text(
            "🌐 Send me a URL to check:\n"
            "Example: `https://fxc-android.com`\n"
            "Or just: `google.com`",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup().add(
                InlineKeyboardButton("🔙 Back", callback_data="back_main")
            ),
        )
    elif data == "help":
        await help_command(update, context)
    elif data == "back_main":
        await start(update, context)


# ----------------------------------------------------------
# ERROR HANDLER
# ----------------------------------------------------------
async def error_handler(update, context):
    print(f"ERROR: {context.error}", flush=True)


# ----------------------------------------------------------
# MAIN
# ----------------------------------------------------------
def main():
    if not TOKEN or ":" not in TOKEN:
        sys.exit("TELEGRAM_TOKEN set karo (secret ya file).")

    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_error_handler(error_handler)

    print("🤖 URL Checker Bot started...", flush=True)
    app.run_polling()


if __name__ == "__main__":
    main()