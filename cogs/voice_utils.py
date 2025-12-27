import discord
from discord.ext import commands
from discord import app_commands

class DynamicVoice(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.dynamic_category_name = "🎙️ Temporary Voice Channels"
        self.dynamic_vc_prefix = "Temp VC - "
        self.join_to_create_vc_name = "Join to Create"
        self.created_channels = set()

    async def setup_category(self, guild):
        category = discord.utils.get(guild.categories, name=self.dynamic_category_name)
        if not category:
            category = await guild.create_category(self.dynamic_category_name)
        return category

    async def setup_join_to_create(self, guild):
        category = await self.setup_category(guild)
        channel = discord.utils.get(guild.voice_channels, name=self.join_to_create_vc_name)
        if not channel:
            channel = await guild.create_voice_channel(self.join_to_create_vc_name, category=category)
        return category, channel

    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after):
        if after.channel and after.channel.name == self.join_to_create_vc_name:
            category = await self.setup_category(member.guild)
            # Create user-specific temp VC
            channel_name = f"{self.dynamic_vc_prefix}{member.display_name}"
            overwrites = {
                member.guild.default_role: discord.PermissionOverwrite(connect=False),
                member: discord.PermissionOverwrite(connect=True),
                member.guild.me: discord.PermissionOverwrite(connect=True)
            }
            mod_role = discord.utils.get(member.guild.roles, name="mod")
            if mod_role:
                overwrites[mod_role] = discord.PermissionOverwrite(connect=True)
            new_channel = await member.guild.create_voice_channel(channel_name, category=category, overwrites=overwrites)
            self.created_channels.add(new_channel.id)
            await member.move_to(new_channel)

        if before.channel and before.channel.id in self.created_channels:
            if len(before.channel.members) == 0:
                try:
                    await before.channel.delete(reason="Empty temp voice channel cleanup")
                    self.created_channels.remove(before.channel.id)
                except:
                    pass

    @app_commands.command(name="setupvc", description="Setup join-to-create voice channel and category")
    @app_commands.checks.has_permissions(administrator=True)
    async def setupvc(self, interaction: discord.Interaction):
        """Slash command to set up the voice channel panel with a stunning embed."""

        category, channel = await self.setup_join_to_create(interaction.guild)

        embed = discord.Embed(
            title="🎤 Temporary Voice System Activated!",
            description=(
                f"Welcome to the **{interaction.guild.name}** temporary voice channel system!\n\n"
                f"➡️ Join the voice channel **{channel.name}** to create your own private voice room instantly.\n"
                "🔒 Your room will be private and deleted automatically once empty.\n\n"
                "Enjoy your conversations with full control and privacy! 🎉"
            ),
            color=discord.Color.purple(),
            timestamp=interaction.created_at,
        )
        embed.set_thumbnail(url=interaction.guild.icon.url if interaction.guild.icon else None)
        embed.set_footer(text="Dynamic Voice Channels | Powered by Your Helko", icon_url=self.bot.user.avatar.url)

        await interaction.response.send_message(embed=embed, ephemeral=True)

async def setup(bot):
    await bot.add_cog(DynamicVoice(bot))

