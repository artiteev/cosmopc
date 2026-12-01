from __future__ import annotations

import csv
import html
import io
import logging
from pathlib import Path
from typing import Any

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from config import ADMIN_IDS, BASE_DIR
from content import (
    ABOUT_TEXT,
    BRAND_NAME,
    CONTACT_TEXT,
    FAQ_ITEMS,
    OWNER_NAME,
    PORTFOLIO_PDF,
    PROFESSION,
    SERVICES,
    TAGLINE,
)
from database import Database
from keyboards import (
    back_menu,
    main_menu,
    order_admin_keyboard,
    order_confirm_keyboard,
    order_service_keyboard,
    project_list,
)

logger = logging.getLogger(__name__)

# ConversationHandler states
SERVICE, DESCRIPTION, BUDGET, DEADLINE, CUSTOMER_NAME, CONTACT, CONFIRM = range(7)


def is_admin(user_id: int | None) -> bool:
    return user_id is not None and user_id in ADMIN_IDS


def get_db(context: ContextTypes.DEFAULT_TYPE) -> Database:
    return context.application.bot_data["database"]


def register_user(update: Update, db: Database) -> None:
    user = update.effective_user
    if user:
        db.upsert_user(user.id, user.username or "", user.first_name or "", user.last_name or "")


def safe(value: Any) -> str:
    return html.escape(str(value or ""))


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_user:
        get_db(context).upsert_user(
            update.effective_user.id,
            update.effective_user.username or "",
            update.effective_user.first_name or "",
            update.effective_user.last_name or "",
        )
    name = update.effective_user.first_name if update.effective_user else "do'stim"
    text = (
        f"Assalomu alaykum, {safe(name)}! 👋\n\n"
        f"<b>{safe(BRAND_NAME)}</b> botiga xush kelibsiz.\n"
        f"{safe(TAGLINE)}\n\n"
        "Quyidagi menyudan kerakli bo'limni tanlang. Portfolio bilan tanishing yoki loyiha uchun buyurtma qoldiring."
    )
    await update.effective_message.reply_text(text, reply_markup=main_menu(), parse_mode="HTML")


async def restart_from_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.pop("order_draft", None)
    await start(update, context)
    return ConversationHandler.END


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = (
        "<b>Botdan foydalanish</b>\n\n"
        "/start — asosiy menyu\n"
        "/order — buyurtma berish\n"
        "/cancel — buyurtmani bekor qilish\n"
        "/help — yordam\n\n"
        "Administrator buyruqlari uchun /admin buyrug'idan foydalaning."
    )
    await update.effective_message.reply_text(text, parse_mode="HTML", reply_markup=back_menu())


async def menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query:
        return
    await query.answer()
    register_user(update, get_db(context))
    action = query.data or ""

    if action == "menu:home":
        await query.message.reply_text(
            f"<b>{safe(BRAND_NAME)}</b> — {safe(TAGLINE)}\n\nBo'limni tanlang:",
            reply_markup=main_menu(),
            parse_mode="HTML",
        )
    elif action == "menu:portfolio":
        await show_portfolio(query.message, context)
    elif action == "menu:services":
        lines = ["<b>🛠 Xizmatlar</b>"]
        for item in SERVICES:
            lines.append(f"\n<b>{safe(item['name'])}</b>\n{safe(item['description'])}")
        lines.append("\nBatafsil maslahat yoki narx uchun buyurtma qoldiring.")
        await query.message.reply_text("\n".join(lines), parse_mode="HTML", reply_markup=back_menu())
    elif action == "menu:about":
        await query.message.reply_text(
            f"<b>👤 {safe(OWNER_NAME)}</b>\n{safe(PROFESSION)}\n\n{safe(ABOUT_TEXT)}",
            parse_mode="HTML",
            reply_markup=back_menu(),
        )
    elif action == "menu:contact":
        rows = [[InlineKeyboardButton("📝 Buyurtma qoldirish", callback_data="menu:order")]]
        telegram_value = CONTACT_TEXT.split("Telegram:", 1)[-1].splitlines()[0].strip() if "Telegram:" in CONTACT_TEXT else ""
        if telegram_value.startswith("@") and len(telegram_value) > 1:
            rows.insert(0, [InlineKeyboardButton("✉️ Telegram orqali yozish", url=f"https://t.me/{telegram_value[1:]}")])
        rows.append([InlineKeyboardButton("⬅️ Asosiy menyu", callback_data="menu:home")])
        await query.message.reply_text(f"<b>📞 Aloqa</b>\n\n{safe(CONTACT_TEXT)}", parse_mode="HTML", reply_markup=InlineKeyboardMarkup(rows))
    elif action == "menu:faq":
        lines = ["<b>❓ Ko'p so'raladigan savollar</b>"]
        for question, answer in FAQ_ITEMS:
            lines.append(f"\n<b>{safe(question)}</b>\n{safe(answer)}")
        await query.message.reply_text("\n".join(lines), parse_mode="HTML", reply_markup=back_menu())


