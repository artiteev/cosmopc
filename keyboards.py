from __future__ import annotations

from telegram import InlineKeyboardButton, InlineKeyboardMarkup


def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("📁 Portfolio", callback_data="menu:portfolio"), InlineKeyboardButton("🛠 Xizmatlar", callback_data="menu:services")],
            [InlineKeyboardButton("📝 Buyurtma berish", callback_data="menu:order")],
            [InlineKeyboardButton("👤 Men haqimda", callback_data="menu:about"), InlineKeyboardButton("📞 Aloqa", callback_data="menu:contact")],
            [InlineKeyboardButton("❓ Ko'p so'raladigan savollar", callback_data="menu:faq")],
        ]
    )


def back_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Asosiy menyu", callback_data="menu:home")]])


def project_list(projects: list[dict]) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(f"{project['title'][:48]}", callback_data=f"project:{project['id']}")]
        for project in projects[:30]
    ]
    rows.append([InlineKeyboardButton("⬅️ Asosiy menyu", callback_data="menu:home")])
    return InlineKeyboardMarkup(rows)


def order_service_keyboard(services: list[dict]) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(service["name"][:60], callback_data=f"choose_service:{index}")]
        for index, service in enumerate(services)
    ]
    rows.append([InlineKeyboardButton("❌ Bekor qilish", callback_data="order:cancel")])
    return InlineKeyboardMarkup(rows)


def order_confirm_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("✅ Buyurtmani yuborish", callback_data="order:confirm")],
            [InlineKeyboardButton("❌ Bekor qilish", callback_data="order:cancel")],
        ]
    )


def order_admin_keyboard(order_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("✅ Bajarildi deb belgilash", callback_data=f"admin:done:{order_id}")]]
    )
