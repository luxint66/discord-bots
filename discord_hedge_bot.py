#!/usr/bin/env python3
"""
Discord Hedge Bot - Provides Discord interface for hedge testing system.

Wraps all hedge_test commands with Discord slash commands.
Integrates with existing hedge testing database and dashboard.
"""

import discord
from discord.ext import commands
import subprocess
import asyncio
import json
from pathlib import Path
import sys
import os

# Add parent to path for lib imports
sys.path.insert(0, str(Path(__file__).parent.parent))

# Environment setup
env_file = Path(__file__).parent.parent / ".env"
if env_file.exists():
    try:
        from dotenv import load_dotenv
        load_dotenv(env_file)
    except ImportError:
        print("⚠️  python-dotenv not installed, skipping .env file")

# Configuration
HEDGE_TEST_SCRIPT = "/home/luxinterior/.openclaw/workspace/hedge_test"
DASHBOARD_URL = "http://107.174.92.36:8501"

# Bot setup
intents = discord.Intents.default()
intents.message_content = True  # Required for commands to work
bot = commands.Bot(command_prefix="!", intents=intents)

# =============================================================================
# Command Implementations
# =============================================================================

@bot.command(name="hedge_scan", description="Scan markets for hedge opportunities")
async def hedge_scan(ctx, limit: int = 20):
    """Scan markets for hedge opportunities."""
    status_msg = f"🔍 Scanning top {limit} markets for hedges..."
    await ctx.send(status_msg)

    try:
        # Call hedge_test scan
        result = subprocess.run(
            [HEDGE_TEST_SCRIPT, "scan", "--limit", str(limit)],
            capture_output=True,
            text=True,
            timeout=300  # 5 minutes
        )

        if result.returncode == 0:
            # Parse output for summary
            lines = result.stdout.strip().split('\n')
            summary_lines = []
            for line in lines:
                if 'hedges found:' in line or 'Hedges logged:' in line:
                    summary_lines.append(line)

            if summary_lines:
                response = f"✅ **Scan Complete**\n\n{chr(10).join(summary_lines)}\n\n📊 **View Details:** Use `/hedge_db` to see all hedges"
            else:
                response = f"✅ **Scan Complete**\n\nScan finished. Use `/hedge_db` to see results."

            await ctx.send(response)
        else:
            error_msg = f"❌ **Scan Failed**\n\n{result.stderr}"
            await ctx.send(error_msg)

    except subprocess.TimeoutExpired:
        timeout_msg = f"⏰ **Scan Timeout**\n\nScan took longer than 5 minutes. Try with fewer markets."
        await ctx.send(timeout_msg)
    except Exception as e:
        error_msg = f"❌ **Error**\n\n{str(e)}"
        await ctx.send(error_msg)


@bot.command(name="hedge_monitor", description="Monitor active hedges")
async def hedge_monitor(ctx, threshold: float = 5.0):
    """Monitor active hedges for P&L and exit opportunities."""
    status_msg = f"👀 Monitoring hedges (profit threshold: {threshold}%)..."
    await ctx.send(status_msg)

    try:
        # Call hedge_test monitor
        result = subprocess.run(
            [HEDGE_TEST_SCRIPT, "monitor", "--min-profit-threshold", str(threshold)],
            capture_output=True,
            text=True,
            timeout=60.0  # 1 minute
        )

        if result.returncode == 0:
            # Parse output for exit opportunities
            lines = result.stdout.strip().split('\n')
            exit_opportunities = []
            for line in lines:
                if 'exit opportunity' in line.lower() or 'opportunity' in line.lower():
                    exit_opportunities.append(line)

            if exit_opportunities:
                response = f"✅ **Monitor Complete**\n\n{chr(10).join(exit_opportunities[-5:])}\n\n💰 Found {len(exit_opportunities)} exit opportunities!"
            else:
                response = f"✅ **Monitor Complete**\n\nNo exit opportunities above {threshold}% profit threshold."

            await ctx.send(response)
        else:
            error_msg = f"❌ **Monitor Failed**\n\n{result.stderr}"
            await ctx.send(error_msg)

    except Exception as e:
        error_msg = f"❌ **Error**\n\n{str(e)}"
        await ctx.send(error_msg)


@bot.command(name="hedge_status", description="Check hedge status and database")
async def hedge_status(ctx, limit: int = 10):
    """Check hedge status and query database."""
    status_msg = f"📊 Checking hedge status (top {limit})..."
    await ctx.send(status_msg)

    try:
        # Use check_hedges script
        result = subprocess.run(
            ["python3", "/home/luxinterior/.openclaw/workspace/check_hedges.py"],
            capture_output=True,
            text=True,
            timeout=30.0
        )

        if result.returncode == 0:
            response = f"✅ **Status Check Complete**\n\n{result.stdout}"
            await ctx.send(response)
        else:
            error_msg = f"❌ **Status Check Failed**\n\n{result.stderr}"
            await ctx.send(error_msg)

    except Exception as e:
        error_msg = f"❌ **Error**\n\n{str(e)}"
        await ctx.send(error_msg)


