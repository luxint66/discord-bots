#!/usr/bin/env python3
"""
Multi-Token Discord Hedge Bot

Supports multiple bot tokens via JSON configuration.
Each bot instance can have different capabilities, prefixes, and roles.
"""

import discord
from discord.ext import commands
import subprocess
import asyncio
import json
import os
from pathlib import Path
from dotenv import load_dotenv

# Configuration
CONFIG_FILE = Path(__file__).parent / "discord_tokens.json"
HEDGE_TEST_SCRIPT = "/home/luxinterior/.openclaw/workspace/hedge_test"
DASHBOARD_URL = "http://107.174.92.36:8501"

# Load environment
load_dotenv(Path(__file__).parent.parent / ".env")


class MultiTokenBot:
    """Discord bot supporting multiple tokens and bot instances."""

    def __init__(self):
        self.name = "Multi-Token Hedge Bot"
        self.creature = "AI Orchestrator"
        self.emoji = "🦞"
        
        # Load all bot configs
        self.configs = self.load_all_configs()
        
        # Create bot instances for each token
        self.bots = {}
        for bot_name, bot_config in self.configs.items():
            bot = commands.Bot(
                token=bot_config["token"],
                command_prefix=bot_config["prefix"],
                intents=discord.Intents.default()
            )
            self.bots[bot_name] = bot
            
            # Set up commands for each bot
            self.setup_bot_commands(bot, bot_name)

    def load_all_configs(self) -> dict:
        """Load all bot configurations from JSON file."""
        if not CONFIG_FILE.exists():
            return {}
            
        try:
            with open(CONFIG_FILE) as f:
                config = json.load(f)
                return config.get("bots", {})
        except (FileNotFoundError, json.JSONDecodeError) as e:
            print(f"⚠️  Could not load config: {e}")
            return {}

    def setup_bot_commands(self, bot, bot_name):
        """Set up commands for a specific bot instance."""
        # Use a decorator to group commands by bot
        @bot.command()
        async def status(ctx):
            """Get bot status."""
            return f"✅ {bot_name} is running\nToken: {bot.user} {bot.id}"

        @bot.command()
        async def scan(ctx, limit: int = 20):
            """Run hedge scan."""
            msg = f"🔍 {bot_name} scanning top {limit} markets..."
            await ctx.send(msg)
            
            try:
                result = subprocess.run(
                    ["python3", HEDGE_TEST_SCRIPT, "scan", "--limit", str(limit)],
                    capture_output=True,
                    text=True,
                    timeout=300.0
                )
                
                if result.returncode == 0:
                    await ctx.send(f"✅ {bot_name} scan complete")
                else:
                    await ctx.send(f"❌ {bot_name} scan failed: {result.stderr}")
                    
            except subprocess.TimeoutExpired:
                await ctx.send(f"⏰ {bot_name} scan timed out")
            except Exception as e:
                await ctx.send(f"❌ {bot_name} scan error: {e}")

        @bot.command()
        async def monitor(ctx, threshold: float = 5.0):
            """Monitor hedge positions."""
            msg = f"👀 {bot_name} monitoring hedges (threshold: {threshold}%)..."
            await ctx.send(msg)
            
            try:
                result = subprocess.run(
                    ["python3", HEDGE_TEST_SCRIPT, "monitor", "--min-profit-threshold", str(threshold)],
                    capture_output=True,
                    text=True,
                    timeout=60.0
                )
                
                if result.returncode == 0:
                    await ctx.send(f"✅ {bot_name} monitor complete")
                else:
                    await ctx.send(f"❌ {bot_name} monitor failed: {result.stderr}")
                    
            except subprocess.TimeoutExpired:
                await ctx.send(f"⏰ {bot_name} monitor timed out")
            except Exception as e:
                await ctx.send(f"❌ {bot_name} monitor error: {e}")

    async def start_all(self):
        """Start all bot instances."""
        print(f"🚀 {self.name} starting...")
        print(f"📋 Loaded {len(self.bots)} bot configurations")
        print("\nBot instances:")
        for name, bot in self.bots.items():
            print(f"  - {name} (prefix: {bot.command_prefix})")
        
        for bot in self.bots.values():
            try:
                await bot.start()
            except Exception as e:
                print(f"❌ Failed to start {bot.user}: {e}")
        
        print(f"\n📊 Dashboard: {DASHBOARD_URL}")

    async def stop_all(self):
        """Stop all bot instances."""
        print(f"🛑 Stopping {self.name}...")
        for bot in self.bots.values():
            await bot.close()


# =============================================================================
# Commands
# =============================================================================

bot = MultiTokenBot()

