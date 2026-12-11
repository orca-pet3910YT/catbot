import discord
from discord.ext import commands
from random import choice
import asyncio
from os import uname
from psutil import virtual_memory, boot_time
from datetime import datetime, timezone
from io import StringIO
import json
import subprocess
import sys
import time
from shutil import disk_usage

def get_uptime():
    now_us = int(time.time() * 1_000_000)
    proc = subprocess.Popen(["journalctl", "-u", "catbot.service", "-o", "json"], stdout=subprocess.PIPE, text=True)
    first_start_us = None
    cursor_us = 0
    is_up = False
    up_us = 0
    for line in proc.stdout:
        entry = json.loads(line)
        if entry.get("SYSLOG_IDENTIFIER") != "systemd":
            continue
        msg = entry.get("MESSAGE", "")
        ts = int(entry["__REALTIME_TIMESTAMP"])
        if first_start_us is None:
            if msg.startswith("Started "):
                first_start_us = ts
                cursor_us = ts
                is_up = True
            continue
        if msg.startswith(("Started ", "Reloaded ")):
            if is_up:
                up_us += ts - cursor_us
            cursor_us = ts
            is_up = True
        elif msg.startswith(("Stopped ", "Failed ", "Deactivated ")):
            if is_up:
                up_us += ts - cursor_us
            cursor_us = ts
            is_up = False
    proc.wait()
    if first_start_us is None or now_us <= first_start_us:
        return 0
    if is_up:
        up_us += now_us - cursor_us
    total_us = now_us - first_start_us
    up_pct = (up_us / total_us)*100
    return up_pct

class Bot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        super().__init__(intents=intents, status=discord.Status.idle, command_prefix="/")

bot = Bot()
meowlock = asyncio.Lock()

@bot.event
async def on_ready():
    print("catbot ready")
    await bot.tree.sync()
    vc = bot.get_channel(1484232114173116506)
    client = await vc.connect()
    await bot.change_presence(status=discord.Status.idle, activity=discord.CustomActivity(name="dundertale sundtreck"))

no_respond_ids = [1555737464151212122, 1487568668752744519, 1502979820718522460]

@bot.tree.command(name="request_feat", description="request some feature ig")
async def request_feat(ctx: discord.Interaction, *, feature: str):
    user = await bot.fetch_user(1085633540139532329)
    await user.send(f'{ctx.user.name}: "{feature}"')
    await ctx.response.send_message("requested", ephemeral=True)

@bot.tree.command(name="funfact", description="get some bot funfact")
async def funfact(ctx: discord.Interaction):
    await ctx.response.send_message(choice(["the bot was only made to meow back", "the pfp was originally a catgirl, now its a pic of a homeless cat", "saying 'catbot show me nerd yap' shows stats of what server its running on", "catbot welcomes new members on orca.pet's server (the bot is in three servers, one of which is for testing purposes)"]))

def check_optout(user_id: int):
    with open("/home/debian/optedout", "r") as o:
        return str(user_id) in o.read().splitlines()

@bot.tree.command(name="optout", description="get opted out because everyone keeps asking for itt >.<")
async def optout(ctx: discord.Interaction):
    with open("/home/debian/optedout", "r+") as o:
        if not check_optout(ctx.user.id):
            o.seek(0)
            o.write(f"{ctx.user.id}\n")
        else:
            await ctx.response.send_message("you already opted out you silly ass")
            return
    await ctx.response.send_message("ok")

@bot.tree.command(name="optin", description="opt back in")
async def optin(ctx: discord.Interaction):
    with open("/home/debian/optedout", "r") as o:
        users = o.read().splitlines()
    with open("/home/debian/optedout", "w") as o:
        o.write("\n".join(uid for uid in users if uid != str(ctx.user.id)))
        o.write("\n" if any(uid != str(ctx.user.id) for uid in users) else "")
    await ctx.response.send_message("i cant tell if you were opted in before but uh youre opted in now hopefully")

uptime_lock = asyncio.Lock()