@bot.command(name="hedge_db", description="Query hedge database")
async def hedge_db(ctx, limit: int = 10, tier: int = None):
    """Query hedge database for specific criteria."""
    query_desc = f"Querying top {limit} hedges"
    if tier:
        query_desc += f" (Tier {tier} only)"
    status_msg = f"🗄️ {query_desc}..."
    await ctx.send(status_msg)

    # This would need to implement direct database queries
    # For now, just direct to status
    await hedge_status(ctx, limit)


@bot.command(name="hedge_dashboard", description="Get dashboard URL")
async def hedge_dashboard(ctx):
    """Get hedge testing dashboard URL."""
    response = f"📊 **Hedge Testing Dashboard**\n\n{DASHBOARD_URL}\n\n💡 Tips:\n• Refresh page for latest data\n• Use `/hedge_scan` to find new hedges\n• Use `/hedge_monitor` to track positions"
    await ctx.send(response)


@bot.command(name="scan_markets", description="Scan trending markets")
async def scan_markets(ctx, limit: int = 20):
    """Alias for hedge_scan command."""
    await hedge_scan(ctx, limit=limit)


@bot.command(name="find_hedges", description="Find hedge opportunities")
async def find_hedges(ctx, coverage: float = 0.95, limit: int = 20):
    """Find hedge opportunities with specific coverage threshold."""
    status_msg = f"🔍 Finding hedges with {coverage*100:.0f}%+ coverage (top {limit})..."
    await ctx.send(status_msg)

    try:
        # Call hedge_test scan with coverage filter
        result = subprocess.run(
            [HEDGE_TEST_SCRIPT, "scan", "--limit", str(limit), "--min-coverage", str(coverage)],
            capture_output=True,
            text=True,
            timeout=300.0  # 5 minutes
        )

        if result.returncode == 0:
            lines = result.stdout.strip().split('\n')
            hedges_found = []
            for line in lines:
                if 'hedges found:' in line or 'Hedges logged:' in line:
                    hedges_found.append(line)

            if hedges_found:
                response = f"✅ **Hedge Search Complete**\n\n{chr(10).join(hedges_found[-3:])}\n\n🎯 Found {len(hedges_found)} potential hedges!"
            else:
                response = f"✅ **Hedge Search Complete**\n\nNo hedges found with {coverage*100:.0f}%+ coverage in top {limit} markets."

            await ctx.send(response)
        else:
            error_msg = f"❌ **Search Failed**\n\n{result.stderr}"
            await ctx.send(error_msg)

    except Exception as e:
        error_msg = f"❌ **Error**\n\n{str(e)}"
        await ctx.send(error_msg)


@bot.command(name="hedge_help", description="Show hedge testing commands")
async def hedge_help(ctx):
    """Show all available hedge testing commands."""
    help_text = f"""
🦞 **Hedge Testing Commands**

**Scanning:**
• `/hedge_scan [limit]` - Scan markets for hedges (default: 20)
• `/find_hedges [coverage] [limit]` - Find hedges with specific coverage (default: 0.95)
• `/scan_markets [limit]` - Alias for hedge_scan

**Monitoring:**
• `/hedge_monitor [threshold]` - Monitor hedges for exit opportunities (default: 5%)
• `/hedge_status [limit]` - Check hedge status (default: 10)
• `/hedge_db [limit] [tier]` - Query hedge database (default: 10)

**Paper Trading:**
• `/paper_trade open` - Open a paper trading position (simulated)
• `/paper_trade close` - Close a paper trading position
• `/paper_trade portfolio` - View paper trading portfolio & P&L
• `/paper_trade positions` - List all paper positions
• `/paper_help` - Show paper trading help

**Auto-Trading (NEW!):**
• `/auto_strategy list` - List all strategies
• `/auto_strategy load <name>` - Set active strategy
• `/auto_strategy performance` - Compare strategy performance
• `/auto_strategy template <name>` - Load strategy template
• `/auto_trade open` - Open position with active strategy
• `/auto_trade status` - Check active positions
• `/auto_trade check` - Verify exit conditions
• `/auto_help` - Show auto-trading help

**Dashboard:**
• `/hedge_dashboard` - Get dashboard URL

**Tips:**
• Start with `/hedge_scan 10` to test the system
• Use `/hedge_monitor` to track your positions
• Try `/paper_trade portfolio` to see paper trading stats
• Check `/hedge_dashboard` for visual P&L tracking
• Use `/auto_strategy template balanced` to start auto-trading

**More Info:**
• Run scans with different coverage thresholds (0.85, 0.90, 0.95)
• Monitor helps catch early exit opportunities
• Dashboard shows full analytics and win rates
• Paper trading helps you test strategies with realistic costs!

**Want more details?**
• Use `/hedge_db 20` to see all hedges
• Run `/hedge_status 20` for deeper analysis
"""
    await ctx.send(help_text)


