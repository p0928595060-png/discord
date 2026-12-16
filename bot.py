import discord
from discord import app_commands
from discord.ext import commands
import json
import os

# ==================== 設定區 ====================
TOKEN = os.getenv("DISCORD_TOKEN")  # 從環境變數讀取 Token

RESOURCES = {
    "hammers": "鎚子 (Hammers)",
    "gold": "金幣 (Gold / Coins)",
    "eggs": "寵物蛋 (Eggs)",
    "mount_keys": "坐騎鑰匙 (Mount Keys)",
    "red_potions": "個人科技點／藥水 (Red Potions)",
    "green_flasks": "綠色燒瓶 (Green Flasks)",
    "skill_tickets": "技能票券 (Skill Tickets)",
}

DATA_FILE = "data.json"
# ================================================

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

def load_data():
    if not os.path.exists(DATA_FILE):
        return {"players": {}}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_player_name(member: discord.Member) -> str:
    return member.display_name

@bot.event
async def on_ready():
    print(f"✅ 已登入為 {bot.user}")
    try:
        synced = await bot.tree.sync()
        print(f"✅ 同步了 {len(synced)} 個斜線指令")
    except Exception as e:
        print(f"同步失敗: {e}")

@bot.tree.command(name="註冊", description="把自己加入資源統計名單 / Register yourself")
async def register(interaction: discord.Interaction):
    data = load_data()
    player_id = str(interaction.user.id)
    name = get_player_name(interaction.user)

    if player_id in data["players"]:
        await interaction.response.send_message(
            f"你已經註冊過了（{name}）\nYou are already registered ({name})",
            ephemeral=True
        )
        return

    data["players"][player_id] = {
        "name": name,
        "resources": {key: 0 for key in RESOURCES.keys()}
    }
    save_data(data)
    await interaction.response.send_message(
        f"✅ 註冊成功！歡迎 {name}\n✅ Registration successful! Welcome {name}",
        ephemeral=True
    )

@bot.tree.command(name="更新資源", description="選擇資源並填入數量 / Update a resource amount")
@app_commands.describe(
    resource="要更新的資源 / Resource to update",
    amount="數量（可填 0 清除） / Amount (0 to clear)"
)
@app_commands.choices(resource=[
    app_commands.Choice(name=v, value=k) for k, v in RESOURCES.items()
])
async def update_resource(
    interaction: discord.Interaction,
    resource: app_commands.Choice[str],
    amount: app_commands.Range[int, 0, 999999]
):
    data = load_data()
    player_id = str(interaction.user.id)

    if player_id not in data["players"]:
        await interaction.response.send_message(
            "你還沒註冊，請先使用 `/註冊`\nYou are not registered yet. Please use `/註冊` first.",
            ephemeral=True
        )
        return

    data["players"][player_id]["name"] = get_player_name(interaction.user)
    data["players"][player_id]["resources"][resource.value] = amount
    save_data(data)

    await interaction.response.send_message(
        f"✅ 已更新 **{resource.name}** → `{amount}`\n✅ Updated **{resource.name}** → `{amount}`",
        ephemeral=True
    )

@bot.tree.command(name="查看資源", description="查看所有玩家的資源統計 / View all players' resources")
async def view_resources(interaction: discord.Interaction):
    data = load_data()
    players = data.get("players", {})

    if not players:
        await interaction.response.send_message(
            "目前還沒有任何玩家註冊。\nNo players have registered yet.",
            ephemeral=True
        )
        return

    embed = discord.Embed(
        title="📦 玩家資源統計 / Player Resources",
        color=discord.Color.blue()
    )

    for res_key, res_name in RESOURCES.items():
        lines = []
        for pid, pdata in players.items():
            amount = pdata["resources"].get(res_key, 0)
            lines.append(f"**{pdata['name']}** : `{amount}`")
        value = "\n".join(lines) if lines else "尚無資料 / No data"
        embed.add_field(name=res_name, value=value, inline=False)

    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="我的資源", description="只看自己目前的資源 / View your own resources")
async def my_resources(interaction: discord.Interaction):
    data = load_data()
    player_id = str(interaction.user.id)

    if player_id not in data["players"]:
        await interaction.response.send_message(
            "你還沒註冊，請先使用 `/註冊`\nYou are not registered yet. Please use `/註冊` first.",
            ephemeral=True
        )
        return

    pdata = data["players"][player_id]
    lines = [f"**{RESOURCES[k]}** : `{v}`" for k, v in pdata["resources"].items()]
    embed = discord.Embed(
        title=f"🎒 {pdata['name']} 的資源 / {pdata['name']}'s Resources",
        description="\n".join(lines),
        color=discord.Color.green()
    )
    await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.tree.command(name="清除我的資源", description="把所有資源歸零 / Reset all your resources to 0")
async def clear_my_resources(interaction: discord.Interaction):
    data = load_data()
    player_id = str(interaction.user.id)

    if player_id not in data["players"]:
        await interaction.response.send_message(
            "你還沒註冊。\nYou are not registered yet.",
            ephemeral=True
        )
        return

    for key in RESOURCES.keys():
        data["players"][player_id]["resources"][key] = 0
    save_data(data)
    await interaction.response.send_message(
        "✅ 已將你的所有資源歸零\n✅ All your resources have been reset to 0",
        ephemeral=True
    )

@bot.tree.command(name="管理員設定", description="【管理員】設定指定玩家的資源 / [Admin] Set a player's resource")
@app_commands.describe(
    member="要設定的玩家 / Target player",
    resource="資源種類 / Resource type",
    amount="數量 / Amount"
)
@app_commands.choices(resource=[
    app_commands.Choice(name=v, value=k) for k, v in RESOURCES.items()
])
@app_commands.default_permissions(administrator=True)
async def admin_set(
    interaction: discord.Interaction,
    member: discord.Member,
    resource: app_commands.Choice[str],
    amount: app_commands.Range[int, 0, 999999]
):
    data = load_data()
    player_id = str(member.id)

    if player_id not in data["players"]:
        data["players"][player_id] = {
            "name": get_player_name(member),
            "resources": {key: 0 for key in RESOURCES.keys()}
        }

    data["players"][player_id]["name"] = get_player_name(member)
    data["players"][player_id]["resources"][resource.value] = amount
    save_data(data)

    await interaction.response.send_message(
        f"✅ 已將 **{member.display_name}** 的 **{resource.name}** 設為 `{amount}`\n"
        f"✅ Set **{member.display_name}**'s **{resource.name}** to `{amount}`"
    )

bot.run(TOKEN)
