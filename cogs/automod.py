# automod.py (drop-in)

import os
import re
import base64
import random
from datetime import timedelta
from pathlib import Path

import discord
import aiohttp
from discord.ext import commands

# ----- dotenv loading (robust) -----
from dotenv import load_dotenv, find_dotenv

# 1) Try standard discovery from current working dir
loaded = load_dotenv(find_dotenv(usecwd=True), override=False)

# 2) Try common locations relative to this file and project root
if not loaded:
    here = Path(__file__).resolve().parent
    for cand in [here / ".env", here.parent / ".env", Path.cwd() / ".env", Path("file.env")]:
        if cand.exists():
            load_dotenv(cand, override=False)
            loaded = True
            break

# 3) Optional explicit override
env_override = os.getenv("BOT_ENV_PATH")
if env_override and Path(env_override).exists():
    load_dotenv(env_override, override=True)

API_VERSION = "2024-09-01"  # Azure Content Safety REST API version
CATS = ["Hate", "SelfHarm", "Sexual", "Violence"]  # harm categories

def default_thresholds():
    # FourSeverityLevels: 0 (Safe), 2 (Low), 4 (Medium), 6 (High)
    return {"block": 6, "warn": 4, "log": 2}

class AutoMod(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

        # Local policy rules
        self.badwords = ["badword1", "badword2"]
        self.invite_regex = re.compile(r"(discord\.gg/|discordapp\.com/invite/)")
        self.mention_limit = 5
        self.funny_replies = [
            "Guess what? Your link got yeeted harder than your WiFi signal.",
            "That invite almost made it... but so did your last test grade.",
            "Discord invite detected. That's a paddlin'.",
            "Nice message! Too bad it vanished like your dignity.",
            "Oh, you thought you were slick? This bot slides smoother.",
            "You dropped a link, but this bot just dropped the mic.",
            "Invites are cool. But this is a no-fly zone.",
            "Spam detected—initiating roast sequence: Your keyboard needs therapy.",
            "Sorry, rules here are stricter than your parent's curfew.",
            "Sending links? That's so last season. Try sending good vibes instead.",
            "This message got snapped harder than Thanos’ fingers."
        ]

        # Azure Content Safety config
        self.cs_endpoint = os.getenv("CONTENT_SAFETY_ENDPOINT", "").rstrip("/")
        self.cs_key = os.getenv("CONTENT_SAFETY_KEY", "")
        self.thresholds = default_thresholds()
        self.http_timeout = aiohttp.ClientTimeout(total=8)
        self._session: aiohttp.ClientSession | None = None

    async def cog_load(self):
        if self._session is None:
            self._session = aiohttp.ClientSession(timeout=self.http_timeout)

    async def cog_unload(self):
        if self._session:
            await self._session.close()
            self._session = None

    # ----- Azure helpers -----
    async def analyze_text(self, text: str) -> dict:
        """Return {category: severity} using Azure text:analyze."""
        if not self.cs_endpoint or not self.cs_key or not text.strip():
            return {}
        url = f"{self.cs_endpoint}/contentsafety/text:analyze?api-version={API_VERSION}"
        payload = {"text": text, "categories": CATS, "outputType": "FourSeverityLevels"}
        headers = {"Content-Type": "application/json", "Ocp-Apim-Subscription-Key": self.cs_key}
        try:
            async with self._session.post(url, json=payload, headers=headers) as r:
                data = await r.json()
                results = {}
                for item in data.get("categoriesAnalysis", []):
                    results[item.get("category")] = int(item.get("severity", 0))
                return results
        except Exception:
            return {}

    async def analyze_image_bytes(self, raw: bytes) -> dict:
        """Return {category: severity} using Azure image:analyze."""
        if not self.cs_endpoint or not self.cs_key or not raw:
            return {}
        url = f"{self.cs_endpoint}/contentsafety/image:analyze?api-version={API_VERSION}"
        b64 = base64.b64encode(raw).decode("ascii")
        payload = {"image": {"content": b64}, "categories": CATS, "outputType": "FourSeverityLevels"}
        headers = {"Content-Type": "application/json", "Ocp-Apim-Subscription-Key": self.cs_key}
        try:
            async with self._session.post(url, json=payload, headers=headers) as r:
                data = await r.json()
                results = {}
                for item in data.get("categoriesAnalysis", []):
                    results[item.get("category")] = int(item.get("severity", 0))
                return results
        except Exception:
            return {}

    def decide_action(self, severities: dict):
        """Map top severity to ('block'|'warn'|'log'|None, category, severity)."""
        if not severities:
            return (None, None, 0)
        top_cat, top_sev = max(severities.items(), key=lambda kv: kv[1])
        if top_sev >= self.thresholds["block"]:
            return ("block", top_cat, top_sev)
        if top_sev >= self.thresholds["warn"]:
            return ("warn", top_cat, top_sev)
        if top_sev >= self.thresholds["log"]:
            return ("log", top_cat, top_sev)
        return (None, top_cat, top_sev)

    # ----- Listener -----
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot:
            return

        # 1) Text moderation
        text_results = await self.analyze_text(message.content or "")
        action, cat, sev = self.decide_action(text_results)
        if action in ("block", "warn", "log"):
            if action in ("block", "warn"):
                try:
                    await message.delete()
                except discord.Forbidden:
                    pass
            await self._notify_action(message, f"Content Safety ({action.upper()})",
                                      f"{message.author.mention}, {cat} severity {sev} detected.")
            if action == "block":
                try:
                    await message.author.timeout(
                        discord.utils.utcnow() + timedelta(minutes=10),
                        reason=f"Azure CS {cat} sev {sev}"
                    )
                except Exception:
                    pass
            if action in ("block", "warn"):
                return

        # 2) Image moderation (first image)
        if message.attachments:
            for att in message.attachments:
                if att.content_type and att.content_type.startswith("image/"):
                    raw = await att.read()
                    img_results = await self.analyze_image_bytes(raw)
                    iaction, icat, isev = self.decide_action(img_results)
                    if iaction in ("block", "warn", "log"):
                        if iaction in ("block", "warn"):
                            try:
                                await message.delete()
                            except discord.Forbidden:
                                pass
                        await self._notify_action(message, f"Image Safety ({iaction.upper()})",
                                                  f"{message.author.mention}, {icat} severity {isev} detected on image.")
                        if iaction == "block":
                            try:
                                await message.author.timeout(
                                    discord.utils.utcnow() + timedelta(minutes=10),
                                    reason=f"Azure CS IMG {icat} sev {isev}"
                                )
                            except Exception:
                                pass
                        if iaction in ("block", "warn"):
                            return
                    break

        # 3) Local policies
        if any(word in message.content.lower() for word in self.badwords):
            await message.delete()
            await self._notify_action(message, "Bad Language Warning",
                                      f"{message.author.mention}, prohibited language detected.")
            return

        if self.invite_regex.search(message.content):
            await message.delete()
            await self._notify_action(message, "Invite Link Detected", random.choice(self.funny_replies))
            return

        if len(message.mentions) > self.mention_limit:
            await message.delete()
            await self._notify_action(message, "Mention Spam Detected", "Too many mentions in a single message.")
            return

        caps_count = sum(1 for c in message.content if c.isupper())
        if len(message.content) > 0 and (caps_count / len(message.content)) > 0.7:
            await message.delete()
            await self._notify_action(message, "Caps Spam Detected", "Please do not spam capital letters.")
            return

    async def _notify_action(self, message: discord.Message, title: str, description: str):
        embed = discord.Embed(title=title, description=description, color=discord.Color.red())
        embed.set_author(
            name=str(message.author),
            icon_url=message.author.avatar.url if getattr(message.author, "avatar", None) else None
        )
        embed.add_field(name="Channel", value=message.channel.mention, inline=True)
        embed.add_field(name="Time", value=discord.utils.format_dt(discord.utils.utcnow(), "F"), inline=True)
        embed.set_footer(text="AutoMod | Moderation")
        await message.channel.send(embed=embed, delete_after=10)

    # ----- Slash commands -----
    @discord.app_commands.command(name="automodstatus", description="Check AutoMod system status")
    async def automodstatus(self, interaction: discord.Interaction):
        enabled = bool(self.cs_endpoint and self.cs_key)
        await interaction.response.send_message(
            f"AutoMod active. Azure Content Safety: {'ON' if enabled else 'OFF'}. "
            f"Thresholds (block/warn/log): {self.thresholds['block']}/{self.thresholds['warn']}/{self.thresholds['log']}.",
            ephemeral=True
        )

    @discord.app_commands.command(name="csreload", description="Reload Content Safety env and show status")
    async def csreload(self, interaction: discord.Interaction):
        # re-load env and refresh cached values
        load_dotenv(find_dotenv(usecwd=True), override=True)
        here = Path(__file__).resolve().parent
        for cand in [here / ".env", here.parent / ".env", Path.cwd() / ".env", Path("file.env")]:
            if cand.exists():
                load_dotenv(cand, override=True)
        env_override = os.getenv("BOT_ENV_PATH")
        if env_override and Path(env_override).exists():
            load_dotenv(env_override, override=True)

        self.cs_endpoint = os.getenv("CONTENT_SAFETY_ENDPOINT", "").rstrip("/")
        self.cs_key = os.getenv("CONTENT_SAFETY_KEY", "")
        enabled = bool(self.cs_endpoint and self.cs_key)
        await interaction.response.send_message(
            f"Reloaded. Azure Content Safety: {'ON' if enabled else 'OFF'}.", ephemeral=True
        )

    @discord.app_commands.command(name="csdiag", description="Show Content Safety env diagnostics")
    async def csdiag(self, interaction: discord.Interaction):
        ep = os.getenv("CONTENT_SAFETY_ENDPOINT", "")
        key = os.getenv("CONTENT_SAFETY_KEY", "")
        msg = (
            f"endpoint_set={'yes' if ep else 'no'} value='{ep}'\n"
            f"key_len={len(key) if key else 0}\n"
            f"cwd={Path.cwd()}\n"
        )
        await interaction.response.send_message(f"Diagnostics:\n``````", ephemeral=True)

async def setup(bot):
    await bot.add_cog(AutoMod(bot))