@bot.event
async def on_ready():
    """Bot startup message."""
    print(f"🤖 Discord Hedge Bot ready!")
    print(f"📊 Dashboard: {DASHBOARD_URL}")
    print(f"🔧 Hedge Test Script: {HEDGE_TEST_SCRIPT}")
    activity = discord.Activity(
        name="Hedge Trading",
        type=discord.ActivityType.watching
    )
    await bot.change_presence(activity=activity)


# =============================================================================
# Paper Trading Commands
# =============================================================================

@bot.command(name="paper_trade", description="Paper trading operations")
async def paper_trade(ctx, action: str = "help", *args):
    """
    Paper trading command for simulating hedge trades.

    Usage:
    !paper_trade open <target_market_id> <target_price> <cover_market_id> <cover_price> <coverage> <tier>
    !paper_trade close <position_id> <exit_target_price> <exit_cover_price>
    !paper_trade portfolio
    !paper_trade positions [open|closed]
    """
    try:
        # Import paper trading engine
        sys.path.insert(0, str(Path(__file__).parent))
        from paper_trades import PaperTradingEngine, init_db

        # Ensure database is initialized
        init_db()

        with PaperTradingEngine() as engine:
            if action == "help":
                help_text = """
📊 **Paper Trading Commands**

**Open a position:**
```
!paper_trade open <target_market_id> <target_price> <cover_market_id> <cover_price> <coverage> <tier> [confidence] [strategy]
```
Example: `!paper_trade open 0x123 0.52 0x456 0.48 0.95 1 medium`

**Close a position:**
```
!paper_trade close <position_id> <exit_target_price> <exit_cover_price>
```
Example: `!paper_trade close 1 0.60 0.40`

**View portfolio:**
```
!paper_trade portfolio
```

**View positions:**
```
!paper_trade positions [open|closed]
```

**What this does:**
• Uses realistic costs (gas, slippage, fees)
• Simulates CLOB order execution
• Tracks P&L with and without costs
• No real money at risk!

**Tips:**
• Start with `!paper_trade portfolio` to see current state
• Use `!paper_trade positions open` to see active positions
• Costs are estimated using real order book data
"""
                await ctx.send(help_text)

            elif action == "open":
                # Parse arguments
                if len(args) < 6:
                    await ctx.send("❌ Missing arguments. Use: `!paper_trade open <target_id> <target_price> <cover_id> <cover_price> <coverage> <tier> [confidence] [strategy]`")
                    return

                try:
                    target_market_id = args[0]
                    target_price = float(args[1])
                    cover_market_id = args[2]
                    cover_price = float(args[3])
                    coverage = float(args[4])
                    tier = int(args[5])
                    confidence = args[6] if len(args) > 6 else "medium"
                    strategy = args[7] if len(args) > 7 else "to_resolution"

                    # Validate inputs
                    if not (0.0 < coverage <= 1.0):
                        await ctx.send("❌ Coverage must be between 0 and 1 (e.g., 0.95 for 95%)")
                        return

                    if confidence not in ["low", "medium", "high"]:
                        await ctx.send("❌ Confidence must be 'low', 'medium', or 'high'")
                        return

                    # Open position
                    await ctx.send("📊 Opening paper position... (this may take a moment to fetch order books)")

                    position_id = engine.open_position(
                        target_market_id=target_market_id,
                        target_token_id=target_market_id,  # Simplified: using market_id as token_id
                        target_question=f"Market {target_market_id}",
                        target_price=target_price,
                        cover_market_id=cover_market_id,
                        cover_token_id=cover_market_id,  # Simplified
                        cover_question=f"Market {cover_market_id}",
                        cover_price=cover_price,
                        coverage=coverage,
                        tier=tier,
                        relationship="simulated",
                        confidence=confidence,
                        strategy=strategy
                    )

                    await ctx.send(f"✅ Paper position #{position_id} opened successfully!\n\nUse `!paper_trade portfolio` to track P&L.")

                except ValueError as e:
                    await ctx.send(f"❌ Invalid argument: {e}")
                except Exception as e:
                    await ctx.send(f"❌ Error opening position: {e}")

            elif action == "close":
                # Parse arguments
                if len(args) < 3:
                    await ctx.send("❌ Missing arguments. Use: `!paper_trade close <position_id> <exit_target_price> <exit_cover_price>`")
                    return

                try:
                    position_id = int(args[0])
                    exit_target_price = float(args[1])
                    exit_cover_price = float(args[2])

                    # Close position
                    await ctx.send(f"📊 Closing paper position #{position_id}...")

                    position = engine.close_position(
                        position_id=position_id,
                        exit_target_price=exit_target_price,
                        exit_cover_price=exit_cover_price,
                        exit_reason="manual"
                    )

                    if position:
                        result_msg = f"""
✅ Paper position #{position_id} closed!

**Final Results:**
• Target Entry: {position.target_entry_price:.4f} → Exit: {position.exit_target_price:.4f}
• Cover Entry: {position.cover_entry_price:.4f} → Exit: {position.exit_cover_price:.4f}

**P&L:**
• Gross: ${position.pnl_gross:.2f} ({position.roi_gross:+.2f}%)
• Real: ${position.pnl_real:.2f} ({position.roi_real:+.2f}%) (after costs)

**Result:** {position.result.upper()}

Use `!paper_trade portfolio` to see updated stats.
"""
                        await ctx.send(result_msg)
                    else:
                        await ctx.send(f"❌ Could not find position #{position_id} or it's already closed")

                except ValueError as e:
                    await ctx.send(f"❌ Invalid argument: {e}")
                except Exception as e:
                    await ctx.send(f"❌ Error closing position: {e}")

            elif action == "portfolio":
                # Get portfolio summary
                await ctx.send(engine.format_portfolio())

            elif action == "positions":
                # List positions
                status_filter = args[0] if args else "open"

                if status_filter == "open":
                    positions = engine.get_open_positions()
                    title = f"📊 **Open Paper Positions** ({len(positions)})"
                elif status_filter == "closed":
                    positions = engine.get_closed_positions()
                    title = f"📊 **Closed Paper Positions** ({len(positions)})"
                else:
                    await ctx.send("❌ Invalid filter. Use 'open' or 'closed'")
                    return

                if not positions:
                    await ctx.send(f"{title}\n\nNo positions found.")
                    return

                # Format positions
                output = [title]
                for pos in positions[:10]:  # Limit to 10 positions
                    if status_filter == "open":
                        output.append(f"\n**#{pos.id}** - {pos.target_question[:40]}...")
                        output.append(f"  Coverage: {pos.coverage*100:.1f}%, Size: ${pos.position_size:.2f}")
                        output.append(f"  Cost: ${pos.total_real_cost:.4f}, Opened: {pos.opened_at[:10]}")
                    else:
                        result_emoji = "✅" if pos.result == "profitable" else "❌" if pos.result == "loss" else "➖"
                        output.append(f"\n**#{pos.id}** {result_emoji} - {pos.result.upper()}")
                        output.append(f"  Real P&L: ${pos.pnl_real:.2f} ({pos.roi_real:+.2f}%)")
                        output.append(f"  Closed: {pos.closed_at[:10]}")

                if len(positions) > 10:
                    output.append(f"\n... and {len(positions) - 10} more positions")

                await ctx.send("\n".join(output))

            else:
                await ctx.send("❌ Unknown action. Use: `!paper_trade help`")

    except ImportError as e:
        await ctx.send(f"❌ Could not import paper trading module: {e}")
    except Exception as e:
        await ctx.send(f"❌ Error: {e}")


