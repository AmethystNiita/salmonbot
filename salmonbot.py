import json
import os
import random
import subprocess
import sys
import discord
from discord import app_commands
from discord.ext import commands

SETTINGS_FILE = "guild_settings.json"


def load_settings() -> dict:
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r") as f:
                data = json.load(f)
                return {int(k): v for k, v in data.items()}
        except Exception as e:
            print(f"could not load settings: {e}")
    return {}


def save_settings(settings: dict):
    try:
        with open(SETTINGS_FILE, "w") as f:
            json.dump(settings, f, indent=4)
    except Exception as e:
        print(f"could not save settings: {e}")


guild_settings = load_settings()

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

motivational_endings = [
    "you deserve it :>",
    "you did so well ^-^",
    "good job, cutie~",
    "i'm proud of you :3",
    "thank you for being you <3",
    "you're safe here :)",
    "you matter a lot :]",
    "you're very precious >o<",
    "you're amazing >_<",
]


async def check_channel_permission(interaction: discord.Interaction) -> bool:
    if not interaction.guild_id:
        return True

    allowed_channel_id = guild_settings.get(interaction.guild_id)

    if not allowed_channel_id:
        return True

    if interaction.channel_id == allowed_channel_id:
        return True

    await interaction.response.send_message(
        f"i'm only allowed to talk in <#{allowed_channel_id}> here :o",
        ephemeral=True,
    )
    return False


@bot.event
async def on_ready():
    print(f"successfully logged in as {bot.user.name} :3")
    try:
        synced = await bot.tree.sync()
        print(f"synced {len(synced)} command(s) successfully :o")
    except Exception as e:
        print(f"failed to sync commands: {e}")


# --- Admin Command Group ---
class AdminGroup(app_commands.Group):
    pass


admin_group = AdminGroup(
    name="admin", description="admin control commands for salmonbot"
)


# UPDATE THIS LINK with your actual GitHub repository URL!
GITHUB_REPO_URL = "https://github.com/your-username/salmonbot.git"


@admin_group.command(
    name="channel", description="set the channel where salmonbot is allowed!"
)
@app_commands.describe(
    channel="select the text channel for salmonbot to use :3"
)
@app_commands.checks.has_permissions(manage_channels=True)
async def admin_channel(
    interaction: discord.Interaction, channel: discord.TextChannel
):
    guild_settings[interaction.guild_id] = channel.id
    save_settings(guild_settings)

    await interaction.response.send_message(
        f"yay-! i will now only respond in {channel.mention} :>",
        ephemeral=True,
    )


@admin_group.command(
    name="update", description="pulls latest changes from git and restarts!"
)
@app_commands.checks.has_permissions(administrator=True)
async def admin_update(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)
    try:
        # If .git folder doesn't exist yet, connect it directly to your repo
        if not os.path.exists(".git"):
            subprocess.run(["git", "init"], check=True)
            subprocess.run(
                ["git", "remote", "add", "origin", GITHUB_REPO_URL], check=True
            )
            subprocess.run(["git", "fetch", "origin"], check=True)
            subprocess.run(
                ["git", "reset", "--hard", "origin/main"], check=True
            )
            subprocess.run(
                ["git", "branch", "--set-upstream-to=origin/main", "main"],
                check=True,
            )
            output = f"synced directly with repository! :o"
        else:
            # Force pull strictly from origin main
            result = subprocess.run(
                ["git", "pull", "origin", "main"],
                capture_output=True,
                text=True,
            )
            output = result.stdout.strip() or result.stderr.strip()

        await interaction.followup.send(
            f"```\n{output}\n```\nrestarting salmonbot now... :o",
            ephemeral=True,
        )

        # Restarts the python process cleanly
        os.execv(sys.executable, [sys.executable] + sys.argv)
    except Exception as e:
        await interaction.followup.send(
            f"failed to update or restart: `{e}` :o", ephemeral=True
        )


@admin_group.error
async def admin_error(
    interaction: discord.Interaction, error: app_commands.AppCommandError
):
    if isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message(
            "you don't have permission to use admin commands :o",
            ephemeral=True,
        )


# Add the admin command group to bot tree
bot.tree.add_command(admin_group)


# --- Public Commands ---
@bot.tree.command(name="test", description="sends a test message")
async def test(interaction: discord.Interaction):
    if not await check_channel_permission(interaction):
        return
    await interaction.response.send_message(
        "testing, hello..? can you hear me..? :o"
    )