@bot.event
async def on_message(message):
    if check_optout(message.author.id):
        return
    print(f"{message.author.name} ({message.author.id}) said '{message.content}' in {'DMs' if message.guild is None else message.guild}->#{message.channel}")
    if message.author.id in no_respond_ids:
        return
    if message.guild is None and message.author.id == 1085633540139532329:
        channel = bot.get_channel(1428649785166008403)
        embed = None
        attachment = None
        try:
            attachment = await message.attachments[0].to_file()
        except IndexError:
            pass
        if message.reference:
            try:
                replied_message = await message.channel.fetch_message(message.reference.message_id)
                if not replied_message.content and replied_message.author.id == 1566423861929574530:
                    embed = discord.Embed(title=f"in reply to {replied_message.embeds[0].title}", description=replied_message.embeds[0].description)
                else:
                    embed = discord.Embed(title=f"in reply to {replied_message.author.name}", description=replied_message.content)
            except discord.NotFound:
                embed = discord.Embed(title="cannot find reply")
        await channel.send(message.content, embed=embed, file=attachment)
    if message.author.id == bot.user.id:
        return
    if message.channel.id == 1574012841936166975: # brdige tihng
        await bot.get_channel(1428649785166008403).send(embed=discord.Embed(description=f'{message.author.display_name}: "{message.content}"'))
        return
    if message.channel.id == 1428649785166008403: # generael
        attachment = None
        try:
            attachment = message.attachments[0]
        except IndexError:
            pass
        await bot.get_channel(1574012841936166975).send(embed=discord.Embed(description=f'{message.author.display_name}: "{message.content}"'))
        await bot.get_user(1085633540139532329).send(embed=discord.Embed(title=message.author.display_name, description=message.content).set_image(url=attachment.url if attachment and attachment.content_type and attachment.content_type.startswith("image/") else None))
    if message.channel.id == 1575523327630512130:
        await bot.get_user(1028283853506367508).send(message.content)
    if message.author.id == 1028283853506367508 and message.guild is None:
        await bot.get_channel(1575523327630512130).send(embed=discord.Embed(description=message.content))
    m = message.content.lower()
    if m.startswith("hi" if len(m) < 3 else "hi ") or m.startswith("hello"):
        await message.channel.send(f"hi {message.author.display_name}!")
        return
    if "catbot" in m and "show me nerd yap" in m:
        msg = await message.reply("working on it...")
        cmdline = ""
        with open("/proc/cmdline", "r") as cmd:
            cmdline = cmd.read().replace("\n", "")
        cpuinfo = ""
        with open("/proc/cpuinfo", "r") as cpu:
            lines = cpu.readlines()
            for line in lines:
                if not line.startswith("Hardware"):
                    lines.remove(line)
                    continue
                cpuinfo = line[11:].replace("\n", "")
        host = ""
        with open("/sys/firmware/devicetree/base/model", "r") as hostmodel:
            host = hostmodel.read().replace("\n", "")
        meminfo = virtual_memory()
        os = uname()
        soctemp = 0
        with open("/sys/bus/iio/devices/iio:device0/in_temp_input", "r") as temp:
            soctemp = int(temp.read().replace("\n", ""))/1000
        total, used, free = disk_usage("/")
        uptime = 0
        async with uptime_lock:
            uptime = get_uptime()
        await msg.edit(content=f"kernel command line: {cmdline}\nused memory: {int(meminfo.used/1024/1024)}/{int(meminfo.total/1024/1024)} MB\ncpu: {cpuinfo}\nkernel: {os.sysname} {os.release}\narch: {os.machine}\nhost: {os.nodename}\nmotherboard: {host}\nCPU temperature: {soctemp}\u00b0C\nuptime (roughly): {uptime:.4f}%\ndisk space used: {used/(1024*1024*1024):.2f}/{total/(1024*1024*1024):.2f}G")
        return
    if "omarchy linux" in m:
        await message.reply("fuck omarchy")
        return
    if "i want to kill myself" in m and message.author.id == 1085633540139532329:
        await message.reply("https://cdn.discordapp.com/attachments/1480697030207733821/1489672604976546034/image.png?ex=6af93df9&is=6af7ec79&hm=d31cde40b1b40e374b76c1a447c8d6a0c84a3e5e849ff9650a774949668f7519&")
    if "meow" in m or "mrrp" in m or "purr" in m or "mrow" in m or "mrra" in m or "mraow" in m or "miaow" in m:
        async with meowlock:
            await message.channel.send(choice(["meow", "mrrp", "mrow", "purr"]))
            await asyncio.sleep(4)

@bot.event
async def on_member_join(member):
    if member.bot:
        return
    if member.guild.id == 1428649783547002882:
        channel = bot.get_channel(1428649785166008403)
        if channel:
            await channel.send(f"hi <@{member.id}>! please read the <#1428650296782880819> and check out <#1469721562956435599> whenever you are lost\n\nhave fun!")

processed_deletions = set()

@bot.event
async def on_message_delete(message):
    if message.guild == None:
        return
    if message.guild.id != 1428649783547002882:
        return
    deleteds_channel = bot.get_channel(1428697542476042341)
    await deleteds_channel.send(f"message by {message.author.name} ({message.author.id}, <@{message.author.id}>) deleted", file=discord.File(StringIO(message.content), filename="content.txt"))