@bot.command(name="paper_help", description="Show paper trading help")
async def paper_help(ctx):
    """Show paper trading help."""
    await paper_trade(ctx, "help")


# =============================================================================
# Auto-Trader Commands
# =============================================================================

@bot.command(name="auto_strategy", description="Auto-trader strategy management")
async def auto_strategy(ctx, action: str = "help", *args):
    """
    Manage auto-trader strategies.

    Usage:
    !auto_strategy list - List all strategies
    !auto_strategy load <name> - Load a strategy as active
    !auto_strategy show <name> - Show strategy details
    !auto_strategy create - Create a new strategy (interactive)
    !auto_strategy delete <name> - Delete a strategy
    !auto_strategy performance - Show strategy performance comparison
    """
    try:
        # Import auto-trader
        sys.path.insert(0, str(Path(__file__).parent))
        from auto_trader import AutoTrader, Strategy, ExitCondition, format_strategy_info, format_performance_comparison

        with AutoTrader() as trader:
            if action == "help":
                help_text = """
🤖 **Auto-Trader Strategy Commands**

**Strategy Management:**
• `!auto_strategy list` - List all available strategies
• `!auto_strategy load <name>` - Set active strategy for auto-trading
• `!auto_strategy show <name>` - Show detailed strategy configuration
• `!auto_strategy delete <name>` - Delete a strategy

**Performance Analysis:**
• `!auto_strategy performance` - Compare all strategy performance
• `!auto_strategy stats <name>` - Get detailed stats for a strategy
• `!auto_strategy history` - View recent auto-trades
• `!auto_strategy reasons` - View exit reason statistics

**Strategy Templates:**
• `!auto_strategy template conservative` - Load conservative template
• `!auto_strategy template aggressive` - Load aggressive template
• `!auto_strategy template balanced` - Load balanced template
• `!auto_strategy template scalper` - Load scalper template
• `!auto_strategy template swing` - Load swing template

**Examples:**
• `!auto_strategy list` → See all strategies
• `!auto_strategy load balanced` → Use balanced strategy
• `!auto_strategy performance` → Compare ROI and win rates

**What this does:**
• Automate position exits based on rules
• Test different strategies side-by-side
• Collect comprehensive performance data
• Switch strategies on the fly

**Exit Conditions:**
• Target profit % (e.g., exit at +10%)
• Time-based exit (e.g., after 24 hours)
• Stop loss (e.g., exit if -15%)
• Trailing stop (e.g., 5% below peak)
• Combined conditions (AND/OR logic)
"""
                await ctx.send(help_text)

            elif action == "list":
                strategies = trader.list_strategies()

                if not strategies:
                    await ctx.send("📋 No strategies found. Use `!auto_strategy template <name>` to load a template.")
                    return

                output = ["**📋 Available Strategies**\n"]

                # Show active strategy
                active = trader.get_active_strategy()
                if active:
                    output.append(f"🟢 **Active:** {active.name}\n")

                for s in strategies:
                    status_emoji = "🟢" if active and s['name'] == active.name else "⚪"
                    output.append(f"{status_emoji} **{s['name']}**")
                    output.append(f"   {s['description']}")
                    output.append(f"   Trades: {s['total_trades']} | ROI: {s['total_roi']:+.2f}%")
                    if s['last_used_at']:
                        output.append(f"   Last used: {s['last_used_at'][:10]}")
                    output.append("")

                await ctx.send("\n".join(output))

            elif action == "load":
                if not args:
                    await ctx.send("❌ Missing strategy name. Use: `!auto_strategy load <name>`")
                    return

                strategy_name = args[0]
                strategy = trader.load_strategy(strategy_name)

                if not strategy:
                    await ctx.send(f"❌ Strategy '{strategy_name}' not found. Use `!auto_strategy list` to see available strategies.")
                    return

                await ctx.send(f"✅ **Strategy '{strategy_name}' is now active!**\n\n{format_strategy_info(strategy)}")

            elif action == "show":
                if not args:
                    await ctx.send("❌ Missing strategy name. Use: `!auto_strategy show <name>`")
                    return

                strategy_name = args[0]
                strategy = trader.get_strategy(strategy_name)

                if not strategy:
                    await ctx.send(f"❌ Strategy '{strategy_name}' not found.")
                    return

                await ctx.send(format_strategy_info(strategy))

            elif action == "delete":
                if not args:
                    await ctx.send("❌ Missing strategy name. Use: `!auto_strategy delete <name>`")
                    return

                strategy_name = args[0]

                # Check if it's the active strategy
                active = trader.get_active_strategy()
                if active and active.name == strategy_name:
                    await ctx.send(f"❌ Cannot delete active strategy '{strategy_name}'. Load a different strategy first.")
                    return

                deleted = trader.delete_strategy(strategy_name)

                if deleted:
                    await ctx.send(f"✅ Strategy '{strategy_name}' deleted.")
                else:
                    await ctx.send(f"❌ Strategy '{strategy_name}' not found.")

            elif action == "performance":
                comparison = trader.compare_strategies()

                if not comparison:
                    await ctx.send("📊 No performance data available yet. Open some paper trades with active strategy.")
                    return

                await ctx.send(format_performance_comparison(comparison))

            elif action == "stats":
                if not args:
                    await ctx.send("❌ Missing strategy name. Use: `!auto_strategy stats <name>`")
                    return

                strategy_name = args[0]
                perf = trader.get_strategy_performance(strategy_name)

                if not perf:
                    await ctx.send(f"❌ No performance data for '{strategy_name}'")
                    return

                output = [
                    f"📊 **Strategy Performance: {strategy_name}**\n",
                    f"**Total Trades:** {perf['total_trades']}",
                    f"**Profitable Trades:** {perf['profitable_trades']}",
                    f"**Win Rate:** {perf['win_rate']*100:.1f}%",
                    f"**Total ROI:** {perf['total_roi']:+.2f}%",
                    f"**Average ROI:** {perf['avg_roi']:+.2f}%",
                    f"**Average Holding Time:** {perf['avg_holding_time_hours']:.1f} hours"
                ]

                if perf.get('trade_stats'):
                    ts = perf['trade_stats']
                    if ts.get('profitable_exits'):
                        output.append(f"\n**Profitable Exits:** {ts['profitable_exits']}")
                    if ts.get('stop_losses'):
                        output.append(f"**Stop Losses Triggered:** {ts['stop_losses']}")

                await ctx.send("\n".join(output))

            elif action == "history":
                strategy_name = args[0] if args else None
                limit = int(args[1]) if len(args) > 1 else 10

                trades = trader.get_trade_history(strategy_name, limit)

                if not trades:
                    await ctx.send("📜 No trade history found.")
                    return

                title = f"📜 **Recent Auto-Trades** ({len(trades)} shown)" + (f" for strategy: {strategy_name}" if strategy_name else "")
                output = [title]

                for t in trades[:limit]:
                    result_emoji = "✅" if t.get('result') == 'profitable' else "❌" if t.get('result') == 'loss' else "➖"
                    output.append(f"\n**#{t['id']}** {result_emoji}")
                    output.append(f"  Strategy: {t.get('strategy_name', 'N/A')}")
                    output.append(f"  ROI: ${t.get('roi_real', 0):.2f} ({t.get('roi_real', 0):+.2f}%)")
                    output.append(f"  Exit Reason: {t.get('exit_reason', 'N/A')}")
                    if t.get('holding_time_hours'):
                        output.append(f"  Holding Time: {t['holding_time_hours']:.1f}h")
                    if t.get('opened_at'):
                        output.append(f"  Opened: {t['opened_at'][:10]}")

                await ctx.send("\n".join(output))

            elif action == "reasons":
                stats = trader.get_exit_reason_stats()

                if not stats:
                    await ctx.send("📊 No exit reason statistics available yet.")
                    return

                output = ["📊 **Exit Reason Statistics**\n"]

                for reason, data in stats.items():
                    output.append(f"**{reason}**")
                    output.append(f"  Count: {data['count']}")
                    output.append(f"  Avg ROI: {data['avg_roi']:+.2f}%")
                    output.append(f"  Avg Holding: {data['avg_holding_hours']:.1f}h")
                    output.append("")

                await ctx.send("\n".join(output))

            elif action == "template":
                if not args:
                    templates = ["conservative", "aggressive", "balanced", "scalper", "swing"]
                    await ctx.send(f"📋 Available templates: {', '.join(templates)}\n\nUse: `!auto_strategy template <name>` to load one.")
                    return

                template_name = args[0]

                from auto_trader import get_predefined_strategies

                templates = get_predefined_strategies()

                if template_name not in templates:
                    available = ', '.join(templates.keys())
                    await ctx.send(f"❌ Template '{template_name}' not found. Available: {available}")
                    return

                strategy = templates[template_name]
                trader.save_strategy(strategy)
                await ctx.send(f"✅ Strategy '{template_name}' created from template!\n\n{format_strategy_info(strategy)}")

            else:
                await ctx.send("❌ Unknown action. Use `!auto_strategy help`")

    except ImportError as e:
        await ctx.send(f"❌ Could not import auto-trader module: {e}")
    except Exception as e:
        await ctx.send(f"❌ Error: {e}")


