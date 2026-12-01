# Portfolio & Order Telegram Bot

Telegram bot: portfolio ko'rsatadi, xizmatlarni tanishtiradi, buyurtma ma'lumotlarini yig'adi va administratorga yuboradi. Render uchun webhook rejimi, lokal test uchun polling rejimi mavjud.

## 1. Bot yaratish

1. Telegram'da `@BotFather` ga kiring.
2. `/newbot` yuboring va bot nomi/username tanlang.
3. BotFather bergan tokenni saqlab qo'ying.
4. Telegram ID'ingizni `@userinfobot` yoki shunga o'xshash ID botidan bilib oling.

## 2. Portfolio va aloqa ma'lumotlarini sozlash

`content.py` faylini ochib quyidagilarni o'zgartiring:

- `BRAND_NAME`, `OWNER_NAME`, `PROFESSION`, `TAGLINE`
- `ABOUT_TEXT`
- `SERVICES`
- `CONTACT_PHONE`, `CONTACT_TELEGRAM`, `CONTACT_EMAIL`
- `FAQ_ITEMS`

Portfolio loyihalarini Telegram ichidan admin sifatida qo'shish mumkin:

```text
/addproject Loyiha nomi | Qisqa tavsif | https://sayt.uz | https://sayt.uz/rasm.jpg
```

Havola va rasm ixtiyoriy. Rasm uchun HTTPS rasm URL yoki repo ichidagi `assets/...` fayl yo'lini yozing. Loyiha ro'yxati `/projects`, o'chirish `/delproject ID`.

PDF portfolio qo'shish uchun `assets/portfolio.pdf` nomli fayl joylashtiring.

## 3. Lokal kompyuterda sinash

Python 3.11 yoki yangiroq versiyasini o'rnating. Render loyihada `.python-version` orqali Python 3.13.5 ishlatadi.

Windows CMD/PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

`.env` fayliga haqiqiy `BOT_TOKEN` va `ADMIN_IDS` kiriting. `PUBLIC_URL` bo'sh qolsin. Keyin:

```powershell
python main.py
```

Bot lokal rejimda Telegram long polling orqali ishlaydi. To'xtatish uchun `Ctrl+C` bosing.

## 4. GitHub'ga joylash

1. GitHub'da yangi, bo'sh repository yarating.
2. Loyiha papkasida terminal oching.
3. Quyidagilarni bajaring:

```bash
git init
git add .
git commit -m "Initial portfolio order bot"
git branch -M main
git remote add origin https://github.com/USERNAME/REPOSITORY.git
git push -u origin main
```

`.env` faylini GitHub'ga joylamang. `.gitignore` uni chiqarib tashlaydi. Token faqat Render Environment Variables ichida saqlansin.

## 5. Render'ga deploy qilish

`render.yaml` Blueprint konfiguratsiyasi kiritilgan.

1. Render.com akkauntingizga kiring.
2. **New + → Blueprint** ni tanlang.
3. GitHub repository'ingizni ulang.
4. Render `render.yaml` ni o'qib Web Service yaratadi.
5. Environment Variables bo'limida `BOT_TOKEN` va `ADMIN_IDS` ni kiriting.
6. `DATABASE_URL` ga Neon kabi tashqi PostgreSQL connection string kiriting.
7. Deploy tugashini kuting. Render URL avtomatik `RENDER_EXTERNAL_URL` orqali olinadi va webhook o'rnatiladi.
8. Render loglarida `Telegram webhook sozlandi` yozuvini tekshiring va Telegram botga `/start` yuboring.

### Ma'lumotlar bazasi bo'yicha muhim ogohlantirish

Render Free Web Service fayl tizimi doimiy emas: qayta deploy/restart yoki spin-down paytida lokal SQLite fayli yo'qolishi mumkin. Buyurtmalarni saqlab qolish uchun `DATABASE_URL` orqali tashqi PostgreSQL ishlating.

Masalan, Neon Free PostgreSQL: https://neon.com/ . Neon'da project yarating va pooled yoki direct connection string'ni `DATABASE_URL` sifatida Render'ga kiriting. Connection string parol hisoblanadi; uni GitHub'ga yozmang. Neon Free limitlari va compute uyqu rejimi vaqt o'tishi bilan o'zgarishi mumkin — ulashdan avval rasmiy tarifni tekshiring.

Render Free Web Service 15 daqiqa trafik bo'lmasa uxlab qoladi; qayta uyg'onishi taxminan bir daqiqa olishi mumkin. Shu sababli botning javobi birinchi murojaatda kechikishi mumkin. Render Free Postgres 30 kundan keyin tugaydi; shu sababli ma'lumotlar bazasi uchun Render Free Postgres'ga tayanmaslik tavsiya qilinadi.

## 6. Administrator buyruqlari

| Buyruq | Vazifasi |
|---|---|
| `/admin` | Admin yordam menyusi |
| `/orders` | So'nggi buyurtmalar |
| `/orderinfo ID` | Buyurtma tafsiloti |
| `/done ID` | Buyurtmani bajarildi deb belgilash |
| `/reply ID matn` | Mijozga Telegram xabar yuborish |
| `/addproject nomi \| tavsif \| havola \| rasm` | Portfolio'ga loyiha qo'shish |
| `/projects` | Loyihalar ro'yxati |
| `/delproject ID` | Portfolio loyihasini o'chirish |
| `/broadcast matn` | Botni boshlagan foydalanuvchilarga xabar tarqatish |
| `/export` | Buyurtmalarni CSV faylga eksport qilish |
| `/stats` | Foydalanuvchi va buyurtma statistikasi |

## 7. Menyu va buyurtma jarayoni

Foydalanuvchi `/start` bosadi → Portfolio / Xizmatlar / Men haqimda / Aloqa / FAQ bo'limlaridan birini tanlaydi → Buyurtma berish jarayonida xizmat, tavsif, taxminiy byudjet, muddat, ism va aloqa ma'lumotlarini yuboradi → yakuniy tasdiqdan so'ng buyurtma bazaga yoziladi va adminlarga Telegram xabari yuboriladi.

## 8. Xavfsizlik va cheklovlar

- Admin buyruqlari faqat `ADMIN_IDS` ichidagi Telegram ID'larga ochiq.
- Bot foydalanuvchilarga o'zlari `/start` bosgandan keyin xabar yubora oladi; Telegram botlar foydalanuvchiga birinchi bo'lib yozolmaydi.
- Buyurtma qabul qilish va portfolio ko'rsatish bepul; Telegram bot tokeni va hosting akkaunti talab qilinadi.
- Buyurtma to'lovni avtomatik qabul qilmaydi. To'lov usulini o'zingiz alohida kelishasiz.
- Render bepul rejasi doimiy ishlash yoki production SLA bermaydi.

## 9. Tekshiruv

Kod Python sintaksis tekshiruvidan o'tkaziladi. Lokal ishga tushirishdan avval haqiqiy bot tokeni va admin ID kiritilishi kerak; internet orqali Telegram bilan real webhook testi faqat deploy qilingandan keyin bajariladi.
