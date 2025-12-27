import discord
from discord.ext import commands
from discord import app_commands

class Prefix(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # A dictionary to save prefixes for each guild in memory (consider persistent storage)
        self.prefixes = {}

    def get_prefix(self, guild_id):
        return self.prefixes.get(guild_id, "!")  # Default prefix is '!'

    @app_commands.command(name="setprefix", description="Set a custom command prefix for this server")
    @app_commands.describe(prefix="The new prefix to set (1-5 characters)")
    async def setprefix(self, interaction: discord.Interaction, prefix: str):
        if not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message("You need Manage Server permission to change the prefix.", ephemeral=True)
            return

        if not (1 <= len(prefix) <= 5):
            await interaction.response.send_message("Prefix length must be between 1 and 5 characters.", ephemeral=True)
            return

        self.prefixes[interaction.guild_id] = prefix
        await interaction.response.send_message(f"Prefix set to `{prefix}` for this server.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Prefix(bot))