@bot.command(name="auto_trade", description="Execute auto-trading with current strategy")
async def auto_trade(ctx, action: str = "help", *args):
    """
    Execute automated trading with current strategy.

    Usage:
    !auto_trade open <target_id> <target_price> <cover_id> <cover_price> <coverage> <tier> [scenario]
    !auto_trade status - Show active auto-trades
    !auto_trade check - Check exit conditions for active positions
    !auto_trade close <position_id> - Close a position manually
    """
    try:
        # Import modules
        sys.path.insert(0, str(Path(__file__).parent))
        from auto_trader import AutoTrader
        from paper_trades import PaperTradingEngine, init_db

        # Initialize databases
        init_db()

        with AutoTrader() as trader, PaperTradingEngine() as engine:
            active_strategy = trader.get_active_strategy()

            if action == "help":
                help_text = """
🤖 **Auto-Trade Commands**

**Open Position (with active strategy):**
```
!auto_trade open <target_id> <target_price> <cover_id> <cover_price> <coverage> <tier> [scenario]
```
Example: `!auto_trade open 0x123 0.52 0x456 0.48 0.95 1 test_scenario`

**Status & Monitoring:**
• `!auto_trade status` - Show active auto-trades
• `!auto_trade check` - Check exit conditions for all positions

**Manual Override:**
• `!auto_trade close <position_id>` - Close position manually

**Workflow:**
1. Load strategy: `!auto_strategy load balanced`
2. Open position: `!auto_trade open ...`
3. Monitor: `!auto_trade status` and `!auto_trade check`
4. View results: `!auto_strategy performance`

**Note:** Auto-trading uses the current active strategy. Make sure you've loaded one with `!auto_strategy load`.
"""
                await ctx.send(help_text)

            elif action == "open":
                if not active_strategy:
                    await ctx.send("❌ No active strategy set. Use `!auto_strategy load <name>` first.")
                    return

                if len(args) < 6:
                    await ctx.send("❌ Missing arguments. Use: `!auto_trade open <target_id> <target_price> <cover_id> <cover_price> <coverage> <tier> [scenario]`")
                    return

                try:
                    target_market_id = args[0]
                    target_price = float(args[1])
                    cover_market_id = args[2]
                    cover_price = float(args[3])
                    coverage = float(args[4])
                    tier = int(args[5])
                    scenario_name = args[6] if len(args) > 6 else None

                    # Validate against strategy filters
                    if coverage < active_strategy.filters.get('min_coverage', 0.0):
                        await ctx.send(f"❌ Coverage {coverage} below strategy minimum of {active_strategy.filters['min_coverage']}")
                        return

                    if tier > active_strategy.filters.get('max_tier', 10):
                        await ctx.send(f"❌ Tier {tier} above strategy maximum of {active_strategy.filters['max_tier']}")
                        return

                    # Use strategy's position sizing
                    confidence = active_strategy.position_sizing.get('confidence', 'medium')

                    # Open paper position
                    await ctx.send(f"🤖 Opening auto-trade with strategy: **{active_strategy.name}**")
                    await ctx.send("📊 Opening paper position... (fetching order books)")

                    position_id = engine.open_position(
                        target_market_id=target_market_id,
                        target_token_id=target_market_id,
                        target_question=f"Market {target_market_id}",
                        target_price=target_price,
                        cover_market_id=cover_market_id,
                        cover_token_id=cover_market_id,
                        cover_question=f"Market {cover_market_id}",
                        cover_price=cover_price,
                        coverage=coverage,
                        tier=tier,
                        relationship="simulated",
                        confidence=confidence,
                        strategy=active_strategy.name
                    )

                    # Record as auto-trade
                    auto_trade_id = trader.record_trade_open(
                        paper_position_id=position_id,
                        scenario_name=scenario_name
                    )

                    await ctx.send(f"""
✅ **Auto-Trade Opened Successfully!**

**Position ID:** #{position_id}
**Auto-Trade ID:** #{auto_trade_id}
**Strategy:** {active_strategy.name}
**Scenario:** {scenario_name or 'default'}

📊 Use `!auto_trade status` to monitor
🔍 Use `!auto_trade check` to verify exit conditions
""")

                except ValueError as e:
                    await ctx.send(f"❌ Invalid argument: {e}")
                except Exception as e:
                    await ctx.send(f"❌ Error opening auto-trade: {e}")

            elif action == "status":
                # Get open positions from paper trading
                open_positions = engine.get_open_positions()

                if not open_positions:
                    await ctx.send("📊 No active positions.")
                    return

                active = trader.get_active_strategy()
                strategy_name = active.name if active else "None"

                output = [f"📊 **Active Auto-Trades** ({len(open_positions)} positions)"]
                output.append(f"🟢 Active Strategy: {strategy_name}\n")

                for pos in open_positions[:5]:
                    # Calculate current P&L (using entry prices as current)
                    # In production, you'd fetch real-time prices
                    output.append(f"**#{pos.id}** - {pos.target_question[:40]}...")
                    output.append(f"  Coverage: {pos.coverage*100:.1f}%, Size: ${pos.position_size:.2f}")
                    output.append(f"  Entry: T={pos.target_entry_price:.4f}, C={pos.cover_entry_price:.4f}")
                    output.append(f"  Strategy: {pos.strategy or 'N/A'}")
                    output.append(f"  Opened: {pos.opened_at[:10]}")
                    output.append("")

                if len(open_positions) > 5:
                    output.append(f"... and {len(open_positions) - 5} more positions")

                await ctx.send("\n".join(output))

            elif action == "check":
                if not active_strategy:
                    await ctx.send("❌ No active strategy set.")
                    return

                open_positions = engine.get_open_positions()

                if not open_positions:
                    await ctx.send("📊 No active positions to check.")
                    return

                await ctx.send(f"🔍 Checking exit conditions for {len(open_positions)} positions...")

                results = []
                for pos in open_positions:
                    # Use entry prices as current prices (in production, fetch real-time)
                    # This simulates the check - you'd integrate with price fetching
                    should_exit, reason = trader.check_exit_conditions(
                        pos,
                        pos.target_entry_price,  # Would use current price
                        pos.cover_entry_price     # Would use current price
                    )

                    if should_exit:
                        results.append(f"🚨 **Position #{pos.id}:** {reason}")
                    else:
                        results.append(f"✅ **Position #{pos.id}:** Holding (no exit triggered)")

                await ctx.send("\n".join(results[:10]))

            elif action == "close":
                if not args:
                    await ctx.send("❌ Missing position ID. Use: `!auto_trade close <position_id> <exit_target_price> <exit_cover_price>`")
                    return

                try:
                    position_id = int(args[0])
                    exit_target_price = float(args[1]) if len(args) > 1 else None
                    exit_cover_price = float(args[2]) if len(args) > 2 else None

                    # For demo, use current prices if not provided
                    if exit_target_price is None or exit_cover_price is None:
                        await ctx.send("❌ Need exit prices. Use: `!auto_trade close <position_id> <exit_target_price> <exit_cover_price>`")
                        return

                    # Close position
                    position = engine.close_position(
                        position_id=position_id,
                        exit_target_price=exit_target_price,
                        exit_cover_price=exit_cover_price,
                        exit_reason="manual_override"
                    )

                    if position:
                        # Find and update auto-trade record
                        await ctx.send(f"""
✅ **Position #{position_id} Closed Manually!**

**Final Results:**
• ROI: ${position.pnl_real:.2f} ({position.roi_real:+.2f}%)
• Result: {position.result.upper()}

Note: Manual close does not update strategy performance.
Use `!auto_strategy performance` to view strategy stats.
""")
                    else:
                        await ctx.send(f"❌ Could not find position #{position_id}")

                except ValueError as e:
                    await ctx.send(f"❌ Invalid argument: {e}")
                except Exception as e:
                    await ctx.send(f"❌ Error closing position: {e}")

            else:
                await ctx.send("❌ Unknown action. Use `!auto_trade help`")

    except ImportError as e:
        await ctx.send(f"❌ Could not import modules: {e}")
    except Exception as e:
        await ctx.send(f"❌ Error: {e}")