async def show_portfolio(message, context: ContextTypes.DEFAULT_TYPE) -> None:
    pdf_path = (BASE_DIR / PORTFOLIO_PDF).resolve()
    if pdf_path.is_file():
        try:
            with pdf_path.open("rb") as file_obj:
                await message.reply_document(file_obj, filename=pdf_path.name, caption="📁 Portfolio faylim")
        except Exception:
            logger.exception("Portfolio PDF yuborilmadi")

    projects = get_db(context).get_projects()
    if not projects:
        text = (
            "📁 <b>Portfolio</b>\n\n"
            "Portfolio loyihalari hozircha kiritilmagan. Administrator botga /addproject buyrug'i orqali "
            "loyihalarni qo'shishi mumkin.\n\n"
            "Agar tayyor PDF portfolio bo'lsa, uni <code>assets/portfolio.pdf</code> nomi bilan joylashtiring."
        )
        await message.reply_text(text, parse_mode="HTML", reply_markup=back_menu())
        return

    await message.reply_text(
        "📁 <b>Portfolio loyihalari</b>\nKerakli loyihani tanlang:",
        parse_mode="HTML",
        reply_markup=project_list(projects),
    )


async def project_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query:
        return
    await query.answer()
    try:
        project_id = int((query.data or "").split(":", 1)[1])
    except (IndexError, ValueError):
        await query.message.reply_text("Loyiha topilmadi.", reply_markup=back_menu())
        return
    project = get_db(context).get_project(project_id)
    if not project:
        await query.message.reply_text("Bu loyiha topilmadi yoki o'chirilgan.", reply_markup=back_menu())
        return

    caption = f"<b>{safe(project['title'])}</b>\n\n{safe(project['description'])}"
    keyboard_rows = []
    if project.get("link", "").startswith(("https://", "http://")):
        keyboard_rows.append([InlineKeyboardButton("🔗 Loyihani ko'rish", url=project["link"])])
    keyboard_rows.append([InlineKeyboardButton("📁 Portfolio ro'yxati", callback_data="menu:portfolio")])
    keyboard_rows.append([InlineKeyboardButton("⬅️ Asosiy menyu", callback_data="menu:home")])
    markup = InlineKeyboardMarkup(keyboard_rows)

    image = (project.get("image") or "").strip()
    if image:
        try:
            if image.startswith(("https://", "http://")):
                await query.message.reply_photo(photo=image, caption=caption, parse_mode="HTML", reply_markup=markup)
            else:
                image_path = (BASE_DIR / image).resolve()
                if image_path.is_file() and BASE_DIR in image_path.parents:
                    with image_path.open("rb") as file_obj:
                        await query.message.reply_photo(photo=file_obj, caption=caption, parse_mode="HTML", reply_markup=markup)
                else:
                    await query.message.reply_text(caption, parse_mode="HTML", reply_markup=markup)
        except Exception:
            logger.exception("Loyiha rasmi yuborilmadi: %s", project_id)
            await query.message.reply_text(caption, parse_mode="HTML", reply_markup=markup)
    else:
        await query.message.reply_text(caption, parse_mode="HTML", reply_markup=markup)