@bot.event
async def on_ready():
    """Bot startup."""
    print(f"🦞 Multi-Token Hedge Bot ready!")
    print(f"📋 Loaded {len(bot.configs)} bot configurations")
    await bot.start_all()


@bot.command(name="bots", description="List all bot configurations")
async def list_bots(ctx):
    """List all configured bots."""
    if not bot.configs:
        return await ctx.send("❌ No bot configurations found.")
    
    msg = "📋 **Bot Configurations**\n\n"
    
    for bot_name, config in bot.configs.items():
        status = "🟢 Running" if bot_name in bot.bots else "🔴 Stopped"
        msg += f"{status} **{config['name']}**\n"
        msg += f"  Prefix: `{config['prefix']}`\n"
        msg += f"  Description: {config.get('description', 'N/A')}\n"
        msg += f"  Token: `{config['token'][:20]}...`\n\n"
    
    await ctx.send(msg)


@bot.command(name="scan", description="Scan markets for hedges")
async def scan_all(ctx, limit: int = 20):
    """Run hedge scan on all bots."""
    msg = f"🔍 Starting hedge scan on {len(bot.bots)} bots (limit: {limit})..."
    await ctx.send(msg)
    
    results = []
    for bot_name, bot_instance in bot.bots.items():
        try:
            # Get the scan command from the bot
            scan_cmd = bot_instance.get_command('scan')
            
            # Invoke the command
            if scan_cmd:
                ctx_for_bot = discord.ext.commands.Context(
                    message=ctx.message,
                    bot=bot_instance,
                    prefix=bot_instance.command_prefix
                )
                
                # This is a simplified approach - in production, you'd want
                # to coordinate this better
                await ctx.send(f"🔄 {bot_name}: Starting scan...")
                # Execute hedge_test scan command
                result = subprocess.run(
                    ["python3", HEDGE_TEST_SCRIPT, "scan", "--limit", str(limit)],
                    capture_output=True,
                    text=True,
                    timeout=300.0
                )
                
                if result.returncode == 0:
                    results.append(f"✅ {bot_name}: Scan complete")
                else:
                    results.append(f"❌ {bot_name}: Scan failed")
                    
        except Exception as e:
            results.append(f"❌ {bot_name}: {str(e)}")
    
    await ctx.send(f"\n📊 **Scan Results**\n{chr(10).join(results)}")


@bot.command(name="dashboard", description="Get dashboard URL")
async def get_dashboard(ctx):
    """Get hedge testing dashboard URL."""
    msg = f"📊 **Hedge Testing Dashboard**\n\n"
    msg += f"URL: {DASHBOARD_URL}\n\n"
    msg += f"Features:\n"
    msg += f"• Active hedges table\n"
    msg += f"• Closed hedges table\n"
    msg += f"• P&L charts\n"
    msg += f"• Real-time monitoring\n"
    
    await ctx.send(msg)


@bot.command(name="help", description="Show help")
async def show_help(ctx):
    """Show help information."""
    msg = f"🦞 **Multi-Token Hedge Bot Help**\n\n"
    msg += f"**Commands:**\n"
    msg += f"• `/bots` - List all bot configurations\n"
    msg += f"• `/scan [limit]` - Scan markets on all bots\n"
    msg += f"• `/dashboard` - Get dashboard URL\n"
    msg += f"• `/help` - Show this help\n\n"
    msg += f"**Bot Configuration:**\n"
    msg += f"Edit `{CONFIG_FILE}` to add/manage bot tokens\n"
    msg += f"Format:\n"
    msg += '{"bots": {"bot1_name": {"token": "...", "prefix": "..."}, ...}}\n\n'
    msg += f"**Dashboard:** {DASHBOARD_URL}\n\n"
    msg += f"**Tip:** You can run multiple scans in parallel with different bot prefixes!"
    
    await ctx.send(msg)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Multi-Token Discord Hedge Bot")
    parser.add_argument("--config", help="Path to config file", default=str(CONFIG_FILE))
    parser.add_argument("--no-start", action="store_true", help="Don't start bots, just validate config")
    args = parser.parse_args()
    
    # Load config file if specified
    if args.config != str(CONFIG_FILE):
        CONFIG_FILE = Path(args.config)
        print(f"📋 Using config file: {CONFIG_FILE}")
    
    if not args.no_start:
        bot.run(os.getenv("DISCORD_TOKEN"))
    else:
        # Just validate config
        print("🔧 Validating configuration...")
        bot.__init__()
        print(f"✅ Config loaded: {len(bot.configs)} bot configurations found")
        print(f"💡 Set DISCORD_TOKEN environment variable to start the bot")
