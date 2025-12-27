from discord.ext import commands
import discord

class Infractions(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.points = {}

    @commands.command()
    async def warn(self, ctx, member: commands.MemberConverter, *, reason="No reason provided"):
        self.points[member.id] = self.points.get(member.id, 0) + 1
        warning_emoji = "⚠️"
        points_emoji = "🔢"
        mod_emoji = "🛡️"
        
        embed = discord.Embed(
            title=f"{warning_emoji} User Warned!",
            description=f"{member.mention} has been warned.",
            color=discord.Color.red()
        )
        embed.add_field(name=f"Reason 📝", value=reason, inline=False)
        embed.add_field(name=f"{points_emoji} Total Points", value=str(self.points[member.id]), inline=True)
        embed.add_field(name=f"{mod_emoji} Warned by", value=ctx.author.mention, inline=True)
        embed.set_footer(text=f"User ID: {member.id}")
        embed.timestamp = ctx.message.created_at
        await ctx.send(embed=embed)

    @discord.app_commands.command(name="warn", description="Check Infractions system status")
    async def warn_status(self, interaction: discord.Interaction):
        total_warned = len(self.points)
        await interaction.response.send_message(
            f"✅ Infractions system is active.\nTotal warned users: {total_warned}",
            ephemeral=True
        )

async def setup(bot):
    await bot.add_cog(Infractions(bot))

