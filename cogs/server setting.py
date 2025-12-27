import discord
from discord.ext import commands
from discord import app_commands
from database import db  # Assumes database.py is in your project root
from datetime import datetime

class Settings(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
    
    # Dangerous permissions that could harm the server
    DANGEROUS_PERMISSIONS = [
        'administrator',
        'manage_guild',
        'manage_roles',
        'manage_channels',
        'manage_webhooks',
        'kick_members',
        'ban_members',
        'mention_everyone',
        'manage_messages'
    ]
    
    def analyze_role_security(self, role):
        """Analyze a role's permissions and return danger level"""
        dangerous_perms = []
        
        for perm, value in role.permissions:
            if value and perm in self.DANGEROUS_PERMISSIONS:
                dangerous_perms.append(perm)
        
        # Determine danger level
        if 'administrator' in dangerous_perms:
            return "🔴 Critical", dangerous_perms, 0xE74C3C  # Red
        elif len(dangerous_perms) >= 4:
            return "🟠 High Risk", dangerous_perms, 0xE67E22  # Orange
        elif len(dangerous_perms) >= 2:
            return "🟡 Medium Risk", dangerous_perms, 0xF39C12  # Yellow
        elif len(dangerous_perms) >= 1:
            return "🟢 Low Risk", dangerous_perms, 0x2ECC71  # Green
        else:
            return "✅ Safe", dangerous_perms, 0x3498DB  # Blue
    
    @app_commands.command(name="viewsettings", description="View your server's HelkoBot settings")
    async def view_settings(self, interaction: discord.Interaction):
        log_channel = await db.get_setting(interaction.guild_id, "log_channel_id")
        prefix = await db.get_setting(interaction.guild_id, "prefix")
        
        embed = discord.Embed(
            title="⚙️ HelkoBot Server Settings",
            description=f"Configuration for **{interaction.guild.name}**",
            color=0x3498DB,
            timestamp=datetime.utcnow()
        )
        
        # Basic Settings
        embed.add_field(
            name="🔧 Bot Configuration",
            value=f"**Prefix:** `{prefix or '!'}`\n**Log Channel:** {f'<#{log_channel}>' if log_channel else '`Not Set`'}",
            inline=False
        )
        
        # Server Stats
        embed.add_field(
            name="📊 Server Statistics",
            value=f"**Members:** {len(interaction.guild.members)}\n**Roles:** {len(interaction.guild.roles)}\n**Channels:** {len(interaction.guild.channels)}",
            inline=True
        )
        
        # Verification Level
        verification_levels = {
            discord.VerificationLevel.none: "None",
            discord.VerificationLevel.low: "Low",
            discord.VerificationLevel.medium: "Medium",
            discord.VerificationLevel.high: "High",
            discord.VerificationLevel.highest: "Highest"
        }
        
        embed.add_field(
            name="🔒 Security Level",
            value=f"**Verification:** {verification_levels.get(interaction.guild.verification_level, 'Unknown')}\n**2FA Required:** {'✅ Yes' if interaction.guild.mfa_level == 1 else '❌ No'}",
            inline=True
        )
        
        embed.set_thumbnail(url=interaction.guild.icon.url if interaction.guild.icon else None)
        embed.set_footer(
            text=f"Requested by {interaction.user.name}",
            icon_url=interaction.user.display_avatar.url
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @app_commands.command(name="rolesecurity", description="Analyze server roles and their security risk levels")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def role_security(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        # Analyze all roles
        critical_roles = []
        high_risk_roles = []
        medium_risk_roles = []
        low_risk_roles = []
        safe_roles = []
        
        for role in interaction.guild.roles:
            if role.name == "@everyone":
                continue
            
            danger_level, perms, color = self.analyze_role_security(role)
            
            role_info = {
                'role': role,
                'level': danger_level,
                'perms': perms,
                'color': color
            }
            
            if "Critical" in danger_level:
                critical_roles.append(role_info)
            elif "High Risk" in danger_level:
                high_risk_roles.append(role_info)
            elif "Medium Risk" in danger_level:
                medium_risk_roles.append(role_info)
            elif "Low Risk" in danger_level:
                low_risk_roles.append(role_info)
            else:
                safe_roles.append(role_info)
        
        # Create main embed
        embed = discord.Embed(
            title="🛡️ Server Role Security Analysis",
            description=f"Detailed security assessment for **{interaction.guild.name}**\n\n*Roles are categorized by their permission danger levels*",
            color=0xE74C3C if critical_roles else 0x2ECC71,
            timestamp=datetime.utcnow()
        )
        
        # Summary Statistics
        total_roles = len(critical_roles) + len(high_risk_roles) + len(medium_risk_roles) + len(low_risk_roles) + len(safe_roles)
        embed.add_field(
            name="📊 Security Overview",
            value=f"**Total Roles:** {total_roles}\n"
                  f"🔴 **Critical:** {len(critical_roles)}\n"
                  f"🟠 **High Risk:** {len(high_risk_roles)}\n"
                  f"🟡 **Medium Risk:** {len(medium_risk_roles)}\n"
                  f"🟢 **Low Risk:** {len(low_risk_roles)}\n"
                  f"✅ **Safe:** {len(safe_roles)}",
            inline=False
        )
        
        # Critical Roles (ADMIN)
        if critical_roles:
            roles_list = []
            for r in critical_roles[:5]:  # Limit to 5
                member_count = len(r['role'].members)
                roles_list.append(f"{r['role'].mention} • `{member_count}` members\n└ *Administrator permissions*")
            
            embed.add_field(
                name="🔴 Critical Roles (Administrator)",
                value="\n\n".join(roles_list) + (f"\n*+{len(critical_roles)-5} more...*" if len(critical_roles) > 5 else ""),
                inline=False
            )
        
        # High Risk Roles
        if high_risk_roles:
            roles_list = []
            for r in high_risk_roles[:5]:
                member_count = len(r['role'].members)
                perms_preview = ", ".join(r['perms'][:3]).replace('_', ' ').title()
                roles_list.append(f"{r['role'].mention} • `{member_count}` members\n└ *{perms_preview}*")
            
            embed.add_field(
                name="🟠 High Risk Roles (4+ Dangerous Perms)",
                value="\n\n".join(roles_list) + (f"\n*+{len(high_risk_roles)-5} more...*" if len(high_risk_roles) > 5 else ""),
                inline=False
            )
        
        # Medium Risk Roles
        if medium_risk_roles:
            roles_list = []
            for r in medium_risk_roles[:5]:
                member_count = len(r['role'].members)
                perms_preview = ", ".join(r['perms'][:2]).replace('_', ' ').title()
                roles_list.append(f"{r['role'].mention} • `{member_count}` members\n└ *{perms_preview}*")
            
            embed.add_field(
                name="🟡 Medium Risk Roles (2-3 Dangerous Perms)",
                value="\n\n".join(roles_list) + (f"\n*+{len(medium_risk_roles)-5} more...*" if len(medium_risk_roles) > 5 else ""),
                inline=False
            )
        
        # Low Risk Roles
        if low_risk_roles:
            roles_list = []
            for r in low_risk_roles[:5]:
                member_count = len(r['role'].members)
                perm_name = r['perms'][0].replace('_', ' ').title() if r['perms'] else 'Limited'
                roles_list.append(f"{r['role'].mention} • `{member_count}` members • *{perm_name}*")
            
            embed.add_field(
                name="🟢 Low Risk Roles (1 Dangerous Perm)",
                value="\n".join(roles_list) + (f"\n*+{len(low_risk_roles)-5} more...*" if len(low_risk_roles) > 5 else ""),
                inline=False
            )
        
        # Safe Roles
        if safe_roles:
            safe_mentions = [r['role'].mention for r in safe_roles[:10]]
            embed.add_field(
                name="✅ Safe Roles (No Dangerous Perms)",
                value=" • ".join(safe_mentions) + (f"\n*+{len(safe_roles)-10} more...*" if len(safe_roles) > 10 else ""),
                inline=False
            )
        
        # Security Recommendations
        recommendations = []
        if critical_roles:
            recommendations.append("⚠️ Review administrator roles carefully")
        if len(high_risk_roles) > 5:
            recommendations.append("⚠️ Consider reducing high-risk role permissions")
        if interaction.guild.mfa_level == 0:
            recommendations.append("🔒 Enable 2FA requirement for moderation")
        
        if recommendations:
            embed.add_field(
                name="💡 Security Recommendations",
                value="\n".join(recommendations),
                inline=False
            )
        
        # Dangerous Permissions Legend
        embed.add_field(
            name="📋 Dangerous Permissions Monitored",
            value="`administrator` • `manage_guild` • `manage_roles` • `manage_channels` • `kick_members` • `ban_members` • `manage_webhooks` • `mention_everyone` • `manage_messages`",
            inline=False
        )
        
        embed.set_thumbnail(url=interaction.guild.icon.url if interaction.guild.icon else None)
        embed.set_footer(
            text=f"Security scan by {interaction.user.name}",
            icon_url=interaction.user.display_avatar.url
        )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
    
    @app_commands.command(name="roleinfo", description="Get detailed information about a specific role")
    @app_commands.describe(role="The role to analyze")
    async def role_info(self, interaction: discord.Interaction, role: discord.Role):
        danger_level, dangerous_perms, color = self.analyze_role_security(role)
        
        embed = discord.Embed(
            title=f"🎭 Role Information: {role.name}",
            description=f"Detailed analysis of the **{role.name}** role",
            color=color,
            timestamp=datetime.utcnow()
        )
        
        # Basic Info
        embed.add_field(
            name="📋 Basic Information",
            value=f"**ID:** `{role.id}`\n"
                  f"**Color:** `{role.color}`\n"
                  f"**Position:** `{role.position}`\n"
                  f"**Mentionable:** {'✅ Yes' if role.mentionable else '❌ No'}\n"
                  f"**Hoisted:** {'✅ Yes' if role.hoist else '❌ No'}",
            inline=True
        )
        
        # Member Stats
        embed.add_field(
            name="👥 Members",
            value=f"**Total:** {len(role.members)}\n"
                  f"**Humans:** {len([m for m in role.members if not m.bot])}\n"
                  f"**Bots:** {len([m for m in role.members if m.bot])}",
            inline=True
        )
        
        # Security Level
        embed.add_field(
            name="🛡️ Security Level",
            value=f"**Risk Level:** {danger_level}\n"
                  f"**Dangerous Perms:** {len(dangerous_perms)}",
            inline=False
        )
        
        # Dangerous Permissions
        if dangerous_perms:
            perms_formatted = "\n".join([f"• `{perm.replace('_', ' ').title()}`" for perm in dangerous_perms])
            embed.add_field(
                name="⚠️ Dangerous Permissions",
                value=perms_formatted,
                inline=False
            )
        else:
            embed.add_field(
                name="✅ Permissions Status",
                value="This role has no dangerous permissions",
                inline=False
            )
        
        # All Permissions (enabled only)
        enabled_perms = [perm for perm, value in role.permissions if value]
        if enabled_perms:
            perms_list = ", ".join([f"`{p.replace('_', ' ').title()}`" for p in enabled_perms[:15]])
            if len(enabled_perms) > 15:
                perms_list += f"\n*+{len(enabled_perms)-15} more permissions...*"
            
            embed.add_field(
                name="📝 All Enabled Permissions",
                value=perms_list,
                inline=False
            )
        
        embed.set_thumbnail(url=interaction.guild.icon.url if interaction.guild.icon else None)
        embed.set_footer(
            text=f"Requested by {interaction.user.name}",
            icon_url=interaction.user.display_avatar.url
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @role_security.error
    async def role_security_error(self, interaction: discord.Interaction, error):
        if isinstance(error, app_commands.MissingPermissions):
            embed = discord.Embed(
                title="❌ Permission Denied",
                description="You need **Manage Server** permission to view role security analysis!",
                color=0xE74C3C
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)

async def setup(bot):
    await bot.add_cog(Settings(bot))


