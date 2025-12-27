import discord
from discord.ext import commands
from collections import defaultdict
import asyncio

class Security(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.action_counts = defaultdict(lambda: defaultdict(int))
        self.action_limits = {
            "ban": 3,
            "channel_delete": 2,
            "role_delete": 2
        }
        self.locked_guilds = set()  # To track locked guilds

    async def log_action(self, guild: discord.Guild, message: str):
        log_channel = discord.utils.get(guild.text_channels, name="mod-logs")
        if log_channel:
            await log_channel.send(message)

    async def lock_server(self, guild: discord.Guild):
        # Lock server by disabling @everyone permission to send messages
        if guild.id in self.locked_guilds:
            return
        for channel in guild.text_channels:
            await channel.set_permissions(guild.default_role, send_messages=False)
        self.locked_guilds.add(guild.id)
        await self.log_action(guild, "🚨 Server locked due to suspicious activity.")

    async def unlock_server(self, guild: discord.Guild):
        if guild.id not in self.locked_guilds:
            return
        for channel in guild.text_channels:
            await channel.set_permissions(guild.default_role, send_messages=True)
        self.locked_guilds.remove(guild.id)
        await self.log_action(guild, "✅ Server unlocked.")

    async def check_audit_log(self, guild: discord.Guild, action_type: str, target_id: int, limit:int):
        async for entry in guild.audit_logs(limit=limit, action=getattr(discord.AuditLogAction, action_type)):
            if entry.target.id == target_id:
                self.action_counts[guild.id][entry.user.id] += 1
                count = self.action_counts[guild.id][entry.user.id]
                if count >= self.action_limits.get(action_type.lower(), 5):
                    await self.lock_server(guild)
                    await self.log_action(
                        guild,
                        f"User {entry.user} performed {count} {action_type} actions and triggered server lock."
                    )
                break

    @commands.Cog.listener()
    async def on_member_ban(self, guild, user):
        await self.check_audit_log(guild, "ban", user.id, 5)

    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel):
        await self.check_audit_log(channel.guild, "channel_delete", channel.id, 5)

    @commands.Cog.listener()
    async def on_guild_role_delete(self, role):
        await self.check_audit_log(role.guild, "role_delete", role.id, 5)

    @commands.Cog.listener()
    async def on_member_remove(self, member):
        # Optional: Detect suspicious member leaves or kicks via audit log
        pass

async def setup(bot):
    await bot.add_cog(Security(bot))


