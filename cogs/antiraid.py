import discord
from discord.ext import commands
from datetime import datetime

class AntiRaid(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.join_times = {}  # key: guild_id, value: list of datetimes

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        guild_id = member.guild.id
        now = datetime.utcnow()

        self.join_times.setdefault(guild_id, []).append(now)

        # Alert if too many joins in a short period (example: 5 in 10 seconds)
        self.join_times[guild_id] = [
            t for t in self.join_times[guild_id] if (now - t).seconds < 10
        ]

        if len(self.join_times[guild_id]) >= 5:
            channel = member.guild.system_channel
            if channel:
                await channel.send(
                    "Possible raid detected: Many joins in a short period!"
                )

    @discord.app_commands.command(name="antiraidstatus", description="Check AntiRaid status")
    async def antiraid_status(self, interaction: discord.Interaction):
        guild_id = interaction.guild_id
        total_joins = len(self.join_times.get(guild_id, []))
        await interaction.response.send_message(
            f"✅ AntiRaid is active.\nRecent joins in last 10s: {total_joins}", ephemeral=True
        )

async def setup(bot: commands.Bot):
    await bot.add_cog(AntiRaid(bot))


