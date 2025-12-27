import discord
from discord.ext import commands
from discord import app_commands
import math

afk_users = {}  # user_id: reason
xp_data = {}    # user_id: {"xp": int, "level": int}

def create_level_embed(user: discord.User, xp: int, level: int):
    embed = discord.Embed(
        title=f"{user.name}'s Level Stats",
        description="Here is your current XP and level information!",
        color=discord.Color.blurple()
    )
    embed.set_thumbnail(url=user.avatar.url if user.avatar else user.default_avatar.url)
    embed.add_field(name="Level", value=f"**{level}**", inline=True)
    embed.add_field(name="XP", value=f"**{xp}** XP", inline=True)

    # Progress bar towards next level
    xp_for_next_level = (level ** 2) * 50
    xp_into_level = xp - ((level - 1) ** 2) * 50
    progress = int((xp_into_level / xp_for_next_level) * 20)
    progress_bar = "█" * progress + "░" * (20 - progress)
    embed.add_field(name="Progress to Next Level", value=f"{progress_bar} ({xp_into_level} / {xp_for_next_level})", inline=False)

    embed.set_footer(text="Keep chatting to earn more XP and level up!")
    return embed

class BotFeatures(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="afk", description="Set your AFK status.")
    async def afk(self, interaction: discord.Interaction, reason: str = "AFK"):
        afk_users[interaction.user.id] = reason
        await interaction.response.send_message(f"You're now AFK: {reason}", ephemeral=True)

    @app_commands.command(name="level", description="Check your XP and level.")
    async def level(self, interaction: discord.Interaction):
        user = interaction.user
        user_data = xp_data.get(user.id, {"xp": 0, "level": 1})
        embed = create_level_embed(user, user_data["xp"], user_data["level"])
        await interaction.response.send_message(embed=embed)

    def add_xp(self, user_id, amount):
        user = xp_data.setdefault(user_id, {"xp": 0, "level": 1})
        user["xp"] += amount
        new_level = int(math.sqrt(user["xp"] // 50)) + 1
        if new_level > user["level"]:
            user["level"] = new_level
            return True, new_level
        return False, user["level"]

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot:
            return

        # Remove AFK if user sends a message
        if message.author.id in afk_users:
            del afk_users[message.author.id]
            await message.channel.send(f"{message.author.mention} is no longer AFK!")

        # Notify if mentioned user is AFK
        for user_id, reason in afk_users.items():
            if f"<@{user_id}>" in message.content:
                await message.channel.send(f"<@{user_id}> is AFK: {reason}")

        # Add XP for messages
        leveled_up, new_level = self.add_xp(message.author.id, amount=10)
        if leveled_up:
            await message.channel.send(f"{message.author.mention} leveled up to {new_level}!")

async def setup(bot):
    await bot.add_cog(BotFeatures(bot))
