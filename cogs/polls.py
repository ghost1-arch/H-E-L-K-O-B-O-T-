import discord
from discord.ext import commands

class Polls(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command()
    async def poll(self, ctx, *, question):
        embed = discord.Embed(
            title="📊 New Poll",
            description=question,
            color=discord.Color.blue()
        )
        embed.set_footer(text=f"Poll created by {ctx.author.display_name}", icon_url=ctx.author.avatar.url if ctx.author.avatar else None)
        embed.timestamp = ctx.message.created_at

        message = await ctx.send(embed=embed)
        await message.add_reaction("👍")
        await message.add_reaction("👎")

    @discord.app_commands.command(name="poll", description="Create a new poll")
    async def poll_slash(self, interaction: discord.Interaction, question: str):
        embed = discord.Embed(
            title="📊 New Poll",
            description=question,
            color=discord.Color.blue()
        )
        embed.set_footer(text=f"Poll created by {interaction.user.display_name}", icon_url=interaction.user.avatar.url if interaction.user.avatar else None)
        embed.timestamp = interaction.created_at

        message = await interaction.channel.send(embed=embed)
        await message.add_reaction("👍")
        await message.add_reaction("👎")

        await interaction.response.send_message("Poll created successfully!", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Polls(bot))

