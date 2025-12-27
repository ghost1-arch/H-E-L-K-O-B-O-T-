import discord
from discord.ext import commands
from discord import app_commands
from datetime import datetime
import database  # Make sure database.py is at the project root (not in cogs)
db = database.db

class Sync(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def ensure_table(self):
        # Ensure the sync log table exists
        await db.conn.execute("""
            CREATE TABLE IF NOT EXISTS command_sync_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER,
                user_id INTEGER,
                sync_mode TEXT,
                success INTEGER DEFAULT 1,
                details TEXT,
                synced_count INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        await db.conn.commit()

    @commands.Cog.listener()
    async def on_ready(self):
        # Auto guild sync on ready so slash commands always appear
        try:
            for guild in self.bot.guilds:
                await self.bot.tree.sync(guild=guild)
            print("Slash commands auto-synced to all guilds!")
        except Exception as e:
            print(f"Slash command sync failed: {e}")

    @app_commands.command(name="sync", description="🔁 Synchronize HelkoBot's slash commands and log it to the database")
    @app_commands.describe(
        mode="Choose synchronization mode: global, guild, copyglobal, or clear"
    )
    @app_commands.choices(mode=[
        app_commands.Choice(name="Guild Only", value="guild"),
        app_commands.Choice(name="Global", value="global"),
        app_commands.Choice(name="Copy Global To Guild", value="copyglobal"),
        app_commands.Choice(name="Clear Guild Commands", value="clear"),
    ])
    @app_commands.checks.has_permissions(administrator=True)
    async def sync(self, interaction: discord.Interaction, mode: app_commands.Choice[str]):
        await self.ensure_table()
        await interaction.response.defer(ephemeral=True)

        embed_processing = discord.Embed(
            title="🔁 Syncing Commands...",
            description=f"Mode selected: **{mode.name}**",
            color=discord.Color.blurple(),
            timestamp=datetime.utcnow()
        )
        embed_processing.add_field(
            name="Processing ⚙️",
            value="Sync process started. Please wait...",
            inline=False
        )
        embed_processing.set_footer(
            text=f"Requested by {interaction.user.name}",
            icon_url=interaction.user.display_avatar.url
        )
        await interaction.followup.send(embed=embed_processing)

        try:
            synced = []

            if mode.value == "guild":
                synced = await self.bot.tree.sync(guild=interaction.guild)
                desc = f"✅ Synced {len(synced)} commands **to this guild only** 🏠"
                color = discord.Color.green()
            elif mode.value == "global":
                synced = await self.bot.tree.sync()
                desc = f"🌍 Synced {len(synced)} commands **globally**"
                color = discord.Color.gold()
            elif mode.value == "copyglobal":
                self.bot.tree.copy_global_to(guild=interaction.guild)
                synced = await self.bot.tree.sync(guild=interaction.guild)
                desc = f"🔁 Copied global commands and synced {len(synced)} to this guild"
                color = discord.Color.orange()
            elif mode.value == "clear":
                self.bot.tree.clear_commands(guild=interaction.guild)
                await self.bot.tree.sync(guild=interaction.guild)
                desc = "🧹 Cleared **all commands** from this guild registry"
                synced = []
                color = discord.Color.red()

            # Log sync success in database
            await db.conn.execute("""
                INSERT INTO command_sync_log (guild_id, user_id, sync_mode, success, details, synced_count)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                interaction.guild.id if interaction.guild else None,
                interaction.user.id,
                mode.value,
                1,
                desc,
                len(synced)
            ))
            await db.conn.commit()

            embed_done = discord.Embed(
                title="✅ Sync Complete",
                description=f"**HelkoBot** synchronization successful!\n{desc}",
                color=color,
                timestamp=datetime.utcnow()
            )
            embed_done.add_field(name="🧩 Total Commands", value=f"`{len(synced)}`", inline=True)
            embed_done.add_field(name="💡 Mode", value=f"`{mode.name}`", inline=True)
            embed_done.add_field(name="📆 Logged", value="Saved in database successfully 📦", inline=False)
            embed_done.set_thumbnail(url=interaction.guild.icon.url if interaction.guild.icon else None)
            embed_done.set_footer(
                text=f"Requested by {interaction.user.name}",
                icon_url=interaction.user.display_avatar.url
            )
            await interaction.followup.send(embed=embed_done)

        except Exception as e:
            await db.conn.execute("""
                INSERT INTO command_sync_log (guild_id, user_id, sync_mode, success, details)
                VALUES (?, ?, ?, 0, ?)
            """, (
                interaction.guild.id if interaction.guild else None,
                interaction.user.id,
                mode.value,
                str(e)
            ))
            await db.conn.commit()

            embed_error = discord.Embed(
                title="❌ Sync Failed",
                description="An error occurred while syncing commands!",
                color=discord.Color.red(),
                timestamp=datetime.utcnow()
            )
            embed_error.add_field(name="⚠️ Error Type", value=f"`{type(e).__name__}`", inline=True)
            embed_error.add_field(name="📋 Details", value=f"``````", inline=False)
            embed_error.set_footer(
                text=f"Requested by {interaction.user.name}",
                icon_url=interaction.user.display_avatar.url
            )
            await interaction.followup.send(embed=embed_error, ephemeral=True)

    @app_commands.command(name="syncstatus", description="📊 View recent HelkoBot slash command sync logs")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def sync_status(self, interaction: discord.Interaction):
        await self.ensure_table()

        async with db.conn.execute("""
            SELECT sync_mode, success, synced_count, details, created_at
            FROM command_sync_log
            WHERE guild_id = ?
            ORDER BY created_at DESC LIMIT 5
        """, (interaction.guild.id,)) as cursor:
            rows = await cursor.fetchall()

        if not rows:
            embed = discord.Embed(
                title="📭 No Sync Records Found",
                description="No sync operations have been logged for this server yet.",
                color=discord.Color.light_grey()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        embed = discord.Embed(
            title="🧾 Recent Slash Command Sync Logs",
            description=f"Latest synchronization history for **{interaction.guild.name}**",
            color=discord.Color.blurple(),
            timestamp=datetime.utcnow()
        )
        for row in rows:
            mode, success, count, details, date = row
            status = "✅ Success" if success else "❌ Failed"
            embed.add_field(
                name=f"{status} — {mode.upper()} ({count} cmds)",
                value=f"**Time:** {date}\n**Details:** {details[:100]}",
                inline=False
            )

        embed.set_footer(
            text=f"Requested by {interaction.user.name}",
            icon_url=interaction.user.display_avatar.url
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

# This must be at the end of your cog file!
async def setup(bot: commands.Bot):
    await bot.add_cog(Sync(bot))

