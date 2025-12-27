import discord
from discord.ext import commands
from discord import app_commands, Interaction, Member, VoiceChannel, Guild
from typing import Optional

class VoiceDrag(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="drag", description="Drag a member to another voice channel")
    @app_commands.describe(
        member="Member to drag",
        target_channel="Target voice channel to move member to"
    )
    async def drag(
        self,
        interaction: Interaction,
        member: Member,
        target_channel: VoiceChannel
    ):
        if not interaction.user.guild_permissions.move_members:
            await interaction.response.send_message("You lack permission to move members.", ephemeral=True)
            return

        if member.voice and target_channel:
            await member.move_to(target_channel)
            await interaction.response.send_message(
                f"✅ Moved **{member.display_name}** to **{target_channel.name}**.",
                ephemeral=False
            )
        else:
            await interaction.response.send_message(
                "Member is not in a voice channel or target channel not found.",
                ephemeral=True
            )

    @app_commands.command(name="selfdrag", description="Move yourself to another voice channel")
    @app_commands.describe(target_channel="Voice channel to move yourself into")
    async def selfdrag(
        self,
        interaction: Interaction,
        target_channel: VoiceChannel
    ):
        member: Member = interaction.user
        if member.voice and target_channel:
            await member.move_to(target_channel)
            await interaction.response.send_message(
                f"✅ You moved yourself to **{target_channel.name}**.",
                ephemeral=True
            )
        else:
            await interaction.response.send_message(
                "You are not in a voice channel or target channel not found.",
                ephemeral=True
            )

    @app_commands.command(name="massdrag", description="Drag all members from one voice channel to another")
    @app_commands.describe(
        source_channel="Voice channel to drag members from",
        target_channel="Voice channel to drag members to"
    )
    async def massdrag(
        self,
        interaction: Interaction,
        source_channel: VoiceChannel,
        target_channel: VoiceChannel
    ):
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("Only administrators can mass drag.", ephemeral=True)
            return

        moved_count = 0
        for member in source_channel.members:
            if member.voice is not None:
                try:
                    await member.move_to(target_channel)
                    moved_count += 1
                except Exception as e:
                    pass  # Optionally log errors

        await interaction.response.send_message(
            f"✅ Moved **{moved_count}** members from **{source_channel.name}** to **{target_channel.name}**.",
            ephemeral=False
        )

    @app_commands.command(name="dragall", description="Drag all voice members in a server to a specific voice channel")
    @app_commands.describe(target_channel="Voice channel to drag everyone into")
    async def dragall(
        self,
        interaction: Interaction,
        target_channel: VoiceChannel
    ):
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("Only administrators can drag all.", ephemeral=True)
            return

        guild: Guild = interaction.guild
        moved_count = 0
        for member in guild.members:
            if member.voice is not None:
                try:
                    await member.move_to(target_channel)
                    moved_count += 1
                except Exception:
                    pass

        await interaction.response.send_message(
            f"✅ Moved **{moved_count}** members in the server to **{target_channel.name}**.",
            ephemeral=False
        )

async def setup(bot: commands.Bot):
    await bot.add_cog(VoiceDrag(bot))
