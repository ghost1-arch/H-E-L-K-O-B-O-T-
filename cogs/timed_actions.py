import discord
from discord.ext import commands
from discord import app_commands
import asyncio

class TimedActions(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # SLASH COMMAND: /mute
    @app_commands.command(name="mute", description="Mute a member for a set duration (e.g., 10m, 2h, 30s)")
    async def mute_slash(self, interaction: discord.Interaction, member: discord.Member, duration: str):
        mute_role = discord.utils.get(interaction.guild.roles, name="Muted")
        if not mute_role:
            mute_role = await interaction.guild.create_role(name="Muted")
            for channel in interaction.guild.channels:
                await channel.set_permissions(mute_role, speak=False, send_messages=False)

        valid_units = {"s": 1, "m": 60, "h": 3600}
        # Validate user input
        if len(duration) < 2 or duration[-1].lower() not in valid_units or not duration[:-1].isdigit():
            await interaction.response.send_message(
                "Invalid duration format. Use like `30s`, `10m`, `2h` (seconds, minutes, hours).", ephemeral=True
            )
            return

        unit = duration[-1].lower()
        time_value = int(duration[:-1])
        seconds = time_value * valid_units[unit]

        await member.add_roles(mute_role)

        mute_emoji = "🔇"
        timer_emoji = "⏰"
        staff_emoji = "🛡️"

        embed = discord.Embed(
            title=f"{mute_emoji} User Muted",
            description=f"{member.mention} has been muted.",
            color=discord.Color.orange()
        )
        embed.add_field(name=f"{timer_emoji} Duration", value=duration, inline=True)
        embed.add_field(name=f"{staff_emoji} Muted by", value=interaction.user.mention, inline=True)
        embed.set_footer(text=f"User ID: {member.id}")
        embed.timestamp = discord.utils.utcnow()
        await interaction.response.send_message(embed=embed)

        try:
            dm_embed = discord.Embed(
                title=f"{mute_emoji} You were muted!",
                description=f"You have been muted in **{interaction.guild.name}** by {interaction.user.mention}.",
                color=discord.Color.orange()
            )
            dm_embed.add_field(name="Duration", value=duration, inline=True)
            dm_embed.add_field(name="Reason", value="Please follow the server rules.", inline=False)
            dm_embed.set_footer(text=f"Moderator: {interaction.user}")
            dm_embed.timestamp = discord.utils.utcnow()
            await member.send(embed=dm_embed)
        except Exception:
            pass

        await asyncio.sleep(seconds)
        if mute_role in member.roles:
            await member.remove_roles(mute_role)
            unmute_emoji = "🔈"
            embed = discord.Embed(
                title=f"{unmute_emoji} User Unmuted",
                description=f"{member.mention} has been unmuted after {duration}.",
                color=discord.Color.green()
            )
            embed.add_field(name="✅ Status", value="Unmuted", inline=True)
            embed.add_field(name=f"{staff_emoji} Action by", value=interaction.client.user.mention, inline=True)
            embed.set_footer(text=f"User ID: {member.id}")
            embed.timestamp = discord.utils.utcnow()
            await interaction.channel.send(embed=embed)

            try:
                dm_embed = discord.Embed(
                    title=f"{unmute_emoji} You were unmuted!",
                    description=f"You have been unmuted in **{interaction.guild.name}** after {duration}.",
                    color=discord.Color.green()
                )
                dm_embed.set_footer(text="Server System")
                dm_embed.timestamp = discord.utils.utcnow()
                await member.send(embed=dm_embed)
            except Exception:
                pass

    # SLASH COMMAND: /unmute
    @app_commands.command(name="unmute", description="Unmute a member")
    async def unmute_slash(self, interaction: discord.Interaction, member: discord.Member):
        mute_role = discord.utils.get(interaction.guild.roles, name="Muted")
        if not mute_role:
            await interaction.response.send_message("No mute role found.", ephemeral=True)
            return
        if mute_role not in member.roles:
            await interaction.response.send_message(f"{member.mention} is not muted.", ephemeral=True)
            return
        await member.remove_roles(mute_role)
        unmute_emoji = "🔈"
        staff_emoji = "🛡️"
        embed = discord.Embed(
            title=f"{unmute_emoji} User Unmuted",
            description=f"{member.mention} has been unmuted.",
            color=discord.Color.green()
        )
        embed.add_field(name="✅ Status", value="Unmuted", inline=True)
        embed.add_field(name=f"{staff_emoji} Unmuted by", value=interaction.user.mention, inline=True)
        embed.set_footer(text=f"User ID: {member.id}")
        embed.timestamp = discord.utils.utcnow()
        await interaction.response.send_message(embed=embed)

        try:
            dm_embed = discord.Embed(
                title=f"{unmute_emoji} You were unmuted!",
                description=f"You have been unmuted in **{interaction.guild.name}**.",
                color=discord.Color.green()
            )
            dm_embed.set_footer(text=f"Moderator: {interaction.user}")
            dm_embed.timestamp = discord.utils.utcnow()
            await member.send(embed=dm_embed)
        except Exception:
            pass

    async def cog_load(self):
        # No manual registration of classic commands. Only slash commands are registered.
        pass

async def setup(bot):
    await bot.add_cog(TimedActions(bot))








