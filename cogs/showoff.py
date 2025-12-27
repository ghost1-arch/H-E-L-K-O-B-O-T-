import discord
from discord.ext import commands

class Showoff(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot:
            return
        
        # Check if the bot was mentioned in the message
        if self.bot.user in message.mentions:
            bot_avatar_url = self.bot.user.avatar.url if self.bot.user.avatar else self.bot.user.default_avatar.url
            embed = discord.Embed(
                title="✨ HelkoBot is here! ✨",
                description=(
                    "Who dared to ping me? 😎\nReady for action — showcasing all my cool features!\n\n"
                    "**Try slash commands, explore my moderation tools, or get custom GIF banners.**"
                ),
                color=discord.Color.blue()
            )
            embed.set_thumbnail(url=bot_avatar_url) # Dynamically use bot avatar
            embed.add_field(name="Features", value="• Fast moderation\n• Fun auto-replies\n• Security & anti-raid\n• Custom banners & logos", inline=False)
            embed.set_footer(text="GHOST 👻 | HelkoBot", icon_url=bot_avatar_url)
            await message.channel.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Showoff(bot))
