"""Inline navigation; buttons expose command syntax without intercepting chat."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def main_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Features & examples", callback_data="help")],
    ])
