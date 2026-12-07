# Theme data for the themes plugin (.ث1 .. .ث12 / .ن1 .. .ن12).
#
# Restored 2026-12-07: the plugin imported these names from
# ``zedthon.malath.theem``; that module is absent from Mido, so the whole
# plugin failed to load on every startup. The theme links are the public
# Telegram/telegraph URLs used by the original themes plugin; THMAT/FANAN
# are the captions shown with each theme. ``sts_attheme`` is theme 1,
# ``sts_attheme2`` .. ``sts_attheme12`` are themes 2..12; ``sts_fanan`` /
# ``sts_fanan2`` .. ``sts_fanan12`` are the .ن1 .. .ن12 variants (values
# taken from Mido's own مشاهير.py for consistent branding).
# Update 2026-12-08 (merge): the .ن half was still missing — added here so
# .ن1 .. .ن12 no longer raise NameError at runtime.

THMAT = "🎆 𝗦𝗢𝗨𝗥𝗖𝗘 𝗠𝗜𝗗𝗢 "

sts_attheme = "https://t.me/SSSSllv/35"
sts_attheme2 = "https://t.me/SSSSllv/17"
sts_attheme3 = "https://t.me/SSSSllv/27"
sts_attheme4 = "https://t.me/SSSSllv/15"
sts_attheme5 = "https://t.me/SSSSllv/31"
sts_attheme6 = "https://t.me/SSSSllv/41"
sts_attheme7 = "https://t.me/SSSSllv/51"
sts_attheme8 = "https://t.me/SSSSllv/47"
sts_attheme9 = "https://t.me/SSSSllv/71"
sts_attheme10 = "https://t.me/SSSSllv/73"
sts_attheme11 = "https://t.me/SSSSllv/23"
sts_attheme12 = "https://t.me/SSSSllv/29"

FANAN = "<b> 𓆩 𝗦𝗢𝗨𝗥𝗖𝗘 Mido - 💞🤵💞 𓆪 </b>"

sts_fanan = "https://telegra.ph/file/50caf0efa9a2453985364.jpg"
sts_fanan2 = "https://telegra.ph/file/dda7dd09f7d697fe92ff6.jpg"
sts_fanan3 = "https://telegra.ph/file/007f130ef1028d15c3596.jpg"
sts_fanan4 = "https://telegra.ph/file/593c7e83d4eb25f7b0e55.jpg"
sts_fanan5 = "https://telegra.ph/file/48f567da3417c581446dc.jpg"
sts_fanan6 = "https://telegra.ph/file/165c9405bddc89cf818be.jpg"
sts_fanan7 = "https://telegra.ph/file/7217fc9ebe7c92b1e42c3.jpg"
sts_fanan8 = "https://telegra.ph/file/de70edbf7e01440c6e7bd.jpg"
sts_fanan9 = "https://telegra.ph/file/63e1b87537e92c05da46d.jpg"
sts_fanan10 = "https://telegra.ph/file/d58d68c118d862437f66a.jpg"
sts_fanan11 = "https://telegra.ph/file/28c209102abe082b97e99.jpg"
sts_fanan12 = "https://telegra.ph/file/53f4c117abcfc24934337.jpg"

# ZL: the list shown by .ثيمات / .الثيمات (was still missing — the
# 2026-12-08 merge above added FANAN/sts_fanan but not ZL, so those two
# commands still raised NameError). Text rebranded to Mido.
ZL = (
    "𓆰 𝗦𝗢𝗨𝗥𝗖𝗘 𝗠𝗜𝗗𝗢 - 𝙏𝙃𝙀𝙈𝙀 ثيمـات 𓆪\n\n"
    "**⌔∮ قائـمة ثيمـات ميدو :**\n"
    "⪼ `.ن1`\n"
    "⪼ `.ن2`\n"
    "⪼ `.ن3`\n"
    "⪼ `.ن4`\n"
    "⪼ `.ن5`\n"
    "⪼ `.ن6`\n"
    "⪼ `.ن7`\n"
    "⪼ `.ن8`\n"
    "⪼ `.ن9`\n"
    "⪼ `.ن10`\n"
    "⪼ `.ن11`\n"
    "⪼ `.ن12`\n"
    "\n\n 𓆩 𝗦𝗢𝗨𝗥𝗖𝗘 𝗠𝗜𝗗𝗢 𓆪"
)