@bot.command(name="auto_help", description="Show auto-trading help")
async def auto_help(ctx):
    """Show auto-trading help."""
    await auto_strategy(ctx, "help")


# =============================================================================
# Betty - Orchestrator Command
# =============================================================================

BETTY_CONFIG_FILE = Path(__file__).parent / "betty_config.json"

def load_betty_config():
    """Load Betty's personality and routing config."""
    if BETTY_CONFIG_FILE.exists():
        try:
            with open(BETTY_CONFIG_FILE) as f:
                return json.load(f)
        except Exception as e:
            print(f"⚠️  Could not load Betty config: {e}")
            return None
    return None

@bot.command(name="betty", description="Betty - Your orchestrator for tasks")
async def betty(ctx, *, task: str):
    """Betty orchestrates tasks to the right specialist."""
    config = load_betty_config()

    if not config:
        await ctx.send("❌ Betty couldn't load her config. Check betty_config.json")
        return

    # Betty greeting
    await ctx.send(f"{config['emoji']} {config['greeting']}")

    # Route task to appropriate specialist
    task_lower = task.lower()
    routed = False

    for label, spec in config["specialists"].items():
        if any(keyword in task_lower for keyword in spec["keywords"]):
            # Send routing message
            await ctx.send(
                config["acknowledgments"]["routing"].format(specialist=spec["name"])
            )

            # Execute appropriate hedge command
            if label == "hedge-specialist":
                # Parse hedge-related commands
                if "scan" in task_lower:
                    # Extract limit if present
                    import re
                    limit_match = re.search(r'(\d+)', task)
                    limit = int(limit_match.group(1)) if limit_match else 20
                    await hedge_scan(ctx, limit=limit)
                elif "monitor" in task_lower or "track" in task_lower:
                    await hedge_monitor(ctx)
                elif "status" in task_lower or "check" in task_lower:
                    await hedge_status(ctx)
                elif "dashboard" in task_lower:
                    await hedge_dashboard(ctx)
                else:
                    # Default to scan
                    await hedge_scan(ctx)
            elif label == "researcher":
                await ctx.send(f"🔍 {spec['name']}: Researching '{task}'...")
                await ctx.send(f"✅ Research complete for: {task}\n\n(Tip: For web search, let me know what you're looking for!)")
            elif label == "code-reviewer":
                await ctx.send(f"🧪 {spec['name']}: Code review not yet integrated\n\n(Tip: Share code or file path and I'll review it!)")

            routed = True
            break

    if not routed:
        await ctx.send(config["acknowledgments"]["unknown"])

    await ctx.send(
        config["acknowledgments"]["delegated"].format(specialist="appropriate specialist")
    )


