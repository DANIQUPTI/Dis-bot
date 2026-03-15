import discord
from discord.ext import commands
from discord import app_commands
import json
import os
from dotenv import load_dotenv

load_dotenv()

# Config
TOKEN = os.getenv("TOKEN")
GUILD_ID = 1358327205570285769    # Server ID
SUPPORT_ROLE_ID = YOUR_ROLE_ID    # Replace with support team role ID
TICKET_CATEGORY = "Tickets"       # Category name for ticket channels

intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True

bot = commands.Bot(command_prefix="!", intents=intents)

# --- Views ---

class TicketOpenView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="🎫 Open Ticket", style=discord.ButtonStyle.green, custom_id="open_ticket")
    async def open_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        user = interaction.user

        # Check if user already has an open ticket
        existing = discord.utils.get(guild.text_channels, name=f"ticket-{user.name.lower()}")
        if existing:
            await interaction.response.send_message(
                f"You already have an open ticket: {existing.mention}", ephemeral=True
            )
            return

        # Get or create category
        category = discord.utils.get(guild.categories, name=TICKET_CATEGORY)
        if not category:
            category = await guild.create_category(TICKET_CATEGORY)

        # Set permissions
        support_role = guild.get_role(SUPPORT_ROLE_ID)
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
        }
        if support_role:
            overwrites[support_role] = discord.PermissionOverwrite(read_messages=True, send_messages=True)

        # Create ticket channel
        channel = await guild.create_text_channel(
            name=f"ticket-{user.name.lower()}",
            category=category,
            overwrites=overwrites,
            topic=f"Ticket opened by {user} (ID: {user.id})"
        )

        ping_user = await bot.fetch_user(1315341951540662303)
        await channel.send(f"{ping_user.mention}")
        await channel.send(
            f"👋 Hey {user.mention}, support will be with you shortly.\n"
            f"Describe your issue and a staff member will assist you.",
            view=TicketCloseView()
        )

        await interaction.response.send_message(
            f"✅ Your ticket has been created: {channel.mention}", ephemeral=True
        )


class TicketCloseView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="🔒 Close Ticket", style=discord.ButtonStyle.red, custom_id="close_ticket")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        channel = interaction.channel
        await interaction.response.send_message("Closing ticket in 3 seconds...")
        import asyncio
        await asyncio.sleep(3)
        await channel.delete(reason=f"Ticket closed by {interaction.user}")


# --- Commands ---

@bot.event
async def on_ready():
    # Register persistent views
    bot.add_view(TicketOpenView())
    bot.add_view(TicketCloseView())
    await bot.tree.sync()
    print(f"✅ Logged in as {bot.user} | Servers: {len(bot.guilds)}")


@bot.tree.command(name="setup", description="Send the ticket panel to this channel")
@app_commands.checks.has_permissions(administrator=True)
async def setup(interaction: discord.Interaction):
    embed = discord.Embed(
        title="🎫 Support Tickets",
        description="Click the button below to open a support ticket.\nOur team will assist you as soon as possible.",
        color=discord.Color.blurple()
    )
    embed.set_image(url="https://cdn.discordapp.com/attachments/1347196648580841605/1480165410178601040/IMG_2079.png")
    await interaction.channel.send(embed=embed, view=TicketOpenView())
    await interaction.response.send_message("✅ Ticket panel sent!", ephemeral=True)


@bot.tree.command(name="add", description="Add a user to the current ticket")
@app_commands.describe(user="The user to add")
async def add_user(interaction: discord.Interaction, user: discord.Member):
    await interaction.channel.set_permissions(user, read_messages=True, send_messages=True)
    await interaction.response.send_message(f"✅ Added {user.mention} to the ticket.")


@bot.tree.command(name="remove", description="Remove a user from the current ticket")
@app_commands.describe(user="The user to remove")
async def remove_user(interaction: discord.Interaction, user: discord.Member):
    await interaction.channel.set_permissions(user, overwrite=None)
    await interaction.response.send_message(f"✅ Removed {user.mention} from the ticket.")


bot.run(TOKEN)
