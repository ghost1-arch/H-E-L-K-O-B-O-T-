import logging
import discord
from discord.ext import commands
from discord import app_commands

log = logging.getLogger(__name__)
ROLES_TREE_SYNCED = False

ACCENT_OK  = discord.Color.from_rgb(88, 199, 132)   # success [web:24]
ACCENT_ERR = discord.Color.from_rgb(239, 83, 80)    # error  [web:24]
NO_PINGS   = discord.AllowedMentions(everyone=False, users=False, roles=False)  # suppress mentions [web:2]
ROLE_OPERATOR_NAME = "Role Operator"  # assign via Server Settings [web:77]

def clamp(s: str, n: int = 1000) -> str:
    return s[:n] + ("…(truncated)" if len(s) > n else "")  # keep field values ≤1024 [web:24]

def make_card(title: str, user: discord.abc.User, ok: bool) -> discord.Embed:
    badge = "✅" if ok else "⚠️"
    e = discord.Embed(title=f"{badge} {title}", color=ACCENT_OK if ok else ACCENT_ERR)  # embed API [web:24]
    # v2: pass None when there is no icon URL; do not use Embed.Empty
    icon = None
    try:
        icon = user.display_avatar.url or None  # may be None if default avatar [web:139]
    except Exception:
        icon = None
    e.set_author(name=getattr(user, "display_name", "HelkoBot"), icon_url=icon)  # None is valid in v2 [web:24][web:141]
    e.set_footer(text="HelkoBot")
    e.timestamp = discord.utils.utcnow()
    return e

def role_operator_prefix_check():
    return commands.has_any_role(ROLE_OPERATOR_NAME)  # prefix guard [web:59]

def interaction_has_role_operator(interaction: discord.Interaction) -> bool:
    return any(r.name == ROLE_OPERATOR_NAME for r in getattr(interaction.user, "roles", []))  # interaction roles [web:40]

class Roles(commands.Cog):
    """HelkoBot: role add/remove with styled public embeds."""
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_load(self):
        # Ensure the slash commands are synced once
        global ROLES_TREE_SYNCED
        if not ROLES_TREE_SYNCED:
            await self.bot.tree.sync()  # register /roles group + subs [web:14]
            ROLES_TREE_SYNCED = True
            log.info("HelkoBot role commands synced.")

    # ------- Prefix commands -------
    @commands.command(name="giverole")
    @role_operator_prefix_check()
    async def tx_giverole(self, ctx: commands.Context, member: discord.Member, *, role_name: str):
        role = discord.utils.get(ctx.guild.roles, name=role_name)  # role lookup [web:77]
        if not role:
            em = make_card("Role Not Found", ctx.author, ok=False)
            em.description = f"`{role_name}` does not exist."
            return await ctx.send(embed=em, allowed_mentions=NO_PINGS)  # public [web:2]
        try:
            await member.add_roles(role, reason=f"Assigned by {ctx.author}")  # hierarchy applies [web:77]
            em = make_card("Role Assigned", ctx.author, ok=True)
            em.add_field(name="Member", value=member.mention, inline=True)  # field limits [web:24]
            em.add_field(name="Role", value=f"**{role.name}**", inline=True)
            await ctx.send(embed=em, allowed_mentions=NO_PINGS)
        except discord.Forbidden:
            em = make_card("Missing Permissions", ctx.author, ok=False)
            em.description = "I don't have permission to assign this role."
            await ctx.send(embed=em, allowed_mentions=NO_PINGS)
        except discord.HTTPException as e:
            em = make_card("Request Failed", ctx.author, ok=False)
            em.description = f"`{clamp(str(e))}`"
            await ctx.send(embed=em, allowed_mentions=NO_PINGS)

    @commands.command(name="removerole")
    @role_operator_prefix_check()
    async def tx_removerole(self, ctx: commands.Context, member: discord.Member, *, role_name: str):
        role = discord.utils.get(ctx.guild.roles, name=role_name)  # role lookup [web:77]
        if not role:
            em = make_card("Role Not Found", ctx.author, ok=False)
            em.description = f"`{role_name}` does not exist."
            return await ctx.send(embed=em, allowed_mentions=NO_PINGS)
        try:
            await member.remove_roles(role, reason=f"Removed by {ctx.author}")
            em = make_card("Role Removed", ctx.author, ok=True)
            em.add_field(name="Member", value=member.mention, inline=True)
            em.add_field(name="Role", value=f"**{role.name}**", inline=True)
            await ctx.send(embed=em, allowed_mentions=NO_PINGS)
        except discord.Forbidden:
            em = make_card("Missing Permissions", ctx.author, ok=False)
            em.description = "I don't have permission to remove this role."
            await ctx.send(embed=em, allowed_mentions=NO_PINGS)
        except discord.HTTPException as e:
            em = make_card("Request Failed", ctx.author, ok=False)
            em.description = f"`{clamp(str(e))}`"
            await ctx.send(embed=em, allowed_mentions=NO_PINGS)

    # ------- Slash commands group -------
    roles = app_commands.Group(name="roles", description="Role tools")  # proper group [web:14]

    @roles.command(name="give", description="Give a role to a member")
    async def _ac_giverole(self, interaction: discord.Interaction, member: discord.Member, role: discord.Role):
        if not interaction_has_role_operator(interaction):
            return await interaction.response.send_message("You are not allowed to use this command.", ephemeral=True)  # private denial [web:40]
        await interaction.response.defer(ephemeral=False)  # public placeholder [web:40]
        try:
            await member.add_roles(role, reason=f"Assigned by {interaction.user}")
            em = make_card("Role Assigned", interaction.user, ok=True)
            em.add_field(name="Member", value=member.mention, inline=True)
            em.add_field(name="Role", value=f"**{role.name}**", inline=True)
        except discord.Forbidden:
            em = make_card("Missing Permissions", interaction.user, ok=False)
            em.description = "I don't have permission to assign this role."
        except discord.HTTPException as e:
            em = make_card("Request Failed", interaction.user, ok=False)
            em.description = f"`{clamp(str(e))}`"
        await interaction.followup.send(embed=em, allowed_mentions=NO_PINGS)  # replace “thinking…” [web:40][web:54]

    @roles.command(name="remove", description="Remove a role from a member")
    async def _ac_removerole(self, interaction: discord.Interaction, member: discord.Member, role: discord.Role):
        if not interaction_has_role_operator(interaction):
            return await interaction.response.send_message("You are not allowed to use this command.", ephemeral=True)
        await interaction.response.defer(ephemeral=False)
        try:
            await member.remove_roles(role, reason=f"Removed by {interaction.user}")
            em = make_card("Role Removed", interaction.user, ok=True)
            em.add_field(name="Member", value=member.mention, inline=True)
            em.add_field(name="Role", value=f"**{role.name}**", inline=True)
        except discord.Forbidden:
            em = make_card("Missing Permissions", interaction.user, ok=False)
            em.description = "I don't have permission to remove this role."
        except discord.HTTPException as e:
            em = make_card("Request Failed", interaction.user, ok=False)
            em.description = f"`{clamp(str(e))}`"
        await interaction.followup.send(embed=em, allowed_mentions=NO_PINGS)

async def setup(bot: commands.Bot):
    if bot.get_cog("Roles") is None:
        await bot.add_cog(Roles(bot))  # loads cog and syncs tree [web:14]

