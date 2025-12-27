import discord
from discord.ext import commands
from discord import app_commands
from discord.ui import View, Button

class TicketSystem(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.ticket_category_name = "🎟️ Tickets"
        self.panel_message_id = None
        self.panel_channel_id = None

    async def cog_load(self):
        # Register persistent view on startup
        self.bot.add_view(TicketPanelView(self), message_id=self.panel_message_id)

    @app_commands.command(name="ticketpanel", description="Send the interactive ticket panel")
    @app_commands.checks.has_permissions(administrator=True)
    async def ticketpanel(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🎟️ Ticket Panel",
            description=(
                "Need help? Click the button below to open a support ticket.\n"
                "Our moderators will assist you shortly!\n\n"
                "**Note:** The panel is always active. Open a ticket anytime!"
            ),
            color=discord.Color.dark_purple()
        )
        embed.set_thumbnail(url=interaction.guild.icon.url if interaction.guild.icon else None)
        embed.set_footer(text="Ticket System | We dare you to open a ticket!")

        view = TicketPanelView(self)
        msg = await interaction.channel.send(embed=embed, view=view)
        self.panel_message_id = msg.id
        self.panel_channel_id = interaction.channel.id

        await interaction.response.send_message(
            f"A persistent ticket panel was posted in {interaction.channel.mention}.",
            ephemeral=True
        )

class TicketPanelView(View):
    def __init__(self, cog):
        super().__init__(timeout=None)  # persistent (never expires)
        self.cog = cog

    @discord.ui.button(
        label="🎫 Open Ticket",
        style=discord.ButtonStyle.green,
        emoji="🎟️",
        custom_id="persistent_ticket_open"  # Required for persistent
    )
    async def open_ticket(self, interaction: discord.Interaction, button: Button):
        guild = interaction.guild
        category = discord.utils.get(guild.categories, name=self.cog.ticket_category_name)
        if not category:
            category = await guild.create_category(self.cog.ticket_category_name, reason="Ticket support category created")

        ticket_channel_name = f"ticket-{interaction.user.id}"
        existing = discord.utils.get(category.channels, name=ticket_channel_name)
        if existing:
            await interaction.response.send_message(
                f"You already have an open ticket: {existing.mention}",
                ephemeral=True
            )
            return

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True)
        }
        ticket_channel = await guild.create_text_channel(
            name=ticket_channel_name,
            category=category,
            overwrites=overwrites,
            reason=f"Ticket opened by {interaction.user}"
        )
        await ticket_channel.send(
            f"{interaction.user.mention} Ticket created! Our moderators will assist you shortly.",
            view=TicketControlView(self.cog, interaction.user)
        )
        await interaction.response.send_message(
            f"Your ticket has been created: {ticket_channel.mention}",
            ephemeral=True
        )

class TicketControlView(View):
    def __init__(self, cog, author):
        super().__init__(timeout=None)
        self.cog = cog
        self.author = author

    @discord.ui.button(
        label="🔒 Close Ticket",
        style=discord.ButtonStyle.gray,
        emoji="🔒",
        custom_id="persistent_ticket_close"  # Required for persistent, unique per button
    )
    async def close_ticket(self, interaction: discord.Interaction, button: Button):
        if interaction.channel.name.startswith("ticket-"):
            await interaction.channel.set_permissions(self.author, send_messages=False, reason="Ticket closed by user or mod")
            await interaction.response.send_message("Ticket closed. Use the 🗑️ button to delete it.", ephemeral=True)

    @discord.ui.button(
        label="🗑️ Delete Ticket",
        style=discord.ButtonStyle.red,
        emoji="🗑️",
        custom_id="persistent_ticket_delete"  # Required for persistent, unique per button
    )
    async def delete_ticket(self, interaction: discord.Interaction, button: Button):
        await interaction.channel.delete(reason="Ticket deleted by user or mod")

async def setup(bot):
    await bot.add_cog(TicketSystem(bot))








