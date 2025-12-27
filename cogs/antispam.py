import discord
from discord.ext import commands
from collections import defaultdict
import time

class AntiSpam(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.user_messages = defaultdict(list)

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot:
            return

        now = time.time()
        self.user_messages[message.author.id].append(now)

        # Remove messages older than 5 seconds
        self.user_messages[message.author.id] = [
            t for t in self.user_messages[message.author.id] if now - t < 5
        ]

        if len(self.user_messages[message.author.id]) > 5:
            await message.channel.send(f"{message.author.mention}, please stop spamming.")
            await message.delete()

    @discord.app_commands.command(name="antispamstatus", description="Check AntiSpam system status")
    async def antispam_status(self, interaction: discord.Interaction):
        active_users = len([u for u, msgs in self.user_messages.items() if msgs])
        await interaction.response.send_message(
            f"✅ AntiSpam is active.\nCurrently tracking {active_users} users.", ephemeral=True
        )

async def setup(bot):
    await bot.add_cog(AntiSpam(bot))