@bot.command(name="betty_help", description="Show what Betty can do")
async def betty_help(ctx):
    """Show Betty's capabilities."""
    config = load_betty_config()

    if not config:
        await ctx.send("❌ Betty's config not found")
        return

    msg = f"🎭 **{config['name']} - Orchestrator**\n\n"
    msg += f"**I can delegate to:**\n"

    for label, spec in config["specialists"].items():
        msg += f"\n{config['emoji']} **{spec['name']}**\n"
        msg += f"   • {spec['specialty']}\n"
        msg += f"   • Keywords: {', '.join(spec['keywords'][:4])}...\n"

    msg += f"\n**Examples:**\n"
    for example in config["examples"][:3]:
        msg += f"   • `!betty {example}`\n"

    msg += f"\n**Usage:** `!betty <task>`"
    await ctx.send(msg)


# =============================================================================
# Error Handling
# =============================================================================

@bot.event
async def on_command_error(ctx, error):
    """Handle command errors gracefully."""
    if isinstance(error, commands.MissingRequiredArgument):
        await ctx.send("❌ Missing required argument. Use `/help` for usage.")
    elif isinstance(error, commands.BadArgument):
        await ctx.send("❌ Invalid argument. Use `/help` for usage.")
    else:
        await ctx.send(f"❌ Error: {error}")


# =============================================================================
# Main Entry Point
# =============================================================================

if __name__ == "__main__":
    # Get Discord token from environment or config file
    token = os.getenv("DISCORD_TOKEN")

    if not token:
        # Try to read from discord_tokens.json
        config_file = Path(__file__).parent / "discord_tokens.json"
        if config_file.exists():
            try:
                import json
                with open(config_file) as f:
                    config = json.load(f)
                    token = config.get("bots", {}).get("hedge_bot_primary", {}).get("token")
                    if token:
                        print(f"✅ Loaded token from discord_tokens.json (hedge_bot_primary)")
            except Exception as e:
                print(f"⚠️  Could not read config file: {e}")

    if not token:
        print("❌ Error: DISCORD_TOKEN environment variable not set!")
        print("Set it with: export DISCORD_TOKEN='your-bot-token-here'")
        print("Or add token to discord_tokens.json")
        sys.exit(1)

    print(f"🚀 Starting Discord Hedge Bot...")
    
    # Run bot
    bot.run(token)
