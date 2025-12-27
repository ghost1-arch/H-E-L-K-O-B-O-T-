import discord
from discord.ext import commands, tasks
import asyncio
import random

class Giveaway(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command()
    async def giveaway(self, ctx, seconds: int, *, prize):
        embed = discord.Embed(title="Giveaway!", description=prize)
        embed.set_footer(text=f"Ends in {seconds} seconds")
        message = await ctx.send(embed=embed)
        await message.add_reaction("🎉")

        await asyncio.sleep(seconds)

        message = await ctx.channel.fetch_message(message.id)
        users = set()

        for reaction in message.reactions:
            if str(reaction.emoji) == "🎉":
                users = await reaction.users().flatten()

        users = [user for user in users if not user.bot]

        if users:
            winner = random.choice(users)
            await ctx.send(f"Congratulations {winner.mention}! You won the giveaway for {prize}!")
        else:
            await ctx.send("No valid entries, giveaway canceled.")

    @discord.app_commands.command(name="giveawaystatus", description="Check Giveaway system status")
    async def giveaway_status(self, interaction: discord.Interaction):
        await interaction.response.send_message(
            "✅ Giveaway system is active and ready to host events!", ephemeral=True
        )

async def setup(bot):
    await bot.add_cog(Giveaway(bot))