@bot.tree.command(name="ping", description="shows the latency")
async def ping(interaction: discord.Interaction):
    if not await check_channel_permission(interaction):
        return
    embed = discord.Embed(
        title="pong :3",
        description=f"currently, the ping is {round(bot.latency * 1000)}ms :o",
        color=0x434340,
    )
    embed.set_thumbnail(
        url="https://cdn.discordapp.com/attachments/1413120296860389426/1467356688523853886/047ba472a45425ed6d53261c9fbb11c7.jpg?ex=698015e8&is=697ec468&hm=d633cb9cfa78424231e15f998c050d0b151ba3b6ea0737e220643f51b9ed1708&"
    )
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="info", description="opens the about page")
async def info(interaction: discord.Interaction):
    if not await check_channel_permission(interaction):
        return
    embed = discord.Embed(
        title="salmonbot :o",
        description=(
            "**about**:\n"
            "- salmonbot is a playful discord bot we made just for fun :>\n"
            "**support**:\n"
            "- you can ping the owner for support :o\n\n"
            "built with love by niita and zone :3"
        ),
        color=0x434340,
    )
    embed.set_thumbnail(
        url="https://cdn.discordapp.com/attachments/1413120296860389426/1467356688523853886/047ba472a45425ed6d53261c9fbb11c7.jpg?ex=698015e8&is=697ec468&hm=d633cb9cfa78424231e15f998c050d0b151ba3b6ea0737e220643f51b9ed1708&"
    )
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="commands", description="opens the command list")
async def commands_list(interaction: discord.Interaction):
    if not await check_channel_permission(interaction):
        return
    embed = discord.Embed(
        title="commands :o",
        description=(
            "**salmon:**\n"
            "- /test - *sends a test message*\n"
            "- /ping - *shows the latency*\n"
            "- /info - *opens the about page*\n"
            "- /commands - *opens this command list*\n"
            "**admin:**\n"
            "- /admin channel - *set allowed channel for commands*\n"
            "- /admin update - *pulls latest changes and restarts*\n"
            "**silly:**\n"
            "- /bird - *random bird emoji*\n"
            "- /blush - *cute blushies*\n"
            "- /say - *repeats your message*\n"
            "**cute:**\n"
            "- /pat - *pat people you care*\n"
            "- /hug - *hug people you like*\n"
            "- /kiss - *kiss people you love*\n"
            "\nmore commands adding soon :3"
        ),
        color=0x434340,
    )
    embed.set_thumbnail(
        url="https://cdn.discordapp.com/attachments/1413120296860389426/1467356688523853886/047ba472a45425ed6d53261c9fbb11c7.jpg?ex=698015e8&is=697ec468&hm=d633cb9cfa78424231e15f998c050d0b151ba3b6ea0737e220643f51b9ed1708&"
    )
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="bird", description="random bird emoji")
async def bird(interaction: discord.Interaction):
    if not await check_channel_permission(interaction):
        return
    birds = [
        ":bird:",
        ":black_bird:",
        ":baby_chick:",
        ":chicken:",
        ":dodo:",
        ":dove:",
        ":duck:",
        ":eagle:",
        ":flamingo:",
        ":goose:",
        ":hatched_chick:",
        ":hatching_chick:",
        ":owl:",
        ":parrot:",
        ":peacock:",
        ":penguin:",
        ":phoenix:",
        ":rooster:",
        ":swan:",
        ":turkey:",
    ]
    await interaction.response.send_message(random.choice(birds))


@bot.tree.command(name="blush", description="cute blushies")
async def blush(interaction: discord.Interaction):
    if not await check_channel_permission(interaction):
        return
    blushes = ["^-^", "^o^", "^w^", ">-<", ">_<", ">o<", ">w<"]
    await interaction.response.send_message(random.choice(blushes))


@bot.tree.command(name="pat", description="pat people you care")
@app_commands.describe(member="the person you want to pat :3")
async def pat(interaction: discord.Interaction, member: discord.Member):
    if not await check_channel_permission(interaction):
        return
    pats = [
        "{author} gives {member} gentle headpats... {motiv}",
        "{author} pats {member}'s head softly... {motiv}",
        "{author} gives {member} comforting headpats... {motiv}",
        "{author} gently pats {member}'s head... {motiv}",
    ]
    msg = random.choice(pats).format(
        author=interaction.user.mention,
        member=member.mention,
        motiv=random.choice(motivational_endings),
    )
    await interaction.response.send_message(
        msg, allowed_mentions=discord.AllowedMentions.none()
    )


@bot.tree.command(name="hug", description="hug people you like")
@app_commands.describe(member="the person you want to hug :3")
async def hug(interaction: discord.Interaction, member: discord.Member):
    if not await check_channel_permission(interaction):
        return
    hugs = [
        "{author} wraps {member} in a warm hug... {motiv}",
        "{author} hugs {member} tightly and happily... {motiv}",
        "{author} gives {member} a soft, cozy hug... {motiv}",
        "{author} snuggles {member} gently... {motiv}",
    ]
    msg = random.choice(hugs).format(
        author=interaction.user.mention,
        member=member.mention,
        motiv=random.choice(motivational_endings),
    )
    await interaction.response.send_message(
        msg, allowed_mentions=discord.AllowedMentions.none()
    )


@bot.tree.command(name="kiss", description="kiss people you love")
@app_commands.describe(member="the person you want to kiss :3")
async def kiss(interaction: discord.Interaction, member: discord.Member):
    if not await check_channel_permission(interaction):
        return
    kisses = [
        "{author} gives {member} a sweet kiss... {motiv}",
        "{author} plants {member} a gentle kiss on your cheek... {motiv}",
        "{author} gives {member} a shy little kiss... {motiv}",
        "{author} smooches {member} softly... {motiv}",
    ]
    msg = random.choice(kisses).format(
        author=interaction.user.mention,
        member=member.mention,
        motiv=random.choice(motivational_endings),
    )
    await interaction.response.send_message(
        msg, allowed_mentions=discord.AllowedMentions.none()
    )


@bot.tree.command(name="say", description="repeats your message")
@app_commands.describe(message="what should i say-?")
async def say(interaction: discord.Interaction, message: str):
    if not await check_channel_permission(interaction):
        return
    await interaction.response.send_message(message)


token = os.getenv("DISCORD_TOKEN")
bot.run(token)