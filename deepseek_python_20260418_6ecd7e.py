import discord
from discord.ext import commands
import asyncio
from PIL import Image, ImageDraw, ImageFont
import qrcode
import io
import random
from faker import Faker
import datetime

fake = Faker('ja_JP')
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix='!', intents=intents)

# 都道府県コード（実際の免許証フォーマット対応）
PREFECTURES = [
    "北海道", "青森県", "岩手県", "宮城県", "秋田県", "山形県", "福島県",
    "茨城県", "栃木県", "群馬県", "埼玉県", "千葉県", "東京都", "神奈川県",
    "新潟県", "富山県", "石川県", "福井県", "山梨県", "長野県", "岐阜県",
    "静岡県", "愛知県", "三重県", "滋賀県", "京都府", "大阪府", "兵庫県",
    "奈良県", "和歌山県", "鳥取県", "島根県", "岡山県", "広島県", "山口県",
    "徳島県", "香川県", "愛媛県", "高知県", "福岡県", "佐賀県", "長崎県",
    "熊本県", "大分県", "宮崎県", "鹿児島県", "沖縄県"
]

# 免許証種類
LICENSE_TYPES = ["普通", "普通二輪", "大型二輪", "大型", "中型"]

def generate_license_number(pref_code, year, serial):
    """免許証番号生成（12桁 例: 301234567890）"""
    return f"{pref_code}{year}{serial:07d}"

def generate_qr_code(data):
    """免許証裏面のQRコード（ICチップデータ相当）生成"""
    qr = qrcode.QRCode(version=2, box_size=2, border=1)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    return img

def create_drivers_license(data):
    """運転免許証（表面）を生成 - 国家標準フォーマット"""
    # 背景テンプレート（実際の免許証サイズ 85.6mm x 54mm @300dpi = 1011x638px）
    width, height = 1011, 638
    img = Image.new('RGB', (width, height), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    
    # 薄い背景パターン（偽造対策の地紋風）
    for i in range(0, width, 20):
        draw.line([(i, 0), (i, height)], fill=(240, 240, 240), width=1)
    for i in range(0, height, 20):
        draw.line([(0, i), (width, i)], fill=(240, 240, 240), width=1)
    
    # タイトル
    try:
        font_title = ImageFont.truetype("meiryo.ttc", 28)
        font_body = ImageFont.truetype("meiryo.ttc", 16)
        font_small = ImageFont.truetype("meiryo.ttc", 12)
    except:
        font_title = ImageFont.load_default()
        font_body = ImageFont.load_default()
        font_small = ImageFont.load_default()
    
    draw.text((30, 30), "運転免許証", fill=(0, 0, 0), font=font_title)
    
    # 発行機関
    draw.text((30, 70), f"{data['prefecture']}公安委員会", fill=(80, 80, 80), font=font_small)
    
    # 顔写真枠（右側）
    photo_x, photo_y = width - 220, 50
    draw.rectangle([photo_x, photo_y, photo_x+170, photo_y+210], outline=(0, 0, 0), width=2)
    draw.text((photo_x+60, photo_y+90), "[PHOTO]", fill=(150, 150, 150), font=font_body)
    
    # 基本情報
    y_base = 110
    row_height = 28
    
    fields = [
        ("氏名", data['name']),
        ("生年月日", data['birthdate']),
        ("住所", data['address']),
        ("免許証番号", data['license_number']),
        ("交付年月日", data['issue_date']),
        ("有効期限", data['expiry_date']),
        ("免許の種類", data['license_type'])
    ]
    
    for label, value in fields:
        draw.text((30, y_base), f"{label}:", fill=(0, 0, 0), font=font_body)
        draw.text((120, y_base), value, fill=(0, 0, 0), font=font_body)
        y_base += row_height
    
    # 条件欄
    draw.text((30, y_base+10), "条件等", fill=(0, 0, 0), font=font_body)
    draw.text((120, y_base+10), data['conditions'], fill=(0, 0, 0), font=font_small)
    
    # ホログラム風エフェクト（左下）
    holo_x, holo_y = 30, height - 80
    draw.ellipse([holo_x, holo_y, holo_x+60, holo_y+60], outline=(100, 150, 200), width=1)
    
    return img

@bot.event
async def on_ready():
    print(f'{bot.user} 起動完了')

@bot.command(name='license')
async def create_license(ctx, name: str = None):
    """!license [氏名] - 運転免許証を生成"""
    
    if not name:
        name = fake.name()
    
    # データ生成
    pref_code = str(random.randint(10, 99))
    year = str(datetime.datetime.now().year - random.randint(1, 5))[2:4]
    serial = random.randint(1, 9999999)
    
    data = {
        'name': name,
        'prefecture': random.choice(PREFECTURES),
        'birthdate': fake.date_of_birth(minimum_age=18, maximum_age=70).strftime('%Y年%m月%d日'),
        'address': fake.address().replace('\n', ' '),
        'license_number': generate_license_number(pref_code, year, serial),
        'issue_date': datetime.datetime.now().strftime('%Y年%m月%d日'),
        'expiry_date': (datetime.datetime.now() + datetime.timedelta(days=365*3)).strftime('%Y年%m月%d日'),
        'license_type': random.choice(LICENSE_TYPES),
        'conditions': "眼鏡等" if random.random() > 0.7 else "なし"
    }
    
    # 画像生成
    front_img = create_drivers_license(data)
    
    # QRコード生成（裏面ICチップデータ）
    qr_data = f"DL|{data['license_number']}|{data['name']}|{data['birthdate']}|{data['prefecture']}"
    qr_img = generate_qr_code(qr_data)
    
    # Discordに送信
    front_buf = io.BytesIO()
    front_img.save(front_buf, format='PNG')
    front_buf.seek(0)
    
    qr_buf = io.BytesIO()
    qr_img.save(qr_buf, format='PNG')
    qr_buf.seek(0)
    
    # テキスト情報も送信
    info_text = f"""```yaml
【運転免許証情報】
氏名: {data['name']}
免許証番号: {data['license_number']}
免許種類: {data['license_type']}
発行機関: {data['prefecture']}公安委員会
有効期限: {data['expiry_date']}
```"""
    
    await ctx.send(info_text)
    await ctx.send(file=discord.File(front_buf, filename='license_front.png'))
    await ctx.send(file=discord.File(qr_buf, filename='license_back_qr.png'))

@bot.command(name='batch_license')
async def batch_license(ctx, count: int = 1):
    """!batch_license [枚数] - 複数免許証を一括生成"""
    if count > 10:
        count = 10
    
    await ctx.send(f"🔄 {count}件の免許証を生成中...")
    
    for i in range(count):
        name = fake.name()
        await create_license(ctx, name)
        await asyncio.sleep(1)

@bot.command(name='license_template')
async def get_template(ctx):
    """!license_template - テンプレートデータ出力"""
    template = {
        "format": "JAPAN_DRIVERS_LICENSE_V1",
        "dimensions": {"width": 1011, "height": 638, "unit": "px"},
        "fields": ["氏名", "生年月日", "住所", "免許証番号", "交付年月日", "有効期限", "免許の種類"],
        "qr_back_data_format": "DL|免許証番号|氏名|生年月日|発行都道府県",
        "security_features": ["地紋パターン", "ホログラム疑似", "マイクロ文字領域"]
    }
    await ctx.send(f"```json\n{template}\n```")

bot.run('MTQ5NDkwMzEzMDk5ODE3Nzg2Mg.GJuznE.IYMAV3fUIe4ml7QuTofeyWOKSpT-FNunFVnQNU')