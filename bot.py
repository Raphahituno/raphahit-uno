import html
import logging
import os

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

from engine import COLORS, UnoError, UnoGame


logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger("raphahit-uno")

games: dict[int, UnoGame] = {}


def display_name(user) -> str:
    return user.username or user.full_name or f"Player {user.id}"


async def get_private_hand(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    game = games.get(chat_id)
    if game is None or not game.started:
        await update.effective_message.reply_text("No game in progress.")
        return

    user = update.effective_user
    try:
        player = game.player(user.id)
    except UnoError as exc:
        await update.effective_message.reply_text(str(exc))
        return

    if not player.hand:
        await update.effective_message.reply_text("You have no cards.")
        return

    buttons = []
    for index, card in enumerate(player.hand):
        label = card.label()
        if card.is_wild:
            callback = f"wild:{chat_id}:{index}"
        else:
            callback = f"play:{chat_id}:{index}"
        if game.can_play(player, card):
            label = f"* {label}"
        buttons.append([InlineKeyboardButton(label, callback_data=callback)])

    top = game.top.label()
    turn = " (your turn)" if game.current_player.user_id == user.id else ""
    await context.bot.send_message(
        chat_id=user.id,
        text=f"Your hand. Top card: {top}{turn}",
        reply_markup=InlineKeyboardMarkup(buttons),
    )
    if update.effective_chat.type != "private":
        await update.effective_message.reply_text("I sent your hand in private.")


async def uno_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    if chat_id in games and not games[chat_id].finished:
        await update.effective_message.reply_text("There is already a game in this chat.")
        return
    games[chat_id] = UnoGame(
        chat_id,
        update.effective_user.id,
        display_name(update.effective_user),
    )
    await update.effective_message.reply_text(
        "RAPHAHIT UNO room created! Use /join to enter and /start to begin."
    )


async def join_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    game = games.get(update.effective_chat.id)
    if game is None:
        await update.effective_message.reply_text("Use /uno to create a room.")
        return
    try:
        joined = game.add_player(update.effective_user.id, display_name(update.effective_user))
        if joined:
            await update.effective_message.reply_text(
                f"{html.escape(display_name(update.effective_user))} joined ({len(game.players)} players)."
            )
        else:
            await update.effective_message.reply_text("You already joined.")
    except UnoError as exc:
        await update.effective_message.reply_text(str(exc))


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    game = games.get(update.effective_chat.id)
    if game is None:
        await update.effective_message.reply_text("Use /uno to create a room.")
        return
    try:
        game.start()
    except UnoError as exc:
        await update.effective_message.reply_text(str(exc))
        return

    names = ", ".join(html.escape(player.name) for player in game.players)
    await update.effective_message.reply_text(
        f"Game started with {names}.\n"
        f"Top card: {game.top.label()}\n"
        f"Turn: {html.escape(game.current_player.name)}"
    )
    for player in game.players:
        try:
            await context.bot.send_message(
                chat_id=player.user_id,
                text=f"Your opening hand:\n" + "\n".join(
                    f"{index + 1}. {card.label()}" for index, card in enumerate(player.hand)
                ),
            )
        except Exception as exc:
            logger.warning("Could not DM player %s: %s", player.user_id, exc)
            await update.effective_message.reply_text(
                f"{html.escape(player.name)}, start a private chat with the bot and use /hand."
            )


async def draw_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    game = games.get(update.effective_chat.id)
    if game is None:
        await update.effective_message.reply_text("No game in progress.")
        return
    if not game.started:
        await update.effective_message.reply_text("The game has not started.")
        return
    if game.finished:
        await update.effective_message.reply_text("The game is already over.")
        return
    if game.current_player.user_id != update.effective_user.id:
        await update.effective_message.reply_text("It is not your turn.")
        return
    try:
        card = game.draw_for_current()
        await update.effective_message.reply_text(
            f"{html.escape(display_name(update.effective_user))} drew a card.\n"
            f"Turn: {html.escape(game.current_player.name)}"
        )
    except UnoError as exc:
        await update.effective_message.reply_text(str(exc))


async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    game = games.get(update.effective_chat.id)
    if game is None:
        await update.effective_message.reply_text("No game in progress.")
        return
    if not game.started:
        names = ", ".join(html.escape(player.name) for player in game.players)
        await update.effective_message.reply_text(
            f"Waiting room: {names or 'No players'}\nUse /join or /start."
        )
        return
    counts = ", ".join(
        f"{html.escape(player.name)}: {len(player.hand)}" for player in game.players
    )
    await update.effective_message.reply_text(
        f"Top card: {game.top.label()}\n"
        f"Cards: {counts}\n"
        f"Turn: {html.escape(game.current_player.name)}"
    )


async def cancel_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    if chat_id not in games:
        await update.effective_message.reply_text("No game to cancel.")
        return
    del games[chat_id]
    await update.effective_message.reply_text("Game canceled.")


async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    try:
        parts = query.data.split(":")
        action, chat_text = parts[0], parts[1]
        chat_id = int(chat_text)
        game = games.get(chat_id)
        if game is None or not game.started:
            await query.edit_message_text("This game is no longer available.")
            return

        index = int(parts[2])
        if action == "wild":
            keyboard = [
                [InlineKeyboardButton(color.title(), callback_data=f"color:{chat_id}:{index}:{color}")]
                for color in COLORS
            ]
            await query.edit_message_reply_markup(
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
            return

        chosen_color = parts[3] if action == "color" else None
        card = game.play_card(
            update.effective_user.id,
            index,
            chosen_color,
        )
        player = game.player(update.effective_user.id)
        await query.edit_message_text(
            f"{card.label()} played. "
            + (f"You win with 0 cards!" if not player.hand else f"{len(player.hand)} cards left.")
        )

        if game.finished:
            await context.bot.send_message(
                chat_id=chat_id,
                text=f"{html.escape(game.winner.name)} wins the game!",
            )
        else:
            await context.bot.send_message(
                chat_id=chat_id,
                text=f"Top card: {game.top.label()} — Turn: {html.escape(game.current_player.name)}",
            )
    except (UnoError, ValueError, IndexError) as exc:
        await query.edit_message_text(str(exc))


def main() -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is required")

    application = Application.builder().token(token).build()
    application.add_handler(CommandHandler("uno", uno_command))
    application.add_handler(CommandHandler("join", join_command))
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("hand", get_private_hand))
    application.add_handler(CommandHandler("draw", draw_command))
    application.add_handler(CommandHandler("status", status_command))
    application.add_handler(CommandHandler("cancel", cancel_command))
    application.add_handler(CallbackQueryHandler(callback_handler))
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
