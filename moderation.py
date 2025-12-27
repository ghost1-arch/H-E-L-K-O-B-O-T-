import discord
from discord.ext import commands
import os

from database import init_database  # DO NOT use 'from cogs.database ...'

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"Bot online as {bot.user}")

@bot.event
async def setup_hook():
    await init_database()  # Initialize database (runs ONCE)
    print("✅ Database initialized.")

    # Load all cogs in the 'cogs' folder EXCEPT database.py
    for filename in os.listdir("./cogs"):
        if filename.endswith(".py") and filename != "__init__.py":
            await bot.load_extension(f"cogs.{filename[:-3]}")
            print(f"Loaded Cog: {filename[:-3]}")

    await bot.tree.sync()
    print("Slash commands globally synced.")

bot.run("MTQyMjgyNDM4ODU1Mzg2NzI4Nw.GNy-bk.bQQudMWJdVXV2poaVJGYSsUt5qNl_KdtBxwYHw") # Replace with your real token



