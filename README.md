# raphahit-uno
# RAPHAHIT UNO

A multiplayer UNO bot for Telegram groups.

## Features

- Create and join rooms inside a Telegram group
- Private, per-player hands
- Standard cards, skip, reverse, Wild, and Draw Two/Four actions
- Two-player and larger multiplayer games
- Inline card selection and private Draw button via `/hand`

## Setup

1. Create a bot with [@BotFather](https://t.me/BotFather) and copy its token.
2. Install Python 3.10 or newer.
3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Export the token:

   ```bash
   export TELEGRAM_BOT_TOKEN="your_bot_token_here"
   ```

5. Start the bot:

   ```bash
   python bot.py
   ```

## Commands

- `/uno` - create a game room
- `/join` - join the room
- `/start` - deal cards and start
- `/hand` - receive your cards privately
- `/draw` - draw a card on your turn
- `/status` - show the top card, turn, and card counts
- `/cancel` - cancel the room or game

Game state is kept in memory. Restarting the process clears all active games.