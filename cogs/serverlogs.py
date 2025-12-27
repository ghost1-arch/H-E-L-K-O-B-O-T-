import discord
from discord.ext import commands
from database import db  # Make sure init_database is called at bot startup

class ServerLogs(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member):
        log_channel = discord.utils.get(member.guild.text_channels, name="mod-logs")
        msg = f"✅ {member.mention} joined the server."
        if log_channel:
            await log_channel.send(msg)
        await db.log_server_event(member.guild.id, member.id, "join", msg)

    @commands.Cog.listener()
    async def on_member_ban(self, guild, user):
        log_channel = discord.utils.get(guild.text_channels, name="mod-logs")
        msg = f"🚫 {user.mention} was banned from the server."
        if log_channel:
            await log_channel.send(msg)
        await db.log_server_event(guild.id, user.id, "ban", msg)

    @commands.Cog.listener()
    async def on_member_remove(self, member):
        log_channel = discord.utils.get(member.guild.text_channels, name="mod-logs")
        msg = f"❌ {member.display_name} left the server."
        if log_channel:
            await log_channel.send(msg)
        await db.log_server_event(member.guild.id, member.id, "leave", msg)

    @discord.app_commands.command(name="serverinfo", description="Get detailed server info and send to mod-logs")
    async def serverinfo(self, interaction: discord.Interaction):
        guild = interaction.guild
        log_channel = discord.utils.get(guild.text_channels, name="mod-logs")
        if not log_channel:
            await interaction.response.send_message("❌ Mod-logs channel not found.", ephemeral=True)
            return

        total_members = guild.member_count
        total_roles = len(guild.roles)
        total_channels = len(guild.channels)
        text_channels = len(guild.text_channels)
        voice_channels = len(guild.voice_channels)
        region = str(getattr(guild, 'region', 'N/A'))  # region deprecated
        owner = guild.owner.mention if guild.owner else "Unknown"

        embed = discord.Embed(
            title=f"📊 Server Information - {guild.name}",
            description=f"Requested by {interaction.user.mention}",
            color=discord.Color.blue(),
            timestamp=interaction.created_at
        )
        embed.set_thumbnail(url=guild.icon.url if guild.icon else None)
        embed.add_field(name="Owner", value=owner, inline=True)
        embed.add_field(name="Total Members", value=str(total_members), inline=True)
        embed.add_field(name="Total Roles", value=str(total_roles), inline=True)
        embed.add_field(name="Total Channels", value=str(total_channels), inline=True)
        embed.add_field(name="Text Channels", value=str(text_channels), inline=True)
        embed.add_field(name="Voice Channels", value=str(voice_channels), inline=True)
        embed.add_field(name="Region", value=region, inline=True)
        embed.add_field(name="Server Created", value=guild.created_at.strftime("%Y-%m-%d %H:%M:%S"), inline=True)

        await log_channel.send(embed=embed)
        await db.log_server_event(
            guild.id,
            interaction.user.id,
            "serverinfo",
            f"Sent server info embed to mod-logs channel by {interaction.user.mention}"
        )
        await interaction.response.send_message(f"✅ Server info sent to {log_channel.mention}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(ServerLogs(bot))




