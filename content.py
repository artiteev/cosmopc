"""Bot matnlarini o'zingizga moslang. Barcha qiymatlar namunaviy placeholder."""

BRAND_NAME = "Portfolio"
OWNER_NAME = "Ismingiz Familiyangiz"
PROFESSION = "Mutaxassis / freelancer"
TAGLINE = "G'oyangizni sifatli loyihaga aylantiramiz!"

ABOUT_TEXT = (
    "Salom! Men [ismingiz]. Bu bot orqali portfolio ishlarim bilan tanishishingiz, "
    "xizmatlarim haqida ma'lumot olishingiz va loyiha uchun buyurtma qoldirishingiz mumkin.\n\n"
    "Ushbu matnni o'zingiz haqingizdagi qisqa ma'lumot bilan almashtiring."
)

SERVICES = [
    {"name": "Web-sayt yaratish", "description": "Landing page, korporativ sayt va internet-do'kon."},
    {"name": "Telegram bot yaratish", "description": "Buyurtma, mijozlar bilan aloqa va avtomatlashtirish botlari."},
    {"name": "Dizayn va brending", "description": "Logo, banner, poster va ijtimoiy tarmoq dizaynlari."},
    {"name": "Video reklama", "description": "Qisqa reklama roliklari va kreativ video kontent."},
    {"name": "Boshqa loyiha", "description": "Boshqa turdagi vazifangiz bo'lsa, batafsil yozing."},
]

# Real loyihalaringizni admin Telegram ichidan /addproject orqali ham qo'shishingiz mumkin.
# Rasm uchun to'g'ridan-to'g'ri HTTPS image URL yoki assets papkasidagi yo'lni kiriting.
PORTFOLIO_ITEMS = [
    # {
    #     "title": "Loyiha nomi",
    #     "description": "Qisqacha tavsif va qanday natija bergani.",
    #     "link": "https://example.com",
    #     "image": "https://example.com/image.jpg",
    # },
]

# Xohlasangiz PDF portfolio faylini assets/portfolio.pdf nomi bilan joylashtiring.
PORTFOLIO_PDF = "assets/portfolio.pdf"

CONTACT_PHONE = "+998 XX XXX XX XX"
CONTACT_TELEGRAM = "@username"
CONTACT_EMAIL = "hello@example.com"
CONTACT_TEXT = (
    "Buyurtma yoki savollar bo'yicha quyidagi aloqa ma'lumotlaridan foydalaning:\n\n"
    f"Telefon: {CONTACT_PHONE}\n"
    f"Telegram: {CONTACT_TELEGRAM}\n"
    f"Email: {CONTACT_EMAIL}"
)

FAQ_ITEMS = [
    ("Buyurtma qanday beriladi?", "Menyudan «Buyurtma berish» bo'limini tanlang va savollarga javob bering."),
    ("Narx qanday belgilanadi?", "Narx loyiha turi, hajmi va muddatiga qarab kelishiladi."),
    ("Qachon bog'lanasiz?", "Buyurtmangiz kelgach, imkon qadar tezroq Telegram orqali bog'lanaman."),
]

CURRENCY = "so'm"