# ----------------------- Order flow -----------------------
async def order_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["order_draft"] = {}
    if update.callback_query:
        await update.callback_query.answer()
        message = update.callback_query.message
    else:
        message = update.effective_message
    await message.reply_text(
        "📝 <b>Yangi buyurtma</b>\n\nQaysi xizmat bo'yicha buyurtma bermoqchisiz?",
        parse_mode="HTML",
        reply_markup=order_service_keyboard(SERVICES),
    )
    return SERVICE


async def choose_service(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    try:
        index = int((query.data or "").split(":", 1)[1])
        service = SERVICES[index]
    except (IndexError, ValueError):
        await query.message.reply_text("Xizmat tanlanmadi. /order buyrug'i bilan qayta boshlang.")
        return ConversationHandler.END
    context.user_data["order_draft"]["service"] = service["name"]
    await query.message.reply_text(
        f"Tanlandi: <b>{safe(service['name'])}</b>\n\nLoyihangiz haqida batafsil yozing. Nima kerak va qanday natija kutyapsiz?",
        parse_mode="HTML",
    )
    return DESCRIPTION


async def get_description(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.effective_message.text or "").strip()
    if len(text) < 5:
        await update.effective_message.reply_text("Iltimos, loyiha haqida biroz batafsilroq yozing (kamida 5 ta belgi).")
        return DESCRIPTION
    context.user_data["order_draft"]["description"] = text[:3500]
    await update.effective_message.reply_text("Taxminiy byudjetingiz qancha? (Bilmasangiz «Bilmayman» deb yozing.)")
    return BUDGET


async def get_budget(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["order_draft"]["budget"] = (update.effective_message.text or "").strip()[:300]
    await update.effective_message.reply_text("Loyihani qachongacha tayyorlash kerak? (Masalan: 1 hafta, 15-dekabr yoki «Kelishamiz».)")
    return DEADLINE


async def get_deadline(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["order_draft"]["deadline"] = (update.effective_message.text or "").strip()[:300]
    default_name = update.effective_user.full_name if update.effective_user else ""
    prompt = "Ism-familiyangizni yozing:"
    if default_name:
        prompt += f"\nTelegram profilingizda <b>{safe(default_name)}</b> deb ko'rsatilgan. Istasangiz shu ismni yuboring."
    await update.effective_message.reply_text(prompt, parse_mode="HTML")
    return CUSTOMER_NAME


async def get_customer_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    name = (update.effective_message.text or "").strip()
    if len(name) < 2:
        await update.effective_message.reply_text("Ism-familiyangizni kiriting.")
        return CUSTOMER_NAME
    context.user_data["order_draft"]["customer_name"] = name[:200]
    await update.effective_message.reply_text(
        "Bog'lanish uchun telefon raqamingizni yoki Telegram username'ingizni yuboring.\n"
        "Masalan: +998 90 123 45 67 yoki @username"
    )
    return CONTACT


async def get_contact(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if update.effective_message.contact:
        contact = update.effective_message.contact
        if update.effective_user and contact.user_id not in (None, update.effective_user.id):
            await update.effective_message.reply_text("Iltimos, o'zingizning telefon raqamingizni yuboring.")
            return CONTACT
        value = contact.phone_number
    else:
        value = (update.effective_message.text or "").strip()
    if len(value) < 5:
        await update.effective_message.reply_text("Telefon raqami yoki Telegram username'ingizni to'g'ri kiriting.")
        return CONTACT
    context.user_data["order_draft"]["contact"] = value[:100]
    draft = context.user_data["order_draft"]
    username = update.effective_user.username if update.effective_user else None
    summary = (
        "<b>Buyurtmangizni tekshiring:</b>\n\n"
        f"🛠 Xizmat: {safe(draft.get('service'))}\n"
        f"📄 Loyiha: {safe(draft.get('description'))}\n"
        f"💰 Byudjet: {safe(draft.get('budget'))}\n"
        f"⏳ Muddat: {safe(draft.get('deadline'))}\n"
        f"👤 Ism: {safe(draft.get('customer_name'))}\n"
        f"📞 Aloqa: {safe(draft.get('contact'))}\n"
        f"🔗 Telegram: @{safe(username) if username else 'ko‘rsatilmagan'}\n\n"
        "Ma'lumotlar to'g'ri bo'lsa, «Buyurtmani yuborish» tugmasini bosing."
    )
    await update.effective_message.reply_text(summary, parse_mode="HTML", reply_markup=order_confirm_keyboard())
    return CONFIRM


async def confirm_order(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer("Buyurtma yuborilmoqda...")
    draft = context.user_data.get("order_draft") or {}
    required = ("service", "description", "budget", "deadline", "customer_name", "contact")
    if any(not draft.get(key) for key in required):
        await query.message.reply_text("Buyurtma ma'lumotlari to'liq emas. /order bilan qayta boshlang.")
        return ConversationHandler.END

    user = update.effective_user
    if not user:
        await query.message.reply_text("Foydalanuvchi ma'lumotini aniqlab bo'lmadi. /order bilan qayta urinib ko'ring.")
        return ConversationHandler.END

    db = get_db(context)
    db.upsert_user(user.id, user.username or "", user.first_name or "", user.last_name or "")
    order_id = db.create_order(
        user_id=user.id,
        username=user.username or "",
        service=draft["service"],
        description=draft["description"],
        budget=draft["budget"],
        deadline=draft["deadline"],
        customer_name=draft["customer_name"],
        contact=draft["contact"],
    )

    admin_text = (
        f"🆕 <b>Yangi buyurtma №{order_id}</b>\n\n"
        f"🛠 Xizmat: {safe(draft['service'])}\n"
        f"📄 Loyiha: {safe(draft['description'])}\n"
        f"💰 Byudjet: {safe(draft['budget'])}\n"
        f"⏳ Muddat: {safe(draft['deadline'])}\n"
        f"👤 Ism: {safe(draft['customer_name'])}\n"
        f"📞 Aloqa: {safe(draft['contact'])}\n"
        f"🆔 Telegram ID: <code>{user.id}</code>\n"
        f"🔗 Username: @{safe(user.username) if user.username else 'yo‘q'}"
    )
    for admin_id in ADMIN_IDS:
        try:
            await context.bot.send_message(
                chat_id=admin_id,
                text=admin_text,
                parse_mode="HTML",
                reply_markup=order_admin_keyboard(order_id),
            )
        except Exception:
            logger.exception("Admin %s ga buyurtma xabari yuborilmadi", admin_id)

    await query.message.reply_text(
        f"✅ <b>Buyurtmangiz qabul qilindi!</b>\n\nBuyurtma raqami: <code>#{order_id}</code>\n"
        "Tez orada siz bilan bog'lanaman. Rahmat!",
        parse_mode="HTML",
        reply_markup=main_menu(),
    )
    context.user_data.pop("order_draft", None)
    return ConversationHandler.END


async def cancel_order(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.pop("order_draft", None)
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.message.reply_text("Buyurtma bekor qilindi.", reply_markup=main_menu())
    elif update.effective_message:
        await update.effective_message.reply_text("Buyurtma bekor qilindi.", reply_markup=main_menu())
    return ConversationHandler.END


# ----------------------- Admin tools -----------------------
async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not is_admin(user.id if user else None):
        await update.effective_message.reply_text("Bu bo'lim faqat administrator uchun.")
        return
    text = (
        "<b>🔐 Administrator paneli</b>\n\n"
        "/orders — so'nggi buyurtmalar\n"
        "/orderinfo ID — buyurtma tafsiloti\n"
        "/done ID — buyurtmani bajarildi deb belgilash\n"
        "/reply ID xabar — buyurtmachi bilan bog'lanish\n"
        "/addproject nom | tavsif | havola | rasm — portfolio qo'shish\n"
        "/projects — portfolio loyihalari\n"
        "/delproject ID — loyihani o'chirish\n"
        "/broadcast matn — barcha foydalanuvchilarga xabar\n"
        "/export — buyurtmalar CSV hisoboti\n"
        "/stats — statistika"
    )
    await update.effective_message.reply_text(text, parse_mode="HTML")


async def orders_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_admin(update.effective_user.id if update.effective_user else None):
        return
    orders = get_db(context).get_orders(15)
    if not orders:
        await update.effective_message.reply_text("Hozircha buyurtmalar yo'q.")
        return
    lines = ["<b>📋 So'nggi buyurtmalar</b>"]
    for order in orders:
        lines.append(
            f"\n<b>#{order['id']}</b> — {safe(order['status'])}\n"
            f"{safe(order['customer_name'])} · {safe(order['service'])}\n"
            f"/orderinfo {order['id']}"
        )
    await update.effective_message.reply_text("\n".join(lines), parse_mode="HTML")


async def order_info_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_admin(update.effective_user.id if update.effective_user else None):
        return
    if not context.args or not context.args[0].isdigit():
        await update.effective_message.reply_text("Foydalanish: /orderinfo 12")
        return
    order = get_db(context).get_order(int(context.args[0]))
    if not order:
        await update.effective_message.reply_text("Buyurtma topilmadi.")
        return
    text = (
        f"<b>Buyurtma #{order['id']}</b>\n\n"
        f"Holat: {safe(order['status'])}\n"
        f"Xizmat: {safe(order['service'])}\n"
        f"Tavsif: {safe(order['description'])}\n"
        f"Byudjet: {safe(order['budget'])}\n"
        f"Muddat: {safe(order['deadline'])}\n"
        f"Mijoz: {safe(order['customer_name'])}\n"
        f"Aloqa: {safe(order['contact'])}\n"
        f"Telegram ID: <code>{order['user_id']}</code>\n"
        f"Sana: {safe(order['created_at'])}"
    )
    await update.effective_message.reply_text(text, parse_mode="HTML", reply_markup=order_admin_keyboard(order["id"]))


async def done_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_admin(update.effective_user.id if update.effective_user else None):
        return
    if not context.args or not context.args[0].isdigit():
        await update.effective_message.reply_text("Foydalanish: /done 12")
        return
    order_id = int(context.args[0])
    if get_db(context).set_order_status(order_id, "done"):
        await update.effective_message.reply_text(f"✅ Buyurtma #{order_id} bajarildi deb belgilandi.")
    else:
        await update.effective_message.reply_text("Buyurtma topilmadi.")


async def admin_done_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query:
        return
    if not is_admin(update.effective_user.id if update.effective_user else None):
        await query.answer("Ruxsat yo'q", show_alert=True)
        return
    await query.answer()
    try:
        order_id = int((query.data or "").split(":")[-1])
    except ValueError:
        await query.message.reply_text("Buyurtma raqami noto'g'ri.")
        return
    if get_db(context).set_order_status(order_id, "done"):
        await query.message.reply_text(f"✅ Buyurtma #{order_id} bajarildi deb belgilandi.")
    else:
        await query.message.reply_text("Buyurtma topilmadi.")


async def reply_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_admin(update.effective_user.id if update.effective_user else None):
        return
    if len(context.args) < 2 or not context.args[0].isdigit():
        await update.effective_message.reply_text("Foydalanish: /reply 12 Salom, buyurtmangiz bo'yicha...")
        return
    order_id = int(context.args[0])
    order = get_db(context).get_order(order_id)
    if not order:
        await update.effective_message.reply_text("Buyurtma topilmadi.")
        return
    message = " ".join(context.args[1:])
    try:
        await context.bot.send_message(
            chat_id=order["user_id"],
            text=f"💬 <b>Administrator xabari (buyurtma #{order_id}):</b>\n\n{safe(message)}",
            parse_mode="HTML",
        )
        await update.effective_message.reply_text("✅ Xabar mijozga yuborildi.")
    except Exception as exc:
        logger.exception("Mijozga admin javobi yuborilmadi")
        await update.effective_message.reply_text(f"Xabar yuborilmadi: {safe(exc)}", parse_mode="HTML")


async def add_project_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_admin(update.effective_user.id if update.effective_user else None):
        return
    raw = " ".join(context.args)
    parts = [part.strip() for part in raw.split("|")]
    if len(parts) < 2 or not parts[0] or not parts[1]:
        await update.effective_message.reply_text(
            "Foydalanish:\n/addproject Loyiha nomi | Tavsif | https://sayt.uz | https://rasm.jpg\n\n"
            "Havola va rasm ixtiyoriy. Bo'sh qoldirish uchun | belgilarini yozib qo'ying."
        )
        return
    title = parts[0][:150]
    description = parts[1][:2000]
    link = parts[2] if len(parts) > 2 and parts[2].startswith(("https://", "http://")) else ""
    image = parts[3] if len(parts) > 3 else ""
    if image and not image.startswith(("https://", "http://")):
        # Local relative paths are allowed only under the project directory.
        image_path = (BASE_DIR / image).resolve()
        if BASE_DIR not in image_path.parents or not image_path.is_file():
            await update.effective_message.reply_text("Rasm URL manzili yoki mavjud assets/... fayl yo'lini kiriting.")
            return
    project_id = get_db(context).add_project(title, description, link, image[:500])
    await update.effective_message.reply_text(f"✅ Portfolio'ga «{safe(title)}» qo'shildi. ID: {project_id}", parse_mode="HTML")


async def projects_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_admin(update.effective_user.id if update.effective_user else None):
        return
    projects = get_db(context).get_projects()
    if not projects:
        await update.effective_message.reply_text("Portfolio bo'sh. /addproject orqali loyiha qo'shing.")
        return
    lines = ["<b>Portfolio loyihalari</b>"]
    for project in projects:
        lines.append(f"\n#{project['id']} — {safe(project['title'])}\n/delproject {project['id']}")
    await update.effective_message.reply_text("\n".join(lines), parse_mode="HTML")


async def delete_project_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_admin(update.effective_user.id if update.effective_user else None):
        return
    if not context.args or not context.args[0].isdigit():
        await update.effective_message.reply_text("Foydalanish: /delproject 3")
        return
    project_id = int(context.args[0])
    if get_db(context).delete_project(project_id):
        await update.effective_message.reply_text(f"✅ Loyiha #{project_id} o'chirildi.")
    else:
        await update.effective_message.reply_text("Loyiha topilmadi.")


async def broadcast_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_admin(update.effective_user.id if update.effective_user else None):
        return
    if not context.args:
        await update.effective_message.reply_text("Foydalanish: /broadcast Bugun yangi xizmatimiz ishga tushdi!")
        return
    text = " ".join(context.args)
    user_ids = get_db(context).get_user_ids()
    sent = 0
    failed = 0
    for user_id in user_ids:
        try:
            await context.bot.send_message(chat_id=user_id, text=text)
            sent += 1
        except Exception:
            failed += 1
            logger.info("Broadcast user %s ga yuborilmadi", user_id)
    await update.effective_message.reply_text(f"📣 Tarqatish yakunlandi. Yuborildi: {sent}, yuborilmadi: {failed}.")


async def export_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_admin(update.effective_user.id if update.effective_user else None):
        return
    orders = get_db(context).get_orders(10000)
    if not orders:
        await update.effective_message.reply_text("Eksport qilish uchun buyurtmalar yo'q.")
        return
    output = io.StringIO()
    columns = ["id", "created_at", "status", "customer_name", "contact", "service", "description", "budget", "deadline", "user_id", "username"]
    writer = csv.DictWriter(output, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(orders)
    buffer = io.BytesIO(output.getvalue().encode("utf-8-sig"))
    buffer.name = "portfolio_orders.csv"
    buffer.seek(0)
    await update.effective_message.reply_document(buffer, caption="📊 Buyurtmalar hisoboti (CSV)")


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_admin(update.effective_user.id if update.effective_user else None):
        return
    db = get_db(context)
    orders = db.get_orders(10000)
    new_count = sum(1 for order in orders if order["status"] == "new")
    done_count = sum(1 for order in orders if order["status"] == "done")
    await update.effective_message.reply_text(
        f"📊 Statistika\n\nFoydalanuvchilar: {db.user_count()}\nJami buyurtmalar: {db.order_count()}\nYangi buyurtmalar: {new_count}\nBajarilgan: {done_count}\nPortfolio loyihalari: {len(db.get_projects())}"
    )


async def unknown_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text("Bu buyruqni tushunmadim. Menyuni ochish uchun /start yuboring.", reply_markup=main_menu())


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.exception("Telegram handler xatosi", exc_info=context.error)


def build_application(database: Database) -> Application:
    from config import BOT_TOKEN

    application = Application.builder().token(BOT_TOKEN).build()
    application.bot_data["database"] = database
    if not ADMIN_IDS:
        logger.warning("ADMIN_IDS kiritilmagan: buyurtmalar administratorga xabar qilinmaydi.")

    order_conversation = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(order_start, pattern=r"^menu:order$"),
            CommandHandler("order", order_start),
        ],
        states={
            SERVICE: [CallbackQueryHandler(choose_service, pattern=r"^choose_service:\d+$")],
            DESCRIPTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_description)],
            BUDGET: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_budget)],
            DEADLINE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_deadline)],
            CUSTOMER_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_customer_name)],
            CONTACT: [
                MessageHandler(filters.CONTACT, get_contact),
                MessageHandler(filters.TEXT & ~filters.COMMAND, get_contact),
            ],
            CONFIRM: [CallbackQueryHandler(confirm_order, pattern=r"^order:confirm$")],
        },
        fallbacks=[
            CommandHandler("cancel", cancel_order),
            CommandHandler("start", restart_from_start),
            CallbackQueryHandler(cancel_order, pattern=r"^order:cancel$"),
        ],
        allow_reentry=True,
        name="order_conversation",
        persistent=False,
    )
    application.add_handler(order_conversation)
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("cancel", cancel_order))
    application.add_handler(CommandHandler("admin", admin_command))
    application.add_handler(CommandHandler("orders", orders_command))
    application.add_handler(CommandHandler("orderinfo", order_info_command))
    application.add_handler(CommandHandler("done", done_command))
    application.add_handler(CommandHandler("reply", reply_command))
    application.add_handler(CommandHandler("addproject", add_project_command))
    application.add_handler(CommandHandler("projects", projects_command))
    application.add_handler(CommandHandler("delproject", delete_project_command))
    application.add_handler(CommandHandler("broadcast", broadcast_command))
    application.add_handler(CommandHandler("export", export_command))
    application.add_handler(CommandHandler("stats", stats_command))
    application.add_handler(CallbackQueryHandler(admin_done_callback, pattern=r"^admin:done:\d+$"))
    application.add_handler(CallbackQueryHandler(project_callback, pattern=r"^project:\d+$"))
    application.add_handler(CallbackQueryHandler(menu_callback, pattern=r"^menu:(portfolio|services|about|contact|faq|home)$"))
    application.add_handler(MessageHandler(filters.COMMAND, unknown_command))
    application.add_error_handler(error_handler)
    return application
